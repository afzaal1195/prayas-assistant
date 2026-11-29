import json
from pathlib import Path

import pytest

from app.chunking import chunk_sections

CASES = json.loads(Path("data/eval_questions.json").read_text(encoding="utf-8"))
DOCS = ["data/sample_ops_policy.txt", "data/sample_ops_policy_sections.txt"]


@pytest.mark.parametrize("doc", DOCS)
def test_every_expected_phrase_appears_exactly_once(doc):
    text = Path(doc).read_text(encoding="utf-8")
    for case in CASES:
        assert text.count(case["expect"]) == 1, case["expect"]


def test_questions_are_unique():
    questions = [c["q"] for c in CASES]
    assert len(questions) == len(set(questions))


def test_sectioned_doc_has_the_same_sentences_as_the_flat_doc():
    flat = Path("data/sample_ops_policy.txt").read_text(encoding="utf-8")
    sectioned = Path("data/sample_ops_policy_sections.txt").read_text(encoding="utf-8")
    body = " ".join(c for c in chunk_sections(sectioned, max_words=1))
    assert sorted(body.split()) == sorted(flat.split())


def test_unanswerable_questions_are_unique_and_not_in_the_answerable_set():
    unanswerable = json.loads(Path("data/unanswerable_questions.json").read_text(encoding="utf-8"))
    assert len(unanswerable) == len(set(unanswerable))
    assert not set(unanswerable) & {c["q"] for c in CASES}
