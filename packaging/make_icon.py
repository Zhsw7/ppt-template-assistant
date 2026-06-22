"""生成 packaging/app.ico（exe/托盘/安装包共用）。

ppt 项目没有现成图标素材，这里用 PIL 直接画一个圆角橙色方块 + "PPT" 字样，
颜色与托盘回退色 (255,140,0) 一致。如果以后放了 frontend/src/assets/hero.png，
会优先用它裁成方形图标。
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "frontend" / "src" / "assets" / "hero.png"   # 可选素材
OUT = HERE / "app.ico"

SIZES = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
ORANGE = (255, 140, 0, 255)


def _from_asset() -> Image.Image | None:
    if not SRC.is_file():
        return None
    img = Image.open(SRC).convert("RGBA")
    w, h = img.size
    m = min(w, h)
    left, top = (w - m) // 2, (h - m) // 2
    return img.crop((left, top, left + m, top + m))


def _drawn() -> Image.Image:
    n = 256
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, n - 8, n - 8], radius=48, fill=ORANGE)
    txt = "PPT"
    font = None
    for name in ("arialbd.ttf", "arial.ttf", "segoeuib.ttf"):
        try:
            font = ImageFont.truetype(name, 92)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    box = d.textbbox((0, 0), txt, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((n - tw) / 2 - box[0], (n - th) / 2 - box[1]), txt, font=font, fill=(255, 255, 255, 255))
    return img


def main() -> None:
    img = _from_asset() or _drawn()
    img.save(OUT, sizes=SIZES)
    print(f"[icon] wrote {OUT}")


if __name__ == "__main__":
    main()
