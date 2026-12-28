"""Generate animated pixel-art portrait and RUBENDRAN GitHub profile header SVGs.

Reads `profile/avatar.jpg`, quantizes it into a crisp pixel-art grid, and outputs:
- `assets/pixel-portrait.svg`: Standalone animated pixel portrait.
- `assets/rubendran-header.svg`: Wide animated GitHub profile hero banner.
"""

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
AVATAR_PATH = ROOT / "profile" / "avatar.jpg"
ASSETS_DIR = ROOT / "assets"

# 5x7 pixel bitmap font for crisp, dependency-free pixel typography
FONT_5X7 = {
    "R": [
        "11110",
        "10001",
        "10001",
        "11110",
        "10100",
        "10010",
        "10001",
    ],
    "U": [
        "10001",
        "10001",
        "10001",
        "10001",
        "10001",
        "10001",
        "01110",
    ],
    "B": [
        "11110",
        "10001",
        "10001",
        "11110",
        "10001",
        "10001",
        "11110",
    ],
    "E": [
        "11111",
        "10000",
        "10000",
        "11110",
        "10000",
        "10000",
        "11111",
    ],
    "N": [
        "10001",
        "11001",
        "10101",
        "10011",
        "10001",
        "10001",
        "10001",
    ],
    "D": [
        "11110",
        "10001",
        "10001",
        "10001",
        "10001",
        "10001",
        "11110",
    ],
    "A": [
        "01110",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "10001",
    ],
}


