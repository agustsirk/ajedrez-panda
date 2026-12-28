# -*- coding: utf-8 -*-
"""
Inteligencia Artificial Panda (100% Python puro, optimizada para RK3326 / R36 Ultra).
Incluye 3 niveles:
  - 0: CACHORRO (Fácil — ideal para que Iker aprenda y gane partidas)
  - 1: MAESTRO BAMBÚ (Medio — táctico y entretenido)
  - 2: GRAN MAESTRO (Difícil — Alpha-Beta + búsqueda de capturas + tablas posicionales)
También sirve para el botón de "Pista del Maestro Panda" (X).
"""

import random
import time
from typing import Optional, Tuple

from game.chess_engine import ChessGame, Move

# Valores base en centipeones
PIECE_SCORE = {
    "P": 100,
    "N": 320,
    "B": 330,
    "R": 500,
    "Q": 900,
    "K": 20000,
}

# Tablas posicionales (perspectiva de Blancas: fila 0 = fila 8, fila 7 = fila 1)
PST_P = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [50, 50, 50, 50, 50, 50, 50, 50],
    [10, 10, 20, 30, 30, 20, 10, 10],
    [5, 5, 10, 27, 27, 10, 5, 5],
    [0, 0, 0, 24, 24, 0, 0, 0],
    [5, -5, -10, 0, 0, -10, -5, 5],
    [5, 10, 10, -20, -20, 10, 10, 5],
    [0, 0, 0, 0, 0, 0, 0, 0],
]

PST_N = [
    [-50, -40, -30, -30, -30, -30, -40, -50],
    [-40, -20, 0, 0, 0, 0, -20, -40],
    [-30, 0, 12, 16, 16, 12, 0, -30],
    [-30, 5, 16, 22, 22, 16, 5, -30],
    [-30, 0, 16, 22, 22, 16, 0, -30],
    [-30, 5, 12, 16, 16, 12, 5, -30],
    [-40, -20, 0, 5, 5, 0, -20, -40],
    [-50, -40, -30, -30, -30, -30, -40, -50],
]

PST_B = [
    [-20, -10, -10, -10, -10, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 8, 12, 12, 8, 0, -10],
    [-10, 6, 8, 14, 14, 8, 6, -10],
    [-10, 0, 12, 14, 14, 12, 0, -10],
    [-10, 10, 10, 10, 10, 10, 10, -10],
    [-10, 6, 0, 0, 0, 0, 6, -10],
    [-20, -10, -10, -10, -10, -10, -10, -20],
]

PST_R = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [6, 12, 12, 12, 12, 12, 12, 6],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [0, 0, 4, 8, 8, 4, 0, 0],
]

PST_Q = [
    [-20, -10, -10, -5, -5, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 5, 5, 5, 5, 0, -10],
    [-5, 0, 5, 5, 5, 5, 0, -5],
    [0, 0, 5, 5, 5, 5, 0, -5],
    [-10, 5, 5, 5, 5, 5, 0, -10],
    [-10, 0, 5, 0, 0, 0, 0, -10],
    [-20, -10, -10, -5, -5, -10, -10, -20],
]

PST_K = [
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-20, -30, -30, -40, -40, -30, -30, -20],
    [-10, -20, -20, -20, -20, -20, -20, -10],
    [20, 20, 0, 0, 0, 0, 20, 20],
    [20, 30, 10, 0, 0, 10, 30, 20],
]

PST = {"P": PST_P, "N": PST_N, "B": PST_B, "R": PST_R, "Q": PST_Q, "K": PST_K}


def evaluate_board(game: ChessGame) -> int:
    """Evalúa el tablero desde el punto de vista de las Blancas (+ bueno para Blancas)."""
    if game.result == "w":
        return 100000
    if game.result == "b":
        return -100000
    if game.result == "draw":
        return 0

    score = 0
    board = game.board
    for r in range(8):
        row = board[r]
        for c in range(8):
            p = row[c]
            if p is None:
                continue
            color = p[0]
            kind = p[1]
            val = PIECE_SCORE[kind]
            if color == "w":
                score += val + PST[kind][r][c]
            else:
                score -= val + PST[kind][7 - r][c]
    return score


def _move_order_score(mv: Move) -> int:
    s = 0
    if mv.captured:
        s += 10 * PIECE_SCORE.get(mv.captured[1], 0) - PIECE_SCORE.get(mv.piece[1], 0)
    if mv.promotion:
        s += PIECE_SCORE.get(mv.promotion, 0)
    if mv.is_castling:
        s += 60
    return s


