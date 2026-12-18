"""Pure decision state machine to rehearse route progression offline.

A real low-level follower, watchdog, obstacle recovery, steering and reliable
pose/arrival verification are intentionally not connected to this module.
"""
from src.safety.controller import safe_forward_speed


class NavigationSession:
    def __init__(self, plan, goal):
        if plan.status != "PLANNED" or not plan.route:
            raise ValueError("A confirmed plan is required")
        self.goal = goal
        self.route = plan.route
        self.index = 0
        self.state = "ARRIVAL_PENDING" if len(self.route) == 1 else "READY"

    @property
    def next_viewpoint(self):
        if self.index + 1 < len(self.route):
            return self.route[self.index + 1]
        return None

    def start(self):
        if self.state != "READY":
            raise RuntimeError("Session cannot start")
        self.state = "NAVIGATING"

    def safety_decision(self, requested_speed, distance, age):
        if self.state != "NAVIGATING":
            return 0
        speed = safe_forward_speed(requested_speed, distance, age)
        if not speed:
            self.state = "BLOCKED"
        return speed

    def resume(self):
        if self.state != "BLOCKED":
            raise RuntimeError("Only a blocked session may resume")
        # Next decision must still have a fresh clear/slow reading.
        self.state = "NAVIGATING"

    def confirm_viewpoint(self, viewpoint, *, independently_verified=False):
        if self.state != "NAVIGATING" or independently_verified is not True:
            return False
        if viewpoint != self.next_viewpoint:
            self.state = "LOCALIZATION_LOST"
            return False
        self.index += 1
        self.state = "ARRIVAL_PENDING" if self.next_viewpoint is None else "NAVIGATING"
        return True

    def confirm_arrival(self, *, independently_verified=False):
        if self.state != "ARRIVAL_PENDING" or independently_verified is not True:
            return False
        self.state = "ARRIVED"
        return True

    @property
    def beep_requested(self):
        return self.state == "ARRIVED" and self.goal.beep_on_arrival

    def cancel(self):
        if self.state != "ARRIVED":
            self.state = "CANCELLED"
