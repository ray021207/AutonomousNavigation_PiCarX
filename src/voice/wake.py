"""Offline utterance gate; no motor API, no cloud, no wake-word model claim."""
import re
from dataclasses import dataclass
from src.voice.intent_parser import parse_command

_WAKE = re.compile(r"^(?:hello|hi)[\s,]+iris\b[\s,!.:;-]*", re.I)
_STOP = re.compile(r"^(?:(?:(?:hello|hi)[\s,]+)?iris[\s,]+)?(?:stop|cancel|emergency stop|stop moving|cancel navigation)[.!?]*$", re.I)


_EXPLORE = re.compile(
    r"^(?:please\s+)?(?:explore(?:\s+and\s+map)?|map)"
    r"(?:\s+(?:the|this|my))?\s+(?:apartment|room|living room|house|home)[.!?]*$",
    re.I,
)


@dataclass(frozen=True)
class Event:
    kind: str
    goal: object = None


class WakeGate:
    """One command per wake; stop always recognized, no fuzzy activation."""
    def __init__(self):
        self.awake = False

    def reset(self):
        self.awake = False

    def accept(self, text):
        if not isinstance(text, str):
            return Event("IGNORE")
        text = text.strip()
        if _STOP.fullmatch(text):
            self.reset()
            return Event("STOP")
        match = _WAKE.match(text)
        if match:
            self.awake = True
            text = text[match.end():].strip()
            if not text:
                return Event("WAKE")
        if not self.awake:
            return Event("IGNORE")
        self.reset()
        if _EXPLORE.fullmatch(text):
            return Event("EXPLORE")
        goal = parse_command(text)
        return Event("GOAL", goal) if goal else Event("INVALID")