class PandaAI:
    """Motor de búsqueda Alpha-Beta acotado en tiempo para no congelar la R36 Ultra."""

    def __init__(self) -> None:
        self._deadline = 0.0
        self._timed_out = False

    def choose_move(
        self,
        game: ChessGame,
        level: int = 1,
        time_budget: float = 0.85,
        legal_filter=None,
    ) -> Optional[Move]:
        """Devuelve la mejor jugada según el nivel (0=Cachorro, 1=Maestro Bambú, 2=Gran Maestro)."""
        work = game.clone()
        legal = work.get_legal_moves(work.turn)
        if legal_filter is not None:
            legal = legal_filter(work, legal)
        if not legal:
            return None
        if len(legal) == 1:
            return game.find_legal_move(legal[0].fr, legal[0].fc, legal[0].tr, legal[0].tc, legal[0].promotion)

        maximizing = work.turn == "w"
        self._deadline = time.monotonic() + max(0.15, time_budget)
        self._timed_out = False

        # Nivel 0 (Cachorro): busca 1 jugada adelante y agrega variedad amigable para niños
        if level <= 0:
            scored = []
            for mv in legal:
                work.make_move(mv, compute_san=False)
                sc = evaluate_board(work)
                work.undo_move()
                noise = random.randint(-95, 95)
                scored.append((sc + noise if maximizing else -(sc + noise), mv))
            scored.sort(key=lambda x: x[0], reverse=True)
            top_k = min(3, len(scored))
            # 65% elige la mejor entre el top 3, 35% una divertida del top 3
            return scored[0][1] if random.random() < 0.65 else random.choice(scored[:top_k])[1]

        target_depth = 2 if level == 1 else 3
        legal.sort(key=_move_order_score, reverse=True)

        best_move = legal[0]
        # Iterative deepening para respetar el tiempo límite en CPU ARM
        for depth in range(1, target_depth + 1):
            cur_best = None
            best_val = -10**9 if maximizing else 10**9
            alpha = -10**9
            beta = 10**9
            for mv in legal:
                work.make_move(mv, compute_san=False)
                val = self._alphabeta(work, depth - 1, alpha, beta, not maximizing, level >= 2)
                work.undo_move()
                if self._timed_out:
                    break
                if maximizing:
                    if val > best_val or (val == best_val and abs(val) < 50000 and random.random() < 0.25):
                        best_val = val
                        cur_best = mv
                    if val > alpha:
                        alpha = val
                else:
                    if val < best_val or (val == best_val and abs(val) < 50000 and random.random() < 0.25):
                        best_val = val
                        cur_best = mv
                    if val < beta:
                        beta = val
            if not self._timed_out and cur_best is not None:
                best_move = cur_best
                # Colocar la mejor jugada primero para la siguiente iteración
                legal.remove(best_move)
                legal.insert(0, best_move)
            if self._timed_out:
                break

        # Reconstruir objeto Move equivalente sobre el juego original
        return game.find_legal_move(best_move.fr, best_move.fc, best_move.tr, best_move.tc, best_move.promotion)

    def _alphabeta(
        self,
        game: ChessGame,
        depth: int,
        alpha: int,
        beta: int,
        maximizing: bool,
        use_quiesce: bool,
    ) -> int:
        if time.monotonic() >= self._deadline:
            self._timed_out = True
            return evaluate_board(game)

        if game.result is not None:
            sc = evaluate_board(game)
            # Preferir jaque mate más rápido
            if sc > 50000:
                return sc + depth * 100
            if sc < -50000:
                return sc - depth * 100
            return sc

        if depth == 0:
            if use_quiesce:
                return self._quiesce(game, alpha, beta, maximizing, 2)
            return evaluate_board(game)

        legal = game.get_legal_moves(game.turn)
        legal.sort(key=_move_order_score, reverse=True)

        if maximizing:
            value = -10**9
            for mv in legal:
                game.make_move(mv, compute_san=False)
                v = self._alphabeta(game, depth - 1, alpha, beta, False, use_quiesce)
                game.undo_move()
                if v > value:
                    value = v
                if value > alpha:
                    alpha = value
                if alpha >= beta or self._timed_out:
                    break
            return value
        else:
            value = 10**9
            for mv in legal:
                game.make_move(mv, compute_san=False)
                v = self._alphabeta(game, depth - 1, alpha, beta, True, use_quiesce)
                game.undo_move()
                if v < value:
                    value = v
                if value < beta:
                    beta = value
                if alpha >= beta or self._timed_out:
                    break
            return value

    def _quiesce(
        self, game: ChessGame, alpha: int, beta: int, maximizing: bool, qdepth: int
    ) -> int:
        stand_pat = evaluate_board(game)
        if qdepth <= 0 or game.result is not None or time.monotonic() >= self._deadline:
            return stand_pat

        if maximizing:
            if stand_pat >= beta:
                return beta
            if stand_pat > alpha:
                alpha = stand_pat
            captures = [m for m in game.get_legal_moves(game.turn) if m.captured or m.promotion]
            captures.sort(key=_move_order_score, reverse=True)
            for mv in captures[:8]:
                game.make_move(mv, compute_san=False)
                score = self._quiesce(game, alpha, beta, False, qdepth - 1)
                game.undo_move()
                if score >= beta:
                    return beta
                if score > alpha:
                    alpha = score
            return alpha
        else:
            if stand_pat <= alpha:
                return alpha
            if stand_pat < beta:
                beta = stand_pat
            captures = [m for m in game.get_legal_moves(game.turn) if m.captured or m.promotion]
            captures.sort(key=_move_order_score, reverse=True)
            for mv in captures[:8]:
                game.make_move(mv, compute_san=False)
                score = self._quiesce(game, alpha, beta, True, qdepth - 1)
                game.undo_move()
                if score <= alpha:
                    return alpha
                if score < beta:
                    beta = score
            return beta


def get_hint_move(game: ChessGame) -> Optional[Tuple[int, int, int, int]]:
    """Devuelve una jugada sugerida (fr, fc, tr, tc) para el botón Pista (X)."""
    ai = PandaAI()
    mv = ai.choose_move(game, level=2, time_budget=0.45)
    if mv is None:
        return None
    return (mv.fr, mv.fc, mv.tr, mv.tc)
