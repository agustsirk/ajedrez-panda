# -*- coding: utf-8 -*-
"""
Renderizador completo 720x720 para Ajedrez de Dioses, Alienígenas y Pandas (R36 Ultra).
Dibuja:
- Menú principal con Reyes Dios y Alien/Panda y marcador familiar (Iker vs Papá)
- Salas Wi-Fi LAN y configuración con selector de ejércitos visibles en ambas consolas
- Tablero 576x576 con aura poderosa animada en Dioses, escudos divinos, aturdimientos,
  rayos de poder, animaciones suaves, partículas, flecha de pista, cursor remoto,
  emotes, selector de coronación, pausa y victoria.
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
    FACTION_BY_ID,
    FILES,
    GOD_POWERS,
    PANDA_EMOTES,
    PIECE_LETTER_ES,
    POWER_MODES,
    RANKS,
    SCREEN_H,
    SCREEN_W,
    SQ_SIZE,
    get_power_info,
)
from game.chess_engine import ChessGame, Move
from game.god_powers import GodPowerManager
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
    faction: str
    fr: int
    fc: int
    tr: int
    tc: int
    elapsed: float = 0.0
    duration: float = 0.18


@dataclass
class LightningFX:
    squares: List[Tuple[int, int]]
    color: Tuple[int, int, int]
    label: str
    elapsed: float = 0.0
    duration: float = 1.65


def fmt_clock(seconds: float) -> str:
    sec = max(0, int(math.ceil(seconds)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


class PandaUIRenderer:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.art = PandaArtBank(SQ_SIZE)
        self.t: float = 0.0

        self.f_title = _load_font(42, bold=True)
        self.f_h1 = _load_font(28, bold=True)
        self.f_h2 = _load_font(21, bold=True)
        self.f_body = _load_font(17, bold=True)
        self.f_sm = _load_font(14, bold=True)
        self.f_xs = _load_font(12, bold=True)
        self.f_coord = _load_font(15, bold=True)

        self.ambient_leaves: List[LeafParticle] = []
        for _ in range(14):
            self.ambient_leaves.append(
                LeafParticle(
                    x=random.uniform(0, SCREEN_W),
                    y=random.uniform(0, SCREEN_H),
                    vx=random.uniform(-14, 14),
                    vy=random.uniform(12, 26),
                    size=random.uniform(6, 10),
                    phase=random.uniform(0, math.tau),
                    life=1.0,
                    max_life=1.0,
                    color=(130, 198, 102),
                    kind="leaf",
                )
            )
        self.fx_particles: List[LeafParticle] = []
        self.move_anim: Optional[MoveAnim] = None
        self.lightning_fx: Optional[LightningFX] = None

    def trigger_move_anim(self, piece: str, faction: str, fr: int, fc: int, tr: int, tc: int) -> None:
        self.move_anim = MoveAnim(piece=piece, faction=faction, fr=fr, fc=fc, tr=tr, tc=tc)

    def trigger_power_fx(
        self,
        squares: List[Tuple[int, int]],
        flipped: bool,
        color: Tuple[int, int, int],
        label: str,
    ) -> None:
        self.lightning_fx = LightningFX(squares=list(squares), color=color, label=label)
        for sq_r, sq_c in squares:
            self.spawn_burst(sq_r, sq_c, flipped, color=color, count=22)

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
            spd = random.uniform(45, 175)
            self.fx_particles.append(
                LeafParticle(
                    x=px,
                    y=py,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 20,
                    size=random.uniform(4, 8),
                    phase=random.uniform(0, math.tau),
                    life=0.0,
                    max_life=random.uniform(0.35, 0.78),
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

        if self.lightning_fx is not None:
            self.lightning_fx.elapsed += dt
            if self.lightning_fx.elapsed >= self.lightning_fx.duration:
                self.lightning_fx = None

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
            sh = font.render(text, True, (10, 14, 18))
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
        pygame.draw.rect(self.screen, border, rect, bw, border_radius=14)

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
        white_faction: str = "gods",
        black_faction: str = "aliens",
    ) -> List[pygame.Rect]:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        draw_bamboo_stalk(self.screen, 32, 16, 704, 18, theme["frame_inner"], theme["frame_dark"], theme["leaf_color"])
        draw_bamboo_stalk(self.screen, SCREEN_W - 32, 16, 704, 18, theme["frame_inner"], theme["frame_dark"], theme["leaf_color"])

        bob = int(math.sin(self.t * 3.0) * 4)
        w_king = pygame.transform.smoothscale(self.art.get_piece("wK", white_faction), (92, 92))
        b_king = pygame.transform.smoothscale(self.art.get_piece("bK", black_faction), (92, 92))
        self.screen.blit(w_king, (72, 28 + bob))
        self.screen.blit(b_king, (SCREEN_W - 164, 28 - bob))

        self._draw_text("AJEDREZ DE DIOSES", self.f_title, theme["accent"], (SCREEN_W // 2, 58), align="center")
        self._draw_text(
            "DIOSES • ORIGINALES • ALIENÍGENAS • PANDAS",
            self.f_sm,
            (230, 244, 255),
            (SCREEN_W // 2, 100),
            align="center",
        )

        score_rect = pygame.Rect(92, 128, SCREEN_W - 184, 42)
        self._draw_card(score_rect, theme, selected=False)
        ik_w = int(stats.get("iker_wins", 0))
        pa_w = int(stats.get("papa_wins", 0))
        dr = int(stats.get("draws", 0))
        self._draw_text(
            f"MARCADOR FAMILIAR:   IKER {ik_w}   •   TABLAS {dr}   •   PAPÁ {pa_w}",
            self.f_sm,
            (252, 236, 174),
            score_rect.center,
            align="center",
        )

        item_rects: List[pygame.Rect] = []
        y0 = 186
        card_h = 70
        gap = 10
        for idx, (title, sub) in enumerate(menu_items):
            r = pygame.Rect(82, y0 + idx * (card_h + gap), SCREEN_W - 164, card_h)
            sel = idx == menu_idx
            self._draw_card(r, theme, selected=sel)
            if sel:
                px = r.x + 16 + int(math.sin(self.t * 8.0) * 3)
                pygame.draw.polygon(
                    self.screen,
                    theme["accent"],
                    [(px, r.centery - 9), (px + 14, r.centery), (px, r.centery + 9)],
                )
            tx = r.x + 42
            self._draw_text(
                title,
                self.f_h2,
                theme["accent"] if sel else (244, 248, 255),
                (tx, r.y + 12),
            )
            self._draw_text(sub, self.f_sm, (194, 214, 224), (tx, r.y + 42), shadow=False)
            item_rects.append(r)

        bot = pygame.Rect(0, SCREEN_H - 42, SCREEN_W, 42)
        pygame.draw.rect(self.screen, (10, 14, 24), bot)
        pygame.draw.line(self.screen, theme["panel_border"], (0, bot.y), (SCREEN_W, bot.y), 2)
        self._draw_text(
            f"[A] Elegir   [L2] Tema: {theme['name']}   IP: {local_ip}",
            self.f_sm,
            (218, 234, 246),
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
        iker_color_mode: int,
        white_faction: str,
        black_faction: str,
        power_mode_idx: int,
        clock_idx: int,
        cursor_row: int,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        self._draw_text("SALA WIFI — 2 R36 ULTRA", self.f_h1, theme["accent"], (SCREEN_W // 2, 34), align="center")

        st_rect = pygame.Rect(46, 62, SCREEN_W - 92, 104)
        self._draw_card(st_rect, theme, selected=client_connected)

        self.screen.blit(self.art.get_avatar("w", "happy", 68, faction=white_faction), (st_rect.x + 18, st_rect.y + 18))
        self.screen.blit(
            self.art.get_avatar("b", "happy" if client_connected else "think", 68, faction=black_faction),
            (st_rect.right - 86, st_rect.y + 18),
        )

        self._draw_text(f"IP HOST: {local_ip}", self.f_h2, (255, 242, 186), (SCREEN_W // 2, st_rect.y + 24), align="center")
        if client_connected:
            self._draw_text(
                f"¡2ª CONSOLA CONECTADA! ({host_name} vs {guest_name})",
                self.f_body,
                (110, 248, 150),
                (SCREEN_W // 2, st_rect.y + 56),
                align="center",
            )
            self._draw_text(
                "Ambos verán exactamente las mismas piezas seleccionadas",
                self.f_sm,
                (224, 244, 255),
                (SCREEN_W // 2, st_rect.y + 82),
                align="center",
                shadow=False,
            )
        else:
            dots = "." * (1 + int(self.t * 3) % 3)
            self._draw_text(
                f"Esperando la otra R36 Ultra en Wi-Fi{dots}",
                self.f_body,
                (255, 210, 120),
                (SCREEN_W // 2, st_rect.y + 56),
                align="center",
            )
            self._draw_text(
                "En la otra consola entra a: UNIRSE A SALA WIFI",
                self.f_sm,
                (198, 220, 232),
                (SCREEN_W // 2, st_rect.y + 82),
                align="center",
                shadow=False,
            )

        color_labels = ["IKER = BLANCAS", "IKER = NEGRAS", "ALEATORIO"]
        wf_name = FACTION_BY_ID[white_faction]["name"]
        bf_name = FACTION_BY_ID[black_faction]["name"]
        pm_name = POWER_MODES[power_mode_idx]["name"]
        rows = [
            ("EJÉRCITO BLANCAS (Exclusivo — no se repite)", f"<  {wf_name}  >"),
            ("EJÉRCITO NEGRAS (Exclusivo — no se repite)", f"<  {bf_name}  >"),
            ("PODERES DE EJÉRCITO (Botón R2)", f"<  {pm_name}  >"),
            ("HOST Y COLORES", f"<  Host: {host_name}  •  {color_labels[iker_color_mode]}  >"),
            ("RELOJ DE PARTIDA", f"<  {CLOCK_OPTIONS[clock_idx][1]}  >"),
            (
                "¡INICIAR PARTIDA!" if client_connected else "ESPERANDO A LA OTRA CONSOLA...",
                "Pulsa [A] para comenzar el duelo" if client_connected else "Se activa al conectarse la 2ª R36 Ultra",
            ),
        ]

        y0 = 180
        for i, (lbl, val) in enumerate(rows):
            r = pygame.Rect(46, y0 + i * 82, SCREEN_W - 92, 72)
            sel = i == cursor_row
            fill_ov = None
            if i == 5:
                fill_ov = (38, 124, 62) if client_connected else (46, 56, 62)
            self._draw_card(r, theme, selected=sel, fill_override=fill_ov)
            if i == 5:
                self._draw_text(lbl, self.f_h2, (255, 255, 255), (r.centerx, r.y + 22), align="center")
                self._draw_text(val, self.f_sm, (220, 240, 222), (r.centerx, r.y + 48), align="center", shadow=False)
            else:
                self._draw_text(lbl, self.f_xs, (192, 218, 228), (r.x + 20, r.y + 10), shadow=False)
                self._draw_text(val, self.f_h2, theme["accent"] if sel else (246, 250, 255), (r.x + 20, r.y + 34))

        self._draw_text(
            "[↑/↓] Mover   [←/→] Cambiar   [A] Iniciar   [B] Volver",
            self.f_sm,
            (218, 234, 246),
            (SCREEN_W // 2, SCREEN_H - 22),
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
        white_faction: str = "gods",
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        self._draw_text("UNIRSE POR WIFI (2ª R36 ULTRA)", self.f_h1, theme["accent"], (SCREEN_W // 2, 52), align="center")

        cx, cy = SCREEN_W // 2, 200
        for k in range(3):
            rad = 34 + ((int(self.t * 48) + k * 34) % 98)
            col = (104, 242, 146) if connected else theme["accent"]
            pygame.draw.circle(self.screen, col, (cx, cy), rad, 2)
        self.screen.blit(self.art.get_avatar("w", "happy" if connected else "think", 96, faction=white_faction), (cx - 48, cy - 48))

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
                (236, 246, 255),
                (box.centerx, box.y + 72),
                align="center",
            )
            self._draw_text(
                "Recibirás automáticamente los ejércitos y poderes de la sala",
                self.f_sm,
                (190, 220, 234),
                (box.centerx, box.y + 102),
                align="center",
                shadow=False,
            )
        else:
            self._draw_text(
                f"Tu IP Wi-Fi: {local_ip}",
                self.f_body,
                (214, 234, 246),
                (box.centerx, box.y + 72),
                align="center",
            )
            self._draw_text(
                "Ambas R36 Ultra deben estar en el mismo Wi-Fi",
                self.f_sm,
                (190, 214, 226),
                (box.centerx, box.y + 102),
                align="center",
                shadow=False,
            )

        ip_box = pygame.Rect(58, 470, SCREEN_W - 116, 166)
        self._draw_card(ip_box, theme, selected=manual_mode)
        self._draw_text(
            "CONEXIÓN DIRECTA POR IP (Opcional — Pulsa [Y])",
            self.f_body,
            theme["accent"] if manual_mode else (196, 216, 228),
            (ip_box.centerx, ip_box.y + 24),
            align="center",
        )
        start_x = ip_box.centerx - 196
        for i in range(4):
            ocell = pygame.Rect(start_x + i * 102, ip_box.y + 54, 86, 54)
            is_cur = manual_mode and i == octet_idx
            pygame.draw.rect(
                self.screen,
                (44, 88, 74) if is_cur else (22, 30, 44),
                ocell,
                border_radius=10,
            )
            pygame.draw.rect(
                self.screen,
                theme["accent"] if is_cur else theme["panel_border"],
                ocell,
                3 if is_cur else 2,
                border_radius=10,
            )
            self._draw_text(f"{ip_octets[i]:03d}", self.f_h1, (255, 255, 255), ocell.center, align="center")
            if i < 3:
                self._draw_text(".", self.f_h1, (220, 235, 245), (ocell.right + 8, ocell.centery), align="center")

        hint_ip = (
            "[←/→] Bloque  [↑/↓] ±1  [L1/R1] ±10  [A] Conectar"
            if manual_mode
            else "Si tarda en conectar, pulsa [Y] y escribe la IP del Host"
        )
        self._draw_text(hint_ip, self.f_sm, (214, 232, 244), (ip_box.centerx, ip_box.y + 134), align="center", shadow=False)

        self._draw_text(
            "[Y] IP Manual   [B] Volver al Menú",
            self.f_sm,
            (218, 234, 246),
            (SCREEN_W // 2, SCREEN_H - 26),
            align="center",
            shadow=False,
        )

    # =========================================================================
    # 4. CONFIGURACIÓN 1 CONSOLA (2P LOCAL O VS IA)
    # =========================================================================
    def draw_local_setup(
        self,
        theme_idx: int,
        vs_ai: bool,
        player_name: str,
        human_color_idx: int,
        white_faction: str,
        black_faction: str,
        power_mode_idx: int,
        ai_level: int,
        clock_idx: int,
        cursor_row: int,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=False)

        title = "1 JUGADOR — VS IA" if vs_ai else "IKER vs PAPÁ (1 CONSOLA)"
        self._draw_text(title, self.f_h1, theme["accent"], (SCREEN_W // 2, 36), align="center")

        self.screen.blit(self.art.get_avatar("w", "happy", 74, faction=white_faction), (156, 66))
        self._draw_text("VS", self.f_h1, theme["accent"], (SCREEN_W // 2, 102), align="center")
        self.screen.blit(self.art.get_avatar("b", "cool", 74, faction=black_faction), (SCREEN_W - 230, 66))

        wf_name = FACTION_BY_ID[white_faction]["name"]
        bf_name = FACTION_BY_ID[black_faction]["name"]
        pm_name = POWER_MODES[power_mode_idx]["name"]

        if vs_ai:
            lvl = AI_LEVELS[ai_level]
            rows = [
                ("EJÉRCITO BLANCAS (Mismas piezas ambos)", f"<  {wf_name}  >"),
                ("EJÉRCITO NEGRAS (Mismas piezas ambos)", f"<  {bf_name}  >"),
                ("PODERES DE DIOSES (Botón R2)", f"<  {pm_name}  >"),
                ("JUGADOR Y COLOR", f"<  {player_name} — {'BLANCAS' if human_color_idx == 0 else 'NEGRAS'}  >"),
                ("NIVEL IA / RELOJ", f"<  {lvl['name']}  •  {CLOCK_OPTIONS[clock_idx][1]}  >"),
                ("¡COMENZAR PARTIDA!", "Pulsa [A] para entrar a la batalla"),
            ]
        else:
            rows = [
                ("EJÉRCITO BLANCAS (Mismas piezas ambos)", f"<  {wf_name}  >"),
                ("EJÉRCITO NEGRAS (Mismas piezas ambos)", f"<  {bf_name}  >"),
                ("PODERES DE DIOSES (Botón R2)", f"<  {pm_name}  >"),
                ("QUIÉN LLEVA BLANCAS (Empieza)", f"<  {'IKER' if human_color_idx == 0 else 'PAPÁ'}  >   (Negras: {'PAPÁ' if human_color_idx == 0 else 'IKER'})"),
                ("RELOJ DE PARTIDA", f"<  {CLOCK_OPTIONS[clock_idx][1]}  >"),
                ("¡COMENZAR PARTIDA!", "Pulsa [A] — Gira el tablero cuando quieran con [SELECT]"),
            ]

        y0 = 158
        for i, (lbl, val) in enumerate(rows):
            r = pygame.Rect(46, y0 + i * 86, SCREEN_W - 92, 74)
            sel = i == cursor_row
            is_start = i == len(rows) - 1
            fill_ov = (38, 124, 62) if is_start else None
            self._draw_card(r, theme, selected=sel, fill_override=fill_ov)
            if is_start:
                self._draw_text(lbl, self.f_h2, (255, 255, 255), (r.centerx, r.y + 22), align="center")
                self._draw_text(val, self.f_sm, (224, 244, 224), (r.centerx, r.y + 50), align="center", shadow=False)
            else:
                self._draw_text(lbl, self.f_xs, (192, 218, 228), (r.x + 20, r.y + 10), shadow=False)
                self._draw_text(val, self.f_h2, theme["accent"] if sel else (246, 250, 255), (r.x + 20, r.y + 34))

        self._draw_text(
            "[↑/↓] Mover   [←/→] Cambiar   [A] Empezar   [B] Volver",
            self.f_sm,
            (218, 234, 246),
            (SCREEN_W // 2, SCREEN_H - 22),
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
        white_faction: str,
        black_faction: str,
        powers: GodPowerManager,
        clocks: Dict[str, float],
        clock_enabled: bool,
        show_letters: bool,
        status_banner: str,
        is_lan: bool,
        lan_connected: bool,
        active_emote: Optional[Tuple[str, str, str, float]],
        ai_thinking: bool,
    ) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_bg(theme, show_bamboo_rails=True)

        frame_r = pygame.Rect(BOARD_X - 8, BOARD_Y - 8, BOARD_PX + 16, BOARD_PX + 16)
        pygame.draw.rect(self.screen, theme["frame_dark"], frame_r.inflate(4, 4), border_radius=10)
        pygame.draw.rect(self.screen, theme["frame_outer"], frame_r, border_radius=8)
        pygame.draw.rect(self.screen, theme["accent"], frame_r, 2, border_radius=8)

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

                if last_mv is not None and ((r == last_mv.fr and c == last_mv.fc) or (r == last_mv.tr and c == last_mv.tc)):
                    ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    ov.fill((250, 206, 68, 92))
                    self.screen.blit(ov, (sx, sy))

                if selected_sq == (r, c):
                    ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    ov.fill((255, 224, 72, 130))
                    self.screen.blit(ov, (sx, sy))
                    pygame.draw.rect(self.screen, (255, 232, 86), sq_rect, 4)

                if (r, c) == w_check_sq or (r, c) == b_check_sq:
                    pulse = int(130 + 60 * math.sin(self.t * 9.0))
                    ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    pygame.draw.circle(ov, (235, 36, 48, pulse), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 2)
                    self.screen.blit(ov, (sx, sy))

        # Coordenadas
        for idx in range(8):
            r_label = RANKS[7 - idx] if flipped else RANKS[idx]
            c_label = FILES[7 - idx] if flipped else FILES[idx]
            self._draw_text(
                r_label,
                self.f_coord,
                (238, 244, 246),
                (BOARD_X - 20, BOARD_Y + idx * SQ_SIZE + SQ_SIZE // 2),
                align="center",
            )
            self._draw_text(
                c_label,
                self.f_xs,
                (236, 240, 238),
                (BOARD_X + idx * SQ_SIZE + SQ_SIZE - 8, BOARD_Y + BOARD_PX - 9),
                align="center",
                shadow=True,
            )

        # Cursor remoto Wi-Fi LAN
        if remote_cursor is not None:
            rx, ry = self.board_to_screen(remote_cursor[0], remote_cursor[1], flipped)
            ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(ov, (112, 214, 255, 135), (4, 4, SQ_SIZE - 8, SQ_SIZE - 8), 3, border_radius=8)
            self.screen.blit(ov, (rx, ry))

        # Piezas en el tablero + Aura Divina animada + Escudos + Aturdimientos + Medallón de Poder
        anim = self.move_anim
        for r in range(8):
            for c in range(8):
                p = game.board[r][c]
                if p is None:
                    continue
                if anim is not None and r == anim.tr and c == anim.tc:
                    continue
                sx, sy = self.board_to_screen(r, c, flipped)
                fac = white_faction if p[0] == "w" else black_faction

                # Aura pulsante poderosa detrás de los Dioses
                if fac == "gods":
                    pulse = 0.5 + 0.5 * math.sin(self.t * 4.5 + (r + c) * 0.7)
                    aura = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    rad = int(28 + pulse * 5)
                    acol = (255, 224, 96, int(52 + pulse * 36)) if p[0] == "w" else (255, 96, 72, int(52 + pulse * 36))
                    ecol = (92, 238, 255, int(75 + pulse * 50)) if p[0] == "w" else (255, 186, 68, int(75 + pulse * 50))
                    pygame.draw.circle(aura, acol, (SQ_SIZE // 2, SQ_SIZE // 2), rad)
                    pygame.draw.circle(aura, ecol, (SQ_SIZE // 2, SQ_SIZE // 2), rad - 3, 2)
                    self.screen.blit(aura, (sx, sy))

                lift = -4 if selected_sq == (r, c) else 0
                self.screen.blit(self.art.get_piece(p, fac), (sx, sy + lift))

                # Armadura de Ares activa (escudo invencible de fuego dorado)
                if (r, c) in powers.shields:
                    sh_ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    pr = int(SQ_SIZE // 2 - 3 + math.sin(self.t * 7.0) * 1.5)
                    pygame.draw.circle(sh_ov, (255, 118, 64, 65), (SQ_SIZE // 2, SQ_SIZE // 2), pr)
                    pygame.draw.circle(sh_ov, (255, 198, 72, 235), (SQ_SIZE // 2, SQ_SIZE // 2), pr, 3)
                    pygame.draw.circle(sh_ov, (255, 96, 56, 210), (SQ_SIZE // 2, SQ_SIZE // 2), pr - 4, 2)
                    self.screen.blit(sh_ov, (sx, sy))

                # Impulso activo de movimiento (Hermes 2x / Alien OVNI <> / Alien Warp)
                boost_tag = powers.has_active_boost(r, c)
                if boost_tag is not None:
                    hb_ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    bcol = (92, 238, 255) if boost_tag == "2x" else (96, 255, 168)
                    pygame.draw.circle(hb_ov, (*bcol, 65), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 3)
                    pygame.draw.circle(hb_ov, (*bcol, 240), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 3, 3)
                    self.screen.blit(hb_ov, (sx, sy))
                    self._draw_text(boost_tag, self.f_xs, (255, 255, 255), (sx + 18, sy + 11), align="center")

                # Pieza rival paralizada 1 turno (Rayo de Zeus / Maremoto / Rayo Tractor)
                if (r, c) in powers.stuns:
                    st_ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
                    pygame.draw.circle(st_ov, (255, 140, 32, 75), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 4)
                    pygame.draw.circle(st_ov, (255, 196, 64, 235), (SQ_SIZE // 2, SQ_SIZE // 2), SQ_SIZE // 2 - 4, 4)
                    self.screen.blit(st_ov, (sx, sy))
                    self._draw_text("ZZZ", self.f_xs, (255, 232, 112), (sx + SQ_SIZE // 2, sy + 8), align="center")

                # Indicador brillante de Poder listo con número de cargas (Dioses=2, Alienígenas=1..2)
                ch_left = powers.charges_for(p)
                if ch_left > 0:
                    pcol = get_power_info(fac, p[1])["color"]
                    bx, by = sx + SQ_SIZE - 13, sy + 12
                    pygame.draw.circle(self.screen, (14, 18, 32), (bx, by), 9)
                    pygame.draw.circle(self.screen, pcol, (bx, by), 7)
                    self._draw_text(str(ch_left), self.f_xs, (14, 18, 28), (bx, by), align="center", shadow=False)

                if show_letters:
                    badge = PIECE_LETTER_ES[p[1]]
                    bcol = (20, 24, 28) if p[0] == "w" else (255, 224, 118)
                    bg_b = (252, 248, 232) if p[0] == "w" else (32, 34, 44)
                    br = pygame.Rect(sx + 4, sy + 4, 18, 18)
                    pygame.draw.rect(self.screen, bg_b, br, border_radius=5)
                    pygame.draw.rect(self.screen, bcol, br, 1, border_radius=5)
                    self._draw_text(badge, self.f_xs, bcol, br.center, align="center", shadow=False)

        # Indicadores de movimientos legales
        for (tr, tc), mv in legal_targets.items():
            sx, sy = self.board_to_screen(tr, tc, flipped)
            ov = pygame.Surface((SQ_SIZE, SQ_SIZE), pygame.SRCALPHA)
            if mv.captured or mv.is_en_passant:
                rad = SQ_SIZE // 2 - 4 + int(math.sin(self.t * 8.0) * 2)
                pygame.draw.circle(ov, (242, 62, 68, 210), (SQ_SIZE // 2, SQ_SIZE // 2), rad, 5)
            else:
                pygame.draw.circle(ov, (38, 198, 126, 175), (SQ_SIZE // 2, SQ_SIZE // 2), 12)
                pygame.draw.circle(ov, (255, 255, 255, 195), (SQ_SIZE // 2, SQ_SIZE // 2), 12, 2)
            self.screen.blit(ov, (sx, sy))

        # Pieza deslizándose
        if anim is not None:
            k = min(1.0, anim.elapsed / max(0.01, anim.duration))
            ease = 1.0 - (1.0 - k) ** 3
            x0, y0 = self.board_to_screen(anim.fr, anim.fc, flipped)
            x1, y1 = self.board_to_screen(anim.tr, anim.tc, flipped)
            ax = x0 + (x1 - x0) * ease
            ay = y0 + (y1 - y0) * ease - math.sin(k * math.pi) * 14.0
            self.screen.blit(self.art.get_piece(anim.piece, anim.faction), (int(ax), int(ay)))

        # Rayos animados al activar Poder Divino
        if self.lightning_fx is not None:
            self._draw_lightning_fx(self.lightning_fx, flipped, theme)

        # Flecha de Pista
        if hint_move is not None:
            x0, y0 = self.square_center(hint_move[0], hint_move[1], flipped)
            x1, y1 = self.square_center(hint_move[2], hint_move[3], flipped)
            self._draw_hint_arrow((x0, y0), (x1, y1))

        # Cursor dorado
        cx, cy = self.board_to_screen(cursor[0], cursor[1], flipped)
        self._draw_cursor_brackets(cx, cy, theme["accent"])

        # Partículas
        for p in self.fx_particles:
            ratio = 1.0 - (p.life / p.max_life)
            rad = max(2, int(p.size * ratio))
            pygame.draw.circle(self.screen, p.color, (int(p.x), int(p.y)), rad)

        # Barras superior e inferior con avatares de la facción real de cada equipo
        top_color = "w" if flipped else "b"
        bot_color = "b" if flipped else "w"
        top_fac = white_faction if top_color == "w" else black_faction
        bot_fac = white_faction if bot_color == "w" else black_faction
        top_cap_fac = black_faction if top_color == "w" else white_faction
        bot_cap_fac = black_faction if bot_color == "w" else white_faction

        self._draw_player_bar(
            y=4,
            color=top_color,
            faction=top_fac,
            cap_faction=top_cap_fac,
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
            faction=bot_fac,
            cap_faction=bot_cap_fac,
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

        # Determinar si la pieza seleccionada o bajo el cursor tiene poder listo
        focus_sq = selected_sq if selected_sq is not None else cursor
        power_ready = powers.can_activate(game, focus_sq[0], focus_sq[1])
        self._draw_right_rail(theme, game, is_lan, power_ready)

        if active_emote is not None:
            sender, mood, etext, ttl = active_emote
            self._draw_emote_bubble(sender, mood, etext, theme, white_faction)

    def _draw_lightning_fx(self, fx: LightningFX, flipped: bool, theme: dict) -> None:
        alpha_k = max(0.0, 1.0 - (fx.elapsed / fx.duration))
        # Rayo cayendo del cielo hacia cada casilla afectada durante los primeros 0.55s
        if fx.elapsed < 0.55:
            for sq_r, sq_c in fx.squares:
                tx, ty = self.square_center(sq_r, sq_c, flipped)
                pts = [(tx + random.randint(-12, 12), BOARD_Y)]
                steps = 6
                for i in range(1, steps):
                    ky = BOARD_Y + (ty - BOARD_Y) * (i / steps)
                    kx = tx + random.randint(-18, 18)
                    pts.append((kx, ky))
                pts.append((tx, ty))
                pygame.draw.lines(self.screen, (255, 255, 255), False, pts, 6)
                pygame.draw.lines(self.screen, fx.color, False, pts, 3)

        # Banner épico central sin bloquear mucho tiempo
        if alpha_k > 0.08:
            bw, bh = 440, 50
            br = pygame.Rect((SCREEN_W - bw) // 2, 76, bw, bh)
            pygame.draw.rect(self.screen, (16, 22, 42), br, border_radius=14)
            pygame.draw.rect(self.screen, fx.color, br, 3, border_radius=14)
            self._draw_text(fx.label, self.f_h2, fx.color, br.center, align="center")

    def _draw_cursor_brackets(self, x: int, y: int, color: Tuple[int, int, int]) -> None:
        pad = 2 + int(math.sin(self.t * 7.0) * 1.5)
        L = 16
        w = 4
        x0, y0 = x + pad, y + pad
        x1, y1 = x + SQ_SIZE - pad, y + SQ_SIZE - pad
        for ox, oy, col, lw in ((1, 1, (16, 20, 24), w + 2), (0, 0, color, w)):
            pygame.draw.line(self.screen, col, (x0 + ox, y0 + oy), (x0 + L + ox, y0 + oy), lw)
            pygame.draw.line(self.screen, col, (x0 + ox, y0 + oy), (x0 + ox, y0 + L + oy), lw)
            pygame.draw.line(self.screen, col, (x1 + ox, y0 + oy), (x1 - L + ox, y0 + oy), lw)
            pygame.draw.line(self.screen, col, (x1 + ox, y0 + oy), (x1 + ox, y0 + L + oy), lw)
            pygame.draw.line(self.screen, col, (x0 + ox, y1 + oy), (x0 + L + ox, y1 + oy), lw)
            pygame.draw.line(self.screen, col, (x0 + ox, y1 + oy), (x0 + ox, y1 - L + oy), lw)
            pygame.draw.line(self.screen, col, (x1 + ox, y1 + oy), (x1 - L + ox, y1 + oy), lw)
            pygame.draw.line(self.screen, col, (x1 + ox, y1 + oy), (x1 + ox, y1 - L + oy), lw)

    def _draw_hint_arrow(self, p0: Tuple[int, int], p1: Tuple[int, int]) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        dist = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        sx, sy = p0[0] + ux * 16, p0[1] + uy * 16
        ex, ey = p1[0] - ux * 18, p1[1] - uy * 18
        col = (68, 232, 255)
        pygame.draw.line(self.screen, (14, 34, 48), (sx, sy), (ex, ey), 10)
        pygame.draw.line(self.screen, col, (sx, sy), (ex, ey), 6)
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
        faction: str,
        cap_faction: str,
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
        self.screen.blit(self.art.get_avatar(color, mood, 48, faction=faction), (bar.x + 8, bar.y + 6))

        fac_lbl = FACTION_BY_ID.get(faction, {}).get("name", "PANDAS")
        team_tag = f"{'BLANCAS' if color == 'w' else 'NEGRAS'} • {fac_lbl}"
        name_col = theme["accent"] if is_turn else (238, 244, 250)
        self._draw_text(name, self.f_h2, name_col, (bar.x + 64, bar.y + 6))
        self._draw_text(team_tag, self.f_xs, (186, 214, 224), (bar.x + 64, bar.y + 34), shadow=False)

        cap_x = bar.x + 216
        for idx, pcode in enumerate(captured[:9]):
            self.screen.blit(self.art.get_mini(pcode, cap_faction), (cap_x + idx * 17, bar.y + 6))
        if mat_adv > 0:
            self._draw_text(
                f"+{mat_adv}",
                self.f_sm,
                (128, 246, 148),
                (cap_x + min(9, len(captured)) * 17 + 10, bar.y + 11),
            )

        if status_msg:
            self._draw_text(
                status_msg[:42],
                self.f_sm,
                (252, 236, 174),
                (cap_x, bar.y + 35),
                shadow=False,
            )

        if clock_enabled:
            clk_r = pygame.Rect(bar.right - 108, bar.y + 10, 96, 40)
            low = clock_secs < 60
            bg_c = (156, 36, 44) if (low and is_turn) else ((48, 92, 56) if is_turn else (24, 34, 42))
            pygame.draw.rect(self.screen, bg_c, clk_r, border_radius=8)
            pygame.draw.rect(self.screen, theme["accent"] if is_turn else theme["panel_border"], clk_r, 2, border_radius=8)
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

    def _draw_right_rail(self, theme: dict, game: ChessGame, is_lan: bool, power_ready: bool) -> None:
        rx = SCREEN_W - 60
        hints = [
            ("R2", "PODER", power_ready),
            ("L1/R1", "Pieza", False),
            ("X", "Pista", False),
            ("Y", "Emote" if is_lan else "Desh.", False),
            ("L2", "Tema", False),
            ("ST", "Menú", False),
        ]
        y = 86
        for btn, lbl, glow in hints:
            box = pygame.Rect(rx, y, 54, 48)
            bg = (58, 72, 24) if glow else theme["panel_bg"]
            bd = (96, 238, 255) if glow else theme["panel_border"]
            pygame.draw.rect(self.screen, bg, box, border_radius=8)
            pygame.draw.rect(self.screen, bd, box, 2 if glow else 1, border_radius=8)
            self._draw_text(btn, self.f_xs, (96, 242, 255) if glow else theme["accent"], (box.centerx, box.y + 14), align="center", shadow=False)
            self._draw_text(lbl, self.f_xs, (255, 248, 178) if glow else (226, 238, 246), (box.centerx, box.y + 34), align="center", shadow=False)
            y += 58

        if game.san_history:
            last_san = game.san_history[-1]
            sbox = pygame.Rect(rx - 2, 560, 58, 52)
            pygame.draw.rect(self.screen, theme["panel_bg"], sbox, border_radius=8)
            pygame.draw.rect(self.screen, theme["accent"], sbox, 2, border_radius=8)
            self._draw_text("ÚLT.", self.f_xs, (186, 212, 224), (sbox.centerx, sbox.y + 13), align="center", shadow=False)
            self._draw_text(last_san[:6], self.f_sm, (255, 246, 196), (sbox.centerx, sbox.y + 35), align="center")

    def _draw_emote_bubble(self, sender: str, mood: str, text: str, theme: dict, faction: str) -> None:
        w, h = 336, 56
        rect = pygame.Rect((SCREEN_W - w) // 2, 6, w, h)
        pygame.draw.rect(self.screen, (252, 248, 234), rect, border_radius=16)
        pygame.draw.rect(self.screen, theme["accent"], rect, 3, border_radius=16)
        self.screen.blit(self.art.get_avatar("w", mood, 44, faction=faction), (rect.x + 10, rect.y + 6))
        self._draw_text(sender, self.f_xs, (48, 86, 128), (rect.x + 64, rect.y + 8), shadow=False)
        self._draw_text(text, self.f_body, (24, 30, 36), (rect.x + 64, rect.y + 26), shadow=False)

    # =========================================================================
    # 6. OVERLAYS (CORONACIÓN, EMOTES, PAUSA, TABLAS, FIN DE PARTIDA)
    # =========================================================================
    def _draw_dim(self, alpha: int = 165) -> None:
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((6, 10, 18, alpha))
        self.screen.blit(dim, (0, 0))

    def draw_promotion_modal(self, theme_idx: int, color: str, faction: str, choice_idx: int) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(175)
        box = pygame.Rect(88, 232, SCREEN_W - 176, 256)
        self._draw_card(box, theme, selected=True)
        self._draw_text("¡ASCENSIÓN / CORONACIÓN!", self.f_h1, theme["accent"], (box.centerx, box.y + 34), align="center")
        self._draw_text("Elige en qué se convierte tu Peón", self.f_sm, (224, 240, 250), (box.centerx, box.y + 66), align="center", shadow=False)

        options = [("Q", "Reina"), ("R", "Torre"), ("B", "Alfil"), ("N", "Caballo")]
        card_w = 114
        gap = 14
        x0 = box.centerx - (4 * card_w + 3 * gap) // 2
        for i, (k, lbl) in enumerate(options):
            cr = pygame.Rect(x0 + i * (card_w + gap), box.y + 94, card_w, 122)
            sel = i == choice_idx
            self._draw_card(cr, theme, selected=sel)
            self.screen.blit(self.art.get_piece(f"{color}{k}", faction), (cr.centerx - SQ_SIZE // 2, cr.y + 10))
            self._draw_text(lbl, self.f_sm, theme["accent"] if sel else (240, 246, 252), (cr.centerx, cr.y + 96), align="center")

        self._draw_text("[←/→] Elegir   [A] Confirmar", self.f_sm, (214, 232, 244), (box.centerx, box.bottom - 18), align="center", shadow=False)

    def draw_emote_modal(self, theme_idx: int, idx: int, faction: str = "gods") -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(150)
        box = pygame.Rect(92, 168, SCREEN_W - 184, 384)
        self._draw_card(box, theme, selected=True)
        self._draw_text("ENVIAR EMOTE", self.f_h1, theme["accent"], (box.centerx, box.y + 32), align="center")

        for i, em in enumerate(PANDA_EMOTES):
            col = i % 2
            row = i // 2
            cr = pygame.Rect(box.x + 24 + col * 248, box.y + 68 + row * 92, 236, 78)
            sel = i == idx
            self._draw_card(cr, theme, selected=sel)
            self.screen.blit(self.art.get_avatar("w", em["mood"], 52, faction=faction), (cr.x + 10, cr.y + 13))
            self._draw_text(em["text"], self.f_body, theme["accent"] if sel else (242, 248, 255), (cr.x + 70, cr.centery), align="midleft")

        self._draw_text("[D-Pad] Elegir   [A] Enviar   [B] Cerrar", self.f_sm, (214, 234, 244), (box.centerx, box.bottom - 20), align="center", shadow=False)

    def draw_draw_offer_modal(self, theme_idx: int, from_name: str) -> None:
        theme = BOARD_THEMES[theme_idx]
        self._draw_dim(170)
        box = pygame.Rect(110, 256, SCREEN_W - 220, 208)
        self._draw_card(box, theme, selected=True)
        self._draw_text("PROPUESTA DE TABLAS", self.f_h1, theme["accent"], (box.centerx, box.y + 40), align="center")
        self._draw_text(f"{from_name} propone empatar la partida", self.f_body, (240, 248, 255), (box.centerx, box.y + 92), align="center")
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
            self._draw_text(lbl, self.f_body, theme["accent"] if sel else (240, 246, 252), r.center, align="center")

    def draw_gameover_modal(
        self,
        theme_idx: int,
        headline: str,
        reason: str,
        winner_color: Optional[str],
        winner_faction: str,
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
        self.screen.blit(self.art.get_avatar(av_col, av_mood, 96, faction=winner_faction), (box.centerx - 48, box.y + 22))

        self._draw_text(headline, self.f_title, theme["accent"], (box.centerx, box.y + 150), align="center")
        self._draw_text(reason, self.f_h2, (238, 248, 255), (box.centerx, box.y + 194), align="center")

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
        self._draw_text("[B] MENÚ", self.f_body, (236, 244, 252), btn_b.center, align="center")
