"""Offline registry for the pinned English to Swahili experiment."""
import json
from hashlib import sha256
from pathlib import Path

from .providers.nllb import MODEL, REVISION


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate profile key")
    return dict(pairs)


def load_profiles(path=Path("configs/decoding_profiles.json"), model=MODEL, revision=REVISION):
    meta = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)
    if (not isinstance(meta,dict) or set(meta)!=set("version model revision definitions default evidence status common roles".split())
            or not all(meta.values()) or meta["definitions"]!="decoding_experiments.json"
            or meta["default"]!="greedy_baseline" or meta["model"]!=model or model!=MODEL
            or meta["revision"]!=revision or revision!=REVISION):
        raise ValueError("Unsupported registry or checkpoint")
    common = meta["common"]
    if (not isinstance(common,dict) or set(common)!={"max_new_tokens","do_sample"}
            or type(common["max_new_tokens"]) is not int or common["max_new_tokens"]!=256
            or common["do_sample"] is not False):
        raise ValueError("Unsupported generation budget or sampling")
    definitions = json.loads(path.with_name(meta["definitions"]).read_text(encoding="utf8"), object_pairs_hook=unique)
    if (not isinstance(definitions,dict) or not isinstance(meta["roles"],dict)
            or definitions.keys()!=meta["roles"].keys() or meta["default"] not in definitions):
        raise ValueError("Missing decoding profiles")
    result = {}
    for name,params in definitions.items():
        if (not isinstance(params,dict) or set(params)!={"num_beams","repetition_penalty","no_repeat_ngram_size"}
                or type(params["num_beams"]) is not int or params["num_beams"] not in (1,3,5)
                or type(params["repetition_penalty"]) not in (int,float) or params["repetition_penalty"] not in (1,1.1)
                or type(params["no_repeat_ngram_size"]) is not int or params["no_repeat_ngram_size"] not in (0,3)):
            raise ValueError(f"Invalid generation parameters for {name}")
        settings = common | params
        effective = settings | dict(forced_bos_token_id=256168,max_length=None)
        signature = json.dumps([model,revision,meta["version"],name,effective],sort_keys=True)
        result[name] = dict(name=name,version=meta["version"],model=model,revision=revision,
                            role=meta["roles"][name],default=name==meta["default"],generation=settings,
                            effective=effective,fingerprint=sha256(signature.encode()).hexdigest())
    # Bind v1 to the canonical M1.4A definitions without another copy of their settings.
    revision_hash = sha256(json.dumps(definitions,sort_keys=True).encode()).hexdigest()
    if revision_hash != "6e869a8f69204aef58f9a49e4772422953bb1497ff9f835435eeba2153a6ad1a":
        raise ValueError("Combination differs from versioned experiment")
    return result


def profile(name=None):
    profiles = load_profiles()
    key = "greedy_baseline" if name is None else name
    if key not in profiles:
        raise ValueError(f"Unknown decoding profile {key}")
    return profiles[key]
