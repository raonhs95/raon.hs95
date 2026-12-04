"""PPT용 그림 만들기: assets/img 선화에 색을 입히고, 움직이는 GIF 2개를 만든다.
사용: python3 src/ppt_assets.py  →  assets/ppt/*.png, *.gif
"""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "assets/img", ROOT / "assets/ppt"
OUT.mkdir(parents=True, exist_ok=True)

GOLD, GOLD2 = (236, 168, 64), (214, 140, 44)


def colorize(name, palette, small_min=60, special=None):
    """흰 영역을 연결 요소별로 채운다(격자 점에서만 시작해 작은 티끌은 건너뜀). 바깥은 투명."""
    im = Image.open(SRC / f"{name}.png").convert("L")
    w, h = im.size
    lab = Image.new("I", (w + 2, h + 2), 1)
    lab.paste(im.point(lambda v: 1 if v > 150 else 0).convert("I"), (1, 1))
    ImageDraw.floodfill(lab, (0, 0), 2)  # 바깥 = 2
    nxt = 3
    step = 6
    for y in range(1, h + 1, step):
        for x in range(1, w + 1, step):
            if lab.getpixel((x, y)) == 1:
                ImageDraw.floodfill(lab, (x, y), nxt)
                nxt += 1
    L = np.array(lab)[1:-1, 1:-1]
    ids, counts = np.unique(L, return_counts=True)
    rgb = np.zeros((h, w, 3), np.uint8)
    alpha = np.full((h, w), 255, np.uint8)
    rgb[L == 0] = (30, 30, 30)
    rgb[L == 1] = (255, 255, 255)
    alpha[L == 2] = 0
    k = 0
    for i, n in zip(ids, counts):
        if i < 3:
            continue
        m = L == i
        if n < small_min:
            col = (255, 255, 255)
        else:
            cy, cx = np.argwhere(m).mean(axis=0) / (h, w)
            col = (special(n, cx, cy, k) if special else None) or palette[k % len(palette)]
            k += 1
        rgb[m] = col
    res = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    res.save(OUT / f"{name}-color.png")
    return res


fish = colorize("fish", [GOLD, GOLD2], special=lambda n, cx, cy, k: GOLD if n > 2000 else (255, 255, 255))
half = colorize("fish-half", [GOLD], special=lambda n, cx, cy, k: GOLD if n > 20000 else (150, 45, 50) if n > 800 else (255, 255, 255))
colorize("stall", [(230, 70, 60), (255, 255, 255), (250, 200, 90), (120, 180, 220), (240, 150, 80), (255, 236, 200)])
for c in ["baker", "packer", "cashier", "promoter", "customer"]:
    colorize(c, [(255, 224, 196), (255, 205, 150), (255, 236, 170), (255, 200, 200), (250, 214, 180)])
for f, col in [("redbean", (150, 45, 50)), ("cream", (255, 226, 120)), ("potato", (200, 120, 170)), ("cheese", (255, 200, 60))]:
    colorize(f"filling-{f}", [col, (255, 255, 255)], special=lambda n, cx, cy, k, col=col: col if n > 1500 else None)


def gif(name, frames, ms=90):
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=128) for f in frames]
    pal[0].save(OUT / name, save_all=True, append_images=pal[1:], duration=ms, loop=0, optimize=True, disposal=2)


# 1) 김이 모락모락 붕어빵 (배경: 따뜻한 크림)
BG = (255, 241, 214)
W, H, N = 640, 520, 16
f_small = fish.resize((480, int(480 * fish.height / fish.width)), Image.LANCZOS)
frames = []
for i in range(N):
    t = i / N
    fr = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(fr)
    for j, x0 in enumerate([210, 320, 430]):
        ph = (t + j / 3) % 1
        pts = []
        for s in range(30):
            u = s / 29
            y = 200 - ph * 60 - u * 150
            x = x0 + 18 * math.sin(u * 2 * math.pi * 1.2 + ph * 2 * math.pi + j)
            pts.append((x, y))
        a = int(255 * (1 - ph) * 0.9)
        grey = tuple(int(c + (200 - c) * (a / 255)) for c in BG)
        d.line(pts, fill=(255, 255, 255), width=16, joint="curve")
        d.line(pts, fill=grey, width=6, joint="curve")
    dy = int(4 * math.sin(t * 2 * math.pi))
    fr.paste(f_small, ((W - f_small.width) // 2, H - f_small.height - 20 + dy), f_small)
    frames.append(fr)
gif("fish-steam.gif", frames)

# 2) 헤엄치는 붕어빵 (배경: 하늘색)
BG2 = (214, 236, 250)
f2 = fish.resize((420, int(420 * fish.height / fish.width)), Image.LANCZOS)
random.seed(3)
bub = [(random.randint(40, 600), random.random(), random.randint(8, 18)) for _ in range(9)]
frames = []
for i in range(N):
    t = i / N
    fr = Image.new("RGB", (W, H), BG2)
    d = ImageDraw.Draw(fr)
    for bx, off, r in bub:
        y = H - ((t + off) % 1) * (H + 40)
        d.ellipse((bx - r, y - r, bx + r, y + r), outline=(110, 170, 215), width=4)
    ang = 6 * math.sin(t * 2 * math.pi)
    sx = 1 + 0.04 * math.sin(t * 4 * math.pi)
    g = f2.resize((int(f2.width * sx), f2.height)).rotate(ang, expand=True, resample=Image.BICUBIC)
    dx = int(30 * math.sin(t * 2 * math.pi))
    dy = int(30 * math.sin(t * 4 * math.pi))
    fr.paste(g, ((W - g.width) // 2 + dx, (H - g.height) // 2 + dy), g)
    frames.append(fr)
gif("fish-swim.gif", frames)
print("done", sorted(p.name for p in OUT.iterdir()))
