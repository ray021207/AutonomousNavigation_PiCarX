"""Resolve a typed goal against a saved map; print a plan only."""
import argparse
from src.mapping.semantic_map import SemanticMap
from src.voice.intent_parser import parse_command
from src.navigation.planner import plan_goal


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map", required=True)
    p.add_argument("--start", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--select", help="Explicitly select a matching recorded viewpoint")
    args = p.parse_args()
    goal = parse_command(args.command)
    print("Parsed goal:", goal)
    result = plan_goal(SemanticMap.load(args.map), args.start, goal,
                       selected_viewpoint=args.select)
    print("Plan status:", result.status)
    print("Candidates:", result.candidates)
    print("Route:", " -> ".join(result.route) or "(none)")
    print("Cost:", result.cost)
    print("Dry run only. No motor commands sent.")


if __name__ == "__main__":
    main()
