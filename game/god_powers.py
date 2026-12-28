# -*- coding: utf-8 -*-
"""
Sistema de 6 Poderes Originales Únicos de los Dioses del Olimpo (cada uno diferente al otro):
  - Peón (Hermes):   VELOCIDAD DE HERMES — permite avanzar 2 casillas este turno en cualquier fila.
  - Torre (Poseidón): MAREMOTO DE POSEIDÓN — empuja 1 casilla atrás a un enemigo en fila/columna.
  - Caballo (Ares):   ARMADURA DE ARES — escudo invencible de fuego durante 1 turno rival.
  - Alfil (Apolo):    FLECHA DE APOLO — derriba a distancia un peón rival en diagonal (o Profecía).
  - Reina (Atenea):   SABIDURÍA DE ATENEA — revive 1 aliado caído (o intercambio táctico con aliado).
  - Rey (Zeus):       RAYO DE ZEUS — paraliza 1 turno a la pieza rival más fuerte y recarga Dioses.

Todas las piezas conservan el movimiento y captura del ajedrez clásico FIDE, y ningún poder
puede provocar jamás un estado ilegal de jaque ni un ahogado artificial.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from config import GOD_POWERS, PIECE_VALUES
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
    """Gestiona las 6 habilidades únicas de los Dioses del Olimpo."""

    def __init__(self, power_mode: str = "white_gods") -> None:
        self.power_mode = power_mode  # 'white_gods' | 'both' | 'off'
        self.charges: Dict[str, int] = {}
        # (r, c) -> dueño de la pieza protegida por Armadura de Ares (1 turno rival)
        self.shields: Dict[Tuple[int, int], str] = {}
        # (r, c) -> dueño de la pieza paralizada por Rayo de Zeus / Maremoto (1 turno)
        self.stuns: Dict[Tuple[int, int], str] = {}
        # Casillas de Peones con Velocidad de Hermes activa este turno (pueden avanzar 2)
        self.hermes_boost: List[Tuple[int, int]] = []
        self.reset(power_mode)

    def reset(self, power_mode: Optional[str] = None) -> None:
        if power_mode is not None:
            self.power_mode = power_mode
        self.shields.clear()
        self.stuns.clear()
        self.hermes_boost.clear()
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

    def get_extra_moves(self, game: ChessGame) -> List[Move]:
        """Devuelve jugadas extra temporales habilitadas por Velocidad de Hermes (avance de 2)."""
        extra: List[Move] = []
        if not self.hermes_boost or game.result is not None:
            return extra
        color = game.turn
        step = -1 if color == "w" else 1
        promo_row = 0 if color == "w" else 7
        for r, c in self.hermes_boost:
            p = game.board[r][c]
            if p != f"{color}P":
                continue
            r1 = r + step
            r2 = r + 2 * step
            if not (0 <= r1 < 8 and 0 <= r2 < 8):
                continue
            if game.board[r1][c] is not None or game.board[r2][c] is not None:
                continue
            # Evitar duplicar si el peón ya estaba en su fila inicial (ya tiene avance de 2 normal)
            start_row = 6 if color == "w" else 1
            if r == start_row:
                continue
            cand_promos = ("Q", "R", "B", "N") if r2 == promo_row else (None,)
            for pr in cand_promos:
                mv = Move(r, c, r2, c, p, promotion=pr)
                # Probar que no deja al propio rey en jaque
                test = game.clone()
                ep = test._apply_raw(mv)
                in_chk = test.is_in_check(color)
                test._revert_raw(mv, ep)
                if not in_chk:
                    extra.append(mv)
        return extra

    def filter_legal_moves(self, game: ChessGame, moves: List[Move]) -> List[Move]:
        """Agrega impulsos de Hermes y aplica Armadura de Ares / Parálisis de Zeus sin romper FIDE."""
        if self.power_mode == "off":
            return moves

        combined = list(moves)
        extra = self.get_extra_moves(game)
        if extra:
            existing = {(m.fr, m.fc, m.tr, m.tc, m.promotion) for m in combined}
            for em in extra:
                key = (em.fr, em.fc, em.tr, em.tc, em.promotion)
                if key not in existing:
                    combined.append(em)

        if not combined:
            return combined
        if game.is_in_check(game.turn):
            return combined

        filtered: List[Move] = []
        for mv in combined:
            if self.stuns.get((mv.fr, mv.fc)) == game.turn:
                continue
            if (mv.tr, mv.tc) in self.shields and self.shields[(mv.tr, mv.tc)] != game.turn:
                continue
            filtered.append(mv)

        return filtered if filtered else combined

    def on_move_executed(self, move: Move, mover_color: str) -> None:
        """Actualiza escudos, aturdimientos e impulsos tras ejecutarse una jugada."""
        self.hermes_boost.clear()
        self.shields.pop((move.tr, move.tc), None)
        self.stuns.pop((move.tr, move.tc), None)

        if (move.fr, move.fc) in self.shields:
            owner = self.shields.pop((move.fr, move.fc))
            self.shields[(move.tr, move.tc)] = owner

        enemy = opp_color(mover_color)
        for sq in [k for k, v in self.stuns.items() if v == mover_color]:
            del self.stuns[sq]
        for sq in [k for k, v in self.shields.items() if v == enemy]:
            del self.shields[sq]

    def activate_power(self, game: ChessGame, r: int, c: int) -> PowerResult:
        """Activa el poder original y único de cada uno de los 6 Dioses del Olimpo."""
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

        # ---------------------------------------------------------------------
        # 1. PEÓN — HERMES: Velocidad Divina (avance extra de 2 casillas)
        # ---------------------------------------------------------------------
        if kind == "P":
            step = -1 if color == "w" else 1
            r1, r2 = r + step, r + 2 * step
            start_row = 6 if color == "w" else 1
            if r == start_row:
                return PowerResult(ok=False, message="En fila inicial ya avanza 2; úsalo más adelante")
            if not (0 <= r1 < 8 and 0 <= r2 < 8) or game.board[r1][c] is not None or game.board[r2][c] is not None:
                return PowerResult(ok=False, message="Necesita 2 casillas libres delante para impulsarse")
            if (r, c) not in self.hermes_boost:
                self.hermes_boost.append((r, c))
            affected.append((r2, c))
            msg = "¡Velocidad de Hermes! Este Peón puede avanzar 2 casillas ahora"

        # ---------------------------------------------------------------------
        # 2. TORRE — POSEIDÓN: Maremoto (empuja 1 casilla atrás a un enemigo)
        # ---------------------------------------------------------------------
        elif kind == "R":
            found = self._find_nearest_enemy_ray(game, r, c, enemy, ((-1, 0), (1, 0), (0, -1), (0, 1)))
            if found is None:
                return PowerResult(ok=False, message="No hay enemigo en la fila o columna de Poseidón")
            er, ec, dr, dc = found
            pr, pc = er + dr, ec + dc
            pushed = False
            if 0 <= pr < 8 and 0 <= pc < 8 and game.board[pr][pc] is None:
                # Comprobar que empujar no provoque un jaque ilegal previo al turno
                ep = game.board[er][ec]
                game.board[er][ec] = None
                game.board[pr][pc] = ep
                if not game.is_in_check(enemy) and not game.is_in_check(color):
                    pushed = True
                    affected.extend([(er, ec), (pr, pc)])
                    msg = "¡Maremoto de Poseidón! Pieza rival empujada por la ola"
                else:
                    game.board[pr][pc] = None
                    game.board[er][ec] = ep
            if not pushed:
                self.stuns[(er, ec)] = enemy
                affected.append((er, ec))
                msg = "¡Maremoto de Poseidón! Rival atrapado por la ola 1 turno"

        # ---------------------------------------------------------------------
        # 3. CABALLO — ARES: Armadura de Guerra (ÚNICO poder de escudo invencible)
        # ---------------------------------------------------------------------
        elif kind == "N":
            self.shields[(r, c)] = color
            msg = "¡Armadura de Ares! Invencible contra capturas 1 turno"

        # ---------------------------------------------------------------------
        # 4. ALFIL — APOLO: Flecha Solar (derriba un Peón rival en diagonal o Profecía)
        # ---------------------------------------------------------------------
        elif kind == "B":
            target = self._find_diagonal_enemy_pawn(game, r, c, enemy, max_dist=4)
            sniped = False
            if target is not None:
                tr, tc = target
                saved = game.board[tr][tc]
                game.board[tr][tc] = None
                if not game.is_in_check(enemy) and not game.is_in_check(color):
                    sniped = True
                    cap_list = game.captured_by_white if color == "w" else game.captured_by_black
                    if saved:
                        cap_list.append(saved)
                        cap_list.sort(key=lambda p: -PIECE_VALUES.get(p[1], 0))
                    affected.append((tr, tc))
                    msg = "¡Flecha de Apolo! Peón enemigo derribado por luz solar"
                else:
                    game.board[tr][tc] = saved
            if not sniped:
                hint_mv = get_hint_move(game)
                msg = "¡Profecía de Apolo! El Sol revela la mejor jugada"

        # ---------------------------------------------------------------------
        # 5. REINA — ATENEA: Sabiduría (revive aliado caído o intercambio táctico)
        # ---------------------------------------------------------------------
        elif kind == "Q":
            revived = self._try_revive_fallen_ally(game, color)
            if revived is not None:
                sq_rev, kind_rev = revived
                affected.append(sq_rev)
                label_map = {"R": "Torre", "B": "Alfil", "N": "Caballo", "P": "Peón"}
                msg = f"¡Sabiduría de Atenea! Revivió un {label_map.get(kind_rev, 'aliado')}"
            else:
                swapped = self._try_tactical_swap(game, r, c, color, enemy)
                if swapped is None:
                    return PowerResult(ok=False, message="Atenea no puede revivir ni intercambiar ahora")
                affected.append(swapped)
                msg = "¡Estrategia de Atenea! Intercambio táctico de posiciones"

        # ---------------------------------------------------------------------
        # 6. REY — ZEUS: Rayo del Olimpo (paraliza pieza rival más fuerte + recarga Dioses)
        # ---------------------------------------------------------------------
        elif kind == "K":
            strongest = self._find_strongest_enemy(game, enemy)
            if strongest is not None:
                self.stuns[strongest] = enemy
                affected.append(strongest)
            for k_other in ("P", "R", "N", "B", "Q"):
                key = f"{color}{k_other}"
                if self.charges.get(key, 0) < 1:
                    self.charges[key] = 1
            msg = "¡Rayo de Zeus! Rival más fuerte paralizado y Dioses recargados"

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
    def _find_nearest_enemy_ray(
        game: ChessGame, r: int, c: int, enemy: str, dirs: Tuple[Tuple[int, int], ...]
    ) -> Optional[Tuple[int, int, int, int]]:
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
                        best = (nr, nc, dr, dc)
                    break
                nr += dr
                nc += dc
                dist += 1
        return best

    @staticmethod
    def _find_diagonal_enemy_pawn(
        game: ChessGame, r: int, c: int, enemy: str, max_dist: int = 4
    ) -> Optional[Tuple[int, int]]:
        best = None
        best_d = 99
        for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            nr, nc = r + dr, c + dc
            dist = 1
            while 0 <= nr < 8 and 0 <= nc < 8 and dist <= max_dist:
                p = game.board[nr][nc]
                if p is not None:
                    if p == f"{enemy}P" and dist < best_d:
                        best_d = dist
                        best = (nr, nc)
                    break
                nr += dr
                nc += dc
                dist += 1
        return best

    @staticmethod
    def _find_strongest_enemy(game: ChessGame, enemy: str) -> Optional[Tuple[int, int]]:
        best = None
        best_val = -1
        for r in range(8):
            for c in range(8):
                p = game.board[r][c]
                if p is not None and p[0] == enemy and p[1] != "K":
                    val = PIECE_VALUES.get(p[1], 0)
                    if val > best_val:
                        best_val = val
                        best = (r, c)
        return best

    @staticmethod
    def _try_revive_fallen_ally(game: ChessGame, color: str) -> Optional[Tuple[Tuple[int, int], str]]:
        enemy = opp_color(color)
        cap_list = game.captured_by_black if color == "w" else game.captured_by_white
        # Prioridad justa: Caballo / Alfil / Torre / Peón (nunca segunda Reina)
        candidate_code = None
        for pref in ("N", "B", "R", "P"):
            code = f"{color}{pref}"
            if code in cap_list:
                candidate_code = code
                break
        if candidate_code is None:
            # También revisar si faltan peones en el tablero
            cur_p = sum(1 for row in game.board for p in row if p == f"{color}P")
            if cur_p < 8:
                candidate_code = f"{color}P"
            else:
                return None

        rows = (6, 7) if color == "w" else (1, 0)
        for hr in rows:
            for col in (3, 4, 2, 5, 1, 6, 0, 7):
                if game.board[hr][col] is None:
                    game.board[hr][col] = candidate_code
                    if game.is_in_check(enemy) or game.is_in_check(color):
                        game.board[hr][col] = None
                        continue
                    if candidate_code in cap_list:
                        cap_list.remove(candidate_code)
                    return ((hr, col), candidate_code[1])
        return None

    @staticmethod
    def _try_tactical_swap(
        game: ChessGame, r: int, c: int, color: str, enemy: str
    ) -> Optional[Tuple[int, int]]:
        best = None
        best_d = 99
        for nr in range(8):
            for nc in range(8):
                if nr == r and nc == c:
                    continue
                p = game.board[nr][nc]
                if p is not None and p[0] == color and p[1] in ("B", "N", "R", "P"):
                    d = abs(nr - r) + abs(nc - c)
                    if d < best_d:
                        # Probar intercambio seguro
                        q_piece = game.board[r][c]
                        game.board[r][c] = p
                        game.board[nr][nc] = q_piece
                        ok = (not game.is_in_check(enemy)) and (not game.is_in_check(color))
                        game.board[r][c] = q_piece
                        game.board[nr][nc] = p
                        if ok:
                            best_d = d
                            best = (nr, nc)
        if best is not None:
            nr, nc = best
            game.board[r][c], game.board[nr][nc] = game.board[nr][nc], game.board[r][c]
        return best

    def to_dict(self) -> dict:
        return {
            "pm": self.power_mode,
            "ch": dict(self.charges),
            "sh": [[r, c, col] for (r, c), col in self.shields.items()],
            "st": [[r, c, col] for (r, c), col in self.stuns.items()],
            "hb": [[r, c] for (r, c) in self.hermes_boost],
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
        self.hermes_boost = []
        for item in data.get("hb", []):
            if isinstance(item, list) and len(item) == 2:
                self.hermes_boost.append((int(item[0]), int(item[1])))
