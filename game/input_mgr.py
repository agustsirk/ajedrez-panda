# -*- coding: utf-8 -*-
"""
Gestor unificado de controles para R36 Ultra (Gamepad ArkOS con D-Pad + Sticks + A/B/X/Y/L1/R1/L2/R2/Start/Select),
Teclado y Mouse (para PC / Termux:X11).
Incluye repetición suave de dirección para moverse con precisión casilla por casilla en el tablero 8x8.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Any, Dict, List, Optional, Tuple
import pygame


@dataclass
class InputFrame:
    dx: int = 0
    dy: int = 0
    confirm: bool = False
    cancel: bool = False
    hint: bool = False
    special: bool = False        # Y: Emotes en LAN / Deshacer en Solo-Local
    prev_piece: bool = False     # L1: Saltar a pieza anterior
    next_piece: bool = False     # R1: Saltar a siguiente pieza
    cycle_theme: bool = False    # L2: Cambiar tema del tablero
    use_power: bool = False      # R2: Activar Poder Divino del Dios seleccionado
    toggle_letters: bool = False # L / Menú: Mostrar/ocultar letras P/T/C/A/D/R
    select_btn: bool = False     # Select: Girar tablero / IP manual
    pause: bool = False          # Start: Menú pausa
    exit_combo: bool = False     # Select + Start al mismo tiempo
    quit_requested: bool = False
    mouse_click: Optional[Tuple[int, int]] = None
    mouse_right_click: bool = False
    events: List[Any] = field(default_factory=list)


class InputManager:
    DEADZONE = 0.45
    REPEAT_DELAY = 0.22
    REPEAT_RATE = 0.095

    def __init__(self) -> None:
        pygame.joystick.init()
        self.joysticks: Dict[int, Any] = {}
        self.refresh_joysticks()
        self._held_dir: Tuple[int, int] = (0, 0)
        self._dir_next_time: float = 0.0
        self._prev_btns: Dict[str, bool] = {}

    def refresh_joysticks(self) -> None:
        self.joysticks.clear()
        for idx in range(pygame.joystick.get_count()):
            try:
                j = pygame.joystick.Joystick(idx)
                j.init()
                jid = j.get_instance_id() if hasattr(j, "get_instance_id") else idx
                self.joysticks[jid] = j
            except Exception:
                pass

    def _primary_joy(self) -> Optional[Any]:
        return next(iter(self.joysticks.values()), None)

    @staticmethod
    def _joy_btn(joy: Optional[Any], idx: int) -> bool:
        if joy is None:
            return False
        try:
            return 0 <= idx < joy.get_numbuttons() and bool(joy.get_button(idx))
        except Exception:
            return False

    def _read_raw_dir(self, keys, joy: Optional[Any]) -> Tuple[int, int]:
        dx, dy = 0, 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += 1

        if joy is not None:
            if joy.get_numhats() > 0:
                hx, hy = joy.get_hat(0)
                if hx != 0:
                    dx = int(hx)
                if hy != 0:
                    dy = int(-hy)
            if joy.get_numaxes() >= 2:
                ax, ay = joy.get_axis(0), joy.get_axis(1)
                if abs(ax) > self.DEADZONE:
                    dx = 1 if ax > 0 else -1
                if abs(ay) > self.DEADZONE:
                    dy = 1 if ay > 0 else -1
        return dx, dy

    def poll(self) -> InputFrame:
        frame = InputFrame()
        events = pygame.event.get()
        frame.events = events

        joy_add = getattr(pygame, "JOYDEVICEADDED", -1)
        joy_rem = getattr(pygame, "JOYDEVICEREMOVED", -1)
        for ev in events:
            if ev.type == pygame.QUIT:
                frame.quit_requested = True
            elif ev.type in (joy_add, joy_rem):
                self.refresh_joysticks()
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    frame.mouse_click = ev.pos
                elif ev.button == 3:
                    frame.mouse_right_click = True

        keys = pygame.key.get_pressed()
        joy = self._primary_joy()

        # Dirección con auto-repetición limpia para D-Pad / Stick / Teclado
        raw_dir = self._read_raw_dir(keys, joy)
        now = time.monotonic()
        if raw_dir == (0, 0):
            self._held_dir = (0, 0)
            self._dir_next_time = 0.0
        elif raw_dir != self._held_dir:
            self._held_dir = raw_dir
            self._dir_next_time = now + self.REPEAT_DELAY
            frame.dx, frame.dy = raw_dir
        elif now >= self._dir_next_time:
            self._dir_next_time = now + self.REPEAT_RATE
            frame.dx, frame.dy = raw_dir

        # Mapeo unificado de botones (flanco de subida para no repetir accidentalmente)
        cur = {
            "confirm": bool(keys[pygame.K_RETURN] or keys[pygame.K_SPACE] or keys[pygame.K_z] or self._joy_btn(joy, 0)),
            "cancel": bool(keys[pygame.K_ESCAPE] or keys[pygame.K_BACKSPACE] or keys[pygame.K_x] or self._joy_btn(joy, 1)),
            "hint": bool(keys[pygame.K_h] or self._joy_btn(joy, 2)),
            "special": bool(keys[pygame.K_t] or keys[pygame.K_u] or self._joy_btn(joy, 3)),
            "prev_piece": bool(keys[pygame.K_q] or self._joy_btn(joy, 4)),
            "next_piece": bool(keys[pygame.K_e] or self._joy_btn(joy, 5)),
            "cycle_theme": bool(keys[pygame.K_c] or self._joy_btn(joy, 6)),
            "use_power": bool(keys[pygame.K_v] or keys[pygame.K_k] or self._joy_btn(joy, 7)),
            "toggle_letters": bool(keys[pygame.K_l]),
            "select_btn": bool(keys[pygame.K_f] or keys[pygame.K_TAB] or self._joy_btn(joy, 8)),
            "pause": bool(keys[pygame.K_p] or self._joy_btn(joy, 9)),
        }

        def rising(name: str) -> bool:
            return cur[name] and not self._prev_btns.get(name, False)

        frame.confirm = rising("confirm")
        frame.cancel = rising("cancel")
        frame.hint = rising("hint")
        frame.special = rising("special")
        frame.prev_piece = rising("prev_piece")
        frame.next_piece = rising("next_piece")
        frame.cycle_theme = rising("cycle_theme")
        frame.use_power = rising("use_power")
        frame.toggle_letters = rising("toggle_letters")
        frame.select_btn = rising("select_btn")
        frame.pause = rising("pause")
        frame.exit_combo = bool(self._joy_btn(joy, 8) and self._joy_btn(joy, 9))

        self._prev_btns = cur
        return frame
