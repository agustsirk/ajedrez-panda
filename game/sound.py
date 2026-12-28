# -*- coding: utf-8 -*-
"""
Sintetizador procedural estilo Bambú / Guzheng para Ajedrez Panda — ArkOS / R36 Ultra.
Se adapta automáticamente a la frecuencia y canales reales del mixer para evitar
audio acelerado o distorsionado en la R36 Ultra.
"""

from __future__ import annotations

from array import array
import math
import random
from typing import Any, Dict, Optional
import pygame


class PandaSound:
    def __init__(self, music_on: bool = True, sfx_on: bool = True) -> None:
        self.enabled = False
        self.music_on = music_on
        self.sfx_on = sfx_on
        self.sample_rate = 22050
        self.channels = 1
        self.sounds: Dict[str, Any] = {}
        self.bgm_sound: Optional[Any] = None
        self.bgm_channel: Optional[Any] = None
        try:
            if pygame.mixer.get_init():
                pygame.mixer.quit()
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=1024)
            init_info = pygame.mixer.get_init()
            if init_info:
                self.sample_rate = int(init_info[0])
                self.channels = int(init_info[2])
            self.enabled = True
            self._build()
        except Exception:
            self.enabled = False

    def _append_sample(self, buf: array, sample_int: int) -> None:
        if self.channels == 2:
            buf.append(sample_int)
            buf.append(sample_int)
        else:
            buf.append(sample_int)

    def _pluck(self, dur: float, f0: float, f1: float, vol: float, harmonic: float = 0.25) -> pygame.mixer.Sound:
        sr = self.sample_rate
        n = max(1, int(sr * dur))
        buf = array("h")
        phase = 0.0
        for i in range(n):
            t = i / n
            freq = f0 + (f1 - f0) * t
            attack = min(1.0, i / max(1, int(sr * 0.008)))
            decay = (1.0 - t) ** 1.8
            phase += math.tau * freq / sr
            v = math.sin(phase) + harmonic * math.sin(phase * 2.0) * (1.0 - t)
            s_val = int(max(-1.0, min(1.0, v * vol * attack * decay)) * 32767)
            self._append_sample(buf, s_val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _wood_click(self, dur: float, freq: float, vol: float) -> pygame.mixer.Sound:
        sr = self.sample_rate
        n = max(1, int(sr * dur))
        buf = array("h")
        phase = 0.0
        for i in range(n):
            t = i / n
            env = (1.0 - t) ** 3.2
            phase += math.tau * (freq * (1.0 - 0.35 * t)) / sr
            v = 0.72 * math.sin(phase) + 0.28 * random.uniform(-1.0, 1.0) * (1.0 - t)
            s_val = int(max(-1.0, min(1.0, v * vol * env)) * 32767)
            self._append_sample(buf, s_val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _arpeggio(self, freqs, note_dur: float, vol: float) -> pygame.mixer.Sound:
        sr = self.sample_rate
        buf = array("h")
        for f in freqs:
            n = max(1, int(sr * note_dur))
            phase = 0.0
            for i in range(n):
                t = i / n
                attack = min(1.0, i / max(1, int(sr * 0.01)))
                env = attack * ((1.0 - t) ** 1.3)
                phase += math.tau * f / sr
                v = math.sin(phase) + 0.25 * math.sin(phase * 2.0)
                s_val = int(max(-1.0, min(1.0, v * vol * env)) * 32767)
                self._append_sample(buf, s_val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_bgm_loop(self) -> pygame.mixer.Sound:
        """Melodía tranquila pentatónica de bambú (C-D-E-G-A) de ~9.6 segundos en bucle."""
        sr = self.sample_rate
        step_dur = 0.30
        # Escala pentatónica mayor relajante estilo bosque de bambú
        melody = [
            523.25, 0.0, 659.25, 587.33, 523.25, 0.0, 392.00, 440.00,
            523.25, 587.33, 659.25, 783.99, 659.25, 0.0, 587.33, 0.0,
            659.25, 783.99, 880.00, 783.99, 659.25, 587.33, 523.25, 440.00,
            392.00, 440.00, 523.25, 659.25, 587.33, 523.25, 523.25, 0.0,
        ]
        bass = [
            130.81, 130.81, 196.00, 196.00, 164.81, 164.81, 196.00, 196.00,
            130.81, 130.81, 146.83, 146.83, 196.00, 196.00, 196.00, 196.00,
            164.81, 164.81, 220.00, 220.00, 196.00, 196.00, 164.81, 164.81,
            146.83, 146.83, 196.00, 196.00, 130.81, 196.00, 130.81, 130.81,
        ]
        samples_per_step = int(sr * step_dur)
        buf = array("h")
        p_mel = 0.0
        p_bas = 0.0
        for s_idx, f_mel in enumerate(melody):
            f_bas = bass[s_idx]
            for i in range(samples_per_step):
                t = i / samples_per_step
                env_m = min(1.0, i / 180.0) * ((1.0 - t) ** 1.35)
                env_b = min(1.0, i / 250.0) * (1.0 - 0.55 * t)
                val = 0.0
                if f_mel > 0.0:
                    p_mel += math.tau * f_mel / sr
                    val += (math.sin(p_mel) + 0.22 * math.sin(p_mel * 2.0)) * 0.14 * env_m
                p_bas += math.tau * f_bas / sr
                val += math.sin(p_bas) * 0.09 * env_b
                s_val = int(max(-1.0, min(1.0, val)) * 32767)
                self._append_sample(buf, s_val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _divine_thunder(self) -> pygame.mixer.Sound:
        """Acorde celestial brillante + trueno eléctrico para los Poderes de los Dioses."""
        sr = self.sample_rate
        dur = 0.42
        n = max(1, int(sr * dur))
        buf = array("h")
        p1 = p2 = p3 = 0.0
        for i in range(n):
            t = i / n
            env = min(1.0, i / max(1, int(sr * 0.015))) * ((1.0 - t) ** 1.35)
            f1 = 523.25 + 260.0 * t
            f2 = 659.25 + 320.0 * t
            f3 = 1046.5 + 420.0 * t
            p1 += math.tau * f1 / sr
            p2 += math.tau * f2 / sr
            p3 += math.tau * f3 / sr
            chime = (math.sin(p1) * 0.42 + math.sin(p2) * 0.34 + math.sin(p3) * 0.24)
            thunder = random.uniform(-1.0, 1.0) * (0.45 * ((1.0 - t) ** 2.6))
            val = (chime * 0.55 + thunder * 0.45) * env * 0.65
            s_val = int(max(-1.0, min(1.0, val)) * 32767)
            self._append_sample(buf, s_val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _alien_plasma(self) -> pygame.mixer.Sound:
        """Rayo láser / nave OVNI vibrante para los Poderes Alienígenas."""
        sr = self.sample_rate
        dur = 0.38
        n = max(1, int(sr * dur))
        buf = array("h")
        phase = 0.0
        for i in range(n):
            t = i / n
            wobble = math.sin(t * math.tau * 9.0) * 140.0
            freq = 860.0 - 440.0 * t + wobble
            env = min(1.0, i / max(1, int(sr * 0.015))) * ((1.0 - t) ** 1.15)
            phase += math.tau * max(80.0, freq) / sr
            val = (math.sin(phase) * 0.65 + (1.0 if math.sin(phase * 1.5) >= 0 else -1.0) * 0.18) * env * 0.55
            s_val = int(max(-1.0, min(1.0, val)) * 32767)
            self._append_sample(buf, s_val)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build(self) -> None:
        self.sounds = {
            "cursor": self._wood_click(0.045, 520.0, 0.20),
            "select": self._pluck(0.085, 523.25, 659.25, 0.34),
            "move": self._wood_click(0.09, 310.0, 0.45),
            "capture": self._arpeggio([440.0, 587.33, 880.0], 0.065, 0.40),
            "castle": self._arpeggio([330.0, 392.0, 523.25], 0.075, 0.38),
            "check": self._arpeggio([659.25, 523.25, 659.25], 0.09, 0.46),
            "promote": self._arpeggio([523.25, 659.25, 783.99, 1046.5], 0.09, 0.45),
            "win": self._arpeggio([523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5], 0.12, 0.46),
            "draw": self._arpeggio([523.25, 440.0, 392.0], 0.14, 0.36),
            "error": self._pluck(0.11, 210.0, 150.0, 0.32, harmonic=0.4),
            "emote": self._arpeggio([587.33, 783.99], 0.07, 0.36),
            "connect": self._arpeggio([440.0, 554.37, 659.25, 880.0], 0.08, 0.42),
            "power": self._divine_thunder(),
            "alien_power": self._alien_plasma(),
        }
        self.bgm_sound = self._build_bgm_loop()
        if self.music_on:
            self.start_music()

    def play(self, name: str) -> None:
        if not self.enabled or not self.sfx_on:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass

    def start_music(self) -> None:
        if not self.enabled or not self.music_on or self.bgm_sound is None:
            return
        try:
            if self.bgm_channel is None or not self.bgm_channel.get_busy():
                self.bgm_channel = self.bgm_sound.play(loops=-1)
        except Exception:
            pass

    def stop_music(self) -> None:
        if self.bgm_channel is not None:
            try:
                self.bgm_channel.stop()
            except Exception:
                pass

    def toggle_music(self) -> bool:
        self.music_on = not self.music_on
        if self.music_on:
            self.start_music()
        else:
            self.stop_music()
        return self.music_on

    def toggle_sfx(self) -> bool:
        self.sfx_on = not self.sfx_on
        return self.sfx_on
