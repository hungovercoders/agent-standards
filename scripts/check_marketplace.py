#!/usr/bin/env python3
"""Keep the marketplace's plugins in step with the catalog's families.

Every family in docs/catalog.md (a heading with GROUP=<name>) is a plugin
in .claude-plugin/marketplace.json named after the family, whose skills are
exactly the family's, so people can install only what they use. The
agent-standards plugin stays as the whole set. This check fails when a
family has no plugin, a plugin lists a skill the family does not, or a
skill name repeats across families; `task marketplace:write` rewrites the
family plugins from the catalog. Run via `task check:marketplace`.

The catalog also carries an evidence table, generated between
``<!-- evidence:start -->`` and ``<!-- evidence:end -->`` from each skill's
``evals/latest-results.md``: the checks passed with the skill and without
it, the lift between them and the token cost. The check fails when that
table is stale or a results file cannot be read, and warns for a skill
with no results yet, so the catalog says "not measured" rather than
implying lift nobody has shown.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import groups  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"
CATALOG = REPO_ROOT / "docs" / "catalog.md"
START, END = "<!-- evidence:start -->", "<!-- evidence:end -->"
RESULT_ROW = re.compile(r"^\|\s*[^|]+\|\s*(\d+)/(\d+)\s*\|\s*(\d+)/(\d+)\s*\|", re.M)
COST = re.compile(r"Token cost, with skill / baseline: ([0-9.]+)x")
RUN = re.compile(r"Last run: (\d{8})")
BUNDLE = "agent-standards"
TITLES = {
    "work": "Everyday work: Linear-linked Conventional Commits and draft-first pull requests",
    "setup": "Setup and hygiene: the standard ci job and a doctor for agent instructions",
    "repo": "Repo health: bus factor, consistency, declutter and agent optimisation, alone or in one pass",
    "api": "API design: OpenAPI, AsyncAPI, API security, the hungovercoders API standard, and writing a template API's spec and NFRs",
    "data": "Data contracts: Open Data Contract Standard authoring and review",
    "bdd": "Requirements: turning ideas and notes into testable Gherkin acceptance criteria",
}


def family_plugin(name: str, skills: list[str]) -> dict:
    return {
        "name": name,
        "source": "./skills",
        "skills": [f"./{s}" for s in skills],
        "description": TITLES.get(name, f"The {name} family from docs/catalog.md")
        + ". One family of the agent-standards skills; install agent-standards instead for all of them.",
        "author": {"name": "hungovercoders", "url": "https://github.com/hungovercoders"},
        "homepage": "https://github.com/hungovercoders/agent-standards",
        "keywords": ["agent-skills", name, *skills],
    }


def evidence(skill: str) -> tuple[list[str], str | None]:
    """A skill's evidence cells, and an error if its results can't be read."""
    path = REPO_ROOT / "skills" / skill / "evals" / "latest-results.md"
    if not path.is_file():
        return ["not measured", "", "", "", ""], None
    text = path.read_text(encoding="utf-8")
    rows = RESULT_ROW.findall(text)
    cost, run = COST.search(text), RUN.search(text)
    if not rows or not cost or not run:
        return ["unreadable", "", "", "", ""], (
            f"skills/{skill}/evals/latest-results.md has no result rows, token cost or run date"
        )
    got, total = sum(int(r[0]) for r in rows), sum(int(r[1]) for r in rows)
    base = sum(int(r[2]) for r in rows)
    lift = round(100 * (got - base) / total) if total else 0
    day = run.group(1)
    return [f"{got}/{total}", f"{base}/{total}", f"{lift:+d} points", f"{cost.group(1)}x",
            f"{day[:4]}-{day[4:6]}-{day[6:]}"], None


def evidence_table(fams: dict[str, list[str]]) -> tuple[str, list[str], list[str]]:
    """The table, the errors, and the skills with no results yet."""
    lines = ["| Skill | With skill | Baseline | Lift | Token cost | Run |", "|---|---|---|---|---|---|"]
    errors, unmeasured = [], []
    for skills in fams.values():
        for skill in skills:
            cells, error = evidence(skill)
            lines.append("| " + " | ".join([f"`{skill}`", *cells]) + " |")
            if error:
                errors.append(error)
            if cells[0] == "not measured":
                unmeasured.append(skill)
    return "\n".join(lines), errors, unmeasured


def with_evidence(text: str, table: str) -> str | None:
    if START not in text or END not in text:
        return None
    head, rest = text.split(START, 1)
    return head + START + "\n" + table + "\n" + END + rest.split(END, 1)[1]


def wanted(doc: dict, fams: dict[str, list[str]]) -> dict:
    bundle = [p for p in doc.get("plugins", []) if p.get("name") == BUNDLE]
    out = dict(doc)
    out["plugins"] = bundle + [family_plugin(n, s) for n, s in fams.items()]
    return out


def main(argv: list[str]) -> int:
    fams = groups()
    doc = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
    errors: list[str] = []
    seen: dict[str, str] = {}
    for fam, skills in fams.items():
        for skill in skills:
            if skill in seen:
                errors.append(f"{skill} is in both {seen[skill]} and {fam}: one skill, one family")
            seen[skill] = fam
    table, unreadable, unmeasured = evidence_table(fams)
    errors += unreadable
    catalog = CATALOG.read_text(encoding="utf-8")
    fresh = with_evidence(catalog, table)
    if "--write" in argv:
        MARKETPLACE.write_text(json.dumps(wanted(doc, fams), indent=2) + "\n", encoding="utf-8")
        if fresh is not None:
            CATALOG.write_text(fresh, encoding="utf-8")
        print(f"check_marketplace: wrote {len(fams)} family plugins and the catalog's evidence table")
        return 0
    if fresh is None:
        errors.append(f"docs/catalog.md has no evidence table: add {START} and {END}, then run task marketplace:write")
    elif fresh != catalog:
        errors.append("the evidence table in docs/catalog.md is stale: run task marketplace:write")
    for skill in unmeasured:
        print(f"WARNING: {skill} has no evals/latest-results.md, so the catalog says not measured")
    if not any(p.get("name") == BUNDLE for p in doc.get("plugins", [])):
        errors.append(f"the {BUNDLE} plugin, the whole set, is missing")
    if doc.get("plugins") != wanted(doc, fams)["plugins"]:
        errors.append("the family plugins differ from docs/catalog.md: run task marketplace:write")
    for skill in seen:
        if not (REPO_ROOT / "skills" / skill / "SKILL.md").is_file():
            errors.append(f"{skill} is in the catalog but skills/{skill}/SKILL.md does not exist")
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    print(f"check_marketplace: {len(fams)} family plugins match the catalog, plus {BUNDLE}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
