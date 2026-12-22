"""Hardware-free frontier selection and bounded exploration rehearsal.

Grid cells must be independently mapped; this module does not estimate pose,
infer free space from images, or dispatch movement. A grid path is not a
car-compatible trajectory or a clearance certificate.
"""
from collections import deque
from dataclasses import dataclass
from src.navigation.local_grid import UNKNOWN, OccupancyGrid

NEIGHBORS = ((-1, 0), (0, -1), (0, 1), (1, 0))


@dataclass(frozen=True)
class FrontierPlan:
    status: str
    path: tuple = ()
    unknown_neighbors: int = 0


def select_frontier(grid, start, *, clearance_cells=0, excluded=()):
    """Choose nearest reachable observation stand-off, breaking ties by gain.

    Unknown cells never enter the path or clearance footprint. A frontier is
    adjacent to that footprint, not necessarily adjacent to its center.
    Map bounds are not treated as unknown. Gain is a heuristic, not visibility.
    """
    if not isinstance(grid, OccupancyGrid):
        raise TypeError("OccupancyGrid required")
    if type(clearance_cells) is not int or clearance_cells < 0:
        raise ValueError("Nonnegative integer clearance required")
    if not isinstance(start, tuple) or len(start) != 2 or any(type(v) is not int for v in start):
        raise ValueError("Integer (row, col) required")
    if not grid.can_traverse(*start, clearance_cells):
        return FrontierPlan("INVALID_START")

    excluded = set(excluded)
    parents = {start: None}
    depths = {start: 0}
    frontier = deque([start])
    options = []
    reach = clearance_cells + 1
    while frontier:
        cell = frontier.popleft()
        depth = depths[cell]
        if options and depth > options[0][0]:
            break
        r, c = cell
        perimeter = {
            (r + dr, c + dc)
            for offset in range(-clearance_cells, clearance_cells + 1)
            for dr, dc in ((-reach, offset), (reach, offset),
                           (offset, -reach), (offset, reach))
        }
        gain = sum(grid.in_bounds(y, x) and grid.rows[y][x] == UNKNOWN
                   for y, x in perimeter)
        if gain and cell not in excluded:
            options.append((depth, -gain, cell))
        for dr, dc in NEIGHBORS:
            nxt = (r + dr, c + dc)
            if nxt not in parents and grid.can_traverse(*nxt, clearance_cells):
                parents[nxt] = cell
                depths[nxt] = depth + 1
                frontier.append(nxt)

    if not options:
        has_unknown = any(UNKNOWN in row for row in grid.rows)
        return FrontierPlan("NO_REACHABLE_FRONTIER" if has_unknown else "MAP_KNOWN")
    _, neg_gain, cell = min(options)
    path = []
    while cell is not None:
        path.append(cell)
        cell = parents[cell]
    return FrontierPlan("OBSERVE" if len(path) == 1 else "PATH_PREVIEW",
                        tuple(reversed(path)), -neg_gain)


class ExplorationRehearsal:
    """One decision per new verified synthetic observation; no hardware API.

    A repeated map/pose after an observation excludes an exhausted stand-off.
    Map changes clear exclusions. Loss of pose, invalid start or explicit
    cancellation latch the session. Budget limits decisions, not motor time.
    """
    def __init__(self, *, max_decisions=100, clearance_cells=0):
        if type(max_decisions) is not int or max_decisions < 1:
            raise ValueError("Positive decision budget required")
        if type(clearance_cells) is not int or clearance_cells < 0:
            raise ValueError("Nonnegative integer clearance required")
        self.max_decisions = max_decisions
        self.clearance_cells = clearance_cells
        self.decisions = 0
        self.state = "READY"
        self.last_revision = -1
        self._map = None
        self._observed = None
        self._excluded = set()

    def cancel(self):
        self.state = "CANCELLED"

    def update(self, grid, pose, *, revision, pose_verified=False):
        if self.state not in ("READY", "ACTIVE"):
            return FrontierPlan(self.state)
        if pose_verified is not True:
            self.state = "LOCALIZATION_LOST"
            return FrontierPlan(self.state)
        if type(revision) is not int or revision <= self.last_revision:
            self.state = "STALE_OBSERVATION"
            return FrontierPlan(self.state)
        if self.decisions >= self.max_decisions:
            self.state = "BUDGET_EXHAUSTED"
            return FrontierPlan(self.state)
        self.last_revision = revision
        self.decisions += 1
        if grid.rows != self._map:
            self._excluded.clear()
        elif self._observed == pose:
            self._excluded.add(pose)
        self._map = grid.rows
        plan = select_frontier(grid, pose, clearance_cells=self.clearance_cells,
                               excluded=self._excluded)
        self._observed = pose if plan.status == "OBSERVE" else None
        self.state = "ACTIVE" if plan.status in ("OBSERVE", "PATH_PREVIEW") else plan.status
        return plan
