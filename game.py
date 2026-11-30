"""Choose an explorer and watch the saved agents play Treasure Trail."""

from math import cos, pi, sin

import pygame as pg

import agents
import art
from audio import GameAudio
from environment import COINS, COIN_BONUS, EVAL_CAP, GOAL, GOAL_BONUS, decode
from replay import COIN_EFFECT_SECONDS, PORTAL_GLOW_SECONDS, Replay

SIDEBAR_X = 505
CONTROL_X, CONTROL_WIDTH = SIDEBAR_X + 16, 215
METHOD_BUTTONS = [pg.Rect(CONTROL_X, 109 + 43*i, CONTROL_WIDTH, 35) for i in range(3)]
PLAY = pg.Rect(CONTROL_X, 381, 103, 35)
RESTART = pg.Rect(CONTROL_X + 111, 381, 104, 35)
SOUND = pg.Rect(CONTROL_X, 438, CONTROL_WIDTH, 32)
RESULT_CARD = pg.Rect(CONTROL_X, 249, CONTROL_WIDTH, 175)
RESULT_REPLAY = pg.Rect(CONTROL_X+8, 376, 73, 32)
RESULT_NEXT = pg.Rect(CONTROL_X+88, 376, 119, 32)
CHANGE_EXPLORER = pg.Rect(25, 526, 162, 23)
KEY_METHODS = (pg.K_1, pg.K_2, pg.K_3)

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


def handle_playback(replay, event, point):
    if event.type == pg.KEYDOWN:
        if event.key == pg.K_SPACE:
            replay.toggle()
        elif event.key == pg.K_r:
            replay.restart()
        elif event.key == pg.K_n:
            replay.step_once()
        elif event.key == pg.K_t:
            replay.trail_visible = not replay.trail_visible
        elif event.key in KEY_METHODS:
            replay.select(KEY_METHODS.index(event.key))
    if point is None:
        return
    for index, bounds in enumerate(METHOD_BUTTONS):
        if bounds.collidepoint(point):
            replay.select(index)
            return
    if SOUND.collidepoint(point):
        replay.audio.toggle(replay.playing)
    elif replay.finished and replay.finish_effect == 0:
        if RESULT_REPLAY.collidepoint(point):
            replay.restart()
        elif RESULT_NEXT.collidepoint(point):
            replay.select((replay.selected + 1) % len(agents.METHODS))
    elif RESTART.collidepoint(point):
        replay.restart()
    elif PLAY.collidepoint(point):
        replay.toggle()


