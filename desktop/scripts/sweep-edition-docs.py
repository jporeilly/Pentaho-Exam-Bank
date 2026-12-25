"""Fail when a staged page uses a word the edition forbids.

Called by stage-app.ps1 for every edition but the default:

    python sweep-edition-docs.py <staged app root> <edition id>

Reads the edition's forbidden words from the STAGED exam_bank/edition.py,
so the list checked is the list that ships. Looks at every .md under the
staged root. Prints each hit as file:line: word and exits 1 on any.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    os.environ["VITE_PCM_EDITION"] = sys.argv[2]
    sys.path.insert(0, str(root))
    from exam_bank import edition

    words = edition.current().forbidden_words
    if not words:
        return 0
    pattern = re.compile(
        r"(?<![A-Za-z0-9])(" + "|".join(re.escape(w) for w in words) + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    hits = 0
    for page in sorted(root.rglob("*.md")):
        for number, line in enumerate(page.read_text(encoding="utf-8-sig").splitlines(), 1):
            for found in pattern.findall(line):
                print(f"{page.relative_to(root)}:{number}: {found}")
                hits += 1
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
