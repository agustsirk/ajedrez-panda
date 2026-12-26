# -*- coding: utf-8 -*-
"""
Gestor de guardado persistente (marcador familiar Iker vs Papá + preferencias) en save_data.json.
"""

import json
import os
from typing import Any, Dict


DEFAULT_DATA: Dict[str, Any] = {
    "iker_wins": 0,
    "papa_wins": 0,
    "draws": 0,
    "ai_wins": 0,
    "ai_losses": 0,
    "theme_idx": 0,
    "music_on": True,
    "sfx_on": True,
    "show_letters": False,
    "last_ip": "192.168.0.41",
}


class SaveManager:
    def __init__(self, path: str) -> None:
        self.path = path
        self.data: Dict[str, Any] = dict(DEFAULT_DATA)
        self.load()

    def load(self) -> None:
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                for k, v in DEFAULT_DATA.items():
                    if k in raw:
                        self.data[k] = raw[k]
        except Exception:
            pass

    def save(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def record_match(self, winner_name: str, is_draw: bool, vs_ai: bool, human_won: bool) -> None:
        if is_draw:
            self.data["draws"] = int(self.data.get("draws", 0)) + 1
        elif vs_ai:
            if human_won:
                self.data["ai_wins"] = int(self.data.get("ai_wins", 0)) + 1
            else:
                self.data["ai_losses"] = int(self.data.get("ai_losses", 0)) + 1
        else:
            up = winner_name.upper().strip()
            if "IKER" in up:
                self.data["iker_wins"] = int(self.data.get("iker_wins", 0)) + 1
            elif "PAP" in up:
                self.data["papa_wins"] = int(self.data.get("papa_wins", 0)) + 1
        self.save()
