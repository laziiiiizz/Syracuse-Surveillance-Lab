"""`surveillance-lab`: one command for the analysis scripts.

    uv run surveillance-lab hour 2026-11-14T15 [more hours ...]
    uv run surveillance-lab dashboard 2026-11-22T16
    uv run surveillance-lab health | tickets | reproduce | austin

Each subcommand runs the script that produced the published numbers, unchanged, so the command line
and the reports cannot drift apart. The scripts read cached data from data/ (see the README).
"""

import argparse
import runpy
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"

# name: (script, help text)
COMMANDS = {
    "hour": (SCRIPTS / "analyze_hour.py", "verdict per report and grade per track for cached KSYR hours"),
    "health": (SCRIPTS / "feed_health.py", "feed health against the 99.9% availability budget"),
    "tickets": (SCRIPTS / "make_tickets.py", "sort wide-box findings into technician tickets"),
    "reproduce": (SCRIPTS / "reproduce.py", "re-run the scripts behind the report numbers and compare"),
    "austin": (SCRIPTS / "case_kaus_2023.py", "replay the 2023 Austin runway incursion"),
    "dashboard": (SCRIPTS / "dashboard.py", "write an HTML page for one cached KSYR hour into data/"),
}


def run_script(script: Path, args: list[str]) -> int:
    """Run `script` as if called as `python script args...`; its exit code is returned."""
    saved = sys.argv
    sys.argv = [str(script), *args]
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as stop:
        # Same rule as the interpreter: no code is success, a message is failure.
        if stop.code is None:
            return 0
        return stop.code if isinstance(stop.code, int) else 1
    finally:
        sys.argv = saved
    return 0


def main(argv: list[str] | None = None, runner=run_script) -> int:
    """Parse the subcommand and its hours, run the matching script, return its exit code."""
    parser = argparse.ArgumentParser(prog="surveillance-lab", description="One command for the analysis scripts.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (_, text) in COMMANDS.items():
        # argparse formats help text with %, so a literal percent sign has to be doubled.
        command = sub.add_parser(name, help=text.replace("%", "%%"))
        if name == "hour":
            command.add_argument("hours", nargs="+", help="hours as YYYY-MM-DDTHH, e.g. 2026-11-14T15")
        if name == "dashboard":
            command.add_argument("hours", nargs=1, help="one hour as YYYY-MM-DDTHH")
    options = parser.parse_args(argv)
    script, _ = COMMANDS[options.command]
    return runner(script, getattr(options, "hours", []))


if __name__ == "__main__":
    sys.exit(main())
