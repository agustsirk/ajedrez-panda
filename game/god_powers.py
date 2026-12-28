# -*- coding: utf-8 -*-
"""
Sistema de Poderes de los Dioses para Ajedrez de Dioses (R36 Ultra 1 y 2 consolas).
- Todas las piezas se mueven y comen 100% como ajedrez clásico FIDE.
- Por defecto SOLO las piezas Blancas (Dioses) tienen poderes divinos ('white_gods'),
  o se puede activar para ambos equipos ('both') o desactivar ('off').
- Nunca rompe reglas de jaque, jaque mate ni ahogado: si un jugador está en jaque
  o se quedaría sin jugadas por escudo/aturdimiento, las reglas FIDE siempre prevalecen.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from config import GOD_POWERS
from game.chess_ai import get_hint_move
from game.chess_engine import ChessGame, Move, opp_color


@dataclass
class PowerResult:
    ok: bool
    kind: str = ""
    power_name: str = ""
    message: str = ""
    affected: List[Tuple[int, int]] = field(default_factory=list)
    hint_move: Optional[Tuple[int, int, int, int]] = None


class GodPowerManager:
    """Gestiona cargas de poder, escudos divinos, aturdimientos y revivir peones."""

    def __init__(self, power_mode: str = "white_gods") -> None:
        self.power_mode = power_mode  # 'white_gods' | 'both' | 'off'
        self.charges: Dict[str, int] = {}
        # (r, c) -> dueño de la pieza protegida ('w' o 'b') mientras dure 1 turno rival
        self.shields: Dict[Tuple[int, int], str] = {}
        # (r, c) -> dueño de la pieza aturdida ('w' o 'b') durante su próximo turno
        self.stuns: Dict[Tuple[int, int], str] = {}
        self.reset(power_mode)

    def reset(self, power_mode: Optional[str] = None) -> None:
        if power_mode is not None:
            self.power_mode = power_mode
        self.shields.clear()
        self.stuns.clear()
        self.charges = {}
        for col in ("w", "b"):
            if self.color_has_powers(col):
                self.charges[f"{col}P"] = 2
                self.charges[f"{col}R"] = 1
                self.charges[f"{col}N"] = 1
                self.charges[f"{col}B"] = 1
                self.charges[f"{col}Q"] = 1
                self.charges[f"{col}K"] = 1

    def color_has_powers(self, color: str) -> bool:
        if self.power_mode == "off":
            return False
        if self.power_mode == "white_gods":
            return color == "w"
        return self.power_mode == "both"

    def charges_for(self, piece_code: Optional[str]) -> int:
        if not piece_code or len(piece_code) != 2:
            return 0
        if not self.color_has_powers(piece_code[0]):
            return 0
        return int(self.charges.get(piece_code, 0))

    def can_activate(self, game: ChessGame, r: int, c: int) -> bool:
        if game.result is not None:
            return False
        p = game.board[r][c]
        if p is None or p[0] != game.turn:
            return False
        return self.charges_for(p) > 0

    def filter_legal_moves(self, game: ChessGame, moves: List[Move]) -> List[Move]:
        """Aplica escudos y aturdimientos sin romper jamás las reglas de jaque ni ahogado."""
        if self.power_mode == "off" or not moves:
            return moves
        # Si el jugador está en jaque, jamás bloquear defensas legales
        if game.is_in_check(game.turn):
            return moves

        filtered: List[Move] = []
        for mv in moves:
            # Pieza aturdida no puede moverse este turno
            if self.stuns.get((mv.fr, mv.fc)) == game.turn:
                continue
            # Casilla enemiga con Escudo Divino no puede ser capturada este turno
            if (mv.tr, mv.tc) in self.shields and self.shields[(mv.tr, mv.tc)] != game.turn:
                continue
            filtered.append(mv)

        # Garantía anti-ahogado artificial: si los efectos dejarían sin jugadas, permitir legales
        return filtered if filtered else moves

    def on_move_executed(self, move: Move, mover_color: str) -> None:
        """Actualiza escudos/aturdimientos tras una jugada."""
        # Limpiar escudo si la casilla destino fue capturada
        self.shields.pop((move.tr, move.tc), None)
        self.stuns.pop((move.tr, move.tc), None)

        # Si la pieza que se movió tenía escudo, su escudo viaja con ella
        if (move.fr, move.fc) in self.shields:
            owner = self.shields.pop((move.fr, move.fc))
            self.shields[(move.tr, move.tc)] = owner

        # Al terminar el turno de mover_color:
        # - Expiran sus aturdimientos (ya sufrió su turno aturdido)
        # - Expiran los escudos del rival (ya protegieron durante este turno)
        enemy = opp_color(mover_color)
        for sq in [k for k, v in self.stuns.items() if v == mover_color]:
            del self.stuns[sq]
        for sq in [k for k, v in self.shields.items() if v == enemy]:
            del self.shields[sq]

    def activate_power(self, game: ChessGame, r: int, c: int) -> PowerResult:
        """Activa el poder divino único de la pieza Dios en (r, c)."""
        if not self.can_activate(game, r, c):
            return PowerResult(ok=False, message="Sin poder divino disponible en esta pieza")

        piece = game.board[r][c]
        assert piece is not None
        color, kind = piece[0], piece[1]
        enemy = opp_color(color)
        info = GOD_POWERS[kind]
        affected: List[Tuple[int, int]] = [(r, c)]
        hint_mv: Optional[Tuple[int, int, int, int]] = None
        msg = f"¡{info['power_name']}!"

        if kind == "P":
            # Escudo de Rayo sobre este Peón Dios
            self.shields[(r, c)] = color
            msg = "¡Escudo de Rayo! Este Peón Dios resiste 1 turno"

        elif kind == "R":
            # Terremoto Sagrado: aturde al enemigo (no Rey) más cercano en su fila o columna
            target = self._find_nearest_enemy_on_lines(game, r, c, enemy, ((-1, 0), (1, 0), (0, -1), (0, 1)))
            if target is not None:
                self.stuns[target] = enemy
                affected.append(target)
                msg = "¡Terremoto Sagrado! Pieza rival aturdida 1 turno"
            else:
                self.shields[(r, c)] = color
                msg = "¡Muralla Titánica! La Torre obtiene Escudo 1 turno"

        elif kind == "N":
            # Torbellino Divino: escudo para Pegaso + aturde enemigo cercano (radio 2)
            self.shields[(r, c)] = color
            near = self._find_nearest_enemy_in_radius(game, r, c, enemy, radius=2)
            if near is not None:
                self.stuns[near] = enemy
                affected.append(near)
                msg = "¡Torbellino! Escudo en Pegaso y rival aturdido"
            else:
                msg = "¡Torbellino Divino! Pegaso protegido 1 turno"

        elif kind == "B":
            # Destello Solar: revela pista divina + escuda aliado en diagonal (o a sí mismo)
            hint_mv = get_hint_move(game)
            ally = self._find_nearest_ally_on_lines(game, r, c, color, ((-1, -1), (-1, 1), (1, -1), (1, 1)))
            if ally is not None:
                self.shields[ally] = color
                affected.append(ally)
                msg = "¡Destello Solar! Pista divina y aliado escudado"
            else:
                self.shields[(r, c)] = color
                msg = "¡Destello Solar! Pista divina y escudo solar"

        elif kind == "Q":
            # Supernova Divina: escudo estelar a la Reina + revive 1 Peón Dios si falta alguno
            self.shields[(r, c)] = color
            revived_sq = self._try_revive_pawn(game, color)
            if revived_sq is not None:
                affected.append(revived_sq)
                msg = "¡Supernova! Escudo estelar y Peón Dios revivido"
            else:
                msg = "¡Supernova Divina! Reina protegida por estrellas"

        elif kind == "K":
            # Juicio del Trueno: recarga todos los otros Dioses y escuda aliados adyacentes
            for k_other in ("P", "R", "N", "B", "Q"):
                key = f"{color}{k_other}"
                if self.charges.get(key, 0) < 1:
                    self.charges[key] = 1
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 8 and 0 <= nc < 8:
                        ap = game.board[nr][nc]
                        if ap is not None and ap[0] == color and ap[1] != "K":
                            self.shields[(nr, nc)] = color
                            affected.append((nr, nc))
            msg = "¡Juicio del Trueno! Poderes recargados y guardia real"

        self.charges[piece] = max(0, self.charges.get(piece, 0) - 1)
        return PowerResult(
            ok=True,
            kind=kind,
            power_name=info["power_name"],
            message=msg,
            affected=affected,
            hint_move=hint_mv,
        )

    @staticmethod
    def _find_nearest_enemy_on_lines(
        game: ChessGame, r: int, c: int, enemy: str, dirs: Tuple[Tuple[int, int], ...]
    ) -> Optional[Tuple[int, int]]:
        best = None
        best_d = 99
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            dist = 1
            while 0 <= nr < 8 and 0 <= nc < 8:
                p = game.board[nr][nc]
                if p is not None:
                    if p[0] == enemy and p[1] != "K" and dist < best_d:
                        best_d = dist
                        best = (nr, nc)
                    break
                nr += dr
                nc += dc
                dist += 1
        return best

    @staticmethod
    def _find_nearest_ally_on_lines(
        game: ChessGame, r: int, c: int, color: str, dirs: Tuple[Tuple[int, int], ...]
    ) -> Optional[Tuple[int, int]]:
        best = None
        best_d = 99
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            dist = 1
            while 0 <= nr < 8 and 0 <= nc < 8:
                p = game.board[nr][nc]
                if p is not None:
                    if p[0] == color and p[1] != "K" and dist < best_d:
                        best_d = dist
                        best = (nr, nc)
                    break
                nr += dr
                nc += dc
                dist += 1
        return best

    @staticmethod
    def _find_nearest_enemy_in_radius(
        game: ChessGame, r: int, c: int, enemy: str, radius: int = 2
    ) -> Optional[Tuple[int, int]]:
        best = None
        best_d = 99
        for nr in range(max(0, r - radius), min(8, r + radius + 1)):
            for nc in range(max(0, c - radius), min(8, c + radius + 1)):
                if nr == r and nc == c:
                    continue
                p = game.board[nr][nc]
                if p is not None and p[0] == enemy and p[1] != "K":
                    d = abs(nr - r) + abs(nc - c)
                    if d < best_d:
                        best_d = d
                        best = (nr, nc)
        return best

    @staticmethod
    def _try_revive_pawn(game: ChessGame, color: str) -> Optional[Tuple[int, int]]:
        pawn_code = f"{color}P"
        cur_pawns = sum(1 for row in game.board for p in row if p == pawn_code)
        if cur_pawns >= 8:
            return None
        home_row = 6 if color == "w" else 1
        enemy = opp_color(color)
        # Preferir columnas centrales
        for col in (3, 4, 2, 5, 1, 6, 0, 7):
            if game.board[home_row][col] is None:
                game.board[home_row][col] = pawn_code
                # Asegurar que no cree un jaque ilegal instantáneo al rey enemigo
                if game.is_in_check(enemy):
                    game.board[home_row][col] = None
                    continue
                # Actualizar lista de capturas
                cap_list = game.captured_by_black if color == "w" else game.captured_by_white
                if pawn_code in cap_list:
                    cap_list.remove(pawn_code)
                return (home_row, col)
        return None

    def to_dict(self) -> dict:
        return {
            "pm": self.power_mode,
            "ch": dict(self.charges),
            "sh": [[r, c, col] for (r, c), col in self.shields.items()],
            "st": [[r, c, col] for (r, c), col in self.stuns.items()],
        }

    def from_dict(self, data: Optional[dict]) -> None:
        if not isinstance(data, dict):
            return
        self.power_mode = str(data.get("pm", self.power_mode))
        ch = data.get("ch")
        if isinstance(ch, dict):
            self.charges = {str(k): int(v) for k, v in ch.items()}
        self.shields = {}
        for item in data.get("sh", []):
            if isinstance(item, list) and len(item) == 3:
                self.shields[(int(item[0]), int(item[1]))] = str(item[2])
        self.stuns = {}
        for item in data.get("st", []):
            if isinstance(item, list) and len(item) == 3:
                self.stuns[(int(item[0]), int(item[1]))] = str(item[2])
