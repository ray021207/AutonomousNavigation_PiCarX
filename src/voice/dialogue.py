
class DialogueManager:

    def __init__(self, speak, listen, max_attempts=3):

        if not isinstance(max_attempts, int) or max_attempts < 1:
            raise ValueError("At least one attempt is required")

        self.speak = speak
        self.listen = listen
        self.max_attempts = max_attempts

    def request_goal(self):
        """
        Listen for a valid navigation goal.
        A recognized goal does not authorize movement.
        """

        self.speak("Hello. What would you like me to find?")

        for attempt in range(self.max_attempts):

            goal = self.listen()

            if goal is not None:

                self.speak(
                    f"I understood your destination. "
                    f"{goal.destination}."
                )

                return goal

            remaining = self.max_attempts - attempt - 1

            if remaining > 0:

                self.speak(
                    "Sorry, I did not understand that. "
                    "Could you repeat your command?"
                )

        self.speak(
            "I could not understand your request. "
            "Please try again later."
        )

        return None

    def report_search_result(self, destination, candidate_count):

        if candidate_count == 0:

            self.speak(
                f"I could not locate {destination} "
                "in the available observations."
            )

        elif candidate_count == 1:

            self.speak(
                f"I found a possible match for "
                f"{destination}. "
                "It needs verification."
            )

        else:

            self.speak(
                f"I found {candidate_count} possible matches "
                f"for {destination}. "
                "I need to verify them."
            )

    def report_blocked(self):

        self.speak(
            "My path is blocked. I have stopped."
        )

    def report_arrival(self, destination):

        self.speak(
            f"I have arrived near {destination}."
        )

    def report_low_battery(self):

        self.speak(
            "My battery is low. I need to recharge."
        )
