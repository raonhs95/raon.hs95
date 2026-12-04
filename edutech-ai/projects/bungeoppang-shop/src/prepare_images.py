"""AI가 만든 원본 그림(assets/raw)을 인쇄용 선화(assets/img)로 정리합니다.

- 배경의 옅은 회색 얼룩을 흰색으로, 선은 더 진하게 만듭니다.
- 그림 둘레의 빈 여백을 잘라 냅니다.
- 속 재료 4종 그림(fillings.png)은 한 칸씩 나눠 저장합니다.
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "assets" / "raw"
OUT = ROOT / "assets" / "img"


def clean(im: Image.Image) -> Image.Image:
    g = ImageOps.grayscale(im)
    # 215 이상은 종이색(흰색), 90 이하는 진한 선(검정), 그 사이는 부드럽게 늘림
    return g.point(lambda v: 255 if v >= 215 else (0 if v <= 90 else int((v - 90) * 255 / 125)))


def trim(g: Image.Image, pad: int = 12) -> Image.Image:
    # 진한 선(200 미만)만 기준으로 그림 범위를 찾습니다. 가장자리 잡티는 무시합니다.
    box = g.point(lambda v: 255 if v < 200 else 0).getbbox()
    if not box:
        return g
    l, t, r, b = box
    return g.crop((max(l - pad, 0), max(t - pad, 0), min(r + pad, g.width), min(b + pad, g.height)))


# 붕어빵 틀 칸: fish.png 실루엣을 MARGIN 만큼 키운 테두리입니다.
# cavity.png 는 fish.png 와 같은 축척(1px 크기 동일)이고 둘레에 CAVITY_PAD px 를 더한 크기입니다.
# 그래서 HTML 에서 fish.png 를 W mm 로 찍으면 cavity.png 는 W × (1024 + 2·CAVITY_PAD) / 1024 mm 로 찍습니다.
CAVITY_PAD = 80
MARGIN_PX = 49      # 붕어빵 둘레 여유 (붕어빵 92mm 기준 약 4.4mm)
LINE_PX = 22        # 틀 칸 선 굵기 (약 2mm)


def _grow(mask: Image.Image, px: int) -> Image.Image:
    """흐림 후 문턱값으로 둥글게 키웁니다. 5% 문턱값이면 약 1.645σ 만큼 커집니다."""
    sigma = px / 1.645
    return mask.filter(ImageFilter.GaussianBlur(sigma)).point(lambda v: 255 if v > 13 else 0)


def make_cavity() -> None:
    fish = Image.open(OUT / "fish.png").convert("L")
    w, h = fish.size
    canvas = Image.new("L", (w + 2 * CAVITY_PAD, h + 2 * CAVITY_PAD), 255)
    canvas.paste(fish, (CAVITY_PAD, CAVITY_PAD))
    binary = canvas.point(lambda v: 0 if v < 160 else 255)
    ImageDraw.floodfill(binary, (0, 0), 128)            # 바깥 배경만 128
    silhouette = binary.point(lambda v: 0 if v == 128 else 255)

    inner = _grow(silhouette, MARGIN_PX)
    outer = _grow(inner, LINE_PX)
    ring = ImageChops.subtract(outer, inner)

    # 확인: 붕어빵을 30px(약 2.7mm) 키워도 칸 안에 들어가는지
    safe = silhouette
    for _ in range(30):
        safe = safe.filter(ImageFilter.MaxFilter(3))
    overflow = ImageChops.subtract(safe, inner).getbbox()
    assert overflow is None, f"붕어빵이 틀 칸에 닿습니다: {overflow}"

    out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    out.putalpha(ring)
    out.save(OUT / "cavity.png", optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ["fish", "fish-half", "stall", "mold", "baker", "customer", "cashier", "packer", "promoter"]:
        trim(clean(Image.open(RAW / f"{name}.png"))).save(OUT / f"{name}.png", optimize=True)

    g = clean(Image.open(RAW / "fillings.png"))
    w, h = g.size
    parts = {
        "filling-redbean": (0, 0, w // 2, h // 2),
        "filling-cream": (w // 2, 0, w, h // 2),
        "filling-potato": (0, h // 2, w // 2, h),
        "filling-cheese": (w // 2, h // 2, w, h),
    }
    for name, box in parts.items():
        trim(g.crop(box)).save(OUT / f"{name}.png", optimize=True)

    make_cavity()

    for p in sorted(OUT.glob("*.png")):
        im = Image.open(p)
        print(f"{p.name:24s} {im.size[0]}x{im.size[1]}")


if __name__ == "__main__":
    main()
