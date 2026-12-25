"""
safety_validator.py

Independently validates a planned UAV route against grid bounds,
coordinate types, obstacle collisions, endpoints, and movement rules.
"""


def validate_path(
    path,
    start,
    goal,
    obstacles,
    grid_size=10,
    allow_diagonal=False,
):
    """
    Validate a UAV route independently of the planner.

    Returns:
        (is_safe: bool, message: str)
    """
    start = tuple(start)
    goal = tuple(goal)
    obstacle_set = {tuple(cell) for cell in obstacles}

    # Reject a missing or empty path.
    if not path:
        return False, "No path was provided."

    # Normalize every waypoint into a tuple.
    try:
        normalized_path = [tuple(point) for point in path]
    except (TypeError, ValueError):
        return False, "The planner returned an invalid route format."

    # Check every waypoint individually for format, type, bounds, and obstacles.
    for index, point in enumerate(normalized_path):
        if len(point) != 2:
            return False, f"Invalid waypoint format at index {index}: {point}"

        x, y = point

        # Reject Boolean values even though bool is a subclass of int.
        if (
            isinstance(x, bool)
            or isinstance(y, bool)
            or not isinstance(x, int)
            or not isinstance(y, int)
        ):
            return False, f"Waypoint coordinates must be integers: {point}"

        if not (0 <= x < grid_size and 0 <= y < grid_size):
            return False, f"Waypoint {index} is outside the grid: {point}."

        if point in obstacle_set:
            return False, f"Waypoint {index} intersects an obstacle: {point}."

    # Check that the route starts and ends at the required positions.
    if normalized_path[0] != start:
        return False, "The path does not start at the required position."

    if normalized_path[-1] != goal:
        return False, "The path does not end at the required goal."

    # Check that consecutive waypoints follow the active movement rule.
    for index in range(1, len(normalized_path)):
        previous = normalized_path[index - 1]
        current = normalized_path[index]

        dx = abs(current[0] - previous[0])
        dy = abs(current[1] - previous[1])

        if allow_diagonal:
            # Legal 8-direction move: dx and dy in {0, 1}, not (0, 0).
            if max(dx, dy) != 1:
                return False, (
                    f"Illegal 8-direction move from {previous} to {current}. "
                    "Each move must go one cell horizontally, vertically, or diagonally."
                )
        else:
            # Legal 4-direction move: change exactly one coordinate by 1.
            if dx + dy != 1:
                return False, (
                    f"Illegal 4-direction move from {previous} to {current}. "
                    "Each move must go one cell horizontally or vertically."
                )

    return True, "Path passed all safety checks."


# Test the validator independently when this file is executed.
if __name__ == "__main__":
    from path_planner import find_path

    start = (0, 0)
    goal = (9, 7)
    obstacles = [(2, 0), (2, 1), (2, 2)]

    for diagonal in (False, True):
        path = find_path(start, goal, obstacles, grid_size=10, allow_diagonal=diagonal)
        is_safe, message = validate_path(
            path=path,
            start=start,
            goal=goal,
            obstacles=obstacles,
            grid_size=10,
            allow_diagonal=diagonal,
        )
        mode = "8-direction (diagonal)" if diagonal else "4-direction"
        print(f"[{mode}] Moves: {len(path) - 1 if path else 'None'} | Safe: {is_safe} | {message}")