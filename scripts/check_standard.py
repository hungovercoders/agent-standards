#!/usr/bin/env python3
"""Check the API standard's catalogue, standards/api.json, is well formed.

Templates map every requirement id to the gate that proves it, so an id
that repeats, a level other than MUST or SHOULD, a group the catalogue
does not declare, or a requirement with no evidence would break every
template's conformance check at once. Catch it here instead. Run via
`task check:standard`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = REPO_ROOT / "standards" / "api.json"
ID = re.compile(r"^API-[A-Z]{3}-\d{3}$")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
LEVELS = {"MUST", "SHOULD"}
KINDS = {"lint", "scenario", "http", "gate"}
STATUSES = {"active", "retired"}


def problems(doc: dict) -> list[str]:
    errors: list[str] = []
    if not VERSION.match(str(doc.get("version", ""))):
        errors.append("version must be MAJOR.MINOR.PATCH")
    groups = doc.get("groups")
    if not isinstance(groups, dict) or "core" not in groups:
        errors.append("groups must be an object that declares core")
        groups = {}
    seen: set[str] = set()
    for i, req in enumerate(doc.get("requirements") or []):
        rid = req.get("id", f"requirements[{i}]")
        if not ID.match(str(req.get("id", ""))):
            errors.append(f"{rid}: id must look like API-ABC-001")
        if rid in seen:
            errors.append(f"{rid}: id is used twice")
        seen.add(rid)
        if req.get("group") not in groups:
            errors.append(f"{rid}: group {req.get('group')!r} is not declared in groups")
        if req.get("level") not in LEVELS:
            errors.append(f"{rid}: level must be MUST or SHOULD")
        if req.get("status", "active") not in STATUSES:
            errors.append(f"{rid}: status must be active or retired")
        if not str(req.get("requirement", "")).strip():
            errors.append(f"{rid}: requirement is empty")
        evidence = req.get("evidence") or {}
        if evidence.get("kind") not in KINDS:
            errors.append(f"{rid}: evidence.kind must be one of {', '.join(sorted(KINDS))}")
        if not str(evidence.get("proves", "")).strip():
            errors.append(f"{rid}: evidence.proves is empty")
    if not seen:
        errors.append("requirements is empty")
    return errors


def main() -> int:
    try:
        doc = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {CATALOGUE.relative_to(REPO_ROOT)}: {exc}")
        return 2
    errors = problems(doc)
    for error in errors:
        print(f"ERROR: {CATALOGUE.relative_to(REPO_ROOT)}: {error}")
    if errors:
        return 1
    print(f"check_standard: {len(doc['requirements'])} requirement(s), version {doc['version']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
