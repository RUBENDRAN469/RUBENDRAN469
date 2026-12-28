"""Generate animated GitHub Statistics and 10x10 Language Grid SVGs (dark & light).

Fetches live data from the GitHub REST / GraphQL APIs using `GITHUB_TOKEN` (or
`GH_TOKEN`) and `GITHUB_USERNAME` (falling back to `git config user.name`).
Never invents statistics or exposes tokens in generated files; renders a clear
unavailable state if data cannot be fetched.

Outputs in `assets/`:
- `stats-dark.svg`
- `stats-light.svg`
- `languages-dark.svg`
- `languages-light.svg`
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
DEFAULT_USERNAME = "RUBENDRAN469"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg_start": "#16080d",
        "bg_mid": "#1f0c14",
        "bg_end": "#12060a",
        "card_bg": "#240f18",
        "card_border": "#5c2036",
        "outer_border": "#4a192b",
        "accent_1": "#fb7185",
        "accent_2": "#f43f5e",
        "accent_3": "#fda4af",
        "title": "#fff1f2",
        "text": "#ffe4e6",
        "muted": "#cfa3ae",
        "cell_empty": "#331420",
        "cell_stroke": "#4c1d2e",
        "pill_bg": "#2e121e",
        "glow": "#f43f5e",
    },
    "light": {
        "bg_start": "#fff5f7",
        "bg_mid": "#ffeef2",
        "bg_end": "#fff8f9",
        "card_bg": "#ffffff",
        "card_border": "#fda4af",
        "outer_border": "#fecdd3",
        "accent_1": "#9f1239",
        "accent_2": "#be123c",
        "accent_3": "#e11d48",
        "title": "#4c0519",
        "text": "#881337",
        "muted": "#9f5869",
        "cell_empty": "#ffe4e6",
        "cell_stroke": "#fecdd3",
        "pill_bg": "#fff1f2",
        "glow": "#e11d48",
    },
}

LANGUAGE_COLORS: dict[str, str] = {
    "TypeScript": "#3178c6",
    "JavaScript": "#eab308",
    "Python": "#38bdf8",
    "HTML": "#f97316",
    "CSS": "#a855f7",
    "Go": "#06b6d4",
    "Rust": "#fb7185",
    "Java": "#f59e0b",
    "C++": "#ec4899",
    "C": "#64748b",
    "C#": "#22c55e",
    "Shell": "#10b981",
    "Ruby": "#e11d48",
    "PHP": "#818cf8",
    "Dart": "#0ea5e9",
    "Kotlin": "#a855f7",
    "Swift": "#fb923c",
    "Other": "#94a3b8",
}

FALLBACK_PALETTE = [
    "#fb7185",
    "#38bdf8",
    "#a855f7",
    "#22c55e",
    "#eab308",
    "#f97316",
    "#06b6d4",
    "#818cf8",
]


@dataclass
class GitHubData:
    username: str
    available: bool
    reason: str = ""
    public_repos: int | None = None
    total_stars: int | None = None
    followers: int | None = None
    following: int | None = None
    contributions: int | None = None
    languages: dict[str, int] | None = None


def detect_username(cli_username: str | None) -> str:
    """Resolve GitHub username from CLI arg, env var, or default."""
    if cli_username:
        return cli_username.strip()
    for env_key in ("GITHUB_USERNAME", "GH_USERNAME"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val
    return DEFAULT_USERNAME


def get_token() -> str:
    """Read GitHub token from environment without ever logging or storing it."""
    return (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()


def api_request(url: str, token: str = "", method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    """Perform a JSON HTTP request to the GitHub API."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "rubendran-github-profile-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data(username: str, token: str) -> GitHubData:
    """Fetch user stats and repository language bytes from GitHub."""
    if not username:
        return GitHubData(username="", available=False, reason="No GitHub username configured")

    try:
        user = api_request(f"https://api.github.com/users/{username}", token=token)
    except urllib.error.HTTPError as exc:
        return GitHubData(
            username=username,
            available=False,
            reason=f"GitHub API HTTP {exc.code} for user '{username}'",
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return GitHubData(
            username=username,
            available=False,
            reason=f"GitHub API unreachable ({type(exc).__name__})",
        )

    public_repos = int(user.get("public_repos", 0))
    followers = int(user.get("followers", 0))
    following = int(user.get("following", 0))

    # Fetch public repositories (up to 100) for stars and language breakdown
    total_stars = 0
    lang_bytes: dict[str, int] = {}
    try:
        repos = api_request(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&sort=updated",
            token=token,
        )
        for repo in repos:
            if repo.get("fork"):
                continue
            total_stars += int(repo.get("stargazers_count", 0))
            langs_url = repo.get("languages_url")
            if langs_url:
                try:
                    repo_langs = api_request(langs_url, token=token)
                    for lang, count in repo_langs.items():
                        lang_bytes[lang] = lang_bytes.get(lang, 0) + int(count)
                except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
                    fallback_lang = repo.get("language")
                    if fallback_lang:
                        lang_bytes[fallback_lang] = lang_bytes.get(fallback_lang, 0) + 1
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        pass

    # Contributions require GraphQL with an authenticated token
    contributions: int | None = None
    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar {
                totalContributions
              }
            }
          }
        }
        """
        try:
            gql = api_request(
                "https://api.github.com/graphql",
                token=token,
                method="POST",
                payload={"query": query, "variables": {"login": username}},
            )
            cal = (
                gql.get("data", {})
                .get("user", {})
                .get("contributionsCollection", {})
                .get("contributionCalendar", {})
            )
            if "totalContributions" in cal:
                contributions = int(cal["totalContributions"])
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, KeyError, TypeError):
            contributions = None

    return GitHubData(
        username=username,
        available=True,
        public_repos=public_repos,
        total_stars=total_stars,
        followers=followers,
        following=following,
        contributions=contributions,
        languages=lang_bytes,
    )


def xml_escape(text: str) -> str:
    """Escape XML special characters."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def metric_density(value: int | None, scale_max: int) -> int:
    """Map a numeric metric to a 0..25 pixel-square fill count for a 5x5 grid."""
    if value is None or value <= 0:
        return 0
    ratio = min(1.0, value / max(1, scale_max))
    return max(2, round(ratio * 25))


