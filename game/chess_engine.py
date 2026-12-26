# -*- coding: utf-8 -*-
"""
Motor completo de Ajedrez (100% reglas FIDE) para Ajedrez Panda.
- Movimiento completo de las 6 piezas
- Enroque corto (O-O) y largo (O-O-O) con validación de casillas atacadas
- Captura al paso (en passant)
- Coronación de peón (Dama, Torre, Alfil, Caballo)
- Jaque, Jaque Mate, Ahogado (Stalemate)
- Tablas por material insuficiente, triple repetición y regla de 50 movimientos
- Notación algebraica en español (SAN) y serialización FEN para red Wi-Fi LAN
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

FILES = "abcdefgh"
RANKS = "87654321"
SAN_LETTER_ES = {"K": "R", "Q": "D", "R": "T", "B": "A", "N": "C", "P": ""}
PIECE_VAL = {"P": 1, "N": 3, "B": 3, "R": 5, "Q": 9, "K": 0}

INITIAL_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def sq_to_alg(r: int, c: int) -> str:
    return f"{FILES[c]}{RANKS[r]}"


def alg_to_sq(s: str) -> Tuple[int, int]:
    return RANKS.index(s[1]), FILES.index(s[0])


def opp_color(color: str) -> str:
    return "b" if color == "w" else "w"


@dataclass
class Move:
    fr: int
    fc: int
    tr: int
    tc: int
    piece: str
    captured: Optional[str] = None
    promotion: Optional[str] = None  # 'Q', 'R', 'B', 'N'
    is_en_passant: bool = False
    is_castling: Optional[str] = None  # 'K' or 'Q'
    san: str = ""

    def to_uci(self) -> str:
        promo = self.promotion.lower() if self.promotion else ""
        return f"{sq_to_alg(self.fr, self.fc)}{sq_to_alg(self.tr, self.tc)}{promo}"

    def to_dict(self) -> dict:
        return {
            "fr": self.fr,
            "fc": self.fc,
            "tr": self.tr,
            "tc": self.tc,
            "promo": self.promotion,
            "san": self.san,
        }


@dataclass
class _UndoRecord:
    move: Move
    prev_castling: Dict[str, bool]
    prev_ep: Optional[Tuple[int, int]]
    prev_halfmove: int
    prev_fullmove: int
    prev_pos_key: Tuple
    ep_captured_sq: Optional[Tuple[int, int]] = None


class ChessGame:
    """Estado completo y autoritativo de una partida de ajedrez."""

    def __init__(self, fen: str = INITIAL_FEN) -> None:
        self.board: List[List[Optional[str]]] = [[None] * 8 for _ in range(8)]
        self.turn: str = "w"
        self.castling: Dict[str, bool] = {"wK": True, "wQ": True, "bK": True, "bQ": True}
        self.ep_sq: Optional[Tuple[int, int]] = None
        self.halfmove_clock: int = 0
        self.fullmove_number: int = 1
        self.history: List[_UndoRecord] = []
        self.san_history: List[str] = []
        self.captured_by_white: List[str] = []  # piezas negras capturadas por blancas
        self.captured_by_black: List[str] = []  # piezas blancas capturadas por negras
        self.pos_counts: Dict[Tuple, int] = {}
        self.result: Optional[str] = None  # 'w', 'b', 'draw', None
        self.result_reason: str = ""
        self.last_move: Optional[Move] = None
        self.load_fen(fen)

    def reset(self) -> None:
        self.load_fen(INITIAL_FEN)

    def clone(self) -> "ChessGame":
        g = ChessGame(self.to_fen())
        g.pos_counts = dict(self.pos_counts)
        g.san_history = list(self.san_history)
        g.captured_by_white = list(self.captured_by_white)
        g.captured_by_black = list(self.captured_by_black)
        g.result = self.result
        g.result_reason = self.result_reason
        if self.last_move is not None:
            m = self.last_move
            g.last_move = Move(
                m.fr, m.fc, m.tr, m.tc, m.piece, m.captured,
                m.promotion, m.is_en_passant, m.is_castling, m.san,
            )
        return g

    def load_fen(self, fen: str) -> None:
        parts = fen.strip().split()
        rows = parts[0].split("/")
        self.board = [[None] * 8 for _ in range(8)]
        for r, row_str in enumerate(rows):
            c = 0
            for ch in row_str:
                if ch.isdigit():
                    c += int(ch)
                else:
                    color = "w" if ch.isupper() else "b"
                    kind = ch.upper()
                    self.board[r][c] = f"{color}{kind}"
                    c += 1

        self.turn = parts[1] if len(parts) > 1 else "w"
        cast_str = parts[2] if len(parts) > 2 else "-"
        self.castling = {
            "wK": "K" in cast_str,
            "wQ": "Q" in cast_str,
            "bK": "k" in cast_str,
            "bQ": "q" in cast_str,
        }
        ep_str = parts[3] if len(parts) > 3 else "-"
        self.ep_sq = None if ep_str == "-" else alg_to_sq(ep_str)
        self.halfmove_clock = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove_number = int(parts[5]) if len(parts) > 5 else 1

        self.history.clear()
        self.san_history.clear()
        self.captured_by_white.clear()
        self.captured_by_black.clear()
        self.result = None
        self.result_reason = ""
        self.last_move = None
        self.pos_counts = {}
        pk = self._position_key()
        self.pos_counts[pk] = 1
        self._recompute_captured_from_board()
        self._update_status()

    def _recompute_captured_from_board(self) -> None:
        """Reconstruye las piezas capturadas a partir del tablero actual (útil tras cargar FEN)."""
        start_counts = {"P": 8, "R": 2, "N": 2, "B": 2, "Q": 1, "K": 1}
        cur_w = {k: 0 for k in start_counts}
        cur_b = {k: 0 for k in start_counts}
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p:
                    if p[0] == "w":
                        cur_w[p[1]] = cur_w.get(p[1], 0) + 1
                    else:
                        cur_b[p[1]] = cur_b.get(p[1], 0) + 1
        order = ("Q", "R", "B", "N", "P")
        self.captured_by_white = []
        self.captured_by_black = []
        for k in order:
            miss_b = max(0, start_counts[k] - cur_b[k])
            miss_w = max(0, start_counts[k] - cur_w[k])
            self.captured_by_white.extend([f"b{k}"] * miss_b)
            self.captured_by_black.extend([f"w{k}"] * miss_w)

    def to_fen(self) -> str:
        rows = []
        for r in range(8):
            empty = 0
            s = []
            for c in range(8):
                p = self.board[r][c]
                if p is None:
                    empty += 1
                else:
                    if empty:
                        s.append(str(empty))
                        empty = 0
                    ch = p[1].upper() if p[0] == "w" else p[1].lower()
                    s.append(ch)
            if empty:
                s.append(str(empty))
            rows.append("".join(s))
        cast = ""
        if self.castling["wK"]:
            cast += "K"
        if self.castling["wQ"]:
            cast += "Q"
        if self.castling["bK"]:
            cast += "k"
        if self.castling["bQ"]:
            cast += "q"
        if not cast:
            cast = "-"
        ep = "-" if self.ep_sq is None else sq_to_alg(self.ep_sq[0], self.ep_sq[1])
        return f"{'/'.join(rows)} {self.turn} {cast} {ep} {self.halfmove_clock} {self.fullmove_number}"

    def _position_key(self) -> Tuple:
        b_tup = tuple(tuple(row) for row in self.board)
        c_tup = (self.castling["wK"], self.castling["wQ"], self.castling["bK"], self.castling["bQ"])
        return (b_tup, self.turn, c_tup, self.ep_sq)

    def find_king(self, color: str) -> Optional[Tuple[int, int]]:
        target = f"{color}K"
        for r in range(8):
            row = self.board[r]
            for c in range(8):
                if row[c] == target:
                    return (r, c)
        return None

    def is_square_attacked(self, r: int, c: int, by_color: str) -> bool:
        board = self.board
        # 1. Peones enemigos
        pawn_dir = 1 if by_color == "w" else -1
        pr = r + pawn_dir
        if 0 <= pr < 8:
            ep = f"{by_color}P"
            if c > 0 and board[pr][c - 1] == ep:
                return True
            if c < 7 and board[pr][c + 1] == ep:
                return True

        # 2. Caballos enemigos
        ek = f"{by_color}N"
        for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8 and board[nr][nc] == ek:
                return True

        # 3. Rey enemigo
        eking = f"{by_color}K"
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8 and board[nr][nc] == eking:
                    return True

        # 4. Torres / Damas (ortogonales)
        er, eq = f"{by_color}R", f"{by_color}Q"
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            while 0 <= nr < 8 and 0 <= nc < 8:
                p = board[nr][nc]
                if p is not None:
                    if p == er or p == eq:
                        return True
                    break
                nr += dr
                nc += dc

        # 5. Alfiles / Damas (diagonales)
        eb = f"{by_color}B"
        for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            nr, nc = r + dr, c + dc
            while 0 <= nr < 8 and 0 <= nc < 8:
                p = board[nr][nc]
                if p is not None:
                    if p == eb or p == eq:
                        return True
                    break
                nr += dr
                nc += dc

        return False

    def is_in_check(self, color: Optional[str] = None) -> bool:
        c = self.turn if color is None else color
        ksq = self.find_king(c)
        if ksq is None:
            return False
        return self.is_square_attacked(ksq[0], ksq[1], opp_color(c))

    def _generate_pseudo_moves(self, color: str) -> List[Move]:
        moves: List[Move] = []
        board = self.board
        enemy = opp_color(color)

        for r in range(8):
            for c in range(8):
                p = board[r][c]
                if p is None or p[0] != color:
                    continue
                kind = p[1]

                if kind == "P":
                    step = -1 if color == "w" else 1
                    start_row = 6 if color == "w" else 1
                    promo_row = 0 if color == "w" else 7
                    nr = r + step
                    if 0 <= nr < 8 and board[nr][c] is None:
                        if nr == promo_row:
                            for pr in ("Q", "R", "B", "N"):
                                moves.append(Move(r, c, nr, c, p, promotion=pr))
                        else:
                            moves.append(Move(r, c, nr, c, p))
                            nr2 = r + 2 * step
                            if r == start_row and board[nr2][c] is None:
                                moves.append(Move(r, c, nr2, c, p))
                    for dc in (-1, 1):
                        nc = c + dc
                        if 0 <= nr < 8 and 0 <= nc < 8:
                            target = board[nr][nc]
                            if target is not None and target[0] == enemy:
                                if nr == promo_row:
                                    for pr in ("Q", "R", "B", "N"):
                                        moves.append(Move(r, c, nr, nc, p, captured=target, promotion=pr))
                                else:
                                    moves.append(Move(r, c, nr, nc, p, captured=target))
                            elif self.ep_sq == (nr, nc):
                                moves.append(
                                    Move(r, c, nr, nc, p, captured=f"{enemy}P", is_en_passant=True)
                                )

                elif kind == "N":
                    for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 8 and 0 <= nc < 8:
                            target = board[nr][nc]
                            if target is None or target[0] == enemy:
                                moves.append(Move(r, c, nr, nc, p, captured=target))

                elif kind in ("B", "R", "Q"):
                    dirs = []
                    if kind in ("B", "Q"):
                        dirs.extend(((-1, -1), (-1, 1), (1, -1), (1, 1)))
                    if kind in ("R", "Q"):
                        dirs.extend(((-1, 0), (1, 0), (0, -1), (0, 1)))
                    for dr, dc in dirs:
                        nr, nc = r + dr, c + dc
                        while 0 <= nr < 8 and 0 <= nc < 8:
                            target = board[nr][nc]
                            if target is None:
                                moves.append(Move(r, c, nr, nc, p))
                            else:
                                if target[0] == enemy:
                                    moves.append(Move(r, c, nr, nc, p, captured=target))
                                break
                            nr += dr
                            nc += dc

                elif kind == "K":
                    for dr in (-1, 0, 1):
                        for dc in (-1, 0, 1):
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < 8 and 0 <= nc < 8:
                                target = board[nr][nc]
                                if target is None or target[0] == enemy:
                                    moves.append(Move(r, c, nr, nc, p, captured=target))

                    # Enroque
                    home_row = 7 if color == "w" else 0
                    if r == home_row and c == 4 and not self.is_square_attacked(home_row, 4, enemy):
                        # Corto (O-O)
                        if (
                            self.castling[f"{color}K"]
                            and board[home_row][5] is None
                            and board[home_row][6] is None
                            and board[home_row][7] == f"{color}R"
                            and not self.is_square_attacked(home_row, 5, enemy)
                            and not self.is_square_attacked(home_row, 6, enemy)
                        ):
                            moves.append(Move(home_row, 4, home_row, 6, p, is_castling="K"))
                        # Largo (O-O-O)
                        if (
                            self.castling[f"{color}Q"]
                            and board[home_row][3] is None
                            and board[home_row][2] is None
                            and board[home_row][1] is None
                            and board[home_row][0] == f"{color}R"
                            and not self.is_square_attacked(home_row, 3, enemy)
                            and not self.is_square_attacked(home_row, 2, enemy)
                        ):
                            moves.append(Move(home_row, 4, home_row, 2, p, is_castling="Q"))

        return moves

    def _apply_raw(self, move: Move) -> Optional[Tuple[int, int]]:
        """Aplica movimiento al tablero sin actualizar contadores/SAN (para pruebas de legalidad)."""
        board = self.board
        board[move.fr][move.fc] = None
        ep_cap_sq = None
        if move.is_en_passant:
            ep_cap_sq = (move.fr, move.tc)
            board[ep_cap_sq[0]][ep_cap_sq[1]] = None
        if move.promotion:
            board[move.tr][move.tc] = f"{move.piece[0]}{move.promotion}"
        else:
            board[move.tr][move.tc] = move.piece

        if move.is_castling == "K":
            board[move.fr][5] = board[move.fr][7]
            board[move.fr][7] = None
        elif move.is_castling == "Q":
            board[move.fr][3] = board[move.fr][0]
            board[move.fr][0] = None
        return ep_cap_sq

    def _revert_raw(self, move: Move, ep_cap_sq: Optional[Tuple[int, int]]) -> None:
        board = self.board
        board[move.fr][move.fc] = move.piece
        if move.is_en_passant and ep_cap_sq is not None:
            board[move.tr][move.tc] = None
            board[ep_cap_sq[0]][ep_cap_sq[1]] = move.captured
        else:
            board[move.tr][move.tc] = move.captured

        if move.is_castling == "K":
            board[move.fr][7] = board[move.fr][5]
            board[move.fr][5] = None
        elif move.is_castling == "Q":
            board[move.fr][0] = board[move.fr][3]
            board[move.fr][3] = None

    def get_legal_moves(self, color: Optional[str] = None) -> List[Move]:
        c = self.turn if color is None else color
        legal: List[Move] = []
        for mv in self._generate_pseudo_moves(c):
            ep_cap = self._apply_raw(mv)
            in_chk = self.is_in_check(c)
            self._revert_raw(mv, ep_cap)
            if not in_chk:
                legal.append(mv)
        return legal

    def get_legal_moves_from(self, r: int, c: int) -> List[Move]:
        p = self.board[r][c]
        if p is None or p[0] != self.turn:
            return []
        return [m for m in self.get_legal_moves(self.turn) if m.fr == r and m.fc == c]

    def get_movable_squares(self) -> List[Tuple[int, int]]:
        """Devuelve todas las casillas con piezas del turno actual que tienen al menos 1 jugada legal."""
        seen = []
        seen_set = set()
        for m in self.get_legal_moves(self.turn):
            sq = (m.fr, m.fc)
            if sq not in seen_set:
                seen_set.add(sq)
                seen.append(sq)
        seen.sort(key=lambda rc: (rc[0], rc[1]))
        return seen

    def find_legal_move(
        self, fr: int, fc: int, tr: int, tc: int, promotion: Optional[str] = None
    ) -> Optional[Move]:
        for m in self.get_legal_moves(self.turn):
            if m.fr == fr and m.fc == fc and m.tr == tr and m.tc == tc:
                if m.promotion is None and promotion is None:
                    return m
                if m.promotion is not None and (promotion is None or m.promotion == promotion.upper()):
                    if promotion is not None or m.promotion == "Q":
                        return m
        return None

    def is_promotion_move(self, fr: int, fc: int, tr: int, tc: int) -> bool:
        for m in self.get_legal_moves(self.turn):
            if m.fr == fr and m.fc == fc and m.tr == tr and m.tc == tc and m.promotion is not None:
                return True
        return False

    def _compute_san(self, move: Move, all_legal: List[Move]) -> str:
        if move.is_castling == "K":
            base = "O-O"
        elif move.is_castling == "Q":
            base = "O-O-O"
        else:
            kind = move.piece[1]
            dst = sq_to_alg(move.tr, move.tc)
            if kind == "P":
                if move.captured:
                    base = f"{FILES[move.fc]}x{dst}"
                else:
                    base = dst
                if move.promotion:
                    base += f"={SAN_LETTER_ES[move.promotion]}"
            else:
                letter = SAN_LETTER_ES[kind]
                others = [
                    m for m in all_legal
                    if m is not move
                    and m.piece == move.piece
                    and m.tr == move.tr
                    and m.tc == move.tc
                    and (m.fr != move.fr or m.fc != move.fc)
                ]
                disamb = ""
                if others:
                    same_file = any(m.fc == move.fc for m in others)
                    same_rank = any(m.fr == move.fr for m in others)
                    if not same_file:
                        disamb = FILES[move.fc]
                    elif not same_rank:
                        disamb = RANKS[move.fr]
                    else:
                        disamb = sq_to_alg(move.fr, move.fc)
                cap = "x" if move.captured else ""
                base = f"{letter}{disamb}{cap}{dst}"
        return base

    def make_move(self, move: Move, compute_san: bool = True) -> Move:
        """Ejecuta una jugada legal y actualiza todos los estados, SAN y condición de fin."""
        if self.result is not None:
            return move

        all_legal = self.get_legal_moves(self.turn) if compute_san else []
        san_base = self._compute_san(move, all_legal) if compute_san else ""

        rec = _UndoRecord(
            move=move,
            prev_castling=dict(self.castling),
            prev_ep=self.ep_sq,
            prev_halfmove=self.halfmove_clock,
            prev_fullmove=self.fullmove_number,
            prev_pos_key=self._position_key(),
        )

        ep_cap = self._apply_raw(move)
        rec.ep_captured_sq = ep_cap

        # Actualizar derechos de enroque
        if move.piece == "wK":
            self.castling["wK"] = False
            self.castling["wQ"] = False
        elif move.piece == "bK":
            self.castling["bK"] = False
            self.castling["bQ"] = False

        # Si se mueve o capturan torres de las esquinas
        for r, c, key in ((7, 0, "wQ"), (7, 7, "wK"), (0, 0, "bQ"), (0, 7, "bK")):
            if (move.fr == r and move.fc == c) or (move.tr == r and move.tc == c):
                self.castling[key] = False

        # Actualizar casilla al paso (en passant)
        if move.piece[1] == "P" and abs(move.tr - move.fr) == 2:
            self.ep_sq = ((move.fr + move.tr) // 2, move.fc)
        else:
            self.ep_sq = None

        # Actualizar reloj de 50 movimientos y capturas
        if move.piece[1] == "P" or move.captured is not None:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        if move.captured is not None:
            if move.piece[0] == "w":
                self.captured_by_white.append(move.captured)
                self.captured_by_white.sort(key=lambda p: -PIECE_VAL.get(p[1], 0))
            else:
                self.captured_by_black.append(move.captured)
                self.captured_by_black.sort(key=lambda p: -PIECE_VAL.get(p[1], 0))

        if self.turn == "b":
            self.fullmove_number += 1

        self.turn = opp_color(self.turn)
        self.history.append(rec)
        self.last_move = move

        pk = self._position_key()
        self.pos_counts[pk] = self.pos_counts.get(pk, 0) + 1

        self._update_status()

        if compute_san:
            if self.result in ("w", "b") and "mate" in self.result_reason.lower():
                move.san = san_base + "#"
            elif self.is_in_check(self.turn):
                move.san = san_base + "+"
            else:
                move.san = san_base
            self.san_history.append(move.san)

        return move

    def undo_move(self) -> Optional[Move]:
        if not self.history:
            return None
        pk = self._position_key()
        if pk in self.pos_counts:
            self.pos_counts[pk] = max(0, self.pos_counts[pk] - 1)
            if self.pos_counts[pk] == 0:
                del self.pos_counts[pk]

        rec = self.history.pop()
        move = rec.move
        self._revert_raw(move, rec.ep_captured_sq)
        self.castling = rec.prev_castling
        self.ep_sq = rec.prev_ep
        self.halfmove_clock = rec.prev_halfmove
        self.fullmove_number = rec.prev_fullmove
        self.turn = move.piece[0]
        if move.captured is not None:
            lst = self.captured_by_white if move.piece[0] == "w" else self.captured_by_black
            if move.captured in lst:
                lst.remove(move.captured)
        if self.san_history:
            self.san_history.pop()
        self.last_move = self.history[-1].move if self.history else None
        self.result = None
        self.result_reason = ""
        return move

    def _is_insufficient_material(self) -> bool:
        pieces: List[Tuple[str, int, int]] = []
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p is not None and p[1] != "K":
                    pieces.append((p, r, c))
        if not pieces:
            return True
        if len(pieces) == 1 and pieces[0][0][1] in ("B", "N"):
            return True
        if len(pieces) == 2:
            p1, r1, c1 = pieces[0]
            p2, r2, c2 = pieces[1]
            # Alfil vs Alfil del mismo color de casilla
            if p1[1] == "B" and p2[1] == "B" and p1[0] != p2[0]:
                if (r1 + c1) % 2 == (r2 + c2) % 2:
                    return True
        return False

    def _update_status(self) -> None:
        self.result = None
        self.result_reason = ""

        legal = self.get_legal_moves(self.turn)
        if not legal:
            if self.is_in_check(self.turn):
                winner = opp_color(self.turn)
                self.result = winner
                self.result_reason = "¡Jaque Mate!"
            else:
                self.result = "draw"
                self.result_reason = "Tablas por Rey Ahogado"
            return

        if self._is_insufficient_material():
            self.result = "draw"
            self.result_reason = "Tablas por material insuficiente"
            return

        if self.halfmove_clock >= 100:
            self.result = "draw"
            self.result_reason = "Tablas (regla de 50 jugadas)"
            return

        pk = self._position_key()
        if self.pos_counts.get(pk, 0) >= 3:
            self.result = "draw"
            self.result_reason = "Tablas por triple repetición"
            return

    def force_resign(self, losing_color: str) -> None:
        self.result = opp_color(losing_color)
        self.result_reason = "Rendición"

    def force_timeout(self, losing_color: str) -> None:
        self.result = opp_color(losing_color)
        self.result_reason = "Se acabó el tiempo"

    def force_draw(self, reason: str = "Tablas acordadas") -> None:
        self.result = "draw"
        self.result_reason = reason

    def material_diff(self) -> int:
        """Positivo = ventaja blancas, negativo = ventaja negras."""
        total = 0
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p:
                    val = PIECE_VAL.get(p[1], 0)
                    total += val if p[0] == "w" else -val
        return total
