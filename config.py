# -*- coding: utf-8 -*-
"""
Configuración general de Ajedrez de Dioses, Alienígenas y Pandas (R36 Ultra 720x720).
- 4 Ejércitos exclusivos (no se pueden repetir entre Blancas y Negras):
    * DIOSES      -> 6 Poderes del Olimpo (2 cargas por tipo de pieza)
    * ALIENÍGENAS -> 6 Poderes Cósmicos totalmente distintos (1 carga, Peón 2)
    * PANDAS      -> Ajedrez puro sin poderes
    * ORIGINALES  -> Piezas clásicas sin poderes
"""

from __future__ import annotations

SCREEN_W = 720
SCREEN_H = 720
FPS = 60

# Geometría exacta del tablero en 720x720 (8 * 72 = 576 px)
SQ_SIZE = 72
BOARD_PX = SQ_SIZE * 8
BOARD_X = (SCREEN_W - BOARD_PX) // 2
BOARD_Y = 72

# Red Wi-Fi LAN
DISCOVERY_PORT = 54421
GAME_PORT = 54422
PROTO_MAGIC = "PANDA_CHESS_V1"

# Ejércitos visuales (exclusivos: si un jugador elige uno, el otro debe elegir otro distinto)
FACTIONS = [
    {"id": "gods", "name": "DIOSES", "subtitle": "Olimpo con 2 cargas de poder"},
    {"id": "aliens", "name": "ALIENÍGENAS", "subtitle": "Invasores con poderes cósmicos"},
    {"id": "pandas", "name": "PANDAS", "subtitle": "Clanes del Bambú (sin poderes)"},
    {"id": "classic", "name": "ORIGINALES", "subtitle": "Ajedrez clásico (sin poderes)"},
]
FACTION_IDS = [f["id"] for f in FACTIONS]
FACTION_BY_ID = {f["id"]: f for f in FACTIONS}

# Modos de Poderes
POWER_MODES = [
    {"id": "faction", "name": "DIOSES (2x) Y ALIENÍGENAS"},
    {"id": "white_gods", "name": "SOLO BLANCAS"},
    {"id": "off", "name": "CLÁSICO (SIN PODERES)"},
]

# 6 Poderes de DIOSES ORIGINALES (2 cargas cada tipo)
GOD_POWERS = {
    "P": {
        "god_name": "Hermes (Velocidad)",
        "power_name": "VELOCIDAD DE HERMES",
        "desc": "Este Peón puede avanzar 2 casillas adelante este turno",
        "color": (96, 236, 255),
    },
    "R": {
        "god_name": "Poseidón (Mares)",
        "power_name": "MAREMOTO DE POSEIDÓN",
        "desc": "Empuja 1 casilla atrás al enemigo más cercano en fila/columna",
        "color": (72, 186, 255),
    },
    "N": {
        "god_name": "Ares (Guerra)",
        "power_name": "ARMADURA DE ARES",
        "desc": "Escudo de fuego invencible contra capturas durante 1 turno",
        "color": (255, 118, 72),
    },
    "B": {
        "god_name": "Apolo (Sol)",
        "power_name": "FLECHA DE APOLO",
        "desc": "Rayo solar diagonal que derriba un Peón rival (o Profecía)",
        "color": (255, 224, 78),
    },
    "Q": {
        "god_name": "Atenea (Sabiduría)",
        "power_name": "SABIDURÍA DE ATENEA",
        "desc": "Revive 1 aliado caído en tu base (o intercambio táctico)",
        "color": (196, 152, 255),
    },
    "K": {
        "god_name": "Zeus (Rey del Olimpo)",
        "power_name": "RAYO DE ZEUS",
        "desc": "Paraliza 1 turno a la pieza rival más fuerte y recarga Dioses",
        "color": (255, 238, 122),
    },
}

