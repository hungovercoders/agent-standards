#!/usr/bin/env python3
"""Check the factory file, and that everything drawn from it is current.

factory/factory.json is the one description of the software factory
(decision 0011). `stages`, `artefacts` and `actors` say how work flows and
name no tool; `parts` are the tools, each saying which stage it works in,
what it takes and what it gives. This check fails when:

- a stage does not take what the stage before it gives, or the first does
  not take what the last gives, so the loop is broken;
- a stage, artefact or actor names a tool or a vendor;
- a part takes something nothing has made by that stage, or uses an unknown
  stage, artefact, state or template;
- an artefact is described but never given, or given and never used: no stage
  or part takes it and no stage's check `reads` it;
- a part that is not finished does not say what is missing, or one that
  `ignores` something it should take claims to work.

A stage no part fills is not an error. It is a gap, and the map shows it.

From the file it works out which parts can be swapped (same stage, same
takes, same gives) and how far along each stage is. A stage is no better
than partly there when something its check reads is given by no part, or
when the next stage's parts all ignore what it gives. It then draws
factory/map.html (from factory/map.template.html) and the generated part of
docs/factory.md. The check fails when either is stale; `task factory:write`
redraws them. It also runs itself on scripts/fixtures/factory: good.json
must pass and every case in bad.json must fail for the reason it gives.

Run via `task check:factory`.
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE = REPO_ROOT / "factory" / "factory.json"
TEMPLATE = REPO_ROOT / "factory" / "map.template.html"
MAP = REPO_ROOT / "factory" / "map.html"
DOC = REPO_ROOT / "docs" / "factory.md"
FIXTURES = REPO_ROOT / "scripts" / "fixtures" / "factory"
START, END = "<!-- factory:start -->", "<!-- factory:end -->"
SLOT = "/*FACTORY*/null"
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
# Best first: a stage is as far along as the best part that gives its output.
STATES = {"works": "Usable now", "unproven": "Built, not proven", "partial": "Partly there"}
MISSING = "Missing"
JOINS = {"joined", "partial", "none"}
KINDS = {"skill", "tool", "template", "rules"}
CAP = list(STATES).index("partial")
STAGE_TEXT = ("name", "asks", "check")
ACTOR_TEXT = ("name", "short", "kind", "part", "decides", "not")


def missing_text(item: dict, keys: tuple[str, ...]) -> list[str]:
    return [k for k in keys if not str(item.get(k, "")).strip()]


def duplicates(items: list[dict]) -> set[str]:
    ids = [i.get("id") for i in items]
    return {str(i) for i in ids if ids.count(i) > 1}


def problems(doc: dict) -> list[str]:
    errors: list[str] = []
    artefacts, stages = doc.get("artefacts") or {}, doc.get("stages") or []
    parts, actors = doc.get("parts") or [], doc.get("actors") or []
    if not VERSION.match(str(doc.get("version", ""))):
        errors.append("version must be MAJOR.MINOR.PATCH")
    if not stages or not artefacts or not actors:
        return errors + ["stages, artefacts and actors must not be empty"]
    for what, items in (("stage", stages), ("part", parts), ("actor", actors)):
        errors += [f"{what} {i}: id is used twice" for i in sorted(duplicates(items))]
    order = {s.get("id"): i for i, s in enumerate(stages)}
    actor_ids = {a.get("id") for a in actors}
    templates = {p.get("id") for p in parts if p.get("kind") == "template"}
    used: set[str] = set()

    def known(where: str, ids: list[str]) -> list[str]:
        used.update(ids)
        return [f"{where}: unknown artefact {i!r}" for i in ids if i not in artefacts]

    for aid, art in artefacts.items():
        errors += [f"artefact {aid}: {k} is empty" for k in missing_text(art, ("name", "is"))]
        errors += known(f"artefact {aid}", art.get("holds", []))
    for actor in actors:
        errors += [f"actor {actor.get('id')}: {k} is empty" for k in missing_text(actor, ACTOR_TEXT)]
        if actor.get("joins", stages[0].get("id")) not in order:
            errors.append(f"actor {actor.get('id')}: unknown stage {actor['joins']!r}")

    for i, stage in enumerate(stages):
        sid = f"stage {stage.get('id')}"
        errors += [f"{sid}: {k} is empty" for k in missing_text(stage, STAGE_TEXT)]
        errors += known(sid, stage.get("takes", []) + stage.get("reads", []) + [stage.get("gives", "")])
        before = stages[i - 1]
        if before.get("gives") not in stage.get("takes", []):
            errors.append(f"{sid}: does not take {before.get('gives')!r}, which {before.get('id')} gives, so the loop is broken")
        if not stage.get("who"):
            errors.append(f"{sid}: who is empty, so nobody acts in it")
        for who in stage.get("who", []):
            if who.get("actor") not in actor_ids:
                errors.append(f"{sid}: unknown actor {who.get('actor')!r}")
            errors += [f"{sid}: a who has an empty {k}" for k in missing_text(who, ("step", "does"))]

    # The flow outlives the tools, so it may not name one.
    names = {n for p in parts for n in (p.get("id"), p.get("name")) if n} | set(doc.get("never_in_stages") or [])
    generic = json.dumps([artefacts, actors, stages], ensure_ascii=False)
    for name in sorted(names):
        if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", generic, re.I):
            errors.append(f"stages, artefacts and actors must not name a tool, and one names {name!r}")

    # What exists by the end of each stage: outside needs, the last lap's
    # verdict, and everything given so far, by a stage or by a part in it.
    def opened(ids: set[str]) -> set[str]:
        return ids | {h for i in ids for h in artefacts.get(i, {}).get("holds", [])}

    ready = opened({a for a, v in artefacts.items() if v.get("external") or v.get("carries_over")} | {stages[-1].get("gives", "")})
    have: dict[str, set[str]] = {}
    for stage in stages:
        ready = opened(ready | {stage.get("gives", "")} | {
            g for p in parts for f in p.get("fills", []) if f.get("stage") == stage.get("id") for g in f.get("gives", [])})
        have[stage.get("id", "")] = ready

    for part in parts:
        pid = f"part {part.get('id')}"
        errors += [f"{pid}: {k} is empty" for k in missing_text(part, ("name", "url"))]
        if part.get("kind") not in KINDS:
            errors.append(f"{pid}: kind must be one of {', '.join(sorted(KINDS))}")
        if not part.get("fills"):
            errors.append(f"{pid}: fills is empty, so it plugs in nowhere")
        for fill in part.get("fills", []):
            where = f"{pid} in {fill.get('stage')}"
            if fill.get("stage") not in order:
                errors.append(f"{pid}: unknown stage {fill.get('stage')!r}")
                continue
            errors += [f"{where}: {k} is empty" for k in ("takes", "gives", "does") if not fill.get(k)]
            errors += known(where, fill.get("takes", []) + fill.get("gives", []))
            for need in fill.get("takes", []):
                if need in artefacts and need not in have[fill["stage"]]:
                    errors.append(f"{where}: takes {need!r}, which nothing has given by then")
            for skipped in fill.get("ignores", []):
                if skipped not in fill.get("takes", []):
                    errors.append(f"{where}: ignores {skipped!r}, which it does not take")
                if fill.get("state") == "works":
                    errors.append(f"{where}: ignores {skipped!r}, so it does not work yet")
            if fill.get("state") not in STATES:
                errors.append(f"{where}: state must be one of {', '.join(STATES)}")
            elif fill["state"] != "works" and not fill.get("gap"):
                errors.append(f"{where}: is {fill['state']}, so gap must say what is missing")
        joins = part.get("joins", {})
        if joins and set(joins) != templates:
            errors.append(f"{pid}: joins must name every template: {', '.join(sorted(templates))}")
        errors += [f"{pid}: join {t} must be one of {', '.join(sorted(JOINS))}" for t, v in joins.items() if v not in JOINS]
        if any(v != "joined" for v in joins.values()) and not part.get("join_gap"):
            errors.append(f"{pid}: is not joined to every template, so join_gap must say why")
    for gap in doc.get("gaps", []):
        if gap.get("stage") not in order or not gap.get("gap"):
            errors.append(f"gaps: each needs a known stage and a gap, not {gap}")
    fills = [f for p in parts for f in p.get("fills", [])]
    given = {g for f in fills for g in f.get("gives", [])} | {s.get("gives") for s in stages}
    wanted = {t for f in fills for t in f.get("takes", [])} | {t for s in stages for t in s.get("takes", []) + s.get("reads", [])}
    errors += [f"artefact {a}: nothing takes or gives it" for a in artefacts if a not in used]
    errors += [f"artefact {a}: is given, but nothing takes it and no check reads it" for a in artefacts
               if a in given and a not in opened(wanted)]
    return errors


def slots(doc: dict) -> dict[str, list[dict]]:
    """Per stage, one slot for each distinct takes-and-gives, holding the
    parts that fit it. Two parts in one slot can be swapped. A stage whose
    output no part gives has an empty slot first, so the gap is visible."""
    found: dict[str, list[dict]] = {}
    for stage in doc["stages"]:
        here: dict[tuple, dict] = {}
        for part in doc["parts"]:
            for fill in part["fills"]:
                if fill["stage"] != stage["id"]:
                    continue
                key = (tuple(sorted(fill["takes"])), tuple(sorted(fill["gives"])))
                slot = here.setdefault(key, {"takes": fill["takes"], "gives": fill["gives"], "main": stage["gives"] in fill["gives"], "parts": []})
                slot["parts"].append({"part": part["id"], **{k: fill[k] for k in ("state", "does", "gap", "issue") if k in fill}})
        rows = sorted(here.values(), key=lambda s: (not s["main"], -len(s["parts"])))
        if not any(s["main"] for s in rows):
            rows.insert(0, {"takes": stage["takes"], "gives": [stage["gives"]], "main": True, "parts": []})
        found[stage["id"]] = rows
    return found


def unread(doc: dict, stage: dict) -> list[str]:
    """What a stage's check reads that no part gives, here or earlier."""
    ids = [s["id"] for s in doc["stages"]]
    so_far = ids[: ids.index(stage["id"]) + 1]
    given = {g for p in doc["parts"] for f in p["fills"] if f["stage"] in so_far for g in f["gives"]}
    return [r for r in stage.get("reads", []) if r not in given]