def extract_pixel_grid(image_path: Path, grid_size: int = 48, palette_colors: int = 28) -> list[list[str | None]]:
    """Convert the circular avatar image into a quantized pixel-art color grid."""
    img = Image.open(image_path).convert("RGB")
    w, h = img.size

    # Crop slightly inward (8% margin) to focus on the portrait circle and exclude corner marks
    margin_x = int(w * 0.08)
    margin_y = int(h * 0.08)
    cropped = img.crop((margin_x, margin_y, w - margin_x, h - margin_y))

    # Downsample with LANCZOS then quantize for clean pixel-art palette
    small = cropped.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
    quantized = small.quantize(colors=palette_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")

    cx = (grid_size - 1) / 2.0
    cy = (grid_size - 1) / 2.0
    radius = grid_size * 0.46

    grid: list[list[str | None]] = []
    for y in range(grid_size):
        row: list[str | None] = []
        for x in range(grid_size):
            dx = x - cx
            dy = y - cy
            dist = (dx * dx + dy * dy) ** 0.5
            r, g, b = quantized.getpixel((x, y))

            # Mask outside the circular portrait frame to keep edges crisp
            if dist > radius:
                row.append(None)
            elif dist > radius - 1.2 and r < 35 and g < 35 and b < 40:
                row.append(None)
            else:
                row.append(f"#{r:02x}{g:02x}{b:02x}")
        grid.append(row)
    return grid


def build_pixel_rects(
    grid: list[list[str | None]],
    offset_x: int,
    offset_y: int,
    pixel_size: int,
) -> str:
    """Render horizontal run-length-encoded SVG <rect> elements for compact, crisp pixel art."""
    lines: list[str] = []
    for y, row in enumerate(grid):
        x = 0
        n = len(row)
        while x < n:
            color = row[x]
            if color is None:
                x += 1
                continue
            run_end = x + 1
            while run_end < n and row[run_end] == color:
                run_end += 1
            rw = (run_end - x) * pixel_size
            rx = offset_x + x * pixel_size
            ry = offset_y + y * pixel_size
            lines.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{pixel_size}" fill="{color}"/>')
            x = run_end
    return "\n    ".join(lines)


def build_pixel_text(
    text: str,
    start_x: int,
    start_y: int,
    pixel_size: int,
    letter_gap: int = 1,
) -> str:
    """Render animated pixel-art letters with a staggered wave/glow."""
    groups: list[str] = []
    cursor_x = start_x
    for idx, ch in enumerate(text):
        glyph = FONT_5X7.get(ch)
        if not glyph:
            cursor_x += 4 * pixel_size
            continue
        delay = idx * 0.12
        rects: list[str] = []
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px = cursor_x + gx * pixel_size
                    py = start_y + gy * pixel_size
                    # Subtle 3D pixel drop shadow
                    rects.append(
                        f'<rect x="{px + 2}" y="{py + 2}" width="{pixel_size}" height="{pixel_size}" fill="#1d4ed8" opacity="0.55"/>'
                    )
                    rects.append(
                        f'<rect x="{px}" y="{py}" width="{pixel_size}" height="{pixel_size}" fill="url(#textGrad)"/>'
                    )
        groups.append(
            f'<g class="letter" style="animation-delay: {delay:.2f}s">\n      '
            + "\n      ".join(rects)
            + "\n    </g>"
        )
        cursor_x += (5 + letter_gap) * pixel_size
    return "\n    ".join(groups)


def generate_standalone_portrait(grid: list[list[str | None]], out_path: Path) -> None:
    """Write `assets/pixel-portrait.svg`."""
    pixel_size = 4
    grid_px = len(grid) * pixel_size  # 48 * 4 = 192
    pad = 24
    size = grid_px + pad * 2  # 240x240

    rects_svg = build_pixel_rects(grid, pad, pad, pixel_size)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}" shape-rendering="crispEdges" role="img" aria-label="Rubendran Animated Pixel Portrait">
  <defs>
    <radialGradient id="bgGlow" cx="50%" cy="50%" r="55%">
      <stop offset="0%" stop-color="#1e293b"/>
      <stop offset="100%" stop-color="#0d1117"/>
    </radialGradient>
    <linearGradient id="frameGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#f43f5e"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes floatY {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-4px); }}
    }}
    @keyframes pulseRing {{
      0%, 100% {{ opacity: 0.75; }}
      50% {{ opacity: 1; }}
    }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.2; transform: scale(0.8); }}
      50% {{ opacity: 1; transform: scale(1.1); }}
    }}
    @keyframes scan {{
      0% {{ transform: translateY(-20px); opacity: 0; }}
      15% {{ opacity: 0.14; }}
      85% {{ opacity: 0.14; }}
      100% {{ transform: translateY({size}px); opacity: 0; }}
    }}
    .portrait-group {{ animation: floatY 3.6s ease-in-out infinite; }}
    .ring {{ animation: pulseRing 2.8s ease-in-out infinite; }}
    .spark1 {{ animation: twinkle 2.2s ease-in-out infinite; transform-origin: 28px 34px; }}
    .spark2 {{ animation: twinkle 2.6s ease-in-out 0.7s infinite; transform-origin: 212px 44px; }}
    .spark3 {{ animation: twinkle 2.4s ease-in-out 1.3s infinite; transform-origin: 204px 206px; }}
    .scanline {{ animation: scan 5s linear infinite; }}
  </style>

  <!-- Background -->
  <rect width="{size}" height="{size}" rx="20" fill="url(#bgGlow)"/>
  <rect x="6" y="6" width="{size - 12}" height="{size - 12}" rx="16" fill="none" stroke="#30363d" stroke-width="2"/>

  <!-- Pixel corners -->
  <rect x="14" y="14" width="6" height="6" fill="#38bdf8"/>
  <rect x="{size - 20}" y="14" width="6" height="6" fill="#f43f5e"/>
  <rect x="14" y="{size - 20}" width="6" height="6" fill="#818cf8"/>
  <rect x="{size - 20}" y="{size - 20}" width="6" height="6" fill="#38bdf8"/>

  <!-- Glowing circular pixel backdrop -->
  <circle class="ring" cx="{size // 2}" cy="{size // 2}" r="96" fill="none" stroke="url(#frameGrad)" stroke-width="3" stroke-dasharray="6 4"/>

  <!-- Pixel Portrait -->
  <g class="portrait-group">
    {rects_svg}
  </g>

  <!-- Animated Pixel Sparkles -->
  <g class="spark1">
    <rect x="26" y="30" width="4" height="4" fill="#38bdf8"/>
    <rect x="22" y="34" width="4" height="4" fill="#38bdf8"/>
    <rect x="30" y="34" width="4" height="4" fill="#38bdf8"/>
    <rect x="26" y="38" width="4" height="4" fill="#38bdf8"/>
  </g>
  <g class="spark2">
    <rect x="210" y="40" width="4" height="4" fill="#f43f5e"/>
    <rect x="206" y="44" width="4" height="4" fill="#f43f5e"/>
    <rect x="214" y="44" width="4" height="4" fill="#f43f5e"/>
    <rect x="210" y="48" width="4" height="4" fill="#f43f5e"/>
  </g>
  <g class="spark3">
    <rect x="202" y="202" width="4" height="4" fill="#818cf8"/>
    <rect x="198" y="206" width="4" height="4" fill="#818cf8"/>
    <rect x="206" y="206" width="4" height="4" fill="#818cf8"/>
    <rect x="202" y="210" width="4" height="4" fill="#818cf8"/>
  </g>

  <!-- Subtle CRT scanline -->
  <rect class="scanline" x="0" y="0" width="{size}" height="6" fill="#38bdf8"/>
