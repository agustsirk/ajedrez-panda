# -*- coding: utf-8 -*-
"""
Arte procedural 2x supersampled para Ajedrez Panda (720x720).
Genera las 12 piezas de ajedrez Panda (Blancas: Pandas Gigantes Bambú-Jade,
Negras: Pandas Sombra Rubí-Oro), avatares con expresiones, hojas de bambú y marcos.
100% Pygame CPU, cero archivos externos requeridos.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple
import pygame


def _palette(color: str) -> dict:
    if color == "w":
        return {
            "fur": (248, 248, 242),
            "fur_shade": (222, 224, 214),
            "patch": (28, 32, 38),
            "muzzle": (255, 255, 252),
            "eye": (255, 255, 255),
            "pupil": (24, 28, 34),
            "cheek": (246, 152, 162),
            "outline": (26, 30, 34),
            "rim": (255, 255, 255),
            "base": (236, 232, 214),
            "base_dark": (188, 184, 166),
            "accent": (58, 174, 100),      # Jade bambú
            "accent_dark": (34, 118, 64),
            "gold": (248, 206, 74),
            "gold_dark": (186, 138, 32),
            "gem": (78, 224, 142),
        }
    return {
        "fur": (54, 58, 72),
        "fur_shade": (36, 40, 52),
        "patch": (16, 18, 24),
        "muzzle": (238, 216, 178),
        "eye": (255, 224, 118),
        "pupil": (20, 16, 22),
        "cheek": (224, 96, 102),
        "outline": (246, 206, 104),       # Borde dorado sutil para que brille en casillas oscuras
        "rim": (16, 18, 24),
        "base": (36, 40, 52),
        "base_dark": (20, 22, 30),
        "accent": (206, 56, 68),          # Rubí imperial
        "accent_dark": (134, 28, 38),
        "gold": (252, 204, 78),
        "gold_dark": (176, 124, 26),
        "gem": (255, 92, 104),
    }


def _draw_pedestal(surf: pygame.Surface, pal: dict, y_bot: int, half_w: int, h: int) -> None:
    cx = surf.get_width() // 2
    # Sombra suave bajo la pieza
    sh = pygame.Surface((half_w * 2 + 16, 20), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 75), (0, 0, half_w * 2 + 16, 20))
    surf.blit(sh, (cx - half_w - 8, y_bot - 8))

    # Base inferior redondeada
    r1 = pygame.Rect(cx - half_w, y_bot - h, half_w * 2, h)
    pygame.draw.rect(surf, pal["base_dark"], r1, border_radius=10)
    r2 = pygame.Rect(cx - half_w + 4, y_bot - h, half_w * 2 - 8, max(8, h - 6))
    pygame.draw.rect(surf, pal["base"], r2, border_radius=8)
    # Franja de color del equipo
    stripe = pygame.Rect(cx - half_w + 8, y_bot - h + 4, half_w * 2 - 16, 6)
    pygame.draw.rect(surf, pal["accent"], stripe, border_radius=3)
    # Contorno exterior
    pygame.draw.rect(surf, pal["outline"], r1, width=3, border_radius=10)


def _draw_panda_head(
    surf: pygame.Surface,
    pal: dict,
    cx: int,
    cy: int,
    rad: int,
    mood: str = "happy",
    ear_scale: float = 1.0,
) -> None:
    # Orejas redondas
    er = max(6, int(rad * 0.38 * ear_scale))
    ex_off = int(rad * 0.72)
    ey_off = int(rad * 0.66)
    for sx in (-1, 1):
        pygame.draw.circle(surf, pal["outline"], (cx + sx * ex_off, cy - ey_off), er + 3)
        pygame.draw.circle(surf, pal["patch"], (cx + sx * ex_off, cy - ey_off), er)
        pygame.draw.circle(surf, pal["accent"], (cx + sx * ex_off, cy - ey_off), max(3, er // 3))

    # Cabeza principal (ligeramente ovalada, adorable)
    head_rect = pygame.Rect(cx - int(rad * 1.06), cy - int(rad * 0.94), int(rad * 2.12), int(rad * 1.88))
    pygame.draw.ellipse(surf, pal["outline"], head_rect.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["fur"], head_rect)

    # Sombra inferior de la cara
    shade_rect = pygame.Rect(cx - int(rad * 0.94), cy + int(rad * 0.15), int(rad * 1.88), int(rad * 0.72))
    pygame.draw.ellipse(surf, pal["fur_shade"], shade_rect)

    # Hocico claro (hace que los Pandas Sombra también sean súper expresivos)
    muz_rect = pygame.Rect(cx - int(rad * 0.48), cy + int(rad * 0.04), int(rad * 0.96), int(rad * 0.68))
    pygame.draw.ellipse(surf, pal["muzzle"], muz_rect)

    # Manchas de ojos características del panda
    eye_dx = int(rad * 0.42)
    eye_dy = int(rad * 0.06)
    pw = max(10, int(rad * 0.44))
    ph = max(12, int(rad * 0.52))
    for sx in (-1, 1):
        px = cx + sx * eye_dx
        py = cy - eye_dy
        patch_r = pygame.Rect(px - pw // 2, py - ph // 2, pw, ph)
        pygame.draw.ellipse(surf, pal["patch"], patch_r)

        # Expresión ocular
        if mood == "laugh":
            arc_r = pygame.Rect(px - pw // 3, py - ph // 4, (pw * 2) // 3, ph // 2)
            pygame.draw.arc(surf, pal["eye"], arc_r, 0.2, math.pi - 0.2, 3)
        elif mood == "cool":
            pygame.draw.rect(surf, pal["gold"], (px - pw // 2, py - 5, pw, 10), border_radius=3)
        else:
            er_eye = max(3, int(rad * 0.15))
            pygame.draw.circle(surf, pal["eye"], (px, py - 1), er_eye)
            pygame.draw.circle(surf, pal["pupil"], (px + sx, py), max(2, er_eye // 2))
            pygame.draw.circle(surf, (255, 255, 255), (px - 2, py - 3), max(1, er_eye // 3))

    # Mejillas sonrosadas
    ch_r = max(3, int(rad * 0.14))
    for sx in (-1, 1):
        pygame.draw.circle(surf, pal["cheek"], (cx + sx * int(rad * 0.64), cy + int(rad * 0.28)), ch_r)

    # Nariz triangular redondeada
    nose_r = pygame.Rect(cx - max(4, int(rad * 0.16)), cy + int(rad * 0.12), max(8, int(rad * 0.32)), max(5, int(rad * 0.20)))
    pygame.draw.ellipse(surf, pal["patch"], nose_r)

    # Boca según estado de ánimo
    my = cy + int(rad * 0.36)
    if mood == "shock":
        pygame.draw.circle(surf, pal["patch"], (cx, my + 4), max(4, int(rad * 0.14)), width=3)
    elif mood == "think":
        pygame.draw.line(surf, pal["patch"], (cx - 7, my + 4), (cx + 8, my + 1), 3)
    elif mood == "love":
        pygame.draw.arc(surf, pal["accent"], (cx - 10, my - 4, 20, 14), math.pi + 0.2, math.tau - 0.2, 3)
    else:
        pygame.draw.arc(surf, pal["patch"], (cx - 10, my - 5, 11, 11), math.pi + 0.15, math.tau - 0.1, 3)
        pygame.draw.arc(surf, pal["patch"], (cx - 1, my - 5, 11, 11), math.pi + 0.1, math.tau - 0.15, 3)


def _render_pawn(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=38, h=18)

    # Cuerpo gordito de cachorro panda
    body_r = pygame.Rect(cx - 28, 76, 56, 44)
    pygame.draw.ellipse(surf, pal["outline"], body_r.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["fur_shade"], body_r)
    belly = pygame.Rect(cx - 18, 84, 36, 30)
    pygame.draw.ellipse(surf, pal["fur"], belly)

    # Patitas oscuras + pequeño escudo/brote de bambú
    for sx in (-1, 1):
        pygame.draw.ellipse(surf, pal["patch"], (cx + sx * 22 - 9, 86, 18, 22))

    # Hoja/brote de bambú al centro del pecho
    pygame.draw.line(surf, pal["accent"], (cx, 114), (cx, 92), 5)
    pygame.draw.ellipse(surf, pal["gem"], (cx - 12, 92, 14, 8))
    pygame.draw.ellipse(surf, pal["gem"], (cx - 2, 96, 14, 8))

    # Cabeza adorable
    _draw_panda_head(surf, pal, cx=cx, cy=58, rad=26, mood="happy")
    return surf


def _render_rook(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)

    # Cuerpo de la torre / pagoda de bambú
    tower_pts = [(cx - 34, 116), (cx - 30, 56), (cx + 30, 56), (cx + 34, 116)]
    pygame.draw.polygon(surf, pal["base_dark"], tower_pts)
    pygame.draw.polygon(surf, pal["fur_shade"], [(cx - 28, 114), (cx - 24, 58), (cx + 24, 58), (cx + 28, 114)])
    pygame.draw.polygon(surf, pal["outline"], tower_pts, 3)

    # Bandas horizontales de bambú / madera
    for by in (78, 98):
        pygame.draw.line(surf, pal["accent"], (cx - 30, by), (cx + 30, by), 5)
        pygame.draw.line(surf, pal["gold"], (cx - 28, by - 3), (cx + 28, by - 3), 2)

    # Corona de almenas clásica de Torre (3 bloques inconfundibles arriba)
    top_bar = pygame.Rect(cx - 38, 42, 76, 14)
    pygame.draw.rect(surf, pal["accent_dark"], top_bar, border_radius=4)
    pygame.draw.rect(surf, pal["outline"], top_bar, width=3, border_radius=4)
    for bx in (cx - 38, cx - 10, cx + 18):
        merlon = pygame.Rect(bx, 20, 20, 24)
        pygame.draw.rect(surf, pal["base"], merlon, border_radius=3)
        pygame.draw.rect(surf, pal["gold"], (bx + 3, 23, 14, 5), border_radius=2)
        pygame.draw.rect(surf, pal["outline"], merlon, width=3, border_radius=3)

    # Ventana de vigilancia con el Panda Guardián asomándose claramente
    win = pygame.Rect(cx - 21, 58, 42, 36)
    pygame.draw.rect(surf, pal["patch"], win, border_radius=12)
    pygame.draw.rect(surf, pal["gold"], win, width=2, border_radius=12)
    _draw_panda_head(surf, pal, cx=cx, cy=77, rad=15, mood="cool", ear_scale=0.8)

    # Pequeña puerta de arco inferior
    door = pygame.Rect(cx - 9, 98, 18, 18)
    pygame.draw.rect(surf, pal["patch"], door, border_top_left_radius=9, border_top_right_radius=9)
    pygame.draw.rect(surf, pal["gold"], door, width=2, border_top_left_radius=9, border_top_right_radius=9)
    return surf


def _render_knight(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=44, h=18)

    # Silueta clásica inconfundible de Caballo de ajedrez (perfil hacia la izquierda)
    # con estética de casco Panda Guerrero y crin de bambú/rubí!
    mane_pts = [
        (cx + 14, 114),
        (cx + 34, 90),
        (cx + 38, 56),
        (cx + 26, 30),
        (cx + 6, 18),
        (cx + 10, 44),
        (cx + 20, 72),
    ]
    pygame.draw.polygon(surf, pal["accent"], mane_pts)
    pygame.draw.polygon(surf, pal["outline"], mane_pts, 3)

    # Cuello y cabeza de caballo
    horse_pts = [
        (cx - 28, 114),
        (cx - 22, 86),
        (cx - 10, 68),
        (cx - 36, 70),
        (cx - 42, 56),
        (cx - 34, 42),
        (cx - 14, 28),
        (cx - 6, 14),   # Oreja puntiaguda de caballo
        (cx + 8, 26),
        (cx + 24, 46),
        (cx + 24, 80),
        (cx + 28, 114),
    ]
    pygame.draw.polygon(surf, pal["fur"], horse_pts)
    pygame.draw.polygon(surf, pal["outline"], horse_pts, 4)

    # Cinta guerrera de color del equipo
    pygame.draw.line(surf, pal["accent"], (cx - 18, 84), (cx + 24, 78), 9)
    pygame.draw.line(surf, pal["gold"], (cx - 18, 84), (cx + 24, 78), 3)

    # Mancha de ojo Panda + ojo expresivo del Caballo-Panda
    pygame.draw.ellipse(surf, pal["patch"], (cx - 22, 38, 22, 18))
    pygame.draw.circle(surf, pal["eye"], (cx - 13, 46), 5)
    pygame.draw.circle(surf, pal["pupil"], (cx - 14, 46), 2)
    pygame.draw.circle(surf, (255, 255, 255), (cx - 15, 44), 1)

    # Oreja redonda panda adicional en la nuca + hocico/nariz
    pygame.draw.circle(surf, pal["patch"], (cx + 8, 32), 9)
    pygame.draw.circle(surf, pal["patch"], (cx - 34, 56), 4)
    # Brida dorada
    pygame.draw.line(surf, pal["gold"], (cx - 36, 62), (cx - 12, 64), 3)
    # Pequeña insignia panda en el pecho
    pygame.draw.circle(surf, pal["patch"], (cx + 2, 100), 10)
    pygame.draw.circle(surf, pal["gold"], (cx + 2, 100), 6)
    return surf


def _render_bishop(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=42, h=18)

    # Túnica de Monje Panda
    robe_pts = [(cx - 30, 116), (cx - 20, 74), (cx + 20, 74), (cx + 30, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], robe_pts)
    pygame.draw.polygon(surf, pal["accent"], [(cx - 22, 114), (cx - 14, 76), (cx + 14, 76), (cx + 22, 114)])
    pygame.draw.polygon(surf, pal["outline"], robe_pts, 3)

    # Collar de cuentas doradas de monje
    for ang in range(-3, 4):
        bx = cx + ang * 7
        by = 82 + abs(ang) * 2
        pygame.draw.circle(surf, pal["gold_dark"], (bx, by), 5)
        pygame.draw.circle(surf, pal["gold"], (bx, by), 3)

    # Mitra puntiaguda clásica de Alfil encima de la cabeza
    miter_pts = [
        (cx - 24, 52),
        (cx - 20, 30),
        (cx, 12),
        (cx + 20, 30),
        (cx + 24, 52),
    ]
    pygame.draw.polygon(surf, pal["accent"], miter_pts)
    pygame.draw.polygon(surf, pal["outline"], miter_pts, 3)
    # Ranura diagonal clásica del Alfil (inconfundible!)
    pygame.draw.line(surf, pal["gold"], (cx - 4, 34), (cx + 12, 22), 5)
    # Orbe superior
    pygame.draw.circle(surf, pal["outline"], (cx, 12), 8)
    pygame.draw.circle(surf, pal["gold"], (cx, 12), 5)

    # Cabeza del Monje Panda
    _draw_panda_head(surf, pal, cx=cx, cy=64, rad=22, mood="happy", ear_scale=0.85)
    return surf


def _render_queen(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)

    # Vestido imperial elegante
    dress_pts = [(cx - 36, 116), (cx - 22, 74), (cx + 22, 74), (cx + 36, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], dress_pts)
    pygame.draw.polygon(surf, pal["accent"], [(cx - 28, 114), (cx - 16, 76), (cx + 16, 76), (cx + 28, 114)])
    pygame.draw.polygon(surf, pal["outline"], dress_pts, 3)

    # Banda dorada + gema central de loto
    pygame.draw.line(surf, pal["gold"], (cx, 80), (cx, 114), 6)
    pygame.draw.circle(surf, pal["outline"], (cx, 94), 9)
    pygame.draw.circle(surf, pal["gem"], (cx, 94), 6)

    # Cabeza de Emperatriz Panda
    _draw_panda_head(surf, pal, cx=cx, cy=64, rad=24, mood="happy", ear_scale=0.9)

    # Corona clásica de Reina de 5 puntas con perlas
    crown_pts = [
        (cx - 28, 42),
        (cx - 34, 18),
        (cx - 16, 30),
        (cx, 10),
        (cx + 16, 30),
        (cx + 34, 18),
        (cx + 28, 42),
    ]
    pygame.draw.polygon(surf, pal["gold"], crown_pts)
    pygame.draw.polygon(surf, pal["outline"], crown_pts, 3)
    for px, py in ((cx - 34, 17), (cx, 10), (cx + 34, 17)):
        pygame.draw.circle(surf, pal["outline"], (px, py), 6)
        pygame.draw.circle(surf, pal["gem"], (px, py), 4)
    return surf


def _render_king(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=48, h=18)

    # Capa majestuosa del Gran Rey Panda
    cape_pts = [(cx - 40, 116), (cx - 28, 72), (cx + 28, 72), (cx + 40, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], cape_pts)
    pygame.draw.polygon(surf, pal["accent"], [(cx - 32, 114), (cx - 22, 75), (cx + 22, 75), (cx + 32, 114)])
    pygame.draw.polygon(surf, pal["outline"], cape_pts, 3)

    # Estola real blanca/dorada
    pygame.draw.rect(surf, pal["gold"], (cx - 10, 78, 20, 36), border_radius=4)
    pygame.draw.rect(surf, pal["outline"], (cx - 10, 78, 20, 36), width=2, border_radius=4)
    pygame.draw.circle(surf, pal["gem"], (cx, 96), 6)

    # Cabeza noble del Gran Rey Panda
    _draw_panda_head(surf, pal, cx=cx, cy=68, rad=24, mood="happy", ear_scale=0.9)

    # Corona imperial + CRUZ CLÁSICA DEL REY (+) bien grande arriba
    crown_base = pygame.Rect(cx - 26, 30, 52, 16)
    pygame.draw.rect(surf, pal["gold"], crown_base, border_radius=5)
    pygame.draw.rect(surf, pal["outline"], crown_base, width=3, border_radius=5)
    pygame.draw.circle(surf, pal["gem"], (cx, 38), 4)
    pygame.draw.circle(surf, pal["accent"], (cx - 15, 38), 3)
    pygame.draw.circle(surf, pal["accent"], (cx + 15, 38), 3)

    # Cruz del Rey (+)
    v_bar = pygame.Rect(cx - 5, 6, 10, 26)
    h_bar = pygame.Rect(cx - 14, 12, 28, 10)
    pygame.draw.rect(surf, pal["outline"], v_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["outline"], h_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["gold"], v_bar, border_radius=2)
    pygame.draw.rect(surf, pal["gold"], h_bar, border_radius=2)
    return surf


_RENDERERS = {
    "P": _render_pawn,
    "R": _render_rook,
    "N": _render_knight,
    "B": _render_bishop,
    "Q": _render_queen,
    "K": _render_king,
}


class PandaArtBank:
    """Caché de sprites 2x supersampled para piezas (72x72 y 26x26) y avatares Panda."""

    def __init__(self, sq_size: int = 72) -> None:
        self.sq_size = sq_size
        self.pieces: Dict[str, pygame.Surface] = {}
        self.mini_pieces: Dict[str, pygame.Surface] = {}
        self.avatars: Dict[Tuple[str, str, int], pygame.Surface] = {}
        self._build_pieces()

    def _build_pieces(self) -> None:
        for color in ("w", "b"):
            for kind, fn in _RENDERERS.items():
                key = f"{color}{kind}"
                hi = fn(color)
                self.pieces[key] = pygame.transform.smoothscale(hi, (self.sq_size, self.sq_size))
                self.mini_pieces[key] = pygame.transform.smoothscale(hi, (26, 26))

    def get_piece(self, code: str) -> pygame.Surface:
        return self.pieces[code]

    def get_mini(self, code: str) -> pygame.Surface:
        return self.mini_pieces[code]

    def get_avatar(self, color: str = "w", mood: str = "happy", size: int = 48) -> pygame.Surface:
        key = (color, mood, size)
        if key not in self.avatars:
            hi = pygame.Surface((128, 128), pygame.SRCALPHA)
            pal = _palette(color)
            # Medallón circular
            pygame.draw.circle(hi, pal["accent_dark"], (64, 64), 60)
            pygame.draw.circle(hi, pal["accent"], (64, 64), 54)
            pygame.draw.circle(hi, pal["gold"], (64, 64), 60, width=5)
            _draw_panda_head(hi, pal, cx=64, cy=68, rad=36, mood=mood)
            self.avatars[key] = pygame.transform.smoothscale(hi, (size, size))
        return self.avatars[key]


def draw_bamboo_stalk(
    surf: pygame.Surface,
    x: int,
    y_top: int,
    y_bot: int,
    width: int,
    main_col: Tuple[int, int, int],
    dark_col: Tuple[int, int, int],
    leaf_col: Tuple[int, int, int],
) -> None:
    """Dibuja un tallo decorativo de bambú segmentado con nudos y hojitas."""
    seg_h = 54
    y = y_top
    idx = 0
    while y < y_bot:
        h = min(seg_h - 4, y_bot - y)
        if h > 6:
            rect = pygame.Rect(x - width // 2, y, width, h)
            pygame.draw.rect(surf, dark_col, rect.inflate(2, 0), border_radius=4)
            pygame.draw.rect(surf, main_col, rect, border_radius=4)
            # Brillo vertical
            hi = pygame.Rect(x - width // 4, y + 3, max(2, width // 4), max(2, h - 6))
            hi_col = tuple(min(255, c + 36) for c in main_col)
            pygame.draw.rect(surf, hi_col, hi, border_radius=2)
            # Nudo de bambú
            pygame.draw.rect(surf, dark_col, (x - width // 2 - 3, y + h - 3, width + 6, 5), border_radius=2)
            # Hojita alternada
            if idx % 2 == 0 and y + 10 < y_bot:
                side = 1 if (idx // 2) % 2 == 0 else -1
                pts = [
                    (x + side * (width // 2), y + 8),
                    (x + side * (width // 2 + 16), y - 2),
                    (x + side * (width // 2 + 22), y + 8),
                    (x + side * (width // 2 + 10), y + 14),
                ]
                pygame.draw.polygon(surf, leaf_col, pts)
        y += seg_h
        idx += 1
