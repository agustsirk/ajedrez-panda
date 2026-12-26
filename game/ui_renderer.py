# -*- coding: utf-8 -*-
"""
Renderizador completo 720x720 para Ajedrez Panda (R36 Ultra).
Dibuja:
- Menú principal con héroes Panda y marcador familiar (Iker vs Papá)
- Salas Wi-Fi LAN (Crear Sala Host / Unirse / IP Manual) y configuración vs IA
- Tablero 576x576 con marcos de bambú, animaciones suaves, partículas, flecha de pista,
  cursor remoto de la otra consola, burbujas de emotes Panda, selector de coronación,
  menú de pausa y pantalla de victoria.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Dict, List, Optional, Tuple
import pygame

from config import (
    AI_LEVELS,
    BOARD_PX,
    BOARD_THEMES,
    BOARD_X,
    BOARD_Y,
    CLOCK_OPTIONS,
    FILES,
    PANDA_EMOTES,
    PIECE_LETTER_ES,
    PIECE_NAMES_ES,
    RANKS,
    SCREEN_H,
    SCREEN_W,
    SQ_SIZE,
)
from game.chess_engine import ChessGame, Move
from game.panda_art import PandaArtBank, draw_bamboo_stalk


def _load_font(size: int, bold: bool = True) -> pygame.font.Font:
    for name in ("dejavusans", "monospace", "freesansbold", None):
        try:
            if name is None:
                return pygame.font.Font(None, size)
            return pygame.font.SysFont(name, size, bold=bold)
        except Exception:
            continue
    return pygame.font.Font(None, size)


@dataclass
class LeafParticle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    phase: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    kind: str = "leaf"  # 'leaf' | 'spark'


@dataclass
class MoveAnim:
    piece: str
    fr: int
    fc: int
    tr: int
    tc: int
    elapsed: float = 0.0
    duration: float = 0.18


def fmt_clock(seconds: float) -> str:
    sec = max(0, int(math.ceil(seconds)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


class PandaUIRenderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.art = PandaArtBank(SQ_SIZE)
        self.t: float = 0.0

        # Fuentes nítidas (DejaVu Sans / Monospace / fallback seguro para ArkOS)
        self.f_title = _load_font(46, bold=True)
        self.f_h1 = _load_font(30, bold=True)
        self.f_h2 = _load_font(22, bold=True)
        self.f_body = _load_font(18, bold=True)
        self.f_sm = _load_font(15, bold=True)
        self.f_xs = _load_font(12, bold=True)
        self.f_coord = _load_font(15, bold=True)

        # Hojas ambientales suaves
        self.ambient_leaves: List[LeafParticle] = []
        for _ in range(14):
            self.ambient_leaves.append(
                LeafParticle(
                    x=random.uniform(0, SCREEN_W),
                    y=random.uniform(0, SCREEN_H),
                    vx=random.uniform(-14, 14),
                    vy=random.uniform(12, 26),
                    size=random.uniform(6, 11),
                    phase=random.uniform(0, math.tau),
                    life=1.0,
                    max_life=1.0,
                    color=(130, 198, 102),
                    kind="leaf",
                )
            )
        self.fx_particles: List[LeafParticle] = []
        self.move_anim: Optional[MoveAnim] = None

    def trigger_move_anim(self, piece: str, fr: int, fc: int, tr: int, tc: int) -> None:
        self.move_anim = MoveAnim(piece=piece, fr=fr, fc=fc, tr=tr, tc=tc)

    def spawn_burst(
        self,
        sq_r: int,
        sq_c: int,
        flipped: bool,
        color: Tuple[int, int, int] = (255, 224, 92),
        count: int = 16,
    ) -> None:
        px, py = self.square_center(sq_r, sq_c, flipped)
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(45, 165)
            self.fx_particles.append(
                LeafParticle(
                    x=px,
                    y=py,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 20,
                    size=random.uniform(4, 8),
                    phase=random.uniform(0, math.tau),
                    life=0.0,
                    max_life=random.uniform(0.35, 0.72),
                    color=color,
                    kind="spark",
                )
            )

    def update(self, dt: float) -> None:
        self.t += dt
        for lf in self.ambient_leaves:
            lf.x += (lf.vx + math.sin(self.t * 1.6 + lf.phase) * 10.0) * dt
            lf.y += lf.vy * dt
            if lf.y > SCREEN_H + 16:
                lf.y = -16
                lf.x = random.uniform(0, SCREEN_W)
            if lf.x < -20:
                lf.x = SCREEN_W + 16
            elif lf.x > SCREEN_W + 20:
                lf.x = -16

        alive: List[LeafParticle] = []
        for p in self.fx_particles:
            p.life += dt
            if p.life < p.max_life:
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.vy += 180.0 * dt
                alive.append(p)
        self.fx_particles = alive

        if self.move_anim is not None:
            self.move_anim.elapsed += dt
            if self.move_anim.elapsed >= self.move_anim.duration:
                self.move_anim = None

    @staticmethod
    def board_to_screen(r: int, c: int, flipped: bool) -> Tuple[int, int]:
        sr = (7 - r) if flipped else r
        sc = (7 - c) if flipped else c
        return BOARD_X + sc * SQ_SIZE, BOARD_Y + sr * SQ_SIZE

    @staticmethod
    def square_center(r: int, c: int, flipped: bool) -> Tuple[int, int]:
        x, y = PandaUIRenderer.board_to_screen(r, c, flipped)
        return x + SQ_SIZE // 2, y + SQ_SIZE // 2

    @staticmethod
    def screen_to_board(mx: int, my: int, flipped: bool) -> Optional[Tuple[int, int]]:
        if not (BOARD_X <= mx < BOARD_X + BOARD_PX and BOARD_Y <= my < BOARD_Y + BOARD_PX):
            return None
        sc = (mx - BOARD_X) // SQ_SIZE
        sr = (my - BOARD_Y) // SQ_SIZE
        r = (7 - sr) if flipped else sr
        c = (7 - sc) if flipped else sc
        return (int(r), int(c))

    def _draw_bg(self, theme: dict, show_bamboo_rails: bool = True) -> None:
        top = theme["bg_top"]
        bot = theme["bg_bot"]
        # Degradado vertical rápido por bandas
        bands = 24
        bh = SCREEN_H // bands
        for i in range(bands):
            k = i / max(1, bands - 1)
            col = (
                int(top[0] + (bot[0] - top[0]) * k),
                int(top[1] + (bot[1] - top[1]) * k),
                int(top[2] + (bot[2] - top[2]) * k),
            )
            pygame.draw.rect(self.screen, col, (0, i * bh, SCREEN_W, bh + 1))

        # Hojas suaves flotando
        leaf_col = theme["leaf_color"]
        for lf in self.ambient_leaves:
            ang = math.sin(self.t * 2.0 + lf.phase) * 0.5
            pts = [
                (lf.x - lf.size, lf.y),
                (lf.x, lf.y - lf.size * 0.45 + ang * 4),
                (lf.x + lf.size, lf.y),
                (lf.x, lf.y + lf.size * 0.45 + ang * 4),
            ]
            pygame.draw.polygon(self.screen, leaf_col, pts)

        if show_bamboo_rails:
            draw_bamboo_stalk(
                self.screen, 24, 72, 648, 16,
                theme["frame_inner"], theme["frame_dark"], theme["leaf_color"],
            )
            draw_bamboo_stalk(
                self.screen, SCREEN_W - 24, 72, 648, 16,
                theme["frame_inner"], theme["frame_dark"], theme["leaf_color"],
            )

    def _draw_text(
        self,
        text: str,
        font: pygame.font.Font,
        color: Tuple[int, int, int],
        pos: Tuple[int, int],
        align: str = "topleft",
        shadow: bool = True,
    ) -> pygame.Rect:
        surf = font.render(text, True, color)
        rect = surf.get_rect(**{align: pos})
        if shadow:
            sh = font.render(text, True, (10, 14, 12))
            self.screen.blit(sh, (rect.x + 2, rect.y + 2))
        self.screen.blit(surf, rect)
        return rect

    def _draw_card(
        self,
        rect: pygame.Rect,
        theme: dict,
        selected: bool = False,
        fill_override: Optional[Tuple[int, int, int]] = None,
    ) -> None:
        fill = fill_override or (
            tuple(min(255, c + 24) for c in theme["panel_bg"]) if selected else theme["panel_bg"]
        )
        border = theme["accent"] if selected else theme["panel_border"]
        bw = 3 if selected else 2
        pygame.draw.rect(self.screen, fill, rect, border_radius=14)
        pygame.draw.rect(self.screen, border, rect, width=bw, border_radius=14)

    # =========================================================================
    # 1. PANTALLA DE TÍTULO
    # =========================================================================
    def draw_title(
        self,
        theme_idx: int,
        menu_idx: int,
        menu_items: List[Tuple[str, str]],
        stats: dict,
        local_ip: str,
    ) -> List[pygame.Rect]:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        # Tallos de bambú decorativos a los costados
        draw_bamboo_stalk(self.screen, 32, 16, 704, 18, theme["frame_inner"], theme["frame_dark"], theme["leaf_color"])
        draw_bamboo_stalk(self.screen, SCREEN_W - 32, 16, 704, 18, theme["frame_inner"], theme["frame_dark"], theme["leaf_color"])

        # Encabezado con los dos Reyes Panda (Blanco y Sombra)
        bob = int(math.sin(self.t * 3.0) * 4)
        w_king = pygame.transform.smoothscale(self.art.get_piece("wK"), (92, 92))
        b_king = pygame.transform.smoothscale(self.art.get_piece("bK"), (92, 92))
        self.screen.blit(w_king, (82, 34 + bob))
        self.screen.blit(b_king, (SCREEN_W - 174, 34 - bob))

        self._draw_text("AJEDREZ PANDA", self.f_title, theme["accent"], (SCREEN_W // 2, 64), align="center")
        self._draw_text(
            "IKER vs PAPÁ  •  R36 ULTRA 2 CONSOLAS",
            self.f_body,
            (236, 246, 232),
            (SCREEN_W // 2, 106),
            align="center",
        )

        # Marcador familiar persistente
        score_rect = pygame.Rect(102, 134, SCREEN_W - 204, 46)
        self._draw_card(score_rect, theme, selected=False)
        ik_w = int(stats.get("iker_wins", 0))
        pa_w = int(stats.get("papa_wins", 0))
        dr = int(stats.get("draws", 0))
        self._draw_text(
            f"MARCADOR FAMILIAR:   IKER {ik_w}   •   TABLAS {dr}   •   PAPÁ {pa_w}",
            self.f_sm,
            (250, 236, 178),
            score_rect.center,
            align="center",
        )

        # Opciones del menú
        item_rects: List[pygame.Rect] = []
        y0 = 198
        card_h = 68
        gap = 10
        for idx, (title, sub) in enumerate(menu_items):
            r = pygame.Rect(88, y0 + idx * (card_h + gap), SCREEN_W - 176, card_h)
            sel = idx == menu_idx
            self._draw_card(r, theme, selected=sel)
            if sel:
                # Indicador animado de garra/bambú
                px = r.x + 18 + int(math.sin(self.t * 8.0) * 3)
                pygame.draw.polygon(
                    self.screen,
                    theme["accent"],
                    [(px, r.centery - 9), (px + 14, r.centery), (px, r.centery + 9)],
                )
            tx = r.x + 44
            self._draw_text(
                title,
                self.f_h2,
                theme["accent"] if sel else (244, 248, 242),
                (tx, r.y + 12),
            )
            self._draw_text(sub, self.f_sm, (194, 214, 194), (tx, r.y + 40), shadow=False)
            item_rects.append(r)

        # Barra inferior informativa
        bot = pygame.Rect(0, SCREEN_H - 44, SCREEN_W, 44)
        pygame.draw.rect(self.screen, (10, 20, 14), bot)
        pygame.draw.line(self.screen, theme["panel_border"], (0, bot.y), (SCREEN_W, bot.y), 2)
        self._draw_text(
            f"[A] Elegir   [L2] Tema: {theme['name']}   Wi-Fi IP: {local_ip}",
            self.f_sm,
            (218, 234, 216),
            bot.center,
            align="center",
            shadow=False,
        )
        return item_rects

    # =========================================================================
    # 2. SALA WIFI LAN (HOST)
    # =========================================================================
    def draw_host_lobby(
        self,
        theme_idx: int,
        local_ip: str,
        client_connected: bool,
        host_name: str,
        guest_name: str,
        iker_color_mode: int,  # 0=Blancas, 1=Negras, 2=Aleatorio
        clock_idx: int,
        hints_allowed: bool,
        cursor_row: int,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        self._draw_text("CREAR SALA WIFI (2 R36 ULTRA)", self.f_h1, theme["accent"], (SCREEN_W // 2, 46), align="center")

        # Tarjeta de estado de conexión
        st_rect = pygame.Rect(58, 86, SCREEN_W - 116, 118)
        self._draw_card(st_rect, theme, selected=client_connected)

        # Avatares enfrentados
        self.screen.blit(self.art.get_avatar("w", "happy", 70), (st_rect.x + 22, st_rect.y + 24))
        self.screen.blit(
            self.art.get_avatar("b", "happy" if client_connected else "think", 70),
            (st_rect.right - 92, st_rect.y + 24),
        )

        ip_txt = f"IP DE ESTA CONSOLA:  {local_ip}"
        self._draw_text(ip_txt, self.f_h2, (255, 242, 186), (SCREEN_W // 2, st_rect.y + 30), align="center")
        if client_connected:
            self._draw_text(
                f"¡OTRA R36 ULTRA CONECTADA! ({host_name} vs {guest_name})",
                self.f_body,
                (110, 248, 150),
                (SCREEN_W // 2, st_rect.y + 68),
                align="center",
            )
            self._draw_text(
                "Pulsa [A] en 'INICIAR PARTIDA' para empezar",
                self.f_sm,
                (224, 244, 226),
                (SCREEN_W // 2, st_rect.y + 94),
                align="center",
                shadow=False,
            )
        else:
            dots = "." * (1 + int(self.t * 3) % 3)
            self._draw_text(
                f"Esperando la otra R36 Ultra en el mismo Wi-Fi{dots}",
                self.f_body,
                (255, 210, 120),
                (SCREEN_W // 2, st_rect.y + 68),
                align="center",
            )
            self._draw_text(
                "En la otra consola elige: UNIRSE A SALA WIFI",
                self.f_sm,
                (198, 220, 200),
                (SCREEN_W // 2, st_rect.y + 94),
                align="center",
                shadow=False,
            )

        color_labels = ["IKER = BLANCAS (Empieza)", "IKER = NEGRAS", "ALEATORIO"]
        rows = [
            ("QUIÉN JUEGA EN ESTA CONSOLA (HOST)", f"<  {host_name}  >   (Rival: {guest_name})"),
            ("COLOR DE PIEZAS", f"<  {color_labels[iker_color_mode]}  >"),
            ("RELOJ DE PARTIDA", f"<  {CLOCK_OPTIONS[clock_idx][1]}  >"),
            ("PISTAS DEL MAESTRO PANDA (X)", f"<  {'ACTIVADAS' if hints_allowed else 'DESACTIVADAS'}  >"),
            (
                "¡INICIAR PARTIDA!" if client_connected else "ESPERANDO A LA OTRA CONSOLA...",
                "Pulsa [A] para comenzar el duelo" if client_connected else "Se activará en cuanto se conecte",
            ),
        ]

        y0 = 228
        for i, (lbl, val) in enumerate(rows):
            r = pygame.Rect(58, y0 + i * 82, SCREEN_W - 116, 70)
            sel = i == cursor_row
            fill_ov = None
            if i == 4:
                fill_ov = (38, 124, 62) if client_connected else (46, 56, 50)
            self._draw_card(r, theme, selected=sel, fill_override=fill_ov)
            if i == 4:
                self._draw_text(lbl, self.f_h2, (255, 255, 255), (r.centerx, r.y + 22), align="center")
                self._draw_text(val, self.f_sm, (220, 240, 222), (r.centerx, r.y + 48), align="center", shadow=False)
            else:
                self._draw_text(lbl, self.f_sm, (192, 218, 194), (r.x + 22, r.y + 11), shadow=False)
                self._draw_text(val, self.f_h2, theme["accent"] if sel else (246, 250, 244), (r.x + 22, r.y + 34))

        self._draw_text(
            "[↑/↓] Mover   [←/→] Cambiar opción   [A] Iniciar   [B] Volver",
            self.f_sm,
            (218, 234, 216),
            (SCREEN_W // 2, SCREEN_H - 26),
            align="center",
            shadow=False,
        )

    # =========================================================================
    # 3. SALA WIFI LAN (UNIRSE / CLIENTE)
    # =========================================================================
    def draw_join_lobby(
        self,
        theme_idx: int,
        status_text: str,
        connected: bool,
        local_ip: str,
        manual_mode: bool,
        ip_octets: List[int],
        octet_idx: int,
        host_summary: str,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        self._draw_text("UNIRSE POR WIFI (2ª R36 ULTRA)", self.f_h1, theme["accent"], (SCREEN_W // 2, 52), align="center")

        # Radar animado de búsqueda con Panda
        cx, cy = SCREEN_W // 2, 200
        for k in range(3):
            rad = 34 + ((int(self.t * 48) + k * 34) % 98)
            col = (104, 242, 146) if connected else theme["accent"]
            pygame.draw.circle(self.screen, col, (cx, cy), rad, width=2)
        self.screen.blit(self.art.get_avatar("w", "happy" if connected else "think", 96), (cx - 48, cy - 48))

        box = pygame.Rect(58, 318, SCREEN_W - 116, 128)
        self._draw_card(box, theme, selected=connected)
        self._draw_text(
            status_text,
            self.f_h2,
            (116, 248, 152) if connected else (255, 224, 120),
            (box.centerx, box.y + 34),
            align="center",
        )
        if connected:
            self._draw_text(
                host_summary or "Esperando que el Anfitrión pulse INICIAR...",
                self.f_body,
                (236, 246, 236),
                (box.centerx, box.y + 72),
                align="center",
            )
            self._draw_text(
                "La partida empezará automáticamente en ambas consolas",
                self.f_sm,
                (190, 220, 194),
                (box.centerx, box.y + 102),
                align="center",
                shadow=False,
            )
        else:
            self._draw_text(
                f"Tu IP Wi-Fi: {local_ip}",
                self.f_body,
                (214, 234, 216),
                (box.centerx, box.y + 72),
                align="center",
            )
            self._draw_text(
                "Asegúrate de que ambas R36 Ultra estén en el mismo Wi-Fi",
                self.f_sm,
                (190, 214, 192),
                (box.centerx, box.y + 102),
                align="center",
                shadow=False,
            )

        # Panel opcional de IP manual (por si un router bloquea Broadcast UDP)
        ip_box = pygame.Rect(58, 470, SCREEN_W - 116, 166)
        self._draw_card(ip_box, theme, selected=manual_mode)
        self._draw_text(
            "CONEXIÓN DIRECTA POR IP (Opcional — Pulsa [Y])",
            self.f_body,
            theme["accent"] if manual_mode else (196, 216, 198),
            (ip_box.centerx, ip_box.y + 24),
            align="center",
        )
        # 4 octetos editables con D-Pad
        start_x = ip_box.centerx - 196
        for i in range(4):
            ocell = pygame.Rect(start_x + i * 102, ip_box.y + 54, 86, 54)
            is_cur = manual_mode and i == octet_idx
            pygame.draw.rect(
                self.screen,
                (44, 88, 54) if is_cur else (22, 38, 28),
                ocell,
                border_radius=10,
            )
            pygame.draw.rect(
                self.screen,
                theme["accent"] if is_cur else theme["panel_border"],
                ocell,
                width=3 if is_cur else 2,
                border_radius=10,
            )
            self._draw_text(f"{ip_octets[i]:03d}", self.f_h1, (255, 255, 255), ocell.center, align="center")
            if i < 3:
                self._draw_text(".", self.f_h1, (220, 235, 220), (ocell.right + 8, ocell.centery), align="center")

        hint_ip = (
            "[←/→] Elegir bloque  [↑/↓] ±1  [L1/R1] ±10  [A] Conectar"
            if manual_mode
            else "Si el autodescubrimiento tarda, pulsa [Y] y escribe la IP del Host"
        )
        self._draw_text(hint_ip, self.f_sm, (214, 232, 214), (ip_box.centerx, ip_box.y + 134), align="center", shadow=False)

        self._draw_text(
            "[Y] IP Manual   [B] Volver al Menú",
            self.f_sm,
            (218, 234, 216),
            (SCREEN_W // 2, SCREEN_H - 26),
            align="center",
            shadow=False,
        )

    # =========================================================================
    # 4. CONFIGURACIÓN 1 JUGADOR (VS PANDA IA) O LOCAL 2P
    # =========================================================================
    def draw_local_setup(
        self,
        theme_idx: int,
        vs_ai: bool,
        player_name: str,
        human_color_idx: int,
        ai_level: int,
        clock_idx: int,
        cursor_row: int,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        title = "JUGAR CONTRA PANDA IA" if vs_ai else "IKER vs PAPÁ (1 CONSOLA)"
        self._draw_text(title, self.f_h1, theme["accent"], (SCREEN_W // 2, 54), align="center")

        self.screen.blit(self.art.get_avatar("w", "happy", 76), (170, 96))
        self._draw_text("VS", self.f_h1, theme["accent"], (SCREEN_W // 2, 134), align="center")
        self.screen.blit(self.art.get_avatar("b", "cool", 76), (SCREEN_W - 246, 96))

        if vs_ai:
            lvl = AI_LEVELS[ai_level]
            rows = [
                ("JUGADOR", f"<  {player_name}  >"),
                ("TUS PIEZAS", f"<  {'BLANCAS (Empiezas)' if human_color_idx == 0 else 'NEGRAS'}  >"),
                ("NIVEL DE PANDA IA", f"<  {lvl['name']} — {lvl['subtitle']}  >"),
                ("RELOJ DE PARTIDA", f"<  {CLOCK_OPTIONS[clock_idx][1]}  >"),
                ("¡COMENZAR PARTIDA!", "Pulsa [A] para jugar"),
            ]
        else:
            rows = [
                ("PIEZAS BLANCAS (Empieza)", f"<  {'IKER' if human_color_idx == 0 else 'PAPÁ'}  >"),
                ("PIEZAS NEGRAS", f"{'PAPÁ' if human_color_idx == 0 else 'IKER'} (automático)"),
                ("RELOJ DE PARTIDA", f"<  {CLOCK_OPTIONS[clock_idx][1]}  >"),
                ("¡COMENZAR PARTIDA!", "Pulsa [A] — Pueden pasar la consola o girar con [SELECT]"),
            ]

        y0 = 198
        for i, (lbl, val) in enumerate(rows):
            r = pygame.Rect(58, y0 + i * 94, SCREEN_W - 116, 78)
            sel = i == cursor_row
            is_start = i == len(rows) - 1
            fill_ov = (38, 124, 62) if is_start else None
            self._draw_card(r, theme, selected=sel, fill_override=fill_ov)
            if is_start:
                self._draw_text(lbl, self.f_h2, (255, 255, 255), (r.centerx, r.y + 24), align="center")
                self._draw_text(val, self.f_sm, (224, 244, 224), (r.centerx, r.y + 52), align="center", shadow=False)
            else:
                self._draw_text(lbl, self.f_sm, (192, 218, 194), (r.x + 22, r.y + 12), shadow=False)
                self._draw_text(val, self.f_h2, theme["accent"] if sel else (246, 250, 244), (r.x + 22, r.y + 38))

        self._draw_text(
            "[↑/↓] Mover   [←/→] Cambiar   [A] Empezar   [B] Volver",
            self.f_sm,
            (218, 234, 216),
            (SCREEN_W // 2, SCREEN_H - 26),
            align="center",
            shadow=False,
        )

    # =========================================================================
    # 5. PARTIDA EN VIVO (720x720)
    # =========================================================================
    def draw_match(
        self,
        theme_idx: int,
        game: ChessGame,
        flipped: bool,
        cursor: Tuple[int, int],
        selected_sq: Optional[Tuple[int, int]],
        legal_targets: Dict[Tuple[int, int], Move],
        hint_move: Optional[Tuple[int, int, int, int]],
        remote_cursor: Optional[Tuple[int, int]],
        white_name: str,
        black_name: str,
        clocks: Dict[str, float],
        clock_enabled: bool,
        show_letters: bool,
        status_banner: str,
        is_lan: bool,
        lan_connected: bool,
        active_emote: Optional[Tuple[str, str, str, float]],  # (sender_name, mood, text, ttl)
        ai_thinking: bool,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=True)

        # Marco exterior del tablero
        frame_r = pygame.Rect(BOARD_X - 8, BOARD_Y - 8, BOARD_PX + 16, BOARD_PX + 16)
        pygame.draw.rect(self.screen, theme["frame_dark"], frame_r.inflate(4, 4), border_radius=10)
        pygame.draw.rect(self.screen, theme["frame_outer"], frame_r, border_radius=8)
        pygame.draw.rect(self.screen, theme["accent"], frame_r, width=2, border_radius=8)

        # Casillas 8x8
        last_mv = game.last_move
        w_check_sq = game.find_king("w") if game.is_in_check("w") else None
        b_check_sq = game.find_king("b") if game.is_in_check("b") else None

        for r in range(8):
            for c in range(8):
                sx, sy = self.board_to_screen(r, c, flipped)
                is_light = (r + c) % 2 == 0
                base_col = theme["light_sq"] if is_light else theme["dark_sq"]
                sq_rect = pygame.Rect(sx, sy, SQ_SIZE, SQ_SIZE)
                pygame.draw.rect(self.screen, base_col, sq_rect)

                # Resaltado de última jugada
                if last_mv is not None and ((r == last_mv.fr and c == last_mv.fc) or (r == last_mv.tr and c == last_mv.tc)):
                    ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    ov.fill((250, 206, 68, 92))
                    self.screen.blit(ov, (sx, sy))

                # Resaltado de casilla seleccionada
                if selected_sq == (r, c):
                    ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    ov.fill((255, 224, 72, 130))
                    self.screen.blit(ov, (sx, sy))
                    pygame.draw.rect(self.screen, (255, 232, 86), sq_rect, width=4)

                # Alerta pulsante de Jaque bajo el Rey
                if (r, c) == w_check_sq or (r, c) == b_check_sq:
                    pulse = int(130 + 60 * math.sin(self.t * 9.0))
                    ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    pygame.draw.circle(ov, (235, 36, 48, pulse), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 2)
                    self.screen.blit(ov, (sx, sy))

        # Coordenadas elegantes (filas 1-8 a la izquierda, columnas a-h en el borde inferior del tablero)
        for idx in range(8):
            r_label = RANKS[7 - idx] if flipped else RANKS[idx]
            c_label = FILES[7 - idx] if flipped else FILES[idx]
            self._draw_text(
                r_label,
                self.f_coord,
                (238, 244, 226),
                (BOARD_X - 20, BOARD_Y + idx * SQ_SIZE + SQ_SIZE // 2),
                align="center",
            )
            self._draw_text(
                c_label,
                self.f_xs,
                (236, 240, 218),
                (BOARD_X + idx * SQ_SIZE + SQ_SIZE - 8, BOARD_Y + BOARD_PX - 9),
                align="center",
                shadow=True,
            )

        # Indicador de cursor remoto (otra R36 Ultra en Wi-Fi LAN)
        if remote_cursor is not None:
            rx, ry = self.board_to_screen(remote_cursor[0], remote_cursor[1], flipped)
            ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(ov, (112, 214, 255, 130), (4, 4, SQ_SIZE - 8, SQ_SIZE - 8), width=3, border_radius=8)
            self.screen.blit(ov, (rx, ry))

        # Piezas en el tablero (omitiendo temporalmente la pieza que está en animación de deslizamiento)
        anim = self.move_anim
        for r in range(8):
            for c in range(8):
                p = game.board[r][c]
                if p is None:
                    continue
                if anim is not None and r == anim.tr and c == anim.tc:
                    continue
                sx, sy = self.board_to_screen(r, c, flipped)
                lift = -4 if selected_sq == (r, c) else 0
                self.screen.blit(self.art.get_piece(p), (sx, sy + lift))
                if show_letters:
                    badge = PIECE_LETTER_ES[p[1]]
                    bcol = (20, 24, 28) if p[0] == "w" else (255, 224, 118)
                    bg_b = (252, 248, 232) if p[0] == "w" else (32, 34, 44)
                    br = pygame.Rect(sx + 4, sy + 4, 18, 18)
                    pygame.draw.rect(self.screen, bg_b, br, border_radius=5)
                    pygame.draw.rect(self.screen, bcol, br, width=1, border_radius=5)
                    self._draw_text(badge, self.f_xs, bcol, br.center, align="center", shadow=False)

        # Indicadores de movimientos legales (encima de casillas y alrededor de capturas)
        for (tr, tc), mv in legal_targets.items():
            sx, sy = self.board_to_screen(tr, tc, flipped)
            ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            if mv.captured or mv.is_en_passant:
                rad = SQ_SIZE // 2 - 4 + int(math.sin(self.t * 8.0) * 2)
                pygame.draw.circle(ov, (242, 62, 68, 210), (SQ_SIZE // 2, SQ_SIZE // 2), rad, width=5)
            else:
                pygame.draw.circle(ov, (38, 178, 96, 175), (SQ_SIZE // 2, SQ_SIZE // 2), 12)
                pygame.draw.circle(ov, (255, 255, 255, 190), (SQ_SIZE // 2, SQ_SIZE // 2), 12, width=2)
            self.screen.blit(ov, (sx, sy))

        # Pieza animada deslizándose suavemente (ease-out cúbico)
        if anim is not None:
            k = min(1.0, anim.elapsed / max(0.01, anim.duration))
            ease = 1.0 - (1.0 - k) ** 3
            x0, y0 = self.board_to_screen(anim.fr, anim.fc, flipped)
            x1, y1 = self.board_to_screen(anim.tr, anim.tc, flipped)
            ax = x0 + (x1 - x0) * ease
            ay = y0 + (y1 - y0) * ease - math.sin(k * math.pi) * 14.0
            self.screen.blit(self.art.get_piece(anim.piece), (int(ax), int(ay)))

        # Flecha de Pista del Maestro Panda (botón X)
        if hint_move is not None:
            x0, y0 = self.square_center(hint_move[0], hint_move[1], flipped)
            x1, y1 = self.square_center(hint_move[2], hint_move[3], flipped)
            self._draw_hint_arrow((x0, y0), (x1, y1))

        # Cursor dorado del jugador local (esquinas tipo bambú con pulso suave)
        cx, cy = self.board_to_screen(cursor[0], cursor[1], flipped)
        self._draw_cursor_brackets(cx, cy, theme["accent"])

        # Partículas de captura / celebración
        for p in self.fx_particles:
            ratio = 1.0 - (p.life / p.max_life)
            rad = max(2, int(p.size * ratio))
            pygame.draw.circle(self.screen, p.color, (int(p.x), int(p.y)), rad)

        # Barras de jugadores superior e inferior
        top_color = "w" if flipped else "b"
        bot_color = "b" if flipped else "w"
        self._draw_player_bar(
            y=4,
            color=top_color,
            name=white_name if top_color == "w" else black_name,
            is_turn=(game.turn == top_color and game.result is None),
            in_check=game.is_in_check(top_color),
            captured=game.captured_by_white if top_color == "w" else game.captured_by_black,
            mat_adv=game.material_diff() if top_color == "w" else -game.material_diff(),
            clock_secs=clocks[top_color],
            clock_enabled=clock_enabled,
            theme=theme,
            right_badge=("WIFI OK" if lan_connected else "BUSCANDO...") if is_lan else ("PENSANDO..." if ai_thinking else None),
            right_badge_ok=lan_connected if is_lan else False,
        )
        self._draw_player_bar(
            y=654,
            color=bot_color,
            name=white_name if bot_color == "w" else black_name,
            is_turn=(game.turn == bot_color and game.result is None),
            in_check=game.is_in_check(bot_color),
            captured=game.captured_by_white if bot_color == "w" else game.captured_by_black,
            mat_adv=game.material_diff() if bot_color == "w" else -game.material_diff(),
            clock_secs=clocks[bot_color],
            clock_enabled=clock_enabled,
            theme=theme,
            status_msg=status_banner,
        )

        # Rail derecho compacto con leyenda de botones + última jugada SAN
        self._draw_right_rail(theme, game, is_lan)

        # Burbuja flotante de Emote Panda
        if active_emote is not None:
            sender, mood, etext, ttl = active_emote
            self._draw_emote_bubble(sender, mood, etext, theme)

    def _draw_cursor_brackets(self, x: int, y: int, color: Tuple[int, int, int]) -> None:
        pad = 2 + int(math.sin(self.t * 7.0) * 1.5)
        L = 16
        w = 4
        x0, y0 = x + pad, y + pad
        x1, y1 = x + SQ_SIZE - pad, y + SQ_SIZE - pad
        # Sombra oscura debajo para máxima visibilidad sobre casillas claras y oscuras
        for ox, oy, col, lw in ((1, 1, (16, 20, 18), w + 2), (0, 0, color, w)):
            # Top-left
            pygame.draw.line(self.screen, col, (x0 + ox, y0 + oy), (x0 + L + ox, y0 + oy), lw)
            pygame.draw.line(self.screen, col, (x0 + ox, y0 + oy), (x0 + ox, y0 + L + oy), lw)
            # Top-right
            pygame.draw.line(self.screen, col, (x1 + ox, y0 + oy), (x1 - L + ox, y0 + oy), lw)
            pygame.draw.line(self.screen, col, (x1 + ox, y0 + oy), (x1 + ox, y0 + L + oy), lw)
            # Bottom-left
            pygame.draw.line(self.screen, col, (x0 + ox, y1 + oy), (x0 + L + ox, y1 + oy), lw)
            pygame.draw.line(self.screen, col, (x0 + ox, y1 + oy), (x0 + ox, y1 - L + oy), lw)
            # Bottom-right
            pygame.draw.line(self.screen, col, (x1 + ox, y1 + oy), (x1 - L + ox, y1 + oy), lw)
            pygame.draw.line(self.screen, col, (x1 + ox, y1 + oy), (x1 + ox, y1 - L + oy), lw)

    def _draw_hint_arrow(self, p0: Tuple[int, int], p1: Tuple[int, int]) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        dist = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        # Acortar un poco el inicio y final
        sx, sy = p0[0] + ux * 16, p0[1] + uy * 16
        ex, ey = p1[0] - ux * 18, p1[1] - uy * 18
        col = (68, 232, 255)
        pygame.draw.line(self.screen, (14, 34, 48), (sx, sy), (ex, ey), 10)
        pygame.draw.line(self.screen, col, (sx, sy), (ex, ey), 6)
        # Punta de flecha
        px, py = -uy, ux
        head = [
            (p1[0] - ux * 6, p1[1] - uy * 6),
            (ex + px * 13 - ux * 6, ey + py * 13 - uy * 6),
            (ex - px * 13 - ux * 6, ey - py * 13 - uy * 6),
        ]
        pygame.draw.polygon(self.screen, (14, 34, 48), head)
        pygame.draw.polygon(self.screen, col, head)

    def _draw_player_bar(
        self,
        y: int,
        color: str,
        name: str,
        is_turn: bool,
        in_check: bool,
        captured: List[str],
        mat_adv: int,
        clock_secs: float,
        clock_enabled: bool,
        theme: dict,
        right_badge: Optional[str] = None,
        right_badge_ok: bool = True,
        status_msg: str = "",
    ) -> None:
        bar = pygame.Rect(14, y, SCREEN_W - 28, 60)
        self._draw_card(bar, theme, selected=is_turn)

        mood = "shock" if in_check else ("happy" if is_turn else "think")
        self.screen.blit(self.art.get_avatar(color, mood, 48), (bar.x + 8, bar.y + 6))

        team_tag = "BLANCAS" if color == "w" else "NEGRAS"
        name_col = theme["accent"] if is_turn else (238, 244, 238)
        self._draw_text(name, self.f_h2, name_col, (bar.x + 64, bar.y + 6))
        self._draw_text(team_tag, self.f_xs, (186, 212, 190), (bar.x + 64, bar.y + 34), shadow=False)

        # Piezas capturadas + ventaja de material
        cap_x = bar.x + 190
        for idx, pcode in enumerate(captured[:10]):
            self.screen.blit(self.art.get_mini(pcode), (cap_x + idx * 17, bar.y + 6))
        if mat_adv > 0:
            self._draw_text(
                f"+{mat_adv}",
                self.f_sm,
                (128, 246, 148),
                (cap_x + min(10, len(captured)) * 17 + 12, bar.y + 11),
            )

        # Mensaje de estado en la barra inferior
        if status_msg:
            self._draw_text(
                status_msg[:44],
                self.f_sm,
                (252, 236, 174),
                (cap_x, bar.y + 35),
                shadow=False,
            )

        # Reloj o insignia derecha
        if clock_enabled:
            clk_r = pygame.Rect(bar.right - 108, bar.y + 10, 96, 40)
            low = clock_secs < 60
            bg_c = (156, 36, 44) if (low and is_turn) else ((48, 92, 56) if is_turn else (24, 34, 28))
            pygame.draw.rect(self.screen, bg_c, clk_r, border_radius=8)
            pygame.draw.rect(self.screen, theme["accent"] if is_turn else theme["panel_border"], clk_r, width=2, border_radius=8)
            self._draw_text(fmt_clock(clock_secs), self.f_h2, (255, 255, 255), clk_r.center, align="center")
        elif right_badge:
            bg_r = pygame.Rect(bar.right - 122, bar.y + 14, 110, 32)
            bcol = (34, 128, 68) if right_badge_ok else (164, 98, 28)
            pygame.draw.rect(self.screen, bcol, bg_r, border_radius=8)
            self._draw_text(right_badge, self.f_xs, (255, 255, 255), bg_r.center, align="center", shadow=False)
        elif is_turn:
            pill = pygame.Rect(bar.right - 116, bar.y + 14, 104, 32)
            pygame.draw.rect(self.screen, (48, 134, 72), pill, border_radius=8)
            self._draw_text("SU TURNO", self.f_xs, (255, 255, 255), pill.center, align="center", shadow=False)

    def _draw_right_rail(self, theme: dict, game: ChessGame, is_lan: bool) -> None:
        rx = SCREEN_W - 60
        # Mini leyendas verticales limpias para la R36 Ultra
        hints = [
            ("L1/R1", "Pieza"),
            ("X", "Pista"),
            ("Y", "Emote" if is_lan else "Desh."),
            ("L2", "Tema"),
            ("ST", "Menú"),
        ]
        y = 104
        for btn, lbl in hints:
            box = pygame.Rect(rx, y, 54, 48)
            pygame.draw.rect(self.screen, theme["panel_bg"], box, border_radius=8)
            pygame.draw.rect(self.screen, theme["panel_border"], box, width=1, border_radius=8)
            self._draw_text(btn, self.f_xs, theme["accent"], (box.centerx, box.y + 14), align="center", shadow=False)
            self._draw_text(lbl, self.f_xs, (226, 238, 226), (box.centerx, box.y + 34), align="center", shadow=False)
            y += 62

        # Última jugada SAN
        if game.san_history:
            last_san = game.san_history[-1]
            sbox = pygame.Rect(rx - 2, 548, 58, 54)
            pygame.draw.rect(self.screen, theme["panel_bg"], sbox, border_radius=8)
            pygame.draw.rect(self.screen, theme["accent"], sbox, width=2, border_radius=8)
            self._draw_text("ÚLT.", self.f_xs, (186, 212, 190), (sbox.centerx, sbox.y + 14), align="center", shadow=False)
            self._draw_text(last_san[:6], self.f_sm, (255, 246, 196), (sbox.centerx, sbox.y + 36), align="center")

    def _draw_emote_bubble(self, sender: str, mood: str, text: str, theme: dict) -> None:
        w, h = 336, 56
        rect = pygame.Rect((SCREEN_W - w) // 2, 6, w, h)
        pygame.draw.rect(self.screen, (252, 248, 234), rect, border_radius=16)
        pygame.draw.rect(self.screen, theme["accent"], rect, width=3, border_radius=16)
        self.screen.blit(self.art.get_avatar("w", mood, 44), (rect.x + 10, rect.y + 6))
        self._draw_text(sender, self.f_xs, (58, 114, 58), (rect.x + 64, rect.y + 8), shadow=False)
        self._draw_text(text, self.f_body, (24, 30, 26), (rect.x + 64, rect.y + 26), shadow=False)

    # =========================================================================
    # 6. OVERLAYS (CORONACIÓN, EMOTES, PAUSA, TABLAS, FIN DE PARTIDA)
    # =========================================================================
    def _draw_dim(self, alpha: int = 165) -> None:
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((6, 14, 10, alpha))
        self.screen.blit(dim, (0, 0))

    def draw_promotion_modal(self, theme_idx: int, color: str, choice_idx: int) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(175)
        box = pygame.Rect(88, 232, SCREEN_W - 176, 256)
        self._draw_card(box, theme, selected=True)
        self._draw_text("¡CORONACIÓN PANDA!", self.f_h1, theme["accent"], (box.centerx, box.y + 34), align="center")
        self._draw_text("Elige en qué se convierte tu Peón", self.f_sm, (224, 240, 224), (box.centerx, box.y + 66), align="center", shadow=False)

        options = [("Q", "Reina"), ("R", "Torre"), ("B", "Alfil"), ("N", "Caballo")]
        card_w = 114
        gap = 14
        x0 = box.centerx - (4 * card_w + 3 * gap) // 2
        for i, (k, lbl) in enumerate(options):
            cr = pygame.Rect(x0 + i * (card_w + gap), box.y + 94, card_w, 122)
            sel = i == choice_idx
            self._draw_card(cr, theme, selected=sel)
            self.screen.blit(self.art.get_piece(f"{color}{k}"), (cr.centerx - SQ_SIZE // 2, cr.y + 10))
            self._draw_text(lbl, self.f_sm, theme["accent"] if sel else (240, 246, 240), (cr.centerx, cr.y + 96), align="center")

        self._draw_text("[←/→] Elegir   [A] Confirmar", self.f_sm, (214, 232, 214), (box.centerx, box.bottom - 18), align="center", shadow=False)

    def draw_emote_modal(self, theme_idx: int, idx: int) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(150)
        box = pygame.Rect(92, 168, SCREEN_W - 184, 384)
        self._draw_card(box, theme, selected=True)
        self._draw_text("ENVIAR EMOTE PANDA", self.f_h1, theme["accent"], (box.centerx, box.y + 32), align="center")

        for i, em in enumerate(PANDA_EMOTES):
            col = i % 2
            row = i // 2
            cr = pygame.Rect(box.x + 24 + col * 248, box.y + 68 + row * 92, 236, 78)
            sel = i == idx
            self._draw_card(cr, theme, selected=sel)
            self.screen.blit(self.art.get_avatar("w", em["mood"], 52), (cr.x + 10, cr.y + 13))
            self._draw_text(em["text"], self.f_body, theme["accent"] if sel else (242, 248, 242), (cr.x + 70, cr.centery), align="midleft")

        self._draw_text("[D-Pad] Elegir   [A] Enviar   [B] Cerrar", self.f_sm, (214, 234, 214), (box.centerx, box.bottom - 20), align="center", shadow=False)

    def draw_draw_offer_modal(self, theme_idx: int, from_name: str) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(170)
        box = pygame.Rect(110, 256, SCREEN_W - 220, 208)
        self._draw_card(box, theme, selected=True)
        self._draw_text("PROPUESTA DE TABLAS", self.f_h1, theme["accent"], (box.centerx, box.y + 40), align="center")
        self._draw_text(f"{from_name} propone empatar la partida", self.f_body, (240, 248, 240), (box.centerx, box.y + 92), align="center")
        self._draw_text("[A] Aceptar Tablas     •     [B] Seguir Jugando", self.f_body, (124, 246, 154), (box.centerx, box.y + 154), align="center")

    def draw_pause_modal(self, theme_idx: int, items: List[str], idx: int) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(175)
        h = 104 + len(items) * 54
        box = pygame.Rect(142, (SCREEN_H - h) // 2, SCREEN_W - 284, h)
        self._draw_card(box, theme, selected=True)
        self._draw_text("MENÚ DE PAUSA", self.f_h1, theme["accent"], (box.centerx, box.y + 34), align="center")

        for i, lbl in enumerate(items):
            r = pygame.Rect(box.x + 24, box.y + 68 + i * 52, box.w - 48, 44)
            sel = i == idx
            self._draw_card(r, theme, selected=sel)
            self._draw_text(lbl, self.f_body, theme["accent"] if sel else (240, 246, 240), r.center, align="center")

    def draw_gameover_modal(
        self,
        theme_idx: int,
        headline: str,
        reason: str,
        winner_color: Optional[str],
        stats: dict,
        is_lan: bool,
        rematch_status: str = "",
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(175)
        box = pygame.Rect(92, 174, SCREEN_W - 184, 372)
        self._draw_card(box, theme, selected=True)

        av_col = winner_color if winner_color in ("w", "b") else "w"
        av_mood = "love" if winner_color else "happy"
        self.screen.blit(self.art.get_avatar(av_col, av_mood, 96), (box.centerx - 48, box.y + 22))

        self._draw_text(headline, self.f_title, theme["accent"], (box.centerx, box.y + 150), align="center")
        self._draw_text(reason, self.f_h2, (238, 248, 238), (box.centerx, box.y + 194), align="center")

        ik_w = int(stats.get("iker_wins", 0))
        pa_w = int(stats.get("papa_wins", 0))
        dr = int(stats.get("draws", 0))
        self._draw_text(
            f"Marcador Familiar:  IKER {ik_w}  •  TABLAS {dr}  •  PAPÁ {pa_w}",
            self.f_body,
            (252, 234, 174),
            (box.centerx, box.y + 242),
            align="center",
        )
        if rematch_status:
            self._draw_text(rematch_status, self.f_body, (118, 246, 152), (box.centerx, box.y + 278), align="center")

        btn_a = pygame.Rect(box.x + 42, box.bottom - 72, 210, 48)
        btn_b = pygame.Rect(box.right - 252, box.bottom - 72, 210, 48)
        self._draw_card(btn_a, theme, selected=True, fill_override=(40, 128, 66))
        self._draw_card(btn_b, theme, selected=False)
        self._draw_text("[A] ¡REVANCHA!", self.f_body, (255, 255, 255), btn_a.center, align="center")
        self._draw_text("[B] MENÚ", self.f_body, (236, 244, 236), btn_b.center, align="center")
