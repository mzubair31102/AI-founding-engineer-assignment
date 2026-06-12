from __future__ import annotations

import functools

import spacy

_PREFERRED_MODELS = ("en_core_web_lg", "en_core_web_sm")


@functools.lru_cache(maxsize=1)
def get_nlp() -> "spacy.language.Language":
    for model_name in _PREFERRED_MODELS:
        try:
            return spacy.load(model_name)
        except OSError:
            continue

    nlp = spacy.blank("en")
    if "sentencizer" not in nlp.pipe_names:
        nlp.add_pipe("sentencizer")
    return nlp
