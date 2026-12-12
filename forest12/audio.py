"""Optional mixer for the local Treasure Trail soundtrack and event sounds."""

from pathlib import Path

import pygame as pg

ASSETS = Path(__file__).resolve().parent / "audio_assets"
EFFECTS = ("start", "coin", "win", "timeout", "select")


class GameAudio:
    def __init__(self):
        self.available = self.enabled = self.music_started = False
        try:
            pg.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.effects = {name: pg.mixer.Sound(ASSETS / f"{name}.wav") for name in EFFECTS}
            pg.mixer.music.load(ASSETS / "woodland.wav")
        except (OSError, pg.error):
            pg.mixer.quit()
            return
        pg.mixer.music.set_volume(0.29)
        self.available = self.enabled = True

    def play(self, event):
        if self.enabled:
            self.effects[event].play()

    def sync(self, playing):
        if not self.available:
            return
        if not (playing and self.enabled):
            pg.mixer.music.pause()
        elif self.music_started:
            pg.mixer.music.unpause()
        else:
            pg.mixer.music.play(-1)
            self.music_started = True

    def toggle(self, playing):
        if self.available:
            self.enabled = not self.enabled
            if not self.enabled:
                self.stop_effects()
            self.sync(playing)

    def stop_effects(self):
        for sound in self.effects.values():
            sound.stop()

    def reset(self):
        if self.available:
            pg.mixer.music.stop()
            self.music_started = False
            self.stop_effects()
