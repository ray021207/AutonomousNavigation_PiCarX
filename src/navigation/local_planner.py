import heapq


def heuristic(current, goal):
    return (
        abs(current[0] - goal[0])
        + abs(current[1] - goal[1])
    )


def find_path(grid, start, goal, clearance_cells=0):

    if not grid.can_traverse(*start, clearance_cells):
        return None

    if not grid.can_traverse(*goal, clearance_cells):
        return None

    queue = [(heuristic(start, goal), 0, start)]

    costs = {start: 0}
    parents = {start: None}

    directions = [
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1)
    ]

    while queue:

        _, current_cost, current = heapq.heappop(queue)

        if current_cost != costs[current]:
            continue

        if current == goal:

            path = []

            while current is not None:
                path.append(current)
                current = parents[current]

            return path[::-1]

        for dr, dc in directions:

            neighbor = (
                current[0] + dr,
                current[1] + dc
            )

            if not grid.can_traverse(
                *neighbor, clearance_cells
            ):
                continue

            new_cost = current_cost + 1

            if new_cost < costs.get(
                neighbor, float("inf")
            ):

                costs[neighbor] = new_cost
                parents[neighbor] = current

                priority = (
                    new_cost
                    + heuristic(neighbor, goal)
                )

                heapq.heappush(
                    queue,
                    (priority, new_cost, neighbor)
                )

    return None