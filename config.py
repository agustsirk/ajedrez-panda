# -*- coding: utf-8 -*-
"""
Configuración general de Ajedrez Panda & Dioses para R36 Ultra (720x720, 60 FPS).
Soporta ejércitos seleccionables visibles para ambos jugadores (Dioses, Alienígenas, Pandas)
y modo Ajedrez de Dioses con poderes divinos.
"""

from __future__ import annotations

SCREEN_W = 720
SCREEN_H = 720
FPS = 60

# Geometría exacta del tablero en 720x720:
# 8 casillas * 72 px = 576 px exactos -> centrado horizontalmente con marcos de 72 px.
SQ_SIZE = 72
BOARD_PX = SQ_SIZE * 8  # 576
BOARD_X = (SCREEN_W - BOARD_PX) // 2  # 72
BOARD_Y = 72  # 72 px barra superior, 576 tablero, 72 px barra inferior = 720 exactos!

# Red Wi-Fi LAN (puertos dedicados para Ajedrez Panda/Dioses)
DISCOVERY_PORT = 54421
GAME_PORT = 54422
PROTO_MAGIC = "PANDA_CHESS_V1"

# Ejércitos visuales (ambos jugadores ven exactamente las mismas piezas)
FACTIONS = [
    {"id": "gods", "name": "DIOSES", "subtitle": "Panteón Celestial con Aura Poderosa"},
    {"id": "aliens", "name": "ALIENÍGENAS", "subtitle": "Invasores Cósmicos de Plasma"},
    {"id": "pandas", "name": "PANDAS", "subtitle": "Clanes del Bosque de Bambú"},
]
FACTION_IDS = [f["id"] for f in FACTIONS]
FACTION_BY_ID = {f["id"]: f for f in FACTIONS}

# Modos de Poderes Divinos
POWER_MODES = [
    {"id": "white_gods", "name": "SOLO BLANCAS (DIOSES)"},
    {"id": "both", "name": "AMBOS EQUIPOS"},
    {"id": "off", "name": "CLÁSICO (SIN PODERES)"},
]

# Poderes únicos de cada Dios (las piezas se mueven y comen igual que en el ajedrez clásico)
GOD_POWERS = {
    "P": {
        "god_name": "Dios Chispa (Rayo)",
        "power_name": "ESCUDO DE RAYO",
        "desc": "Protege a este Peón Dios contra capturas durante 1 turno",
        "color": (96, 236, 255),
    },
    "R": {
        "god_name": "Titán de la Montaña",
        "power_name": "TERREMOTO SAGRADO",
        "desc": "Aturde 1 turno al enemigo más cercano en su fila o columna",
        "color": (255, 192, 64),
    },
    "N": {
        "god_name": "Pegaso Celestial",
        "power_name": "TORBELLINO DIVINO",
        "desc": "Otorga escudo a Pegaso y aturde 1 turno a un enemigo cercano",
        "color": (132, 246, 224),
    },
    "B": {
        "god_name": "Dios del Sol",
        "power_name": "DESTELLO SOLAR",
        "desc": "Revela pista divina y da escudo de luz a un aliado diagonal",
        "color": (255, 226, 92),
    },
    "Q": {
        "god_name": "Diosa de las Estrellas",
        "power_name": "SUPERNOVA DIVINA",
        "desc": "Escudo estelar a la Reina y revive 1 Peón Dios caído",
        "color": (196, 152, 255),
    },
    "K": {
        "god_name": "Zeus Rey Supremo",
        "power_name": "JUICIO DEL TRUENO",
        "desc": "Recarga los poderes de tus Dioses y escuda aliados vecinos",
        "color": (255, 236, 128),
    },
}

# Nombres por facción y tipo de pieza
PIECE_NAMES_BY_FACTION = {
    "gods": {
        "P": "Dios Chispa (Peón)",
        "R": "Titán Torre",
        "N": "Pegaso Caballo",
        "B": "Dios Solar (Alfil)",
        "Q": "Diosa Estelar (Reina)",
        "K": "Rey Supremo Zeus",
    },
    "aliens": {
        "P": "Soldado Alien",
        "R": "Torreta OVNI",
        "N": "Jinete Cósmico",
        "B": "Psíquico Alien",
        "Q": "Emperatriz Alien",
        "K": "Supremo Alien",
    },
    "pandas": {
        "P": "Peón Panda",
        "R": "Torre Pagoda",
        "N": "Caballo Guerrero",
        "B": "Alfil Monje",
        "Q": "Reina Emperatriz",
        "K": "Gran Rey Panda",
    },
}

# Nombres predefinidos para la familia
PRESET_NAMES = ["IKER", "PAPÁ", "PANDA 1", "PANDA 2"]

# Opciones de reloj en segundos (0 = Sin reloj)
CLOCK_OPTIONS = [
    (0, "SIN RELOJ"),
    (600, "10 MIN"),
    (900, "15 MIN"),
    (1800, "30 MIN"),
]

# Niveles de IA
AI_LEVELS = [
    {"id": 0, "name": "CACHORRO", "subtitle": "Fácil — Ideal para Iker", "depth": 1},
    {"id": 1, "name": "MAESTRO BAMBÚ", "subtitle": "Medio — Reto divertido", "depth": 2},
    {"id": 2, "name": "GRAN MAESTRO", "subtitle": "Difícil — Estrategia real", "depth": 3},
]

# Temas visuales del tablero (se pueden cambiar en vivo con L2 o Menú)
BOARD_THEMES = [
    {
        "id": "olympus",
        "name": "OLIMPO CELESTIAL",
        "bg_top": (18, 28, 56),
        "bg_bot": (10, 14, 32),
        "frame_outer": (86, 74, 42),
        "frame_inner": (198, 164, 72),
        "frame_dark": (36, 30, 20),
        "light_sq": (238, 238, 246),
        "dark_sq": (86, 108, 152),
        "accent": (255, 214, 78),
        "panel_bg": (18, 26, 52),
        "panel_border": (208, 174, 86),
        "leaf_color": (122, 224, 255),
    },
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
        "id": "cosmos",
        "name": "GALAXIA ALIEN",
        "bg_top": (20, 14, 44),
        "bg_bot": (8, 8, 22),
        "frame_outer": (56, 36, 92),
        "frame_inner": (118, 74, 188),
        "frame_dark": (26, 16, 48),
        "light_sq": (212, 226, 236),
        "dark_sq": (68, 76, 116),
        "accent": (96, 255, 164),
        "panel_bg": (22, 16, 46),
        "panel_border": (116, 232, 168),
        "leaf_color": (112, 255, 166),
    },
]

# Emotes rápidos entre las 2 consolas R36 Ultra
PANDA_EMOTES = [
    {"id": "power", "text": "¡Poder de los Dioses!", "mood": "cool"},
    {"id": "clap", "text": "¡Buena jugada!", "mood": "happy"},
    {"id": "wow", "text": "¡Uy, cuidado!", "mood": "shock"},
    {"id": "think", "text": "Mmm... pensando", "mood": "think"},
    {"id": "haha", "text": "¡Jajaja!", "mood": "laugh"},
    {"id": "gg", "text": "¡Gran partida!", "mood": "love"},
]

PIECE_NAMES_ES = PIECE_NAMES_BY_FACTION["pandas"]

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
