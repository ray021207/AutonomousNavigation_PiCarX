"""Wake -> goal -> recorded-map route preview. No actuator imports by design."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from src.mapping.semantic_map import SemanticMap
from src.navigation.planner import plan_goal
from src.voice.wake import WakeGate
from src.voice.speech import WhisperCLI
from src.voice.utterance import capture_utterance


class Assistant:
    def __init__(self, graph, start=None):
        self.graph, self.start = graph, start
        self.gate = WakeGate()
        self.pending = None

    def handle(self, transcript):
        event = self.gate.accept(transcript)
        if event.kind == "IGNORE":
            return None
        if event.kind == "STOP":
            self.pending = None
            return "Cancelled. No movement dispatched."
        if event.kind == "WAKE":
            self.pending = None
            return "Hello. Where would you like me to go?"
        self.pending = None
        if event.kind == "EXPLORE":
            return ("Exploration requested. I can rehearse it in simulation, but "
                    "live mapping and motor safety are not ready. Motors are disabled.")
        if event.kind == "INVALID":
            return "I did not understand. Please say Hello Iris and repeat."
        goal = event.goal
        plan = plan_goal(self.graph, self.start, goal)
        if plan.status == "PLANNED":
            self.pending = plan
            return f"Route preview to {goal.destination}: " + ", then ".join(plan.route) + ". Motors are disabled."
        if plan.status == "UNKNOWN_START":
            return "I do not know my current location. Please verify my starting viewpoint."
        if plan.status == "AMBIGUOUS":
            return "Multiple recorded locations match: " + ", ".join(plan.candidates) + ". Please choose a viewpoint."
        if plan.status == "UNKNOWN_DESTINATION":
            return f"I have not mapped {goal.destination}. I need a verified observation first."
        return "No confirmed route is available. Motors remain disabled."


def speak(text, silent=False, voice="en-us+f3"):
    """Synthesize before enabling the HAT amp, then play via the default sink."""
    print("IRIS:", text, flush=True)
    if silent:
        return True
    try:
        with tempfile.TemporaryDirectory() as folder:
            wav = str(Path(folder) / "response.wav")
            subprocess.run(["espeak-ng", "-v", voice, "-s", "150",
                            "-w", wav, "--", text], check=True, timeout=20)
            try:
                subprocess.run(["robot_hat", "speaker", "enable"],
                               check=True, timeout=10)
                subprocess.run(["paplay", wav], check=True, timeout=30)
            finally:
                # Disable even if enable/playback fails or is interrupted.
                subprocess.run(["robot_hat", "speaker", "disable"],
                               check=True, timeout=10)
        return True
    except (OSError, subprocess.SubprocessError) as exc:
        print("Speech output unavailable:", exc, flush=True)
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map", type=Path, default=Path("local_data/apartment/map.json"))
    p.add_argument("--start", help="Human-verified starting viewpoint for preview only")
    p.add_argument("--text", action="store_true", help="Terminal rehearsal without audio")
    p.add_argument("--executable")
    p.add_argument("--model")
    microphone = p.add_mutually_exclusive_group()
    microphone.add_argument("--device", type=int)
    microphone.add_argument("--alsa-device", help="ALSA PCM device, e.g. plughw:CARD=Device,DEV=0")
    p.add_argument("--show-transcript", action="store_true", help="Print recognized utterances locally for debugging")
    p.add_argument("--threshold", type=int, default=500)
    p.add_argument("--silent", action="store_true")
    p.add_argument("--voice", default="en-us+f3")
    p.add_argument("--speaker-test", action="store_true", help="Play a greeting only; no microphone or model needed")
    args = p.parse_args()
    if args.speaker_test:
        return 0 if speak("Hello. I am Iris. Where would you like me to go?", args.silent, args.voice) else 1
    graph = SemanticMap.load(args.map) if args.map.exists() else SemanticMap()
    assistant = Assistant(graph, args.start)
    if not args.text and not (args.executable and args.model):
        p.error("Audio mode requires --executable and --model")
    print("IRIS READY (route preview only). Say Hello Iris.", flush=True)
    try:
        if args.text:
            while True:
                transcript = input("> ")
                answer = assistant.handle(transcript)
                if answer:
                    speak(answer, True)
        else:
            recognizer = WhisperCLI(args.executable, args.model, timeout=30)
            with tempfile.TemporaryDirectory() as folder:
                wav = Path(folder) / "utterance.wav"
                while True:
                    wait = 12 if assistant.gate.awake else 15
                    if not capture_utterance(wav, device=args.device,
                                             alsa_device=args.alsa_device,
                                             threshold=args.threshold, wait_seconds=wait):
                        assistant.gate.reset()
                        continue
                    try:
                        transcript = recognizer.transcribe(wav)
                    finally:
                        wav.unlink(missing_ok=True)
                    if args.show_transcript:
                        print("Transcript:", transcript, flush=True)
                    answer = assistant.handle(transcript)
                    if answer:
                        speak(answer, args.silent, args.voice)
    except (KeyboardInterrupt, EOFError):
        print("IRIS stopped. No movement dispatched.")
    finally:
        assistant.pending = None


if __name__ == "__main__":
    raise SystemExit(main())
