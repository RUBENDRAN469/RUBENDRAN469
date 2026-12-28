"""Generate animated dark and light SVG project showcase cards for Milestone 5.

Reuses theme palettes, asset paths, and XML escaping from `generate_github_stats.py`.
Uses only the confirmed project names, descriptions, and live URLs.

Outputs in `assets/`:
- `project-1-dark.svg`, `project-1-light.svg`
- `project-2-dark.svg`, `project-2-light.svg`
- `project-3-dark.svg`, `project-3-light.svg`
- `project-4-dark.svg`, `project-4-light.svg`
"""

from __future__ import annotations

import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from generate_github_stats import ASSETS_DIR, THEMES, xml_escape  # noqa: E402


@dataclass(frozen=True)
class Project:
    number: str
    title: str
    url: str
    description: str
    tags: tuple[str, ...]


PROJECTS: tuple[Project, ...] = (
    Project(
        number="01",
        title="InterviewIQ AI",
        url="https://interviewai-two-wine.vercel.app/",
        description="AI-powered mock interview platform with interview questions, voice interaction, performance feedback, and reports.",
        tags=("AI", "VOICE", "REPORTS"),
    ),
    Project(
        number="02",
        title="Wake & Oats",
        url="https://wake-and-oats.vercel.app/",
        description="Modern food and breakfast website with a responsive user interface.",
        tags=("WEB", "RESPONSIVE UI", "FOOD"),
    ),
    Project(
        number="03",
        title="Aurea Nutrition",
        url="https://supplement-shop-2.vercel.app/",
        description="Supplement e-commerce storefront with product catalogue, shopping cart, and checkout.",
        tags=("E-COMMERCE", "CATALOGUE", "CHECKOUT"),
    ),
    Project(
        number="04",
        title="EduPilotsAI",
        url="https://edupilotsai.vercel.app/",
        description="AI-powered educational application.",
        tags=("AI", "EDUCATION", "WEB APP"),
    ),
)


def render_project_svg(project: Project, theme_name: str) -> str:
    """Render a single animated burgundy pixel-art project showcase card SVG."""
    t = THEMES[theme_name]
    width, height = 860, 174

    # Animated pixel-square border strips (top & bottom)
    border_squares: list[str] = []
    sq_size = 6
    sq_step = 18
    for i, x in enumerate(range(24, width - 24, sq_step)):
        delay = (i * 0.06) % 2.4
        shade = t["accent_2"] if i % 3 == 0 else (t["accent_1"] if i % 2 == 0 else t["accent_3"])
        border_squares.append(
            f'<rect class="b-sq" x="{x}" y="12" width="{sq_size}" height="{sq_size}" rx="1" '
            f'fill="{shade}" style="animation-delay: {delay:.2f}s"/>'
        )
        border_squares.append(
            f'<rect class="b-sq" x="{x}" y="{height - 18}" width="{sq_size}" height="{sq_size}" rx="1" '
            f'fill="{shade}" style="animation-delay: {delay + 0.35:.2f}s"/>'
        )

    # Wrap description to max 2 clean lines
    wrapped = textwrap.wrap(project.description, width=72)[:2]
    desc_lines = "".join(
        f'<text x="122" y="{88 + idx * 20}" class="sans" font-size="13.5" fill="{t["text"]}">{xml_escape(line)}</text>'
        for idx, line in enumerate(wrapped)
    )

    # Label pills based only on known project info
    pills_svg: list[str] = []
    px = 122
    pill_y = 126
    for idx, tag in enumerate(project.tags):
        pw = max(64, len(tag) * 8 + 24)
        border = t["accent_2"] if idx == 0 else t["card_border"]
        pills_svg.append(
            f'<rect x="{px}" y="{pill_y}" width="{pw}" height="22" rx="4" fill="{t["pill_bg"]}" stroke="{border}" stroke-width="1"/>'
            f'<text x="{px + pw / 2:.1f}" y="{pill_y + 15}" class="mono" font-size="10.5" font-weight="700" text-anchor="middle" fill="{t["accent_1"]}">{xml_escape(tag)}</text>'
        )
        px += pw + 10

    short_url = project.url.replace("https://", "").rstrip("/")
    aria = f"Project {project.number}: {project.title} ({theme_name} theme)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>{xml_escape(project.description)} Live URL: {xml_escape(project.url)}</desc>
  <defs>
    <linearGradient id="pbg-{project.number}-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="pglow-{project.number}-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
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
    @keyframes badgePulse {{
      0%, 100% {{ opacity: 0.85; }}
      50% {{ opacity: 1; }}
    }}
    .b-sq {{
      transform-box: fill-box;
      transform-origin: center;
      animation: pixelReveal 4.8s ease-in-out infinite;
    }}
    .badge {{ animation: badgePulse 3.2s ease-in-out infinite; }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    @media (prefers-reduced-motion: reduce) {{
      .b-sq, .badge {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <!-- Card Background -->
  <rect width="{width}" height="{height}" rx="16" fill="url(#pbg-{project.number}-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="14" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>

  <!-- Animated Pixel-Square Border -->
  {"".join(border_squares)}

  <!-- Inner Subtle Glow Panel -->
  <rect x="22" y="28" width="{width - 44}" height="{height - 56}" rx="12" fill="{t["card_bg"]}" stroke="{t["card_border"]}" stroke-width="1.4"/>

  <!-- Project Number Pixel Badge -->
  <g class="badge" transform="translate(38, 46)">
    <rect x="0" y="0" width="66" height="66" rx="10" fill="{t["pill_bg"]}" stroke="url(#pglow-{project.number}-{theme_name})" stroke-width="2"/>
    <rect x="6" y="6" width="5" height="5" fill="{t["accent_2"]}"/>
    <rect x="55" y="6" width="5" height="5" fill="{t["accent_1"]}"/>
    <rect x="6" y="55" width="5" height="5" fill="{t["accent_1"]}"/>
    <rect x="55" y="55" width="5" height="5" fill="{t["accent_3"]}"/>
    <text x="33" y="42" class="mono" font-size="24" font-weight="700" text-anchor="middle" fill="{t["title"]}">{project.number}</text>
  </g>

  <!-- Project Title -->
  <text x="122" y="62" class="mono" font-size="20" font-weight="700" fill="{t["title"]}" letter-spacing="0.8">{xml_escape(project.title)}</text>

  <!-- Live URL Pill -->
  <g transform="translate(592, 42)">
    <rect x="0" y="0" width="230" height="24" rx="5" fill="{t["pill_bg"]}" stroke="{t["accent_2"]}" stroke-width="1"/>
    <text x="115" y="16" class="mono" font-size="10.5" font-weight="700" text-anchor="middle" fill="{t["accent_1"]}">{xml_escape(short_url)}</text>
  </g>

  <!-- Description -->
  {desc_lines}

  <!-- Tag Pills -->
  {"".join(pills_svg)}

  <!-- Bottom Right Arrow Indicator -->
  <text x="820" y="141" class="mono" font-size="12" font-weight="700" text-anchor="end" fill="{t["muted"]}">LIVE DEMO -&gt;</text>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for idx, project in enumerate(PROJECTS, start=1):
        for theme_name in ("dark", "light"):
            out = ASSETS_DIR / f"project-{idx}-{theme_name}.svg"
            out.write_text(render_project_svg(project, theme_name), encoding="utf-8")
    print(f"Generated {len(PROJECTS) * 2} project showcase SVGs in assets/")


if __name__ == "__main__":
    main()
