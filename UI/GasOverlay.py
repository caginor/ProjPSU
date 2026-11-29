"""Эффекты газа поверх 3D-вида: зелёная дымка, красный экран при удушье и таймер.

Рисуется после Scene.draw и до HUD-элементов поверх вида (прицел, мини-карта). Слои
создаются один раз в конструкторе, поэтому создавать после pygame.display.set_mode().
"""
import math

import pygame

from Colors.Color import Color
from Settings.Settings import settings
from UI.TextWriter import TextWriter

GAS_COLOR = (60, 220, 70)
SUFFOCATION_COLOR = (190, 0, 0)
MINIMAP_GAS_COLOR = (90, 255, 100)
TIMER_DANGER_SECONDS = 15        # последние секунды таймер краснеет и мигает


def _convert(surface: pygame.Surface, alpha: bool) -> pygame.Surface:
    if pygame.display.get_surface() is None:
        return surface
    return surface.convert_alpha() if alpha else surface.convert()


def _flat(color: tuple[int, int, int]) -> pygame.Surface:
    """Заливка цветом на весь 3D-вид (прозрачность задаётся при выводе)."""
    surface = pygame.Surface((settings.screen.Width, settings.screen.Game_height))
    surface.fill(color)
    return _convert(surface, alpha=False)


def _vignette(color: tuple[int, int, int]) -> pygame.Surface:
    """Цвет, сгущающийся к краям экрана (те же кольца, что в UI/Backgrounds.create_vignette)."""
    width, height = settings.screen.Width, settings.screen.Game_height
    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    chord_x, chord_y = width // 2, height // 2
    max_r = int((width ** 2 + height ** 2) ** 0.5 / 2)
    step = 20
    for radius in range(step, max_r + step, step):
        alpha = min(255, int(255 * (radius / max_r) ** 2))
        pygame.draw.circle(overlay, (*color, alpha), (chord_x, chord_y), radius, width=step)
    return _convert(overlay, alpha=True)


def tint_minimap_color(color: tuple[int, int, int], density: float) -> tuple[int, int, int]:
    """Цвет клетки мини-карты, подмешанный к зелёному газом нужной густоты."""
    amount = 0.35 + 0.5 * density
    return tuple(int(c + (g - c) * amount) for c, g in zip(color, MINIMAP_GAS_COLOR))


class GasOverlay:
    def __init__(self) -> None:
        self.green_flat = _flat(GAS_COLOR)
        self.green_vignette = _vignette(GAS_COLOR)
        self.red_flat = _flat(SUFFOCATION_COLOR)
        self.red_vignette = _vignette(SUFFOCATION_COLOR)

    @staticmethod
    def _blit(screen: pygame.Surface, layer: pygame.Surface, alpha: float) -> None:
        alpha = int(min(max(alpha, 0), 255))
        if alpha > 0:
            layer.set_alpha(alpha)
            screen.blit(layer, (0, 0))

    def draw(self, screen: pygame.Surface, density: float, proximity: float, suffocation: float) -> None:
        """density - густота газа вокруг игрока (0..1), proximity - как близко газ, пока он
        ещё не дошёл (0..1), suffocation - шкала удушья (0..1)."""
        seconds = pygame.time.get_ticks() / 1000

        if proximity > 0:                                    # газ близко: зеленеют края
            self._blit(screen, self.green_vignette, 170 * proximity)
        if density > 0:                                      # внутри газа: дымка по всему экрану
            wobble = 0.9 + 0.1 * math.sin(seconds * 1.7)
            self._blit(screen, self.green_flat, (30 + 90 * density) * wobble)

        if suffocation > 0:                                  # задыхаемся: экран краснеет и "бьётся"
            pulse = 0.5 + 0.5 * math.sin(seconds * (3 + 6 * suffocation))
            beat = 0.7 + 0.3 * pulse
            self._blit(screen, self.red_flat, 130 * suffocation * beat)
            self._blit(screen, self.red_vignette, 255 * min(1.0, suffocation * 1.5) * beat)

    def draw_timer(self, screen: pygame.Surface, time_left: float, captured: bool) -> None:
        """Плашка по центру сверху: сколько осталось до захвата этажа."""
        seconds = math.ceil(time_left)
        if captured:
            text, color = "Газ захватил этаж!", Color.Red
        else:
            text = f"Газ захватит этаж через {seconds // 60:02d}:{seconds % 60:02d}"
            blink_off = seconds <= TIMER_DANGER_SECONDS and int(pygame.time.get_ticks() / 400) % 2 == 1
            color = Color.Red if seconds <= TIMER_DANGER_SECONDS and not blink_off else Color.Green

        width, _ = TextWriter.get_font(34, True).size(text)
        panel = pygame.Surface((width + 40, 54), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 150))
        center_x = settings.screen.Width // 2
        screen.blit(panel, (center_x - panel.get_width() // 2, 14))
        TextWriter.draw_text(screen, text, (center_x, 14 + 27), 34, color, True, True)
