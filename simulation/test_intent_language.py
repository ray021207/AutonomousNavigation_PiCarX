import unittest

from src.voice.intent_parser import parse_command


class NaturalLanguageTests(unittest.TestCase):

    def test_natural_commands(self):

        cases = [
            ("Find my white bottle", "find", "my white bottle", False),

            ("Can you go find my chair?",
             "find", "my chair", False),

            ("Could you please locate my green water bottle?",
             "find", "my green water bottle", False),

            ("Where is my yoga mat?",
             "find", "my yoga mat", False),

            ("I want you to go to the bedroom.",
             "go to", "bedroom", False),

            ("Navigate to the kitchen and beep when you arrive.",
             "go to", "kitchen", True),

            ("Can you approach the dining table?",
             "go near", "dining table", False),

            ("Please look for my blue backpack.",
             "find", "my blue backpack", False),

            ("Would you go to the bathroom?",
             "go to", "bathroom", False),

            ("Find my purple elephant-shaped cushion.",
             "find", "my purple elephant-shaped cushion", False),

            ("Please go near the bookshelf and beep on arrival.",
             "go near", "bookshelf", True),
        ]

        for command, action, destination, beep in cases:

            with self.subTest(command=command):

                goal = parse_command(command)

                self.assertIsNotNone(goal)
                self.assertEqual(goal.action, action)
                self.assertEqual(goal.destination, destination)
                self.assertEqual(goal.beep_on_arrival, beep)

                print(f"PASS: {command}")

    def test_invalid_commands(self):

        cases = [
            "",
            "Hello",
            "How are you?",
            "Can you tell me a joke?",
            "Stop",
            "Go to",
            None
        ]

        for command in cases:

            with self.subTest(command=command):

                self.assertIsNone(parse_command(command))

                print(f"PASS: Rejected {command!r}")


if __name__ == "__main__":
    unittest.main(verbosity=2)