class GameView:
    def __init__(self):
        self.canvas = pg.Surface((art.WIDTH, art.HEIGHT))
        self.landscape = art.make_landscape()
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

    def rule(self, y):
        left, right = CONTROL_X + 1, CONTROL_X + CONTROL_WIDTH - 1
        center = CONTROL_X + CONTROL_WIDTH // 2
        pg.draw.line(self.canvas, "#56734a", (left, y), (center-7, y))
        pg.draw.line(self.canvas, "#56734a", (center+8, y), (right, y))
        art.star(self.canvas, center, y, 4, art.GOLD)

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

    def board(self, replay, choice, time, mask):
        if replay.trail_visible:
            for footprint in replay.footprints:
                art.draw_footprints(self.canvas, *footprint)
        portal = art.cell_center(*GOAL)
        art.draw_portal(self.canvas, *portal, time)
        if replay.env.terminated and replay.finish_effect:
            art.draw_portal_glow(self.canvas, *portal, 1-replay.finish_effect/PORTAL_GLOW_SECONDS)
        for index, cell in enumerate(COINS):
            if not (mask & (1 << index)):
                art.draw_coin(self.canvas, *art.cell_center(*cell), time + index * 0.7)
        key = choice.character, choice.outfits[choice.character]
        art.draw_explorer(self.canvas, self.explorers[key], *replay.explorer_pose())
        if replay.coin_effect:
            x, y = art.cell_center(*replay.coin_cell)
            age = 1 - replay.coin_effect / COIN_EFFECT_SECONDS
            for i in range(8):
                angle = i * pi / 4
                radius = 13 + age*24
                art.star(self.canvas, x+cos(angle)*radius, y+sin(angle)*radius-age*8,
                         round(4-age*3), "#ffe39a")
            label_y = y - 35 - round(age * 13)
            self.text(f"+{COIN_BONUS}", "label", "#644825", x+1, label_y+1, align="center")
            self.text(f"+{COIN_BONUS}", "label", art.CREAM, x, label_y, align="center")

    def scene(self, replay, choice, time, mouse):
        self.frame(self.landscape)
        mask = decode(replay.env.state)[2]
        self.board(replay, choice, time, mask)
        self.panel(pg.Rect(SIDEBAR_X, 59, 247, 429), "#0e3025", "#789b62")
        self.text("Agent", "heading", art.CREAM, CONTROL_X, 82)
        mode = ("Fixed policy", "Greedy", "Sampled")[replay.selected]
        right = CONTROL_X + CONTROL_WIDTH - 1
        self.text(mode, "small", "#bbcf9a", right, 84, align="midright")
        for i, bounds in enumerate(METHOD_BUTTONS):
            self.button(bounds, agents.METHODS[i], accent=i == replay.selected,
                        hover=bounds.collidepoint(mouse), radio=True)

        if replay.finished and replay.finish_effect == 0:
            self.result(replay, mask, mouse)
        else:
            self.live_stats(replay, mask, right, mouse)
        if replay.audio.available:
            sound_label = "Sound on" if replay.audio.enabled else "Sound off"
            self.button(SOUND, sound_label, accent=False, hover=SOUND.collidepoint(mouse))
            indicator = art.GOLD if replay.audio.enabled else "#789b62"
            pg.draw.circle(self.canvas, indicator, (SOUND.x+17, SOUND.centery), 3)
        else:
            self.panel(SOUND, "#133a2b", "#516b51")
            self.text("Sound unavailable", "label", "#bbcf9a", *SOUND.center, align="center")

        pg.draw.line(self.canvas, "#52824a", (16, 496), (752, 496))
        trail_label = "Trail on" if replay.trail_visible else "Trail off"
        for x, key, action in ((25, "1 - 3", "Select agent"), (152, "Space", "Play / pause"),
                               (293, "N", "Step"), (366, "T", trail_label), (470, "R", "Restart"),
                               (566, "M", "Sound"), (655, "Esc", "Quit")):
            self.key_hint(x, key, action, 511)
        self.button(CHANGE_EXPLORER, "Change Explorer", accent=False,
                    hover=CHANGE_EXPLORER.collidepoint(mouse), font="label")
        self.text(f"Each coin +{COIN_BONUS}  /  Exit +{GOAL_BONUS}", "small", art.GOLD, 740, 538,
                  align="midright")
        return self.canvas

    def live_stats(self, replay, mask, right, mouse):
        self.rule(250)
        for label, value, y in (
            ("Steps", f"{replay.env.steps:02d} / {EVAL_CAP}", 279),
            ("Total reward", f"{replay.reward:+.2f}", 307),
            ("Coins", f"{mask.bit_count()}/{len(COINS)}", 335),
        ):
            self.text(label, "label", "#d6e1b7", CONTROL_X+2, y)
            self.text(value, "numbers", art.GOLD, right, y+2, align="midright")
        for i in range(len(COINS)):
            x = right - 59 - (1-i)*19
            filled = bool(mask & (1 << i))
            pg.draw.circle(self.canvas, "#c69c52", (x, 335), 6, width=1)
            if filled:
                pg.draw.circle(self.canvas, art.GOLD, (x, 335), 4)
                art.star(self.canvas, x, 335, 2, art.CREAM)
            if i == replay.coin_index and replay.coin_effect:
                radius = 8+round(3*(1-replay.coin_effect/COIN_EFFECT_SECONDS))
                pg.draw.circle(self.canvas, art.CREAM, (x, 335), radius, width=1)
        self.rule(359)
        if replay.finished:
            self.text("Round complete", "label", art.CREAM, *PLAY.center, align="center")
        elif replay.single_step:
            self.text("Stepping…", "label", art.CREAM, *PLAY.center, align="center")
        else:
            self.button(PLAY, "Pause" if replay.playing else "Play", accent=True,
                        hover=PLAY.collidepoint(mouse))
        self.button(RESTART, "Restart", accent=False, hover=RESTART.collidepoint(mouse))

    def result(self, replay, mask, mouse):
        box = RESULT_CARD
        won = replay.env.terminated
        self.panel(box, "#173e40" if won else "#3c3829", "#7bd0cf" if won else "#ceab65")
        title = "Portal Reached" if won else "Step Limit Reached"
        self.text(title, "result", art.CREAM, box.centerx, 271, align="center")
        self.text(agents.METHODS[replay.selected], "label", "#c9d8ad", box.centerx, 294, align="center")
        pg.draw.line(self.canvas, "#688b73", (box.left+12, 307), (box.right-12, 307))
        self.text("Steps", "label", "#d6e1b7", box.left+13, 325)
        self.text(str(replay.env.steps), "numbers", art.GOLD, box.left+82, 327, align="midright")
        self.text("Coins", "label", "#d6e1b7", box.left+111, 325)
        self.text(f"{mask.bit_count()}/{len(COINS)}", "numbers", art.GOLD, box.right-13, 327, align="midright")
        self.text("Final reward", "label", "#d6e1b7", box.left+13, 350)
        self.text(f"{replay.reward:+.2f}", "numbers", art.GOLD, box.right-13, 352, align="midright")
        self.button(RESULT_REPLAY, "Replay", accent=False, hover=RESULT_REPLAY.collidepoint(mouse),
                    font="label")
        self.button(RESULT_NEXT, "Try Next Agent", accent=True, hover=RESULT_NEXT.collidepoint(mouse),
                    font="label")

    def key_hint(self, x, key, action, y):
        width = self.fonts["small"].size(key)[0] + 12
        pg.draw.rect(self.canvas, "#7b9863", (x, y-7, width, 15), 1, border_radius=4)
        self.text(key, "small", art.CREAM, x+width//2, y, align="center")
        self.text(action, "small", "#c9d8ad", x+width+7, y)


def main():
    if not agents.POLICIES_FILE.is_file():
        raise SystemExit("Saved policies are missing. Run main.py to train them first.")
    pg.display.init()
    pg.font.init()
    try:
        desktop_width, desktop_height = pg.display.get_desktop_sizes()[0]
        fit = min(2, (desktop_width-32)/art.WIDTH, (desktop_height-80)/art.HEIGHT)
        scale = max(0.5, int(fit * 4) / 4)
        screen = pg.display.set_mode((int(art.WIDTH * scale), int(art.HEIGHT * scale)))
        pg.display.set_caption("Treasure Trail")
        audio = GameAudio()
        replay, view, clock = Replay(audio), GameView(), pg.time.Clock()
        choice = ExplorerChoice()
        choosing = True
        time = 0.0
        while True:
            dt = min(clock.tick(60) / 1000, 0.05)
            time += dt
            for event in pg.event.get():
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    return
                if event.type == pg.KEYDOWN and event.key == pg.K_m:
                    audio.toggle(replay.playing)
                    continue
                point = None
                if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    point = tuple(int(coord / scale) for coord in event.pos)
                if choosing:
                    choosing = not choice.handle(event, point, time, audio)
                elif point is not None and CHANGE_EXPLORER.collidepoint(point):
                    replay.restart()
                    choosing = True
                else:
                    handle_playback(replay, event, point)
            mouse = tuple(int(pos / scale) for pos in pg.mouse.get_pos())
            if choosing:
                frame = view.chooser(choice, audio, time, mouse)
            else:
                replay.advance(dt)
                frame = view.scene(replay, choice, time, mouse)
            pg.transform.scale(frame, screen.get_size(), screen)
            pg.display.flip()
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
