# -*- coding: utf-8 -*-
"""
Motor de Poderes Exclusivos por Ejército (12 poderes 100% distintos entre sí):
  • DIOSES (2 cargas por tipo de pieza):
      P Hermes   -> Velocidad de Hermes (avance extra de 2 casillas adelante)
      R Poseidón -> Maremoto de Poseidón (empuja 1 casilla atrás a un enemigo en línea)
      N Ares     -> Armadura de Ares (escudo invencible contra capturas 1 turno)
      B Apolo    -> Flecha de Apolo (derriba Peón rival en diagonal / Profecía)
      Q Atenea   -> Sabiduría de Atenea (revive aliado caído / intercambio táctico)
      K Zeus     -> Rayo de Zeus (paraliza pieza rival más fuerte + recarga Dioses)

  • ALIENÍGENAS (1 carga por tipo, Peón 2 — 100% diferentes a los Dioses):
      P Soldado    -> Deslizamiento OVNI (mover 1 casilla lateral izq/der este turno)
      R Torreta    -> Rayo Tractor OVNI (atrae 1 casilla hacia el OVNI a un enemigo en línea)
      N Jinete     -> Salto Hiperespacial (salto recto de 2 casillas a casilla vacía este turno)
      B Psíquico   -> Teletransporte Cuántico (intercambia lugar con tu Peón más avanzado)
      Q Emperatriz -> Pulso EMP y Clon (drena 1 poder rival + clona Peón Alien junto a ella)
      K Supremo    -> Escape Nave Nodriza (teletransporta al Rey Alien a casilla segura a dist 2)

  • PANDAS y ORIGINALES: sin poderes (ajedrez puro FIDE).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from config import PIECE_VALUES, get_power_info
from game.chess_ai import get_hint_move
from game.chess_engine import ChessGame, Move, opp_color


@dataclass
class PowerResult:
    ok: bool
    faction: str = "gods"
    kind: str = ""
    power_name: str = ""
    message: str = ""
    affected: List[Tuple[int, int]] = field(default_factory=list)
    hint_move: Optional[Tuple[int, int, int, int]] = None


class GodPowerManager:
    """Gestiona poderes de Dioses (2 cargas) y Alienígenas (1 carga, Peón 2) sin romper FIDE."""

    def __init__(
        self,
        power_mode: str = "faction",
        white_faction: str = "gods",
        black_faction: str = "aliens",
    ) -> None:
        self.power_mode = power_mode  # 'faction' | 'white_gods' | 'off'
        self.white_faction = white_faction
        self.black_faction = black_faction
        self.charges: Dict[str, int] = {}
        self.shields: Dict[Tuple[int, int], str] = {}
        self.stuns: Dict[Tuple[int, int], str] = {}
        self.hermes_boost: List[Tuple[int, int]] = []
        self.alien_side_boost: List[Tuple[int, int]] = []
        self.alien_warp_boost: List[Tuple[int, int]] = []
        self.reset(power_mode, white_faction, black_faction)

    def faction_for_color(self, color: str) -> str:
        return self.white_faction if color == "w" else self.black_faction

    def reset(
        self,
        power_mode: Optional[str] = None,
        white_faction: Optional[str] = None,
        black_faction: Optional[str] = None,
    ) -> None:
        if power_mode is not None:
            self.power_mode = power_mode
        if white_faction is not None:
            self.white_faction = white_faction
        if black_faction is not None:
            self.black_faction = black_faction

        self.shields.clear()
        self.stuns.clear()
        self.hermes_boost.clear()
        self.alien_side_boost.clear()
        self.alien_warp_boost.clear()
        self.charges = {}

        for col in ("w", "b"):
            if not self.color_has_powers(col):
                continue
            fac = self.faction_for_color(col)
            if fac == "gods":
                # Los Dioses tienen 2 cargas por cada tipo de pieza!
                for k in ("P", "R", "N", "B", "Q", "K"):
                    self.charges[f"{col}{k}"] = 2
            elif fac == "aliens":
                # Los Alienígenas tienen poderes alienígenas únicos (2 peones, 1 oficiales)
                self.charges[f"{col}P"] = 2
                for k in ("R", "N", "B", "Q", "K"):
                    self.charges[f"{col}{k}"] = 1

    def color_has_powers(self, color: str) -> bool:
        if self.power_mode == "off":
            return False
        fac = self.faction_for_color(color)
        if fac not in ("gods", "aliens"):
            return False
        if self.power_mode == "white_gods":
            return color == "w"
        return True  # 'faction' -> Dioses y Alienígenas tienen poderes, Pandas/Originales no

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

    def has_active_boost(self, r: int, c: int) -> Optional[str]:
        if (r, c) in self.hermes_boost:
            return "2x"
        if (r, c) in self.alien_side_boost:
            return "<>"
        if (r, c) in self.alien_warp_boost:
            return "WARP"
        return None

    def get_extra_moves(self, game: ChessGame) -> List[Move]:
        """Genera jugadas extra temporales (Velocidad Hermes, Deslizamiento OVNI, Salto Hiperespacial)."""
        extra: List[Move] = []
        if game.result is not None:
            return extra
        color = game.turn

        def _is_safe(mv: Move) -> bool:
            test = game.clone()
            ep = test._apply_raw(mv)
            in_chk = test.is_in_check(color)
            test._revert_raw(mv, ep)
            return not in_chk

        # 1. Velocidad de Hermes (Peón avanza 2 casillas adelante desde cualquier fila)
        step = -1 if color == "w" else 1
        promo_row = 0 if color == "w" else 7
        start_row = 6 if color == "w" else 1
        for r, c in self.hermes_boost:
            p = game.board[r][c]
            if p != f"{color}P" or r == start_row:
                continue
            r1, r2 = r + step, r + 2 * step
            if 0 <= r1 < 8 and 0 <= r2 < 8 and game.board[r1][c] is None and game.board[r2][c] is None:
                for pr in (("Q", "R", "B", "N") if r2 == promo_row else (None,)):
                    mv = Move(r, c, r2, c, p, promotion=pr)
                    if _is_safe(mv):
                        extra.append(mv)

        # 2. Deslizamiento OVNI (Peón Alien se mueve 1 casilla lateral izq/der a casilla vacía)
        for r, c in self.alien_side_boost:
            p = game.board[r][c]
            if p != f"{color}P":
                continue
            for dc in (-1, 1):
                nc = c + dc
                if 0 <= nc < 8 and game.board[r][nc] is None:
                    mv = Move(r, c, r, nc, p)
                    if _is_safe(mv):
                        extra.append(mv)

        # 3. Salto Hiperespacial (Caballo Alien salta 2 casillas en línea recta a casilla vacía)
        for r, c in self.alien_warp_boost:
            p = game.board[r][c]
            if p != f"{color}N":
                continue
            for dr, dc in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8 and game.board[nr][nc] is None:
                    mv = Move(r, c, nr, nc, p)
                    if _is_safe(mv):
                        extra.append(mv)

        return extra

    def filter_legal_moves(self, game: ChessGame, moves: List[Move]) -> List[Move]:
        """Combina jugadas extra de poderes y aplica escudos/parálisis respetando siempre FIDE."""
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

        if not combined or game.is_in_check(game.turn):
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
        self.hermes_boost.clear()
        self.alien_side_boost.clear()
        self.alien_warp_boost.clear()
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
        if not self.can_activate(game, r, c):
            return PowerResult(ok=False, message="Sin poder disponible en esta pieza")

        piece = game.board[r][c]
        assert piece is not None
        color, kind = piece[0], piece[1]
        fac = self.faction_for_color(color)

        if fac == "aliens":
            return self._activate_alien_power(game, r, c, color, kind, piece)
        return self._activate_god_power(game, r, c, color, kind, piece)

    # =========================================================================
    # 6 PODERES ORIGINALES DE LOS DIOSES (fac == "gods", 2 cargas cada tipo)
    # =========================================================================
    def _activate_god_power(
        self, game: ChessGame, r: int, c: int, color: str, kind: str, piece: str
    ) -> PowerResult:
        enemy = opp_color(color)
        info = get_power_info("gods", kind)
        affected: List[Tuple[int, int]] = [(r, c)]
        hint_mv: Optional[Tuple[int, int, int, int]] = None
        msg = f"¡{info['power_name']}!"

        if kind == "P":
            step = -1 if color == "w" else 1
            r1, r2 = r + step, r + 2 * step
            start_row = 6 if color == "w" else 1
            if r == start_row:
                return PowerResult(ok=False, message="En fila inicial ya avanza 2; úsalo más adelante")
            if not (0 <= r1 < 8 and 0 <= r2 < 8) or game.board[r1][c] is not None or game.board[r2][c] is not None:
                return PowerResult(ok=False, message="Necesita 2 casillas libres delante para Hermes")
            if (r, c) not in self.hermes_boost:
                self.hermes_boost.append((r, c))
            affected.append((r2, c))
            msg = "¡Velocidad de Hermes! Avanza 2 casillas ahora"

        elif kind == "R":
            found = self._find_nearest_enemy_ray(game, r, c, enemy, ((-1, 0), (1, 0), (0, -1), (0, 1)))
            if found is None:
                return PowerResult(ok=False, message="No hay enemigo en fila o columna de Poseidón")
            er, ec, dr, dc = found
            pr, pc = er + dr, ec + dc
            pushed = False
            if 0 <= pr < 8 and 0 <= pc < 8 and game.board[pr][pc] is None:
                ep = game.board[er][ec]
                game.board[er][ec] = None
                game.board[pr][pc] = ep
                if not game.is_in_check(enemy) and not game.is_in_check(color):
                    pushed = True
                    affected.extend([(er, ec), (pr, pc)])
                    msg = "¡Maremoto de Poseidón! Rival empujado 1 casilla atrás"
                else:
                    game.board[pr][pc] = None
                    game.board[er][ec] = ep
            if not pushed:
                self.stuns[(er, ec)] = enemy
                affected.append((er, ec))
                msg = "¡Maremoto de Poseidón! Rival atrapado por la ola 1 turno"

        elif kind == "N":
            self.shields[(r, c)] = color
            msg = "¡Armadura de Ares! Invencible contra capturas 1 turno"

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
                    msg = "¡Flecha de Apolo! Peón rival derribado con luz solar"
                else:
                    game.board[tr][tc] = saved
            if not sniped:
                hint_mv = get_hint_move(game)
                msg = "¡Profecía de Apolo! El Sol revela la mejor jugada"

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

        elif kind == "K":
            strongest = self._find_strongest_enemy(game, enemy)
            if strongest is not None:
                self.stuns[strongest] = enemy
                affected.append(strongest)
            for k_other in ("P", "R", "N", "B", "Q"):
                key = f"{color}{k_other}"
                if self.charges.get(key, 0) < 2:
                    self.charges[key] = self.charges.get(key, 0) + 1
            msg = "¡Rayo de Zeus! Rival más fuerte paralizado y Dioses recargados"

        self.charges[piece] = max(0, self.charges.get(piece, 0) - 1)
        return PowerResult(
            ok=True,
            faction="gods",
            kind=kind,
            power_name=info["power_name"],
            message=msg,
            affected=affected,
            hint_move=hint_mv,
        )

    # =========================================================================
    # 6 PODERES CÓSMICOS DE ALIENÍGENAS (fac == "aliens" — 100% distintos!)
    # =========================================================================
    def _activate_alien_power(
        self, game: ChessGame, r: int, c: int, color: str, kind: str, piece: str
    ) -> PowerResult:
        enemy = opp_color(color)
        info = get_power_info("aliens", kind)
        affected: List[Tuple[int, int]] = [(r, c)]
        msg = f"¡{info['power_name']}!"

        # 1. PEÓN ALIEN — DESLIZAMIENTO OVNI (puede moverse 1 casilla lateral izq/der este turno)
        if kind == "P":
            sides = [(r, c + dc) for dc in (-1, 1) if 0 <= c + dc < 8 and game.board[r][c + dc] is None]
            if not sides:
                return PowerResult(ok=False, message="Sin espacio libre a los lados para deslizarse")
            if (r, c) not in self.alien_side_boost:
                self.alien_side_boost.append((r, c))
            affected.extend(sides)
            msg = "¡Deslizamiento OVNI! Este Peón puede moverse de costado"

        # 2. TORRETA OVNI — RAYO TRACTOR (atrae 1 casilla HACIA el OVNI al enemigo más cercano en línea)
        elif kind == "R":
            found = self._find_nearest_enemy_ray(game, r, c, enemy, ((-1, 0), (1, 0), (0, -1), (0, 1)))
            if found is None:
                return PowerResult(ok=False, message="No hay enemigo en línea de la Torreta OVNI")
            er, ec, dr, dc = found
            # Atraer hacia la torre: dirección opuesta (-dr, -dc)
            pr, pc = er - dr, ec - dc
            pulled = False
            if (pr, pc) != (r, c) and 0 <= pr < 8 and 0 <= pc < 8 and game.board[pr][pc] is None:
                ep = game.board[er][ec]
                game.board[er][ec] = None
                game.board[pr][pc] = ep
                if not game.is_in_check(enemy) and not game.is_in_check(color):
                    pulled = True
                    affected.extend([(er, ec), (pr, pc)])
                    msg = "¡Rayo Tractor OVNI! Enemigo atraído hacia la trampa"
                else:
                    game.board[pr][pc] = None
                    game.board[er][ec] = ep
            if not pulled:
                self.stuns[(er, ec)] = enemy
                affected.append((er, ec))
                msg = "¡Rayo Tractor! Enemigo inmovilizado 1 turno"

        # 3. JINETE CÓSMICO (CABALLO) — SALTO HIPERESPACIAL (salto recto de 2 casillas)
        elif kind == "N":
            warps = [
                (r + dr, c + dc)
                for dr, dc in ((-2, 0), (2, 0), (0, -2), (0, 2))
                if 0 <= r + dr < 8 and 0 <= c + dc < 8 and game.board[r + dr][c + dc] is None
            ]
            if not warps:
                return PowerResult(ok=False, message="Sin casilla libre a 2 pasos rectos para salto")
            if (r, c) not in self.alien_warp_boost:
                self.alien_warp_boost.append((r, c))
            affected.extend(warps[:2])
            msg = "¡Salto Hiperespacial! Ahora puede saltar 2 casillas recto"

        # 4. PSÍQUICO ALIEN (ALFIL) — TELETRANSPORTE CUÁNTICO (intercambia con tu Peón más avanzado)
        elif kind == "B":
            swapped = self._try_swap_with_advanced_pawn(game, r, c, color, enemy)
            if swapped is None:
                return PowerResult(ok=False, message="Sin Peón aliado seguro para teletransporte cuántico")
            affected.append(swapped)
            msg = "¡Teletransporte Cuántico! Psíquico infiltrado al frente"

        # 5. EMPERATRIZ ALIEN (REINA) — PULSO EMP Y CLONACIÓN (drena poder rival + clona peón junto a ella)
        elif kind == "Q":
            drained = self._drain_enemy_power(enemy)
            cloned = self._try_clone_pawn_adjacent(game, r, c, color, enemy)
            if cloned is not None:
                affected.append(cloned)
            if drained and cloned:
                msg = "¡Pulso EMP y Clon! Poder rival drenado y Peón clonado"
            elif cloned:
                msg = "¡Clonación Alien! Nuevo Peón Alien junto a la Emperatriz"
            elif drained:
                msg = "¡Pulso EMP! Drenada 1 carga de poder de los Dioses"
            else:
                return PowerResult(ok=False, message="Sin espacio para clonar ni poderes rivales que drenar")

        # 6. SUPREMO ALIEN (REY) — ESCAPE NAVE NODRIZA (teletransporta al Rey a casilla segura a dist 2)
        elif kind == "K":
            dest = self._find_safe_mothership_square(game, r, c, color, enemy)
            if dest is None:
                return PowerResult(ok=False, message="Sin casilla segura a distancia 2 para Nave Nodriza")
            nr, nc = dest
            king_code = game.board[r][c]
            game.board[r][c] = None
            game.board[nr][nc] = king_code
            game.castling[f"{color}K"] = False
            game.castling[f"{color}Q"] = False
            affected.append((nr, nc))
            msg = "¡Escape Nave Nodriza! Supremo Alien teletransportado a salvo"

        self.charges[piece] = max(0, self.charges.get(piece, 0) - 1)
        return PowerResult(
            ok=True,
            faction="aliens",
            kind=kind,
            power_name=info["power_name"],
            message=msg,
            affected=affected,
        )

    # =========================================================================
    # HELPERS
    # =========================================================================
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
        candidate_code = None
        for pref in ("N", "B", "R", "P"):
            code = f"{color}{pref}"
            if code in cap_list:
                candidate_code = code
                break
        if candidate_code is None:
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

    @staticmethod
    def _try_swap_with_advanced_pawn(
        game: ChessGame, r: int, c: int, color: str, enemy: str
    ) -> Optional[Tuple[int, int]]:
        """Intercambia el Psíquico Alien con su Peón más avanzado sin quedar en fila 0/7 ilegal."""
        pawns: List[Tuple[int, int]] = []
        for nr in range(1, 7):
            for nc in range(8):
                if game.board[nr][nc] == f"{color}P":
                    pawns.append((nr, nc))
        # Ordenar por más avanzado (fila menor para Blancas, fila mayor para Negras)
        pawns.sort(key=lambda rc: rc[0] if color == "w" else -rc[0])
        b_piece = game.board[r][c]
        for nr, nc in pawns:
            # No dejar al Peón intercambiado en fila 0 o 7
            if r in (0, 7):
                continue
            p_piece = game.board[nr][nc]
            game.board[r][c] = p_piece
            game.board[nr][nc] = b_piece
            ok = (not game.is_in_check(enemy)) and (not game.is_in_check(color))
            if ok:
                return (nr, nc)
            game.board[r][c] = b_piece
            game.board[nr][nc] = p_piece
        # Si el Alfil está en fila 0/7, intercambiar con un Caballo o Torre aliada
        return GodPowerManager._try_tactical_swap(game, r, c, color, enemy)

    def _drain_enemy_power(self, enemy: str) -> bool:
        for k in ("Q", "K", "R", "B", "N", "P"):
            code = f"{enemy}{k}"
            if self.charges.get(code, 0) > 0:
                self.charges[code] -= 1
                return True
        return False

    @staticmethod
    def _try_clone_pawn_adjacent(
        game: ChessGame, r: int, c: int, color: str, enemy: str
    ) -> Optional[Tuple[int, int]]:
        pawn_code = f"{color}P"
        cur_p = sum(1 for row in game.board for p in row if p == pawn_code)
        if cur_p >= 8:
            return None
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 1 <= nr <= 6 and 0 <= nc < 8 and game.board[nr][nc] is None:
                    game.board[nr][nc] = pawn_code
                    if not game.is_in_check(enemy) and not game.is_in_check(color):
                        cap_list = game.captured_by_black if color == "w" else game.captured_by_white
                        if pawn_code in cap_list:
                            cap_list.remove(pawn_code)
                        return (nr, nc)
                    game.board[nr][nc] = None
        return None

    @staticmethod
    def _find_safe_mothership_square(
        game: ChessGame, r: int, c: int, color: str, enemy: str
    ) -> Optional[Tuple[int, int]]:
        king_code = game.board[r][c]
        candidates: List[Tuple[int, int]] = []
        for dr in range(-2, 3):
            for dc in range(-2, 3):
                if max(abs(dr), abs(dc)) != 2:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8 and game.board[nr][nc] is None:
                    candidates.append((nr, nc))
        # Preferir esquinas/filas traseras seguras del propio bando
        home_row = 7 if color == "w" else 0
        candidates.sort(key=lambda rc: abs(rc[0] - home_row))
        for nr, nc in candidates:
            game.board[r][c] = None
            game.board[nr][nc] = king_code
            safe = (not game.is_in_check(color)) and (not game.is_in_check(enemy))
            game.board[nr][nc] = None
            game.board[r][c] = king_code
            if safe:
                return (nr, nc)
        return None

    def to_dict(self) -> dict:
        return {
            "pm": self.power_mode,
            "wf": self.white_faction,
            "bf": self.black_faction,
            "ch": dict(self.charges),
            "sh": [[r, c, col] for (r, c), col in self.shields.items()],
            "st": [[r, c, col] for (r, c), col in self.stuns.items()],
            "hb": [[r, c] for (r, c) in self.hermes_boost],
            "asb": [[r, c] for (r, c) in self.alien_side_boost],
            "awb": [[r, c] for (r, c) in self.alien_warp_boost],
        }

    def from_dict(self, data: Optional[dict]) -> None:
        if not isinstance(data, dict):
            return
        self.power_mode = str(data.get("pm", self.power_mode))
        self.white_faction = str(data.get("wf", self.white_faction))
        self.black_faction = str(data.get("bf", self.black_faction))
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
        self.hermes_boost = [
            (int(item[0]), int(item[1])) for item in data.get("hb", []) if isinstance(item, list) and len(item) == 2
        ]
        self.alien_side_boost = [
            (int(item[0]), int(item[1])) for item in data.get("asb", []) if isinstance(item, list) and len(item) == 2
        ]
        self.alien_warp_boost = [
            (int(item[0]), int(item[1])) for item in data.get("awb", []) if isinstance(item, list) and len(item) == 2
        ]
