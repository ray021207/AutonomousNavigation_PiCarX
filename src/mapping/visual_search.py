"""Rank recorded views with a supplied vision-model interface.

Scores are candidates for human confirmation and not a localization guarantee.
"""
from dataclasses import dataclass
from pathlib import Path
import math


@dataclass(frozen=True)
class ViewCandidate:
    viewpoint: str
    image: str
    similarity: float


def rank_views(semantic_map, map_directory, query, matcher):
    root = Path(map_directory).resolve()
    query = query.strip()
    if not query:
        raise ValueError("Blank search query")
    ranked = []
    for node in semantic_map.nodes.values():
        best = None
        for relative in node.images:
            path = (root / relative).resolve()
            if not path.is_relative_to(root):
                raise ValueError("Image path escapes map directory")
            if not path.is_file():
                raise FileNotFoundError(path)
            matches = matcher.match(path, [query])
            for item in matches:
                if item.query == query and math.isfinite(item.similarity):
                    candidate = ViewCandidate(node.id, relative, item.similarity)
                    if best is None or candidate.similarity > best.similarity:
                        best = candidate
        if best is not None:
            ranked.append(best)
    return tuple(sorted(ranked, key=lambda x: (-x.similarity, x.viewpoint)))
