"""Smoke tests that run the Streamlit app headlessly with no network calls."""

import gtts
import pytest
from streamlit.testing.v1 import AppTest


class FakeTTS:
    """Stands in for gTTS so tests never call Google's TTS service."""

    def __init__(self, text, lang="en"):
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


def test_construction_update_is_answered_locally(app):
    # "update" questions are answered from the built-in list, without calling OpenAI.
    app.text_input(key="text_input").input("Any construction update?")
    next(b for b in app.button if b.label == "Send").click().run()

    assert not app.exception
    history = " ".join(m.value for m in app.markdown)
    assert "Any construction update?" in history


def test_chat_bubbles_escape_html(app):
    app.text_input(key="text_input").input("<b>progress</b> please")
    next(b for b in app.button if b.label == "Send").click().run()

    history = " ".join(m.value for m in app.markdown)
    assert "&lt;b&gt;progress&lt;/b&gt;" in history
    assert "<b>progress</b>" not in history
