"""Basit uygulama ikonu olusturur: assets/icon.png (256x256) ve assets/icon.ico."""
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ASSETS.mkdir(exist_ok=True)

SIZE = 256
img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

d.rounded_rectangle([8, 8, 248, 248], radius=48, fill=(26, 29, 39, 255))
d.rounded_rectangle([8, 8, 248, 248], radius=48, outline=(79, 140, 255, 255), width=6)

cx, cy = 118, 96
s = 70
cursor = [
    (cx, cy),
    (cx + s * 0.62, cy + s * 0.62),
    (cx + s * 0.34, cy + s * 0.66),
    (cx + s * 0.5, cy + s * 1.0),
    (cx + s * 0.36, cy + s * 1.06),
    (cx + s * 0.2, cy + s * 0.72),
    (cx, cy + s * 0.82),
]
d.polygon(cursor, fill=(231, 76, 60, 255), outline=(15, 15, 15, 255))

d.ellipse([150, 140, 190, 180], fill=(52, 152, 219, 255))
d.ellipse([96, 168, 126, 198], fill=(241, 196, 15, 255))

img.save(ASSETS / "icon.png")
img.save(ASSETS / "icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"Ikonlar olusturuldu: {ASSETS / 'icon.png'}, {ASSETS / 'icon.ico'}")
