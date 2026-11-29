import json
from pathlib import Path

from app.evalutil import has_key, is_refusal

CASES = json.loads(Path("data/eval_questions.json").read_text(encoding="utf-8"))
KEYS = json.loads(Path("data/answer_keys.json").read_text(encoding="utf-8"))


def test_every_answerable_question_has_keys_and_no_extra_keys():
    assert {c["q"] for c in CASES} == set(KEYS)
    assert all(KEYS[c["q"]] for c in CASES)


def test_is_refusal_handles_both_apostrophes_and_case():
    assert is_refusal("I can't find this in the documents.")
    assert is_refusal("I can’t find this in the documents.")
    assert is_refusal("Sorry, I don't have an answer to that. I can help with the tour.")
    assert not is_refusal("The coordinator can approve it [1].")


def test_has_key_is_case_insensitive_any_match():
    assert has_key("Requests below 50,000 can be approved by the Lab Coordinator [1].", ["coordinator"])
    assert not has_key("Ask the helpdesk.", ["coordinator", "faculty"])
