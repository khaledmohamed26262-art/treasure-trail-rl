"""Windows demo of three independently simulated forest explorers."""

from functools import lru_cache
from random import Random

import numpy as np
import pygame as pg

import agents
import art
from audio import GameAudio
from chooser import ExplorerChoice, GameView
from environment import COINS, DEFEAT_COST, DIRECTIONS, GOAL, GOAL_BONUS, MAP, SIZE, STEP_COST, decode
from experiment import CONDITIONS, FROZEN
from replay import Demo

W, H = 1280, 744
SINGLE_TILE, COMPARE_TILE = 46, 33
CREAM, GOLD = art.CREAM, art.GOLD
PANEL, EDGE = "#12392a", "#648b59"
SINGLE = pg.Rect(18,61,134,33)
COMPARE = pg.Rect(160,61,147,33)
FILTERS = [pg.Rect(18+182*i,105,172,33) for i in range(4)]
SEED = pg.Rect(760,105,142,33)
PLAY = pg.Rect(702,61,126,33)
RESTART = pg.Rect(836,61,120,33)
NEW_START = pg.Rect(964,61,124,33)
EXPLORER = pg.Rect(1096,61,165,33)
SOUND = pg.Rect(1120,105,141,33)
AGENT_BUTTONS = [pg.Rect(682,230+i*47,230,36) for i in range(3)]


@lru_cache(maxsize=16)
def prop(tile, unit):
    layer = pg.Surface((64,64),pg.SRCALPHA)
    if tile == "R":
        art.rock(layer,32,31)
    elif tile == "T":
        art.stump(layer,32,31)
    else:
        pg.draw.rect(layer,"#382527",(2,12,60,43),border_radius=6)
        pg.draw.rect(layer,"#dc7556",(4,14,56,39),width=4,border_radius=5)
        for x in (10,26,42):
            pg.draw.polygon(layer,"#ffcfab",[(x,46),(x+7,19),(x+13,46)])
            pg.draw.line(layer,"#fff4d6",(x+7,21),(x+3,40),2)
    return pg.transform.scale(layer,(unit,unit))


@lru_cache(maxsize=2)
def terrain(unit):
    layer = pg.Surface((SIZE*unit,SIZE*unit))
    rng = Random(42)
    for r, line in enumerate(MAP):
        for c,tile in enumerate(line):
            x,y = c*unit,r*unit
            light = (r+c)%2
            layer.fill(("#6e994e","#81a95b")[light],(x,y,unit,unit))
            pg.draw.line(layer,"#648446",(x,y+unit-1),(x+unit-1,y+unit-1))
            for _ in range(5):
                px,py=x+rng.randrange(3,unit-3),y+rng.randrange(3,unit-3)
                pg.draw.line(layer,"#90b369",(px,py),(px+1,py))
            if tile in "RT^":
                layer.blit(prop(tile,unit),(x,y))
    return layer