# 6 Poderes de ALIENÍGENAS (100% diferentes a los de los Dioses!)
ALIEN_POWERS = {
    "P": {
        "god_name": "Soldado Alien",
        "power_name": "DESLIZAMIENTO OVNI",
        "desc": "Este Peón Alien puede moverse 1 casilla de costado este turno",
        "color": (96, 255, 152),
    },
    "R": {
        "god_name": "Torreta OVNI",
        "power_name": "RAYO TRACTOR OVNI",
        "desc": "Atrae 1 casilla hacia el OVNI al enemigo más cercano en línea",
        "color": (224, 92, 255),
    },
    "N": {
        "god_name": "Jinete Cósmico",
        "power_name": "SALTO HIPERESPACIAL",
        "desc": "Habilita un salto espacial recto de 2 casillas este turno",
        "color": (78, 255, 214),
    },
    "B": {
        "god_name": "Psíquico Alien",
        "power_name": "TELETRANSPORTE CUÁNTICO",
        "desc": "Intercambia lugar al instante con tu Peón más avanzado",
        "color": (182, 118, 255),
    },
    "Q": {
        "god_name": "Emperatriz Alien",
        "power_name": "PULSO EMP Y CLON",
        "desc": "Drena 1 poder al rival y clona un Peón Alien junto a ella",
        "color": (255, 86, 206),
    },
    "K": {
        "god_name": "Supremo Alien",
        "power_name": "ESCAPE NAVE NODRIZA",
        "desc": "Teletransporta al Supremo Alien a una casilla segura a distancia 2",
        "color": (124, 255, 112),
    },
}


def get_power_info(faction: str, kind: str) -> dict:
    if faction == "aliens":
        return ALIEN_POWERS.get(kind, ALIEN_POWERS["P"])
    return GOD_POWERS.get(kind, GOD_POWERS["P"])


PIECE_NAMES_BY_FACTION = {
    "gods": {
        "P": "Hermes (Peón)",
        "R": "Poseidón (Torre)",
        "N": "Ares (Caballo)",
        "B": "Apolo (Alfil)",
        "Q": "Atenea (Reina)",
        "K": "Zeus (Rey)",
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
    "classic": {
        "P": "Peón",
        "R": "Torre",
        "N": "Caballo",
        "B": "Alfil",
        "Q": "Reina",
        "K": "Rey",
    },
}

PRESET_NAMES = ["IKER", "PAPÁ", "PANDA 1", "PANDA 2"]

CLOCK_OPTIONS = [
    (0, "SIN RELOJ"),
    (600, "10 MIN"),
    (900, "15 MIN"),
    (1800, "30 MIN"),
]

AI_LEVELS = [
    {"id": 0, "name": "CACHORRO", "subtitle": "Fácil — Ideal para Iker", "depth": 1},
    {"id": 1, "name": "MAESTRO BAMBÚ", "subtitle": "Medio — Reto divertido", "depth": 2},
    {"id": 2, "name": "GRAN MAESTRO", "subtitle": "Difícil — Estrategia real", "depth": 3},
]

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
]

PANDA_EMOTES = [
    {"id": "power", "text": "¡Poder del Olimpo!", "mood": "cool"},
    {"id": "alien", "text": "¡Poder Alienígena!", "mood": "shock"},
    {"id": "clap", "text": "¡Buena jugada!", "mood": "happy"},
    {"id": "think", "text": "Mmm... pensando", "mood": "think"},
    {"id": "haha", "text": "¡Jajaja!", "mood": "laugh"},
    {"id": "gg", "text": "¡Gran partida!", "mood": "love"},
]

PIECE_NAMES_ES = PIECE_NAMES_BY_FACTION["classic"]
PIECE_LETTER_ES = {"P": "P", "R": "T", "N": "C", "B": "A", "Q": "D", "K": "R"}
PIECE_VALUES = {"P": 1, "N": 3, "B": 3, "R": 5, "Q": 9, "K": 0}
FILES = "abcdefgh"
RANKS = "87654321"
