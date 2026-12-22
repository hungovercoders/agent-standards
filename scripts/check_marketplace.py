#!/usr/bin/env python3
"""Keep the marketplace's plugins in step with the catalog's families.

Every family in docs/catalog.md (a heading with GROUP=<name>) is a plugin
in .claude-plugin/marketplace.json named after the family, whose skills are
exactly the family's, so people can install only what they use. The
agent-standards plugin stays as the whole set. This check fails when a
family has no plugin, a plugin lists a skill the family does not, or a
skill name repeats across families; `task marketplace:write` rewrites the
family plugins from the catalog. Run via `task check:marketplace`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import groups  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = REPO_ROOT / ".claude-plugin" / "marketplace.json"
BUNDLE = "agent-standards"
TITLES = {
    "work": "Everyday work: Linear-linked Conventional Commits and draft-first pull requests",
    "setup": "Setup and hygiene: the standard ci job and a doctor for agent instructions",
    "repo": "Repo health: bus factor, consistency, declutter and agent optimisation, alone or in one pass",
    "api": "API design: OpenAPI, AsyncAPI, API security and the hungovercoders API standard",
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
    if "--write" in argv:
        MARKETPLACE.write_text(json.dumps(wanted(doc, fams), indent=2) + "\n", encoding="utf-8")
        print(f"check_marketplace: wrote {len(fams)} family plugins")
        return 0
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
