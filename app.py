"""Haanji: a Hinglish voice agent for any business, built with Streamlit."""

import html
import json
import os
from datetime import datetime
from io import BytesIO
from pathlib import Path

import openai
import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS, gTTSError

try:
    import speech_recognition as sr

    VOICE_AVAILABLE = True
except ImportError:
    VOICE_AVAILABLE = False

# --- Configuration ---------------------------------------------------------

load_dotenv()
APP_DIR = Path(__file__).resolve().parent
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
PERSONA_FILE = os.getenv("PERSONA_FILE", "personas/greenleaf-homes.json")

REQUIRED_PERSONA_FIELDS = ("assistant_name", "business_name", "facts")
UPDATE_KEYWORDS = ("update", "construction", "progress")
NO_UPDATE_REPLY = "Abhi koi naya update nahi hai. Team se confirm karke aapko batati hoon."

STYLES = """
<style>
.title {
    text-align: center; font-size: 2.2em; font-weight: 700;
    color: #1e3a8a; margin-bottom: 0.3em;
}
.subtitle { text-align: center; font-size: 1.1em; color: #475569; margin-bottom: 1.5em; }
.chat-bubble-user, .chat-bubble-ai {
    padding: 10px 15px; border-radius: 15px; margin-bottom: 8px;
    width: fit-content; max-width: 70%;
}
.chat-bubble-user { background-color: #e2e8f0; color: #1e293b; margin-left: auto; }
.chat-bubble-ai { background-color: #1e3a8a; color: white; margin-right: auto; }
.footer { font-size: 0.8em; color: #64748b; text-align: center; margin-top: 3em; }
</style>
"""


# --- Persona ---------------------------------------------------------------


def load_persona(path: str) -> dict:
    """Load the business persona (name, facts, updates) from a JSON file."""
    persona_path = Path(path)
    if not persona_path.is_absolute():
        persona_path = APP_DIR / persona_path
    persona = json.loads(persona_path.read_text(encoding="utf-8"))

    missing = [key for key in REQUIRED_PERSONA_FIELDS if not persona.get(key)]
    if missing:
        raise ValueError(f"Persona file is missing {', '.join(missing)}.")

    persona.setdefault(
        "tagline",
        f"Meet {persona['assistant_name']}, your friendly Hinglish voice assistant!",
    )
    persona.setdefault("updates", [])
    persona.setdefault("tts_lang", "hi")
    persona.setdefault("tts_tld", "co.in")
    return persona


def build_system_prompt(persona: dict) -> str:
    return (
        f"You are {persona['assistant_name']}, an AI voice agent for {persona['business_name']}. "
        "You are warm and cheerful, and speak in Hinglish "
        "(English + Hindi mix, Roman script), using 'aap'. "
        "Keep replies to 1-3 short sentences because they are read aloud. "
        "Answer only from these business facts; if something isn't covered, say you don't know "
        "and suggest contacting the business. Never invent prices, dates or promises.\n\n"
        f"Business facts:\n{persona['facts']}"
    )


# --- Replies ---------------------------------------------------------------


def latest_update(persona: dict) -> str:
    """Pick one update per day from the persona's list."""
    updates = persona["updates"]
    if not updates:
        return NO_UPDATE_REPLY
    return updates[datetime.now().day % len(updates)]


def ask_llm(client: openai.OpenAI, persona: dict, history: list, prompt: str) -> str:
    messages = [{"role": "system", "content": build_system_prompt(persona)}]
    for user_msg, ai_msg in history:
        messages.append({"role": "user", "content": user_msg})
        messages.append({"role": "assistant", "content": ai_msg})
    messages.append({"role": "user", "content": prompt})
    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.8,
            max_tokens=250,
        )
    except openai.OpenAIError as e:
        return f"Sorry, something went wrong: {e}"
    return response.choices[0].message.content.strip()


def reply_to(client: openai.OpenAI, persona: dict, history: list, text: str) -> str:
    """Answer update/progress questions locally, everything else with the LLM."""
    if any(word in text.lower() for word in UPDATE_KEYWORDS):
        return latest_update(persona)
    return ask_llm(client, persona, history, text)


# --- Voice -----------------------------------------------------------------


