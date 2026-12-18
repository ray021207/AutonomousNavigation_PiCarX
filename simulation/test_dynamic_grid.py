import random

from src.navigation.local_grid import OccupancyGrid


rng = random.Random(42)
checks = 0

for map_number in range(30):

    height = rng.randint(5, 12)
    width = rng.randint(5, 12)

    rows = [
        "".join(
            rng.choices(
                [".", "#", "?"],
                weights=[80, 15, 5],
                k=width
            )
        )
        for _ in range(height)
    ]

    grid = OccupancyGrid(rows)

    unsafe_cells = [
        (r, c)
        for r in range(height)
        for c in range(width)
        if rows[r][c] != "."
    ]

    for clearance in range(3):
        for r in range(height):
            for c in range(width):

                boundary_distance = min(
                    r, c, height - 1 - r, width - 1 - c
                )

                obstacle_distance = min(
                    (
                        max(abs(r - ur), abs(c - uc))
                        for ur, uc in unsafe_cells
                    ),
                    default=float("inf")
                )

                expected = (
                    boundary_distance >= clearance
                    and obstacle_distance > clearance
                )

                actual = grid.can_traverse(
                    r, c, clearance
                )

                assert actual == expected, (
                    f"Failed: map {map_number}, "
                    f"cell {(r, c)}, clearance {clearance}"
                )

                checks += 1

print(f"All {checks} traversal checks passed across 30 maps!")