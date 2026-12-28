"""Offline doubles only. No network, tensor libraries or checkpoints."""
import sys
import unittest
from unittest.mock import Mock, patch

from news.providers.nllb import NllbProvider


class TestProvider(unittest.TestCase):
    def setUp(self):
        self.provider = NllbProvider()
        self.tokenizer = Mock(unk_token_id=0, eos_token_id=2)
        self.tokenizer.convert_tokens_to_ids.side_effect = {"eng_Latn": 3, "swh_Latn": 4}.get
        self.tokenizer.convert_ids_to_tokens.side_effect = {3: "eng_Latn", 4: "swh_Latn"}.get
        self.tokenizer.return_value = {"input_ids": Mock(shape=(1, 5))}
        self.tokenizer.decode.return_value = "mock"
        transformers = Mock()
        transformers.AutoTokenizer.from_pretrained.return_value = self.tokenizer
        self.enterContext(patch.dict(sys.modules, {"transformers": transformers}))
        self.provider._fetch = Mock(return_value="cache/file")
        self.provider._load_model = Mock()
        self.provider._generate = Mock(return_value=[4, 7, 2])

    def test_blank(self):
        for sentence in ("", " \t\n"):
            with self.assertRaises(ValueError):
                self.provider.translate(sentence)
        self.provider._fetch.assert_not_called()

    def test_unsupported_languages(self):
        for options in (dict(source="xyz"), dict(target="dug")):
            with self.assertRaises(ValueError):
                NllbProvider(**options)

    def test_missing_language(self):
        for missing in (3, 4):
            self.tokenizer.convert_ids_to_tokens.side_effect = lambda i: (
                None if i == missing else {3: "eng_Latn", 4: "swh_Latn"}[i])
            with self.assertRaisesRegex(ValueError, "Missing language"):
                self.provider.load()
        self.provider._load_model.assert_not_called()

    def test_long(self):
        self.tokenizer.return_value["input_ids"].shape = (1, 513)
        with self.assertRaisesRegex(ValueError, "512"):
            self.provider.translate("long")
        self.provider._load_model.assert_not_called()

    def test_target_and_unicode(self):
        del self.provider._generate
        torch = Mock()
        from contextlib import nullcontext
        torch.inference_mode.return_value = nullcontext()
        generate = self.provider._load_model.return_value.generate
        generate.return_value.__getitem__ = Mock(return_value=Mock())
        generate.return_value[0, 1:].tolist.return_value = [4, 7, 2]
        with patch.dict(sys.modules, {"torch": torch}):
            draft = self.provider.translate("Nairobi’s café")
        self.tokenizer.assert_called_once_with("Nairobi’s café", return_tensors="pt", truncation=False)
        self.assertEqual(generate.call_args.kwargs["forced_bos_token_id"], 4)
        self.assertFalse(draft.truncated)

    def test_exhaustion_even_with_eos(self):
        self.provider.generation["max_new_tokens"] = 3
        self.assertTrue(self.provider.translate("test").truncated)

    def test_missing_eos(self):
        self.provider._generate.return_value = [4, 7]
        self.assertTrue(self.provider.translate("test").truncated)

    def test_empty_output(self):
        self.tokenizer.decode.return_value = " "
        with self.assertRaisesRegex(RuntimeError, "Empty translation"):
            self.provider.translate("test")

    def test_load_error(self):
        self.provider._load_model.side_effect = OSError("unavailable")
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            self.provider.load()
        self.assertIsNone(self.provider.model)

    def test_reuse(self):
        self.provider.load()
        for _ in range(2):
            self.provider.translate("test")
        self.provider._load_model.assert_called_once()
