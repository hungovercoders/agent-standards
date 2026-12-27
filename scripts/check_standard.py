#!/usr/bin/env python3
"""Check the API standard: its catalogue, its generated reference and its checker.

The catalogue is skills/api-standard/assets/api.json. Templates map every
requirement id to the gate that proves it, so an id that repeats, a level
other than MUST or SHOULD, a group the catalogue does not declare, or a
requirement with no evidence would break every template's conformance
check at once.

The skill's references/catalogue.md is generated from the catalogue so an
agent reads the requirements without parsing JSON; this check fails when
it is stale (`task standard:docs` writes it). It also runs the bundled
conformance checker against the fixtures in scripts/fixtures/conformance:
`good` and every `good-*` must pass, and every directory under `bad` must fail.

Run via `task check:standard`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL = REPO_ROOT / "skills" / "api-standard"
CATALOGUE = SKILL / "assets" / "api.json"
REFERENCE = SKILL / "references" / "catalogue.md"
CHECKER = SKILL / "scripts" / "check_conformance.py"
FIXTURES = REPO_ROOT / "scripts" / "fixtures" / "conformance"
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


def render(doc: dict) -> str:
    lines = [
        "# The API standard's requirements",
        "",
        f"Generated from `assets/api.json` (version {doc['version']}) by `task standard:docs`;",
        "edit the JSON, never this file. MUST requirements need a task or a waiver",
        "with a reason; SHOULD requirements need one too, so a gap is a decision.",
        "",
    ]
    for group, who in doc["groups"].items():
        rows = [r for r in doc["requirements"] if r["group"] == group and r.get("status", "active") == "active"]
        if not rows:
            continue
        lines += [f"## {group}: {who}", "", "| Id | Level | Requirement | Evidence |", "|---|---|---|---|"]
        for r in rows:
            ev = r["evidence"]
            lines.append(f"| {r['id']} | {r['level']} | {r['requirement']} | {ev['kind']}: {ev['proves']} |")
        lines.append("")
    return "\n".join(lines)


def fixture_errors() -> list[str]:
    errors: list[str] = []
    good = FIXTURES / "good"
    bad = sorted(p for p in (FIXTURES / "bad").iterdir() if p.is_dir()) if (FIXTURES / "bad").is_dir() else []
    if not good.is_dir() or not bad:
        return [f"{FIXTURES.relative_to(REPO_ROOT)} needs good/ and at least one bad/<case>/"]
    goods = [good] + sorted(p for p in FIXTURES.glob("good-*") if p.is_dir())
    for case, want in [(g, 0) for g in goods] + [(b, 1) for b in bad]:
        run = subprocess.run([sys.executable, str(CHECKER), str(case)], capture_output=True, text=True)
        if run.returncode != want:
            rel = case.relative_to(REPO_ROOT)
            errors.append(f"check_conformance on {rel} exited {run.returncode}, expected {want}: {(run.stdout + run.stderr).strip()[-300:]}")
    return errors


def main(argv: list[str]) -> int:
    try:
        doc = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {CATALOGUE.relative_to(REPO_ROOT)}: {exc}")
        return 2
    errors = [f"{CATALOGUE.relative_to(REPO_ROOT)}: {e}" for e in problems(doc)]
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    text = render(doc)
    if "--write" in argv:
        REFERENCE.write_text(text, encoding="utf-8")
        print(f"check_standard: wrote {REFERENCE.relative_to(REPO_ROOT)}")
        return 0
    if not REFERENCE.is_file() or REFERENCE.read_text(encoding="utf-8") != text:
        errors.append(f"{REFERENCE.relative_to(REPO_ROOT)} is stale: run task standard:docs")
    errors += fixture_errors()
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    print(f"check_standard: {len(doc['requirements'])} requirement(s), version {doc['version']}; reference current; checker passes its fixtures.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
