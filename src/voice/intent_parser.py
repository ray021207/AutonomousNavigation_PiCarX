"""Extract a navigation goal; never dispatch movement here."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class NavigationGoal:
    action: str
    destination: str
    beep_on_arrival: bool = False


def parse_command(text):
    if not isinstance(text, str):
        return None

    text = " ".join(text.lower().split())
    text = text.strip(" .!?")

    pattern = r"(go to|go near|find) (.+?)( and beep)?"

    match = re.fullmatch(pattern, text)

    if match is None:
        return None

    action, destination, beep = match.groups()

    destination = re.sub(
        r"^(the|a|an)\s+", "", destination
    ).strip()

    if not destination or destination in ("the", "a", "an"):
        return None

    return NavigationGoal(
        action=action,
        destination=destination,
        beep_on_arrival=beep is not None
    )
