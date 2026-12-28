"""Generate animated dark and light Social Links & Contact SVG cards (Milestone 6).

Reuses theme palettes, asset paths, and XML escaping from `generate_github_stats.py`.
Only displays configured social links; unconfigured placeholders (LinkedIn,
Instagram, Email) remain hidden from both the SVG and README output.

Outputs in `assets/`:
- `social-dark.svg`
- `social-light.svg`
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from generate_github_stats import ASSETS_DIR, THEMES, xml_escape  # noqa: E402

# Confirmed link + clearly marked configurable placeholders (leave empty to hide)
SOCIAL_LINKS: list[dict[str, str]] = [
    {
        "id": "github",
        "label": "GitHub",
        "display": "github.com/RUBENDRAN469",
        "url": os.environ.get("SOCIAL_GITHUB", "https://github.com/RUBENDRAN469").strip(),
    },
    {
        "id": "linkedin",
        "label": "LinkedIn",
        "display": os.environ.get("SOCIAL_LINKEDIN_DISPLAY", "").strip(),
        "url": os.environ.get("SOCIAL_LINKEDIN", "").strip(),  # Placeholder: set to display
    },
    {
        "id": "instagram",
        "label": "Instagram",
        "display": os.environ.get("SOCIAL_INSTAGRAM_DISPLAY", "").strip(),
        "url": os.environ.get("SOCIAL_INSTAGRAM", "").strip(),  # Placeholder: set to display
    },
    {
        "id": "email",
        "label": "Email",
        "display": os.environ.get("SOCIAL_EMAIL_DISPLAY", "").strip(),
        "url": os.environ.get("SOCIAL_EMAIL", "").strip(),  # Placeholder: set to display
    },
]


def get_configured_links() -> list[dict[str, str]]:
    """Return only social links with a non-empty URL."""
    return [item for item in SOCIAL_LINKS if item["url"]]


def github_icon(color: str) -> str:
    """Minimal vector GitHub mark."""
    return (
        f'<path fill="{color}" fill-rule="evenodd" clip-rule="evenodd" '
        'd="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56 '
        '0-.28-.01-1.02-.02-2-3.2.7-3.88-1.54-3.88-1.54-.52-1.33-1.28-1.69-1.28-1.69-1.05-.72.08-.7.08-.7 '
        '1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.68 '
        '0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 '
        '3.17-1.18 3.17-1.18.62 1.58.23 2.75.11 3.04.74.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.39-5.25 5.67.41.36.78 '
        '1.06.78 2.13 0 1.54-.01 2.78-.01 3.16 0 .31.21.67.8.56A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z"/>'
    )


def render_social_svg(theme_name: str) -> str:
    """Render the animated burgundy social links & contact card SVG."""
    t = THEMES[theme_name]
    links = get_configured_links()
    width, height = 860, 186

    # Animated pixel-square top & bottom borders
    border_squares: list[str] = []
    for i, x in enumerate(range(24, width - 24, 18)):
        delay = (i * 0.06) % 2.4
        shade = t["accent_2"] if i % 3 == 0 else (t["accent_1"] if i % 2 == 0 else t["accent_3"])
        border_squares.append(
            f'<rect class="b-sq" x="{x}" y="12" width="6" height="6" rx="1" fill="{shade}" style="animation-delay: {delay:.2f}s"/>'
        )
        border_squares.append(
            f'<rect class="b-sq" x="{x}" y="{height - 18}" width="6" height="6" rx="1" fill="{shade}" style="animation-delay: {delay + 0.35:.2f}s"/>'
        )

    # Render configured link buttons centered horizontally
    btn_w = 270
    btn_h = 46
    btn_gap = 16
    total_w = len(links) * btn_w + max(0, len(links) - 1) * btn_gap
    start_x = (width - total_w) // 2
    btn_y = 104

    buttons_svg: list[str] = []
    for idx, item in enumerate(links):
        bx = start_x + idx * (btn_w + btn_gap)
        delay = idx * 0.2
        display = item["display"] or item["url"].replace("https://", "").replace("mailto:", "")
        icon_svg = f'<g transform="translate({bx + 14}, {btn_y + 11}) scale(0.95)">{github_icon(t["accent_1"])}</g>' if item["id"] == "github" else ""
        text_x = bx + 48 if icon_svg else bx + 20
        buttons_svg.append(
            f'''  <g class="link-btn" style="animation-delay: {delay:.2f}s">
    <rect x="{bx}" y="{btn_y}" width="{btn_w}" height="{btn_h}" rx="10" fill="{t["pill_bg"]}" stroke="{t["accent_2"]}" stroke-width="1.6"/>
    {icon_svg}
    <text x="{text_x}" y="{btn_y + 20}" class="mono" font-size="11" font-weight="700" fill="{t["muted"]}">{xml_escape(item["label"].upper())}</text>
    <text x="{text_x}" y="{btn_y + 36}" class="mono" font-size="12" font-weight="700" fill="{t["title"]}">{xml_escape(display)}</text>
  </g>'''
        )

    aria = f"Connect With Me — Social Links & Contact ({theme_name} theme)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>Animated contact card featuring confirmed GitHub profile link and collaboration invitation.</desc>
  <defs>
    <linearGradient id="sbg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="sglow-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent_2"]}"/>
      <stop offset="50%" stop-color="{t["accent_1"]}"/>
      <stop offset="100%" stop-color="{t["accent_3"]}"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes pixelReveal {{
      0%, 10% {{ opacity: 0.2; transform: scale(0.7); }}
      28%, 74% {{ opacity: 0.95; transform: scale(1); }}
      92%, 100% {{ opacity: 0.2; transform: scale(0.7); }}
    }}
    @keyframes btnGlow {{
      0%, 100% {{ opacity: 0.92; }}
      50% {{ opacity: 1; }}
    }}
    .b-sq {{
      transform-box: fill-box;
      transform-origin: center;
      animation: pixelReveal 4.8s ease-in-out infinite;
    }}
    .link-btn {{ animation: btnGlow 3.2s ease-in-out infinite; }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    @media (prefers-reduced-motion: reduce) {{
      .b-sq, .link-btn {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="18" fill="url(#sbg-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="16" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>
  {"".join(border_squares)}

  <rect x="24" y="28" width="{width - 48}" height="{height - 56}" rx="12" fill="{t["card_bg"]}" stroke="{t["card_border"]}" stroke-width="1.4"/>

  <text x="{width // 2}" y="58" class="mono" font-size="16" font-weight="700" text-anchor="middle" fill="{t["title"]}" letter-spacing="1.6">CONNECT WITH ME // OPEN TO COLLABORATE</text>
  <text x="{width // 2}" y="82" class="sans" font-size="13.5" text-anchor="middle" fill="{t["muted"]}">Let&apos;s build useful, well-crafted software together.</text>

{chr(10).join(buttons_svg)}
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme_name in ("dark", "light"):
        (ASSETS_DIR / f"social-{theme_name}.svg").write_text(render_social_svg(theme_name), encoding="utf-8")
    active = [item["label"] for item in get_configured_links()]
    print(f"Generated social-dark.svg and social-light.svg (active links: {', '.join(active)})")


if __name__ == "__main__":
    main()