</svg>
'''
    out_path.write_text(svg, encoding="utf-8")


def generate_header_banner(grid: list[list[str | None]], out_path: Path) -> None:
    """Write `assets/rubendran-header.svg` (860x240)."""
    width, height = 860, 240
    pixel_size = 3.5  # 48 * 3.5 = 168px portrait
    portrait_x = 42
    portrait_y = 36

    # Build integer-aligned pixel rects at pixel_size=3.5? Better: use 3 or 4.
    # Let's use pixel_size=4 with grid_size=44 or pixel_size=3 with grid_size=48 -> 144px!
    # 144px portrait inside a 240px high banner leaves 48px top/bottom margin — very balanced!
    p_size = 3
    p_dim = len(grid) * p_size  # 48 * 3 = 144
    portrait_x = 48
    portrait_y = (height - p_dim) // 2  # 48

    rects_svg = build_pixel_rects(grid, portrait_x, portrait_y, p_size)
    text_svg = build_pixel_text("RUBENDRAN", start_x=248, start_y=64, pixel_size=8, letter_gap=1)

    # Cursor after RUBENDRAN: 9 chars * 6 * 8 = 432 -> 248 + 432 = 680
    cursor_x = 248 + 9 * 6 * 8 + 4

    # Subtle background pixel grid lines
    grid_lines = []
    for gx in range(0, width, 24):
        grid_lines.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{height}" stroke="#161b22" stroke-width="1"/>')
    for gy in range(0, height, 24):
        grid_lines.append(f'<line x1="0" y1="{gy}" x2="{width}" y2="{gy}" stroke="#161b22" stroke-width="1"/>')
    bg_grid = "\n    ".join(grid_lines)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" shape-rendering="crispEdges" role="img" aria-label="RUBENDRAN Animated Pixel Profile Header">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="55%" stop-color="#111827"/>
      <stop offset="100%" stop-color="#0d1117"/>
    </linearGradient>
    <linearGradient id="textGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f8fafc"/>
      <stop offset="60%" stop-color="#bae6fd"/>
      <stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
    <linearGradient id="accentBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#f43f5e"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes floatPortrait {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-3px); }}
    }}
    @keyframes letterWave {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-4px); }}
    }}
    @keyframes blinkCursor {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes drift {{
      0%, 100% {{ transform: translate(0px, 0px); opacity: 0.35; }}
      50% {{ transform: translate(3px, -5px); opacity: 0.95; }}
    }}
    @keyframes scanSweep {{
      0% {{ transform: translateY(-10px); opacity: 0; }}
      20% {{ opacity: 0.1; }}
      80% {{ opacity: 0.1; }}
      100% {{ transform: translateY({height}px); opacity: 0; }}
    }}
    .portrait-wrap {{ animation: floatPortrait 3.8s ease-in-out infinite; }}
    .letter {{ animation: letterWave 2.8s ease-in-out infinite; }}
    .cursor {{ animation: blinkCursor 1s steps(1, end) infinite; }}
    .status-dot {{ animation: pulseDot 1.8s ease-in-out infinite; }}
    .p1 {{ animation: drift 3.2s ease-in-out infinite; }}
    .p2 {{ animation: drift 4.0s ease-in-out 0.8s infinite; }}
    .p3 {{ animation: drift 3.5s ease-in-out 1.5s infinite; }}
    .scan {{ animation: scanSweep 6s linear infinite; }}
  </style>

  <!-- Main Card -->
  <rect width="{width}" height="{height}" rx="18" fill="url(#bgGrad)"/>
  <g opacity="0.75">
    {bg_grid}
  </g>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="16" fill="none" stroke="#30363d" stroke-width="2"/>

  <!-- Top pixel accent bar -->
  <rect x="24" y="16" width="{width - 48}" height="3" fill="url(#accentBar)" opacity="0.85"/>

  <!-- Portrait Frame -->
  <rect x="{portrait_x - 10}" y="{portrait_y - 10}" width="{p_dim + 20}" height="{p_dim + 20}" rx="12" fill="#0b0f17" stroke="#30363d" stroke-width="2"/>
  <!-- Corner pixel brackets -->
  <rect x="{portrait_x - 12}" y="{portrait_y - 12}" width="8" height="8" fill="#38bdf8"/>
  <rect x="{portrait_x + p_dim + 4}" y="{portrait_y - 12}" width="8" height="8" fill="#f43f5e"/>
  <rect x="{portrait_x - 12}" y="{portrait_y + p_dim + 4}" width="8" height="8" fill="#818cf8"/>
  <rect x="{portrait_x + p_dim + 4}" y="{portrait_y + p_dim + 4}" width="8" height="8" fill="#38bdf8"/>

  <!-- Pixel Portrait -->
  <g class="portrait-wrap">
    {rects_svg}
  </g>

  <!-- RUBENDRAN Pixel Header -->
  <g>
    {text_svg}
    <rect class="cursor" x="{cursor_x}" y="112" width="16" height="8" fill="#38bdf8"/>
  </g>

  <!-- Subtitle & Status Row -->
  <g font-family="'Courier New', Consolas, monospace" font-size="15" font-weight="700" letter-spacing="1.5">
    <rect class="status-dot" x="250" y="148" width="10" height="10" fill="#22c55e"/>
    <text x="270" y="158" fill="#94a3b8">SOFTWARE ENGINEER  //  PIXEL PROFILE</text>
  </g>

  <!-- Tag pills -->
  <g font-family="'Courier New', Consolas, monospace" font-size="12" font-weight="700">
    <rect x="250" y="176" width="112" height="24" rx="4" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="266" y="192" fill="#38bdf8">FULL-STACK</text>

    <rect x="374" y="176" width="128" height="24" rx="4" fill="#1e293b" stroke="#818cf8" stroke-width="1.5"/>
    <text x="390" y="192" fill="#a5b4fc">OPEN SOURCE</text>

    <rect x="514" y="176" width="108" height="24" rx="4" fill="#1e293b" stroke="#f43f5e" stroke-width="1.5"/>
    <text x="530" y="192" fill="#fda4af">BUILDER</text>
  </g>

  <!-- Floating pixel particles -->
  <rect class="p1" x="760" y="42" width="6" height="6" fill="#38bdf8"/>
  <rect class="p2" x="792" y="168" width="6" height="6" fill="#f43f5e"/>
  <rect class="p3" x="720" y="190" width="5" height="5" fill="#818cf8"/>

  <!-- Scanline overlay -->
  <rect class="scan" x="0" y="0" width="{width}" height="4" fill="#38bdf8"/>
</svg>
'''
    out_path.write_text(svg, encoding="utf-8")


def main() -> None:
    if not AVATAR_PATH.exists():
        raise FileNotFoundError(f"Missing avatar image at {AVATAR_PATH}")
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    grid = extract_pixel_grid(AVATAR_PATH, grid_size=48, palette_colors=28)
    generate_standalone_portrait(grid, ASSETS_DIR / "pixel-portrait.svg")
    generate_header_banner(grid, ASSETS_DIR / "rubendran-header.svg")
    print("Generated assets/pixel-portrait.svg and assets/rubendran-header.svg")


if __name__ == "__main__":
    main()
