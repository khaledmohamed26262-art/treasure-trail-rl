"""Original pixel scenery and sprites. All dimensions are logical pixels."""

from math import cos, pi, sin
from random import Random

import pygame as pg
from pygame.draw import ellipse, line, polygon, rect

from environment import MAP, SIZE

WIDTH, HEIGHT = 768, 558
BOARD_X, BOARD_Y, TILE = 60, 81, 64
GOLD, CREAM = "#f6c660", "#fff0c5"
OUTFITS = {
    "Boy": (
        ("Ember", "#b3482a", "#e96137", "#a13629", "#ecc68e"),
        ("Moss", "#6d913e", "#9db655", "#466634", "#c9c78a"),
        ("River", "#3585a5", "#62b7cb", "#275b82", "#b9dade"),
    ),
    "Girl": (
        ("Lilac", "#8660b5", "#ba8fdf", "#5d3b84", "#dcc4f2"),
        ("Teal", "#388f86", "#6ec7af", "#2f675f", "#b9e7c7"),
        ("Rose", "#b75d76", "#e38da0", "#893c59", "#f7c2bd"),
    ),
}


def cell_center(row, col):
    return BOARD_X + col * TILE + TILE // 2, BOARD_Y + row * TILE + TILE // 2


def star(surface, x, y, size, color):
    x, y = round(x), round(y)
    polygon(surface, color, [(x, y-size), (x+1, y-1), (x+size, y), (x+1, y+1),
                             (x, y+size), (x-1, y+1), (x-size, y), (x-1, y-1)])


def chest(surface, x, y):
    rect(surface, "#17291b", (x-1, y+1, 28, 22), border_radius=4)
    rect(surface, "#893d22", (x, y, 26, 21), border_radius=4)
    rect(surface, "#bc6b2b", (x+2, y+2, 22, 9), border_radius=3)
    rect(surface, "#5e2d1f", (x+1, y+12, 24, 7))
    rect(surface, "#f9bb51", (x+3, y+1, 3, 18))
    rect(surface, "#f9bb51", (x+20, y+1, 3, 18))
    rect(surface, "#ed962f", (x+1, y+10, 24, 3))
    rect(surface, "#ffdf83", (x+10, y+9, 7, 7), border_radius=1)
    rect(surface, "#633d20", (x+13, y+11, 2, 3))
    line(surface, "#ffe28d", (x+7, y+2), (x+18, y+2))
    line(surface, "#e89c42", (x+5, y+19), (x+22, y+19))


def foliage(surface, x, y, flip=1):
    line(surface, "#527b3c", (x, y), (x+20*flip, y-13), 2)
    for dx, dy, facing in [(6, -4, -1), (10, -8, 1), (16, -11, -1)]:
        a = x + dx * flip
        polygon(surface, "#77a648", [(a, y+dy), (a+7*flip, y+dy+4*facing),
                                     (a+10*flip, y+dy+2*facing), (a+6*flip, y+dy-2)])


def tuft(surface, x, y, colors):
    dark, light = colors
    polygon(surface, dark, [(x-4, y), (x-9, y-7), (x-5, y-6), (x-2, y-3),
                            (x-2, y-10), (x+1, y-8), (x+2, y-2), (x+7, y-7),
                            (x+9, y-6), (x+6, y), (x+2, y+2)])
    line(surface, light, (x-1, y-8), (x+1, y-1))
    line(surface, light, (x+7, y-6), (x+4, y-3))


def blooms(surface, x, y, forest=False):
    tuft(surface, x, y+4, ("#357d41", "#6eac44") if forest else ("#508632", "#90b54b"))
    for dx, dy in ((-5, -3), (1, -7), (6, -1)):
        rect(surface, "#ffebb2", (x+dx-2, y+dy, 5, 2))
        rect(surface, "#ffebb2", (x+dx, y+dy-2, 2, 5))
        rect(surface, "#ed9d49", (x+dx, y+dy, 2, 2))


