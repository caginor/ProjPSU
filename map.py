"""Логика карты. Планировки и предметы лежат отдельно в World/Levels.py."""
import math

from World.Levels import LEVELS


class GameMap:
    def __init__(self) -> None:
        self.level_index: int = 0
        self.level_name: str = ""
        self.stairs_target: int | None = None
        self.gas_config: dict | None = None
        self.grid: list[list[int]] = []
        self.world_items: list[dict] = []
        self.height: int = 0
        self.width: int = 0
        self.load_level(0)

    def load_level(self, index: int) -> tuple[float, float, float]:
        """Загружает уровень по индексу и возвращает (x, y, angle) спавна игрока."""
        self.level_index = index
        data = LEVELS[index]
        self.level_name = data["name"]
        self.stairs_target = data.get("stairs_target")
        self.gas_config = data.get("gas")
        self.grid = [list(map(int, row)) for row in data["grid"]]
        self.height = len(self.grid)
        self.width = len(self.grid[0])
        self.world_items = [dict(item) for item in data["items"]]
        return data["spawn"]

    @staticmethod
    def get_level_name(index: int | None) -> str:
        if index is None or not 0 <= index < len(LEVELS):
            return ""
        return LEVELS[index]["name"]

    def get_tile(self, x: int, y: int) -> int:
        if 0 <= y < self.height and 0 <= x < self.width:
            return self.grid[y][x]
        return 1

    def is_blocked(self, x: float, y: float) -> bool:
        return self.get_tile(int(x), int(y)) != 0

    def get_stairs_landing(self) -> tuple[float, float, float] | None:
        """Точка перед жёлтой дверью текущего этажа.

        Игрок появляется в соседней клетке пола и смотрит от двери в комнату,
        чтобы после перехода не оказаться внутри двери.
        """
        for y, row in enumerate(self.grid):
            for x, tile in enumerate(row):
                if tile != 5:
                    continue
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    nx, ny = x + dx, y + dy
                    if self.get_tile(nx, ny) == 0:
                        return nx + 0.5, ny + 0.5, math.atan2(dy, dx)
        return None
