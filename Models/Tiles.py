"""Контракт клеток карты - общий для человека 1 (рендер, коллизии) и человека 2 (карта, игра).

Карта - сетка чисел: game_map.get_tile(x, y) -> int. Всё, что не Floor, твёрдое: через это
не ходит игрок, и рейкастер рисует это как стену. Какой текстурой - решает TILE_TEXTURES.
DOORS - клетки, с которыми можно взаимодействовать по E.

Менять только по договорённости обоих: добавили тип клетки - добавьте текстуру в
Settings.textures.Paths и (если с ней можно взаимодействовать) в DOORS.
"""
from enum import IntEnum


class Tile(IntEnum):
    Floor = 0          # пол
    Wall = 1           # стена
    Red_door = 2       # красная дверь (нужен key_red)
    Blue_door = 3      # синяя дверь (нужен key_blue)
    Exit = 4           # выход на улицу (нужен противогаз)
    Stairs = 5         # лестница на следующий уровень списка LEVELS
    LockedDoor = 6


TILE_TEXTURES = {
    Tile.Wall: "wall",
    Tile.Red_door: "door_red",
    Tile.Blue_door: "door_blue",
    Tile.Exit: "exit",
    Tile.Stairs: "stairs",
    Tile.LockedDoor: "door_locked",
}

DOORS = frozenset({Tile.Red_door, Tile.Blue_door, Tile.Exit, Tile.Stairs, Tile.LockedDoor})
