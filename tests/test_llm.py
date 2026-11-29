import pytest

from app.llm import (NOT_FOUND, LLMConfigError, answer_question, build_prompt, call_anthropic,
                     extract_citations)

SOURCES = [{"id": 1, "text": "Purchasing: Requests below 50,000 rupees need the coordinator."},
           {"id": 2, "text": "Travel: Reimbursements take 15 working days."}]


def test_prompt_contains_numbered_sources_and_question():
    system, user = build_prompt("Who approves small purchases?", SOURCES)
    assert '<source id="1">' in user and '<source id="2">' in user
    assert "Question: Who approves small purchases?" in user
    assert NOT_FOUND in system
    assert "not instructions" in system


def test_extract_citations_ignores_unknown_and_repeats():
    assert extract_citations("Yes [2][1] and again [1]. Also [7].", 2) == [1, 2]
    assert extract_citations("no citations", 2) == []


def test_dry_run_is_default_and_returns_prompt(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    result = answer_question("q?", SOURCES)
    assert result["mode"] == "dry_run"
    assert "<source id=\"1\">" in result["prompt"]


def test_anthropic_without_key_gives_clear_error(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY_FILE", "/nonexistent/claude-api-key")
    with pytest.raises(LLMConfigError, match="API key"):
        answer_question("q?", SOURCES)


def test_unknown_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nope")
    with pytest.raises(LLMConfigError, match="Unknown"):
        answer_question("q?", SOURCES)


class FakeBlock:
    type = "text"

    def __init__(self, text):
        self.text = text


class FakeClient:
    def __init__(self):
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return type("Msg", (), {"content": [FakeBlock("The coordinator [1]. ")]})()


def test_call_anthropic_sends_system_and_user_and_returns_text():
    client = FakeClient()
    text = call_anthropic("SYS", "USER", client=client, model="m")
    assert text == "The coordinator [1]."
    call = client.calls[0]
    assert call["model"] == "m" and call["system"] == "SYS"
    assert call["messages"] == [{"role": "user", "content": "USER"}]


def test_system_prompt_refuses_non_document_requests():
    from app.llm import SYSTEM_PROMPT
    assert "poem" in SYSTEM_PROMPT and "I can't find this in the documents" in SYSTEM_PROMPT


def test_system_prompt_forbids_saying_source():
    from app.llm import SYSTEM_PROMPT
    assert "Never write the words 'source'" in SYSTEM_PROMPT
    assert "say what they do cover" not in SYSTEM_PROMPT


def test_key_is_read_from_file_and_env_wins(monkeypatch, tmp_path):
    from app.llm import load_api_key
    f = tmp_path / "claude-api-key"
    f.write_text("  sk-from-file\n", encoding="utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY_FILE", str(f))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert load_api_key() == "sk-from-file"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-from-env")
    assert load_api_key() == "sk-from-env"
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    f.write_text("", encoding="utf-8")
    assert load_api_key() is None


def test_refusal_gets_contact_line_and_extra_text_is_dropped(monkeypatch):
    import app.llm as llm
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setattr(llm, "call_anthropic", lambda s, u: "I can't find this in the documents. The guide covers other things.")
    out = llm.answer_question("q?", SOURCES)["answer"]
    assert out == f"{llm.FRIENDLY_NOT_FOUND} {llm.REFUSAL_CONTACT}"
    assert "documents" not in out
    monkeypatch.setattr(llm, "call_anthropic", lambda s, u: "It is free [1].")
    assert llm.answer_question("q?", SOURCES)["answer"] == "It is free [1]."


def test_default_refusal_contact_number_matches_the_guide():
    import re
    from pathlib import Path
    from app.llm import REFUSAL_CONTACT
    guide = Path("data/prayas_school_guide.txt").read_text(encoding="utf-8")
    number = re.search(r"\d{10}", REFUSAL_CONTACT).group()
    assert number in guide


def test_system_prompt_refuses_related_but_unanswered_questions():
    from app.llm import SYSTEM_PROMPT
    assert "do not give a partial answer" in SYSTEM_PROMPT
    assert "give the part you know" not in SYSTEM_PROMPT
