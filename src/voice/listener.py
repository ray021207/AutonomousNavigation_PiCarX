import argparse
import tempfile
from pathlib import Path

from src.voice.speech import record_wav, WhisperCLI
from src.voice.intent_parser import parse_command


def listen_once(recognizer, seconds=5, device=None):

    with tempfile.TemporaryDirectory() as folder:

        audio_path = Path(folder) / "command.wav"

        print("Listening...")
        record_wav(audio_path, seconds, device)

        print("Transcribing...")
        transcript = recognizer.transcribe(audio_path)

        print("Transcript:", transcript)

        return parse_command(transcript)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--executable", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--device", type=int)

    args = parser.parse_args()

    recognizer = WhisperCLI(
        args.executable,
        args.model
    )

    input("Press Enter when ready to speak...")

    goal = listen_once(
        recognizer,
        args.seconds,
        args.device
    )

    if goal is None:
        print("Command not understood.")
    else:
        print("Navigation goal:", goal)

    print("No movement dispatched.")


if __name__ == "__main__":
    main()