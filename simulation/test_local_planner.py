import random
from collections import deque

from src.navigation.local_grid import OccupancyGrid
from src.navigation.local_planner import find_path


def bfs_distance(grid, start, goal, clearance):

    if not grid.can_traverse(*start, clearance):
        return None

    if not grid.can_traverse(*goal, clearance):
        return None

    queue = deque([(start, 0)])
    visited = {start}

    while queue:

        current, distance = queue.popleft()

        if current == goal:
            return distance

        r, c = current

        for neighbor in [
            (r - 1, c),
            (r + 1, c),
            (r, c - 1),
            (r, c + 1)
        ]:

            if neighbor in visited:
                continue

            if grid.can_traverse(*neighbor, clearance):
                visited.add(neighbor)
                queue.append((neighbor, distance + 1))

    return None


rng = random.Random(42)

reachable = 0
unreachable = 0

for _ in range(100):

    height = rng.randint(6, 15)
    width = rng.randint(6, 15)

    rows = [
        "".join(
            rng.choices(
                [".", "#", "?"],
                weights=[85, 10, 5],
                k=width
            )
        )
        for _ in range(height)
    ]

    grid = OccupancyGrid(rows)

    start = (
        rng.randrange(height),
        rng.randrange(width)
    )

    goal = (
        rng.randrange(height),
        rng.randrange(width)
    )

    clearance = rng.randint(0, 1)

    path = find_path(
        grid, start, goal, clearance
    )

    expected = bfs_distance(
        grid, start, goal, clearance
    )

    if expected is None:

        assert path is None
        unreachable += 1

    else:

        assert path is not None
        assert path[0] == start
        assert path[-1] == goal
        assert len(path) - 1 == expected

        for cell in path:
            assert grid.can_traverse(*cell, clearance)

        for a, b in zip(path, path[1:]):
            assert (
                abs(a[0] - b[0])
                + abs(a[1] - b[1])
            ) == 1

        reachable += 1

print("All 100 path-planning tests passed!")
print("Reachable routes:", reachable)
print("Unreachable routes:", unreachable)