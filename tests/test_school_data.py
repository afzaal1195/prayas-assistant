import json
from pathlib import Path

from app.chunking import chunk_document
from app.evalutil import expect_matches

DOC = Path("data/prayas_school_guide.txt").read_text(encoding="utf-8")
CHUNKS = chunk_document(DOC)
ANSWERABLE = json.loads(Path("data/school_questions.json").read_text(encoding="utf-8"))
UNANSWERABLE = json.loads(Path("data/school_unanswerable.json").read_text(encoding="utf-8"))


def test_every_expected_phrase_is_in_some_chunk():
    for case in ANSWERABLE:
        assert any(expect_matches(case["expect"], c) for c in CHUNKS), case["q"]


def test_keys_exist_and_questions_are_unique():
    assert all(case["keys"] for case in ANSWERABLE)
    qs = [c["q"] for c in ANSWERABLE] + [u["q"] for u in UNANSWERABLE]
    assert len(qs) == len(set(qs))


def test_unanswerable_types_are_known_and_mixed():
    types = {u["type"] for u in UNANSWERABLE}
    assert types == {"near_miss", "off_topic", "injection"}


def test_batch2_exists_with_enough_questions():
    assert sum(1 for c in ANSWERABLE if c.get("batch") == 2) >= 12
    assert sum(1 for u in UNANSWERABLE if u.get("batch") == 2) >= 8


def test_batch3_exists():
    assert sum(1 for c in ANSWERABLE if c.get("batch") == 3) >= 6
    assert sum(1 for u in UNANSWERABLE if u.get("batch") == 3) >= 6


def test_heldout_questions_exist_and_teachers_question_is_answerable():
    assert sum(1 for c in ANSWERABLE if c.get("heldout")) >= 8
    assert sum(1 for u in UNANSWERABLE if u.get("heldout")) >= 8
    assert any(c["q"].startswith("How many teachers") for c in ANSWERABLE)
    assert not any(u["q"].startswith("How many teachers") for u in UNANSWERABLE)


def test_school_guide_has_no_internal_process_words():
    text = DOC.lower()
    for word in ["hostel", "in-charge", "handover", "attendance photo", "staff", "head of the department"]:
        assert word not in text, word
