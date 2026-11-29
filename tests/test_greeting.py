import numpy as np
from fastapi.testclient import TestClient

import app.main as main
from app.greeting import BYE_REPLY, THANKS_REPLY, WELCOME, canned_reply
from app.store import VectorStore


def test_greetings_and_thanks_get_fixed_replies():
    for text in ["hi", "Hi!", "HELLO", "hey there", "Good morning", "namaste", "hii", "Hello sir"]:
        assert canned_reply(text) == WELCOME, text
    for text in ["thanks", "Thank you!", "thank you so much"]:
        assert canned_reply(text) == THANKS_REPLY, text


def test_goodbyes_get_the_closing_reply():
    for text in ["bye", "Bye!", "goodbye", "see you later", "take care", "Good night"]:
        assert canned_reply(text) == BYE_REPLY, text
    assert canned_reply("bye, one more question: is it free?") is None


def test_real_questions_are_not_treated_as_greetings():
    for text in ["hi, is the tour free?", "Hello what time does it start", "thanks but who goes with us",
                 "Is the tour free?", "history of IIT"]:
        assert canned_reply(text) is None, text


def test_ask_answers_greeting_without_search_or_llm():
    main._store = VectorStore(lambda t: np.zeros((len(t), 3)))

    def boom(*a, **k):
        raise AssertionError("LLM must not be called")

    main.app.dependency_overrides[main.get_llm] = lambda: boom
    r = TestClient(main.app).post("/ask", json={"question": "Hi"})
    main.app.dependency_overrides.clear()
    main._store = None
    assert r.status_code == 200 and r.json()["answer"] == WELCOME and r.json()["mode"] == "greeting"
