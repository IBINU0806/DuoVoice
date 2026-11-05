"""Explicit real offline TTS integration; not run by test discovery."""
from pathlib import Path
import numpy as np
import soundfile as sf
from tts.cosyvoice import StreamingTTS


def main():
    tts = StreamingTTS()
    tts.tts.cache_enabled = False
    output = Path(__file__).resolve().parent / ".system_generated" / "tts_checks"
    output.mkdir(parents=True, exist_ok=True)
    for lang, text in [("vi", "Kiểm tra giọng nói tiếng Việt."), ("zh", "测试真实中文语音。")]:
        audio = tts.synthesize_stream(text, lang)
        assert len(audio) and np.isfinite(audio).all()
        sf.write(output / f"{lang}.wav", audio, 24000)
        print(lang, tts.tts.last_backend, len(audio), "samples")


if __name__ == "__main__":
    main()
