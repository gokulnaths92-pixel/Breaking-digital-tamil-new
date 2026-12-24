#!/usr/bin/env python3
"""Vector redraw of the reference reel's characters (thatha, patti, boy, anna).

Same proportions, colours and sizes as the reference, but drawn cleanly so the outlines are sharp.
    python3 mythbuster/characters.py      # writes assets/characters/*.png
"""
import os

import art
from art import Pen

art.SS = 4  # extra supersampling for crisp edges

SKIN = (142, 86, 56)
SKIN_D = (118, 70, 44)
INK = (34, 22, 14)
MOUTH = (92, 42, 22)
SHOE = (68, 38, 20)
WHITE_HAIR = (238, 235, 231)
TEAL = (16, 118, 111)
MAROON = (141, 42, 57)
GOLD = (222, 163, 35)
SHIRT_W = (246, 242, 234)
VESHTI = (252, 251, 244)
FOLD = (226, 224, 218)
HAIR = (29, 20, 12)
ORANGE = (251, 110, 21)
ORANGE_D = (214, 86, 12)
BLUE = (36, 98, 235)
BLUE_D = (26, 74, 190)


def _eyes(p, lx, rx, y, r):
    p.circle(lx, y, r, fill=INK)
    p.circle(rx, y, r, fill=INK)


def _brow(p, x0, x1, y, w=4):
    p.arc((x0, y, x1, y + (x1 - x0) * 0.6), 200, 340, INK, w)


def _arm(p, top, hand, w, hr, sleeve=None):
    p.line([top, hand], SKIN, w)
    p.circle(hand[0], hand[1], hr, fill=SKIN)


def patti():
    p = Pen(227, 617)
    # feet
    p.ellipse((40, 598, 110, 617), fill=SHOE)
    p.ellipse((114, 598, 184, 617), fill=SHOE)
    # saree skirt
    p.poly([(36, 262), (190, 262), (213, 600), (12, 600)], fill=MAROON)
    p.rect((11, 565, 214, 588), fill=GOLD)
    # arms (beside the skirt, under the sleeves)
    _arm(p, (27, 250), (21, 402), 22, 19)
    _arm(p, (199, 250), (205, 404), 22, 19)
    # neck + blouse
    p.rect((95, 160, 131, 205), fill=SKIN)
    p.rect((14, 194, 212, 266), fill=TEAL, r=26)
    p.rect((36, 230, 190, 270), fill=TEAL)
    # pallu over the left shoulder
    p.poly([(150, 194), (162, 194), (28, 512), (18, 506)], fill=MAROON)
    p.poly([(163, 194), (166, 194), (34, 515), (30, 513)], fill=GOLD)
    p.poly([(170, 196), (186, 202), (54, 530), (36, 520)], fill=GOLD)
    # head
    p.circle(42, 122, 10, fill=SKIN)
    p.circle(184, 122, 10, fill=SKIN)
    p.ellipse((48, 22, 178, 160), fill=WHITE_HAIR)               # onion-shaped hair
    p.poly([(66, 46), (100, 12), (113, 4), (126, 12), (160, 46)], fill=WHITE_HAIR)
    p.circle(113, 10, 9, fill=WHITE_HAIR)
    p.circle(152, 22, 7, fill=GOLD)                             # flower
    p.ellipse((44, 60, 182, 182), fill=SKIN)
    p.line([(113, 28), (113, 52)], (170, 164, 160), 3)          # hair parting
    p.circle(113, 70, 7, fill=(228, 40, 40))                    # kumkum
    _brow(p, 74, 102, 84)
    _brow(p, 124, 152, 84)
    for cx in (89, 137):                                        # glasses
        p.circle(cx, 106, 17, fill=(166, 110, 80))
        p.circle(cx, 106, 17, outline=(70, 50, 46), width=4)
        p.circle(cx, 107, 6, fill=(62, 46, 42))
    p.line([(106, 104), (120, 104)], (70, 50, 46), 3)
    p.arc((94, 124, 132, 150), 30, 150, MOUTH, 4)
    return p.img()


