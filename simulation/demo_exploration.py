"""Synthetic oracle exploration, not a live robot or SLAM demonstration."""
from src.navigation.exploration import ExplorationRehearsal
from src.navigation.local_grid import OccupancyGrid

WORLD = (
    "############",
    "#.....#....#",
    "#..........#",
    "#.....#....#",
    "####.####.##",
    "#..........#",
    "#..........#",
    "############",
)


def run():
    # Perfect simulated local observation is intentionally unrealistic:
    # reveal center and four immediate neighbors. No hardware initialization.
    known = [["?" for _ in row] for row in WORLD]
    pose = (2, 2)
    session = ExplorationRehearsal(max_decisions=250)
    for revision in range(251):
        y, x = pose
        for dy, dx in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
            r, c = y + dy, x + dx
            if 0 <= r < len(WORLD) and 0 <= c < len(WORLD[0]):
                known[r][c] = WORLD[r][c]
        grid = OccupancyGrid(["".join(row) for row in known])
        plan = session.update(grid, pose, revision=revision, pose_verified=True)
        if plan.status == "PATH_PREVIEW":
            # Simulate one cardinal grid step only, never the full stale path.
            pose = plan.path[1]
            assert WORLD[pose[0]][pose[1]] == "."
        elif plan.status != "OBSERVE":
            print("Final state:", plan.status)
            break
    print("Decisions:", session.decisions)
    for row in known:
        print("".join(row))
    print("Synthetic oracle only. No motors initialized.")
    return known, session.state


if __name__ == "__main__":
    run()
