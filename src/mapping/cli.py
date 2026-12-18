"""Build or query a guided map of privately stored viewpoints."""
import argparse
from pathlib import Path
from src.mapping.semantic_map import SemanticMap
from src.mapping.visual_search import rank_views


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    add = sub.add_parser("add")
    add.add_argument("id")
    add.add_argument("--label", action="append", default=[])
    add.add_argument("--image", action="append", default=[])
    add.add_argument("--note", default="")
    connect = sub.add_parser("connect")
    connect.add_argument("source")
    connect.add_argument("target")
    connect.add_argument("--cost", type=float, default=1)
    connect.add_argument("--confirmed", action="store_true")
    sub.add_parser("show")
    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--clip-model")
    args = parser.parse_args()
    if args.command == "init":
        if args.map.exists():
            raise FileExistsError(args.map)
        SemanticMap().save(args.map)
        return
    graph = SemanticMap.load(args.map)
    if args.command == "add":
        graph.add_viewpoint(args.id, args.label, args.image, args.note)
        graph.save(args.map)
    elif args.command == "connect":
        graph.connect(args.source, args.target, args.cost, confirmed=args.confirmed)
        graph.save(args.map)
    elif args.command == "show":
        import json
        print(json.dumps(graph.to_dict(), indent=2))
    else:
        print("Recorded label matches:", graph.match(args.query))
        if args.clip_model:
            from src.perception.vision import ClipMatcher
            matcher = ClipMatcher(args.clip_model)
            for candidate in rank_views(graph, args.map.parent, args.query, matcher):
                print(candidate)
            print("Visual candidates require confirmation. No movement dispatched.")


if __name__ == "__main__":
    main()
