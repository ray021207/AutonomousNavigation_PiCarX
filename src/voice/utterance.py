"""Bounded local PCM utterance capture with energy gating, not neural VAD."""
import math
import struct
import time
import wave
from collections import deque

RATE = 16000
BLOCK = 320  # 20 ms


def rms(block):
    values = struct.unpack("<" + "h" * (len(block) // 2), block)
    return math.sqrt(sum(x*x for x in values) / len(values)) if values else 0


class Segmenter:
    def __init__(self, threshold=500, max_blocks=400, silence_blocks=30):
        if not 0 < threshold <= 32768 or not 10 <= max_blocks <= 1000 or not 1 <= silence_blocks < max_blocks:
            raise ValueError("Invalid segmentation settings")
        self.threshold = threshold
        self.max_blocks = max_blocks
        self.silence_blocks = silence_blocks
        self.pre = deque(maxlen=15)
        self.frames = []
        self.loud = self.quiet = 0

    def feed(self, block):
        if len(block) != BLOCK * 2:
            raise ValueError("Incomplete PCM block")
        loud = rms(block) >= self.threshold
        if not self.frames:
            self.pre.append(block)
            self.loud = self.loud + 1 if loud else 0
            if self.loud >= 3:
                self.frames = list(self.pre)
            return None
        self.frames.append(block)
        self.quiet = 0 if loud else self.quiet + 1
        if self.quiet >= self.silence_blocks or len(self.frames) >= self.max_blocks:
            data = b"".join(self.frames)
            self.frames.clear()
            self.pre.clear()
            self.loud = self.quiet = 0
            return data
        return None


def capture_utterance(path, *, device=None, threshold=500, wait_seconds=15):
    import sounddevice as sd
    if not math.isfinite(wait_seconds) or not 1 <= wait_seconds <= 60:
        raise ValueError("Invalid wait duration")
    segmenter = Segmenter(threshold)
    start = time.monotonic()
    # Stream closes before transcription or TTS, avoiding self-triggering.
    with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16",
                           blocksize=BLOCK, device=device) as stream:
        while time.monotonic() - start < wait_seconds:
            frames, overflow = stream.read(BLOCK)
            if overflow:
                raise RuntimeError("Microphone overflow")
            data = segmenter.feed(bytes(frames))
            if data is not None:
                with wave.open(str(path), "wb") as out:
                    out.setnchannels(1)
                    out.setsampwidth(2)
                    out.setframerate(RATE)
                    out.writeframes(data)
                return True
    return False