class View(GameView):
    def __init__(self):
        # Retain the V3 chooser and its prebuilt outfit previews.
        super().__init__()
        self.screen = pg.Surface((W,H))
        self.fonts["tiny"] = pg.font.SysFont("segoeui,dejavusans,arial",12,bold=True)
        self.avatars = {
            (key, frame, unit):pg.transform.scale(sprite,(round(unit*.90),unit))
            for key,atlas in self.explorers.items() for frame,sprite in atlas.items()
            for unit in (COMPARE_TILE,SINGLE_TILE)
        }

    def chooser_screen(self, choice, audio, time, point):
        # Center the original chooser inside the larger comparison window.
        self.canvas = self.menu_canvas
        self.chooser(choice,audio,time,point)
        self.screen.fill("#0b281e")
        self.screen.blit(self.canvas, MENU_OFFSET)
        return self.screen

    def draw(self,demo,choice,time,mouse):
        self.canvas = self.screen
        self.canvas.fill("#0b2e22")
        art.chest(self.canvas,20,17)
        self.text("Treasure Trail", "title",CREAM,58,28)
        self.text("12 × 12 forest","label","#a3bd8b",339,31)
        self.button(SINGLE,"Single Agent",accent=not demo.compare,hover=SINGLE.collidepoint(mouse))
        self.button(COMPARE,"Compare Agents",accent=demo.compare,hover=COMPARE.collidepoint(mouse))
        label = "Pause" if demo.playing else "Run All" if demo.compare else "Play"
        if all(run.env.outcome for run in demo.active):
            label = "Finished"
        self.button(PLAY,label,accent=label!="Finished",hover=PLAY.collidepoint(mouse))
        for rect, text in ((RESTART,"Restart"),(NEW_START,"New Start"),(EXPLORER,"Change Explorer"),
                           (SEED,f"Seed {demo.seed}  ›"),(SOUND,"Sound unavailable" if not demo.audio.available
                                                     else "Sound on" if demo.audio.enabled else "Sound off")):
            self.button(rect,text,accent=False,hover=rect.collidepoint(mouse),font="label")
        for box,name in zip(FILTERS,CONDITIONS):
            self.button(box,name,accent=demo.label==name,hover=box.collidepoint(mouse),font="label")
        coin = CONDITIONS[demo.label]["coin_bonus"]
        self.text(f"Coin +{coin}   •   Exit +{GOAL_BONUS}", "label",GOLD,922,121)
        if demo.compare:
            for i,run in enumerate(demo.runners):
                x = 18+420*i
                self.panel(pg.Rect(x,149,404,549),PANEL,EDGE)
                self.text(agents.METHODS[i],"heading",CREAM,x+11,170)
                self.board(demo,run,choice,time,x+4,190,COMPARE_TILE)
                self.stats(run,x+12,606)
                self.status(run,x+12,657)
        else:
            self.panel(pg.Rect(18,149,568,568),PANEL,EDGE)
            runner = demo.runners[demo.selected]
            self.board(demo,runner,choice,time,26,157,SINGLE_TILE)
            self.panel(pg.Rect(606,149,655,568),PANEL,EDGE)
            self.text("Agent","heading",CREAM,683,190)
            for i,box in enumerate(AGENT_BUTTONS):
                self.button(box,agents.METHODS[i],accent=i==demo.selected,hover=box.collidepoint(mouse))
            self.stats(runner,683,421)
            self.status(runner,683,485)
            self.text(f"Step {STEP_COST:+g}   •   Trap −1 heart on entry   •   Defeat {DEFEAT_COST:+g}",
                      "label","#b9cda4",683,651)
            self.text(f"Start row {demo.start[0]} / col {demo.start[1]}","small",CREAM,683,681)
        footer_y = 728
        hints = (("Space","Play / pause"),("N","Step"),("T","Trail on" if demo.show_trails else "Trail off"),
                 ("R","Restart"),("M","Mute"),("Esc","Quit"))
        for x,(keycap,name) in zip((27,227,369,518,688,850),hints):
            self.key_hint(x,keycap,name,footer_y)
        if demo.compare:
            self.text(f"Shared start ({demo.start[0]}, {demo.start[1]}) • cap {agents.CAP}",
                      "label","#b9cda4",1257,725,align="midright")
        return self.screen

    def stats(self,run,x,y):
        env=run.env
        _,_,mask,hp=decode(env.state)
        self.text(f"Steps {env.steps:03d}/{env.cap}     Coins {mask.bit_count()}/2",
                  "label",CREAM,x,y)
        for i in range(3):
            left=x+205+i*19
            pg.draw.polygon(self.canvas,"#f78c87" if i<hp else "#626956",
                            [(left,y-5),(left+3,y-8),(left+7,y-5),(left+11,y-8),
                             (left+14,y-5),(left+14,y),(left+7,y+7),(left,y)])
        self.text(f"{hp}/3","small",CREAM,x+267,y)
        self.text(f"Reward {env.reward:+.2f}","numbers",GOLD,x,y+24)

    def status(self,run,x,y):
        if run.env.outcome:
            color = "#a3e0a9" if run.env.outcome=="Portal reached" else "#ffc2a2"
            self.text(run.env.outcome,"result",color,x,y)
        elif run.effect and run.effect_step.damage:
            self.text("Spike hit   −1 heart","label","#ffc2a2",x,y)
        if run.last_slip:
            step = run.last_slip
            self.text(f"Intended {DIRECTIONS[step.intended]}  →  Executed {DIRECTIONS[step.executed]}",
                      "small","#ffda9b",x,y+23)

    def board(self,demo,run,choice,time,x,y,unit):
        self.canvas.blit(terrain(unit),(x,y))
        def center(r,c):
            return round(x+(c+.5)*unit),round(y+(r+.5)*unit)
        if demo.show_trails:
            for r,c in run.trail:
                px,py=center(r,c)
                radius=max(2,unit//11)
                for side in (-1,1):
                    tx=px+side*radius
                    ty=py+side*radius
                    pg.draw.ellipse(self.canvas,"#2f5039",(tx-radius,ty-radius,radius*2,radius*3))
        sr,sc=demo.start
        start_box=pg.Rect(x+sc*unit+1,y+sr*unit+1,unit-2,unit-2)
        pg.draw.rect(self.canvas,"#3c432a",start_box,4)
        pg.draw.rect(self.canvas,GOLD,start_box,2)
        row,col,mask,_=decode(run.env.state)
        for i,cell in enumerate(COINS):
            if not mask & (1<<i):
                self.icon(art.draw_coin,center(*cell),unit,time+i*.35)
        self.icon(art.draw_portal,center(*GOAL),unit,time)
        phase = min(1,demo.progress)
        if run.pending:
            r,c=decode(run.pending.state)[:2]
            row += (r-row)*phase
            col += (c-col)*phase
        stride = int(phase*8)%3-1 if run.pending else 0
        key=(choice.character,choice.outfits[choice.character])
        sprite=self.avatars[key,(run.facing,stride),unit]
        point=center(row,col)
        self.canvas.blit(sprite,sprite.get_rect(center=point))
        if run.effect and run.effect_step:
            step=run.effect_step
            label = f"+{CONDITIONS[demo.label]['coin_bonus']}" if step.coins else "−1 HP"
            self.text(label,"tiny",GOLD if step.coins else "#ffb78d",point[0],
                      point[1]-unit//2-round(12*(1-run.effect/.48)),align="center")

    def icon(self,draw,center,unit,time):
        layer=pg.Surface((64,64),pg.SRCALPHA)
        draw(layer,32,32,time)
        extent=round(unit*1.18)
        layer=pg.transform.scale(layer,(extent,extent))
        self.canvas.blit(layer,layer.get_rect(center=center))


MENU_OFFSET = ((W-art.WIDTH)//2,(H-art.HEIGHT)//2)


def control(demo,event,point):
    if event.type == pg.KEYDOWN:
        if event.key == pg.K_SPACE: demo.toggle()
        elif event.key == pg.K_n: demo.single_step()
        elif event.key == pg.K_r: demo.restart()
        elif event.key == pg.K_t: demo.show_trails = not demo.show_trails
        elif event.key in (pg.K_1,pg.K_2,pg.K_3) and not demo.compare:
            demo.selected = event.key-pg.K_1
            demo.restart()
    if point is None:
        return
    if SINGLE.collidepoint(point) or COMPARE.collidepoint(point):
        compare=COMPARE.collidepoint(point)
        if compare!=demo.compare:
            demo.compare=compare
            demo.restart()
    elif PLAY.collidepoint(point): demo.toggle()
    elif NEW_START.collidepoint(point): demo.new_start()
    elif RESTART.collidepoint(point): demo.restart()
    elif SOUND.collidepoint(point): demo.audio.toggle(demo.playing)
    elif SEED.collidepoint(point):
        demo.seed=agents.SEEDS[(agents.SEEDS.index(demo.seed)+1)%len(agents.SEEDS)]
        demo.restart()
    for box,label in zip(FILTERS,CONDITIONS):
        if box.collidepoint(point): demo.condition(label)
    if not demo.compare:
        for i,box in enumerate(AGENT_BUTTONS):
            if box.collidepoint(point):
                demo.selected=i
                demo.restart()


def main():
    pg.display.init()
    pg.font.init()
    try:
        desktop_width,desktop_height=pg.display.get_desktop_sizes()[0]
        scale=min(1,(desktop_width-24)/W,(desktop_height-84)/H)
        screen=pg.display.set_mode((round(W*scale),round(H*scale)))
        pg.display.set_caption("Treasure Trail | 12 × 12")
        audio,view,choice=GameAudio(),View(),ExplorerChoice()
        view.menu_canvas=view.canvas
        with np.load(FROZEN,allow_pickle=False) as tables:
            demo=Demo(dict(tables),audio)
        choosing=True
        clock,time=pg.time.Clock(),0
        while True:
            dt=min(clock.tick(60)/1000,.05)
            time+=dt
            osc=lambda point:tuple(round(pos/scale) for pos in point)
            for event in pg.event.get():
                if event.type==pg.QUIT or (event.type==pg.KEYDOWN and event.key==pg.K_ESCAPE):
                    return
                if event.type==pg.KEYDOWN and event.key==pg.K_m:
                    audio.toggle(demo.playing)
                    continue
                point=osc(event.pos) if event.type==pg.MOUSEBUTTONDOWN and event.button==1 else None
                if choosing:
                    local=None if point is None else tuple(a-b for a,b in zip(point,MENU_OFFSET))
                    choosing=not choice.handle(event,local,time,audio)
                elif point is not None and EXPLORER.collidepoint(point):
                    demo.restart()
                    choosing=True
                else:
                    control(demo,event,point)
            mouse=osc(pg.mouse.get_pos())
            if choosing:
                frame=view.chooser_screen(choice,audio,time,tuple(a-b for a,b in zip(mouse,MENU_OFFSET)))
            else:
                demo.update(dt)
                frame=view.draw(demo,choice,time,mouse)
            pg.transform.scale(frame,screen.get_size(),screen)
            pg.display.flip()
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
