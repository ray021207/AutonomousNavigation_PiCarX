FREE = "."
OCCUPIED = "#"
UNKNOWN = "?"


class OccupancyGrid:

    def __init__(self, rows):
        self.rows = tuple(rows)

        if not self.rows or not self.rows[0]:
            raise ValueError("Grid cannot be empty")

        self.height = len(self.rows)
        self.width = len(self.rows[0])

        for row in self.rows:
            if len(row) != self.width:
                raise ValueError("Grid must be rectangular")

            if any(cell not in (FREE, OCCUPIED, UNKNOWN)
                   for cell in row):
                raise ValueError("Invalid grid cell")

    def in_bounds(self, row, col):
        return (
            0 <= row < self.height
            and 0 <= col < self.width
        )

    def can_traverse(self, row, col, clearance_cells=0):

        if not isinstance(clearance_cells, int):
            raise ValueError("Clearance must be an integer")

        if clearance_cells < 0:
            raise ValueError("Clearance cannot be negative")

        for r in range(
            row - clearance_cells,
            row + clearance_cells + 1
        ):
            for c in range(
                col - clearance_cells,
                col + clearance_cells + 1
            ):
                if not self.in_bounds(r, c):
                    return False

                if self.rows[r][c] != FREE:
                    return False

        return True