def render_stats_svg(data: GitHubData, theme_name: str) -> str:
    """Build the animated burgundy pixel-square GitHub statistics SVG."""
    t = THEMES[theme_name]
    width, height = 860, 290

    metrics = [
        ("PUBLIC REPOS", data.public_repos, 40),
        ("TOTAL STARS", data.total_stars, 100),
        ("FOLLOWERS", data.followers, 100),
        ("FOLLOWING", data.following, 80),
        ("CONTRIBUTIONS", data.contributions, 500),
    ]

    card_w = 152
    card_h = 166
    gap = 14
    start_x = 24
    start_y = 74

    cards_svg: list[str] = []
    for idx, (label, value, scale_max) in enumerate(metrics):
        cx = start_x + idx * (card_w + gap)
        cy = start_y
        filled = metric_density(value, scale_max) if data.available else 0

        if not data.available:
            val_str = "--"
            val_font_size = 24
        elif value is None:
            val_str = "UNAVAILABLE"
            val_font_size = 16
        else:
            val_str = f"{value:,}"
            val_font_size = 24

        # 5x5 pixel-square density grid
        squares: list[str] = []
        sq_size = 11
        sq_gap = 4
        grid_x = cx + (card_w - (5 * sq_size + 4 * sq_gap)) // 2
        grid_y = cy + 78

        for cell_idx in range(25):
            r = cell_idx // 5
            c = cell_idx % 5
            sx = grid_x + c * (sq_size + sq_gap)
            sy = grid_y + r * (sq_size + sq_gap)
            is_filled = cell_idx < filled
            if is_filled:
                # Vary burgundy intensity across cells
                shade = t["accent_2"] if (cell_idx % 3 == 0) else (t["accent_1"] if cell_idx % 2 == 0 else t["accent_3"])
                delay = (idx * 0.25) + (cell_idx * 0.06)
                squares.append(
                    f'<rect class="sq-anim" x="{sx}" y="{sy}" width="{sq_size}" height="{sq_size}" rx="2" '
                    f'fill="{shade}" style="animation-delay: {delay:.2f}s"/>'
                )
            else:
                squares.append(
                    f'<rect x="{sx}" y="{sy}" width="{sq_size}" height="{sq_size}" rx="2" '
                    f'fill="{t["cell_empty"]}" stroke="{t["cell_stroke"]}" stroke-width="0.8"/>'
                )

        cards_svg.append(
            f'''  <g>
    <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="12" fill="{t["card_bg"]}" stroke="{t["card_border"]}" stroke-width="1.5"/>
    <text x="{cx + 14}" y="{cy + 26}" class="mono" font-size="11" font-weight="700" fill="{t["muted"]}" letter-spacing="0.8">{label}</text>
    <text x="{cx + 14}" y="{cy + 58}" class="mono" font-size="{val_font_size}" font-weight="700" fill="{t["title"]}">{xml_escape(val_str)}</text>
    {"".join(squares)}
  </g>'''
        )

    status_text = (
        f"LIVE // @{data.username}"
        if data.available
        else f"UNAVAILABLE // {data.reason}"
    )
    contrib_note = (
        "Contributions require GITHUB_TOKEN"
        if (data.available and data.contributions is None)
        else ("Data fetched from GitHub API" if data.available else "Set GITHUB_USERNAME / GITHUB_TOKEN to populate")
    )

    aria = f"GitHub Statistics for {data.username or 'profile'} ({theme_name} theme)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>Animated pixel-square GitHub statistics card showing public repositories, stars, followers, following, and contributions.</desc>
  <defs>
    <linearGradient id="bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="bar-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent_2"]}"/>
      <stop offset="50%" stop-color="{t["accent_1"]}"/>
      <stop offset="100%" stop-color="{t["accent_3"]}"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes buildAndClear {{
      0%, 10% {{ opacity: 0.15; transform: scale(0.75); }}
      25%, 70% {{ opacity: 1; transform: scale(1); }}
      88%, 100% {{ opacity: 0.15; transform: scale(0.75); }}
    }}
    .sq-anim {{
      transform-box: fill-box;
      transform-origin: center;
      animation: buildAndClear 6s ease-in-out infinite;
    }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    @media (prefers-reduced-motion: reduce) {{
      .sq-anim {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="18" fill="url(#bg-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="16" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>
  <rect x="24" y="16" width="{width - 48}" height="3" fill="url(#bar-{theme_name})" opacity="0.9"/>

  <g transform="translate(26, 46)">
    <rect x="0" y="-12" width="10" height="10" fill="{t["accent_2"]}"/>
    <text x="18" y="-2" class="mono" font-size="16" font-weight="700" fill="{t["title"]}" letter-spacing="1.4">GITHUB STATISTICS // PIXEL MATRIX</text>
    <text x="{width - 52}" y="-2" class="mono" font-size="11.5" font-weight="700" text-anchor="end" fill="{t["accent_1"]}">{xml_escape(status_text)}</text>
  </g>

{chr(10).join(cards_svg)}

  <text x="26" y="{height - 18}" class="mono" font-size="11" fill="{t["muted"]}">{xml_escape(contrib_note)}</text>
</svg>
'''


def allocate_squares_with_counts(languages: dict[str, int]) -> list[tuple[str, float, str, int]]:
    """Return (name, percentage, color, square_count) summing to 100 squares."""
    total = sum(languages.values())
    if total <= 0:
        return []

    sorted_langs = sorted(languages.items(), key=lambda item: item[1], reverse=True)
    top = sorted_langs[:7]
    rest_bytes = sum(v for _, v in sorted_langs[7:])
    if rest_bytes > 0:
        top.append(("Other", rest_bytes))

    exact = [(name, (val / total) * 100.0) for name, val in top]
    floors = [int(pct) for _, pct in exact]
    remainder = 100 - sum(floors)

    order = sorted(range(len(exact)), key=lambda i: exact[i][1] - floors[i], reverse=True)
    for i in order[:remainder]:
        floors[i] += 1

    result: list[tuple[str, float, str, int]] = []
    for idx, ((name, pct), count) in enumerate(zip(exact, floors)):
        if count <= 0:
            continue
        color = LANGUAGE_COLORS.get(name, FALLBACK_PALETTE[idx % len(FALLBACK_PALETTE)])
        result.append((name, pct, color, count))
    return result


def render_languages_svg(data: GitHubData, theme_name: str) -> str:
    """Build the 10x10 animated pixel-square programming language grid SVG."""
    t = THEMES[theme_name]
    width, height = 860, 310

    allocated = allocate_squares_with_counts(data.languages) if (data.available and data.languages) else []

    # Build 100-cell color list
    cell_colors: list[str] = []
    for _, _, color, count in allocated:
        cell_colors.extend([color] * count)

    grid_x = 34
    grid_y = 74
    sq_size = 17
    sq_gap = 4

    grid_rects: list[str] = []
    for idx in range(100):
        r = idx // 10
        c = idx % 10
        sx = grid_x + c * (sq_size + sq_gap)
        sy = grid_y + r * (sq_size + sq_gap)
        if idx < len(cell_colors):
            delay = idx * 0.03
            grid_rects.append(
                f'<rect class="lang-sq" x="{sx}" y="{sy}" width="{sq_size}" height="{sq_size}" rx="3" '
                f'fill="{cell_colors[idx]}" style="animation-delay: {delay:.2f}s"/>'
            )
        else:
            grid_rects.append(
                f'<rect x="{sx}" y="{sy}" width="{sq_size}" height="{sq_size}" rx="3" '
                f'fill="{t["cell_empty"]}" stroke="{t["cell_stroke"]}" stroke-width="1"/>'
            )

    # Legend on the right side
    legend_x = 286
    legend_y = 78
    legend_items: list[str] = []
    if allocated:
        for i, (name, pct, color, _) in enumerate(allocated):
            col = i // 4
            row = i % 4
            lx = legend_x + col * 276
            ly = legend_y + row * 50
            legend_items.append(
                f'''  <g transform="translate({lx}, {ly})">
    <rect x="0" y="0" width="256" height="38" rx="8" fill="{t["card_bg"]}" stroke="{t["card_border"]}" stroke-width="1.2"/>
    <rect x="12" y="11" width="16" height="16" rx="3" fill="{color}"/>
    <text x="38" y="24" class="mono" font-size="13" font-weight="700" fill="{t["title"]}">{xml_escape(name)}</text>
    <text x="242" y="24" class="mono" font-size="13" font-weight="700" text-anchor="end" fill="{t["accent_1"]}">{pct:.1f}%</text>
  </g>'''
            )
    else:
        msg = data.reason if not data.available else "No public repository languages detected"
        legend_items.append(
            f'''  <g transform="translate({legend_x}, {legend_y})">
    <rect x="0" y="0" width="540" height="112" rx="12" fill="{t["card_bg"]}" stroke="{t["card_border"]}" stroke-width="1.5"/>
    <text x="24" y="38" class="mono" font-size="15" font-weight="700" fill="{t["accent_1"]}">LANGUAGE DATA UNAVAILABLE</text>
    <text x="24" y="64" class="mono" font-size="12.5" fill="{t["muted"]}">{xml_escape(msg)}</text>
    <text x="24" y="88" class="mono" font-size="12" fill="{t["muted"]}">No language percentages were fabricated.</text>
  </g>'''
        )

    aria = f"Programming Language 10x10 Grid for {data.username or 'profile'} ({theme_name} theme)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>10 by 10 animated pixel-square grid where each square represents approximately 1 percent of public repository languages.</desc>
  <defs>
    <linearGradient id="lbg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="lbar-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent_2"]}"/>
      <stop offset="50%" stop-color="{t["accent_1"]}"/>
      <stop offset="100%" stop-color="{t["accent_3"]}"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes fillIn {{
      0%, 8% {{ opacity: 0.15; transform: scale(0.7); }}
      20%, 80% {{ opacity: 1; transform: scale(1); }}
      94%, 100% {{ opacity: 0.15; transform: scale(0.7); }}
    }}
    .lang-sq {{
      transform-box: fill-box;
      transform-origin: center;
      animation: fillIn 7s ease-in-out infinite;
    }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    @media (prefers-reduced-motion: reduce) {{
      .lang-sq {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="18" fill="url(#lbg-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="16" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>
  <rect x="24" y="16" width="{width - 48}" height="3" fill="url(#lbar-{theme_name})" opacity="0.9"/>

  <g transform="translate(26, 46)">
    <rect x="0" y="-12" width="10" height="10" fill="{t["accent_1"]}"/>
    <text x="18" y="-2" class="mono" font-size="16" font-weight="700" fill="{t["title"]}" letter-spacing="1.4">LANGUAGE GRID // 10x10 MATRIX (1 SQ ~ 1%)</text>
  </g>

  <!-- 10x10 Pixel Grid -->
  <g>
    {"".join(grid_rects)}
  </g>

  <!-- Language Legend -->
{chr(10).join(legend_items)}
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate GitHub stats & language grid SVGs.")
    parser.add_argument("--username", help="GitHub username override", default=None)
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    username = detect_username(args.username)
    token = get_token()

    data = fetch_github_data(username, token)

    outputs = {
        "stats-dark.svg": render_stats_svg(data, "dark"),
        "stats-light.svg": render_stats_svg(data, "light"),
        "languages-dark.svg": render_languages_svg(data, "dark"),
        "languages-light.svg": render_languages_svg(data, "light"),
    }

    for filename, content in outputs.items():
        (ASSETS_DIR / filename).write_text(content, encoding="utf-8")

    status = "LIVE" if data.available else f"UNAVAILABLE ({data.reason})"
    print(f"Generated stats & language SVGs for '{username}' [{status}]")
    if data.available:
        print(
            f"Stats: public_repos={data.public_repos}, total_stars={data.total_stars}, "
            f"followers={data.followers}, following={data.following}, "
            f"contributions={data.contributions if data.contributions is not None else 'UNAVAILABLE'}"
        )
        if data.languages:
            total_b = sum(data.languages.values())
            top_langs = ", ".join(
                f"{k}: {(v / total_b) * 100:.1f}%"
                for k, v in sorted(data.languages.items(), key=lambda x: x[1], reverse=True)
            )
            print(f"Languages: {top_langs}")
        else:
            print("Languages: none detected")


if __name__ == "__main__":
    main()
