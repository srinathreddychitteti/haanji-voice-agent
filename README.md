# Riverwood AI Voice Agent

[![CI](https://github.com/srinathreddychitteti/riverwood-ai-voice-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/srinathreddychitteti/riverwood-ai-voice-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

"Miss Riverwood" is a voice assistant prototype for a real-estate developer, built for the **Riverwood AI Voice Agent Internship Challenge**. You can talk to it or type, and it answers in friendly Hinglish (Hindi + English), remembers the conversation and reads its replies aloud.

## ✨ Features

- **Voice or text input:** speak through the microphone (Google Speech Recognition, `en-IN`) or type.
- **Hinglish replies:** GPT-4o-mini with a persona prompt about the Riverwood Estate township.
- **Spoken answers:** each reply is converted to audio with gTTS (Hindi voice).
- **Session memory:** the whole conversation is sent as context and shown as chat history.
- **Construction updates:** questions about "update", "construction" or "progress" get a simulated site-progress message without calling the LLM.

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

## ⚙️ Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | Yes | – | OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Chat model used for replies |

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The smoke tests run the app headlessly with Streamlit's `AppTest`, a fake API key and a stubbed TTS engine, so they need no network access.

## 🏗️ How it works

```
mic ─► SpeechRecognition ─┐
                          ├─► keyword check ─► construction update (local)
text box ─────────────────┘        │
                                   └─► GPT-4o-mini (persona + history) ─► reply
                                                                            │
                                                  chat history ◄────────────┤
                                                  gTTS audio  ◄─────────────┘
```

See [TECHNICAL_NOTE.md](TECHNICAL_NOTE.md) for the stack, cost estimate and possible improvements.

## 📄 License

Code: [MIT](LICENSE) © Srinath Reddy Chitteti. The Riverwood name and persona belong to Riverwood Projects LLP and are used here only for the challenge submission.