def dropped(doc: dict, stage: dict) -> bool:
    """True when the next stage's parts take this one's output and all ignore it."""
    after = doc["stages"][(doc["stages"].index(stage) + 1) % len(doc["stages"])]
    takers = [f for p in doc["parts"] for f in p["fills"] if f["stage"] == after["id"]
              and stage["gives"] in f["takes"] and after["gives"] in f["gives"]]
    return bool(takers) and all(stage["gives"] in f.get("ignores", []) for f in takers)


def stage_state(doc: dict, stage: dict, rows: list[dict]) -> str:
    """As far along as the best part that gives its output, but no better
    than partly there when its check or its handover is broken."""
    states = [p["state"] for s in rows if s["main"] for p in s["parts"]]
    if not states:
        return "missing"
    best = min(list(STATES).index(s) for s in states)
    return list(STATES)[max(best, CAP) if unread(doc, stage) or dropped(doc, stage) else best]


def view(doc: dict) -> dict:
    rows = slots(doc)
    return {
        **{k: doc[k] for k in ("version", "artefacts", "actors", "gaps")},
        "states": {**STATES, "missing": MISSING},
        "stages": [{**s, "state": stage_state(doc, s, rows[s["id"]]), "unread": unread(doc, s), "dropped": dropped(doc, s), "slots": rows[s["id"]]} for s in doc["stages"]],
        "parts": [{**{k: v for k, v in p.items() if k != "fills"}, "first": p["fills"][0]["stage"]} for p in doc["parts"]],
    }


