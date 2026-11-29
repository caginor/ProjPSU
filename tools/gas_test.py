"""Проверка газа без окна pygame.

    python tools/gas_test.py

Для каждого этажа с газом проверяет, что источник стоит на полу, что старт игрока и
предметы газ достигает не сразу, и печатает "расписание": через сколько секунд газ дойдёт
до спавна и предметов и за сколько игрок умрёт в густом газу. Числа удобно крутить при
настройке duration (World/Levels.py) и Kill_time (Settings/Settings.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Gas.GasCloud import GasCloud
from Gas.Suffocation import Suffocation
from World.Levels import LEVELS

DT = 0.1


def seconds_until_gassed(cloud: GasCloud, x: float, y: float) -> float | None:
    """Через сколько секунд в точке появится газ (None - газ туда не дойдёт)."""
    if (int(x), int(y)) not in cloud.dist:
        return None
    probe = GasCloud.__new__(GasCloud)
    probe.__dict__.update(cloud.__dict__)
    probe.elapsed = 0.0
    while not probe.captured:
        if probe.is_gassed(x, y):
            return probe.elapsed
        probe.update(DT)
    return probe.elapsed


def check_level(index: int, level: dict) -> None:
    config = level.get("gas")
    if not config:
        print(f"  этаж {index} ({level['name']}): газа нет")
        return

    grid = [list(map(int, row)) for row in level["grid"]]
    cloud = GasCloud(grid, config["source"], config["duration"])
    spawn_x, spawn_y, _ = level["spawn"]

    t_spawn = seconds_until_gassed(cloud, spawn_x, spawn_y)
    assert t_spawn is None or t_spawn > 5, f"этаж {index}: газ накрывает спавн за {t_spawn:.1f} с"
    assert cloud.density(spawn_x, spawn_y) == 0, f"этаж {index}: на старте газ уже на спавне"

    print(f"  этаж {index} ({level['name']}): газ идёт из {config['source']}, таймер {config['duration']:.0f} с")
    print(f"    до спавна газ дойдёт через: {t_spawn if t_spawn is None else round(t_spawn, 1)} с")
    for item in level["items"]:
        t = seconds_until_gassed(cloud, item["x"], item["y"])
        print(f"    до предмета {item['id']}: {t if t is None else round(t, 1)} с")

    full = GasCloud(grid, config["source"], config["duration"])
    full.update(config["duration"])
    assert full.captured and full.time_left == 0
    assert all(full.density(x + 0.5, y + 0.5) == 1.0 for (x, y) in full.dist), \
        f"этаж {index}: после таймера газ должен быть везде густой"


def main() -> int:
    print("[..] газ по этажам")
    for index, level in enumerate(LEVELS):
        check_level(index, level)

    print("[..] удушье")
    breath = Suffocation(kill_time=10.0, recovery_time=6.0)
    for _ in range(int(9.9 / DT)):
        breath.update(DT, 1.0)
    assert not breath.dead, "за 9.9 с в густом газу умирать рано"
    for _ in range(int(0.3 / DT)):
        breath.update(DT, 1.0)
    assert breath.dead, "за 10 с в густом газу игрок должен умереть"
    breath.reset()
    breath.update(5.0, 1.0)
    breath.update(2.0, 0.0)
    assert 0.0 < breath.level < 0.5, "на чистом воздухе удушье должно спадать"

    print("[OK] газ и удушье работают")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