def tree(surface, x, y, seed):
    """A layered canopy with seeded leaves and a warm split trunk."""
    ellipse(surface, "#0c2b20", (x-25, y+19, 52, 17))
    trunk = [(-7, 7), (7, 7), (7, 20), (14, 29), (6, 30), (1, 25),
             (-3, 31), (-13, 29), (-7, 23)]
    polygon(surface, "#392a20", [(x+a, y+b) for a,b in trunk])
    polygon(surface, "#a86435", [(x-4,y+12), (x+5,y+13), (x+4,y+23), (x+9,y+28),
                                 (x+5,y+28), (x,y+23), (x-3,y+28), (x-9,y+28), (x-4,y+22)])
    line(surface, "#d7904b", (x+1, y+16), (x, y+24), 2)

    rng = Random(seed)
    clumps = [(-14, 7), (13, 8), (0, 11), (-18, -2), (17, -3),
              (-14, -12), (13, -12), (-4, -20), (6, -21), (-4, -7), (7, -3)]
    for i, (dx, dy) in enumerate(clumps):
        cx, cy = x+dx, y+dy
        profile = [(-11, -4), (-7, -10), (-2, -12), (6, -11), (11, -6),
                   (13, -1), (11, 6), (5, 10), (-3, 11), (-9, 7), (-12, 2)]
        polygon(surface, "#102d23", [(cx+a, cy+b) for a,b in profile])
        main = ("#1b5132", "#276739", "#387f3b", "#4b943f")[min(i//3, 3)]
        polygon(surface, main, [(cx+round(a*.88), cy+round(b*.9)) for a,b in profile])
        for _ in range(5):
            sx, sy = cx+rng.randrange(-7, 5), cy+rng.randrange(-7, 2)
            shade = rng.choice(("#377b3c", "#569744", "#69a444", "#7cb347"))
            rect(surface, shade, (sx, sy, rng.randrange(2, 5), 2))


def rock(surface, x, y, flip=1):
    ellipse(surface, "#396033", (x-23, y+10, 47, 13))
    shapes = (
        ("#293835", [(-23,11),(-22,1),(-15,-12),(-7,-18),(5,-20),(16,-13),(23,-2),(24,12),(16,19),(-13,19)]),
        ("#666f67", [(-20,10),(-18,0),(-12,-11),(-4,-16),(5,-17),(14,-11),(20,-1),(21,11),(15,15),(-12,16)]),
        ("#a7ab90", [(-17,-1),(-10,-11),(-3,-15),(5,-16),(12,-11),(7,-4),(-3,4),(-8,5)]),
        ("#ccccac", [(-12,-8),(-4,-14),(4,-15),(7,-12),(2,-11),(-4,-5),(-8,-4)]),
        ("#8b927d", [(10,-7),(15,-10),(21,1),(20,8),(13,2),(5,5)]),
        ("#515b55", [(-19,5),(-8,10),(-4,6),(3,7),(7,16),(-12,16),(-20,11)]),
        ("#7b826e", [(-7,8),(-2,5),(4,8),(7,15),(-1,16)]),
    )
    for color, points in shapes:
        polygon(surface, color, [(x+px*flip,y+py) for px,py in points])
    rect(surface, "#5e8452", (x-15, y+10, 5, 2))
    rect(surface, "#7c9a5b", (x-12, y+9, 4, 2))


def stump(surface, x, y):
    ellipse(surface, "#365f30", (x-24, y+11, 48, 14))
    outline = [(-17,-10),(17,-10),(18,4),(23,13),(22,17),(14,18),(10,15),
               (6,22),(-1,22),(-5,17),(-12,20),(-22,17),(-23,13),(-18,6)]
    polygon(surface, "#392921", [(x+a,y+b) for a,b in outline])
    bark = [(-14,-9),(14,-10),(15,6),(20,14),(15,15),(10,12),
            (5,19),(1,19),(-4,12),(-12,17),(-19,15),(-15,7)]
    polygon(surface, "#915431", [(x+a,y+b) for a,b in bark])
    line(surface, "#c27b41", (x-10, y-4), (x-12, y+13), 3)
    line(surface, "#683821", (x+6, y-3), (x+9, y+13), 3)
    line(surface, "#b7743c", (x+1, y+1), (x+2, y+16), 2)
    ellipse(surface, "#59351f", (x-18, y-18, 36, 20))
    ellipse(surface, "#eab16a", (x-16, y-17, 32, 17))
    ellipse(surface, "#ad6c37", (x-12, y-14, 24, 11), 2)
    ellipse(surface, "#c58949", (x-6, y-11, 12, 5), 2)
    line(surface, "#ffd18a", (x-10, y-15), (x+4, y-16))


def explorer_sprite(stride, outfit):
    image = pg.Surface((30, 34), pg.SRCALPHA)
    ink = "#33271f"
    _, accent, light, dark, shirt = outfit
    polygon(image, dark, [(9,15),(2,13),(0,17),(4,18),(2,22),(10,21),(15,18)])
    line(image, light, (2,15), (9,17), 2)
    rect(image, ink, (5,15,20,15), border_radius=4)
    rect(image, "#764b2a", (6,17,7,11), border_radius=2)
    rect(image, "#c47737", (6,18,4,7))
    rect(image, "#ad6a39", (11,17,13,10), border_radius=2)
    rect(image, shirt, (14,18,8,8))
    rect(image, "#bd7745", (12,17,2,10))
    rect(image, "#dd935d", (22,21,3,5))
    rect(image, accent, (14,18,9,3))
    for x, shift in ((12, stride), (19, -stride)):
        rect(image, ink, (x,26+shift,7,7), border_radius=2)
        rect(image, "#356f68", (x,26+shift,5,4))
        rect(image, "#a27243", (x+1,30+shift,5,2))

    rect(image, ink, (10,5,15,15), border_radius=4)
    rect(image, "#d8895b", (11,9,13,10), border_radius=3)
    rect(image, "#ffce95", (14,9,9,8), border_radius=2)
    rect(image, "#f3aa76", (11,12,4,5), border_radius=1)
    rect(image, "#412c25", (17,11,2,3))
    rect(image, "#412c25", (22,11,2,3))
    rect(image, "#f1a570", (20,13,2,3))
    line(image, "#954a39", (18,16), (21,16))
    rect(image, "#fff0c1", (18,16,2,1))

    polygon(image, ink, [(5,10),(7,7),(9,6),(10,3),(14,0),(20,0),(23,2),
                         (25,6),(28,7),(29,10),(26,12),(8,13)])
    polygon(image, "#b47636", [(9,7),(12,3),(16,1),(20,1),(23,4),(24,7),(27,8),
                               (27,10),(10,11),(7,10)])
    polygon(image, "#e9ac51", [(11,6),(13,3),(16,2),(20,2),(22,4),(23,6)])
    line(image, "#ffdf8c", (14,3), (20,3))
    line(image, "#71462d", (10,7), (24,6), 2)
    line(image, "#ffcb73", (9,9), (26,8), 2)
    return image


def girl_sprite(stride, outfit):
    image = pg.Surface((30, 34), pg.SRCALPHA)
    ink, hair = "#33251f", "#75442e"
    _, jacket, light, dark, lining = outfit
    for x, shift in ((12, stride), (19, -stride)):
        rect(image, ink, (x,25+shift,7,8), border_radius=2)
        rect(image, "#394d65", (x+1,26+shift,5,4))
        rect(image, "#b77c4d", (x+1,30+shift,5,2))

    rect(image, ink, (4,15,10,13), border_radius=3)
    rect(image, "#a27045", (5,16,7,10), border_radius=2)
    rect(image, "#d3a56a", (5,17,5,3))
    rect(image, ink, (10,14,17,14), border_radius=3)
    rect(image, dark, (11,16,14,11), border_radius=2)
    rect(image, jacket, (12,16,13,9))
    line(image, light, (14,18), (14,24), 2)
    rect(image, lining, (19,17,2,7))
    rect(image, "#efad7c", (24,22,3,4), border_radius=1)
    rect(image, "#eed49b", (11,20,2,2))

    polygon(image, ink, [(7,5),(10,2),(15,1),(21,1),(25,3),(28,7),(28,12),
                         (26,15),(23,19),(11,18),(7,15),(6,10)])
    polygon(image, hair, [(8,7),(11,4),(16,2),(21,2),(25,4),(27,8),(25,12),
                         (25,15),(21,17),(12,16),(8,13)])
    rect(image, "#ecae7f", (11,8,15,10), border_radius=4)
    rect(image, "#ffce95", (15,8,10,8), border_radius=2)
    polygon(image, hair, [(8,7),(11,4),(17,3),(23,4),(26,7),(23,8),(19,6),
                         (16,9),(12,10),(11,13),(8,12)])
    line(image, "#b87549", (11,6), (17,4))
    rect(image, "#412c25", (17,10,2,3))
    rect(image, "#412c25", (23,10,2,3))
    rect(image, "#d88463", (13,13,3,2))
    line(image, "#92533d", (20,15), (22,15))

    # The alternating offsets make the side braid visible at board scale.
    for x, y in ((9,12),(8,15),(9,18),(8,21)):
        rect(image, ink, (x-1,y,6,5), border_radius=2)
        rect(image, hair, (x,y,4,4), border_radius=1)
        rect(image, "#bf8756", (x,y+1,2,1))
    rect(image, light, (8,24,4,2))
    rect(image, hair, (9,26,2,1))
    return image


def draw_explorer(surface, sprites, x, y, progress, facing, moving):
    x, y = round(x), round(y)
    ellipse(surface, "#34582e", (x-17, y+14, 34, 8))
    stride = int(progress * 8) % 3 - 1 if moving else 0
    bounce = round(abs(sin(progress * 4 * pi)) * 2) if moving else 0
    surface.blit(sprites[facing, stride], (x-23, y-30-bounce))


def draw_footprints(surface, row, col, dr, dc):
    x, y = cell_center(row, col)
    color = "#537935" if (row + col) % 2 == 0 else "#436f34"
    for offset, side in ((-10, -5), (3, 5)):
        px = x + offset * dc + side * dr
        py = y + offset * dr - side * dc
        size = (7, 4) if dc else (4, 7)
        ellipse(surface, color, (px-size[0]//2, py-size[1]//2, *size))
        rect(surface, color, (px-dc*4, py-dr*4, 2, 2))


def draw_coin(surface, x, y, time):
    y += round(sin(time*4) * 3)
    for rad, tint in [(21, "#9eaa43"), (17, "#c2ad44")]:
        ellipse(surface, tint, (x-rad, y-rad+3, 2*rad, 2*rad-6), 1)
    for i in range(4):
        angle = time*.7 + i*pi/2
        star(surface, x+cos(angle)*22, y+sin(angle)*19, 3+(i%2), "#ffc74d")
    w = round(9 + 4*abs(cos(time*2.7)))
    ellipse(surface, "#6f4623", (x-w-2, y-15, 2*w+4, 31))
    ellipse(surface, "#eea231", (x-w, y-14, 2*w, 28))
    ellipse(surface, "#fff098", (x-w+1, y-13, 2*w-2, 25), 2)
    ellipse(surface, "#ffcc4e", (x-w+4, y-9, 2*w-8, 18))
    star(surface, x, y-1, 6, "#fff0a9")
    line(surface, "#fff7be", (x-w+5, y-11), (x, y-12), 2)


def draw_portal(surface, x, y, time):
    ellipse(surface, "#376139", (x-25, y+15, 50, 11))
    ellipse(surface, "#1b3544", (x-25, y-15, 50, 38))
    ellipse(surface, "#4d7182", (x-24, y-14, 48, 31))
    ellipse(surface, "#88a3a3", (x-22, y-15, 44, 29))
    for i in range(10):
        angle = i*2*pi/10
        line(surface, "#466275", (x+round(cos(angle)*19), y+round(sin(angle)*11)),
             (x+round(cos(angle)*24), y+round(sin(angle)*15)), 2)
    for w, h, color in [(38,24,"#163e75"), (33,21,"#1a68a6"), (29,16,"#279ed2"),
                        (20,12,"#37c0e1"), (10,6,"#83e9fd")]:
        ellipse(surface, color, (x-w//2,y-h//2,w,h))
    swirl = []
    for i in range(24):
        angle = time*3 + i*.29
        swirl.append((x+round(cos(angle)*i*.65), y+round(sin(angle)*i*.36)))
    pg.draw.lines(surface, "#c6fbff", False, swirl, 1)
    for i, (dx, dy) in enumerate(((-21,-13), (13,-19), (22,-12))):
        star(surface, x+dx, y+dy+sin(time*4+i*1.6)*3, 3, "#a9effa")


def draw_portal_glow(surface, x, y, age):
    glow = pg.Surface((84, 76), pg.SRCALPHA)
    falloff = 1 - age
    for radius, opacity in ((35, 47), (29, 66), (23, 95)):
        ellipse(glow, (85, 200, 255, round(opacity * falloff)),
                (42-radius, 38-radius*3//4, 2*radius, radius*3//2))
    ring = 21 + round(17*age)
    ellipse(glow, (176, 242, 255, round(220 * falloff)),
            (42-ring, 38-ring//2, 2*ring, ring), 2)
    for i in range(6):
        angle = i * pi / 3
        star(glow, 42 + cos(angle)*ring, 38 + sin(angle)*ring*.62,
             max(1, round(4*falloff)), (183, 246, 255, round(255*falloff)))
    surface.blit(glow, (x-42, y-38))


def stone(surface, x, y, width, rng):
    rect(surface, "#182a24", (x,y+2,width,12), border_radius=3)
    rect(surface, "#586057", (x+1,y+1,width-2,10), border_radius=3)
    rect(surface, rng.choice(("#8f8b70", "#9c9274", "#a49a7d")), (x+1,y,width-2,7),
         border_radius=3)
    line(surface, "#bdb497", (x+4,y+1), (x+width-5,y+1))
    if rng.randrange(3) == 0:
        line(surface, "#66784c", (x+3,y+6), (x+7,y+6), 2)


def make_landscape():
    rng = Random(322)
    scene = pg.Surface((WIDTH, HEIGHT))
    scene.fill("#0d3226")
    rect(scene, "#123d2b", (10,55,472,435), border_radius=13)
    for _ in range(2750):
        x, y = rng.randrange(11,482), rng.randrange(55,489)
        rect(scene, rng.choice(("#16452e","#174831","#1e4c33","#10392a")),
             (x,y,rng.randrange(1,4),rng.randrange(1,3)))

    for row, values in enumerate(MAP):
        for col, tile in enumerate(values):
            x = BOARD_X + col*TILE
            y = BOARD_Y + row*TILE
            light = (row+col)%2 == 0
            base, mid, shade = (("#77a548","#82ae50","#699741") if light
                                else ("#609041","#6b9946","#53843c"))
            rect(scene, shade, (x,y,TILE,TILE))
            rect(scene, base, (x+1,y+1,TILE-2,TILE-2))
            for _ in range(64):
                dx, dy = rng.randrange(3,TILE-4), rng.randrange(3,TILE-4)
                rect(scene, rng.choice((mid, shade, base)), (x+dx,y+dy,rng.randrange(1,4),1))
            for dx, dy in ((13, 49), (47, 13)):
                tuft(scene, x+dx, y+dy, (shade, mid))
            if (row, col) in ((0, 1), (1, 4), (2, 2), (3, 0), (4, 5), (5, 2)):
                blooms(scene, x+47, y+48)
            if tile == "S":
                rect(scene, mid, (x+6,y+6,52,52), width=1, border_radius=8)
            if tile == "R":
                rock(scene, x+33, y+32, 1 if (row+col)%2 == 0 else -1)
            if tile == "T":
                stump(scene, x+33, y+31)

    board = pg.Rect(BOARD_X-9, BOARD_Y-9, SIZE*TILE+18, SIZE*TILE+18)
    rect(scene, "#1a2e23", board.inflate(5,5), 3, border_radius=10)
    for x in range(board.left, board.right, 21):
        width = min(21, board.right-x)
        if width >= 5:
            stone(scene, x, board.top-1, width, rng)
            stone(scene, x, board.bottom-6, width, rng)
    for y in range(board.top+12, board.bottom-9, 17):
        for x in (board.left, board.right-8):
            rect(scene, "#323e33", (x,y,9,17), border_radius=2)
            rect(scene, "#8d886f", (x+1,y,7,15), border_radius=2)
            line(scene, "#a9a184", (x+2,y+2), (x+6,y+2))
    for i, (x,y) in enumerate(((31,103),(471,100),(31,206),(475,203),
                               (31,308),(471,305),(31,412),(475,409))):
        canopy = pg.Surface((64, 70), pg.SRCALPHA)
        tree(canopy, 32, 34, 40+i)
        if i % 2 == 0:
            canopy = pg.transform.scale(canopy, (51, 59))
        scene.blit(canopy, (x-canopy.get_width()//2, y-canopy.get_height()//2))
    for x,y in ((28,145),(26,249),(465,247),(465,140),(30,351),(469,349),(24,463),(469,458)):
        blooms(scene,x,y,forest=True)
    for x,y in ((44,163),(24,267),(465,157),(474,272),(13,372),(486,370),
                (19,70),(463,64),(35,479),(480,477)):
        tuft(scene,x,y,("#32693b","#699847"))
    return scene


def explorer_atlas(character, outfit_index):
    sprite = explorer_sprite if character == "Boy" else girl_sprite
    outfit = OUTFITS[character][outfit_index]
    return {(facing, stride): pg.transform.flip(pg.transform.scale(sprite(stride, outfit),
                            (46, 52)), facing < 0, False)
            for facing in (-1, 1) for stride in (-1, 0, 1)}


def explorer_menu_background():
    rng = Random(610)
    scene = pg.Surface((WIDTH, HEIGHT))
    scene.fill("#0d3226")
    rect(scene, "#123d2b", (14, 58, WIDTH-28, HEIGHT-72), border_radius=15)
    for _ in range(1400):
        x, y = rng.randrange(17, WIDTH-17), rng.randrange(59, HEIGHT-16)
        rect(scene, rng.choice(("#16452e", "#174831", "#1e4c33", "#10392a")),
             (x, y, rng.randrange(1,4), rng.randrange(1,3)))
    for index, (x, y) in enumerate(((57,141), (707,140), (49,274), (718,277),
                                    (61,419), (708,419))):
        tree(scene, x, y, 86+index)
        blooms(scene, x-7, y+48, forest=True)
        tuft(scene, x+17, y+67, ("#32693b", "#699847"))
    return scene
