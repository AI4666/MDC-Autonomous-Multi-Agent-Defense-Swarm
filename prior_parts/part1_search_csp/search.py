import heapq
import math
import time

def manhattan(a, b):
    """Manhattan distance heuristic (L1 norm). Admissible for 4-directional grid."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def euclidean(a, b):
    """Euclidean distance heuristic (L2 norm). Admissible for any grid."""
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)

def octile(a, b):
    """Octile distance heuristic for grids allowing 8-directional movement."""
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)

def astar(grid, start, goal, heuristic=manhattan, return_stats=False):
    """
    A* search on a 2D grid.
    grid: 2D list where 0 = free space, 1 = obstacle.
    start: tuple (row, col)
    goal: tuple (row, col)
    heuristic: callable (node, goal) -> float
    return_stats: if True, returns (path, cost, stats_dict)
                  if False, returns (path, cost) for backward-compatibility.
    """
    start_time = time.perf_counter()
    nodes_expanded = 0
    nodes_generated = 0
    counter = 0

    open_list = []
    h_start = heuristic(start, goal)
    heapq.heappush(open_list, (h_start, 0, counter, start, [start]))
    nodes_generated += 1

    # Track best known cost to reach each node
    g_costs = {start: 0}
    visited = set()

    while open_list:
        f, g, _, node, path = heapq.heappop(open_list)

        if node == goal:
            runtime_ms = (time.perf_counter() - start_time) * 1000.0
            stats = {
                "nodes_expanded": nodes_expanded,
                "nodes_generated": nodes_generated,
                "cost": g,
                "path_length": len(path),
                "runtime_ms": runtime_ms,
                "algorithm": "A*"
            }
            if return_stats:
                return path, g, stats
            return path, g

        if node in visited:
            continue
        visited.add(node)
        nodes_expanded += 1

        x, y = node
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < len(grid) and 0 <= ny < len(grid[0]) and grid[nx][ny] == 0:
                neighbor = (nx, ny)
                new_g = g + 1
                if neighbor not in g_costs or new_g < g_costs[neighbor]:
                    g_costs[neighbor] = new_g
                    counter += 1
                    f_val = new_g + heuristic(neighbor, goal)
                    heapq.heappush(open_list, (f_val, new_g, counter, neighbor, path + [neighbor]))
                    nodes_generated += 1

    runtime_ms = (time.perf_counter() - start_time) * 1000.0
    stats = {
        "nodes_expanded": nodes_expanded,
        "nodes_generated": nodes_generated,
        "cost": float("inf"),
        "path_length": 0,
        "runtime_ms": runtime_ms,
        "algorithm": "A*"
    }
    if return_stats:
        return None, float("inf"), stats
    return None, float("inf")

def greedy_best_first(grid, start, goal, heuristic=manhattan, return_stats=False):
    """
    Greedy Best-First Search on a 2D grid.
    Evaluates nodes purely on h(n).
    return_stats: if True, returns (path, cost, stats_dict)
                  if False, returns (path, cost).
    """
    start_time = time.perf_counter()
    nodes_expanded = 0
    nodes_generated = 0
    counter = 0

    open_list = []
    h_start = heuristic(start, goal)
    heapq.heappush(open_list, (h_start, 0, counter, start, [start]))
    nodes_generated += 1
    visited = set()

    while open_list:
        h, g, _, node, path = heapq.heappop(open_list)

        if node == goal:
            runtime_ms = (time.perf_counter() - start_time) * 1000.0
            stats = {
                "nodes_expanded": nodes_expanded,
                "nodes_generated": nodes_generated,
                "cost": g,
                "path_length": len(path),
                "runtime_ms": runtime_ms,
                "algorithm": "Greedy Best-First"
            }
            if return_stats:
                return path, g, stats
            return path, g

        if node in visited:
            continue
        visited.add(node)
        nodes_expanded += 1

        x, y = node
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < len(grid) and 0 <= ny < len(grid[0]) and grid[nx][ny] == 0:
                neighbor = (nx, ny)
                if neighbor not in visited:
                    counter += 1
                    h_val = heuristic(neighbor, goal)
                    heapq.heappush(open_list, (h_val, g + 1, counter, neighbor, path + [neighbor]))
                    nodes_generated += 1

    runtime_ms = (time.perf_counter() - start_time) * 1000.0
    stats = {
        "nodes_expanded": nodes_expanded,
        "nodes_generated": nodes_generated,
        "cost": float("inf"),
        "path_length": 0,
        "runtime_ms": runtime_ms,
        "algorithm": "Greedy Best-First"
    }
    if return_stats:
        return None, float("inf"), stats
    return None, float("inf")
