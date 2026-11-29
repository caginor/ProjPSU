"""Логика карты. Планировки и предметы лежат отдельно в World/Levels.py."""

from World.Levels import LEVELS


class GameMap:
    def __init__(self) -> None:
        self.level_index: int = 0
        self.level_name: str = ""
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
        self.grid = [list(map(int, row)) for row in data["grid"]]
        self.height = len(self.grid)
        self.width = len(self.grid[0])
        self.world_items = [dict(item) for item in data["items"]]
        return data["spawn"]

    def has_next_level(self) -> bool:
        return self.level_index + 1 < len(LEVELS)

    def get_tile(self, x: int, y: int) -> int:
        if 0 <= y < self.height and 0 <= x < self.width:
            return self.grid[y][x]
        return 1

    def is_blocked(self, x: float, y: float) -> bool:
        return self.get_tile(int(x), int(y)) != 0
