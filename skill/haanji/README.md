# Haanji: Hinglish Voice Agent skill

Makes your AI agent answer customer questions in warm, short Hinglish (Hindi and English
mixed, in Roman script) and turn each reply into an MP3 voice note.

## What's inside

- `SKILL.md`: instructions the agent follows.
- `references/hinglish-style.md`: tone and wording rules, with examples.
- `references/persona-template.md`: template for the business name, facts and updates.
- `examples/greenleaf-homes.md`: a filled-in example for a fictional builder.
- `scripts/speak.py`: free text-to-speech fallback using gTTS.

## Requirements

- Facts about the business you want the agent to speak for.
- For audio, either the ElevenLabs tool on Agensi, or Python with `pip install gTTS`.

## Network use

`scripts/speak.py` sends only the reply text to Google's text-to-speech service
(translate.google.co.in by default) to create the MP3. Nothing else is sent.

## Example

> Customer: 2 BHK ka price kya hai?
>
> Agent: Namaste ji! 2 BHK flats 48 lakh se start hote hain, aur home loan mein bhi hum help karte hain. Kya aap is weekend site visit karna chahenge?

Source and the full Streamlit app: https://github.com/srinathreddychitteti/haanji-voice-agent
