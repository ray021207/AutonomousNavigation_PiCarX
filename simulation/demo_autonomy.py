"""A clearly synthetic end-to-end planning and safety rehearsal."""
from src.mapping.semantic_map import SemanticMap
from src.navigation.planner import plan_goal
from src.navigation.session import NavigationSession
from src.voice.intent_parser import parse_command
from src.movement.controller import MovementController
from simulation.simulated_motor import SimulatedMotor


def main():
    graph = SemanticMap()
    graph.add_viewpoint("v1", ["entry"])
    graph.add_viewpoint("v2", ["shared living and dining space"])
    graph.add_viewpoint("v3", ["yellow raincoat", "coat rack"])
    graph.connect("v1", "v2", cost=1, confirmed=True)
    graph.connect("v2", "v3", cost=1, confirmed=True)
    goal = parse_command("Find the yellow raincoat and beep")
    plan = plan_goal(graph, "v1", goal)
    print("SYNTHETIC DEMO: no real map, camera, or motor")
    print("Goal:", goal)
    print("Plan:", plan)
    session = NavigationSession(plan, goal)
    motor = SimulatedMotor()
    movement = MovementController(motor)
    session.start()
    try:
        # Real historical sonar samples, synthetic age and route feedback.
        for distance in (74.88, 23.30, 15.82):
            speed = session.safety_decision(20, distance, 0.1)
            movement.move_forward(speed, distance, 0.1)
            print(f"Distance={distance:.2f}, state={session.state}")
        assert session.state == "BLOCKED"
        movement.stop()
        print("Simulating operator-confirmed clearance and explicit resume")
        session.resume()
        for viewpoint in ("v2", "v3"):
            speed = session.safety_decision(20, 74.92, 0.1)
            movement.move_forward(speed, 74.92, 0.1)
            movement.stop()
            assert session.confirm_viewpoint(viewpoint, independently_verified=True)
            print("Synthetic viewpoint confirmation:", viewpoint)
        assert not session.beep_requested
        assert session.confirm_arrival(independently_verified=True)
        print("Arrival:", session.state)
        if session.beep_requested:
            print("[SIMULATED BEEP]")
    finally:
        movement.stop()
        if session.state != "ARRIVED":
            session.cancel()


if __name__ == "__main__":
    main()
