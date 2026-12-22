"""Bounded offline OWLv2 search of previously recorded observations only."""
import argparse
from pathlib import Path
from src.mapping.semantic_map import SemanticMap
from src.mapping.visual_search import rank_views


def search(graph, root, query, matcher, max_views=8):
    count = sum(len(node.images) for node in graph.nodes.values())
    if count > max_views:
        raise ValueError(f"{count} recorded views exceeds {max_views}; select a smaller map for this slow model")
    return rank_views(graph, root, query, matcher)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map",type=Path,required=True)
    p.add_argument("--model",default="models/owlv2")
    p.add_argument("--query",required=True)
    p.add_argument("--max-views",type=int,default=8,choices=range(1,17))
    args=p.parse_args()
    graph=SemanticMap.load(args.map)
    if not any(n.images for n in graph.nodes.values()):
        print("No recorded views.")
        return
    if sum(len(n.images) for n in graph.nodes.values()) > args.max_views:
        p.error("Map exceeds view budget; choose a subset")
    from src.perception.owlv2_matcher import OwlV2Matcher
    matcher=OwlV2Matcher(args.model,threshold=.20)
    for c in search(graph,args.map.parent,args.query,matcher,args.max_views):
        print(c)
    print("Candidate evidence only. No physical location or motion verified.")


if __name__=="__main__":
    main()
