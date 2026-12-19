import argparse
import tempfile
from pathlib import Path

from src.voice.speech import record_wav, WhisperCLI
from src.voice.intent_parser import parse_command
from src.voice.dialogue import DialogueManager
from src.voice.tts import TextToSpeech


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
    parser.add_argument("--max-attempts", type=int, default=3)

    args = parser.parse_args()

    recognizer = WhisperCLI(
        args.executable,
        args.model
    )

    iris = TextToSpeech(
        volume=80,
        rate=0
    )

    def listen():
        return listen_once(
            recognizer,
            args.seconds,
            args.device
        )

    dialogue = DialogueManager(
        speak=iris.speak,
        listen=listen,
        max_attempts=args.max_attempts
    )

    input("Press Enter to start a conversation with IRIS...")

    try:
        goal = dialogue.request_goal()

        print("\nFinal goal:", goal)

    except KeyboardInterrupt:
        print("\nConversation cancelled.")

    finally:
        print("No movement dispatched.")


if __name__ == "__main__":
    main()