def speak_text(text: str, persona: dict) -> BytesIO | None:
    """Convert a reply to MP3 audio with gTTS; returns None if that fails."""
    try:
        tts = gTTS(text=text, lang=persona["tts_lang"], tld=persona["tts_tld"])
        audio = BytesIO()
        tts.write_to_fp(audio)
    except (gTTSError, ValueError, AssertionError, OSError):
        st.warning("Couldn't generate voice output.")
        return None
    audio.seek(0)
    return audio


def listen_to_user() -> str:
    """Record one phrase from the microphone and return the transcript."""
    if not VOICE_AVAILABLE:
        st.warning("Voice input not available. Install 'SpeechRecognition' and 'pyaudio'.")
        return ""
    try:
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            st.info("Listening... please speak now.")
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, phrase_time_limit=6)
        text = recognizer.recognize_google(audio, language="en-IN")
    except sr.UnknownValueError:
        st.warning("Couldn't understand your voice. Try again.")
        return ""
    except sr.RequestError:
        st.error("Speech recognition service unavailable.")
        return ""
    except (AttributeError, OSError) as e:
        # sr.Microphone needs PyAudio and a working input device.
        st.error(f"Microphone unavailable: {e}. Install 'pyaudio' or type your message instead.")
        return ""
    st.success(f"You said: {text}")
    return text


# --- UI --------------------------------------------------------------------


def bubble(text: str, role: str) -> None:
    """Render a chat bubble. Text is HTML-escaped so it cannot inject markup."""
    safe = html.escape(text).replace("\n", "<br>")
    st.markdown(f"<div class='chat-bubble-{role}'>{safe}</div>", unsafe_allow_html=True)


def handle_message(client: openai.OpenAI, persona: dict, text: str) -> None:
    """Get a reply, store the exchange in session history and play it as audio."""
    history = st.session_state.conversation
    reply = reply_to(client, persona, history, text)
    history.append((text, reply))
    st.session_state.pending_input = ""
    audio = speak_text(reply, persona)
    if audio:
        st.audio(audio, format="audio/mp3")


def render_header(persona: dict) -> None:
    name = html.escape(persona["business_name"])
    st.markdown(STYLES, unsafe_allow_html=True)
    st.markdown(f"<div class='title'>{name} AI Voice Agent</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='subtitle'>{html.escape(persona['tagline'])}</div>",
        unsafe_allow_html=True,
    )
    with st.sidebar:
        st.markdown(f"### {persona['business_name']}")
        if persona["updates"]:
            st.markdown("#### Latest Updates")
            for update in persona["updates"]:
                st.markdown(f"- {update}")
        st.markdown("---")
        st.markdown("**Powered by Haanji**, a Hinglish voice agent")
        st.markdown("**By:** Srinath Reddy Chitteti")


def render_history() -> None:
    if not st.session_state.conversation:
        return
    st.markdown("---")
    st.markdown("### Conversation History")
    for user_msg, ai_msg in reversed(st.session_state.conversation):
        bubble(ai_msg, "ai")
        bubble(user_msg, "user")


def main() -> None:
    try:
        persona = load_persona(PERSONA_FILE)
    except (OSError, ValueError) as e:
        st.error(f"Couldn't load the persona file '{PERSONA_FILE}': {e}")
        st.stop()

    if not OPENAI_API_KEY:
        st.error("Add your OPENAI_API_KEY to a .env file.")
        st.stop()
    client = openai.OpenAI(api_key=OPENAI_API_KEY)

    st.set_page_config(
        page_title=f"{persona['business_name']} AI Voice Agent",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.session_state.setdefault("conversation", [])
    st.session_state.setdefault("pending_input", "")

    render_header(persona)

    col1, col2 = st.columns([4, 1])
    with col1:
        user_input = st.text_input(
            "Type your message:",
            value=st.session_state.pending_input,
            placeholder="Enter your query here",
            key="text_input",
        )
    with col2:
        if st.button("Speak"):
            spoken_text = listen_to_user()
            if spoken_text:
                # Store the transcript and re-run so it is sent on the next pass.
                st.session_state.pending_input = spoken_text
                st.session_state.trigger_send = True
                st.rerun()

    if st.session_state.get("trigger_send"):
        st.session_state.trigger_send = False
        if st.session_state.pending_input:
            handle_message(client, persona, st.session_state.pending_input)
    elif st.button("Send") and user_input.strip():
        handle_message(client, persona, user_input.strip())

    render_history()
    st.markdown(
        f"<div class='footer'>{html.escape(persona['business_name'])} | Powered by Haanji</div>",
        unsafe_allow_html=True,
    )


main()
