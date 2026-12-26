# -*- coding: utf-8 -*-
"""
Configuración general de Ajedrez Panda para R36 Ultra (720x720, 60 FPS).
"""

SCREEN_W = 720
SCREEN_H = 720
FPS = 60

# Geometría exacta del tablero en 720x720:
# 8 casillas * 72 px = 576 px exactos -> centrado horizontalmente con marcos de bambú de 72 px.
SQ_SIZE = 72
BOARD_PX = SQ_SIZE * 8  # 576
BOARD_X = (SCREEN_W - BOARD_PX) // 2  # 72
BOARD_Y = 72  # 72 px barra superior, 576 tablero, 72 px barra inferior = 720 exactos!

# Red Wi-Fi LAN (puertos dedicados para Ajedrez Panda, sin colisión con otros juegos)
DISCOVERY_PORT = 54421
GAME_PORT = 54422
PROTO_MAGIC = "PANDA_CHESS_V1"

# Nombres predefinidos para la familia
PRESET_NAMES = ["IKER", "PAPÁ", "PANDA 1", "PANDA 2"]

# Opciones de reloj en segundos (0 = Sin reloj)
CLOCK_OPTIONS = [
    (0, "SIN RELOJ"),
    (600, "10 MIN"),
    (900, "15 MIN"),
    (1800, "30 MIN"),
]

# Niveles de IA Panda
AI_LEVELS = [
    {"id": 0, "name": "CACHORRO", "subtitle": "Fácil — Ideal para Iker", "depth": 1},
    {"id": 1, "name": "MAESTRO BAMBÚ", "subtitle": "Medio — Reto divertido", "depth": 2},
    {"id": 2, "name": "GRAN MAESTRO", "subtitle": "Difícil — Estrategia real", "depth": 3},
]

# Temas visuales del tablero (se pueden cambiar en vivo con L2/R2 o Menú)
BOARD_THEMES = [
    {
        "id": "bamboo",
        "name": "BOSQUE DE BAMBÚ",
        "bg_top": (18, 42, 28),
        "bg_bot": (11, 26, 18),
        "frame_outer": (52, 92, 46),
        "frame_inner": (92, 146, 72),
        "frame_dark": (28, 54, 28),
        "light_sq": (239, 232, 204),
        "dark_sq": (106, 154, 96),
        "accent": (245, 206, 86),
        "panel_bg": (20, 44, 30),
        "panel_border": (114, 172, 94),
        "leaf_color": (122, 186, 98),
    },
    {
        "id": "temple",
        "name": "TEMPLO DE MADERA",
        "bg_top": (48, 28, 20),
        "bg_bot": (28, 16, 12),
        "frame_outer": (110, 62, 34),
        "frame_inner": (162, 102, 56),
        "frame_dark": (62, 32, 18),
        "light_sq": (242, 222, 186),
        "dark_sq": (172, 118, 76),
        "accent": (250, 198, 78),
        "panel_bg": (46, 26, 18),
        "panel_border": (190, 134, 78),
        "leaf_color": (232, 146, 96),
    },
    {
        "id": "lantern",
        "name": "NOCHE DE FAROLES",
        "bg_top": (16, 22, 40),
        "bg_bot": (10, 14, 28),
        "frame_outer": (48, 62, 96),
        "frame_inner": (84, 106, 152),
        "frame_dark": (24, 32, 56),
        "light_sq": (214, 224, 236),
        "dark_sq": (82, 106, 142),
        "accent": (255, 192, 74),
        "panel_bg": (20, 28, 50),
        "panel_border": (118, 144, 192),
        "leaf_color": (255, 204, 102),
    },
]

# Emotes rápidos entre las 2 consolas R36 Ultra
PANDA_EMOTES = [
    {"id": "clap", "text": "¡Buena jugada!", "mood": "happy"},
    {"id": "wow", "text": "¡Uy, cuidado!", "mood": "shock"},
    {"id": "bamboo", "text": "¡Poder Bambú!", "mood": "cool"},
    {"id": "think", "text": "Mmm... pensando", "mood": "think"},
    {"id": "haha", "text": "¡Jajaja!", "mood": "laugh"},
    {"id": "gg", "text": "¡Gran partida!", "mood": "love"},
]

# Nombres en español de cada pieza
PIECE_NAMES_ES = {
    "P": "Peón Panda",
    "R": "Torre Pagoda",
    "N": "Caballo Guerrero",
    "B": "Alfil Monje",
    "Q": "Reina Emperatriz",
    "K": "Gran Rey Panda",
}

PIECE_LETTER_ES = {
    "P": "P",
    "R": "T",
    "N": "C",
    "B": "A",
    "Q": "D",
    "K": "R",
}

PIECE_VALUES = {
    "P": 1,
    "N": 3,
    "B": 3,
    "R": 5,
    "Q": 9,
    "K": 0,
}

FILES = "abcdefgh"
RANKS = "87654321"
