"""Generate animated GitHub Contribution Calendar and Activity Summary SVGs.

Reuses theme palettes, username/token resolution, and API helpers from
`generate_github_stats.py`. Fetches the latest 52 weeks of contribution data via
GitHub GraphQL when `GITHUB_TOKEN` or `GH_TOKEN` is available; never invents
contribution history or streaks and renders a clear UNAVAILABLE state if
authentication is missing or the request fails.

Outputs in `assets/`:
- `contributions-dark.svg`
- `contributions-light.svg`
- `activity-dark.svg`
- `activity-light.svg`
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# Allow importing sibling module when executed as `python scripts/generate_contributions.py`
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from generate_github_stats import (  # noqa: E402
    ASSETS_DIR,
    THEMES,
    api_request,
    detect_username,
    get_token,
    xml_escape,
)

INTENSITY_RAMPS: dict[str, list[str]] = {
    "dark": ["#331420", "#6b1d36", "#9f1239", "#e11d48", "#fb7185"],
    "light": ["#ffe4e6", "#fecdd3", "#fda4af", "#e11d48", "#881337"],
}

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@dataclass
class ContributionDay:
    date: str
    count: int
    weekday: int


@dataclass
class ContributionData:
    username: str
    available: bool
    reason: str = ""
    total_contributions: int | None = None
    weeks: list[list[ContributionDay]] | None = None
    current_streak: int | None = None
    longest_streak: int | None = None
    most_active_date: str | None = None
    most_active_count: int | None = None


def compute_streaks(days: list[ContributionDay]) -> tuple[int, int, str | None, int | None]:
    """Compute (current_streak, longest_streak, most_active_date, most_active_count)."""
    if not days:
        return 0, 0, None, None

    ordered = sorted(days, key=lambda d: d.date)

    # Longest streak
    longest = 0
    run = 0
    for d in ordered:
        if d.count > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    # Current streak (walk backwards; allow today=0 if yesterday had activity)
    current = 0
    idx = len(ordered) - 1
    if idx >= 0 and ordered[idx].count == 0:
        idx -= 1
    while idx >= 0 and ordered[idx].count > 0:
        current += 1
        idx -= 1

    best_day = max(ordered, key=lambda d: d.count)
    if best_day.count > 0:
        return current, longest, best_day.date, best_day.count
    return current, longest, None, 0


def fetch_contribution_data(username: str, token: str) -> ContributionData:
    """Fetch 52-week contribution calendar from GitHub GraphQL API."""
    if not token:
        return ContributionData(
            username=username,
            available=False,
            reason="GITHUB_TOKEN / GH_TOKEN required for GraphQL contribution data",
        )

    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                weekday
              }
            }
          }
        }
      }
    }
    """
    try:
        res = api_request(
            "https://api.github.com/graphql",
            token=token,
            method="POST",
            payload={"query": query, "variables": {"login": username}},
        )
    except urllib.error.HTTPError as exc:
        return ContributionData(
            username=username,
            available=False,
            reason=f"GitHub GraphQL HTTP {exc.code}",
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return ContributionData(
            username=username,
            available=False,
            reason=f"GitHub GraphQL unreachable ({type(exc).__name__})",
        )

    if res.get("errors"):
        msg = res["errors"][0].get("message", "GraphQL error")
        return ContributionData(username=username, available=False, reason=msg)

    user_node = (res.get("data") or {}).get("user")
    if not user_node:
        return ContributionData(
            username=username,
            available=False,
            reason=f"GitHub user '{username}' not found",
        )

    cal = (user_node.get("contributionsCollection") or {}).get("contributionCalendar") or {}
    raw_weeks = cal.get("weeks") or []
    weeks_52 = raw_weeks[-52:]

    parsed_weeks: list[list[ContributionDay]] = []
    flat_days: list[ContributionDay] = []
    for w in weeks_52:
        week_days: list[ContributionDay] = []
        for d in w.get("contributionDays", []):
            cd = ContributionDay(
                date=str(d["date"]),
                count=int(d["contributionCount"]),
                weekday=int(d["weekday"]),
            )
            week_days.append(cd)
            flat_days.append(cd)
        parsed_weeks.append(week_days)

    cur_streak, long_streak, best_date, best_count = compute_streaks(flat_days)

    return ContributionData(
        username=username,
        available=True,
        total_contributions=int(cal.get("totalContributions", 0)),
        weeks=parsed_weeks,
        current_streak=cur_streak,
        longest_streak=long_streak,
        most_active_date=best_date,
        most_active_count=best_count,
    )


def intensity_level(count: int, max_count: int) -> int:
    """Map contribution count to 0..4 color ramp level."""
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(4, count)
    ratio = count / max_count
    if ratio <= 0.25:
        return 1
    if ratio <= 0.50:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def render_contributions_svg(data: ContributionData, theme_name: str) -> str:
    """Render the 52-week x 7-row animated contribution calendar SVG."""
    t = THEMES[theme_name]
    ramp = INTENSITY_RAMPS[theme_name]
    width, height = 860, 240

    grid_x = 64
    grid_y = 84
    sq = 12
    gap = 3
    step = sq + gap  # 15px per week -> 52 * 15 = 780px

    squares_svg: list[str] = []
    month_labels_svg: list[str] = []

    if data.available and data.weeks:
        max_count = max((d.count for w in data.weeks for d in w), default=0)
        last_month = -1
        for w_idx, week in enumerate(data.weeks):
            wx = grid_x + w_idx * step
            if week:
                try:
                    dt = datetime.strptime(week[0].date, "%Y-%m-%d")
                    if dt.month != last_month and w_idx < 50:
                        month_labels_svg.append(
                            f'<text x="{wx}" y="{grid_y - 10}" class="mono" font-size="10.5" fill="{t["muted"]}">{MONTH_NAMES[dt.month - 1]}</text>'
                        )
                        last_month = dt.month
                except ValueError:
                    pass

            for day in week:
                wy = grid_y + day.weekday * step
                lvl = intensity_level(day.count, max_count)
                color = ramp[lvl]
                delay = (w_idx * 0.04) + (day.weekday * 0.02)
                if lvl > 0:
                    squares_svg.append(
                        f'<rect class="cal-sq" x="{wx}" y="{wy}" width="{sq}" height="{sq}" rx="2.5" '
                        f'fill="{color}" style="animation-delay: {delay:.2f}s">'
                        f'<title>{xml_escape(day.date)}: {day.count} contributions</title></rect>'
                    )
                else:
                    squares_svg.append(
                        f'<rect x="{wx}" y="{wy}" width="{sq}" height="{sq}" rx="2.5" '
                        f'fill="{color}" stroke="{t["cell_stroke"]}" stroke-width="0.6">'
                        f'<title>{xml_escape(day.date)}: 0 contributions</title></rect>'
                    )
    else:
        # Empty 52x7 grid + clear UNAVAILABLE banner
        for w_idx in range(52):
            wx = grid_x + w_idx * step
            for r_idx in range(7):
                wy = grid_y + r_idx * step
                squares_svg.append(
                    f'<rect x="{wx}" y="{wy}" width="{sq}" height="{sq}" rx="2.5" '
                    f'fill="{t["cell_empty"]}" stroke="{t["cell_stroke"]}" stroke-width="0.6"/>'
                )

    weekday_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    weekdays_svg = "".join(
        f'<text x="{grid_x - 10}" y="{grid_y + row * step + 10}" class="mono" font-size="10.5" text-anchor="end" fill="{t["muted"]}">{lbl}</text>'
        for row, lbl in weekday_labels
    )

    legend_x = width - 170
    legend_y = height - 28
    legend_boxes = "".join(
        f'<rect x="{legend_x + 38 + i * 16}" y="{legend_y - 10}" width="12" height="12" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(ramp)
    )

    status_text = (
        f"{data.total_contributions:,} CONTRIBUTIONS (52 WEEKS)"
        if data.available and data.total_contributions is not None
        else "UNAVAILABLE"
    )
    footer_note = (
        f"Live GraphQL calendar for @{data.username}"
        if data.available
        else f"UNAVAILABLE: {data.reason}"
    )

    aria = f"GitHub 52-Week Contribution Calendar for {data.username} ({theme_name} theme)"

    unavailable_overlay = ""
    if not data.available:
        unavailable_overlay = f'''
  <g transform="translate(230, 108)">
    <rect x="0" y="0" width="440" height="54" rx="10" fill="{t["card_bg"]}" stroke="{t["accent_2"]}" stroke-width="1.5" opacity="0.96"/>
    <text x="220" y="23" class="mono" font-size="13" font-weight="700" text-anchor="middle" fill="{t["accent_1"]}">CONTRIBUTION CALENDAR UNAVAILABLE</text>
    <text x="220" y="41" class="mono" font-size="11" text-anchor="middle" fill="{t["muted"]}">{xml_escape(data.reason)}</text>
  </g>'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>52-week GitHub contribution calendar using animated burgundy pixel squares.</desc>
  <defs>
    <linearGradient id="cbg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="cbar-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent_2"]}"/>
      <stop offset="50%" stop-color="{t["accent_1"]}"/>
      <stop offset="100%" stop-color="{t["accent_3"]}"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes calBuildClear {{
      0%, 8% {{ opacity: 0.15; transform: scale(0.75); }}
      22%, 76% {{ opacity: 1; transform: scale(1); }}
      92%, 100% {{ opacity: 0.15; transform: scale(0.75); }}
    }}
    .cal-sq {{
      transform-box: fill-box;
      transform-origin: center;
      animation: calBuildClear 7.5s ease-in-out infinite;
    }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    @media (prefers-reduced-motion: reduce) {{
      .cal-sq {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="18" fill="url(#cbg-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="16" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>
  <rect x="24" y="16" width="{width - 48}" height="3" fill="url(#cbar-{theme_name})" opacity="0.9"/>

  <g transform="translate(26, 46)">
    <rect x="0" y="-12" width="10" height="10" fill="{t["accent_2"]}"/>
    <text x="18" y="-2" class="mono" font-size="16" font-weight="700" fill="{t["title"]}" letter-spacing="1.4">CONTRIBUTION CALENDAR // 52 WEEKS</text>
    <text x="{width - 52}" y="-2" class="mono" font-size="11.5" font-weight="700" text-anchor="end" fill="{t["accent_1"]}">{xml_escape(status_text)}</text>
  </g>

  {"".join(month_labels_svg)}
  {weekdays_svg}
  {"".join(squares_svg)}
  {unavailable_overlay}

  <text x="26" y="{height - 18}" class="mono" font-size="11" fill="{t["muted"]}">{xml_escape(footer_note)}</text>
  <g>
    <text x="{legend_x}" y="{legend_y}" class="mono" font-size="10.5" fill="{t["muted"]}">Less</text>
    {legend_boxes}
    <text x="{legend_x + 124}" y="{legend_y}" class="mono" font-size="10.5" fill="{t["muted"]}">More</text>
  </g>
</svg>
'''


def render_activity_svg(data: ContributionData, theme_name: str) -> str:
    """Render the Contribution Activity Summary SVG (streaks, total, most active day)."""
    t = THEMES[theme_name]
    width, height = 860, 210

    if data.available:
        cur_val = f"{data.current_streak}d" if data.current_streak is not None else "UNAVAILABLE"
        long_val = f"{data.longest_streak}d" if data.longest_streak is not None else "UNAVAILABLE"
        tot_val = f"{data.total_contributions:,}" if data.total_contributions is not None else "UNAVAILABLE"
        if data.most_active_date and data.most_active_count:
            act_val = f"{data.most_active_count} ({data.most_active_date})"
        else:
            act_val = "0"
    else:
        cur_val = "UNAVAILABLE"
        long_val = "UNAVAILABLE"
        tot_val = "UNAVAILABLE"
        act_val = "UNAVAILABLE"

    cards = [
        ("CURRENT STREAK", cur_val, 8 if data.available and (data.current_streak or 0) > 0 else 0),
        ("LONGEST STREAK", long_val, 12 if data.available and (data.longest_streak or 0) > 0 else 0),
        ("YEAR CONTRIBUTIONS", tot_val, 14 if data.available and (data.total_contributions or 0) > 0 else 0),
        ("MOST ACTIVE DAY", act_val, 10 if data.available and (data.most_active_count or 0) > 0 else 0),
    ]

    card_w = 192
    card_h = 104
    gap = 14
    start_x = 24
    start_y = 70

    cards_svg: list[str] = []
    for idx, (label, val_str, bar_cells) in enumerate(cards):
        cx = start_x + idx * (card_w + gap)
        cy = start_y
        val_size = 20 if len(val_str) <= 10 else (14 if len(val_str) <= 16 else 12.5)

        bars: list[str] = []
        for b in range(14):
            bx = cx + 14 + b * 11.5
            by = cy + 78
            if b < bar_cells:
                shade = t["accent_2"] if b % 3 == 0 else (t["accent_1"] if b % 2 == 0 else t["accent_3"])
                delay = idx * 0.25 + b * 0.05
                bars.append(
                    f'<rect class="act-sq" x="{bx:.1f}" y="{by}" width="8.5" height="10" rx="2" '
                    f'fill="{shade}" style="animation-delay: {delay:.2f}s"/>'
                )
            else:
                bars.append(
                    f'<rect x="{bx:.1f}" y="{by}" width="8.5" height="10" rx="2" '
                    f'fill="{t["cell_empty"]}" stroke="{t["cell_stroke"]}" stroke-width="0.7"/>'
                )

        cards_svg.append(
            f'''  <g>
    <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="12" fill="{t["card_bg"]}" stroke="{t["card_border"]}" stroke-width="1.5"/>
    <text x="{cx + 14}" y="{cy + 25}" class="mono" font-size="11" font-weight="700" fill="{t["muted"]}" letter-spacing="0.7">{label}</text>
    <text x="{cx + 14}" y="{cy + 56}" class="mono" font-size="{val_size}" font-weight="700" fill="{t["title"]}">{xml_escape(val_str)}</text>
    {"".join(bars)}
  </g>'''
        )

    status_text = (
        f"LIVE // @{data.username}"
        if data.available
        else f"UNAVAILABLE // {data.reason}"
    )

    aria = f"GitHub Contribution Activity Summary for {data.username} ({theme_name} theme)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml_escape(aria)}">
  <title>{xml_escape(aria)}</title>
  <desc>Summary of current streak, longest streak, total year contributions, and most active contribution day.</desc>
  <defs>
    <linearGradient id="abg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="55%" stop-color="{t["bg_mid"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <linearGradient id="abar-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t["accent_2"]}"/>
      <stop offset="50%" stop-color="{t["accent_1"]}"/>
      <stop offset="100%" stop-color="{t["accent_3"]}"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes pulseBar {{
      0%, 10% {{ opacity: 0.2; transform: scaleY(0.75); }}
      25%, 72% {{ opacity: 1; transform: scaleY(1); }}
      90%, 100% {{ opacity: 0.2; transform: scaleY(0.75); }}
    }}
    .act-sq {{
      transform-box: fill-box;
      transform-origin: bottom;
      animation: pulseBar 6s ease-in-out infinite;
    }}
    .mono {{ font-family: 'Courier New', Consolas, monospace; }}
    @media (prefers-reduced-motion: reduce) {{
      .act-sq {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect width="{width}" height="{height}" rx="18" fill="url(#abg-{theme_name})"/>
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="16" fill="none" stroke="{t["outer_border"]}" stroke-width="2"/>
  <rect x="24" y="16" width="{width - 48}" height="3" fill="url(#abar-{theme_name})" opacity="0.9"/>

  <g transform="translate(26, 46)">
    <rect x="0" y="-12" width="10" height="10" fill="{t["accent_1"]}"/>
    <text x="18" y="-2" class="mono" font-size="16" font-weight="700" fill="{t["title"]}" letter-spacing="1.4">GITHUB ACTIVITY // STREAKS &amp; SUMMARY</text>
    <text x="{width - 52}" y="-2" class="mono" font-size="11.5" font-weight="700" text-anchor="end" fill="{t["accent_1"]}">{xml_escape(status_text)}</text>
  </g>

{chr(10).join(cards_svg)}
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate GitHub contribution calendar & activity summary SVGs.")
    parser.add_argument("--username", help="GitHub username override", default=None)
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    username = detect_username(args.username)
    token = get_token()

    data = fetch_contribution_data(username, token)

    outputs = {
        "contributions-dark.svg": render_contributions_svg(data, "dark"),
        "contributions-light.svg": render_contributions_svg(data, "light"),
        "activity-dark.svg": render_activity_svg(data, "dark"),
        "activity-light.svg": render_activity_svg(data, "light"),
    }

    for filename, content in outputs.items():
        (ASSETS_DIR / filename).write_text(content, encoding="utf-8")

    status = "LIVE" if data.available else f"UNAVAILABLE ({data.reason})"
    print(f"Generated contribution & activity SVGs for '{username}' [{status}]")
    if data.available:
        print(
            f"Summary: total={data.total_contributions}, current_streak={data.current_streak}, "
            f"longest_streak={data.longest_streak}, most_active={data.most_active_date} ({data.most_active_count})"
        )


if __name__ == "__main__":
    main()
