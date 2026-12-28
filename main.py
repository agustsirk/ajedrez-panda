#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ajedrez de Dioses & Panda — Iker vs Papá (R36 Ultra 720x720, 1 o 2 consolas Wi-Fi LAN)
======================================================================================
• Reglas 100% FIDE (todas las piezas se mueven y comen como en el ajedrez clásico)
• 3 Ejércitos visibles para AMBOS jugadores en 1 y 2 consolas:
    - DIOSES (Blanco celestial con aura poderosa + 6 Poderes Divinos únicos)
    - ALIENÍGENAS (Invasores cósmicos de plasma)
    - PANDAS (Clanes del Bosque de Bambú)
• Por defecto: Blancas = DIOSES (solo las Blancas con Poderes de Dios en botón R2)
• Multijugador Wi-Fi LAN automático para 2 R36 Ultra + 1 Consola + IA de 3 niveles
"""

from __future__ import annotations

import os
import random
import sys
import threading
import time
import traceback
from typing import Dict, List, Optional, Tuple
import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import (
    AI_LEVELS,
    BOARD_THEMES,
    CLOCK_OPTIONS,
    FACTION_BY_ID,
    FACTION_IDS,
    FPS,
    GOD_POWERS,
    PANDA_EMOTES,
    PIECE_NAMES_BY_FACTION,
    POWER_MODES,
    SCREEN_H,
    SCREEN_W,
    get_power_info,
)
from game.chess_ai import PandaAI, get_hint_move
from game.chess_engine import ChessGame, Move, opp_color
from game.god_powers import GodPowerManager, PowerResult
from game.input_mgr import InputFrame, InputManager
from game.net_lan import PandaLanClient, PandaLanHost, get_local_ip
from game.save_mgr import SaveManager
from game.sound import PandaSound
from game.ui_renderer import PandaUIRenderer


class AjedrezPandaApp:
    STATE_TITLE = "TITLE"
    STATE_HOST_LOBBY = "HOST_LOBBY"
    STATE_JOIN_LOBBY = "JOIN_LOBBY"
    STATE_LOCAL_SETUP = "LOCAL_SETUP"
    STATE_PLAYING = "PLAYING"

    MODE_LOCAL_2P = "LOCAL_2P"
    MODE_VS_AI = "VS_AI"
    MODE_LAN_HOST = "LAN_HOST"
    MODE_LAN_CLIENT = "LAN_CLIENT"

    def __init__(self) -> None:
        pygame.mixer.pre_init(22050, -16, 1, 1024)
        pygame.init()
        pygame.display.set_caption("Ajedrez de Dioses & Panda — Iker vs Papá")

        is_console = (not os.environ.get("DISPLAY")) and (not os.environ.get("WAYLAND_DISPLAY"))
        if is_console:
            pygame.mouse.set_visible(False)
            try:
                self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            except Exception:
                self.display = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.FULLSCREEN)
        else:
            self.display = pygame.display.set_mode((SCREEN_W, SCREEN_H))
            pygame.mouse.set_visible(True)

        self.screen = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
        print(
            f"[AjedrezDioses] python={sys.version.split()[0]} pygame={pygame.version.ver} "
            f"driver={pygame.display.get_driver()} display={self.display.get_size()} console={is_console}",
            flush=True,
        )

        self.clock = pygame.time.Clock()
        self.saves = SaveManager(os.path.join(BASE_DIR, "save_data.json"))
        self.theme_idx = int(self.saves.data.get("theme_idx", 0)) % len(BOARD_THEMES)
        self.show_letters = bool(self.saves.data.get("show_letters", False))
        self.sound = PandaSound(
            music_on=bool(self.saves.data.get("music_on", True)),
            sfx_on=bool(self.saves.data.get("sfx_on", True)),
        )
        self.inputs = InputManager()
        self.ui = PandaUIRenderer(self.screen)

        self.running = True
        self.state = self.STATE_TITLE
        self.local_ip = get_local_ip()

        # Ejércitos exclusivos por defecto: Blancas = DIOSES (2 cargas) vs Negras = ALIENÍGENAS (poderes alien)
        self.white_faction: str = "gods"
        self.black_faction: str = "aliens"
        self.power_mode_idx: int = 0  # 0='faction' (Dioses 2x + Alienígenas; Pandas/Originales sin poderes)
        self.powers = GodPowerManager(
            POWER_MODES[self.power_mode_idx]["id"],
            self.white_faction,
            self.black_faction,
        )

        # Menú principal
        self.title_idx = 0
        self.title_rects: List[pygame.Rect] = []
        self.title_items = [
            ("2 R36 ULTRA WIFI — CREAR SALA", "Elige Dioses, Originales, Aliens o Pandas (ambos ven igual)"),
            ("2 R36 ULTRA WIFI — UNIRSE A SALA", "Conecta automáticamente la segunda R36 Ultra"),
            ("1 CONSOLA — IKER vs PAPÁ", "Jueguen juntos en la misma consola con Poderes"),
            ("1 JUGADOR — VS IA", "Practica con Dioses, Originales, Aliens o Pandas"),
            ("CAMBIAR TEMA DEL TABLERO", "Olimpo Celestial, Bosque Bambú, Madera o Galaxia"),
            ("SALIR A ARKOS", "Cerrar el juego limpiamente"),
        ]

        # Configuración de Salas y Partida
        self.mode = self.MODE_LOCAL_2P
        self.host_is_papa = True       # Host = PAPÁ, Cliente = IKER
        self.iker_color_mode = 0       # 0=Iker Blancas (Dioses!), 1=Iker Negras, 2=Aleatorio
        self.clock_idx = 0             # 0=Sin reloj
        self.hints_allowed = True
        self.lobby_row = 5

        # Configuración Local / IA
        self.setup_vs_ai = False
        self.setup_player_idx = 0      # 0=IKER, 1=PAPÁ
        self.setup_color_idx = 0       # 0=Blancas, 1=Negras
        self.setup_ai_level = 0        # 0=Cachorro (fácil para Iker)
        self.setup_row = 0

        # IP manual fallback en JOIN_LOBBY
        self.manual_ip_mode = False
        self.ip_octets = self._parse_ip_octets(str(self.saves.data.get("last_ip", "192.168.0.41")))
        self.octet_idx = 3

        # Red LAN
        self.lan_host: Optional[PandaLanHost] = None
        self.lan_client: Optional[PandaLanClient] = None
        self.game_id: int = 0
        self._last_sent_cursor: Optional[Tuple[int, int]] = None
        self._last_cursor_tx: float = 0.0

        # Estado de la partida activa
        self.game = ChessGame()
        self.white_name = "IKER"
        self.black_name = "PAPÁ"
        self.local_color: Optional[str] = None
        self.flipped = False
        self.cursor: Tuple[int, int] = (6, 4)
        self.selected_sq: Optional[Tuple[int, int]] = None
        self.legal_targets: Dict[Tuple[int, int], Move] = {}
        self.clocks: Dict[str, float] = {"w": 0.0, "b": 0.0}
        self.clock_enabled = False
        self.status_msg = ""
        self.status_ttl = 0.0
        self.recorded_current_result = False

        # Pista y cálculo en segundo plano de IA
        self.hint_move: Optional[Tuple[int, int, int, int]] = None
        self.ai_thinking = False
        self._ai_result_move: Optional[Move] = None
        self._ai_generation = 0
        self._hint_computing = False
        self._hint_result: Optional[Tuple[int, int, int, int]] = None

        # Modales y eventos sincronizados en partida
        self.promo_pending: Optional[Tuple[int, int, int, int]] = None
        self.promo_idx = 0
        self.emote_open = False
        self.emote_idx = 0
        self.active_emote: Optional[Tuple[str, str, str, float]] = None
        self.emote_seq = 0
        self.power_fx_seq = 0
        self.last_power_fx_payload: Optional[dict] = None
        self._last_applied_lan_pfx_seq = 0
        self.draw_offer_from: Optional[str] = None
        self.paused = False
        self.pause_idx = 0
        self.rematch_host = False
        self.rematch_client = False
        self._last_applied_lan_fen = ""
        self._last_applied_lan_emote_seq = 0

    @staticmethod
    def _parse_ip_octets(ip: str) -> List[int]:
        parts = ip.strip().split(".")
        if len(parts) == 4:
            try:
                return [max(0, min(255, int(p))) for p in parts]
            except ValueError:
                pass
        return [192, 168, 0, 41]

    def _close_network(self) -> None:
        if self.lan_host is not None:
            self.lan_host.close()
            self.lan_host = None
        if self.lan_client is not None:
            self.lan_client.close()
            self.lan_client = None

    def _set_status(self, msg: str, ttl: float = 3.5) -> None:
        self.status_msg = msg
        self.status_ttl = ttl

    def _save_prefs(self) -> None:
        self.saves.data["theme_idx"] = self.theme_idx
        self.saves.data["music_on"] = self.sound.music_on
        self.saves.data["sfx_on"] = self.sound.sfx_on
        self.saves.data["show_letters"] = self.show_letters
        self.saves.data["last_ip"] = ".".join(str(x) for x in self.ip_octets)
        self.saves.save()

    def _cycle_theme(self) -> None:
        self.theme_idx = (self.theme_idx + 1) % len(BOARD_THEMES)
        self._save_prefs()
        self.sound.play("select")
        self._set_status(f"Tema: {BOARD_THEMES[self.theme_idx]['name']}", 2.5)

    def _toggle_letters(self) -> None:
        self.show_letters = not self.show_letters
        self._save_prefs()
        self.sound.play("cursor")
        self._set_status("Letras de piezas: SÍ" if self.show_letters else "Letras de piezas: NO", 2.0)

    def _cycle_faction(self, current: str, delta: int, forbidden: Optional[str] = None) -> str:
        """Avanza al siguiente ejército saltando automáticamente el que ya eligió el otro jugador."""
        idx = FACTION_IDS.index(current) if current in FACTION_IDS else 0
        step = 1 if delta >= 0 else -1
        for _ in range(len(FACTION_IDS)):
            idx = (idx + step) % len(FACTION_IDS)
            cand = FACTION_IDS[idx]
            if cand != forbidden:
                return cand
        return current

    def _faction_for(self, color: str) -> str:
        return self.white_faction if color == "w" else self.black_faction

    def _piece_label(self, piece: str) -> str:
        fac = self._faction_for(piece[0])
        return PIECE_NAMES_BY_FACTION.get(fac, PIECE_NAMES_BY_FACTION["pandas"]).get(piece[1], piece)

    def _filtered_legal_moves(self, color: Optional[str] = None) -> List[Move]:
        c = self.game.turn if color is None else color
        raw = self.game.get_legal_moves(c)
        if c == self.game.turn:
            return self.powers.filter_legal_moves(self.game, raw)
        return raw

    def _filtered_legal_moves_from(self, r: int, c: int) -> List[Move]:
        p = self.game.board[r][c]
        if p is None or p[0] != self.game.turn:
            return []
        return [m for m in self._filtered_legal_moves(self.game.turn) if m.fr == r and m.fc == c]

    # =========================================================================
    # INICIO DE PARTIDAS
    # =========================================================================
    def _start_match(
        self,
        mode: str,
        white_name: str,
        black_name: str,
        local_color: Optional[str],
        clock_secs: int,
    ) -> None:
        # Garantía de ejércitos distintos entre Blancas y Negras
        if self.white_faction == self.black_faction:
            self.black_faction = self._cycle_faction(self.black_faction, 1, forbidden=self.white_faction)
        self.mode = mode
        self.game = ChessGame()
        self.powers.reset(
            POWER_MODES[self.power_mode_idx]["id"],
            self.white_faction,
            self.black_faction,
        )
        self.white_name = white_name
        self.black_name = black_name
        self.local_color = local_color
        self.flipped = (local_color == "b")
        self.cursor = (1, 4) if self.flipped else (6, 4)
        self.selected_sq = None
        self.legal_targets = {}
        self.hint_move = None
        self.promo_pending = None
        self.emote_open = False
        self.draw_offer_from = None
        self.paused = False
        self.rematch_host = False
        self.rematch_client = False
        self.recorded_current_result = False
        self.clock_enabled = clock_secs > 0
        self.clocks = {"w": float(clock_secs), "b": float(clock_secs)}
        self.ai_thinking = False
        self._ai_result_move = None
        self._ai_generation += 1
        self._hint_computing = False
        self._hint_result = None
        self.last_power_fx_payload = None
        self.state = self.STATE_PLAYING
        self.game_id += 1
        self._last_applied_lan_fen = self.game.to_fen()
        self.sound.play("connect")
        wf_lbl = FACTION_BY_ID[self.white_faction]["name"]
        self._set_status(f"¡Empieza {self.white_name} ({wf_lbl})! R2 = Poder", 3.6)

        if self.mode == self.MODE_LAN_HOST and self.lan_host is not None:
            self._host_broadcast_state(phase="PLAYING")

    def _can_local_play_now(self) -> bool:
        if self.game.result is not None:
            return False
        if self.mode == self.MODE_LOCAL_2P:
            return True
        if self.mode == self.MODE_VS_AI:
            return self.game.turn == self.local_color
        if self.mode in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT):
            return self.game.turn == self.local_color
        return False

    def _active_turn_name(self) -> str:
        return self.white_name if self.game.turn == "w" else self.black_name

    # =========================================================================
    # RED LAN: CONSTRUCCIÓN Y APLICACIÓN DE ESTADO (MISMAS PIEZAS Y PODERES EN AMBAS R36)
    # =========================================================================
    def _build_lan_state(self, phase: str) -> dict:
        lm = self.game.last_move
        emote_obj = None
        if self.active_emote is not None and self.active_emote[3] > 0:
            emote_obj = {
                "seq": self.emote_seq,
                "sender": self.active_emote[0],
                "mood": self.active_emote[1],
                "text": self.active_emote[2],
            }
        return {
            "phase": phase,
            "gid": self.game_id,
            "fen": self.game.to_fen(),
            "lm": lm.to_dict() if lm else None,
            "san": self.game.san_history[-12:],
            "wn": self.white_name,
            "bn": self.black_name,
            "wf": self.white_faction,
            "bf": self.black_faction,
            "hc": self.local_color or "w",
            "clk_on": self.clock_enabled,
            "cw": round(self.clocks["w"], 2),
            "cb": round(self.clocks["b"], 2),
            "hints": self.hints_allowed,
            "pw": self.powers.to_dict(),
            "pfx": self.last_power_fx_payload,
            "res": self.game.result,
            "rr": self.game.result_reason,
            "do": self.draw_offer_from,
            "em": emote_obj,
            "rh": self.rematch_host,
            "rc": self.rematch_client,
        }

    def _host_broadcast_state(self, phase: str = "PLAYING", bump_seq: bool = True) -> None:
        if self.lan_host is None:
            return
        self.lan_host.send_state(self._build_lan_state(phase), bump_seq=bump_seq)

    def _apply_lan_state_on_client(self, st: dict) -> None:
        # Sincronizar ejércitos siempre (incluso en Lobby para ver los avatares elegidos)
        wf = str(st.get("wf", self.white_faction))
        bf = str(st.get("bf", self.black_faction))
        if wf in FACTION_BY_ID:
            self.white_faction = wf
        if bf in FACTION_BY_ID:
            self.black_faction = bf

        phase = st.get("phase", "LOBBY")
        if phase == "LOBBY":
            return

        new_gid = int(st.get("gid", 0))
        host_color = st.get("hc", "w")
        client_color = opp_color(host_color)

        if self.state != self.STATE_PLAYING or new_gid != self.game_id:
            self.game_id = new_gid
            self.mode = self.MODE_LAN_CLIENT
            self.local_color = client_color
            self.flipped = (client_color == "b")
            self.cursor = (1, 4) if self.flipped else (6, 4)
            self.selected_sq = None
            self.legal_targets = {}
            self.hint_move = None
            self.promo_pending = None
            self.emote_open = False
            self.paused = False
            self.recorded_current_result = False
            self.state = self.STATE_PLAYING
            self._last_applied_lan_fen = ""
            self.sound.play("connect")

        self.white_name = str(st.get("wn", "IKER"))
        self.black_name = str(st.get("bn", "PAPÁ"))
        self.clock_enabled = bool(st.get("clk_on", False))
        self.clocks["w"] = float(st.get("cw", 0.0))
        self.clocks["b"] = float(st.get("cb", 0.0))
        self.hints_allowed = bool(st.get("hints", True))
        self.draw_offer_from = st.get("do")
        self.rematch_host = bool(st.get("rh", False))
        self.rematch_client = bool(st.get("rc", False))

        # Sincronizar cargas, escudos y aturdimientos de los Dioses
        if isinstance(st.get("pw"), dict):
            self.powers.from_dict(st["pw"])

        # Efecto visual y sonoro de Poder (Dios o Alienígena) en ambas consolas
        pfx = st.get("pfx")
        if isinstance(pfx, dict):
            pseq = int(pfx.get("seq", 0))
            if pseq > self._last_applied_lan_pfx_seq:
                self._last_applied_lan_pfx_seq = pseq
                sqs = [(int(a[0]), int(a[1])) for a in pfx.get("sq", []) if len(a) == 2]
                kind = str(pfx.get("k", "P"))
                fac_fx = str(pfx.get("fac", "gods"))
                pcol = get_power_info(fac_fx, kind)["color"]
                lbl = str(pfx.get("lbl", "¡PODER!"))
                self.ui.trigger_power_fx(sqs, self.flipped, pcol, lbl)
                self.sound.play("alien_power" if fac_fx == "aliens" else "power")
                self._set_status(str(pfx.get("msg", lbl)), 3.2)

        # Emote remoto
        em = st.get("em")
        if isinstance(em, dict):
            eseq = int(em.get("seq", 0))
            if eseq > self._last_applied_lan_emote_seq:
                self._last_applied_lan_emote_seq = eseq
                self.active_emote = (str(em["sender"]), str(em["mood"]), str(em["text"]), 3.2)
                self.sound.play("emote")

        fen = str(st.get("fen", ""))
        if fen and fen != self._last_applied_lan_fen:
            prev_board = [list(row) for row in self.game.board]
            self.game.load_fen(fen)
            self._last_applied_lan_fen = fen
            self.selected_sq = None
            self.legal_targets = {}
            self.hint_move = None
            san_list = st.get("san", [])
            if isinstance(san_list, list):
                self.game.san_history = [str(s) for s in san_list]
            lm = st.get("lm")
            if isinstance(lm, dict):
                fr, fc, tr, tc = int(lm["fr"]), int(lm["fc"]), int(lm["tr"]), int(lm["tc"])
                moved_p = self.game.board[tr][tc]
                was_cap = prev_board[tr][tc] is not None
                if moved_p:
                    self.game.last_move = Move(
                        fr, fc, tr, tc, moved_p,
                        captured=prev_board[tr][tc],
                        promotion=lm.get("promo"),
                        san=str(lm.get("san", "")),
                    )
                    self.ui.trigger_move_anim(moved_p, self._faction_for(moved_p[0]), fr, fc, tr, tc)
                    if self.game.is_in_check(self.game.turn):
                        self.sound.play("check")
                        self.ui.spawn_burst(tr, tc, self.flipped, (255, 76, 86), 18)
                    elif lm.get("promo"):
                        self.sound.play("promote")
                        self.ui.spawn_burst(tr, tc, self.flipped, (255, 224, 96), 24)
                    elif was_cap:
                        self.sound.play("capture")
                        self.ui.spawn_burst(tr, tc, self.flipped, (255, 168, 72), 18)
                    else:
                        self.sound.play("move")

        res = st.get("res")
        if res is not None and self.game.result is None:
            self.game.result = res
            self.game.result_reason = str(st.get("rr", ""))
        if self.game.result is not None and not self.recorded_current_result:
            self._on_game_finished()

    # =========================================================================
    # EJECUCIÓN DE JUGADAS Y PODERES DE DIOSES
    # =========================================================================
    def _execute_move_locally(self, move: Move) -> None:
        mover_color = self.game.turn
        self.game.make_move(move)
        self.powers.on_move_executed(move, mover_color)
        self.selected_sq = None
        self.legal_targets = {}
        self.hint_move = None
        self.draw_offer_from = None
        moved_piece = self.game.board[move.tr][move.tc] or move.piece
        self.ui.trigger_move_anim(moved_piece, self._faction_for(moved_piece[0]), move.fr, move.fc, move.tr, move.tc)

        if self.game.result is not None:
            self._on_game_finished()
        elif self.game.is_in_check(self.game.turn):
            self.sound.play("check")
            self.ui.spawn_burst(move.tr, move.tc, self.flipped, (255, 72, 82), 20)
            self._set_status(f"¡JAQUE a {self._active_turn_name()}!", 3.2)
        elif move.promotion:
            self.sound.play("promote")
            self.ui.spawn_burst(move.tr, move.tc, self.flipped, (255, 224, 96), 24)
            self._set_status("¡Peón ascendido!", 2.5)
        elif move.is_castling:
            self.sound.play("castle")
            self.ui.spawn_burst(move.tr, move.tc, self.flipped, (120, 236, 152), 16)
            self._set_status("¡Enroque Real!", 2.2)
        elif move.captured:
            self.sound.play("capture")
            self.ui.spawn_burst(move.tr, move.tc, self.flipped, (255, 174, 72), 18)
            self._set_status(f"¡Captura! ({move.san})", 2.2)
        else:
            self.sound.play("move")

        if self.mode == self.MODE_LAN_HOST:
            self._host_broadcast_state(phase="PLAYING")

    def _activate_god_power_locally(self, r: int, c: int) -> bool:
        res: PowerResult = self.powers.activate_power(self.game, r, c)
        if not res.ok:
            self.sound.play("error")
            self._set_status(res.message, 2.2)
            return False

        pcol = get_power_info(res.faction, res.kind)["color"]
        lbl = f"¡{res.power_name}!"
        self.ui.trigger_power_fx(res.affected, self.flipped, pcol, lbl)
        self.sound.play("alien_power" if res.faction == "aliens" else "power")
        self._set_status(res.message, 3.6)
        if res.hint_move is not None:
            self.hint_move = res.hint_move

        # Refrescar movimientos legales si estaba seleccionada esa pieza
        if self.selected_sq is not None:
            moves = self._filtered_legal_moves_from(self.selected_sq[0], self.selected_sq[1])
            self.legal_targets = {}
            for m in moves:
                key = (m.tr, m.tc)
                if key not in self.legal_targets or m.promotion == "Q":
                    self.legal_targets[key] = m

        if self.mode == self.MODE_LAN_HOST:
            self.power_fx_seq += 1
            self.last_power_fx_payload = {
                "seq": self.power_fx_seq,
                "fac": res.faction,
                "k": res.kind,
                "lbl": lbl,
                "msg": res.message,
                "sq": [[sq[0], sq[1]] for sq in res.affected],
            }
            self._host_broadcast_state(phase="PLAYING")
        return True

    def _handle_power_button(self) -> None:
        if not self._can_local_play_now():
            self.sound.play("error")
            self._set_status(f"Espera tu turno ({self._active_turn_name()})", 1.8)
            return
        sq = self.selected_sq if self.selected_sq is not None else self.cursor
        if not self.powers.can_activate(self.game, sq[0], sq[1]):
            self.sound.play("error")
            p = self.game.board[sq[0]][sq[1]]
            if p is None or p[0] != self.game.turn:
                self._set_status("Apunta a una pieza tuya y pulsa [R2]", 2.4)
            elif not self.powers.color_has_powers(self.game.turn):
                fac_name = FACTION_BY_ID.get(self._faction_for(self.game.turn), {}).get("name", "Este ejército")
                self._set_status(f"{fac_name} juega sin poderes (solo Dioses y Aliens)", 2.6)
            else:
                self._set_status("Ya usaste todas las cargas de esta pieza", 2.4)
            return

        if self.mode == self.MODE_LAN_CLIENT:
            if self.lan_client is not None:
                self.lan_client.send_action("POWER", r=sq[0], c=sq[1])
                self.sound.play("select")
        else:
            self._activate_god_power_locally(sq[0], sq[1])

    def _on_game_finished(self) -> None:
        if self.recorded_current_result:
            return
        self.recorded_current_result = True
        if self.game.result == "draw":
            self.sound.play("draw")
            self.saves.record_match("", True, self.mode == self.MODE_VS_AI, False)
        elif self.game.result in ("w", "b"):
            self.sound.play("win")
            ksq = self.game.find_king(self.game.result)
            if ksq:
                self.ui.spawn_burst(ksq[0], ksq[1], self.flipped, (255, 224, 84), 32)
            wname = self.white_name if self.game.result == "w" else self.black_name
            human_won = (self.game.result == self.local_color)
            self.saves.record_match(wname, False, self.mode == self.MODE_VS_AI, human_won)

    def _trigger_emote(self, sender_name: str, emote_idx: int) -> None:
        em = PANDA_EMOTES[emote_idx % len(PANDA_EMOTES)]
        self.emote_seq += 1
        self.active_emote = (sender_name, em["mood"], em["text"], 3.2)
        self.sound.play("emote")
        if self.mode == self.MODE_LAN_HOST:
            self._host_broadcast_state(phase="PLAYING")

    def _start_ai_turn_if_needed(self) -> None:
        if self.mode != self.MODE_VS_AI or self.game.result is not None:
            return
        if self.game.turn == self.local_color or self.ai_thinking:
            return
        self.ai_thinking = True
        gen = self._ai_generation
        snapshot = self.game.clone()
        lvl = self.setup_ai_level
        # Copiar filtro de escudos/aturdimientos para la IA
        pw_snap = GodPowerManager(self.powers.power_mode)
        pw_snap.from_dict(self.powers.to_dict())

        def worker() -> None:
            ai = PandaAI()
            t0 = time.monotonic()
            mv = ai.choose_move(
                snapshot,
                level=lvl,
                time_budget=0.80,
                legal_filter=pw_snap.filter_legal_moves,
            )
            rem = 0.35 - (time.monotonic() - t0)
            if rem > 0:
                time.sleep(rem)
            if gen == self._ai_generation:
                self._ai_result_move = mv
                self.ai_thinking = False

        threading.Thread(target=worker, daemon=True).start()

    def _request_hint(self) -> None:
        if not self.hints_allowed and self.mode in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT):
            self.sound.play("error")
            self._set_status("Pistas desactivadas en esta sala", 2.2)
            return
        if not self._can_local_play_now() or self._hint_computing:
            return
        self._hint_computing = True
        self._set_status("Oráculo pensando pista...", 2.0)
        snap = self.game.clone()
        gen = self._ai_generation

        def worker() -> None:
            res = get_hint_move(snap)
            if gen == self._ai_generation:
                self._hint_result = res
                self._hint_computing = False

        threading.Thread(target=worker, daemon=True).start()

    # =========================================================================
    # ACTUALIZACIÓN POR ESTADO
    # =========================================================================
    def _update_title(self, inp: InputFrame) -> None:
        if inp.dy != 0:
            self.title_idx = (self.title_idx + inp.dy) % len(self.title_items)
            self.sound.play("cursor")
        if inp.cycle_theme:
            self._cycle_theme()
        if inp.toggle_letters:
            self._toggle_letters()

        clicked_idx = None
        if inp.mouse_click:
            for idx, r in enumerate(self.title_rects):
                if r.collidepoint(inp.mouse_click):
                    self.title_idx = idx
                    clicked_idx = idx
                    break

        if inp.confirm or clicked_idx is not None:
            self.sound.play("select")
            if self.title_idx == 0:
                self._open_host_lobby()
            elif self.title_idx == 1:
                self._open_join_lobby()
            elif self.title_idx == 2:
                self.setup_vs_ai = False
                self.setup_row = 0
                self.state = self.STATE_LOCAL_SETUP
            elif self.title_idx == 3:
                self.setup_vs_ai = True
                self.setup_row = 0
                self.state = self.STATE_LOCAL_SETUP
            elif self.title_idx == 4:
                self._cycle_theme()
            elif self.title_idx == 5:
                self.running = False

    def _open_host_lobby(self) -> None:
        self._close_network()
        self.local_ip = get_local_ip()
        try:
            self.lan_host = PandaLanHost()
        except Exception as exc:
            self._set_status(f"Error Wi-Fi: {exc}", 4.0)
            self.sound.play("error")
            return
        self.lobby_row = 5
        self.state = self.STATE_HOST_LOBBY

    def _open_join_lobby(self) -> None:
        self._close_network()
        self.local_ip = get_local_ip()
        self.lan_client = PandaLanClient()
        self.manual_ip_mode = False
        self.state = self.STATE_JOIN_LOBBY

    def _update_host_lobby(self, inp: InputFrame) -> None:
        if self.lan_host is None:
            self.state = self.STATE_TITLE
            return

        host_name = "PAPÁ" if self.host_is_papa else "IKER"
        guest_name = "IKER" if self.host_is_papa else "PAPÁ"
        events = self.lan_host.poll({"host_name": host_name, "guest_name": guest_name, "phase": "LOBBY"})
        for ev in events:
            if ev.get("t") == "CLIENT_JOINED":
                self.sound.play("connect")
                self._host_broadcast_state(phase="LOBBY")

        if inp.cancel:
            self._close_network()
            self.sound.play("cursor")
            self.state = self.STATE_TITLE
            return

        if inp.dy != 0:
            self.lobby_row = (self.lobby_row + inp.dy) % 6
            self.sound.play("cursor")

        changed = False
        if inp.dx != 0:
            if self.lobby_row == 0:
                self.white_faction = self._cycle_faction(self.white_faction, inp.dx, forbidden=self.black_faction)
                changed = True
            elif self.lobby_row == 1:
                self.black_faction = self._cycle_faction(self.black_faction, inp.dx, forbidden=self.white_faction)
                changed = True
            elif self.lobby_row == 2:
                self.power_mode_idx = (self.power_mode_idx + inp.dx) % len(POWER_MODES)
                changed = True
            elif self.lobby_row == 3:
                if inp.dx > 0:
                    self.iker_color_mode = (self.iker_color_mode + 1) % 3
                else:
                    self.host_is_papa = not self.host_is_papa
                changed = True
            elif self.lobby_row == 4:
                self.clock_idx = (self.clock_idx + inp.dx) % len(CLOCK_OPTIONS)
                changed = True
            if changed:
                self.sound.play("select")
                if self.lan_host.client_connected:
                    self._host_broadcast_state(phase="LOBBY")

        if inp.confirm:
            if self.lobby_row == 5:
                if self.lan_host.client_connected:
                    self._launch_lan_match()
                else:
                    self.sound.play("error")
            else:
                if self.lobby_row == 0:
                    self.white_faction = self._cycle_faction(self.white_faction, 1, forbidden=self.black_faction)
                elif self.lobby_row == 1:
                    self.black_faction = self._cycle_faction(self.black_faction, 1, forbidden=self.white_faction)
                elif self.lobby_row == 2:
                    self.power_mode_idx = (self.power_mode_idx + 1) % len(POWER_MODES)
                elif self.lobby_row == 3:
                    self.host_is_papa = not self.host_is_papa
                elif self.lobby_row == 4:
                    self.clock_idx = (self.clock_idx + 1) % len(CLOCK_OPTIONS)
                self.sound.play("select")
                if self.lan_host.client_connected:
                    self._host_broadcast_state(phase="LOBBY")

    def _launch_lan_match(self, swap_prev: bool = False) -> None:
        if swap_prev:
            white_name, black_name = self.black_name, self.white_name
            host_color = opp_color(self.local_color or "w")
        else:
            if self.iker_color_mode == 0:
                iker_is_white = True
            elif self.iker_color_mode == 1:
                iker_is_white = False
            else:
                iker_is_white = random.choice([True, False])
            white_name = "IKER" if iker_is_white else "PAPÁ"
            black_name = "PAPÁ" if iker_is_white else "IKER"
            host_name = "PAPÁ" if self.host_is_papa else "IKER"
            host_color = "w" if host_name == white_name else "b"

        self._start_match(
            mode=self.MODE_LAN_HOST,
            white_name=white_name,
            black_name=black_name,
            local_color=host_color,
            clock_secs=CLOCK_OPTIONS[self.clock_idx][0],
        )

    def _update_join_lobby(self, inp: InputFrame) -> None:
        if self.lan_client is None:
            self.state = self.STATE_TITLE
            return

        new_st = self.lan_client.poll()
        if new_st is not None:
            self._apply_lan_state_on_client(new_st)
            if self.state == self.STATE_PLAYING:
                return

        if inp.cancel:
            if self.manual_ip_mode:
                self.manual_ip_mode = False
                self.sound.play("cursor")
            else:
                self._close_network()
                self.sound.play("cursor")
                self.state = self.STATE_TITLE
            return

        if inp.special or inp.select_btn:
            self.manual_ip_mode = not self.manual_ip_mode
            self.sound.play("select")
            return

        if self.manual_ip_mode:
            if inp.dx != 0:
                self.octet_idx = (self.octet_idx + inp.dx) % 4
                self.sound.play("cursor")
            if inp.dy != 0:
                self.ip_octets[self.octet_idx] = (self.ip_octets[self.octet_idx] - inp.dy) % 256
                self.sound.play("cursor")
            if inp.prev_piece:
                self.ip_octets[self.octet_idx] = (self.ip_octets[self.octet_idx] - 10) % 256
                self.sound.play("cursor")
            if inp.next_piece:
                self.ip_octets[self.octet_idx] = (self.ip_octets[self.octet_idx] + 10) % 256
                self.sound.play("cursor")
            if inp.confirm:
                ip_str = ".".join(str(x) for x in self.ip_octets)
                self._save_prefs()
                self.lan_client.connect_direct(ip_str)
                self.manual_ip_mode = False
                self.sound.play("select")

    def _update_local_setup(self, inp: InputFrame) -> None:
        max_rows = 6
        if inp.cancel:
            self.sound.play("cursor")
            self.state = self.STATE_TITLE
            return
        if inp.dy != 0:
            self.setup_row = (self.setup_row + inp.dy) % max_rows
            self.sound.play("cursor")
        if inp.dx != 0:
            if self.setup_row == 0:
                self.white_faction = self._cycle_faction(self.white_faction, inp.dx, forbidden=self.black_faction)
            elif self.setup_row == 1:
                self.black_faction = self._cycle_faction(self.black_faction, inp.dx, forbidden=self.white_faction)
            elif self.setup_row == 2:
                self.power_mode_idx = (self.power_mode_idx + inp.dx) % len(POWER_MODES)
            elif self.setup_row == 3:
                if self.setup_vs_ai:
                    if inp.dx > 0:
                        self.setup_color_idx = 1 - self.setup_color_idx
                    else:
                        self.setup_player_idx = 1 - self.setup_player_idx
                else:
                    self.setup_color_idx = 1 - self.setup_color_idx
            elif self.setup_row == 4:
                if self.setup_vs_ai:
                    self.setup_ai_level = (self.setup_ai_level + inp.dx) % len(AI_LEVELS)
                else:
                    self.clock_idx = (self.clock_idx + inp.dx) % len(CLOCK_OPTIONS)
            self.sound.play("select")

        if inp.confirm:
            if self.setup_row == max_rows - 1:
                csecs = CLOCK_OPTIONS[self.clock_idx][0]
                if self.setup_vs_ai:
                    pname = "IKER" if self.setup_player_idx == 0 else "PAPÁ"
                    ai_name = f"IA {AI_LEVELS[self.setup_ai_level]['name'].split()[0]}"
                    if self.setup_color_idx == 0:
                        self._start_match(self.MODE_VS_AI, pname, ai_name, "w", csecs)
                    else:
                        self._start_match(self.MODE_VS_AI, ai_name, pname, "b", csecs)
                else:
                    wname = "IKER" if self.setup_color_idx == 0 else "PAPÁ"
                    bname = "PAPÁ" if self.setup_color_idx == 0 else "IKER"
                    self._start_match(self.MODE_LOCAL_2P, wname, bname, None, csecs)
            else:
                if self.setup_row == 0:
                    self.white_faction = self._cycle_faction(self.white_faction, 1, forbidden=self.black_faction)
                elif self.setup_row == 1:
                    self.black_faction = self._cycle_faction(self.black_faction, 1, forbidden=self.white_faction)
                elif self.setup_row == 2:
                    self.power_mode_idx = (self.power_mode_idx + 1) % len(POWER_MODES)
                elif self.setup_row == 3:
                    self.setup_color_idx = 1 - self.setup_color_idx
                elif self.setup_row == 4:
                    if self.setup_vs_ai:
                        self.clock_idx = (self.clock_idx + 1) % len(CLOCK_OPTIONS)
                    else:
                        self.clock_idx = (self.clock_idx + 1) % len(CLOCK_OPTIONS)
                self.sound.play("select")

    # =========================================================================
    # ACTUALIZACIÓN DE PARTIDA EN VIVO
    # =========================================================================
    def _poll_network_in_game(self) -> None:
        if self.mode == self.MODE_LAN_HOST and self.lan_host is not None:
            events = self.lan_host.poll({
                "host_name": self.white_name if self.local_color == "w" else self.black_name,
                "guest_name": self.black_name if self.local_color == "w" else self.white_name,
                "phase": "PLAYING",
            })
            client_color = opp_color(self.local_color or "w")
            client_name = self.white_name if client_color == "w" else self.black_name
            for ev in events:
                t = ev.get("t")
                if t == "CLIENT_JOINED":
                    self.sound.play("connect")
                    self._set_status(f"¡{client_name} reconectado!", 2.5)
                    self._host_broadcast_state(phase="PLAYING")
                elif t in ("CLIENT_LEFT", "CLIENT_TIMEOUT"):
                    self._set_status("Esperando reconexión Wi-Fi...", 4.0)
                elif t == "ACTION":
                    k = ev.get("k")
                    if k == "MOVE" and self.game.result is None and self.game.turn == client_color:
                        mv = self._find_allowed_move(
                            int(ev["fr"]), int(ev["fc"]), int(ev["tr"]), int(ev["tc"]), ev.get("promo")
                        )
                        if mv is not None:
                            self._execute_move_locally(mv)
                        else:
                            self._host_broadcast_state(phase="PLAYING")
                    elif k == "POWER" and self.game.result is None and self.game.turn == client_color:
                        pr, pc = int(ev.get("r", -1)), int(ev.get("c", -1))
                        if 0 <= pr < 8 and 0 <= pc < 8:
                            self._activate_god_power_locally(pr, pc)
                    elif k == "EMOTE":
                        self._trigger_emote(client_name, int(ev.get("idx", 0)))
                    elif k == "DRAW_OFFER" and self.game.result is None:
                        self.draw_offer_from = client_color
                        self.sound.play("emote")
                        self._host_broadcast_state(phase="PLAYING")
                    elif k == "DRAW_RESP":
                        if bool(ev.get("accept")) and self.draw_offer_from == self.local_color:
                            self.game.force_draw("Tablas acordadas")
                            self.draw_offer_from = None
                            self._on_game_finished()
                        else:
                            self.draw_offer_from = None
                            self._set_status(f"{client_name} prefiere seguir jugando", 2.5)
                        self._host_broadcast_state(phase="PLAYING")
                    elif k == "RESIGN" and self.game.result is None:
                        self.game.force_resign(client_color)
                        self._on_game_finished()
                        self._host_broadcast_state(phase="PLAYING")
                    elif k == "REMATCH" and self.game.result is not None:
                        self.rematch_client = True
                        if self.rematch_host and self.rematch_client:
                            self._launch_lan_match(swap_prev=True)
                        else:
                            self.sound.play("emote")
                            self._host_broadcast_state(phase="PLAYING")

        elif self.mode == self.MODE_LAN_CLIENT and self.lan_client is not None:
            new_st = self.lan_client.poll()
            if new_st is not None:
                self._apply_lan_state_on_client(new_st)

    def _find_allowed_move(
        self, fr: int, fc: int, tr: int, tc: int, promo: Optional[str] = None
    ) -> Optional[Move]:
        for m in self._filtered_legal_moves(self.game.turn):
            if m.fr == fr and m.fc == fc and m.tr == tr and m.tc == tc:
                if m.promotion is None and promo is None:
                    return m
                if m.promotion is not None and (promo is None or m.promotion == promo.upper()):
                    if promo is not None or m.promotion == "Q":
                        return m
        return None

    def _send_cursor_if_changed(self) -> None:
        if self.mode not in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT):
            return
        now = time.monotonic()
        if self.cursor != self._last_sent_cursor and (now - self._last_cursor_tx >= 0.09):
            self._last_sent_cursor = self.cursor
            self._last_cursor_tx = now
            if self.mode == self.MODE_LAN_HOST and self.lan_host:
                self.lan_host.send_cursor(self.cursor[0], self.cursor[1])
            elif self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                self.lan_client.send_cursor(self.cursor[0], self.cursor[1])

    def _submit_player_move(self, fr: int, fc: int, tr: int, tc: int, promo: Optional[str]) -> None:
        if self.mode == self.MODE_LAN_CLIENT:
            if self.lan_client is not None:
                self.lan_client.send_action("MOVE", fr=fr, fc=fc, tr=tr, tc=tc, promo=promo)
                self.selected_sq = None
                self.legal_targets = {}
                self.hint_move = None
                self.sound.play("select")
        else:
            mv = self._find_allowed_move(fr, fc, tr, tc, promo)
            if mv is not None:
                self._execute_move_locally(mv)

    def _handle_square_confirm(self, r: int, c: int) -> None:
        if not self._can_local_play_now():
            self.sound.play("error")
            self._set_status(f"Es turno de {self._active_turn_name()}", 1.8)
            return

        if self.selected_sq is not None and (r, c) in self.legal_targets:
            fr, fc = self.selected_sq
            is_promo = any(
                m.fr == fr and m.fc == fc and m.tr == r and m.tc == c and m.promotion is not None
                for m in self._filtered_legal_moves(self.game.turn)
            )
            if is_promo:
                self.promo_pending = (fr, fc, r, c)
                self.promo_idx = 0
                self.sound.play("select")
                return
            self._submit_player_move(fr, fc, r, c, None)
            return

        if self.selected_sq == (r, c):
            self.selected_sq = None
            self.legal_targets = {}
            self.sound.play("cursor")
            return

        p = self.game.board[r][c]
        if p is not None and p[0] == self.game.turn:
            moves = self._filtered_legal_moves_from(r, c)
            if moves:
                self.selected_sq = (r, c)
                self.legal_targets = {}
                for m in moves:
                    key = (m.tr, m.tc)
                    if key not in self.legal_targets or m.promotion == "Q":
                        self.legal_targets[key] = m
                self.sound.play("select")
                ch = self.powers.charges_for(p)
                if ch > 0:
                    pname = get_power_info(self._faction_for(p[0]), p[1])["power_name"]
                    self._set_status(f"{self._piece_label(p)} • [R2] {pname} ({ch}x)", 3.0)
                else:
                    self._set_status(f"{self._piece_label(p)} — {len(self.legal_targets)} jugadas", 2.0)
            else:
                self.sound.play("error")
                if self.powers.stuns.get((r, c)) == self.game.turn:
                    self._set_status("¡Pieza aturdida por Poder Divino este turno!", 2.4)
                else:
                    self._set_status("Esa pieza no tiene jugadas legales", 1.8)
        else:
            self.selected_sq = None
            self.legal_targets = {}

    def _jump_to_movable_piece(self, step: int) -> None:
        if not self._can_local_play_now():
            return
        seen = []
        seen_set = set()
        for m in self._filtered_legal_moves(self.game.turn):
            sq = (m.fr, m.fc)
            if sq not in seen_set:
                seen_set.add(sq)
                seen.append(sq)
        seen.sort()
        if not seen:
            return
        if self.cursor in seen:
            idx = (seen.index(self.cursor) + step) % len(seen)
        else:
            idx = 0 if step > 0 else len(seen) - 1
        self.cursor = seen[idx]
        self.selected_sq = None
        self.legal_targets = {}
        self.sound.play("cursor")

    def _pause_menu_items(self) -> List[Tuple[str, str]]:
        is_lan = self.mode in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT)
        items = [("CONTINUAR PARTIDA", "resume")]
        if is_lan:
            items.append(("PROPONER TABLAS", "draw"))
        else:
            items.append(("DESHACER ÚLTIMA JUGADA", "undo"))
            items.append(("GIRAR TABLERO", "flip"))
        items.append((f"TEMA: {BOARD_THEMES[self.theme_idx]['name']}", "theme"))
        items.append((f"LETRAS PIEZAS: {'SÍ' if self.show_letters else 'NO'}", "letters"))
        items.append((f"MÚSICA: {'SÍ' if self.sound.music_on else 'NO'}", "music"))
        items.append((f"SONIDOS SFX: {'SÍ' if self.sound.sfx_on else 'NO'}", "sfx"))
        if is_lan:
            items.append(("RENDIRSE", "resign"))
        else:
            items.append(("REINICIAR PARTIDA", "restart"))
        items.append(("VOLVER AL MENÚ PRINCIPAL", "menu"))
        return items

    def _update_playing(self, dt: float, inp: InputFrame) -> None:
        self._poll_network_in_game()

        if self.clock_enabled and self.game.result is None and self.mode != self.MODE_LAN_CLIENT:
            self.clocks[self.game.turn] = max(0.0, self.clocks[self.game.turn] - dt)
            if self.clocks[self.game.turn] <= 0.0:
                self.game.force_timeout(self.game.turn)
                self._on_game_finished()
                if self.mode == self.MODE_LAN_HOST:
                    self._host_broadcast_state(phase="PLAYING")

        if self._hint_result is not None:
            self.hint_move = self._hint_result
            self._hint_result = None
            self.sound.play("select")
            self._set_status("¡Pista divina lista!", 2.5)

        if self._ai_result_move is not None:
            mv = self._ai_result_move
            self._ai_result_move = None
            if self.game.result is None and self.mode == self.MODE_VS_AI and self.game.turn != self.local_color:
                legal_mv = self.game.find_legal_move(mv.fr, mv.fc, mv.tr, mv.tc, mv.promotion)
                if legal_mv is not None:
                    self._execute_move_locally(legal_mv)

        self._start_ai_turn_if_needed()

        if self.status_ttl > 0:
            self.status_ttl = max(0.0, self.status_ttl - dt)
            if self.status_ttl == 0:
                self.status_msg = ""
        if self.active_emote is not None:
            s, m, tx, ttl = self.active_emote
            ttl -= dt
            self.active_emote = (s, m, tx, ttl) if ttl > 0 else None

        if inp.cycle_theme:
            self._cycle_theme()
        if inp.toggle_letters:
            self._toggle_letters()

        # Modal: Fin de partida
        if self.game.result is not None:
            if inp.confirm:
                if self.mode == self.MODE_LAN_HOST:
                    self.rematch_host = True
                    if self.rematch_host and self.rematch_client:
                        self._launch_lan_match(swap_prev=True)
                    else:
                        self.sound.play("select")
                        self._host_broadcast_state(phase="PLAYING")
                elif self.mode == self.MODE_LAN_CLIENT:
                    self.rematch_client = True
                    if self.lan_client:
                        self.lan_client.send_action("REMATCH")
                    self.sound.play("select")
                else:
                    self._start_match(
                        mode=self.mode,
                        white_name=self.black_name if self.mode == self.MODE_LOCAL_2P else self.white_name,
                        black_name=self.white_name if self.mode == self.MODE_LOCAL_2P else self.black_name,
                        local_color=self.local_color,
                        clock_secs=CLOCK_OPTIONS[self.clock_idx][0],
                    )
            elif inp.cancel or inp.pause:
                self._close_network()
                self.state = self.STATE_TITLE
                self.sound.play("cursor")
            return

        # Modal: Propuesta de tablas en LAN
        if self.draw_offer_from is not None and self.draw_offer_from != self.local_color:
            if inp.confirm:
                if self.mode == self.MODE_LAN_HOST:
                    self.game.force_draw("Tablas acordadas")
                    self.draw_offer_from = None
                    self._on_game_finished()
                    self._host_broadcast_state(phase="PLAYING")
                elif self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                    self.lan_client.send_action("DRAW_RESP", accept=True)
                    self.draw_offer_from = None
            elif inp.cancel:
                if self.mode == self.MODE_LAN_HOST:
                    self.draw_offer_from = None
                    self._host_broadcast_state(phase="PLAYING")
                elif self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                    self.lan_client.send_action("DRAW_RESP", accept=False)
                    self.draw_offer_from = None
                self.sound.play("cursor")
            return

        # Modal: Coronación
        if self.promo_pending is not None:
            if inp.dx != 0:
                self.promo_idx = (self.promo_idx + inp.dx) % 4
                self.sound.play("cursor")
            elif inp.confirm:
                fr, fc, tr, tc = self.promo_pending
                promo_kind = ("Q", "R", "B", "N")[self.promo_idx]
                self.promo_pending = None
                self._submit_player_move(fr, fc, tr, tc, promo_kind)
            elif inp.cancel:
                self.promo_pending = None
                self.sound.play("cursor")
            return

        # Modal: Emotes
        if self.emote_open:
            if inp.dx != 0:
                self.emote_idx = (self.emote_idx + inp.dx) % len(PANDA_EMOTES)
                self.sound.play("cursor")
            elif inp.dy != 0:
                self.emote_idx = (self.emote_idx + inp.dy * 2) % len(PANDA_EMOTES)
                self.sound.play("cursor")
            elif inp.confirm:
                self.emote_open = False
                my_name = self.white_name if self.local_color == "w" else self.black_name
                if self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                    self.lan_client.send_action("EMOTE", idx=self.emote_idx)
                    self._trigger_emote(my_name, self.emote_idx)
                else:
                    self._trigger_emote(my_name, self.emote_idx)
            elif inp.cancel or inp.special:
                self.emote_open = False
                self.sound.play("cursor")
            return

        # Modal: Menú Pausa
        if self.paused:
            items = self._pause_menu_items()
            if inp.pause or inp.cancel:
                self.paused = False
                self.sound.play("cursor")
                return
            if inp.dy != 0:
                self.pause_idx = (self.pause_idx + inp.dy) % len(items)
                self.sound.play("cursor")
            elif inp.confirm:
                act = items[self.pause_idx][1]
                if act == "resume":
                    self.paused = False
                elif act == "theme":
                    self._cycle_theme()
                elif act == "letters":
                    self._toggle_letters()
                elif act == "music":
                    self.sound.toggle_music()
                    self._save_prefs()
                elif act == "sfx":
                    self.sound.toggle_sfx()
                    self._save_prefs()
                elif act == "flip":
                    self.flipped = not self.flipped
                    self.paused = False
                    self.sound.play("select")
                elif act == "undo":
                    self._do_local_undo()
                    self.paused = False
                elif act == "draw":
                    self.paused = False
                    if self.mode == self.MODE_LAN_HOST:
                        self.draw_offer_from = self.local_color
                        self._host_broadcast_state(phase="PLAYING")
                        self._set_status("Propuesta de tablas enviada", 2.5)
                    elif self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                        self.lan_client.send_action("DRAW_OFFER")
                        self._set_status("Propuesta de tablas enviada", 2.5)
                elif act == "resign":
                    self.paused = False
                    if self.mode == self.MODE_LAN_HOST and self.local_color:
                        self.game.force_resign(self.local_color)
                        self._on_game_finished()
                        self._host_broadcast_state(phase="PLAYING")
                    elif self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                        self.lan_client.send_action("RESIGN")
                elif act == "restart":
                    self._start_match(
                        self.mode, self.white_name, self.black_name,
                        self.local_color, CLOCK_OPTIONS[self.clock_idx][0],
                    )
                elif act == "menu":
                    self._close_network()
                    self.paused = False
                    self.state = self.STATE_TITLE
                    self.sound.play("cursor")
            return

        # Controles normales del tablero
        if inp.pause:
            self.paused = True
            self.pause_idx = 0
            self.sound.play("select")
            return

        if inp.dx != 0 or inp.dy != 0:
            step_c = -inp.dx if self.flipped else inp.dx
            step_r = -inp.dy if self.flipped else inp.dy
            nr = (self.cursor[0] + step_r) % 8
            nc = (self.cursor[1] + step_c) % 8
            self.cursor = (nr, nc)
            self.sound.play("cursor")
            self._send_cursor_if_changed()

        if inp.prev_piece:
            self._jump_to_movable_piece(-1)
            self._send_cursor_if_changed()
        elif inp.next_piece:
            self._jump_to_movable_piece(1)
            self._send_cursor_if_changed()

        if inp.use_power:
            self._handle_power_button()

        if inp.hint:
            self._request_hint()

        if inp.special:
            if self.mode in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT):
                self.emote_open = True
                self.sound.play("select")
            else:
                self._do_local_undo()

        if inp.select_btn and self.mode in (self.MODE_LOCAL_2P, self.MODE_VS_AI):
            self.flipped = not self.flipped
            self.sound.play("select")

        if inp.mouse_click:
            sq = self.ui.screen_to_board(inp.mouse_click[0], inp.mouse_click[1], self.flipped)
            if sq is not None:
                self.cursor = sq
                self._handle_square_confirm(sq[0], sq[1])
                self._send_cursor_if_changed()
        elif inp.mouse_right_click or inp.cancel:
            if self.selected_sq is not None:
                self.selected_sq = None
                self.legal_targets = {}
                self.sound.play("cursor")
        elif inp.confirm:
            self._handle_square_confirm(self.cursor[0], self.cursor[1])

    def _do_local_undo(self) -> None:
        if self.mode in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT) or self.ai_thinking:
            return
        if not self.game.history:
            self.sound.play("error")
            return
        self.game.undo_move()
        if self.mode == self.MODE_VS_AI and self.game.turn != self.local_color and self.game.history:
            self.game.undo_move()
        self.selected_sq = None
        self.legal_targets = {}
        self.hint_move = None
        self.sound.play("cursor")
        self._set_status("Jugada deshecha", 1.8)

    # =========================================================================
    # DIBUJO
    # =========================================================================
    def _render(self) -> None:
        if self.state == self.STATE_TITLE:
            self.title_rects = self.ui.draw_title(
                self.theme_idx,
                self.title_idx,
                self.title_items,
                self.saves.data,
                self.local_ip,
                white_faction=self.white_faction,
                black_faction=self.black_faction,
            )
        elif self.state == self.STATE_HOST_LOBBY:
            host_name = "PAPÁ" if self.host_is_papa else "IKER"
            guest_name = "IKER" if self.host_is_papa else "PAPÁ"
            self.ui.draw_host_lobby(
                theme_idx=self.theme_idx,
                local_ip=self.local_ip,
                client_connected=bool(self.lan_host and self.lan_host.client_connected),
                host_name=host_name,
                guest_name=guest_name,
                iker_color_mode=self.iker_color_mode,
                white_faction=self.white_faction,
                black_faction=self.black_faction,
                power_mode_idx=self.power_mode_idx,
                clock_idx=self.clock_idx,
                cursor_row=self.lobby_row,
            )
        elif self.state == self.STATE_JOIN_LOBBY:
            h_info = self.lan_client.host_info if self.lan_client else {}
            h_sum = ""
            if h_info:
                wf_n = FACTION_BY_ID[self.white_faction]["name"]
                bf_n = FACTION_BY_ID[self.black_faction]["name"]
                h_sum = f"Sala de {h_info.get('host', 'PAPÁ')} • {wf_n} vs {bf_n}"
            self.ui.draw_join_lobby(
                theme_idx=self.theme_idx,
                status_text=self.lan_client.status_text if self.lan_client else "BUSCANDO...",
                connected=bool(self.lan_client and self.lan_client.connected),
                local_ip=self.local_ip,
                manual_mode=self.manual_ip_mode,
                ip_octets=self.ip_octets,
                octet_idx=self.octet_idx,
                host_summary=h_sum,
                white_faction=self.white_faction,
            )
        elif self.state == self.STATE_LOCAL_SETUP:
            pname = "IKER" if self.setup_player_idx == 0 else "PAPÁ"
            self.ui.draw_local_setup(
                theme_idx=self.theme_idx,
                vs_ai=self.setup_vs_ai,
                player_name=pname,
                human_color_idx=self.setup_color_idx,
                white_faction=self.white_faction,
                black_faction=self.black_faction,
                power_mode_idx=self.power_mode_idx,
                ai_level=self.setup_ai_level,
                clock_idx=self.clock_idx,
                cursor_row=self.setup_row,
            )
        elif self.state == self.STATE_PLAYING:
            is_lan = self.mode in (self.MODE_LAN_HOST, self.MODE_LAN_CLIENT)
            lan_ok = bool(
                (self.lan_host and self.lan_host.client_connected)
                or (self.lan_client and self.lan_client.connected)
            )
            remote_cur = None
            if self.mode == self.MODE_LAN_HOST and self.lan_host:
                remote_cur = self.lan_host.remote_cursor
            elif self.mode == self.MODE_LAN_CLIENT and self.lan_client:
                remote_cur = self.lan_client.remote_cursor

            banner = self.status_msg
            if not banner and self.game.result is None:
                focus_sq = self.selected_sq if self.selected_sq is not None else self.cursor
                fp = self.game.board[focus_sq[0]][focus_sq[1]]
                if self.game.is_in_check(self.game.turn):
                    banner = f"¡JAQUE a {self._active_turn_name()}!"
                elif self._can_local_play_now() and fp is not None and fp[0] == self.game.turn and self.powers.charges_for(fp) > 0:
                    pinfo = get_power_info(self._faction_for(fp[0]), fp[1])
                    ch = self.powers.charges_for(fp)
                    banner = f"[R2] {pinfo['power_name']} ({ch}x)"
                elif self._can_local_play_now():
                    banner = f"¡Tu turno, {self._active_turn_name()}!"
                else:
                    banner = f"Esperando jugada de {self._active_turn_name()}..."

            self.ui.draw_match(
                theme_idx=self.theme_idx,
                game=self.game,
                flipped=self.flipped,
                cursor=self.cursor,
                selected_sq=self.selected_sq,
                legal_targets=self.legal_targets,
                hint_move=self.hint_move,
                remote_cursor=remote_cur,
                white_name=self.white_name,
                black_name=self.black_name,
                white_faction=self.white_faction,
                black_faction=self.black_faction,
                powers=self.powers,
                clocks=self.clocks,
                clock_enabled=self.clock_enabled,
                show_letters=self.show_letters,
                status_banner=banner,
                is_lan=is_lan,
                lan_connected=lan_ok,
                active_emote=self.active_emote,
                ai_thinking=self.ai_thinking,
            )

            if self.promo_pending is not None:
                self.ui.draw_promotion_modal(self.theme_idx, self.game.turn, self._faction_for(self.game.turn), self.promo_idx)
            elif self.emote_open:
                self.ui.draw_emote_modal(self.theme_idx, self.emote_idx, faction=self._faction_for(self.local_color or "w"))
            elif self.draw_offer_from is not None and self.draw_offer_from != self.local_color:
                from_n = self.white_name if self.draw_offer_from == "w" else self.black_name
                self.ui.draw_draw_offer_modal(self.theme_idx, from_n)
            elif self.paused:
                items = [x[0] for x in self._pause_menu_items()]
                self.ui.draw_pause_modal(self.theme_idx, items, self.pause_idx)
            elif self.game.result is not None:
                if self.game.result == "draw":
                    hl = "¡EMPATE!"
                    wcol = None
                    wfac = self.white_faction
                else:
                    wname = self.white_name if self.game.result == "w" else self.black_name
                    hl = f"¡GANÓ {wname}!"
                    wcol = self.game.result
                    wfac = self._faction_for(wcol)
                rstat = ""
                if is_lan:
                    if self.rematch_host and not self.rematch_client:
                        rstat = "Anfitrión quiere revancha — ¡Pulsa A!"
                    elif self.rematch_client and not self.rematch_host:
                        rstat = "¡Rival pide revancha! Pulsa A para aceptar"
                self.ui.draw_gameover_modal(
                    self.theme_idx, hl, self.game.result_reason, wcol, wfac, self.saves.data, is_lan, rstat
                )

        dw, dh = self.display.get_size()
        if (dw, dh) == (SCREEN_W, SCREEN_H):
            self.display.blit(self.screen, (0, 0))
        else:
            side = min(dw, dh)
            ox = (dw - side) // 2
            oy = (dh - side) // 2
            self.display.fill((0, 0, 0))
            self.display.blit(pygame.transform.scale(self.screen, (side, side)), (ox, oy))

        pygame.display.flip()

    # =========================================================================
    # BUCLE PRINCIPAL
    # =========================================================================
    def run(self) -> None:
        try:
            while self.running:
                dt = min(0.05, self.clock.tick(FPS) / 1000.0)
                inp = self.inputs.poll()
                if inp.quit_requested or inp.exit_combo:
                    self.running = False
                    break

                self.ui.update(dt)

                if self.state == self.STATE_TITLE:
                    self._update_title(inp)
                elif self.state == self.STATE_HOST_LOBBY:
                    self._update_host_lobby(inp)
                elif self.state == self.STATE_JOIN_LOBBY:
                    self._update_join_lobby(inp)
                elif self.state == self.STATE_LOCAL_SETUP:
                    self._update_local_setup(inp)
                elif self.state == self.STATE_PLAYING:
                    self._update_playing(dt, inp)

                self._render()
        finally:
            self._close_network()
            self.sound.stop_music()
            pygame.quit()


def main() -> None:
    try:
        app = AjedrezPandaApp()
        app.run()
    except Exception:
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
