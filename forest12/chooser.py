"""The V3 explorer chooser, reused by the forest demo."""
from math import pi, sin
import pygame as pg
import art

EXPLORER_CARDS = {
    "Boy": pg.Rect(126, 124, 241, 299),
    "Girl": pg.Rect(401, 124, 241, 299),
}
START_ADVENTURE = pg.Rect(257, 450, 254, 46)


def swatch_bounds(card, index):
    return pg.Rect(card.centerx-64 + 48*index, card.top+219, 32, 32)


class ExplorerChoice:
    def __init__(self):
        self.character = "Boy"
        self.outfits = {character: 0 for character in EXPLORER_CARDS}
        self.changed_at = -1.0

    def choose(self, character, outfit, time, audio):
        if self.character != character or outfit != self.outfits[character]:
            self.character = character
            self.outfits[character] = outfit
            self.changed_at = time
            audio.play("select")

    def handle(self, event, point, time, audio):
        """Return True when the player starts the adventure."""
        if event.type == pg.KEYDOWN:
            if event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                return True
            if event.key in (pg.K_LEFT, pg.K_RIGHT):
                character = "Boy" if event.key == pg.K_LEFT else "Girl"
                self.choose(character, self.outfits[character], time, audio)
            elif event.key in (pg.K_UP, pg.K_DOWN):
                change = -1 if event.key == pg.K_UP else 1
                outfit = (self.outfits[self.character] + change) % len(art.OUTFITS[self.character])
                self.choose(self.character, outfit, time, audio)
        if point is None:
            return False
        if START_ADVENTURE.collidepoint(point):
            return True
        for character, card in EXPLORER_CARDS.items():
            if not card.collidepoint(point):
                continue
            for index, _ in enumerate(art.OUTFITS[character]):
                if swatch_bounds(card, index).collidepoint(point):
                    self.choose(character, index, time, audio)
                    return False
            self.choose(character, self.outfits[character], time, audio)
        return False