def thatha():
    p = Pen(211, 580)
    p.ellipse((44, 562, 104, 580), fill=SHOE)
    p.ellipse((106, 562, 166, 580), fill=SHOE)
    _arm(p, (22, 250), (22, 366), 20, 20)
    _arm(p, (190, 250), (190, 366), 20, 19)
    # veshti
    p.rect((32, 345, 180, 570), fill=VESHTI)
    p.rect((93, 362, 99, 558), fill=FOLD)
    # neck + shirt
    p.rect((88, 128, 125, 160), fill=SKIN)
    p.rect((16, 150, 196, 258), fill=SHIRT_W, r=26)
    p.rect((30, 150, 182, 362), fill=SHIRT_W, r=34)
    p.rect((30, 150, 182, 300), fill=SHIRT_W)
    p.line([(95, 156), (106, 178), (117, 156)], (214, 211, 204), 3)
    p.circle(106, 202, 4, fill=(214, 211, 204))
    p.circle(106, 236, 4, fill=(214, 211, 204))
    # angavastram sash
    p.poly([(34, 166), (52, 150), (176, 338), (158, 354)], fill=TEAL)
    # head
    p.circle(38, 72, 10, fill=SKIN)
    p.circle(178, 72, 10, fill=SKIN)
    p.ellipse((40, 6, 176, 140), fill=SKIN)
    p.rect((40, 26, 50, 78), fill=WHITE_HAIR, r=5)              # side hair
    p.rect((166, 26, 176, 78), fill=WHITE_HAIR, r=5)
    for y in (8, 15, 22):                                       # vibhuti
        p.rect((82, y, 134, y + 3.5), fill=(250, 250, 250), r=2)
    p.circle(107, 17, 5, fill=(228, 40, 40))
    _brow(p, 70, 96, 36)
    _brow(p, 116, 142, 36)
    _eyes(p, 84, 129, 60, 7)
    p.d.chord([48 * art.SS, 20 * art.SS, 166 * art.SS, 148 * art.SS], 8, 172, fill=WHITE_HAIR)  # beard
    p.ellipse((80, 86, 134, 114), fill=SKIN)
    p.ellipse((80, 79, 108, 94), fill=WHITE_HAIR)               # mustache
    p.ellipse((106, 79, 134, 94), fill=WHITE_HAIR)
    p.arc((90, 92, 124, 110), 30, 150, MOUTH, 4)
    return p.img()


def boy():
    p = Pen(189, 363)
    p.ellipse((63, 346, 93, 363), fill=SHOE)
    p.ellipse((97, 346, 127, 363), fill=SHOE)
    p.rect((66, 288, 84, 352), fill=SKIN)
    p.rect((100, 288, 118, 352), fill=SKIN)
    _arm(p, (36, 160), (18, 224), 15, 13)
    _arm(p, (150, 160), (166, 224), 15, 12)
    p.rect((50, 220, 133, 292), fill=TEAL)
    p.rect((90, 268, 93, 292), fill=(8, 96, 90))
    p.rect((80, 104, 102, 128), fill=SKIN)
    p.rect((28, 104, 154, 166), fill=ORANGE, r=14)
    p.rect((48, 104, 134, 228), fill=ORANGE, r=20)
    p.rect((48, 104, 134, 180), fill=ORANGE)
    p.line([(84, 110), (91, 122), (98, 110)], ORANGE_D, 2.5)
    p.circle(91, 134, 3, fill=ORANGE_D)
    p.circle(91, 154, 3, fill=ORANGE_D)
    p.circle(50, 60, 8, fill=SKIN)
    p.circle(132, 60, 8, fill=SKIN)
    p.ellipse((49, 3, 133, 92), fill=HAIR)
    p.ellipse((52, 26, 130, 116), fill=SKIN)
    p.d.chord([49 * art.SS, 3 * art.SS, 133 * art.SS, 70 * art.SS], 180, 360, fill=HAIR)
    p.poly([(60, 36), (100, 30), (60, 52)], fill=HAIR)           # side fringe
    _brow(p, 70, 86, 40, 2.5)
    _brow(p, 96, 112, 40, 2.5)
    _eyes(p, 78, 104, 52, 4)
    p.line([(83, 74), (99, 74)], MOUTH, 2.5)
    return p.img()


