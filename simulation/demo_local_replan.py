from src.navigation.local_grid import OccupancyGrid
from src.navigation.local_planner import find_path


def show_grid(grid, start, goal, path):

    path_cells = set(path or [])

    for r, row in enumerate(grid.rows):

        line = []

        for c, cell in enumerate(row):

            position = (r, c)

            if cell != ".":
                line.append(cell)
            elif position == start:
                line.append("S")
            elif position == goal:
                line.append("G")
            elif position in path_cells:
                line.append("*")
            else:
                line.append(".")

        print(" ".join(line))


height = int(input("Map height: "))
width = int(input("Map width: "))

start = tuple(map(
    int, input("Start (row col): ").split()
))

goal = tuple(map(
    int, input("Goal (row col): ").split()
))

clearance = int(input("Clearance cells: "))

# Initially unobstructed synthetic environment
rows = ["." * width for _ in range(height)]

grid = OccupancyGrid(rows)

path = find_path(
    grid, start, goal, clearance
)

if path is None:
    print("No initial route exists.")
    raise SystemExit

print("\nOriginal planned route:")
show_grid(grid, start, goal, path)

print("\nPath:", path)

progress = int(input(
    "\nIndex of current position on path: "
))

if not 0 <= progress < len(path):
    raise ValueError("Invalid path index")

current = path[progress]

obstacle = tuple(map(
    int, input("New obstacle (row col): ").split()
))

r, c = obstacle

if not grid.in_bounds(r, c):
    raise ValueError("Obstacle is outside map")

print("\nUnexpected obstacle detected!")
print("Navigation paused.")

updated_rows = [list(row) for row in rows]

updated_rows[r][c] = "#"

updated_grid = OccupancyGrid([
    "".join(row) for row in updated_rows
])

new_path = find_path(
    updated_grid,
    current,
    goal,
    clearance
)

print("\nUpdated map:")

show_grid(
    updated_grid,
    current,
    goal,
    new_path
)

if new_path is None:
    print("\nNo alternative route. Remain stopped.")
else:
    print("\nAlternative route calculated!")
    print(new_path)

print("\nSimulation only. No motors activated.")