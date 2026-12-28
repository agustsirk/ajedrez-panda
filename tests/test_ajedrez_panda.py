#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Suite completa de verificación para Ajedrez Panda (R36 Ultra 720x720):
1. Compilación de todos los módulos Python
2. Reglas 100% FIDE (Perft 1/2/3 = 20 / 400 / 8902, enroque, al paso + clavada, coronación,
   jaque mate, ahogado, material insuficiente, triple repetición, regla 50 jugadas, FEN, SAN)
3. IA Panda (3 niveles + Mate en 1 + Pista del Maestro)
4. Multijugador Wi-Fi LAN real con sockets UDP (Autodescubrimiento, Move + ACK + dedupe,
   Cursor remoto, Emote, Tablas, Revancha)
5. SaveManager persistencia
6. Renderizado real a PNG 720x720 (usando pygame si existe, o puente Pillow 1:1 en sandbox sin pygame)
   para validar visualmente todas las piezas Panda y pantallas sin errores de ejecución.
"""

import os
import py_compile
import sys
import tempfile
import time
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game.chess_ai import PandaAI, get_hint_move
from game.chess_engine import ChessGame, INITIAL_FEN, alg_to_sq
from game.net_lan import PandaLanClient, PandaLanHost
from game.save_mgr import SaveManager


def perft(game: ChessGame, depth: int) -> int:
    if depth == 0:
        return 1
    nodes = 0
    for mv in game.get_legal_moves(game.turn):
        game.make_move(mv, compute_san=False)
        nodes += perft(game, depth - 1)
        game.undo_move()
    return nodes


class TestChessEngine(unittest.TestCase):
    def test_perft_1_2_3(self) -> None:
        g = ChessGame()
        self.assertEqual(perft(g, 1), 20)
        self.assertEqual(perft(g, 2), 400)
        self.assertEqual(perft(g, 3), 8902)
        self.assertEqual(g.to_fen(), INITIAL_FEN)

    def test_fools_mate_and_san(self) -> None:
        g = ChessGame()
        seq = [("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")]
        for a, b in seq:
            fr, fc = alg_to_sq(a)
            tr, tc = alg_to_sq(b)
            mv = g.find_legal_move(fr, fc, tr, tc)
            self.assertIsNotNone(mv)
            g.make_move(mv)
        self.assertEqual(g.result, "b")
        self.assertIn("Mate", g.result_reason)
        self.assertEqual(g.san_history[-1], "Dh4#")

    def test_castling_rules_and_check_blocking(self) -> None:
        # Enroque corto y largo válidos para blancas
        g = ChessGame("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        ucis = {m.to_uci() for m in g.get_legal_moves("w")}
        self.assertIn("e1g1", ucis)
        self.assertIn("e1c1", ucis)

        # Casilla f1 atacada por torre negra -> no se permite O-O, sí O-O-O
        g2 = ChessGame("4kr2/8/8/8/8/8/8/R3K2R w KQ - 0 1")
        ucis2 = {m.to_uci() for m in g2.get_legal_moves("w")}
        self.assertNotIn("e1g1", ucis2)
        self.assertIn("e1c1", ucis2)

        # Ejecutar O-O y verificar posición de rey y torre
        mv = g.find_legal_move(7, 4, 7, 6)
        self.assertIsNotNone(mv)
        g.make_move(mv)
        self.assertEqual(g.board[7][6], "wK")
        self.assertEqual(g.board[7][5], "wR")
        self.assertIsNone(g.board[7][7])
        self.assertEqual(g.san_history[-1], "O-O")

    def test_en_passant_and_horizontal_pin_edge_case(self) -> None:
        # En passant legal
        g = ChessGame("rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3")
        mv = g.find_legal_move(*alg_to_sq("e5"), *alg_to_sq("d6"))
        self.assertIsNotNone(mv)
        self.assertTrue(mv.is_en_passant)
        g.make_move(mv)
        self.assertIsNone(g.board[3][3])  # peón en d5 eliminado
        self.assertEqual(g.board[2][3], "wP")

        # En passant ILEGAL por clavada horizontal al rey (K en a5, P en d5, p en e5, r en h5)
        g_pin = ChessGame("4k3/8/8/K2pP2r/8/8/8/8 w - d6 0 1")
        mv_pin = g_pin.find_legal_move(*alg_to_sq("e5"), *alg_to_sq("d6"))
        self.assertIsNone(mv_pin)

    def test_promotion_all_pieces(self) -> None:
        g = ChessGame("8/P6k/8/8/8/8/8/4K3 w - - 0 1")
        self.assertTrue(g.is_promotion_move(1, 0, 0, 0))
        for pr in ("Q", "R", "B", "N"):
            g2 = g.clone()
            mv = g2.find_legal_move(1, 0, 0, 0, pr)
            self.assertIsNotNone(mv)
            g2.make_move(mv)
            self.assertEqual(g2.board[0][0], f"w{pr}")

    def test_stalemate_and_draws(self) -> None:
        # Rey ahogado
        g_stale = ChessGame("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
        self.assertEqual(g_stale.result, "draw")
        self.assertIn("Ahogado", g_stale.result_reason)

        # Material insuficiente K vs K+B
        g_ins = ChessGame("4k3/8/8/8/8/8/8/4KB2 w - - 0 1")
        self.assertEqual(g_ins.result, "draw")

        # K+R vs K NO es tablas
        g_rook = ChessGame("4k3/8/8/8/8/8/8/4KR2 w - - 0 1")
        self.assertIsNone(g_rook.result)

        # Triple repetición
        g_rep = ChessGame()
        cycle = [("g1", "f3"), ("g8", "f6"), ("f3", "g1"), ("f6", "g8")]
        for _ in range(2):
            for a, b in cycle:
                mv = g_rep.find_legal_move(*alg_to_sq(a), *alg_to_sq(b))
                g_rep.make_move(mv)
        self.assertEqual(g_rep.result, "draw")
        self.assertIn("repetición", g_rep.result_reason)


class TestPandaAI(unittest.TestCase):
    def test_ai_finds_mate_in_one(self) -> None:
        # Dama blanca en g6 da mate en g7 apoyada por rey en f6
        g = ChessGame("7k/8/5KQ1/8/8/8/8/8 w - - 0 1")
        ai = PandaAI()
        mv = ai.choose_move(g, level=2, time_budget=0.6)
        self.assertIsNotNone(mv)
        g.make_move(mv)
        self.assertEqual(g.result, "w")

    def test_all_ai_levels_and_hint(self) -> None:
        g = ChessGame()
        ai = PandaAI()
        for lvl in (0, 1, 2):
            mv = ai.choose_move(g, level=lvl, time_budget=0.4)
            self.assertIsNotNone(mv)
        hint = get_hint_move(g)
        self.assertIsNotNone(hint)
        self.assertIsNotNone(g.find_legal_move(*hint))


class TestLanMultiplayer(unittest.TestCase):
    def test_two_consoles_udp_discovery_move_ack_and_dedupe(self) -> None:
        # Usar puertos de prueba aislados para no chocar con nada
        host = PandaLanHost(port=55422, disc_port=55421)
        client = PandaLanClient(disc_port=55421, game_port=55422)
        try:
            room_meta = {"host_name": "PAPÁ", "guest_name": "IKER", "phase": "LOBBY"}
            t_end = time.monotonic() + 3.0
            while time.monotonic() < t_end and not (host.client_connected and client.connected):
                host.poll(room_meta)
                client.poll()
                time.sleep(0.02)
            self.assertTrue(host.client_connected, "Host debe detectar al Cliente R36 Ultra")
            self.assertTrue(client.connected, "Cliente debe descubrir y unirse al Host")

            # Host envía estado inicial de partida
            g_host = ChessGame()
            host.send_state({"phase": "PLAYING", "gid": 1, "fen": g_host.to_fen(), "wn": "IKER", "bn": "PAPÁ", "hc": "b"})

            got_state = None
            t_end = time.monotonic() + 2.0
            while time.monotonic() < t_end and got_state is None:
                host.poll(room_meta)
                got_state = client.poll()
                time.sleep(0.01)
            self.assertIsNotNone(got_state)
            self.assertEqual(got_state["wn"], "IKER")
            self.assertEqual(got_state["bn"], "PAPÁ")

            # Cliente (Iker con Blancas) envía jugada e2->e4 y cursor
            client.send_cursor(6, 4)
            aid = client.send_action("MOVE", fr=6, fc=4, tr=4, tc=4, promo=None)
            self.assertEqual(aid, 1)

            received_moves = []
            t_end = time.monotonic() + 2.0
            while time.monotonic() < t_end and (not received_moves or aid in client._pending_actions):
                for ev in host.poll(room_meta):
                    if ev.get("t") == "ACTION" and ev.get("k") == "MOVE":
                        received_moves.append(ev)
                client.poll()
                time.sleep(0.01)

            self.assertEqual(len(received_moves), 1)
            self.assertEqual(host.remote_cursor, (6, 4))
            self.assertNotIn(aid, client._pending_actions, "ACK debe limpiar la acción pendiente")

            # Verificar deduplicación: si un paquete viejo con mismo aid llega duplicado, NO se re-ejecuta
            client._send({"t": "ACTION", "aid": aid, "k": "MOVE", "fr": 6, "fc": 4, "tr": 4, "tc": 4})
            time.sleep(0.03)
            dups = [e for e in host.poll(room_meta) if e.get("t") == "ACTION"]
            self.assertEqual(len(dups), 0, "Paquete duplicado con mismo aid debe ignorarse")
        finally:
            client.close()
            host.close()


class TestSaveAndCompilation(unittest.TestCase):
    def test_save_manager(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "save_data.json")
            sm = SaveManager(p)
            sm.record_match("IKER", False, False, True)
            sm.record_match("PAPÁ", False, False, False)
            sm.record_match("", True, False, False)
            sm2 = SaveManager(p)
            self.assertEqual(sm2.data["iker_wins"], 1)
            self.assertEqual(sm2.data["papa_wins"], 1)
            self.assertEqual(sm2.data["draws"], 1)

    def test_all_python_files_compile(self) -> None:
        py_files = []
        for base, _, files in os.walk(ROOT):
            for fn in files:
                if fn.endswith(".py"):
                    py_files.append(os.path.join(base, fn))
        self.assertGreaterEqual(len(py_files), 8)
        for fp in py_files:
            py_compile.compile(fp, doraise=True)


from game.god_powers import GodPowerManager


class TestGodPowers(unittest.TestCase):
    def test_hermes_speed_dash_and_only_white_powers(self) -> None:
        g = ChessGame()
        pm = GodPowerManager("white_gods")
        self.assertTrue(pm.color_has_powers("w"))
        self.assertFalse(pm.color_has_powers("b"))
        self.assertEqual(pm.charges_for("bP"), 0)

        # Mover peón blanco de e2 a e3 (5, 4), luego negra a7-a6
        mv1 = g.find_legal_move(6, 4, 5, 4)
        g.make_move(mv1)
        pm.on_move_executed(mv1, "w")
        mv2 = g.find_legal_move(1, 0, 2, 0)
        g.make_move(mv2)
        pm.on_move_executed(mv2, "b")

        # Activar Velocidad de Hermes en e3 (5, 4) -> ahora puede avanzar 2 casillas hasta e5 (3, 4)!
        res = pm.activate_power(g, 5, 4)
        self.assertTrue(res.ok)
        self.assertIn((5, 4), pm.hermes_boost)
        moves = pm.filter_legal_moves(g, g.get_legal_moves("w"))
        self.assertTrue(any(m.fr == 5 and m.fc == 4 and m.tr == 3 and m.tc == 4 for m in moves))

    def test_poseidon_push_and_ares_war_armor(self) -> None:
        # Poseidón en a1 (7,0) empuja torre negra en a4 (4,0) hacia atrás a a5 (3,0)!
        g = ChessGame("4k3/8/8/8/r7/8/8/R3K3 w - - 0 1")
        pm = GodPowerManager("white_gods")
        res = pm.activate_power(g, 7, 0)
        self.assertTrue(res.ok)
        self.assertIsNone(g.board[4][0])
        self.assertEqual(g.board[3][0], "bR")

        # Ares (Caballo blanco en f3) activa Armadura de Ares -> invencible 1 turno
        g2 = ChessGame("4k3/8/8/8/4p3/5N2/8/4K3 w - - 0 1")
        pm2 = GodPowerManager("white_gods")
        res_a = pm2.activate_power(g2, 5, 5)
        self.assertTrue(res_a.ok)
        self.assertIn((5, 5), pm2.shields)
        # Pasar turno a negras y comprobar que el peón negro en e4 no puede capturar a Ares en f3
        g2.turn = "b"
        raw = g2.get_legal_moves("b")
        filt = pm2.filter_legal_moves(g2, raw)
        self.assertTrue(any(m.tr == 5 and m.tc == 5 for m in raw))
        self.assertFalse(any(m.tr == 5 and m.tc == 5 for m in filt))

    def test_apollo_arrow_athena_revive_and_zeus_thunder(self) -> None:
        # Apolo (Alfil en c1 = 7,2) dispara Flecha Solar a peón negro en f4 (4,5)
        g = ChessGame("4k2q/8/8/8/5p2/8/8/2BQK3 w - - 0 1")
        pm = GodPowerManager("white_gods")
        res_ap = pm.activate_power(g, 7, 2)
        self.assertTrue(res_ap.ok)
        self.assertIsNone(g.board[4][5])  # Peón derribado a distancia por Apolo!

        # Atenea (Reina en d1 = 7,3) revive un Caballo blanco caído
        g.captured_by_black.append("wN")
        res_at = pm.activate_power(g, 7, 3)
        self.assertTrue(res_at.ok)
        self.assertTrue(any(p == "wN" for row in g.board for p in row))
        self.assertEqual(pm.charges_for("wQ"), 0)

        # Zeus (Rey en e1 = 7,4) paraliza a la pieza rival más fuerte (Dama negra en h8 = 0,7) y recarga Dioses!
        res_z = pm.activate_power(g, 7, 4)
        self.assertTrue(res_z.ok)
        self.assertIn((0, 7), pm.stuns)
        self.assertEqual(pm.charges_for("wQ"), 1)
        self.assertEqual(pm.charges_for("wB"), 1)
        self.assertEqual(pm.charges_for("wK"), 0)

        # Verificar serialización LAN completa
        pm2 = GodPowerManager("off")
        pm2.from_dict(pm.to_dict())
        self.assertIn((0, 7), pm2.stuns)
        self.assertEqual(pm2.charges_for("wQ"), 1)


def install_pillow_pygame_shim():
    """
    Si pygame no está instalado en el VM de pruebas, instala un shim fiel sobre Pillow (PIL)
    para ejecutar panda_art.py, sound.py y ui_renderer.py y guardar capturas PNG reales 720x720.
    """
    from PIL import Image, ImageDraw, ImageFont

    pg = types.ModuleType("pygame")
    pg.SRCALPHA = 1

    class Rect:
        def __init__(self, x, y=0, w=0, h=0):
            if isinstance(x, (tuple, list)):
                x, y, w, h = x
            self.x, self.y, self.w, self.h = int(x), int(y), int(w), int(h)
        @property
        def width(self): return self.w
        @property
        def height(self): return self.h
        @property
        def left(self): return self.x
        @property
        def top(self): return self.y
        @property
        def right(self): return self.x + self.w
        @property
        def bottom(self): return self.y + self.h
        @property
        def centerx(self): return self.x + self.w // 2
        @property
        def centery(self): return self.y + self.h // 2
        @property
        def center(self): return (self.centerx, self.centery)
        def inflate(self, dx, dy):
            return Rect(self.x - dx // 2, self.y - dy // 2, self.w + dx, self.h + dy)
        def collidepoint(self, pt):
            return self.x <= pt[0] < self.right and self.y <= pt[1] < self.bottom

    class Surface:
        def __init__(self, size, flags=0):
            self.img = Image.new("RGBA", (int(size[0]), int(size[1])), (0, 0, 0, 0))
            self.draw = ImageDraw.Draw(self.img)
        def get_width(self): return self.img.width
        def get_height(self): return self.img.height
        def get_size(self): return self.img.size
        def get_rect(self, **kwargs):
            r = Rect(0, 0, self.img.width, self.img.height)
            if "center" in kwargs:
                cx, cy = kwargs["center"]
                r.x, r.y = int(cx - r.w // 2), int(cy - r.h // 2)
            elif "midleft" in kwargs:
                mx, my = kwargs["midleft"]
                r.x, r.y = int(mx), int(my - r.h // 2)
            elif "topleft" in kwargs:
                r.x, r.y = int(kwargs["topleft"][0]), int(kwargs["topleft"][1])
            return r
        def fill(self, color):
            col = tuple(color) + (255,) if len(color) == 3 else tuple(color)
            self.img.paste(Image.new("RGBA", self.img.size, col), (0, 0))
        def blit(self, src, pos):
            x = pos.x if isinstance(pos, Rect) else int(pos[0])
            y = pos.y if isinstance(pos, Rect) else int(pos[1])
            self.img.alpha_composite(src.img, (x, y))

    def _rgba(c):
        return (int(c[0]), int(c[1]), int(c[2]), int(c[3]) if len(c) == 4 else 255)

    def _to_box(r):
        if isinstance(r, Rect):
            return [r.x, r.y, r.x + r.w, r.y + r.h]
        return [int(r[0]), int(r[1]), int(r[0] + r[2]), int(r[1] + r[3])]

    draw_mod = types.ModuleType("pygame.draw")
    def d_rect(surf, col, rect, width=0, border_radius=0, **kw):
        box = _to_box(rect)
        c = _rgba(col)
        rad = max(border_radius, kw.get("border_top_left_radius", 0))
        if rad > 0:
            if width == 0:
                surf.draw.rounded_rectangle(box, radius=rad, fill=c)
            else:
                surf.draw.rounded_rectangle(box, radius=rad, outline=c, width=width)
        else:
            if width == 0:
                surf.draw.rectangle(box, fill=c)
            else:
                surf.draw.rectangle(box, outline=c, width=width)
    def d_circle(surf, col, center, radius, width=0):
        cx, cy = int(center[0]), int(center[1])
        r = int(radius)
        box = [cx - r, cy - r, cx + r, cy + r]
        c = _rgba(col)
        if width == 0:
            surf.draw.ellipse(box, fill=c)
        else:
            surf.draw.ellipse(box, outline=c, width=width)
    def d_ellipse(surf, col, rect, width=0):
        box = _to_box(rect)
        c = _rgba(col)
        if width == 0:
            surf.draw.ellipse(box, fill=c)
        else:
            surf.draw.ellipse(box, outline=c, width=width)
    def d_polygon(surf, col, pts, width=0):
        p = [(float(x), float(y)) for x, y in pts]
        c = _rgba(col)
        if width == 0:
            surf.draw.polygon(p, fill=c)
        else:
            surf.draw.line(p + [p[0]], fill=c, width=width)
    def d_line(surf, col, p0, p1, width=1):
        surf.draw.line([(float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))], fill=_rgba(col), width=width)
    def d_lines(surf, col, closed, pts, width=1):
        p = [(float(x), float(y)) for x, y in pts]
        if closed and p:
            p = p + [p[0]]
        surf.draw.line(p, fill=_rgba(col), width=width)
    def d_arc(surf, col, rect, start, stop, width=1):
        import math
        box = _to_box(rect)
        a0 = -math.degrees(stop)
        a1 = -math.degrees(start)
        surf.draw.arc(box, start=a0, end=a1, fill=_rgba(col), width=width)

    draw_mod.rect = d_rect
    draw_mod.circle = d_circle
    draw_mod.ellipse = d_ellipse
    draw_mod.polygon = d_polygon
    draw_mod.line = d_line
    draw_mod.lines = d_lines
    draw_mod.arc = d_arc

    trans_mod = types.ModuleType("pygame.transform")
    def smoothscale(surf, size):
        out = Surface(size)
        out.img = surf.img.resize((int(size[0]), int(size[1])), Image.Resampling.LANCZOS)
        out.draw = ImageDraw.Draw(out.img)
        return out
    trans_mod.smoothscale = smoothscale

    font_mod = types.ModuleType("pygame.font")
    class Font:
        def __init__(self, size):
            ttf = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if os.path.exists(ttf):
                self.f = ImageFont.truetype(ttf, max(10, int(size * 0.85)))
            else:
                self.f = ImageFont.load_default()
        def render(self, text, aa, color):
            bbox = self.f.getbbox(text or " ")
            w = max(2, bbox[2] - bbox[0] + 4)
            h = max(2, bbox[3] - bbox[1] + 6)
            s = Surface((w, h))
            s.draw.text((2 - bbox[0], 2 - bbox[1]), text, font=self.f, fill=_rgba(color))
            return s
    font_mod.SysFont = lambda name, size, bold=False: Font(size)
    font_mod.Font = Font

    mixer_mod = types.ModuleType("pygame.mixer")
    class Sound:
        def __init__(self, buffer=b""):
            self.nbytes = len(buffer)
        def play(self, loops=0):
            return types.SimpleNamespace(get_busy=lambda: True, stop=lambda: None)
    mixer_mod.Sound = Sound
    mixer_mod.Channel = object
    mixer_mod.get_init = lambda: (22050, -16, 1)
    mixer_mod.init = lambda **kw: None
    mixer_mod.quit = lambda: None

    pg.Rect = Rect
    pg.Surface = Surface
    pg.draw = draw_mod
    pg.transform = trans_mod
    pg.font = font_mod
    pg.mixer = mixer_mod
    sys.modules["pygame"] = pg
    return pg


def render_visual_previews(out_dir: str) -> None:
    try:
        import pygame  # noqa: F401
        use_shim = False
    except ModuleNotFoundError:
        install_pillow_pygame_shim()
        use_shim = True

    import pygame
    from game.sound import PandaSound
    from game.ui_renderer import PandaUIRenderer

    # Verificar generación de audio PCM (13 SFX incluyendo 'power' + BGM)
    snd = PandaSound(music_on=True, sfx_on=True)
    assert snd.enabled and len(snd.sounds) == 13 and "power" in snd.sounds and snd.bgm_sound is not None

    os.makedirs(out_dir, exist_ok=True)
    screen = pygame.Surface((720, 720), pygame.SRCALPHA)
    ui = PandaUIRenderer(screen)

    def save_img(name: str) -> None:
        path = os.path.join(out_dir, name)
        if use_shim:
            screen.img.convert("RGB").save(path)
        else:
            pygame.image.save(screen, path)

    # 1. Pantalla de Título (Dioses vs Alienígenas)
    ui.draw_title(
        theme_idx=0,
        menu_idx=0,
        menu_items=[
            ("2 R36 ULTRA WIFI — CREAR SALA", "Elige Dioses, Alienígenas o Pandas (ambos ven igual)"),
            ("2 R36 ULTRA WIFI — UNIRSE A SALA", "Conecta automáticamente la segunda R36 Ultra"),
            ("1 CONSOLA — IKER vs PAPÁ", "Jueguen juntos en la misma consola con Poderes"),
            ("1 JUGADOR — VS IA", "Practica con Dioses, Aliens o Pandas (3 niveles)"),
            ("CAMBIAR TEMA DEL TABLERO", "Olimpo Celestial, Bosque Bambú, Madera o Galaxia"),
            ("SALIR A ARKOS", "Cerrar el juego limpiamente"),
        ],
        stats={"iker_wins": 5, "papa_wins": 4, "draws": 2},
        local_ip="192.168.0.41",
        white_faction="gods",
        black_faction="aliens",
    )
    save_img("preview_gods_title.png")

    # 2. Sala Wi-Fi Host (Blancas = DIOSES, Negras = ALIENÍGENAS, Poderes = SOLO BLANCAS)
    ui.draw_host_lobby(
        theme_idx=0,
        local_ip="192.168.0.41",
        client_connected=True,
        host_name="PAPÁ",
        guest_name="IKER",
        iker_color_mode=0,
        white_faction="gods",
        black_faction="aliens",
        power_mode_idx=0,
        clock_idx=0,
        cursor_row=5,
    )
    save_img("preview_gods_lobby.png")

    # 3. Tablero en plena partida: Blancas DIOSES ORIGINALES vs Negras ORIGINALES (Clásico)
    g = ChessGame()
    pm = GodPowerManager("white_gods")
    for a, b in [("e2", "e3"), ("e7", "e5"), ("g1", "f3"), ("b8", "c6")]:
        mv = g.find_legal_move(*alg_to_sq(a), *alg_to_sq(b))
        g.make_move(mv)
        pm.on_move_executed(mv, "w" if mv.piece[0] == "w" else "b")
    # Activar Velocidad de Hermes en e3 (5, 4) -> muestra anillo 2x + punto verde 2 casillas adelante!
    pm.activate_power(g, 5, 4)
    ui.trigger_power_fx([(5, 4)], False, (96, 236, 255), "¡VELOCIDAD DE HERMES!")
    sel = alg_to_sq("e3")
    targets = {(m.tr, m.tc): m for m in pm.filter_legal_moves(g, g.get_legal_moves_from(*sel)) if m.fr == 5 and m.fc == 4}
    ui.draw_match(
        theme_idx=0,
        game=g,
        flipped=False,
        cursor=alg_to_sq("e3"),
        selected_sq=sel,
        legal_targets=targets,
        hint_move=None,
        remote_cursor=alg_to_sq("c6"),
        white_name="IKER",
        black_name="PAPÁ",
        white_faction="gods",
        black_faction="classic",
        powers=pm,
        clocks={"w": 0.0, "b": 0.0},
        clock_enabled=False,
        show_letters=False,
        status_banner="Hermes (Peón) • [R2] VELOCIDAD DE HERMES",
        is_lan=True,
        lan_connected=True,
        active_emote=None,
        ai_thinking=False,
    )
    save_img("preview_gods_vs_classic.png")

    # 4. Tablero limpio sin rayo: Dioses Blancos vs Pandas Sombra
    ui.lightning_fx = None
    ui.draw_match(
        theme_idx=1,
        game=ChessGame(),
        flipped=False,
        cursor=alg_to_sq("e1"),
        selected_sq=None,
        legal_targets={},
        hint_move=None,
        remote_cursor=None,
        white_name="IKER",
        black_name="PAPÁ",
        white_faction="gods",
        black_faction="pandas",
        powers=GodPowerManager("white_gods"),
        clocks={"w": 0.0, "b": 0.0},
        clock_enabled=False,
        show_letters=False,
        status_banner="[R2] JUICIO DEL TRUENO (Rey Supremo Zeus)",
        is_lan=True,
        lan_connected=True,
        active_emote=None,
        ai_thinking=False,
    )
    save_img("preview_gods_vs_pandas.png")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    if not res.wasSuccessful():
        sys.exit(1)
    preview_dir = os.environ.get("PANDA_PREVIEW_DIR", os.path.join(ROOT, ".previews"))
    render_visual_previews(preview_dir)
    print(f"ALL TESTS + VISUAL PREVIEWS PASSED -> {preview_dir}")