def anna(mood="happy"):
    p = Pen(302, 613)
    p.ellipse((84, 584, 148, 613), fill=SHOE)
    p.ellipse((154, 584, 218, 613), fill=SHOE)
    p.rect((80, 360, 222, 590), fill=VESHTI)
    p.rect((80, 578, 222, 588), fill=GOLD)
    p.rect((138, 380, 145, 576), fill=FOLD)
    _arm(p, (66, 268), (28, 368), 26, 20)
    _arm(p, (236, 268), (274, 368), 26, 20)
    p.rect((134, 150, 170, 190), fill=SKIN)
    p.rect((46, 168, 256, 278), fill=BLUE, r=26)
    p.rect((80, 168, 222, 384), fill=BLUE, r=34)
    p.rect((80, 168, 222, 320), fill=BLUE)
    p.line([(138, 182), (151, 206), (164, 182)], BLUE_D, 3)
    p.circle(151, 224, 4.5, fill=BLUE_D)
    p.circle(151, 260, 4.5, fill=BLUE_D)
    # hair (with a little at the back of the neck), head
    p.ellipse((74, 2, 226, 150), fill=HAIR)
    p.circle(80, 98, 12, fill=SKIN)
    p.circle(222, 98, 12, fill=SKIN)
    p.ellipse((82, 34, 220, 164), fill=SKIN)
    p.d.chord([76 * art.SS, 4 * art.SS, 224 * art.SS, 110 * art.SS], 180, 360, fill=HAIR)
    p.poly([(84, 54), (150, 44), (216, 54), (216, 70), (150, 54), (84, 70)], fill=HAIR)
    if mood == "sad":
        p.line([(112, 70), (142, 62)], INK, 4)
        p.line([(160, 62), (190, 70)], INK, 4)
        _eyes(p, 129, 174, 90, 6)
        p.circle(118, 104, 5, fill=(120, 196, 240))
        p.ellipse((126, 106, 153, 120), fill=HAIR)
        p.ellipse((149, 106, 176, 120), fill=HAIR)
        p.arc((134, 126, 168, 144), 210, 330, MOUTH, 4)
    else:
        _brow(p, 114, 142, 64)
        _brow(p, 160, 188, 64)
        _eyes(p, 129, 174, 88, 7)
        p.ellipse((126, 104, 153, 118), fill=HAIR)                  # mustache
        p.ellipse((149, 104, 176, 118), fill=HAIR)
        p.arc((132, 112, 170, 134), 30, 150, MOUTH, 4)
    return p.img()


PURPLE, PURPLE_D, PANTS = (124, 74, 176), (96, 54, 140), (52, 56, 72)


def friend():
    """The 'cobra-like' friend: purple shirt, trousers, side-parted hair, half-lidded smug look."""
    p = Pen(302, 613)
    p.ellipse((88, 588, 148, 613), fill=(30, 30, 36))
    p.ellipse((154, 588, 214, 613), fill=(30, 30, 36))
    p.rect((86, 360, 148, 596), fill=PANTS)
    p.rect((154, 360, 216, 596), fill=PANTS)
    p.rect((86, 360, 216, 420), fill=PANTS)
    _arm(p, (66, 268), (34, 370), 26, 20)
    _arm(p, (236, 268), (268, 370), 26, 20)
    p.rect((134, 150, 170, 190), fill=SKIN)
    p.rect((46, 168, 256, 278), fill=PURPLE, r=26)
    p.rect((82, 168, 220, 384), fill=PURPLE, r=30)
    p.rect((82, 168, 220, 320), fill=PURPLE)
    p.poly([(132, 170), (151, 210), (170, 170)], fill=(240, 236, 228))  # collar
    p.line([(151, 210), (151, 380)], PURPLE_D, 3)
    p.rect((82, 372, 220, 388), fill=(40, 30, 30))                     # belt
    p.rect((140, 372, 162, 388), fill=GOLD)
    p.circle(82, 98, 12, fill=SKIN)
    p.circle(220, 98, 12, fill=SKIN)
    p.ellipse((84, 30, 218, 166), fill=SKIN)
    p.d.chord([80 * art.SS, 8 * art.SS, 222 * art.SS, 104 * art.SS], 180, 360, fill=HAIR)  # side-parted hair
    p.poly([(82, 58), (120, 28), (190, 22), (222, 52), (222, 66), (128, 52), (84, 76)], fill=HAIR)
    p.line([(112, 76), (142, 72)], INK, 4)
    p.line([(160, 72), (190, 76)], INK, 4)
    for x in (128, 174):                                   # half-lidded eyes
        p.circle(x, 92, 7, fill=INK)
        p.rect((x - 10, 80, x + 10, 91), fill=SKIN)
        p.line([(x - 10, 91), (x + 10, 91)], INK, 3)
    p.arc((140, 112, 178, 130), 10, 120, MOUTH, 4)         # smirk
    return p.img()


