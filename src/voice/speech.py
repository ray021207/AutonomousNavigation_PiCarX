"""Local WAV recording and whisper.cpp transcription (no cloud uploads)."""
import argparse
import math
import subprocess
import tempfile
import wave
from pathlib import Path


def validate_wav(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(),
                wav.getcomptype()) != (1, 2, 16000, "NONE"):
            raise ValueError("Expected mono 16-bit PCM WAV at 16000 Hz")
        if not 0 < wav.getnframes() <= 60 * 16000:
            raise ValueError("Recording must be 0–60 seconds long")
        if len(wav.readframes(wav.getnframes())) != wav.getnframes() * 2:
            raise ValueError("Truncated WAV")


def record_wav(path, seconds=5, device=None):
    """Opt-in microphone recording. Optional sounddevice dependency."""
    if not math.isfinite(seconds) or not 0 < seconds <= 60:
        raise ValueError("Recording length must be 0–60 seconds")
    import sounddevice as sd
    # Use a raw PCM stream instead of needing numpy for audio.
    with sd.RawInputStream(samplerate=16000, channels=1,
                           dtype="int16", device=device) as stream:
        frames, overflow = stream.read(int(seconds * 16000))
        if overflow:
            raise RuntimeError("Audio overflow: re-record")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(bytes(frames))
    validate_wav(path)


class WhisperCLI:
    def __init__(self, executable, model_path, timeout=120):
        self.executable = str(executable)
        self.model_path = Path(model_path).resolve()
        if not self.model_path.is_file():
            raise FileNotFoundError(self.model_path)
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Timeout must be positive")
        self.timeout = timeout

    def transcribe(self, wav_path):
        validate_wav(wav_path)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "transcript"
            subprocess.run(
                [self.executable, "-m", str(self.model_path),
                 "-f", str(Path(wav_path).resolve()),
                 "-l", "en", "-otxt", "-of", str(output)],
                check=True, timeout=self.timeout, capture_output=True,
            )
            return output.with_suffix(".txt").read_text(
                encoding="utf-8"
            ).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    record = sub.add_parser("record")
    record.add_argument("wav", type=Path)
    record.add_argument("--seconds", type=float, default=5)
    record.add_argument("--device", type=int)
    transcribe = sub.add_parser("transcribe")
    transcribe.add_argument("wav", type=Path)
    transcribe.add_argument("--executable", required=True)
    transcribe.add_argument("--model", required=True)
    args = parser.parse_args()
    if args.command == "record":
        record_wav(args.wav, args.seconds, args.device)
        print("Recording saved locally:", args.wav)
    else:
        from src.voice.intent_parser import parse_command
        text = WhisperCLI(args.executable, args.model).transcribe(args.wav)
        print("Transcript:", text)
        print("Candidate goal:", parse_command(text))
        print("No movement dispatched.")


if __name__ == "__main__":
    main()
