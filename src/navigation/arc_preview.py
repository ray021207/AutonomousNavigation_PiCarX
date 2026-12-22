"""Forward-only constant-curvature path candidate evaluation on a known grid.
Geometry is illustrative until actual wheelbase, footprint and steering are measured.
No motor actuation or claim of swept-volume certification.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Arc:
    steering_deg: float
    points: tuple
    goal_distance_m: float


def candidates(grid, *, row, col, heading_rad, goal_row, goal_col,
               resolution_m, wheelbase_m, length_m, clearance_cells,
               steering_angles=(-25, -15, 0, 15, 25)):
    values = (row,col,heading_rad,goal_row,goal_col,resolution_m,wheelbase_m,length_m)
    if not all(isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x) for x in values):
        raise ValueError("Nonfinite geometry")
    if min(resolution_m,wheelbase_m,length_m) <= 0 or length_m/resolution_m > 100:
        raise ValueError("Invalid preview geometry")
    if not grid.can_traverse(round(row),round(col),clearance_cells):
        return ()
    result=[]
    # Heading zero points toward increasing column. Positive yaw turns toward
    # decreasing row. Check samples spaced no more than quarter cell.
    n=max(1,math.ceil(length_m/(resolution_m/4)))
    step=length_m/n
    for angle in steering_angles:
        if not math.isfinite(angle) or abs(angle)>45:
            raise ValueError("Steering candidate out of range")
        x,y,h=col,row,heading_rad
        pts=[(y,x)]
        valid=True
        k=math.tan(math.radians(angle))/wheelbase_m
        for _ in range(n):
            dtheta=step*k
            x += step/resolution_m*math.cos(h+dtheta/2)
            y -= step/resolution_m*math.sin(h+dtheta/2)
            h += dtheta
            # Conservative check around fractional position plus configured
            # clearance. Unknown and outside-map cells cannot be traversed.
            if any(not grid.can_traverse(r,c,clearance_cells)
                   for r in {math.floor(y),math.ceil(y)}
                   for c in {math.floor(x),math.ceil(x)}):
                valid=False
                break
            pts.append((y,x))
        if valid:
            result.append(Arc(angle,tuple(pts),math.hypot(goal_row-y,goal_col-x)*resolution_m))
    return tuple(sorted(result,key=lambda a:(a.goal_distance_m,abs(a.steering_deg))))
