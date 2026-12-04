"""AI가 만든 원본 그림(assets/raw)을 인쇄용 선화(assets/img)로 정리합니다.

- 배경의 옅은 회색 얼룩을 흰색으로, 선은 더 진하게 만듭니다.
- 그림 둘레의 빈 여백을 잘라 냅니다.
- 속 재료 4종 그림(fillings.png)은 한 칸씩 나눠 저장합니다.
"""
from pathlib import Path

from PIL import Image, ImageOps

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

    for p in sorted(OUT.glob("*.png")):
        im = Image.open(p)
        print(f"{p.name:24s} {im.size[0]}x{im.size[1]}")


if __name__ == "__main__":
    main()
