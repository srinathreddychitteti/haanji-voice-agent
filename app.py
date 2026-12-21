import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
import html
import json
import os
from pathlib import Path
from gtts import gTTS
from io import BytesIO
from datetime import datetime
try:
    import speech_recognition as sr
    VOICE_AVAILABLE = True
except ImportError:
    VOICE_AVAILABLE = False


load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
APP_DIR = Path(__file__).resolve().parent
PERSONA_FILE = os.getenv("PERSONA_FILE", str(APP_DIR / "personas" / "greenleaf-homes.json"))
UPDATE_KEYWORDS = ("update", "construction", "progress")


def load_persona(path: str) -> dict:
    """Load the business persona (name, facts, updates) from a JSON file."""
    persona_path = Path(path)
    if not persona_path.is_absolute():
        persona_path = APP_DIR / persona_path
    with open(persona_path, encoding="utf-8") as f:
        persona = json.load(f)
    for key in ("assistant_name", "business_name", "facts"):
        if not persona.get(key):
            raise ValueError(f"Persona file is missing '{key}'.")
    persona.setdefault("tagline", f"Meet {persona['assistant_name']}, your friendly Hinglish voice assistant!")
    persona.setdefault("updates", [])
    persona.setdefault("tts_lang", "hi")
    persona.setdefault("tts_tld", "co.in")
    return persona


def build_system_prompt(persona: dict) -> str:
    return (
        f"You are {persona['assistant_name']}, an AI voice agent for {persona['business_name']}. "
        "You are warm, cheerful, and speak in Hinglish (English + Hindi mix, Roman script), using 'aap'. "
        "Keep replies to 1-3 short sentences because they are read aloud. "
        "Answer only from these business facts; if something isn't covered, say you don't know "
        "and suggest contacting the business. Never invent prices, dates or promises.\n\n"
        f"Business facts:\n{persona['facts']}"
    )


try:
    PERSONA = load_persona(PERSONA_FILE)
except (OSError, ValueError) as e:
    st.error(f"Couldn't load the persona file '{PERSONA_FILE}': {e}")
    st.stop()

if not OPENAI_API_KEY:
    st.error("Add your OPENAI_API_KEY to a .env file.")
    st.stop()

client = OpenAI(api_key=OPENAI_API_KEY)

st.set_page_config(
    page_title=f"{PERSONA['business_name']} AI Voice Agent",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    body { background-color: #f8fafc; font-family: 'Poppins', sans-serif; }
    .title { text-align: center; font-size: 2.2em; font-weight: 700; color: #1e3a8a; margin-bottom: 0.3em; }
    .subtitle { text-align: center; font-size: 1.1em; color: #475569; margin-bottom: 1.5em; }
    .chat-bubble-user {
        background-color: #e2e8f0; color: #1e293b; padding: 10px 15px;
        border-radius: 15px; margin-bottom: 8px; margin-left: auto;
        width: fit-content; max-width: 70%;
    }
    .chat-bubble-ai {
        background-color: #1e3a8a; color: white; padding: 10px 15px;
        border-radius: 15px; margin-bottom: 8px; margin-right: auto;
        width: fit-content; max-width: 70%;
    }
    .footer {
        font-size: 0.8em; color: #64748b; text-align: center; margin-top: 3em;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown(f"<div class='title'>{html.escape(PERSONA['business_name'])} AI Voice Agent</div>", unsafe_allow_html=True)
st.markdown(f"<div class='subtitle'>{html.escape(PERSONA['tagline'])}</div>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown(f"### {PERSONA['business_name']}")
    if PERSONA["updates"]:
        st.markdown("#### Latest Updates")
        for update in PERSONA["updates"]:
            st.markdown(f"- {update}")
    st.markdown("---")
    st.markdown("**Powered by Haanji**, a Hinglish voice agent")
    st.markdown("**By:** Srinath Reddy Chitteti")

if "conversation" not in st.session_state:
    st.session_state.conversation = []
if "pending_input" not in st.session_state:
    st.session_state.pending_input = ""

def get_latest_update() -> str:
    updates = PERSONA["updates"]
    if not updates:
        return "Abhi koi naya update nahi hai. Team se confirm karke aapko batati hoon."
    return updates[datetime.now().day % len(updates)]

def generate_response(prompt: str) -> str:
    messages = [{"role": "system", "content": build_system_prompt(PERSONA)}]
    for u, a in st.session_state.conversation:
        messages.append({"role": "user", "content": u})
        messages.append({"role": "assistant", "content": a})
    messages.append({"role": "user", "content": prompt})
    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.8,
            max_tokens=250,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Sorry, something went wrong: {e}"

def speak_text(text: str) -> BytesIO | None:
    try:
        tts = gTTS(text=text, lang=PERSONA["tts_lang"], tld=PERSONA["tts_tld"])
        audio = BytesIO()
        tts.write_to_fp(audio)
        audio.seek(0)
        return audio
    except Exception:
        st.warning("Couldn't generate voice output.")
        return None

def listen_to_user() -> str:
    if not VOICE_AVAILABLE:
        st.warning("Voice input not available — install 'speech_recognition' and 'pyaudio'.")
        return ""
    try:
        recognizer = sr.Recognizer()
        mic = sr.Microphone()
        with mic as source:
            st.info("Listening... please speak now.")
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, phrase_time_limit=6)
        text = recognizer.recognize_google(audio, language="en-IN")
        st.success(f"You said: {text}")
        return text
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


def reply_to(text: str) -> str:
    """Answer update/progress questions locally, everything else with the LLM."""
    if any(word in text.lower() for word in UPDATE_KEYWORDS):
        return get_latest_update()
    return generate_response(text)


def bubble(text: str, role: str) -> None:
    """Render a chat bubble. Text is HTML-escaped so it cannot inject markup."""
    safe = html.escape(text).replace("\n", "<br>")
    st.markdown(f"<div class='chat-bubble-{role}'>{safe}</div>", unsafe_allow_html=True)


def handle_message(text: str) -> None:
    """Get a reply, store the exchange in session history and play it as audio."""
    bot_reply = reply_to(text)
    st.session_state.conversation.append((text, bot_reply))
    st.session_state.pending_input = ""
    audio_data = speak_text(bot_reply)
    if audio_data:
        st.audio(audio_data, format="audio/mp3")

col1, col2 = st.columns([4, 1])

with col1:
    user_input = st.text_input(
        "Type your message:",
        value=st.session_state.pending_input,
        placeholder="Enter your query here",
        key="text_input"
    )

with col2:
    if st.button("Speak"):
        spoken_text = listen_to_user()
        if spoken_text:
            st.session_state.pending_input = spoken_text
            st.session_state["trigger_send"] = True
            if hasattr(st, "rerun"):
                st.rerun()
            else:
                st.experimental_rerun()

if st.session_state.get("trigger_send"):
    # Voice input: the Speak button stored the transcript and re-ran the script.
    st.session_state["trigger_send"] = False
    if st.session_state.pending_input:
        handle_message(st.session_state.pending_input)

elif st.button("Send") and user_input.strip():
    handle_message(user_input.strip())

if st.session_state.conversation:
    st.markdown("---")
    st.markdown("### Conversation History")
    for user_msg, ai_msg in reversed(st.session_state.conversation):
        bubble(ai_msg, "ai")
        bubble(user_msg, "user")

st.markdown(f"<div class='footer'>{html.escape(PERSONA['business_name'])} | Powered by Haanji</div>", unsafe_allow_html=True)
