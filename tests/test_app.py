"""Smoke tests that run the Streamlit app headlessly with no network calls."""

import html
import json
from pathlib import Path
from types import SimpleNamespace

import gtts
import openai
import pytest
from streamlit.testing.v1 import AppTest

PERSONA_PATH = Path(__file__).resolve().parent.parent / "personas" / "greenleaf-homes.json"


class FakeTTS:
    """Stands in for gTTS so tests never call Google's TTS service."""

    def __init__(self, text, lang="en", **kwargs):
        self.text = text

    def write_to_fp(self, fp):
        fp.write(b"ID3")


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(gtts, "gTTS", FakeTTS)
    return AppTest.from_file("../app.py", default_timeout=30).run()


def test_app_renders_without_errors(app):
    assert not app.exception
    labels = [b.label for b in app.button]
    assert "Send" in labels and "Speak" in labels


def test_title_comes_from_persona(app):
    titles = " ".join(m.value for m in app.markdown)
    assert "GreenLeaf Homes AI Voice Agent" in titles


def test_construction_update_is_answered_locally(app):
    # "update" questions are answered from the persona's list, without calling OpenAI.
    app.text_input(key="text_input").input("Any construction update?")
    next(b for b in app.button if b.label == "Send").click().run()

    assert not app.exception
    history = " ".join(m.value for m in app.markdown)
    assert "Any construction update?" in history
    persona = json.loads(PERSONA_PATH.read_text(encoding="utf-8"))
    assert any(html.escape(u) in history for u in persona["updates"])


def test_custom_persona_file(monkeypatch, tmp_path):
    persona = {
        "assistant_name": "Riya",
        "business_name": "Sunrise Clinic",
        "facts": "A demo clinic.",
        "updates": ["Naya doctor join hua hai."],
    }
    path = tmp_path / "persona.json"
    path.write_text(json.dumps(persona), encoding="utf-8")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("PERSONA_FILE", str(path))
    monkeypatch.setattr(gtts, "gTTS", FakeTTS)
    app = AppTest.from_file("../app.py", default_timeout=30).run()

    assert not app.exception
    assert "Sunrise Clinic AI Voice Agent" in " ".join(m.value for m in app.markdown)


def test_missing_persona_field_shows_error(monkeypatch, tmp_path):
    path = tmp_path / "persona.json"
    path.write_text(json.dumps({"assistant_name": "Riya"}), encoding="utf-8")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("PERSONA_FILE", str(path))
    app = AppTest.from_file("../app.py", default_timeout=30).run()

    assert any("business_name" in e.value for e in app.error)


def test_chat_bubbles_escape_html(app):
    app.text_input(key="text_input").input("<b>progress</b> please")
    next(b for b in app.button if b.label == "Send").click().run()

    history = " ".join(m.value for m in app.markdown)
    assert "&lt;b&gt;progress&lt;/b&gt;" in history
    assert "<b>progress</b>" not in history


class FakeOpenAI:
    """Stands in for the OpenAI client and records the messages it was sent."""

    sent = []

    def __init__(self, api_key=None):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        FakeOpenAI.sent.append(kwargs["messages"])
        message = SimpleNamespace(content=" Ji, 2 BHK 48 lakh se start hota hai. ")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_other_questions_go_to_the_llm_with_persona_facts(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(gtts, "gTTS", FakeTTS)
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    FakeOpenAI.sent = []
    app = AppTest.from_file("../app.py", default_timeout=30).run()

    app.text_input(key="text_input").input("2 BHK ka price?")
    next(b for b in app.button if b.label == "Send").click().run()

    assert not app.exception
    system_prompt = FakeOpenAI.sent[-1][0]["content"]
    assert "GreenLeaf Homes" in system_prompt and "48 lakh" in system_prompt
    history = " ".join(m.value for m in app.markdown)
    assert "Ji, 2 BHK 48 lakh se start hota hai." in history