LUNGI, LUNGI_D, TOWEL, BEARD = (64, 110, 84), (40, 78, 58), (236, 226, 200), (40, 30, 28)


def stranger(mood="stern"):
    """Rough-looking man: beard, messy hair, checked lungi, towel on the shoulder, banian."""
    p = Pen(302, 613)
    p.ellipse((84, 588, 146, 613), fill=(70, 50, 40))
    p.ellipse((156, 588, 218, 613), fill=(70, 50, 40))
    p.rect((112, 520, 136, 592), fill=SKIN_D if "SKIN_D" in globals() else (120, 74, 50))
    p.rect((166, 520, 190, 592), fill=SKIN_D if "SKIN_D" in globals() else (120, 74, 50))
    p.rect((78, 350, 224, 540), fill=LUNGI)
    for x in range(78, 224, 24):
        p.rect((x, 350, x + 8, 540), fill=LUNGI_D)
    for y in range(358, 540, 26):
        p.rect((78, y, 224, y + 7), fill=LUNGI_D)
    p.rect((78, 344, 224, 362), fill=LUNGI)
    _arm(p, (64, 262), (26, 372), 30, 22)
    _arm(p, (238, 262), (276, 372), 30, 22)
    p.rect((132, 148, 172, 192), fill=SKIN)
    p.rect((56, 170, 246, 290), fill=(232, 232, 226), r=30)   # banian
    p.rect((86, 170, 216, 360), fill=(232, 232, 226), r=26)
    p.rect((86, 170, 216, 320), fill=(232, 232, 226))
    p.ellipse((116, 166, 188, 214), fill=SKIN)
    p.poly([(60, 176), (126, 168), (220, 300), (196, 326), (92, 214), (56, 220)], fill=TOWEL)  # towel
    for k in range(3):
        p.line([(80 + k * 20, 180 + k * 6), (150 + k * 22, 270 + k * 8)], (210, 120, 90), 3)
    # head: messy hair, thick beard
    p.ellipse((72, 0, 230, 140), fill=HAIR)
    for x in range(78, 230, 22):
        p.poly([(x, 40), (x + 12, -6), (x + 22, 40)], fill=HAIR)
    p.circle(80, 98, 13, fill=SKIN)
    p.circle(222, 98, 13, fill=SKIN)
    p.ellipse((82, 34, 220, 164), fill=SKIN)
    p.poly([(84, 60), (150, 46), (218, 60), (218, 76), (150, 60), (84, 76)], fill=HAIR)
    p.d.chord([84 * art.SS, 70 * art.SS, 218 * art.SS, 196 * art.SS], 0, 180, fill=BEARD)
    p.ellipse((120, 100, 182, 124), fill=BEARD)
    if mood == "kind":
        p.arc((118, 58, 144, 74), 200, 340, INK, 5)
        p.arc((160, 58, 186, 74), 200, 340, INK, 5)
        p.arc((112, 74, 142, 98), 200, 340, INK, 4)
        p.arc((160, 74, 190, 98), 200, 340, INK, 4)
        p.ellipse((128, 124, 176, 146), fill=(240, 240, 236))
        p.arc((128, 118, 176, 148), 20, 160, MOUTH, 4)
    else:
        p.line([(112, 70), (144, 78)], INK, 7)
        p.line([(160, 78), (192, 70)], INK, 7)
        _eyes(p, 129, 174, 90, 6)
        p.line([(136, 136), (168, 136)], MOUTH, 4)
    return p.img()


CHARACTERS = {"stranger": stranger, "stranger_kind": lambda: stranger("kind"), "thatha": thatha, "patti": patti, "boy": boy, "anna": anna,
              "anna_sad": lambda: anna("sad"), "friend": friend}

if __name__ == "__main__":
    out = os.path.join(art.ROOT, "assets", "characters")
    os.makedirs(out, exist_ok=True)
    for name, fn in CHARACTERS.items():
        fn().save(os.path.join(out, name + ".png"))
        print("wrote", name)
