"""Draw the app icons: a camera lens inside the four corners a face detector draws, on the monitor colour.

Same drawing as the favicon in index.html and BrandMark in Layout.jsx.
Run from frontend/:  ..\\backend\\.venv\\Scripts\\python.exe scripts\\make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

MON = "#0A1622"
SCAN = "#38BDF8"
OUT = Path(__file__).resolve().parent.parent / "public" / "icons"
SS = 4  # draw 4x larger, then shrink, for smooth edges


def draw_icon(size: int, pad: float) -> Image.Image:
    """pad: empty margin on each side as a share of the icon (maskable icons need ~0.2 so a circle crop keeps the mark)."""
    big = size * SS
    img = Image.new("RGB", (big, big), MON)
    d = ImageDraw.Draw(img)
    lo, hi = big * pad, big * (1 - pad)
    span = hi - lo
    w = max(2, round(span * 0.075))          # stroke width
    arm = span * 0.24                          # corner length
    for (x, y, dx, dy) in [(lo, lo, 1, 1), (hi, lo, -1, 1), (lo, hi, 1, -1), (hi, hi, -1, -1)]:
        # each corner is an L: one horizontal and one vertical bar, flush with the outer edge
        d.rectangle([min(x, x + dx * arm), min(y, y + dy * w), max(x, x + dx * arm), max(y, y + dy * w)], fill=SCAN)
        d.rectangle([min(x, x + dx * w), min(y, y + dy * arm), max(x, x + dx * w), max(y, y + dy * arm)], fill=SCAN)
    c = big / 2
    r_out = span * 0.24
    d.ellipse([c - r_out, c - r_out, c + r_out, c + r_out], outline=SCAN, width=w)
    r_in = span * 0.09
    d.ellipse([c - r_in, c - r_in, c + r_in, c + r_in], fill=SCAN)
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw_icon(192, 0.14).save(OUT / "icon-192.png")
    draw_icon(512, 0.14).save(OUT / "icon-512.png")
    draw_icon(512, 0.24).save(OUT / "icon-maskable-512.png")
    draw_icon(180, 0.14).save(OUT / "apple-touch-icon.png")
    print("icons written to", OUT)
