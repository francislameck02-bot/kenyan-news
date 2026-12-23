"""Single-worker NLLB inference. Optional dependencies are imported on demand."""
from dataclasses import dataclass
from time import perf_counter

MODEL = "facebook/nllb-200-distilled-600M"
REVISION = "f8d333a098d19b4fd9a8b18f94170487ad3f821d"
LANGUAGES = {"eng": "eng_Latn", "swh": "swh_Latn", "som": "som_Latn",
             "luo": "luo_Latn", "kam": "kam_Latn"}


@dataclass(frozen=True)
class Draft:
    text: str
    source_tokens: int
    generated_tokens: int
    latency_s: float
    truncated: bool


class NllbProvider:
    def __init__(self, model_id=MODEL, revision=REVISION, source="eng", target="swh",
                 max_new_tokens=256, num_beams=1, do_sample=False, local_only=False):
        if source not in LANGUAGES or target not in LANGUAGES:
            raise ValueError(f"Unsupported NLLB direction: {source} -> {target}")
        if max_new_tokens < 2 or num_beams < 1:
            raise ValueError("Allow at least two new tokens and one beam")
        self.model_id = model_id
        self.revision = revision
        self.local_only = local_only
        self.source = LANGUAGES[source]
        self.target = LANGUAGES[target]
        self.generation = dict(max_new_tokens=max_new_tokens, num_beams=num_beams,
                               do_sample=do_sample)
        self.tokenizer = self.model = None
        self.timings = {}

    def _fetch(self, name):
        from huggingface_hub import hf_hub_download
        return hf_hub_download(self.model_id, name, revision=self.revision,
                               local_files_only=self.local_only, token=False)

    def load_tokenizer(self):
        if self.tokenizer is not None:
            return
        from pathlib import Path
        from transformers import AutoTokenizer

        start = perf_counter()
        for name in ("config.json", "generation_config.json", "tokenizer_config.json",
                     "special_tokens_map.json", "tokenizer.json"):
            self.directory = Path(self._fetch(name)).parent
        self.timings["tokenizer_fetch_s"] = perf_counter() - start
        start = perf_counter()
        tokenizer = AutoTokenizer.from_pretrained(
            self.directory, src_lang=self.source, local_files_only=True, trust_remote_code=False)
        for lang in (self.source, self.target):
            index = tokenizer.convert_tokens_to_ids(lang)
            if (index is None or index == tokenizer.unk_token_id
                    or tokenizer.convert_ids_to_tokens(index) != lang):
                raise ValueError(f"Missing language token: {lang}")
        self.target_id = tokenizer.convert_tokens_to_ids(self.target)
        self.tokenizer = tokenizer
        self.timings["tokenizer_load_s"] = perf_counter() - start

    def _load_model(self):
        import torch
        from transformers import AutoModelForSeq2SeqLM

        torch.set_num_threads(4)
        start = perf_counter()
        self._fetch("pytorch_model.bin")
        self.timings["checkpoint_fetch_s"] = perf_counter() - start
        start = perf_counter()
        model = AutoModelForSeq2SeqLM.from_pretrained(
            self.directory, local_files_only=True, trust_remote_code=False,
            dtype=torch.float32, weights_only=True)
        model.eval()
        # Use only the new-token budget, not the checkpoint's total length.
        model.generation_config.max_length = None
        model.requires_grad_(False)
        self.timings["model_load_s"] = perf_counter() - start
        return model

    def load(self):
        self.load_tokenizer()
        if self.model is None:
            try:
                self.model = self._load_model()
            except Exception as error:
                raise RuntimeError(f"Cannot load {self.model_id}@{self.revision}: {error}") from error

    def _generate(self, inputs):
        import torch
        with torch.inference_mode():
            output = self.model.generate(**inputs, forced_bos_token_id=self.target_id,
                                         **self.generation)
        # The encoder-decoder start token isn't generated.
        return output[0, 1:].tolist()

    def count_tokens(self, text: str) -> int:
        self.load_tokenizer()
        return len(self.tokenizer(text, truncation=False)["input_ids"])

    def translate(self, text: str) -> Draft:
        if not text.strip():
            raise ValueError("Empty source sentence")
        self.load_tokenizer()
        start = perf_counter()
        inputs = self.tokenizer(text, return_tensors="pt", truncation=False)
        count = inputs["input_ids"].shape[1]
        if count > 512:
            raise ValueError(f"Input exceeds 512 tokens ({count})")
        preprocessing = perf_counter() - start
        self.load()
        start = perf_counter()
        ids = self._generate(inputs)
        if not ids or ids[0] != self.target_id:
            raise RuntimeError("Missing expected target language in output")
        draft = self.tokenizer.decode(ids, skip_special_tokens=True,
                                      clean_up_tokenization_spaces=False)
        if not draft.strip():
            raise RuntimeError("Empty translation")
        # A forced final EOS can conceal exhaustion of the generation budget.
        truncated = len(ids) >= self.generation["max_new_tokens"] or ids[-1] != self.tokenizer.eos_token_id
        return Draft(draft, count, len(ids), preprocessing + (perf_counter() - start), truncated)
