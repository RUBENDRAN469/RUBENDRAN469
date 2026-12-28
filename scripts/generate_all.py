"""Master generator for the RUBENDRAN GitHub Profile README.

Runs all existing milestone generators in dependency order using `subprocess`,
verifies static Milestone 2 assets exist and are valid XML, prints clear
progress, and exits with a non-zero code if any required step fails.
"""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
ASSETS_DIR = ROOT / "assets"

STATIC_MILESTONE_2_SVGS = (
    ASSETS_DIR / "about-timeline.svg",
    ASSETS_DIR / "tech-stack.svg",
)

STEPS: tuple[tuple[str, str], ...] = (
    ("Milestone 1 — Pixel portrait & animated header", "generate_pixel_profile.py"),
    ("Milestone 3 — GitHub statistics & language grid", "generate_github_stats.py"),
    ("Milestone 4 — Contribution calendar & activity", "generate_contributions.py"),
    ("Milestone 5 — Project showcase cards", "generate_projects.py"),
    ("Milestone 6 — Social links & contact section", "generate_social.py"),
    ("Milestone 7 — Animated terminal footer", "generate_footer.py"),
)


def run_script(label: str, filename: str) -> None:
    """Execute a generator script safely and abort on non-zero exit."""
    script_path = SCRIPTS_DIR / filename
    if not script_path.exists():
        print(f"[FAIL] {label}: missing script {script_path}", file=sys.stderr)
        sys.exit(1)

    print(f"\n==> {label} ({filename})")
    result = subprocess.run([sys.executable, str(script_path)], cwd=str(ROOT), check=False)
    if result.returncode != 0:
        print(f"[FAIL] {label} exited with code {result.returncode}", file=sys.stderr)
        sys.exit(result.returncode)
    print(f"[OK]   {label}")


def verify_static_milestone_2() -> None:
    """Verify Milestone 2 SVGs exist and parse as valid XML."""
    label = "Milestone 2 — About Me & tech stack (static SVGs)"
    print(f"\n==> {label}")
    for svg_path in STATIC_MILESTONE_2_SVGS:
        if not svg_path.exists():
            print(f"[FAIL] Missing expected SVG: {svg_path}", file=sys.stderr)
            sys.exit(1)
        try:
            ET.parse(svg_path)
        except ET.ParseError as exc:
            print(f"[FAIL] Invalid XML in {svg_path}: {exc}", file=sys.stderr)
            sys.exit(1)
    print(f"[OK]   {label}")


def main() -> None:
    print("Starting master profile generator...")
    # 1. Milestone 1
    run_script(*STEPS[0])
    # 2. Milestone 2 (preserved static SVGs)
    verify_static_milestone_2()
    # 3-7. Milestones 3 through 7
    for label, filename in STEPS[1:]:
        run_script(label, filename)
    print("\nAll milestones completed successfully.")


if __name__ == "__main__":
    main()
