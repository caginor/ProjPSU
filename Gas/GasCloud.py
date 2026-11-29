"""Зелёный газ: волна, которая растекается по проходимым клеткам этажа и за `duration`
секунд заполняет их все.

Модуль не знает про pygame (рисует газ UI/GasOverlay.py), поэтому логику можно
проверить без окна: python tools/gas_test.py

Как это работает:
  * от клетки-источника считаем длину пути до каждой клетки (обход в ширину), то есть газ
    течёт по коридорам и через двери, а не сквозь стены;
  * фронт волны - число от 0 до (max_dist + FADE), оно растёт линейно со временем;
  * клетка в газу, когда фронт её перегнал; чем дальше он ушёл за неё, тем газ гуще (0..1).
"""
from collections import deque

from Models.Tiles import Tile

# Газ просачивается через пол и обычные двери. Стены, запертые двери (6) и выход (4) его держат.
GAS_PASSABLE = frozenset({Tile.Floor, Tile.Red_door, Tile.Blue_door, Tile.Stairs})

FADE = 4.0   # за сколько клеток позади фронта газ становится максимально густым


class GasCloud:
    def __init__(self, grid, source: tuple[float, float], duration: float) -> None:
        """grid - сетка уровня (как game_map.grid), source - клетка (x, y), откуда идёт газ,
        duration - за сколько секунд газ полностью захватит этаж."""
        if duration <= 0:
            raise ValueError(f"duration газа должен быть > 0, получено {duration!r}")
        self.duration = float(duration)
        self.elapsed = 0.0
        self.source = (int(source[0]), int(source[1]))
        self.dist = self._spread(grid, self.source)
        self.reach = max(self.dist.values()) + FADE   # на сколько клеток уходит фронт к концу таймера

    @staticmethod
    def _spread(grid, source: tuple[int, int]) -> dict[tuple[int, int], int]:
        height, width = len(grid), len(grid[0])
        sx, sy = source
        if not (0 <= sx < width and 0 <= sy < height) or grid[sy][sx] not in GAS_PASSABLE:
            raise ValueError(f"Источник газа {source} стоит не на проходимой клетке карты")

        dist = {source: 0}
        queue = deque([source])
        while queue:
            x, y = queue.popleft()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) in dist or not (0 <= nx < width and 0 <= ny < height):
                    continue
                if grid[ny][nx] in GAS_PASSABLE:
                    dist[(nx, ny)] = dist[(x, y)] + 1
                    queue.append((nx, ny))
        return dist

    # --- время ---------------------------------------------------------------------------

    def update(self, dt: float) -> None:
        if not self.captured:
            self.elapsed = min(self.elapsed + dt, self.duration)

    @property
    def progress(self) -> float:
        """0.0 - газа ещё нет, 1.0 - этаж захвачен."""
        return self.elapsed / self.duration

    @property
    def time_left(self) -> float:
        return max(self.duration - self.elapsed, 0.0)

    @property
    def captured(self) -> bool:
        return self.elapsed >= self.duration

    @property
    def front(self) -> float:
        return self.reach * self.progress

    # --- что в точке (x, y) --------------------------------------------------------------

    def density(self, x: float, y: float) -> float:
        """Густота газа в точке: 0 - чисто, 1 - максимум."""
        d = self.dist.get((int(x), int(y)))
        if d is None:
            return 0.0
        return max(0.0, min((self.front - d) / FADE, 1.0))

    def is_gassed(self, x: float, y: float) -> bool:
        return self.density(x, y) > 0.0

    def distance_to_front(self, x: float, y: float) -> float | None:
        """Сколько клеток пути осталось до того, как газ дойдёт до точки. 0 - уже в газу."""
        d = self.dist.get((int(x), int(y)))
        if d is None:
            return None
        return max(d - self.front, 0.0)
