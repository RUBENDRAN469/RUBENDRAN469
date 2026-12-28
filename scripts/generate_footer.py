"""Generate animated dark and light Terminal Footer SVGs (Milestone 7).

Reuses theme palettes, asset paths, and XML escaping from `generate_github_stats.py`.
Displays an illustrative Git terminal sequence as pure animated SVG (does not
execute any Git commands).

Outputs in `assets/`:
- `footer-dark.svg`
- `footer-light.svg`
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from generate_github_stats import ASSETS_DIR, THEMES, xml_escape  # noqa: E402


def render_footer_svg(theme_name: str) -> str:
    """Render the animated burgundy terminal footer SVG."""
    t = THEMES[theme_name]
    width, height = 860, 292

    # Illustrative terminal lines: (y, delay_s, kind, text)
    lines = [
        (82, 0.0, "cmd", "$ git status"),
        (104, 0.9, "out", "On branch main"),
        (124, 1.3, "out", "Your branch is up to date with 'origin/main'."),
        (158, 2.2, "cmd", "$ git push origin main"),
        (180, 3.1, "ok", "Everything up-to-date."),
        (214, 4.0, "cmd", '$ echo "Thanks for visiting my profile!"'),
        (236, 4.9, "hi", "Thanks for visiting my profile!"),
    ]

    lines_svg: list[str] = []
    for y, delay, kind, text in lines:
        if kind == "cmd":
            color = t["accent_1"]
            weight = "700"
        elif kind == "ok":
            color = "#22c55e" if theme_name == "dark" else "#15803d"
            weight = "600"
        elif kind == "hi":
            color = t["title"]
            weight = "700"
        else:
            color = t["muted"]
            weight = "400"

        lines_svg.append(
            f'  <text class="term-line" x="38" y="{y}" font-family="\'Courier New\', Consolas, monospace" '
            f'font-size="14" font-weight="{weight}" fill="{color}" '
            f'style="animation-delay: {delay:.1f}s">{xml_escape(text)}</text>'
        )

    # Subtle background pixel-square details
    pixels = [
        (782, 74, 8, 0.14),
        (798, 74, 8, 0.08),
        (814, 90, 8, 0.12),
        (782, 224, 8, 0.10),
        (798, 240, 8, 0.16),
        (814, 240, 8, 0.09),
    ]
    pixels_svg = "".join(
        f'<rect x="{px}" y="{py}" width="{ps}" height="{ps}" rx="1.5" fill="{t["accent_1"]}" opacity="{op}"/>'
        for px, py, ps, op in pixels
    )

    title_bar_bg = "#3b1322" if theme_name == "dark" else "#fecdd3"
    aria = f"Animated Terminal Footer — RUBENDRAN ({theme_name} theme)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>Illustrative terminal footer displaying a looping animated sequence ending with Thanks for visiting my profile!</desc>
  <defs>
    <linearGradient id="fbg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="fbar-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent_2"]}"/>
      <stop offset="50%" stop-color="{t["accent_1"]}"/>
      <stop offset="100%" stop-color="{t["accent_3"]}"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes lineReveal {{
      0%, 4% {{ opacity: 0; transform: translateX(-6px); }}
      12%, 82% {{ opacity: 1; transform: translateX(0px); }}
      94%, 100% {{ opacity: 0; transform: translateX(0px); }}
    }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .term-line {{
      animation: lineReveal 8.5s ease-in-out infinite;
    }}
    .cursor {{
      animation: blink 1s steps(1, end) infinite;
    }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    @media (prefers-reduced-motion: reduce) {{
      .term-line, .cursor {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <!-- Outer Terminal Window -->
  <rect width="{width}" height="{height}" rx="16" fill="url(#fbg-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="14" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>

  <!-- Burgundy Title Bar -->
  <path d="M 2 16 Q 2 2 16 2 H {width - 16} Q {width - 2} 2 {width - 2} 16 V 44 H 2 Z" fill="{title_bar_bg}"/>
  <rect x="2" y="42" width="{width - 4}" height="2" fill="url(#fbar-{theme_name})" opacity="0.9"/>

  <!-- Three Window Control Dots -->
  <circle cx="26" cy="23" r="6" fill="#f43f5e"/>
  <circle cx="46" cy="23" r="6" fill="#f59e0b"/>
  <circle cx="66" cy="23" r="6" fill="#22c55e"/>

  <!-- Title Bar Label -->
  <text x="{width // 2}" y="27" class="mono" font-size="12" font-weight="700" text-anchor="middle" fill="{t["title"]}" letter-spacing="1">rubendran@github: ~/profile</text>

  <!-- Subtle Pixel Details -->
  {pixels_svg}

  <!-- Illustrative Terminal Sequence -->
{chr(10).join(lines_svg)}

  <!-- Blinking Cursor -->
  <rect class="cursor" x="38" y="252" width="11" height="16" fill="{t["accent_1"]}"/>
  <text x="58" y="264" class="mono" font-size="11.5" fill="{t["muted"]}"># illustrative terminal animation</text>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme_name in ("dark", "light"):
        (ASSETS_DIR / f"footer-{theme_name}.svg").write_text(render_footer_svg(theme_name), encoding="utf-8")
    print("Generated footer-dark.svg and footer-light.svg")


if __name__ == "__main__":
    main()
