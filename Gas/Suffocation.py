"""Удушье игрока: шкала 0..1. Растёт, пока игрок в газу, и спадает на чистом воздухе.

Шкала 1.0 - игрок умер. От шкалы зависит краснота экрана (UI/GasOverlay.py).
Без pygame и без settings: время смерти и восстановления приходят параметрами.
"""


class Suffocation:
    def __init__(self, kill_time: float, recovery_time: float) -> None:
        """kill_time - секунд в самом густом газе до смерти, recovery_time - секунд на чистом
        воздухе, чтобы шкала упала с 1.0 до 0."""
        self.kill_time = kill_time
        self.recovery_time = recovery_time
        self.level = 0.0

    def update(self, dt: float, density: float) -> None:
        """density - густота газа вокруг игрока (0..1); 0 - дышит нормально."""
        if density > 0:
            self.level += density * dt / self.kill_time
        else:
            self.level -= dt / self.recovery_time
        self.level = max(0.0, min(self.level, 1.0))

    @property
    def dead(self) -> bool:
        return self.level >= 1.0

    def reset(self) -> None:
        self.level = 0.0