def render_map(doc: dict, template: str) -> str:
    # `</` would end the script element early, wherever it came from.
    return template.replace(SLOT, json.dumps(view(doc), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


def render_doc(doc: dict) -> str:
    v = view(doc)
    names = {p["id"]: p["name"] for p in v["parts"]}
    art = {k: a["name"] for k, a in v["artefacts"].items()}
    plus = lambda ids: " + ".join(art[i] for i in ids)  # noqa: E731
    lines = [f"Version {v['version']}, drawn by `task factory:write`.", "", "```mermaid", "flowchart TB"]
    lines += [f'  {s["id"]}["{s["name"]}<br/>{v["states"][s["state"]]}"]:::{s["state"]}' for s in v["stages"]]
    for a, b in zip(v["stages"], v["stages"][1:] + v["stages"][:1]):
        lines.append(f'  {a["id"]} -->|{art[a["gives"]]}| {b["id"]}')
    lines += [
        "  classDef works stroke-width:3px", "  classDef unproven stroke-dasharray:6 4",
        "  classDef partial stroke-dasharray:6 4", "  classDef missing stroke:#c81a0e,stroke-dasharray:2 4", "```", "",
        "### The stages", "", "| Stage | Takes | Gives | Passes when | Today |", "|---|---|---|---|---|",
    ]
    for s in v["stages"]:
        takes = " or ".join([art[s["takes"][0]], *(art[t].lower() for t in s["takes"][1:])]) if s.get("takes_any") else plus(s["takes"])
        lines.append(f"| {s['name']} | {takes} | {art[s['gives']]} | {s['check']} | {v['states'][s['state']]} |")
    broken = [f"- **{s['name']}**: its check needs {art[r].lower()}, which nothing gives yet." for s in v["stages"] for r in s["unread"]]
    broken += [f"- **{a['name']} to {b['name']}**: nothing in {b['name']} picks up the {art[a['gives']].lower()}."
               for a, b in zip(v["stages"], v["stages"][1:] + v["stages"][:1]) if a["dropped"]]
    if broken:
        lines += ["", "### The broken joins", "", *broken]
    lines += ["", "### The parts", "", "A row with more than one part is a choice: any of them fits.", "",
              "| Stage | Takes | Gives | Parts |", "|---|---|---|---|"]
    for s in v["stages"]:
        for slot in s["slots"]:
            fit = " **or** ".join(f"{names[p['part']]} ({v['states'][p['state']].lower()})" for p in slot["parts"]) or "nothing yet"
            lines.append(f"| {s['name']} | {plus(slot['takes'])} | {plus(slot['gives'])} | {fit} |")
    return "\n".join(lines)


def splice(text: str, body: str) -> str | None:
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        return None
    return text[: text.index(START) + len(START)] + "\n" + body + "\n" + text[text.index(END):]


def fixture_errors() -> list[str]:
    good = json.loads((FIXTURES / "good.json").read_text(encoding="utf-8"))
    errors = [f"fixtures good.json should pass: {e}" for e in problems(good)]
    for case in json.loads((FIXTURES / "bad.json").read_text(encoding="utf-8")):
        doc = copy.deepcopy(good)
        *path, last = case["at"]
        spot = doc
        for step in path:
            spot = spot[step]
        spot[last] = case["put"]
        found = problems(doc)
        if not any(case["because"] in e for e in found):
            errors.append(f"fixtures bad.json: {case['case']} should fail with {case['because']!r}, got {found or 'no error'}")
    return errors


def main(argv: list[str]) -> int:
    rel = lambda p: p.relative_to(REPO_ROOT)  # noqa: E731
    try:
        doc = json.loads(SOURCE.read_text(encoding="utf-8"))
        template = TEMPLATE.read_text(encoding="utf-8")
        page = DOC.read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}")
        return 2
    errors = [f"{rel(SOURCE)}: {e}" for e in problems(doc)]
    if template.count(SLOT) != 1:
        errors.append(f"{rel(TEMPLATE)}: must hold {SLOT} once, where the data goes")
    if splice(page, "") is None:
        errors.append(f"{rel(DOC)}: must hold {START} and then {END}, once each")
    if not errors:
        wanted = {MAP: render_map(doc, template), DOC: splice(page, render_doc(doc))}
        if "--write" in argv:
            for path, text in wanted.items():
                path.write_text(text, encoding="utf-8")
                print(f"check_factory: wrote {rel(path)}")
            return 0
        for path, text in wanted.items():
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                errors.append(f"{rel(path)} is stale: run task factory:write")
        errors += fixture_errors()
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        return 1
    rows = slots(doc)
    choices = sum(len(s["parts"]) > 1 for r in rows.values() for s in r)
    empty = [s["name"] for s in doc["stages"] if stage_state(doc, s, rows[s["id"]]) == "missing"]
    print(f"check_factory: {len(doc['stages'])} stages, {len(doc['parts'])} parts, {choices} places where parts can be swapped; "
          f"nothing fills {', '.join(empty) or 'no stage'}; map and docs current; checker passes its fixtures.".replace("nothing fills no stage", "every stage filled"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
