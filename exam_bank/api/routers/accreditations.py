"""Course accreditations issued by hand.

The Content Manager issues a learner's course accreditation PDF the moment
they pass. This is the owner's way to issue the same document for someone who
finished a course outside the app.

The backend only says which courses can award one and what their
``completionCertificate`` block holds. The PDF itself is drawn in the front
end by the Content Manager's own layout code (vendored under
``frontend/src/vendor/pcm``), so a hand-issued accreditation cannot drift
from the one a learner downloads.

Read at request time, like every other course route: the signatory or the
topics may change in a course.json between two issues.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ...core.pcm_reader import read_course_json
from ..deps import courses_dir

router = APIRouter(tags=["accreditations"])


@router.get("/api/accreditations/courses")
def list_accrediting_courses() -> list[dict[str, Any]]:
    """Every course whose course.json has a ``completionCertificate`` block.

    Folders starting with ``_`` (the ``_template`` course) are skipped: they
    are scaffolding, not courses anyone can complete. A course.json that does
    not parse is skipped too, as the Courses pane skips it.
    """
    root = courses_dir()
    out: list[dict[str, Any]] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name.startswith("_"):
            continue
        cj = child / "course.json"
        if not cj.is_file():
            continue
        try:
            data = read_course_json(cj)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        cert = data.get("completionCertificate")
        if not isinstance(cert, dict):
            continue
        level = data.get("level")
        out.append({
            "slug": child.name,
            "title": str(data.get("title") or data.get("id") or child.name).strip(),
            "level": level.get("number") if isinstance(level, dict) else None,
            "certificate": cert,
        })
    return out
