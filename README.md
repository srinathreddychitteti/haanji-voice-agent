# Haanji

A Hinglish voice agent for any business.

[![CI](https://github.com/srinathreddychitteti/haanji-voice-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/srinathreddychitteti/haanji-voice-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Haanji answers customer questions the way a friendly front-desk person would: in Hinglish (Hindi and English mixed, in Roman script), out loud. Customers can speak or type. The agent replies only from facts you give it, remembers the conversation, and reads each reply aloud.

Each business is described in a small JSON persona file, so the same app works for a builder, a clinic, a coaching centre or a shop. The included demo persona, GreenLeaf Homes, is a fictional real-estate developer.

## Features

- **Voice or text input.** Speak through the microphone (Google Speech Recognition, `en-IN`) or type.
- **Hinglish replies grounded in your facts.** GPT-4o-mini answers only from the persona's business facts, says when it doesn't know, and doesn't invent prices or dates.
- **Spoken answers.** Every reply is turned into audio with gTTS, in a Hindi voice by default.
- **Conversation memory.** The full conversation is sent as context and shown as chat history.
- **Instant updates.** Questions about an "update", "construction" or "progress" are answered from the persona's updates list, with no model call.

## Quick start

Requires Python 3.11 or later and an OpenAI API key.

```bash
git clone https://github.com/srinathreddychitteti/haanji-voice-agent.git
cd haanji-voice-agent
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your OpenAI API key
streamlit run app.py
```

Microphone input also needs PyAudio:

```bash
pip install pyaudio              # macOS: run `brew install portaudio` first
```

Without PyAudio the app still works with typed input.

## Configuration

Set these in `.env`:

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | Yes | | OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Chat model used for replies |
| `PERSONA_FILE` | No | `personas/greenleaf-homes.json` | Persona to load, absolute or relative to the app folder |

## Using it for your own business

Copy `personas/greenleaf-homes.json`, fill in your details, and set `PERSONA_FILE` to the new file.

```json
{
  "assistant_name": "Riya",
  "business_name": "Sunrise Clinic",
  "tagline": "Namaste! Main Riya hoon, aapki kaise help karun?",
  "facts": "What you offer, where you are, timings, prices and contact details.",
  "updates": ["Naya doctor Monday se join kar rahe hain."],
  "tts_lang": "hi",
  "tts_tld": "co.in"
}
```

| Field | Required | Description |
|---|---|---|
| `assistant_name` | Yes | Name the assistant uses for itself |
| `business_name` | Yes | Shown in the page title, sidebar and footer |
| `facts` | Yes | Everything the assistant may say about the business |
| `tagline` | No | Line under the title |
| `updates` | No | Answers for update and progress questions; one is picked per day |
| `tts_lang` | No | gTTS language, `hi` (default) or `en` |
| `tts_tld` | No | gTTS accent domain, default `co.in` |

For an Indian-English voice, use `"tts_lang": "en"` with `"tts_tld": "co.in"`.

## How it works

```
microphone -> SpeechRecognition --+
                                  +--> mentions update/progress? --yes--> persona updates list
text box -------------------------+               |
                                                  no
                                                  v
                                   GPT-4o-mini (persona facts + conversation)
                                                  |
                                                  v
                                   reply --> chat history and gTTS audio
```

See [TECHNICAL_NOTE.md](TECHNICAL_NOTE.md) for the stack, a cost estimate and possible improvements.

## Project layout

```
app.py                      Streamlit app
personas/                   Business persona files (JSON)
skill/haanji/               The same agent packaged as a SKILL.md skill
tests/test_app.py           Headless smoke tests
TECHNICAL_NOTE.md           Stack, costs and roadmap
```

## Agent skill

`skill/haanji/` packages Haanji as a SKILL.md skill for AI coding agents such as Claude Code, Codex and Cursor. The agent writes a Hinglish reply from your business facts and turns it into an MP3, using ElevenLabs where available and gTTS otherwise.

## Development

```bash
pip install -r requirements-dev.txt
python -m pytest                 # tests
ruff check . && ruff format .    # lint and format
```

The tests run the app headlessly with Streamlit's `AppTest`, using a fake OpenAI client and a stubbed TTS engine, so they need no API key or network access. CI runs the linter and tests on Python 3.11 and 3.12. See [CONTRIBUTING.md](CONTRIBUTING.md) for commit and pull request conventions.

## Limitations

- Speech recognition and gTTS both use Google's online services, so voice features need internet access.
- Conversation memory lasts only for the browser session.
- Replies are only as accurate as the persona's facts. Keep them current.

## License

[MIT](LICENSE) © Srinath Reddy Chitteti. GreenLeaf Homes is a fictional business used only as a demo.
