"""Проверка уровней без открытия окна pygame.

    python tools/level_test.py

Проверяет границы карты, спавн, уникальность предметов и достижимость
ключевых точек с учётом дверей.
"""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from World.Levels import LEVELS

FLOOR, WALL, RED_DOOR, BLUE_DOOR, EXIT, STAIRS = range(6)
DOOR_KEYS = {RED_DOOR: "key_red", BLUE_DOOR: "key_blue"}


def reachable_states(level: dict) -> set[tuple[int, int, frozenset[str]]]:
    start_x, start_y, _ = level["spawn"]
    start = (int(start_x), int(start_y), frozenset())
    visited = {start}
    queue = deque([start])
    grid = [list(map(int, row)) for row in level["grid"]]
    height, width = len(grid), len(grid[0])

    while queue:
        x, y, keys = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            tile = grid[ny][nx]
            if tile == WALL:
                continue
            required = DOOR_KEYS.get(tile)
            if required and required not in keys:
                continue
            next_keys = keys
            for item in level["items"]:
                if (int(item["x"]), int(item["y"])) == (nx, ny) and item["type"] == "key":
                    next_keys = keys | {item["id"]}
            state = (nx, ny, next_keys)
            if state not in visited:
                visited.add(state)
                queue.append(state)
    return visited


def check_level(index: int, level: dict) -> None:
    grid = level["grid"]
    assert grid, f"уровень {index}: пустая сетка"
    width = len(grid[0])
    assert all(len(row) == width for row in grid), f"уровень {index}: строки разной ширины"
    assert len(grid) > 2 and width > 2, f"уровень {index}: нет играбельной площади"

    for row in grid:
        assert row[0] in "14" and row[-1] in "14", f"уровень {index}: нет стены/выхода по бокам"
    assert set(grid[0]) == {"1"} and set(grid[-1]) == {"1"}, f"уровень {index}: открыт край карты"

    spawn_x, spawn_y, _ = level["spawn"]
    assert grid[int(spawn_y)][int(spawn_x)] == "0", f"уровень {index}: спавн внутри стены"

    ids = [item["id"] for item in level["items"]]
    assert len(ids) == len(set(ids)), f"уровень {index}: повторяющиеся id предметов"
    for item in level["items"]:
        x, y = int(item["x"]), int(item["y"])
        assert grid[y][x] in "023", f"уровень {index}: предмет {item['id']} в стене"

    states = reachable_states(level)
    for item in level["items"]:
        assert any((x, y) == (int(item["x"]), int(item["y"])) for x, y, _ in states), (
            f"уровень {index}: до предмета {item['id']} нельзя дойти"
        )

    target = STAIRS if index + 1 < len(LEVELS) else EXIT
    target_cells = {
        (x, y) for y, row in enumerate(grid) for x, value in enumerate(row) if value == str(target)
    }
    assert target_cells, f"уровень {index}: нет выхода {target}"
    assert any((x, y) in target_cells for x, y, _ in states), f"уровень {index}: выход недостижим"


def main() -> int:
    try:
        for index, level in enumerate(LEVELS):
            check_level(index, level)
            print(f"[OK] уровень {index}: {level['name']}")
    except AssertionError as error:
        print(f"[XX] {error}")
        return 1
    print("\nвсе уровни связны, предметы и выходы достижимы")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
