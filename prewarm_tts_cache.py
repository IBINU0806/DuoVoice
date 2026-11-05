"""Explicit TTS cache warm-up from user text. Never substitutes dataset recordings."""
import argparse
import time
from tts.cosyvoice import StreamingTTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True)
    parser.add_argument("--lang", choices=["vi", "zh"], required=True)
    args = parser.parse_args()
    tts = StreamingTTS()
    started = time.perf_counter()
    audio = tts.synthesize_stream(args.text, args.lang)
    print(f"backend={tts.tts.last_backend}, samples={len(audio)}, measured_ms={(time.perf_counter()-started)*1000:.2f}")


if __name__ == "__main__":
    main()
