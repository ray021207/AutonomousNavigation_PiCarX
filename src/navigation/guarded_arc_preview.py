"""Bridge known-grid forward arc proposals to the motion preview guard.

The caller supplies verified pose/map evidence and proposed geometry. This is
not a real-world certification, SLAM backend or actuator interface. Synthetic
geometry must never be passed to live drive hardware.
"""
from dataclasses import dataclass
import math

from src.movement.preview_guard import MotionDecision, MotionRequest, STEERING_LIMIT_DEG
from src.navigation.arc_preview import Arc, candidates
from src.navigation.local_grid import OccupancyGrid


@dataclass(frozen=True)
class GuardedArc:
    decision: MotionDecision
    candidate: Arc | None = None


def preview_arc(guard, grid, *, row, col, heading_rad, goal_row, goal_col,
                resolution_m, wheelbase_m, length_m, clearance_cells,
                now, distance_cm, measured_at, pose_verified=False,
                map_verified=False):
    """Return one forward-only candidate and guard result; never sends commands.

    The goal is a local waypoint, not an arbitrary final room. The caller
    must replan if no progressive arc is available; no blind reversing.
    """
    arc = None
    if pose_verified is True and map_verified is True:
        try:
            if (isinstance(grid, OccupancyGrid) and
                    type(clearance_cells) is int and clearance_cells >= 0 and
                    grid.can_traverse(round(goal_row), round(goal_col), clearance_cells)):
                remaining = math.hypot(goal_row-row, goal_col-col)*resolution_m
                options = candidates(grid, row=row, col=col, heading_rad=heading_rad,
                                     goal_row=goal_row, goal_col=goal_col,
                                     resolution_m=resolution_m, wheelbase_m=wheelbase_m,
                                     length_m=length_m, clearance_cells=clearance_cells,
                                     steering_angles=(-STEERING_LIMIT_DEG, 0, STEERING_LIMIT_DEG))
                arc = next((a for a in options if a.goal_distance_m < remaining - 1e-9), None)
        except (ValueError, TypeError, OverflowError):
            # Invalid/unknown geometry yields no candidate and a latched stop.
            arc = None
    request = MotionRequest(15, arc.steering_deg if arc else 0, now)
    result = guard.evaluate(request, now=now, distance_cm=distance_cm,
                            measured_at=measured_at, pose_verified=pose_verified,
                            path_verified=arc is not None)
    # Retain the geometric proposal for diagnosis only; zero speed means no
    # executable proposal even if an arc was geometrically available.
    return GuardedArc(result, arc)
