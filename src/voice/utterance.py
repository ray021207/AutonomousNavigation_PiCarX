"""Bounded local PCM utterance capture with energy gating, not neural VAD."""
import math
import os
import select
import subprocess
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


def _write_wav(path, data):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(data)


def _capture_alsa(path, alsa_device, segmenter, wait_seconds):
    """Use ALSA's plug device to convert hardware-native PCM to 16 kHz."""
    command = ["arecord", "-q", "-D", alsa_device, "-t", "raw",
               "-f", "S16_LE", "-r", str(RATE), "-c", "1"]
    with subprocess.Popen(command, stdout=subprocess.PIPE, bufsize=0) as process:
        try:
            deadline = time.monotonic() + wait_seconds
            pending = bytearray()
            fd = process.stdout.fileno()
            while (remaining := deadline - time.monotonic()) > 0:
                if not select.select([fd], [], [], remaining)[0]:
                    break
                chunk = os.read(fd, 4096)
                if not chunk:
                    raise RuntimeError("ALSA microphone stream ended unexpectedly")
                pending.extend(chunk)
                while len(pending) >= BLOCK * 2:
                    data = segmenter.feed(bytes(pending[:BLOCK * 2]))
                    del pending[:BLOCK * 2]
                    if data is not None:
                        _write_wav(path, data)
                        return True
            return False
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)


def capture_utterance(path, *, device=None, alsa_device=None, threshold=500, wait_seconds=15):
    if not math.isfinite(wait_seconds) or not 1 <= wait_seconds <= 60:
        raise ValueError("Invalid wait duration")
    if device is not None and alsa_device is not None:
        raise ValueError("Choose either PortAudio device or ALSA device")
    segmenter = Segmenter(threshold)
    if alsa_device is not None:
        return _capture_alsa(path, alsa_device, segmenter, wait_seconds)
    import sounddevice as sd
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
                _write_wav(path, data)
                return True
    return False
