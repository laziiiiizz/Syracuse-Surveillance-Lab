"""Every source a report cites is in docs/REFERENCES.md, and every script or module it names exists.

    uv run python scripts/check_refs.py

Sources are found by their identifiers (CFR sections, FAA orders, NTSB cases and recommendations,
EUROCAE documents, arXiv numbers, MIT LL reports) and by "<Name> et al." citations. Prints every
miss and "all cited" only when there is none.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = sorted((ROOT / "docs" / "reports").glob("*.md")) + [ROOT / "README.md"]
REFERENCES = (ROOT / "docs" / "REFERENCES.md").read_text(encoding="utf-8")

SOURCE_PATTERNS = [
    r"\b\d+ CFR \d+\.\d+",          # 14 CFR 91.227
    r"\bJO \d{4}\.\d+",              # FAA orders
    r"\bDCA\d{2}[A-Z]{2}\d{3}\b",    # NTSB case numbers
    r"\bAIR-\d{2}-\d{2}\b",          # NTSB reports
    r"\bA-\d{2}-\d{2}\b",            # NTSB recommendations
    r"\bED-\d{3}A?\b",               # EUROCAE
    r"\bSRT-\d{3}\b",                # FAA SBS document
    r"\bATC-\d{3}\b",                # MIT LL reports
    r"\barXiv[: ]\d{4}\.\d{4,5}",
    r"\b[A-Z][^\W\d_]+ et al\.",     # any letters, so Schäfer counts too
]
PATH_PATTERN = r"`((?:scripts|src/surveillance_lab|tests)/[\w/]+\.py|(?:integrity|mlat|surface)/\w+\.py)`"


def cited_sources(text: str) -> set[str]:
    found = set()
    for pattern in SOURCE_PATTERNS:
        found.update(match.strip() for match in re.findall(pattern, text))
    return found


def in_references(source: str) -> bool:
    key = source.replace("arXiv:", "").replace("arXiv ", "").replace(" et al.", "")
    return key in REFERENCES


def path_exists(path: str) -> bool:
    if path.startswith(("scripts/", "src/", "tests/")):
        return (ROOT / path).exists()
    return (ROOT / "src" / "surveillance_lab" / path).exists()


misses = []
cited = 0
for report in REPORTS:
    text = report.read_text(encoding="utf-8")
    for source in sorted(cited_sources(text)):
        cited += 1
        if not in_references(source):
            misses.append(f"{report.name}: source '{source}' not in REFERENCES.md")
    for path in sorted(set(re.findall(PATH_PATTERN, text))):
        cited += 1
        if not path_exists(path):
            misses.append(f"{report.name}: {path} does not exist")

for miss in misses:
    print(miss)
print(f"{cited} citations checked in {len(REPORTS)} files")
print("all cited" if not misses else f"{len(misses)} missing")
sys.exit(1 if misses else 0)
