import math
import pygame

from Assets.AssetLoader import AssetLoader
from Gas.GasCloud import GasCloud
from Gas.Suffocation import Suffocation
from InventoryHandler.InventoryHandler import InventoryHandler
from Player.Player import Player
from Settings.Settings import settings
from Raycasting.Scene import Scene
from UI.Door import Door, Side
from UI.GasOverlay import GasOverlay, tint_minimap_color
from UI.GameElementDrawer import GameElementDrawer
from UI.ScreenWriter import ScreenWriter
from map import GameMap


class Game:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.running = True
        self.won = False
        self.dead = False

        self.assets = AssetLoader.load_assets()
        InventoryHandler.initialize(self.assets)

        self.game_map = GameMap()
        spawn_x, spawn_y, spawn_angle = self.game_map.load_level(0)
        self.player = Player(x=spawn_x, y=spawn_y, angle=spawn_angle)
        self.screen_writer = ScreenWriter(screen)
        self.drawer = GameElementDrawer(screen, self.clock)

        self.door = Door(self.assets["door_anim"])
        self.scene = Scene()

        self.unlocked_doors: set[tuple[int, int, int]] = set()
        self.status_message = self.game_map.level_name
        self.status_timer = 4.0
        self.door_hint = ""

        # Газ: у каждого этажа своё облако (создаётся при первом входе на этаж)
        self.gas_clouds: dict[int, GasCloud | None] = {}
        self.gas: GasCloud | None = None
        self.suffocation = Suffocation(settings.gas.Kill_time, settings.gas.Recovery_time)
        self.gas_overlay = GasOverlay()
        self.gas_density = 0.0       # густота газа вокруг игрока (для эффектов)
        self.gas_proximity = 0.0     # 0..1: как близко газ, пока он не дошёл
        self._in_gas = False
        self._warned = False
        self._enter_level_gas()

    def _enter_level_gas(self) -> None:
        """Берёт газ текущего этажа. Создаётся при первом заходе; пока игрок на другом
        этаже, газ здесь стоит и продолжает с того же места, когда игрок вернётся."""
        index = self.game_map.level_index
        if index not in self.gas_clouds:
            config = self.game_map.gas_config
            self.gas_clouds[index] = (
                GasCloud(self.game_map.grid, config["source"], config["duration"]) if config else None
            )
        self.gas = self.gas_clouds[index]
        self._in_gas = False
        self._warned = False

    def _set_status(self, text: str, duration: float = 3.5) -> None:
        self.status_message = text
        self.status_timer = duration

    def _get_door_in_front(self) -> tuple[int, int, int] | None:
        cos_a = math.cos(self.player.angle)
        sin_a = math.sin(self.player.angle)

        for i in range(1, 18):
            dist = i * 0.1
            tx = int(self.player.x + cos_a * dist)
            ty = int(self.player.y + sin_a * dist)
            tile = self.game_map.get_tile(tx, ty)
            if tile in (2, 3, 4, 5):
                return tx, ty, tile
            if tile == 1:
                break
        return None

    def _update_door_prompt(self) -> None:
        door_info = self._get_door_in_front()
        if not door_info:
            self.door_hint = ""
            return

        tx, ty, tile = door_info
        is_unlocked = (self.game_map.level_index, tx, ty) in self.unlocked_doors

        if tile == 2:
            if is_unlocked or "key_red" in self.player.keys:
                self.door_hint = "Нажмите [E], чтобы пройти через красную дверь"
            else:
                self.door_hint = "Закрыто: нужен Красный ключ"
        elif tile == 3:
            if is_unlocked or "key_blue" in self.player.keys:
                self.door_hint = "Нажмите [E], чтобы пройти через синюю дверь"
            else:
                self.door_hint = "Закрыто: нужен Синий ключ"
        elif tile == 4:
            if self.player.has_mask:
                self.door_hint = "Нажмите [E], чтобы сбежать из ПГНИУ!"
            else:
                self.door_hint = "Выход закрыт: нужен противогаз (уголь, марля, бутылка)"
        elif tile == 5:
            target_name = self.game_map.get_level_name(self.game_map.stairs_target)
            if target_name:
                self.door_hint = f"Нажмите [E], чтобы перейти: {target_name}"
            else:
                self.door_hint = "Переход между этажами закрыт"

    def _pass_through_door(self, tx: int, ty: int) -> None:
        """Переносит игрока на противоположную сторону двери (tx, ty), оставляя её на карте."""
        self.unlocked_doors.add((self.game_map.level_index, tx, ty))

        dx = (tx + 0.5) - self.player.x
        dy = (ty + 0.5) - self.player.y

        if abs(dx) >= abs(dy):
            step = 1.0 if dx > 0 else -1.0
            new_x, new_y = tx + 0.5 + step, ty + 0.5
        else:
            step = 1.0 if dy > 0 else -1.0
            new_x, new_y = tx + 0.5, ty + 0.5 + step

        if not self.game_map.is_blocked(new_x, new_y):
            self.player.x = new_x
            self.player.y = new_y

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r and self.dead:
                    self._restart()
                elif event.key == pygame.K_e and not self.won and not self.dead and not self.door.active:
                    self._interact()

    def _interact(self) -> None:
        door_info = self._get_door_in_front()
        if not door_info:
            return

        tx, ty, tile = door_info
        is_unlocked = (self.game_map.level_index, tx, ty) in self.unlocked_doors

        if tile == 2:
            if is_unlocked or "key_red" in self.player.keys:
                self.door.start(lambda x=tx, y=ty: self._pass_through_door(x, y), Side.Dir_left)
            else:
                self._set_status("Нужен Красный ключ!")
        elif tile == 3:
            if is_unlocked or "key_blue" in self.player.keys:
                self.door.start(lambda x=tx, y=ty: self._pass_through_door(x, y), Side.Dir_right)
            else:
                self._set_status("Нужен Синий ключ!")
        elif tile == 4:
            if self.player.has_mask:
                self.door.start(self._win_game, Side.Dir_left)
            else:
                self._set_status("Без противогаза наружу нельзя!")
        elif tile == 5:
            target = self.game_map.stairs_target
            if self.game_map.get_level_name(target):
                # Лестница между этажами переключает уровень сразу: анимация
                # открытия двери здесь не нужна.
                self._go_to_floor(target)
            else:
                self._set_status("Переход между этажами закрыт")

    def _go_to_floor(self, target: int) -> None:
        """Мгновенный переход через жёлтую дверь в обе стороны, без анимации.

        Этаж назначения и его точка выхода определены данными уровня, поэтому
        одна и та же дверь ведёт туда и обратно.
        """
        spawn_pose = self.game_map.load_level(target)
        landing = self.game_map.get_stairs_landing()
        self.player.set_pose(*(landing or spawn_pose))
        self._enter_level_gas()
        self._set_status(self.game_map.level_name, 4.0)

    def _win_game(self) -> None:
        self.won = True

    def _check_item_pickups(self) -> None:
        for item in self.game_map.world_items:
            if item["collected"]:
                continue
            dist = math.hypot(self.player.x - item["x"], self.player.y - item["y"])
            if dist < 0.6:
                item["collected"] = True
                if item["type"] == "key":
                    self.player.keys.add(item["id"])
                    name = settings.keys.Names[item["id"]][0]
                    self._set_status(f"Подобран: {name}")
                else:
                    self.player.inventory.add(item["id"])
                    name = settings.items.Names[item["id"]]
                    self._set_status(f"Подобран компонент: {name}")
                    if {"coal", "gauze", "bottle"}.issubset(self.player.inventory):
                        self.player.has_mask = True
                        self._set_status("Противогаз собран! Ищи зелёный выход!", 5.0)

    def update(self, dt: float) -> None:
        self.door.update(dt)

        if self.status_timer > 0:
            self.status_timer -= dt
            if self.status_timer <= 0:
                self.status_message = ""

        if self.won or self.dead or self.door.active:
            self.door_hint = ""
            return

        self.player.update(dt, self.game_map)
        self._check_item_pickups()
        self._update_gas(dt)
        self._update_door_prompt()
        InventoryHandler.update(self.player.inventory, self.player.keys)

    def _update_gas(self, dt: float) -> None:
        """Газ растёт, игрок дышит или задыхается; на 100% удушья - смерть."""
        if self.gas is None:
            self.gas_density = self.gas_proximity = 0.0
            self.suffocation.update(dt, 0.0)
            return

        self.gas.update(dt)
        protected = settings.gas.Mask_protects and self.player.has_mask
        px, py = self.player.x, self.player.y

        self.gas_density = 0.0 if protected else self.gas.density(px, py)
        gap = None if protected else self.gas.distance_to_front(px, py)
        warning = settings.gas.Warning_distance
        self.gas_proximity = 0.0 if gap is None else max(0.0, 1.0 - gap / warning)

        self.suffocation.update(dt, self.gas_density)
        if self.suffocation.dead:
            self.dead = True

        in_gas = self.gas_density > 0
        if in_gas and not self._in_gas:
            self._set_status("Газ! Вы задыхаетесь - уходите из зелёной зоны!", 3.0)
        elif self._in_gas and not in_gas and not protected:
            self._set_status("Вы вышли из газа", 2.0)
        self._in_gas = in_gas

        if gap is not None and 0 < gap < warning and not self._warned:
            self._set_status("Газ приближается!", 2.5)
            self._warned = True
        elif gap is None or gap > warning + 2:
            self._warned = False

    def _restart(self) -> None:
        """Новая партия после смерти: инвентарь, ключи, двери, газ и этаж - с нуля."""
        self.player.reset()
        self.unlocked_doors.clear()
        self.gas_clouds.clear()
        self.suffocation.reset()
        self.gas_density = self.gas_proximity = 0.0
        self.dead = False
        spawn = self.game_map.load_level(0)
        self.player.set_pose(*spawn)
        self._enter_level_gas()
        InventoryHandler.update(self.player.inventory, self.player.keys)
        self._set_status(self.game_map.level_name, 4.0)

    def _draw_minimap(self) -> None:
        tile_px = 14
        margin = 20
        map_w = self.game_map.width * tile_px
        offset_x = settings.screen.Width - map_w - margin
        offset_y = margin

        bg = pygame.Surface((map_w + 8, self.game_map.height * tile_px + 8), pygame.SRCALPHA)
        bg.fill((10, 10, 15, 180))
        self.screen.blit(bg, (offset_x - 4, offset_y - 4))

        tile_colors = {
            0: (45, 48, 55),
            1: (130, 135, 145),
            2: (220, 60, 60),
            3: (60, 120, 240),
            4: (70, 210, 90),
            5: (225, 185, 55),
        }

        for y in range(self.game_map.height):
            for x in range(self.game_map.width):
                tile = self.game_map.get_tile(x, y)
                rect = pygame.Rect(offset_x + x * tile_px, offset_y + y * tile_px, tile_px - 1, tile_px - 1)
                color = tile_colors.get(tile, (80, 80, 80))
                if self.gas is not None:
                    density = self.gas.density(x + 0.5, y + 0.5)
                    if density > 0:
                        color = tint_minimap_color(color, density)
                pygame.draw.rect(self.screen, color, rect)

        for item in self.game_map.world_items:
            if not item["collected"]:
                ix = int(offset_x + item["x"] * tile_px)
                iy = int(offset_y + item["y"] * tile_px)
                pygame.draw.circle(self.screen, (255, 220, 70), (ix, iy), 3)

        px = int(offset_x + self.player.x * tile_px)
        py = int(offset_y + self.player.y * tile_px)
        pygame.draw.circle(self.screen, (255, 255, 255), (px, py), 4)
        look_x = int(px + math.cos(self.player.angle) * 10)
        look_y = int(py + math.sin(self.player.angle) * 10)
        pygame.draw.line(self.screen, (255, 255, 100), (px, py), (look_x, look_y), 2)

    def draw(self) -> None:
        if self.door.blackout:
            self.screen.fill((0, 0, 0))
        else:
            self.drawer.draw_hud(self.player, self.status_message, self.door_hint)
            self.scene.draw(self.screen, self.player, self.game_map, self.assets)
            self.gas_overlay.draw(self.screen, self.gas_density, self.gas_proximity, self.suffocation.level)

            self.drawer.draw_crosshair()
            self.drawer.draw_fps()
            self._draw_minimap()
            if self.gas is not None:
                self.gas_overlay.draw_timer(self.screen, self.gas.time_left, self.gas.captured)

        self.door.draw(self.screen)
        if self.won:
            self.screen_writer.draw_win_screen()
        elif self.dead:
            self.screen_writer.draw_death_screen()

        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(settings.screen.FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.draw()