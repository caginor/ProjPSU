"""Кадр 3D-вида одной командой: пол/потолок -> стены -> виньетка.

Прицел, HUD, FPS и мини-карту рисует Game (через GameElementDrawer человека 3), сюда они
не входят. Создавать после pygame.display.set_mode(): фон и виньетка конвертируются под экран.
"""
import pygame

from Raycasting.RayCaster import RayCaster
from Raycasting.SpriteDrawer import SpriteDrawer
from UI.Backgrounds import create_background, create_vignette


class Scene:
    def __init__(self) -> None:
        self.background = create_background()
        self.vignette = create_vignette()

    def draw(self, screen: pygame.Surface, player, game_map, textures) -> None:
        screen.blit(self.background, (0, 0))
        z_buffer = RayCaster.cast_rays(screen, player, game_map, textures)
        screen.set_clip((0, 0, screen.get_width(), self.background.get_height()))
        SpriteDrawer.draw_sprites(screen, player, game_map.world_items, z_buffer, textures)
        screen.set_clip(None)
        screen.blit(self.vignette, (0, 0))