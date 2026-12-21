"""Turn a Hinglish reply into an MP3 with gTTS (Google Text-to-Speech).

Network use: sends the reply text to Google's text-to-speech endpoint
(translate.google.<tld>) to generate the audio. Nothing else is sent.

Usage:
    python speak.py "Namaste! Aapka swagat hai." --out reply.mp3
    python speak.py --file reply.txt --lang en --tld co.in
"""

import argparse
import io
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert reply text to an MP3.")
    parser.add_argument("text", nargs="?", help="Reply text to speak")
    parser.add_argument("--file", help="Read the reply text from this file instead")
    parser.add_argument("--out", default="reply.mp3", help="Output MP3 path")
    parser.add_argument("--lang", default="hi", help="gTTS language code (hi or en)")
    parser.add_argument("--tld", default="co.in", help="Google domain for the accent")
    args = parser.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            text = f.read().strip()
    else:
        text = (args.text or "").strip()
    if not text:
        print("No text given.", file=sys.stderr)
        return 1

    try:
        from gtts import gTTS
    except ImportError:
        print("gTTS is not installed. Run: pip install gTTS", file=sys.stderr)
        return 1

    buffer = io.BytesIO()
    try:
        gTTS(text=text, lang=args.lang, tld=args.tld).write_to_fp(buffer)
    except Exception as exc:  # network or service errors
        print(f"Could not make audio: {exc}", file=sys.stderr)
        return 1

    # Write only after the audio arrived, so a failure leaves no empty file.
    with open(args.out, "wb") as f:
        f.write(buffer.getvalue())

    print(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
