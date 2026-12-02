"""Regenerate raster brand icons from the logo geometry (requires Pillow)."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BG, BLUE = (13, 15, 18, 255), (138, 184, 255, 255)


def render(size: int) -> Image.Image:
    s = 8  # supersample for smooth edges
    big = size * s
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, big - 1, big - 1], radius=big // 4, fill=BG)
    c, u = big / 2, big / 64

    def ring(r: float, w: float, color: tuple[int, ...]) -> None:
        d.ellipse([c - r * u, c - r * u, c + r * u, c + r * u], outline=color, width=max(1, round(w * u)))

    ring(21, 3, (138, 184, 255, 115))
    ring(14, 4, BLUE)
    d.ellipse([c - 6 * u, c - 6 * u, c + 6 * u, c + 6 * u], fill=BLUE)
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    pub = ROOT / "web" / "public"
    render(512).save(pub / "icon-512.png")
    render(192).save(pub / "icon-192.png")
    render(180).save(ROOT / "web" / "src" / "app" / "apple-icon.png")
    render(256).save(pub / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    render(128).save(ROOT / "dashboard" / "assets" / "icon.png")
    print("icons written")