class GameView:
    def __init__(self):
        self.canvas = pg.Surface((art.WIDTH, art.HEIGHT))
        self.menu_landscape = art.explorer_menu_background()
        self.explorers = {}
        self.previews = {}
        for character, outfits in art.OUTFITS.items():
            for index, _ in enumerate(outfits):
                key = character, index
                self.explorers[key] = art.explorer_atlas(*key)
                self.previews[key] = pg.transform.scale(self.explorers[key][1, 0], (110, 124))
        self.fonts = {
            "title": pg.font.SysFont("georgia,timesnewroman", 34, bold=True),
            "heading": pg.font.SysFont("georgia,timesnewroman", 22, bold=True),
            "result": pg.font.SysFont("georgia,timesnewroman", 18, bold=True),
            "button": pg.font.SysFont("segoeui,dejavusans,arial", 16, bold=True),
            "label": pg.font.SysFont("segoeui,dejavusans,arial", 14, bold=True),
            "small": pg.font.SysFont("segoeui,dejavusans,arial", 12, bold=True),
            "numbers": pg.font.SysFont("consolas,dejavusansmono,couriernew", 16, bold=True),
        }

    def text(self, value, font, color, x, y, align="midleft"):
        image = self.fonts[font].render(value, True, color)
        self.canvas.blit(image, image.get_rect(**{align: (x, y)}))

    def panel(self, box, fill, edge):
        pg.draw.rect(self.canvas, "#091f18", box.move(0, 2), border_radius=8)
        pg.draw.rect(self.canvas, fill, box, border_radius=8)
        pg.draw.rect(self.canvas, edge, box, width=1, border_radius=8)

    def button(self, box, label, *, accent, hover, radio=False, font="button"):
        fill = ("#ffd579" if hover else "#f6c660") if accent else (
            "#235741" if hover else "#133a2b")
        edge = "#ffdf92" if accent else "#6d9260"
        ink = "#243823" if accent else art.CREAM
        self.panel(box, fill, edge)
        if radio:
            pg.draw.circle(self.canvas, ink, (box.x+15, box.centery), 6, width=1)
            if accent:
                pg.draw.circle(self.canvas, ink, (box.x+15, box.centery), 3)
            self.text(label, font, ink, box.x+29, box.centery)
        else:
            self.text(label, font, ink, *box.center, align="center")

    def frame(self, background):
        self.canvas.blit(background, (0, 0))
        pg.draw.rect(self.canvas, "#759b54", (5, 5, art.WIDTH-10, art.HEIGHT-10), 1, border_radius=14)
        pg.draw.line(self.canvas, "#52824a", (16, 51), (752, 51))
        art.foliage(self.canvas, 207, 36)
        art.foliage(self.canvas, 566, 36, -1)
        art.chest(self.canvas, 240, 18)
        self.text("Treasure Trail", "title", "#061e17", 398, 30, align="center")
        self.text("Treasure Trail", "title", "#ffe5a0", 397, 28, align="center")

    def check(self, x, y, color):
        pg.draw.lines(self.canvas, color, False,
                      [(x-5, y), (x-1, y+4), (x+6, y-4)], width=2)

    def chooser(self, choice, audio, time, mouse):
        self.frame(self.menu_landscape)
        self.text("Choose Your Explorer", "title", art.CREAM, art.WIDTH//2, 86, align="center")
        for character, card in EXPLORER_CARDS.items():
            self.explorer_card(character, card, choice, time, mouse)
        self.button(START_ADVENTURE, "Start Adventure", accent=True,
                    hover=START_ADVENTURE.collidepoint(mouse))
        self.key_hint(68, "Left / Right", "Explorer", 522)
        self.key_hint(244, "Up / Down", "Outfit", 522)
        self.key_hint(398, "Enter", "Start", 522)
        sound = "Sound unavailable" if not audio.available else "Sound on" if audio.enabled else "Sound off"
        self.key_hint(524, "M", sound, 522)
        self.key_hint(656, "Esc", "Quit", 522)
        return self.canvas

    def explorer_card(self, character, card, choice, time, mouse):
        selected = character == choice.character
        outfit_index = choice.outfits[character]
        self.panel(card, "#1a4732" if selected else "#10382a",
                   art.GOLD if selected else "#6d9260")
        if selected:
            pg.draw.rect(self.canvas, art.GOLD, card, width=2, border_radius=8)
            pg.draw.circle(self.canvas, art.GOLD, (card.right-23, card.top+23), 10)
            self.check(card.right-23, card.top+23, "#233823")
        elif card.collidepoint(mouse):
            pg.draw.rect(self.canvas, "#b5cc8a", card, width=2, border_radius=8)
        self.text(f"{character} Explorer", "heading", art.CREAM,
                  card.centerx, card.top+29, align="center")

        age = time - choice.changed_at
        bounce = round(9*sin(pi*age/0.34)) if selected and 0 <= age < 0.34 else 0
        backdrop = pg.Rect(card.centerx-69, card.top+51, 138, 144)
        pg.draw.ellipse(self.canvas, "#275a38", backdrop)
        pg.draw.ellipse(self.canvas, "#497449", backdrop, width=1)
        pg.draw.ellipse(self.canvas, "#153c2b", (card.centerx-41, card.top+173, 82, 16))
        art.star(self.canvas, card.centerx-51, card.top+85, 4, "#b2b26f")
        art.star(self.canvas, card.centerx+46, card.top+150, 3, "#b2b26f")
        sprite = self.previews[character, outfit_index]
        self.canvas.blit(sprite, sprite.get_rect(midbottom=(card.centerx, card.top+183-bounce)))

        self.text("Outfit", "small", "#c9d8ad", card.centerx, card.top+205, align="center")
        for index, (_, accent, light, dark, _) in enumerate(art.OUTFITS[character]):
            swatch = swatch_bounds(card, index)
            current = index == outfit_index
            edge = art.GOLD if current else "#c3d994" if swatch.collidepoint(mouse) else "#789b62"
            self.panel(swatch, accent, edge)
            pg.draw.line(self.canvas, light, (swatch.x+6, swatch.y+5), (swatch.right-7, swatch.y+5))
            if current:
                pg.draw.rect(self.canvas, art.GOLD, swatch, width=2, border_radius=8)
                pg.draw.circle(self.canvas, dark, swatch.center, 9)
                self.check(*swatch.center, art.CREAM)
        outfit_name = art.OUTFITS[character][outfit_index][0]
        self.text(outfit_name, "label", art.CREAM, card.centerx, card.top+268, align="center")

    def key_hint(self, x, key, action, y):
        width = self.fonts["small"].size(key)[0] + 12
        pg.draw.rect(self.canvas, "#7b9863", (x, y-7, width, 15), 1, border_radius=4)
        self.text(key, "small", art.CREAM, x+width//2, y, align="center")
        self.text(action, "small", "#c9d8ad", x+width+7, y)
