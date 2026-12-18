"""Plan over confirmed directed graph edges. Does not issue motor commands."""
from dataclasses import dataclass
import heapq
import math
from src.mapping.semantic_map import normalize
from src.voice.intent_parser import NavigationGoal


@dataclass(frozen=True)
class PlanResult:
    status: str
    route: tuple[str, ...] = ()
    candidates: tuple[str, ...] = ()
    cost: float | None = None


def shortest_path(graph, start, end, blocked=()):
    start, end = normalize(start), normalize(end)
    if start not in graph.nodes or end not in graph.nodes:
        raise KeyError("Unknown viewpoint")
    blocked = set(blocked)
    queue = [(0.0, start, (start,))]
    best = {start: 0.0}
    while queue:
        cost, node, path = heapq.heappop(queue)
        if cost != best[node]:
            continue
        if node == end:
            return path, cost
        for edge in graph.neighbors(node):
            if (edge.source, edge.target) in blocked:
                continue
            new_cost = cost + edge.cost
            if math.isfinite(new_cost) and new_cost < best.get(edge.target, math.inf):
                best[edge.target] = new_cost
                heapq.heappush(queue, (new_cost, edge.target, path + (edge.target,)))
    return (), None


def plan_goal(graph, start, goal, *, selected_viewpoint=None, blocked=()):
    if not isinstance(goal, NavigationGoal) or goal.action not in ("go to", "go near", "find"):
        return PlanResult("INVALID_GOAL")
    if not isinstance(start, str) or not start.strip() or normalize(start) not in graph.nodes:
        return PlanResult("UNKNOWN_START")
    if not isinstance(goal.destination, str) or not goal.destination.strip():
        return PlanResult("INVALID_GOAL")
    candidates = graph.match(goal.destination)
    if not candidates:
        return PlanResult("UNKNOWN_DESTINATION")
    # Selection may disambiguate recorded labels; visual suggestions first need
    # an independently verified label or an explicit map update.
    if selected_viewpoint is not None:
        if selected_viewpoint not in candidates:
            return PlanResult("INVALID_SELECTION", candidates=candidates)
        target = selected_viewpoint
    elif len(candidates) != 1:
        return PlanResult("AMBIGUOUS", candidates=candidates)
    else:
        target = candidates[0]
    path, cost = shortest_path(graph, start, target, blocked)
    if not path:
        return PlanResult("UNREACHABLE", candidates=candidates)
    return PlanResult("PLANNED", path, candidates, cost)
