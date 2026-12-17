#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Draws one caption-free cartoon with PIL at 3x supersample and writes
/output/entry.png (1024x1024): a frantic little twin-bell alarm clock
screaming through a megaphone and crashing a cymbal at a huge orange cat
that is blissfully, impossibly asleep. No text anywhere in the picture.
Deterministic, no network, read-only repo, only the output folder writable.
"""

import math
import os
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

SS = 3  # supersample factor
W = H = 1024

# palette
INK = (74, 44, 42)
WALL_TOP = (38, 92, 110)
WALL_BOT = (120, 178, 178)
FLOOR = (146, 96, 70)
FLOOR_DK = (122, 78, 56)
RUG = (214, 96, 96)
RUG_RING = (240, 178, 120)
SUN = (255, 205, 84)
SKY = (255, 226, 160)
RED = (216, 54, 54)
RED_DK = (168, 34, 40)
CREAM = (255, 246, 224)
GOLD = (245, 178, 52)
GOLD_DK = (198, 132, 30)
CAT = (244, 140, 44)
CAT_DK = (214, 104, 28)
CAT_LT = (255, 214, 160)
PINK = (248, 150, 160)
TEAL = (46, 140, 150)
WHITE = (255, 255, 255)


def s(v):
    return v * SS


def box(cx, cy, rx, ry):
    return [s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)]


def blob_points(cx, cy, rx, ry, rot=0.0, wobble=0.0, seed=0.0, n=72):
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        t = 2 * math.pi * i / n
        w = 1.0 + wobble * math.sin(3 * t + seed)
        x, y = rx * w * math.cos(t), ry * w * math.sin(t)
        pts.append((s(cx + x * cr - y * sr), s(cy + x * sr + y * cr)))
    return pts


def blob(d, cx, cy, rx, ry, fill, rot=0.0, wobble=0.0, seed=0.0,
         outline=INK, width=7):
    pts = blob_points(cx, cy, rx, ry, rot, wobble, seed)
    d.polygon(pts, fill=fill)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=s(width), joint="curve")


def ellipse(d, cx, cy, rx, ry, fill, outline=INK, width=7):
    d.ellipse(box(cx, cy, rx, ry), fill=fill,
              outline=outline, width=s(width) if outline else 1)


def capsule(d, x1, y1, x2, y2, width, fill, outline=INK, ow=6):
    if outline:
        d.line([s(x1), s(y1), s(x2), s(y2)], fill=outline, width=s(width + ow * 2))
        for x, y in ((x1, y1), (x2, y2)):
            r = (width + ow * 2) / 2
            d.ellipse(box(x, y, r, r), fill=outline)
    d.line([s(x1), s(y1), s(x2), s(y2)], fill=fill, width=s(width))
    for x, y in ((x1, y1), (x2, y2)):
        r = width / 2
        d.ellipse(box(x, y, r, r), fill=fill)


def arc(d, cx, cy, rx, ry, a0, a1, fill=INK, width=7):
    d.arc(box(cx, cy, rx, ry), a0, a1, fill=fill, width=s(width))


def poly(d, pts, fill, outline=INK, width=7):
    p = [(s(x), s(y)) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=s(width), joint="curve")


def drop(d, cx, cy, r, fill=(140, 210, 240)):
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x = r * math.sin(t) * (0.72 + 0.28 * math.cos(t))
        y = -r * math.cos(t) * 1.25
        pts.append((s(cx + x), s(cy + y)))
    d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=INK, width=s(4), joint="curve")


def star(d, cx, cy, r, fill=SUN):
    pts = []
    for i in range(8):
        t = math.pi * i / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.38
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    poly(d, pts, fill, outline=INK, width=4)


def background(d, img):
    # wall gradient
    px = img.load()
    for y in range(s(760)):
        t = y / s(760)
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        d.line([(0, y), (s(W), y)], fill=c)
    # floor
    d.rectangle([0, s(760), s(W), s(H)], fill=FLOOR)
    for i, y in enumerate(range(800, 1024, 56)):
        d.line([(0, s(y)), (s(W), s(y))], fill=FLOOR_DK, width=s(5))
    d.line([(0, s(760)), (s(W), s(760))], fill=INK, width=s(7))
    # window with sunrise, top right behind the cat
    wx, wy, ww, wh = 668, 66, 300, 330
    d.rounded_rectangle([s(wx), s(wy), s(wx + ww), s(wy + wh)],
                        radius=s(26), fill=SKY, outline=INK, width=s(9))
    ellipse(d, wx + 196, wy + 218, 62, 62, SUN, width=7)
    for a in range(0, 360, 45):
        t = math.radians(a)
        capsule(d, wx + 196 + 76 * math.cos(t), wy + 218 + 76 * math.sin(t),
                wx + 196 + 98 * math.cos(t), wy + 218 + 98 * math.sin(t),
                9, (232, 164, 40), outline=None)
    # plain curtain rod above the window
    capsule(d, wx - 16, wy - 14, wx + ww + 16, wy - 14, 10, GOLD_DK,
            outline=None)
    d.line([(s(wx + ww / 2), s(wy)), (s(wx + ww / 2), s(wy + wh))],
           fill=INK, width=s(8))
    d.line([(s(wx), s(wy + wh / 2)), (s(wx + ww), s(wy + wh / 2))],
           fill=INK, width=s(8))
    # little picture frame, top left (sun over hills: no letters, no numbers)
    d.rounded_rectangle([s(70), s(80), s(250), s(250)], radius=s(14),
                        fill=CREAM, outline=INK, width=s(8))
    ellipse(d, 116, 128, 26, 26, SUN, width=5)
    capsule(d, 92, 216, 228, 216, 14, TEAL, outline=None)
    capsule(d, 92, 236, 228, 236, 10, (86, 170, 120), outline=None)
    d.rounded_rectangle([s(70), s(80), s(250), s(250)], radius=s(14),
                        outline=INK, width=s(8))
    # rug
    ellipse(d, 545, 872, 455, 118, RUG, width=8)
    ellipse(d, 545, 872, 385, 92, RUG_RING, outline=None)
    ellipse(d, 545, 872, 320, 70, RUG, outline=None)


def failed_props(d):
    # tipped-over bucket and a puddle that never reached the cat
    ellipse(d, 452, 940, 110, 20, (140, 210, 240), width=5)
    # bucket knocked clean over, mouth toward the puddle
    poly(d, [(330, 896), (404, 878), (420, 938), (348, 954)], TEAL)
    ellipse(d, 412, 908, 14, 32, (190, 232, 245), width=5)
    arc(d, 368, 900, 42, 36, 160, 320, INK, 6)
    # bent trumpet, given up on
    capsule(d, 96, 952, 196, 928, 16, GOLD)
    poly(d, [(196, 900), (252, 884), (252, 952), (196, 944)], GOLD)
    ellipse(d, 252, 918, 12, 34, GOLD_DK, width=5)
    for vx in (130, 158, 186):
        capsule(d, vx, 938, vx, 912, 12, GOLD_DK)
        ellipse(d, vx, 908, 11, 8, GOLD, width=4)
    # a feather that tickled nothing
    blob(d, 640, 956, 62, 20, WHITE, rot=-0.30, wobble=0.16, seed=2.0,
         width=5)
    capsule(d, 586, 976, 700, 934, 5, CAT_DK, outline=None)
    for fx in range(612, 684, 18):
        capsule(d, fx, 968 - (fx - 612) // 3, fx + 12,
                944 - (fx - 612) // 3, 4, (190, 200, 205), outline=None)
    # empty coffee cup on its side
    poly(d, [(806, 928), (862, 928), (852, 972), (816, 972)], WHITE)
    arc(d, 862, 950, 20, 17, -80, 80, INK, 6)
    ellipse(d, 834, 928, 28, 8, (120, 76, 48), width=4)


def cat(d):
    # pillow under the head
    blob(d, 560, 742, 196, 66, (168, 216, 224), rot=-0.06, wobble=0.05,
         width=8)
    blob(d, 560, 730, 168, 50, (205, 238, 242), rot=-0.06, wobble=0.05,
         outline=None)
    # tail curled round the front, tip twitching in a dream
    capsule(d, 905, 800, 838, 884, 46, CAT)
    capsule(d, 838, 884, 712, 902, 46, CAT)
    capsule(d, 712, 902, 636, 872, 42, CAT)
    for tx, ty in ((872, 852), (788, 894), (700, 898)):
        capsule(d, tx, ty - 20, tx - 8, ty + 20, 13, CAT_DK, outline=None)
    ellipse(d, 628, 868, 34, 30, CAT_LT, width=6)
    # huge body sprawled on its side/back, belly up
    blob(d, 730, 700, 268, 178, CAT, rot=-0.10, wobble=0.03, seed=1.2,
         width=9)
    blob(d, 748, 738, 188, 122, CAT_LT, rot=-0.10, wobble=0.02, outline=None)
    # back stripes, tucked inside the silhouette
    for sx, sy, tilt in ((624, 578, -18), (712, 552, -6), (800, 552, 6),
                         (880, 584, 18)):
        capsule(d, sx, sy, sx + tilt, sy + 52, 16, CAT_DK, outline=None)
    # hind leg kicked up in the air, toe beans on show
    capsule(d, 878, 742, 946, 640, 62, CAT)
    ellipse(d, 952, 618, 52, 58, CAT, width=8)
    ellipse(d, 952, 640, 26, 22, PINK, width=4)
    for tx, ty in ((918, 592), (944, 580), (972, 584), (990, 606)):
        ellipse(d, tx, ty, 12, 15, PINK, width=4)
    # front paw draped lazily over the belly
    capsule(d, 640, 742, 726, 806, 54, CAT)
    ellipse(d, 738, 812, 40, 34, CAT, width=7)
    for tx in (720, 742, 764):
        capsule(d, tx, 796, tx, 818, 6, CAT_DK, outline=None)
    # head, sunk into the pillow, nearest the clock
    for ex, flip in ((452, -1), (588, 1)):
        poly(d, [(ex - 52, 520), (ex + flip * 6, 408), (ex + 58, 506)], CAT,
             width=8)
        poly(d, [(ex - 26, 500), (ex + flip * 2, 442), (ex + 32, 492)], PINK,
             outline=None)
    ellipse(d, 522, 606, 158, 138, CAT, width=9)
    # forehead stripes
    for sx in (478, 522, 566):
        capsule(d, sx, 482, sx, 522, 13, CAT_DK, outline=None)
    # muzzle
    ellipse(d, 522, 668, 86, 56, CAT_LT, outline=None)
    # blissfully shut eyes (happy arcs), raised brows of pure contentment
    arc(d, 456, 592, 40, 34, 15, 165, INK, 10)
    arc(d, 588, 592, 40, 34, 15, 165, INK, 10)
    arc(d, 456, 548, 34, 20, 200, 330, CAT_DK, 9)
    arc(d, 588, 548, 34, 20, 200, 330, CAT_DK, 9)
    # nose, open smiling mouth, tongue lolling out
    poly(d, [(500, 640), (544, 640), (522, 664)], PINK, width=5)
    arc(d, 496, 656, 30, 28, 20, 170, INK, 8)
    arc(d, 550, 656, 30, 28, 10, 160, INK, 8)
    blob(d, 548, 706, 24, 34, PINK, rot=0.25, width=5)
    capsule(d, 548, 688, 556, 724, 5, RED_DK, outline=None)
    # whiskers, utterly unbothered
    for wy, tilt in ((640, -14), (664, 0), (688, 14)):
        capsule(d, 420, wy, 322, wy + tilt, 6, WHITE, outline=None)
        capsule(d, 624, wy, 722, wy + tilt, 6, WHITE, outline=None)
    # sleep bubbles from the nose (empty circles, no glyphs)
    for bx, by, br in ((562, 424, 15), (600, 362, 23), (646, 292, 33)):
        ellipse(d, bx, by, br, br, (215, 242, 250), width=5)
        ellipse(d, bx - br * 0.35, by - br * 0.35, br * 0.22, br * 0.22,
                WHITE, outline=None)


def clock(d):
    cx, cy, r = 226, 612, 138
    # running legs, mid-sprint on the spot
    capsule(d, cx - 52, cy + 118, cx - 104, cy + 196, 30, RED_DK)
    capsule(d, cx + 56, cy + 118, cx + 118, cy + 172, 30, RED_DK)
    # shoes
    blob(d, cx - 122, cy + 212, 46, 24, TEAL, rot=0.15, width=7)
    blob(d, cx + 140, cy + 182, 46, 24, TEAL, rot=-0.35, width=7)
    # left arm raised high, crashing a cymbal
    capsule(d, cx - 118, cy - 30, cx - 150, cy - 142, 30, RED_DK)
    ellipse(d, cx - 152, cy - 188, 56, 56, GOLD, width=8)
    ellipse(d, cx - 152, cy - 188, 34, 34, GOLD_DK, outline=None)
    ellipse(d, cx - 152, cy - 188, 14, 14, GOLD, width=5)
    # right arm stretched up toward the cat's ear, megaphone in hand
    capsule(d, cx + 112, cy - 18, cx + 158, cy - 72, 30, RED_DK)
    # twin bells and hammer, ringing themselves ragged
    for bx, tilt in ((cx - 96, -0.6), (cx + 96, 0.6)):
        capsule(d, cx + tilt * 60, cy - r + 16, bx, cy - r - 34, 16, GOLD_DK)
        blob(d, bx, cy - r - 58, 66, 46, GOLD, rot=tilt, width=8)
        blob(d, bx, cy - r - 66, 44, 28, (255, 214, 110), rot=tilt,
             outline=None)
    capsule(d, cx, cy - r + 6, cx + 26, cy - r - 74, 13, INK, outline=None)
    ellipse(d, cx + 30, cy - r - 82, 19, 19, RED, width=6)
    # ringing motion arcs around both bells
    for bx in (cx - 96, cx + 96):
        for rr in (86, 116):
            arc(d, bx, cy - r - 58, rr, rr * 0.82, 150, 250, INK, 8)
            arc(d, bx, cy - r - 58, rr, rr * 0.82, 290, 30, INK, 8)
    # body: red rim, cream face
    ellipse(d, cx, cy, r, r, RED, width=10)
    ellipse(d, cx, cy, r - 26, r - 26, CREAM, width=6)
    # hour dots only (no numerals anywhere)
    for i in range(12):
        t = 2 * math.pi * i / 12
        rr = r - 48
        ellipse(d, cx + rr * math.sin(t), cy - rr * math.cos(t),
                8 if i % 3 == 0 else 5, 8 if i % 3 == 0 else 5,
                INK, outline=None)
    # one clock hand, snapped and dangling from the centre pin
    capsule(d, cx, cy + 2, cx + 30, cy + 34, 11, INK, outline=None)
    ellipse(d, cx, cy + 2, 11, 11, RED_DK, width=4)
    # bulging eyes straining toward the cat
    for ex in (cx - 46, cx + 46):
        ellipse(d, ex, cy - 34, 31, 36, WHITE, width=6)
        ellipse(d, ex + 13, cy - 28, 12, 14, INK, outline=None)
        ellipse(d, ex + 17, cy - 34, 4, 5, WHITE, outline=None)
    # raised desperate brows
    capsule(d, cx - 78, cy - 88, cx - 24, cy - 72, 11, INK, outline=None)
    capsule(d, cx + 24, cy - 72, cx + 78, cy - 88, 11, INK, outline=None)
    # screaming open mouth
    blob(d, cx + 6, cy + 58, 44, 52, (122, 30, 38), wobble=0.04, width=7)
    blob(d, cx + 6, cy + 84, 30, 24, PINK, outline=None)
    poly(d, [(cx - 30, cy + 16), (cx + 42, cy + 16), (cx + 34, cy + 40),
             (cx - 22, cy + 40)], WHITE, width=4)
    # sweat flying off in every direction
    for sx, sy, sr in ((cx - 168, cy - 60, 17), (cx - 150, cy + 44, 14),
                       (cx + 156, cy - 116, 15), (cx - 96, cy - 168, 13)):
        drop(d, sx, sy, sr)
    star(d, cx - 196, cy - 268, 26)
    star(d, cx + 196, cy - 252, 21)
    # megaphone held sideways, aimed point-blank at the cat's near ear
    poly(d, [(cx + 128, cy - 118), (cx + 232, cy - 158),
             (cx + 232, cy - 28), (cx + 128, cy - 68)], RED, width=8)
    ellipse(d, cx + 232, cy - 93, 16, 65, RED_DK, width=6)
    ellipse(d, cx + 232, cy - 93, 7, 47, (90, 20, 26), outline=None)
    capsule(d, cx + 144, cy - 68, cx + 158, cy - 24, 15, INK, outline=None)
    # sound waves bouncing off the sleeping cat's ear
    for rr in (40, 74, 108):
        arc(d, cx + 244, cy - 93, rr, rr, -52, 52, INK, 9)


def main():
    img = Image.new("RGB", (s(W), s(H)), WALL_TOP)
    d = ImageDraw.Draw(img)
    background(d, img)
    failed_props(d)
    cat(d)
    clock(d)
    img = img.resize((W, H), Image.LANCZOS)

    out = Path("/output") if Path("/output").is_dir() else Path("output")
    out.mkdir(parents=True, exist_ok=True)
    for child in list(out.iterdir()):  # clean contents, never the folder
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    path = out / "entry.png"
    img.save(path, format="PNG", optimize=False)
    os.chmod(path, 0o644)
    print(f"wrote {path} {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
