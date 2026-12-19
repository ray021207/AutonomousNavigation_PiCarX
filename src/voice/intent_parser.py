"""Extract natural-language navigation goals without dispatching movement."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class NavigationGoal:
    action: str
    destination: str
    beep_on_arrival: bool = False


def normalize_text(text):
    text = " ".join(text.lower().split())
    text = text.replace("’", "'")
    return text.strip(" .!?")


def parse_command(text):

    if not isinstance(text, str):
        return None

    text = normalize_text(text)

    if not text:
        return None

    # Remove optional conversational prefixes.
    text = re.sub(r"^please\s+", "", text)

    text = re.sub(
        r"^(?:can you|could you|would you|will you|"
        r"i want you to|i need you to|"
        r"i would like you to)\s+",
        "",
        text
    )

    text = re.sub(r"^please\s+", "", text)
    text = re.sub(r"\s+please$", "", text)

    # Extract optional arrival action.
    beep_pattern = (
        r"\s+and\s+beep"
        r"(?:\s+(?:when you arrive|on arrival|"
        r"when you get there|when you reach it))?$"
    )

    beep_match = re.search(beep_pattern, text)

    beep_on_arrival = beep_match is not None

    if beep_match:
        text = text[:beep_match.start()].strip()

    # Recognize different expressions of the same intent.
    action_patterns = [
        (
            "find",
            r"^(?:go\s+(?:and\s+)?find|find|locate|"
            r"look for|search for|where is|where are|where's)\s+"
        ),
        (
            "go near",
            r"^(?:go near|move near|approach|get close to)\s+"
        ),
        (
            "go to",
            r"^(?:go to|navigate to|move to|head to)\s+"
        )
    ]

    action = None
    destination = None

    for canonical_action, pattern in action_patterns:

        match = re.match(pattern, text)

        if match:
            action = canonical_action
            destination = text[match.end():].strip()
            break

    if action is None or not destination:
        return None

    # Remove leading articles while preserving descriptions.
    destination = re.sub(
        r"^(?:the|a|an)\s+",
        "",
        destination
    ).strip()

    if not destination or destination in ("the", "a", "an"):
        return None

    return NavigationGoal(
        action=action,
        destination=destination,
        beep_on_arrival=beep_on_arrival
    )