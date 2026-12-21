# Haanji

**A Hinglish voice agent for any business.**

[![CI](https://github.com/srinathreddychitteti/riverwood-ai-voice-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/srinathreddychitteti/riverwood-ai-voice-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A voice assistant prototype that any business can give its own name and facts. You can talk to it or type, and it answers in friendly Hinglish (Hindi + English), remembers the conversation and reads its replies aloud.

The business, its facts and its news updates come from a small JSON **persona** file, so the same app works for a builder, a clinic, a coaching centre or a shop. The demo persona is **GreenLeaf Homes**, a made-up real-estate developer.

## ✨ Features

- **Voice or text input:** speak through the microphone (Google Speech Recognition, `en-IN`) or type.
- **Hinglish replies:** GPT-4o-mini answers only from the persona's business facts and says so when it doesn't know.
- **Spoken answers:** each reply is converted to audio with gTTS (Hindi voice by default).
- **Session memory:** the whole conversation is sent as context and shown as chat history.
- **Latest updates:** questions about "update", "construction" or "progress" are answered from the persona's updates list without calling the LLM.

## 🚀 Quick start

```bash
git clone https://github.com/srinathreddychitteti/riverwood-ai-voice-agent.git
cd riverwood-ai-voice-agent
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install pyaudio              # optional, for microphone input
cp .env.example .env             # then add your OpenAI API key
streamlit run app.py
```

On macOS, install PortAudio before PyAudio (`brew install portaudio`). Without PyAudio the app still works with typed input.

## 🏢 Use it for your own business

Copy `personas/greenleaf-homes.json`, fill in your details and point `PERSONA_FILE` at it:

```json
{
  "assistant_name": "Riya",
  "business_name": "Sunrise Clinic",
  "tagline": "Namaste! Main Riya hoon, aapki kaise help karun?",
  "facts": "What you sell, where you are, timings, prices, contact details...",
  "updates": ["Naya doctor Monday se join kar rahe hain."],
  "tts_lang": "hi",
  "tts_tld": "co.in"
}
```

`assistant_name`, `business_name` and `facts` are required. Use `"tts_lang": "en"` with `"tts_tld": "co.in"` for an Indian-English voice.

## ⚙️ Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | Yes | – | OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Chat model used for replies |
| `PERSONA_FILE` | No | `personas/greenleaf-homes.json` | Business persona to load |

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The smoke tests run the app headlessly with Streamlit's `AppTest`, a fake API key and a stubbed TTS engine, so they need no network access.

## 🏗️ How it works

```
mic ─► SpeechRecognition ─┐
                          ├─► keyword check ─► latest update (from persona)
text box ─────────────────┘        │
                                   └─► GPT-4o-mini (persona facts + history) ─► reply
                                                                                 │
                                                  chat history ◄─────────────────┤
                                                  gTTS audio  ◄──────────────────┘
```

See [TECHNICAL_NOTE.md](TECHNICAL_NOTE.md) for the stack, cost estimate and possible improvements.

## 🤖 Agent skill

`skill/haanji/` packages the same idea as a SKILL.md skill for AI agents such as Claude Code, Codex and Cursor: the agent replies in Hinglish from your business facts and turns the reply into an MP3.

## 📄 License

[MIT](LICENSE) © Srinath Reddy Chitteti. GreenLeaf Homes is a fictional business used only as a demo.
