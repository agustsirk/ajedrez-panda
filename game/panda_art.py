# -*- coding: utf-8 -*-
"""
Arte procedural 2x supersampled para Ajedrez de Dioses, Alienígenas y Pandas (720x720).
Cada ejército mantiene las 6 siluetas clásicas de ajedrez (Peón, Torre, Caballo, Alfil,
Reina, Rey) con apariencia única, mismo color por equipo y aura poderosa para los Dioses.
100% Pygame CPU, cero archivos externos requeridos.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple
import pygame


# =============================================================================
# PALETAS POR FACCIÓN Y EQUIPO
# =============================================================================
def _panda_palette(color: str) -> dict:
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
            "base": (236, 232, 214),
            "base_dark": (188, 184, 166),
            "accent": (58, 174, 100),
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
        "outline": (246, 206, 104),
        "base": (36, 40, 52),
        "base_dark": (20, 22, 30),
        "accent": (206, 56, 68),
        "accent_dark": (134, 28, 38),
        "gold": (252, 204, 78),
        "gold_dark": (176, 124, 26),
        "gem": (255, 92, 104),
    }


def _god_palette(color: str) -> dict:
    if color == "w":
        # Blanco Celestial Luminoso — mismo color blanco divino, aura de poder oro + rayo celeste
        return {
            "body": (248, 250, 255),
            "shade": (212, 222, 242),
            "robe": (236, 242, 255),
            "robe_dark": (186, 202, 234),
            "outline": (34, 44, 78),
            "gold": (255, 214, 72),
            "gold_dark": (196, 144, 28),
            "energy": (92, 236, 255),
            "energy_glow": (110, 232, 255, 95),
            "aura": (255, 224, 108, 72),
            "eye": (74, 236, 255),
            "base": (242, 244, 252),
            "base_dark": (184, 194, 220),
            "accent": (255, 206, 66),
            "accent_dark": (188, 134, 28),
            "gem": (92, 238, 255),
        }
    # Dioses Oscuros (si se eligen para Negras)
    return {
        "body": (44, 36, 68),
        "shade": (28, 22, 46),
        "robe": (58, 36, 86),
        "robe_dark": (32, 18, 52),
        "outline": (255, 198, 92),
        "gold": (255, 186, 64),
        "gold_dark": (178, 108, 22),
        "energy": (255, 84, 96),
        "energy_glow": (255, 84, 96, 95),
        "aura": (255, 128, 64, 72),
        "eye": (255, 114, 76),
        "base": (34, 28, 52),
        "base_dark": (18, 14, 30),
        "accent": (224, 68, 76),
        "accent_dark": (136, 32, 42),
        "gem": (255, 108, 72),
    }


def _alien_palette(color: str) -> dict:
    if color == "w":
        return {
            "skin": (232, 248, 246),
            "skin_dark": (188, 222, 220),
            "armor": (212, 236, 244),
            "armor_dark": (146, 192, 208),
            "outline": (24, 52, 62),
            "eye": (28, 224, 144),
            "eye_core": (216, 255, 234),
            "plasma": (54, 232, 214),
            "plasma_alt": (166, 96, 255),
            "aura": (78, 242, 216, 70),
            "base": (224, 242, 246),
            "base_dark": (158, 196, 206),
            "accent": (46, 206, 162),
            "accent_dark": (24, 134, 110),
            "gold": (118, 248, 212),
        }
    # Alienígenas Cósmicos Oscuros (contraste máximo contra Dioses Blancos!)
    return {
        "skin": (46, 64, 58),
        "skin_dark": (28, 42, 38),
        "armor": (38, 42, 68),
        "armor_dark": (22, 24, 42),
        "outline": (116, 255, 162),
        "eye": (98, 255, 134),
        "eye_core": (232, 255, 238),
        "plasma": (214, 78, 248),
        "plasma_alt": (92, 255, 146),
        "aura": (168, 74, 246, 75),
        "base": (30, 34, 54),
        "base_dark": (16, 18, 32),
        "accent": (176, 62, 228),
        "accent_dark": (106, 30, 148),
        "gold": (108, 255, 152),
    }


def _draw_pedestal(surf: pygame.Surface, pal: dict, y_bot: int, half_w: int, h: int) -> None:
    cx = surf.get_width() // 2
    sh = pygame.Surface((half_w * 2 + 16, 20), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 78), (0, 0, half_w * 2 + 16, 20))
    surf.blit(sh, (cx - half_w - 8, y_bot - 8))

    r1 = pygame.Rect(cx - half_w, y_bot - h, half_w * 2, h)
    pygame.draw.rect(surf, pal["base_dark"], r1, border_radius=10)
    r2 = pygame.Rect(cx - half_w + 4, y_bot - h, half_w * 2 - 8, max(8, h - 6))
    pygame.draw.rect(surf, pal["base"], r2, border_radius=8)
    stripe = pygame.Rect(cx - half_w + 8, y_bot - h + 4, half_w * 2 - 16, 6)
    pygame.draw.rect(surf, pal["accent"], stripe, border_radius=3)
    pygame.draw.rect(surf, pal["outline"], r1, 3, border_radius=10)


def _draw_divine_aura(surf: pygame.Surface, pal: dict, cx: int, cy: int, rad: int, rays: int = 8) -> None:
    """Dibuja un aura energética poderosa detrás de las piezas de Dioses."""
    glow = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(glow, pal["aura"], (cx, cy), rad)
    pygame.draw.circle(glow, pal["energy_glow"], (cx, cy), int(rad * 0.78), 4)
    for i in range(rays):
        ang = (math.tau * i) / rays
        x0 = cx + math.cos(ang) * (rad * 0.68)
        y0 = cy + math.sin(ang) * (rad * 0.68)
        x1 = cx + math.cos(ang) * (rad * 1.06)
        y1 = cy + math.sin(ang) * (rad * 1.06)
        pygame.draw.line(glow, pal["gold"], (x0, y0), (x1, y1), 3)
    surf.blit(glow, (0, 0))


def _draw_lightning_bolt(surf: pygame.Surface, x: int, y: int, scale: float, fill, outline) -> None:
    pts = [
        (x + 4 * scale, y - 16 * scale),
        (x - 8 * scale, y + 1 * scale),
        (x + 1 * scale, y + 1 * scale),
        (x - 5 * scale, y + 17 * scale),
        (x + 10 * scale, y - 3 * scale),
        (x + 1 * scale, y - 3 * scale),
    ]
    pygame.draw.polygon(surf, fill, pts)
    pygame.draw.polygon(surf, outline, pts, 2)


# =============================================================================
# 1. EJÉRCITO DE DIOSES (BLANCO CELESTIAL PODEROSO / DIOSES OSCUROS)
# =============================================================================
def _render_god_pawn(color: str) -> pygame.Surface:
    """Peón Dios — Dios Chispa (Casco Alado + Rayo Celestial)."""
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _god_palette(color)
    cx = 72
    _draw_divine_aura(surf, pal, cx, 72, 50, rays=6)
    _draw_pedestal(surf, pal, y_bot=132, half_w=38, h=18)

    # Pechera divina con energía
    torso = [(cx - 28, 114), (cx - 22, 74), (cx + 22, 74), (cx + 28, 114)]
    pygame.draw.polygon(surf, pal["robe_dark"], torso)
    pygame.draw.polygon(surf, pal["body"], [(cx - 22, 112), (cx - 17, 76), (cx + 17, 76), (cx + 22, 112)])
    pygame.draw.polygon(surf, pal["outline"], torso, 3)

    # Símbolo de Rayo en el pecho
    _draw_lightning_bolt(surf, cx, 95, 0.95, pal["energy"], pal["outline"])

    # Alas doradas a los lados del casco (Hermes / Dios del Rayo)
    for sx in (-1, 1):
        wing = [
            (cx + sx * 22, 52),
            (cx + sx * 44, 34),
            (cx + sx * 40, 48),
            (cx + sx * 46, 54),
            (cx + sx * 24, 64),
        ]
        pygame.draw.polygon(surf, pal["gold"], wing)
        pygame.draw.polygon(surf, pal["outline"], wing, 2)

    # Cabeza y casco celestial
    head = pygame.Rect(cx - 24, 36, 48, 44)
    pygame.draw.ellipse(surf, pal["outline"], head.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["body"], head)
    # Visera dorada del casco
    visor = [(cx - 22, 50), (cx, 30), (cx + 22, 50), (cx + 14, 54), (cx, 44), (cx - 14, 54)]
    pygame.draw.polygon(surf, pal["gold"], visor)
    pygame.draw.polygon(surf, pal["outline"], visor, 2)
    # Ojos luminosos de energía divina
    for sx in (-1, 1):
        pygame.draw.ellipse(surf, pal["outline"], (cx + sx * 9 - 6, 54, 12, 8))
        pygame.draw.ellipse(surf, pal["eye"], (cx + sx * 9 - 4, 55, 8, 6))
    # Pequeña aureola arriba
    pygame.draw.ellipse(surf, pal["gold"], (cx - 18, 18, 36, 11), 3)
    return surf


def _render_god_rook(color: str) -> pygame.Surface:
    """Torre Dios — POSEIDÓN (Tridente de Oro y Fortaleza Marina)."""
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _god_palette(color)
    cx = 72
    _draw_divine_aura(surf, pal, cx, 72, 54, rays=8)
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)

    # Tridente dorado de Poseidón elevándose detrás de las almenas
    pygame.draw.line(surf, pal["outline"], (cx, 12), (cx, 54), 9)
    pygame.draw.line(surf, pal["gold"], (cx, 12), (cx, 54), 5)
    pygame.draw.line(surf, pal["outline"], (cx - 22, 24), (cx + 22, 24), 8)
    pygame.draw.line(surf, pal["gold"], (cx - 22, 24), (cx + 22, 24), 4)
    for tx, ty in ((cx - 22, 10), (cx, 6), (cx + 22, 10)):
        pygame.draw.line(surf, pal["outline"], (tx, 24), (tx, ty + 6), 7)
        pygame.draw.line(surf, pal["gold"], (tx, 24), (tx, ty + 6), 4)
        pygame.draw.polygon(surf, pal["energy"], [(tx - 5, ty + 8), (tx, ty - 2), (tx + 5, ty + 8)])

    # Torre de mármol marino con olas celestes
    tower = [(cx - 34, 116), (cx - 30, 50), (cx + 30, 50), (cx + 34, 116)]
    pygame.draw.polygon(surf, pal["shade"], tower)
    pygame.draw.polygon(surf, pal["body"], [(cx - 26, 114), (cx - 22, 52), (cx + 22, 52), (cx + 26, 114)])
    pygame.draw.polygon(surf, pal["outline"], tower, 3)

    # Olas marinas doradas/celestes en la base de la torre
    for wx in (cx - 22, cx, cx + 22):
        pygame.draw.arc(surf, pal["energy"], (wx - 12, 96, 24, 16), 0.1, math.pi - 0.1, 4)

    # Almenas clásicas de Torre (3 bloques)
    top_bar = pygame.Rect(cx - 38, 42, 76, 14)
    pygame.draw.rect(surf, pal["gold"], top_bar, border_radius=4)
    pygame.draw.rect(surf, pal["outline"], top_bar, 3, border_radius=4)
    for bx in (cx - 38, cx - 10, cx + 18):
        m = pygame.Rect(bx, 28, 20, 16)
        pygame.draw.rect(surf, pal["body"], m, border_radius=3)
        pygame.draw.rect(surf, pal["energy"], (bx + 4, 31, 12, 4), border_radius=2)
        pygame.draw.rect(surf, pal["outline"], m, 3, border_radius=3)

    # Rostro regio de Poseidón en el arco central
    arch = pygame.Rect(cx - 16, 62, 32, 34)
    pygame.draw.rect(surf, pal["outline"], arch, border_radius=10)
    pygame.draw.rect(surf, pal["gold"], arch, 2, border_radius=10)
    for sx in (-1, 1):
        pygame.draw.polygon(surf, pal["eye"], [(cx + sx * 3, 76), (cx + sx * 12, 72), (cx + sx * 10, 80)])
    pygame.draw.line(surf, pal["energy"], (cx - 9, 88), (cx + 9, 88), 3)
    return surf


def _render_god_knight(color: str) -> pygame.Surface:
    """Caballo Dios — ARES (Corcel de Guerra con Cresta Espartana de Fuego)."""
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _god_palette(color)
    cx = 72
    _draw_divine_aura(surf, pal, cx, 70, 54, rays=8)
    _draw_pedestal(surf, pal, y_bot=132, half_w=44, h=18)

    # Cresta espartana de fuego de guerra de Ares
    crest_col = (255, 118, 64) if color == "w" else (255, 84, 96)
    crest = [
        (cx + 8, 92),
        (cx + 46, 68),
        (cx + 52, 36),
        (cx + 34, 42),
        (cx + 42, 16),
        (cx + 14, 24),
        (cx + 6, 54),
    ]
    pygame.draw.polygon(surf, crest_col, crest)
    pygame.draw.polygon(surf, pal["gold"], [(cx + 12, 82), (cx + 38, 56), (cx + 38, 32), (cx + 18, 46)])
    pygame.draw.polygon(surf, pal["outline"], crest, 3)

    # Silueta clásica majestuosa de Caballo de Guerra de Ares
    horse = [
        (cx - 28, 114),
        (cx - 22, 86),
        (cx - 10, 68),
        (cx - 38, 70),
        (cx - 44, 54),
        (cx - 34, 40),
        (cx - 14, 28),
        (cx - 6, 12),
        (cx + 10, 26),
        (cx + 22, 48),
        (cx + 20, 82),
        (cx + 26, 114),
    ]
    pygame.draw.polygon(surf, pal["body"], horse)
    pygame.draw.polygon(surf, pal["outline"], horse, 4)

    # Yelmo espartano dorado y lanza de Ares
    visor = [(cx - 34, 42), (cx - 12, 28), (cx + 8, 36), (cx - 10, 44)]
    pygame.draw.polygon(surf, pal["gold"], visor)
    pygame.draw.polygon(surf, pal["outline"], visor, 2)

    # Escudo de guerra dorado en el pecho + ojo ardiente
    pygame.draw.line(surf, pal["gold"], (cx - 20, 86), (cx + 20, 80), 9)
    pygame.draw.line(surf, crest_col, (cx - 20, 86), (cx + 20, 80), 3)
    pygame.draw.ellipse(surf, pal["outline"], (cx - 22, 44, 16, 10))
    pygame.draw.ellipse(surf, crest_col, (cx - 19, 46, 10, 6))
    pygame.draw.circle(surf, pal["gold"], (cx, 100), 10)
    pygame.draw.circle(surf, crest_col, (cx, 100), 5)
    pygame.draw.circle(surf, pal["outline"], (cx, 100), 10, 2)
    return surf


def _render_god_bishop(color: str) -> pygame.Surface:
    """Alfil Dios — Apolo / Dios del Sol con Disco Solar."""
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _god_palette(color)
    cx = 72
    _draw_divine_aura(surf, pal, cx, 56, 54, rays=12)
    _draw_pedestal(surf, pal, y_bot=132, half_w=42, h=18)

    # Disco Solar radiante detrás de la mitra
    pygame.draw.circle(surf, pal["gold"], (cx, 54), 34)
    pygame.draw.circle(surf, pal["energy"], (cx, 54), 26, 3)
    pygame.draw.circle(surf, pal["outline"], (cx, 54), 34, 3)

    # Túnica sagrada de luz
    robe = [(cx - 32, 116), (cx - 20, 72), (cx + 20, 72), (cx + 32, 116)]
    pygame.draw.polygon(surf, pal["robe_dark"], robe)
    pygame.draw.polygon(surf, pal["body"], [(cx - 24, 114), (cx - 14, 74), (cx + 14, 74), (cx + 24, 114)])
    pygame.draw.polygon(surf, pal["outline"], robe, 3)
    pygame.draw.line(surf, pal["gold"], (cx, 76), (cx, 114), 7)
    pygame.draw.circle(surf, pal["energy"], (cx, 94), 8)
    pygame.draw.circle(surf, pal["outline"], (cx, 94), 8, 2)

    # Mitra puntiaguda clásica de Alfil + ranura de luz solar
    miter = [(cx - 22, 68), (cx - 20, 34), (cx, 10), (cx + 20, 34), (cx + 22, 68)]
    pygame.draw.polygon(surf, pal["body"], miter)
    pygame.draw.polygon(surf, pal["outline"], miter, 3)
    pygame.draw.line(surf, pal["gold"], (cx - 4, 36), (cx + 12, 22), 6)
    pygame.draw.circle(surf, pal["gold"], (cx, 10), 7)
    pygame.draw.circle(surf, pal["outline"], (cx, 10), 7, 2)

    # Ojos resplandecientes del Dios Solar
    for sx in (-1, 1):
        pygame.draw.ellipse(surf, pal["outline"], (cx + sx * 9 - 5, 50, 10, 7))
        pygame.draw.ellipse(surf, pal["eye"], (cx + sx * 9 - 3, 51, 6, 5))
    return surf


def _render_god_queen(color: str) -> pygame.Surface:
    """Reina Dios — Diosa de las Estrellas / Cosmos."""
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _god_palette(color)
    cx = 72
    _draw_divine_aura(surf, pal, cx, 66, 58, rays=10)
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)

    # Halo galáctico inclinado
    pygame.draw.ellipse(surf, pal["energy"], (cx - 50, 42, 100, 30), 4)

    # Manto estelar imperial
    dress = [(cx - 38, 116), (cx - 22, 70), (cx + 22, 70), (cx + 38, 116)]
    pygame.draw.polygon(surf, pal["robe_dark"], dress)
    pygame.draw.polygon(surf, pal["body"], [(cx - 28, 114), (cx - 16, 72), (cx + 16, 72), (cx + 28, 114)])
    pygame.draw.polygon(surf, pal["outline"], dress, 3)
    # Gema estelar central
    star = [(cx, 80), (cx + 6, 91), (cx + 16, 94), (cx + 6, 97), (cx, 108), (cx - 6, 97), (cx - 16, 94), (cx - 6, 91)]
    pygame.draw.polygon(surf, pal["gold"], star)
    pygame.draw.polygon(surf, pal["outline"], star, 2)

    # Rostro sereno poderoso de la Diosa
    head = pygame.Rect(cx - 22, 36, 44, 42)
    pygame.draw.ellipse(surf, pal["outline"], head.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["body"], head)
    for sx in (-1, 1):
        pygame.draw.ellipse(surf, pal["outline"], (cx + sx * 9 - 5, 53, 10, 7))
        pygame.draw.ellipse(surf, pal["eye"], (cx + sx * 9 - 3, 54, 6, 5))

    # Corona de Reina con 5 puntas estelares brillantes
    crown = [
        (cx - 28, 40),
        (cx - 36, 16),
        (cx - 16, 28),
        (cx, 8),
        (cx + 16, 28),
        (cx + 36, 16),
        (cx + 28, 40),
    ]
    pygame.draw.polygon(surf, pal["gold"], crown)
    pygame.draw.polygon(surf, pal["outline"], crown, 3)
    for px, py in ((cx - 36, 15), (cx, 8), (cx + 36, 15)):
        pygame.draw.circle(surf, pal["energy"], (px, py), 6)
        pygame.draw.circle(surf, pal["outline"], (px, py), 6, 2)
    return surf


def _render_god_king(color: str) -> pygame.Surface:
    """Rey Dios — Zeus / Gran Rey Supremo de los Dioses."""
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _god_palette(color)
    cx = 72
    _draw_divine_aura(surf, pal, cx, 66, 62, rays=12)
    _draw_pedestal(surf, pal, y_bot=132, half_w=48, h=18)

    # Rayos laterales de poder supremo
    _draw_lightning_bolt(surf, cx - 44, 64, 0.85, pal["energy"], pal["outline"])
    _draw_lightning_bolt(surf, cx + 44, 64, 0.85, pal["energy"], pal["outline"])

    # Capa majestuosa del Rey Dios
    cape = [(cx - 42, 116), (cx - 28, 70), (cx + 28, 70), (cx + 42, 116)]
    pygame.draw.polygon(surf, pal["gold_dark"], cape)
    pygame.draw.polygon(surf, pal["body"], [(cx - 32, 114), (cx - 22, 72), (cx + 22, 72), (cx + 32, 114)])
    pygame.draw.polygon(surf, pal["outline"], cape, 3)
    pygame.draw.rect(surf, pal["gold"], (cx - 10, 76, 20, 38), border_radius=4)
    pygame.draw.rect(surf, pal["outline"], (cx - 10, 76, 20, 38), 2, border_radius=4)
    _draw_lightning_bolt(surf, cx, 95, 0.72, pal["energy"], pal["outline"])

    # Cabeza noble de Zeus con barba luminosa y ojos de rayo
    head = pygame.Rect(cx - 24, 38, 48, 44)
    pygame.draw.ellipse(surf, pal["outline"], head.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["body"], head)
    beard = [(cx - 20, 66), (cx, 88), (cx + 20, 66), (cx + 12, 62), (cx - 12, 62)]
    pygame.draw.polygon(surf, pal["shade"], beard)
    pygame.draw.polygon(surf, pal["outline"], beard, 2)
    for sx in (-1, 1):
        pygame.draw.polygon(
            surf,
            pal["eye"],
            [(cx + sx * 3, 55), (cx + sx * 14, 51), (cx + sx * 11, 59)],
        )

    # Corona Suprema + CRUZ IMPERIAL DEL REY (+) resplandeciente
    crown_base = pygame.Rect(cx - 26, 28, 52, 15)
    pygame.draw.rect(surf, pal["gold"], crown_base, border_radius=5)
    pygame.draw.rect(surf, pal["outline"], crown_base, 3, border_radius=5)
    pygame.draw.circle(surf, pal["energy"], (cx, 35), 4)

    v_bar = pygame.Rect(cx - 5, 5, 10, 26)
    h_bar = pygame.Rect(cx - 15, 11, 30, 10)
    pygame.draw.rect(surf, pal["outline"], v_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["outline"], h_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["gold"], v_bar, border_radius=2)
    pygame.draw.rect(surf, pal["gold"], h_bar, border_radius=2)
    pygame.draw.circle(surf, pal["energy"], (cx, 16), 4)
    return surf


# =============================================================================
# 2. EJÉRCITO DE ALIENÍGENAS (INVASORES CÓSMICOS DE PLASMA)
# =============================================================================
def _draw_alien_head(surf: pygame.Surface, pal: dict, cx: int, cy: int, rad: int, antennae: bool = True) -> None:
    if antennae:
        for sx in (-1, 1):
            p0 = (cx + sx * int(rad * 0.45), cy - int(rad * 0.72))
            p1 = (cx + sx * int(rad * 0.85), cy - int(rad * 1.25))
            pygame.draw.line(surf, pal["outline"], p0, p1, 4)
            pygame.draw.circle(surf, pal["plasma"], p1, 6)
            pygame.draw.circle(surf, pal["outline"], p1, 6, 2)

    # Cabeza ovalada clásica de alienígena (más ancha arriba, barbilla fina)
    pts = [
        (cx, cy - rad),
        (cx + int(rad * 0.95), cy - int(rad * 0.45)),
        (cx + int(rad * 0.85), cy + int(rad * 0.25)),
        (cx, cy + int(rad * 0.98)),
        (cx - int(rad * 0.85), cy + int(rad * 0.25)),
        (cx - int(rad * 0.95), cy - int(rad * 0.45)),
    ]
    pygame.draw.polygon(surf, pal["skin"], pts)
    pygame.draw.polygon(surf, pal["outline"], pts, 3)

    # Grandes ojos almendrados luminosos de alien
    for sx in (-1, 1):
        ex = cx + sx * int(rad * 0.38)
        ey = cy - int(rad * 0.05)
        eye_pts = [
            (ex - sx * 8, ey - 7),
            (ex + sx * 10, ey - 2),
            (ex + sx * 6, ey + 9),
            (ex - sx * 6, ey + 6),
        ]
        pygame.draw.polygon(surf, pal["eye"], eye_pts)
        pygame.draw.circle(surf, pal["eye_core"], (ex + sx * 2, ey - 1), max(2, rad // 9))


def _render_alien_pawn(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _alien_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=38, h=18)

    body = [(cx - 24, 114), (cx - 18, 78), (cx + 18, 78), (cx + 24, 114)]
    pygame.draw.polygon(surf, pal["armor"], body)
    pygame.draw.polygon(surf, pal["outline"], body, 3)
    pygame.draw.circle(surf, pal["plasma"], (cx, 96), 8)
    _draw_alien_head(surf, pal, cx, 58, 25, antennae=True)
    return surf


def _render_alien_rook(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _alien_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)

    # Torreta OVNI con 3 agujas de plasma (silueta clásica de Torre)
    tower = [(cx - 34, 116), (cx - 28, 52), (cx + 28, 52), (cx + 34, 116)]
    pygame.draw.polygon(surf, pal["armor"], tower)
    pygame.draw.polygon(surf, pal["outline"], tower, 3)

    # 3 torres superiores luminosas
    for bx in (cx - 36, cx - 10, cx + 16):
        m = pygame.Rect(bx, 22, 20, 26)
        pygame.draw.rect(surf, pal["armor_dark"], m, border_radius=4)
        pygame.draw.rect(surf, pal["plasma"], (bx + 4, 26, 12, 8), border_radius=3)
        pygame.draw.rect(surf, pal["outline"], m, 3, border_radius=4)

    # Cúpula OVNI central con alien piloto
    saucer = pygame.Rect(cx - 42, 46, 84, 18)
    pygame.draw.ellipse(surf, pal["accent"], saucer)
    pygame.draw.ellipse(surf, pal["outline"], saucer, 3)
    _draw_alien_head(surf, pal, cx, 84, 18, antennae=False)
    return surf


def _render_alien_knight(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _alien_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=44, h=18)

    # Cresta de plasma alienígena
    crest = [(cx + 12, 112), (cx + 38, 84), (cx + 42, 48), (cx + 22, 22), (cx + 6, 36), (cx + 18, 72)]
    pygame.draw.polygon(surf, pal["plasma"], crest)
    pygame.draw.polygon(surf, pal["outline"], crest, 3)

    # Silueta de Caballo Cósmico Alien
    horse = [
        (cx - 28, 114),
        (cx - 22, 84),
        (cx - 10, 68),
        (cx - 40, 66),
        (cx - 44, 50),
        (cx - 32, 36),
        (cx - 12, 24),
        (cx - 4, 12),
        (cx + 10, 24),
        (cx + 24, 46),
        (cx + 22, 80),
        (cx + 26, 114),
    ]
    pygame.draw.polygon(surf, pal["skin"], horse)
    pygame.draw.polygon(surf, pal["outline"], horse, 4)

    # Visor neón brillante
    pygame.draw.polygon(surf, pal["eye"], [(cx - 36, 48), (cx - 12, 40), (cx - 10, 52), (cx - 34, 54)])
    pygame.draw.circle(surf, pal["plasma"], (cx + 2, 98), 9)
    return surf


def _render_alien_bishop(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _alien_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=42, h=18)

    robe = [(cx - 30, 116), (cx - 18, 74), (cx + 18, 74), (cx + 30, 116)]
    pygame.draw.polygon(surf, pal["armor"], robe)
    pygame.draw.polygon(surf, pal["outline"], robe, 3)

    # Anillo psíquico orbitando la mitra
    pygame.draw.ellipse(surf, pal["plasma"], (cx - 44, 30, 88, 22), 4)

    # Mitra alienígena puntiaguda con cristal psíquico
    miter = [(cx - 22, 56), (cx - 18, 28), (cx, 10), (cx + 18, 28), (cx + 22, 56)]
    pygame.draw.polygon(surf, pal["accent"], miter)
    pygame.draw.polygon(surf, pal["outline"], miter, 3)
    pygame.draw.line(surf, pal["eye"], (cx - 4, 34), (cx + 10, 22), 5)
    pygame.draw.circle(surf, pal["eye"], (cx, 10), 7)

    _draw_alien_head(surf, pal, cx, 68, 22, antennae=False)
    return surf


def _render_alien_queen(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _alien_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)

    dress = [(cx - 36, 116), (cx - 20, 74), (cx + 20, 74), (cx + 36, 116)]
    pygame.draw.polygon(surf, pal["armor"], dress)
    pygame.draw.polygon(surf, pal["outline"], dress, 3)
    pygame.draw.circle(surf, pal["plasma"], (cx, 94), 10)
    pygame.draw.circle(surf, pal["eye"], (cx, 94), 5)

    _draw_alien_head(surf, pal, cx, 62, 23, antennae=False)

    # Corona de plasma flotante de 5 puntas
    crown = [
        (cx - 28, 40),
        (cx - 36, 16),
        (cx - 16, 28),
        (cx, 10),
        (cx + 16, 28),
        (cx + 36, 16),
        (cx + 28, 40),
    ]
    pygame.draw.polygon(surf, pal["plasma"], crown)
    pygame.draw.polygon(surf, pal["outline"], crown, 3)
    for px, py in ((cx - 36, 15), (cx, 10), (cx + 36, 15)):
        pygame.draw.circle(surf, pal["eye"], (px, py), 6)
    return surf


def _render_alien_king(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _alien_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=48, h=18)

    cape = [(cx - 40, 116), (cx - 26, 72), (cx + 26, 72), (cx + 40, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], cape)
    pygame.draw.polygon(surf, pal["armor"], [(cx - 30, 114), (cx - 20, 74), (cx + 20, 74), (cx + 30, 114)])
    pygame.draw.polygon(surf, pal["outline"], cape, 3)
    pygame.draw.rect(surf, pal["plasma"], (cx - 8, 78, 16, 36), border_radius=4)

    _draw_alien_head(surf, pal, cx, 66, 24, antennae=False)
    # Tercer ojo imperial en la frente
    pygame.draw.circle(surf, pal["plasma"], (cx, 54), 5)
    pygame.draw.circle(surf, pal["eye_core"], (cx, 54), 2)

    # Corona OVNI + Cruz del Rey (+) de energía neón
    crown_base = pygame.Rect(cx - 28, 28, 56, 14)
    pygame.draw.rect(surf, pal["plasma"], crown_base, border_radius=6)
    pygame.draw.rect(surf, pal["outline"], crown_base, 3, border_radius=6)
    v_bar = pygame.Rect(cx - 5, 6, 10, 24)
    h_bar = pygame.Rect(cx - 14, 12, 28, 9)
    pygame.draw.rect(surf, pal["outline"], v_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["outline"], h_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["eye"], v_bar, border_radius=2)
    pygame.draw.rect(surf, pal["eye"], h_bar, border_radius=2)
    return surf


# =============================================================================
# 3. EJÉRCITO DE PANDAS (PANDAS GIGANTES / PANDAS SOMBRA)
# =============================================================================
def _draw_panda_head(
    surf: pygame.Surface,
    pal: dict,
    cx: int,
    cy: int,
    rad: int,
    mood: str = "happy",
    ear_scale: float = 1.0,
) -> None:
    er = max(6, int(rad * 0.38 * ear_scale))
    ex_off = int(rad * 0.72)
    ey_off = int(rad * 0.66)
    for sx in (-1, 1):
        pygame.draw.circle(surf, pal["outline"], (cx + sx * ex_off, cy - ey_off), er + 3)
        pygame.draw.circle(surf, pal["patch"], (cx + sx * ex_off, cy - ey_off), er)
        pygame.draw.circle(surf, pal["accent"], (cx + sx * ex_off, cy - ey_off), max(3, er // 3))

    head_rect = pygame.Rect(cx - int(rad * 1.06), cy - int(rad * 0.94), int(rad * 2.12), int(rad * 1.88))
    pygame.draw.ellipse(surf, pal["outline"], head_rect.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["fur"], head_rect)

    shade_rect = pygame.Rect(cx - int(rad * 0.94), cy + int(rad * 0.15), int(rad * 1.88), int(rad * 0.72))
    pygame.draw.ellipse(surf, pal["fur_shade"], shade_rect)

    muz_rect = pygame.Rect(cx - int(rad * 0.48), cy + int(rad * 0.04), int(rad * 0.96), int(rad * 0.68))
    pygame.draw.ellipse(surf, pal["muzzle"], muz_rect)

    eye_dx = int(rad * 0.42)
    eye_dy = int(rad * 0.06)
    pw = max(10, int(rad * 0.44))
    ph = max(12, int(rad * 0.52))
    for sx in (-1, 1):
        px = cx + sx * eye_dx
        py = cy - eye_dy
        patch_r = pygame.Rect(px - pw // 2, py - ph // 2, pw, ph)
        pygame.draw.ellipse(surf, pal["patch"], patch_r)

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

    ch_r = max(3, int(rad * 0.14))
    for sx in (-1, 1):
        pygame.draw.circle(surf, pal["cheek"], (cx + sx * int(rad * 0.64), cy + int(rad * 0.28)), ch_r)

    nose_r = pygame.Rect(cx - max(4, int(rad * 0.16)), cy + int(rad * 0.12), max(8, int(rad * 0.32)), max(5, int(rad * 0.20)))
    pygame.draw.ellipse(surf, pal["patch"], nose_r)

    my = cy + int(rad * 0.36)
    if mood == "shock":
        pygame.draw.circle(surf, pal["patch"], (cx, my + 4), max(4, int(rad * 0.14)), 3)
    elif mood == "think":
        pygame.draw.line(surf, pal["patch"], (cx - 7, my + 4), (cx + 8, my + 1), 3)
    elif mood == "love":
        pygame.draw.arc(surf, pal["accent"], (cx - 10, my - 4, 20, 14), math.pi + 0.2, math.tau - 0.2, 3)
    else:
        pygame.draw.arc(surf, pal["patch"], (cx - 10, my - 5, 11, 11), math.pi + 0.15, math.tau - 0.1, 3)
        pygame.draw.arc(surf, pal["patch"], (cx - 1, my - 5, 11, 11), math.pi + 0.1, math.tau - 0.15, 3)


def _render_panda_pawn(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _panda_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=38, h=18)
    body_r = pygame.Rect(cx - 28, 76, 56, 44)
    pygame.draw.ellipse(surf, pal["outline"], body_r.inflate(6, 6))
    pygame.draw.ellipse(surf, pal["fur_shade"], body_r)
    pygame.draw.ellipse(surf, pal["fur"], pygame.Rect(cx - 18, 84, 36, 30))
    for sx in (-1, 1):
        pygame.draw.ellipse(surf, pal["patch"], (cx + sx * 22 - 9, 86, 18, 22))
    pygame.draw.line(surf, pal["accent"], (cx, 114), (cx, 92), 5)
    pygame.draw.ellipse(surf, pal["gem"], (cx - 12, 92, 14, 8))
    pygame.draw.ellipse(surf, pal["gem"], (cx - 2, 96, 14, 8))
    _draw_panda_head(surf, pal, cx=cx, cy=58, rad=26, mood="happy")
    return surf


def _render_panda_rook(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _panda_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)
    tower_pts = [(cx - 34, 116), (cx - 30, 56), (cx + 30, 56), (cx + 34, 116)]
    pygame.draw.polygon(surf, pal["base_dark"], tower_pts)
    pygame.draw.polygon(surf, pal["fur_shade"], [(cx - 28, 114), (cx - 24, 58), (cx + 24, 58), (cx + 28, 114)])
    pygame.draw.polygon(surf, pal["outline"], tower_pts, 3)
    for by in (78, 98):
        pygame.draw.line(surf, pal["accent"], (cx - 30, by), (cx + 30, by), 5)
        pygame.draw.line(surf, pal["gold"], (cx - 28, by - 3), (cx + 28, by - 3), 2)
    top_bar = pygame.Rect(cx - 38, 42, 76, 14)
    pygame.draw.rect(surf, pal["accent_dark"], top_bar, border_radius=4)
    pygame.draw.rect(surf, pal["outline"], top_bar, 3, border_radius=4)
    for bx in (cx - 38, cx - 10, cx + 18):
        merlon = pygame.Rect(bx, 20, 20, 24)
        pygame.draw.rect(surf, pal["base"], merlon, border_radius=3)
        pygame.draw.rect(surf, pal["gold"], (bx + 3, 23, 14, 5), border_radius=2)
        pygame.draw.rect(surf, pal["outline"], merlon, 3, border_radius=3)
    win = pygame.Rect(cx - 21, 58, 42, 36)
    pygame.draw.rect(surf, pal["patch"], win, border_radius=12)
    pygame.draw.rect(surf, pal["gold"], win, 2, border_radius=12)
    _draw_panda_head(surf, pal, cx=cx, cy=77, rad=15, mood="cool", ear_scale=0.8)
    door = pygame.Rect(cx - 9, 98, 18, 18)
    pygame.draw.rect(surf, pal["patch"], door, border_top_left_radius=9, border_top_right_radius=9)
    pygame.draw.rect(surf, pal["gold"], door, 2, border_top_left_radius=9, border_top_right_radius=9)
    return surf


def _render_panda_knight(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _panda_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=44, h=18)
    mane_pts = [(cx + 14, 114), (cx + 34, 90), (cx + 38, 56), (cx + 26, 30), (cx + 6, 18), (cx + 10, 44), (cx + 20, 72)]
    pygame.draw.polygon(surf, pal["accent"], mane_pts)
    pygame.draw.polygon(surf, pal["outline"], mane_pts, 3)
    horse_pts = [
        (cx - 28, 114), (cx - 22, 86), (cx - 10, 68), (cx - 36, 70),
        (cx - 42, 56), (cx - 34, 42), (cx - 14, 28), (cx - 6, 14),
        (cx + 8, 26), (cx + 24, 46), (cx + 24, 80), (cx + 28, 114),
    ]
    pygame.draw.polygon(surf, pal["fur"], horse_pts)
    pygame.draw.polygon(surf, pal["outline"], horse_pts, 4)
    pygame.draw.line(surf, pal["accent"], (cx - 18, 84), (cx + 24, 78), 9)
    pygame.draw.line(surf, pal["gold"], (cx - 18, 84), (cx + 24, 78), 3)
    pygame.draw.ellipse(surf, pal["patch"], (cx - 22, 38, 22, 18))
    pygame.draw.circle(surf, pal["eye"], (cx - 13, 46), 5)
    pygame.draw.circle(surf, pal["pupil"], (cx - 14, 46), 2)
    pygame.draw.circle(surf, (255, 255, 255), (cx - 15, 44), 1)
    pygame.draw.circle(surf, pal["patch"], (cx + 8, 32), 9)
    pygame.draw.circle(surf, pal["patch"], (cx - 34, 56), 4)
    pygame.draw.line(surf, pal["gold"], (cx - 36, 62), (cx - 12, 64), 3)
    pygame.draw.circle(surf, pal["patch"], (cx + 2, 100), 10)
    pygame.draw.circle(surf, pal["gold"], (cx + 2, 100), 6)
    return surf


def _render_panda_bishop(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _panda_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=42, h=18)
    robe_pts = [(cx - 30, 116), (cx - 20, 74), (cx + 20, 74), (cx + 30, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], robe_pts)
    pygame.draw.polygon(surf, pal["accent"], [(cx - 22, 114), (cx - 14, 76), (cx + 14, 76), (cx + 22, 114)])
    pygame.draw.polygon(surf, pal["outline"], robe_pts, 3)
    for ang in range(-3, 4):
        bx = cx + ang * 7
        by = 82 + abs(ang) * 2
        pygame.draw.circle(surf, pal["gold_dark"], (bx, by), 5)
        pygame.draw.circle(surf, pal["gold"], (bx, by), 3)
    miter_pts = [(cx - 24, 52), (cx - 20, 30), (cx, 12), (cx + 20, 30), (cx + 24, 52)]
    pygame.draw.polygon(surf, pal["accent"], miter_pts)
    pygame.draw.polygon(surf, pal["outline"], miter_pts, 3)
    pygame.draw.line(surf, pal["gold"], (cx - 4, 34), (cx + 12, 22), 5)
    pygame.draw.circle(surf, pal["outline"], (cx, 12), 8)
    pygame.draw.circle(surf, pal["gold"], (cx, 12), 5)
    _draw_panda_head(surf, pal, cx=cx, cy=64, rad=22, mood="happy", ear_scale=0.85)
    return surf


def _render_panda_queen(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _panda_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)
    dress_pts = [(cx - 36, 116), (cx - 22, 74), (cx + 22, 74), (cx + 36, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], dress_pts)
    pygame.draw.polygon(surf, pal["accent"], [(cx - 28, 114), (cx - 16, 76), (cx + 16, 76), (cx + 28, 114)])
    pygame.draw.polygon(surf, pal["outline"], dress_pts, 3)
    pygame.draw.line(surf, pal["gold"], (cx, 80), (cx, 114), 6)
    pygame.draw.circle(surf, pal["outline"], (cx, 94), 9)
    pygame.draw.circle(surf, pal["gem"], (cx, 94), 6)
    _draw_panda_head(surf, pal, cx=cx, cy=64, rad=24, mood="happy", ear_scale=0.9)
    crown_pts = [(cx - 28, 42), (cx - 34, 18), (cx - 16, 30), (cx, 10), (cx + 16, 30), (cx + 34, 18), (cx + 28, 42)]
    pygame.draw.polygon(surf, pal["gold"], crown_pts)
    pygame.draw.polygon(surf, pal["outline"], crown_pts, 3)
    for px, py in ((cx - 34, 17), (cx, 10), (cx + 34, 17)):
        pygame.draw.circle(surf, pal["outline"], (px, py), 6)
        pygame.draw.circle(surf, pal["gem"], (px, py), 4)
    return surf


def _render_panda_king(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _panda_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=48, h=18)
    cape_pts = [(cx - 40, 116), (cx - 28, 72), (cx + 28, 72), (cx + 40, 116)]
    pygame.draw.polygon(surf, pal["accent_dark"], cape_pts)
    pygame.draw.polygon(surf, pal["accent"], [(cx - 32, 114), (cx - 22, 75), (cx + 22, 75), (cx + 32, 114)])
    pygame.draw.polygon(surf, pal["outline"], cape_pts, 3)
    pygame.draw.rect(surf, pal["gold"], (cx - 10, 78, 20, 36), border_radius=4)
    pygame.draw.rect(surf, pal["outline"], (cx - 10, 78, 20, 36), 2, border_radius=4)
    pygame.draw.circle(surf, pal["gem"], (cx, 96), 6)
    _draw_panda_head(surf, pal, cx=cx, cy=68, rad=24, mood="happy", ear_scale=0.9)
    crown_base = pygame.Rect(cx - 26, 30, 52, 16)
    pygame.draw.rect(surf, pal["gold"], crown_base, border_radius=5)
    pygame.draw.rect(surf, pal["outline"], crown_base, 3, border_radius=5)
    pygame.draw.circle(surf, pal["gem"], (cx, 38), 4)
    pygame.draw.circle(surf, pal["accent"], (cx - 15, 38), 3)
    pygame.draw.circle(surf, pal["accent"], (cx + 15, 38), 3)
    v_bar = pygame.Rect(cx - 5, 6, 10, 26)
    h_bar = pygame.Rect(cx - 14, 12, 28, 10)
    pygame.draw.rect(surf, pal["outline"], v_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["outline"], h_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["gold"], v_bar, border_radius=2)
    pygame.draw.rect(surf, pal["gold"], h_bar, border_radius=2)
    return surf


# =============================================================================
# 4. EJÉRCITO CLÁSICO ORIGINAL (PIEZAS STAUNTON ORIGINALES DE AJEDREZ)
# =============================================================================
def _classic_palette(color: str) -> dict:
    if color == "w":
        return {
            "body": (246, 242, 228),
            "shade": (208, 200, 180),
            "outline": (30, 28, 26),
            "trim": (212, 174, 78),
            "base": (236, 230, 212),
            "base_dark": (184, 176, 156),
            "accent": (186, 148, 62),
        }
    return {
        "body": (44, 46, 54),
        "shade": (24, 26, 32),
        "outline": (232, 212, 156),
        "trim": (218, 182, 92),
        "base": (34, 36, 44),
        "base_dark": (18, 20, 26),
        "accent": (196, 156, 68),
    }


def _render_classic_pawn(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _classic_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=38, h=18)
    stem = [(cx - 24, 114), (cx - 14, 72), (cx + 14, 72), (cx + 24, 114)]
    pygame.draw.polygon(surf, pal["body"], stem)
    pygame.draw.polygon(surf, pal["outline"], stem, 4)
    collar = pygame.Rect(cx - 22, 66, 44, 12)
    pygame.draw.rect(surf, pal["shade"], collar, border_radius=6)
    pygame.draw.rect(surf, pal["outline"], collar, 3, border_radius=6)
    pygame.draw.circle(surf, pal["body"], (cx, 48), 22)
    pygame.draw.circle(surf, pal["outline"], (cx, 48), 22, 4)
    return surf


def _render_classic_rook(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _classic_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=44, h=18)
    body = [(cx - 32, 114), (cx - 26, 50), (cx + 26, 50), (cx + 32, 114)]
    pygame.draw.polygon(surf, pal["body"], body)
    pygame.draw.polygon(surf, pal["outline"], body, 4)
    top = pygame.Rect(cx - 36, 42, 72, 14)
    pygame.draw.rect(surf, pal["shade"], top, border_radius=4)
    pygame.draw.rect(surf, pal["outline"], top, 3, border_radius=4)
    for bx in (cx - 36, cx - 10, cx + 16):
        m = pygame.Rect(bx, 20, 20, 24)
        pygame.draw.rect(surf, pal["body"], m, border_radius=3)
        pygame.draw.rect(surf, pal["outline"], m, 3, border_radius=3)
    return surf


def _render_classic_knight(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _classic_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=44, h=18)
    horse = [
        (cx - 28, 114), (cx - 22, 86), (cx - 10, 68), (cx - 38, 70),
        (cx - 44, 54), (cx - 34, 40), (cx - 14, 28), (cx - 6, 14),
        (cx + 10, 26), (cx + 26, 48), (cx + 26, 82), (cx + 28, 114),
    ]
    pygame.draw.polygon(surf, pal["body"], horse)
    pygame.draw.polygon(surf, pal["outline"], horse, 4)
    pygame.draw.circle(surf, pal["outline"], (cx - 16, 46), 4)
    pygame.draw.line(surf, pal["trim"], (cx + 12, 34), (cx + 18, 96), 5)
    return surf


def _render_classic_bishop(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _classic_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=42, h=18)
    body = [(cx - 28, 114), (cx - 18, 70), (cx + 18, 70), (cx + 28, 114)]
    pygame.draw.polygon(surf, pal["body"], body)
    pygame.draw.polygon(surf, pal["outline"], body, 4)
    miter = [(cx - 24, 68), (cx - 22, 42), (cx, 14), (cx + 22, 42), (cx + 24, 68)]
    pygame.draw.polygon(surf, pal["body"], miter)
    pygame.draw.polygon(surf, pal["outline"], miter, 4)
    pygame.draw.line(surf, pal["trim"], (cx - 4, 46), (cx + 14, 30), 6)
    pygame.draw.circle(surf, pal["body"], (cx, 12), 8)
    pygame.draw.circle(surf, pal["outline"], (cx, 12), 8, 3)
    return surf


def _render_classic_queen(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _classic_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=46, h=18)
    body = [(cx - 32, 114), (cx - 20, 62), (cx + 20, 62), (cx + 32, 114)]
    pygame.draw.polygon(surf, pal["body"], body)
    pygame.draw.polygon(surf, pal["outline"], body, 4)
    crown = [
        (cx - 28, 64), (cx - 38, 26), (cx - 16, 46), (cx, 18),
        (cx + 16, 46), (cx + 38, 26), (cx + 28, 64),
    ]
    pygame.draw.polygon(surf, pal["body"], crown)
    pygame.draw.polygon(surf, pal["outline"], crown, 4)
    for px, py in ((cx - 38, 24), (cx, 16), (cx + 38, 24)):
        pygame.draw.circle(surf, pal["trim"], (px, py), 6)
        pygame.draw.circle(surf, pal["outline"], (px, py), 6, 2)
    return surf


def _render_classic_king(color: str) -> pygame.Surface:
    surf = pygame.Surface((144, 144), pygame.SRCALPHA)
    pal = _classic_palette(color)
    cx = 72
    _draw_pedestal(surf, pal, y_bot=132, half_w=48, h=18)
    body = [(cx - 34, 114), (cx - 24, 58), (cx + 24, 58), (cx + 34, 114)]
    pygame.draw.polygon(surf, pal["body"], body)
    pygame.draw.polygon(surf, pal["outline"], body, 4)
    top = pygame.Rect(cx - 30, 38, 60, 24)
    pygame.draw.rect(surf, pal["body"], top, border_radius=10)
    pygame.draw.rect(surf, pal["outline"], top, 4, border_radius=10)
    v_bar = pygame.Rect(cx - 5, 8, 10, 30)
    h_bar = pygame.Rect(cx - 15, 14, 30, 10)
    pygame.draw.rect(surf, pal["outline"], v_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["outline"], h_bar.inflate(4, 4), border_radius=3)
    pygame.draw.rect(surf, pal["trim"], v_bar, border_radius=2)
    pygame.draw.rect(surf, pal["trim"], h_bar, border_radius=2)
    return surf


_FACTION_RENDERERS = {
    "gods": {
        "P": _render_god_pawn,
        "R": _render_god_rook,
        "N": _render_god_knight,
        "B": _render_god_bishop,
        "Q": _render_god_queen,
        "K": _render_god_king,
    },
    "classic": {
        "P": _render_classic_pawn,
        "R": _render_classic_rook,
        "N": _render_classic_knight,
        "B": _render_classic_bishop,
        "Q": _render_classic_queen,
        "K": _render_classic_king,
    },
    "aliens": {
        "P": _render_alien_pawn,
        "R": _render_alien_rook,
        "N": _render_alien_knight,
        "B": _render_alien_bishop,
        "Q": _render_alien_queen,
        "K": _render_alien_king,
    },
    "pandas": {
        "P": _render_panda_pawn,
        "R": _render_panda_rook,
        "N": _render_panda_knight,
        "B": _render_panda_bishop,
        "Q": _render_panda_queen,
        "K": _render_panda_king,
    },
}


class PandaArtBank:
    """Caché bajo demanda de sprites 2x supersampled para Dioses, Originales, Alienígenas y Pandas."""

    def __init__(self, sq_size: int = 72) -> None:
        self.sq_size = sq_size
        self.pieces: Dict[Tuple[str, str], pygame.Surface] = {}
        self.mini_pieces: Dict[Tuple[str, str], pygame.Surface] = {}
        self.avatars: Dict[Tuple[str, str, str, int], pygame.Surface] = {}

    def _ensure_piece(self, faction: str, code: str) -> None:
        fac = faction if faction in _FACTION_RENDERERS else "classic"
        key = (fac, code)
        if key not in self.pieces:
            color, kind = code[0], code[1]
            hi = _FACTION_RENDERERS[fac][kind](color)
            self.pieces[key] = pygame.transform.smoothscale(hi, (self.sq_size, self.sq_size))
            self.mini_pieces[key] = pygame.transform.smoothscale(hi, (26, 26))

    def get_piece(self, code: str, faction: str = "classic") -> pygame.Surface:
        fac = faction if faction in _FACTION_RENDERERS else "classic"
        self._ensure_piece(fac, code)
        return self.pieces[(fac, code)]

    def get_mini(self, code: str, faction: str = "classic") -> pygame.Surface:
        fac = faction if faction in _FACTION_RENDERERS else "classic"
        self._ensure_piece(fac, code)
        return self.mini_pieces[(fac, code)]

    def get_avatar(self, color: str = "w", mood: str = "happy", size: int = 48, faction: str = "classic") -> pygame.Surface:
        fac = faction if faction in _FACTION_RENDERERS else "classic"
        key = (fac, color, mood, size)
        if key not in self.avatars:
            hi = pygame.Surface((128, 128), pygame.SRCALPHA)
            if fac == "gods":
                pal = _god_palette(color)
                pygame.draw.circle(hi, pal["outline"], (64, 64), 60)
                pygame.draw.circle(hi, pal["gold_dark"], (64, 64), 56)
                pygame.draw.circle(hi, pal["energy"], (64, 64), 48, 4)
                king_hi = _render_god_king(color)
                hi.blit(pygame.transform.smoothscale(king_hi, (108, 108)), (10, 10))
                pygame.draw.circle(hi, pal["gold"], (64, 64), 60, 5)
            elif fac == "classic":
                pal = _classic_palette(color)
                pygame.draw.circle(hi, pal["base_dark"], (64, 64), 60)
                pygame.draw.circle(hi, pal["accent"], (64, 64), 54)
                king_hi = _render_classic_king(color)
                hi.blit(pygame.transform.smoothscale(king_hi, (104, 104)), (12, 12))
                pygame.draw.circle(hi, pal["outline"], (64, 64), 60, 5)
            elif fac == "aliens":
                pal = _alien_palette(color)
                pygame.draw.circle(hi, pal["armor_dark"], (64, 64), 60)
                pygame.draw.circle(hi, pal["accent_dark"], (64, 64), 54)
                _draw_alien_head(hi, pal, 64, 70, 34, antennae=True)
                pygame.draw.circle(hi, pal["outline"], (64, 64), 60, 5)
            else:
                pal = _panda_palette(color)
                pygame.draw.circle(hi, pal["accent_dark"], (64, 64), 60)
                pygame.draw.circle(hi, pal["accent"], (64, 64), 54)
                pygame.draw.circle(hi, pal["gold"], (64, 64), 60, 5)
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
    """Dibuja un tallo/pilar decorativo a los costados del tablero."""
    seg_h = 54
    y = y_top
    idx = 0
    while y < y_bot:
        h = min(seg_h - 4, y_bot - y)
        if h > 6:
            rect = pygame.Rect(x - width // 2, y, width, h)
            pygame.draw.rect(surf, dark_col, rect.inflate(2, 0), border_radius=4)
            pygame.draw.rect(surf, main_col, rect, border_radius=4)
            hi = pygame.Rect(x - width // 4, y + 3, max(2, width // 4), max(2, h - 6))
            hi_col = tuple(min(255, c + 36) for c in main_col)
            pygame.draw.rect(surf, hi_col, hi, border_radius=2)
            pygame.draw.rect(surf, dark_col, (x - width // 2 - 3, y + h - 3, width + 6, 5), border_radius=2)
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
