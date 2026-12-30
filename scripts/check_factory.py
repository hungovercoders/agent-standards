#!/usr/bin/env python3
"""Check the factory file, and that everything drawn from it is current.

factory/factory.json is the one description of the software factory
(decision 0011). `stages`, `artefacts` and `actors` say how work flows and
name no tool; `parts` are the tools, each saying which stage it works in,
what it takes and what it gives. This check fails when:

- a stage does not take what the stage before it gives, or the first does
  not take what the last gives, so the loop is broken;
- a stage, artefact, actor or route names a tool or a vendor;
- the first route misses a stage, any route skips past one marked
  `never_skip`, or a route reaches a stage without what it takes there;
- a part takes something nothing has made by that stage, or uses an unknown
  stage, artefact, state or template;
- an artefact is described but never given, or given and never used: no stage
  or part takes it and no stage's check `reads` it;
- a part that is only partly there does not say what is missing, or one
  that `ignores` something it should take, has a gap, or shows no
  `evidence`, claims to work;
- an entry has a field nobody defined, which is usually a misspelling.

A stage no part fills is not an error. It is a gap, and the map shows it.

From the file it works out which parts can be swapped (same stage, same
takes, same gives) and how far along each stage is with each template. A
stage is as far along as the best part that does it, held back by the
weakest thing its check reads and by a next stage that does not pick up
what it gives. A tool a template does not carry does not count there. It
then draws factory/map.html (from factory/map.template.html) and the
generated part of docs/factory.md. The check fails when either is stale;
`task factory:write` redraws them. It also runs itself on
scripts/fixtures/factory: good.json must pass, every case in bad.json must
fail for the reason it gives, and every case in states.json must come out
at the state it gives.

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
RANK = [*STATES, "missing"]
FIELDS = {
    "file": {"$comment", "version", "never_in_stages", "artefacts", "actors", "stages", "routes", "review", "next", "parts", "gaps"},
    "artefact": {"name", "is", "holds", "external", "carries_over", "standing"},
    "actor": {"id", "name", "short", "kind", "part", "decides", "not", "joins"},
    "stage": {"id", "name", "asks", "takes", "takes_any", "reads", "gives", "check", "never_skip", "who"},
    "who": {"actor", "step", "does"},
    "route": {"id", "name", "short", "starts_with", "when", "steps"},
    "step": {"stage", "does", "takes", "gives", "passes"},
    "review": {"person", "lighter"},
    "next": {"do", "why", "url"},
    "part": {"id", "name", "kind", "url", "fills", "joins", "join_gap"},
    "fill": {"stage", "takes", "gives", "state", "does", "with", "evidence", "ignores", "gap", "issue"},
    "gap": {"stage", "gap"},
}
STAGE_TEXT = ("name", "asks", "check")
ACTOR_TEXT = ("name", "short", "kind", "part", "decides", "not")


def missing_text(item: dict, keys: tuple[str, ...]) -> list[str]:
    return [k for k in keys if not str(item.get(k, "")).strip()]


def strangers(what: str, where: str, item: dict) -> list[str]:
    return [f"{where}: unknown field {k!r}" for k in item if k not in FIELDS[what]]


def opened(artefacts: dict, ids: set[str]) -> set[str]:
    return ids | {h for i in ids for h in artefacts.get(i, {}).get("holds", [])}


def duplicates(items: list[dict]) -> set[str]:
    ids = [i.get("id") for i in items]
    return {str(i) for i in ids if ids.count(i) > 1}


def problems(doc: dict) -> list[str]:
    errors: list[str] = []
    artefacts, stages = doc.get("artefacts") or {}, doc.get("stages") or []
    parts, actors = doc.get("parts") or [], doc.get("actors") or []
    if not VERSION.match(str(doc.get("version", ""))):
        errors.append("version must be MAJOR.MINOR.PATCH")
    routes = doc.get("routes") or []
    if not stages or not artefacts or not actors or not routes:
        return errors + ["stages, artefacts, actors and routes must not be empty"]
    errors += strangers("file", "the file", doc) + strangers("review", "review", doc.get("review", {}))
    for what, items in (("stage", stages), ("part", parts), ("actor", actors), ("route", routes)):
        errors += [e for i in items for e in strangers(what, f"{what} {i.get('id')}", i)]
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
        errors += strangers("artefact", f"artefact {aid}", art)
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
            errors += strangers("who", sid, who)
            errors += [f"{sid}: a who has an empty {k}" for k in missing_text(who, ("step", "does"))]

    fixed = [i for i, s in enumerate(stages) if s.get("never_skip")]
    for route in routes:
        rid = f"route {route.get('id')}"
        errors += [f"{rid}: {k} is empty" for k in missing_text(route, ("name", "short", "when"))]
        starts = route.get("starts_with", [])
        errors += known(rid, starts) + ([] if starts else [f"{rid}: starts_with is empty"])
        steps = route.get("steps", [])
        errors += [e for s in steps for e in strangers("step", rid, s)]
        errors += [f"{rid}: a step has an empty does" for s in steps if missing_text(s, ("does",))]
        errors += [f"{rid}: unknown stage {s.get('stage')!r}" for s in steps if s.get("stage") not in order]
        # Work on a live service can use what earlier laps left standing.
        # A new outcome, the first route, may not count on any of it.
        had = opened(artefacts, set(starts) | (set() if route is routes[0] else {a for a, v in artefacts.items() if v.get("standing")}))
        for step in steps:
            if step.get("stage") not in order:
                continue
            stage = stages[order[step["stage"]]]
            errors += known(rid, step.get("takes", []) + step.get("gives", []))
            if step.get("takes") and not step.get("passes"):
                errors.append(f"{rid} in {step['stage']}: takes something of its own, so passes must say what it asks for")
            needs = step.get("takes") or stage.get("takes", [])
            lacking = [t for t in needs if t not in had]
            if lacking and not (stage.get("takes_any") and not step.get("takes") and len(lacking) < len(needs)):
                errors.append(f"{rid} in {step['stage']}: takes {', '.join(map(repr, lacking))}, which nothing on this route has given")
            had = opened(artefacts, had | {stage.get("gives", "")} | set(step.get("gives", [])))
        at = [order[s["stage"]] for s in steps if s.get("stage") in order]
        if not at:
            errors.append(f"{rid}: steps is empty")
        errors += [f"{rid}: skips {stages[f]['id']!r}, which no route may skip" for a, b in zip(at, at[1:]) for f in fixed if a < f < b]
        errors += [f"{rid}: stops before {stages[f]['id']!r}, which no route may skip" for f in fixed if at and at[-1] < f]
        if route is routes[0] and at != list(range(len(stages))):
            errors.append(f"{rid}: is first, so it must go through every stage in order")

    # The flow outlives the tools, so it may not name one.
    names = {n for p in parts for n in (p.get("id"), p.get("name")) if n} | set(doc.get("never_in_stages") or [])
    generic = json.dumps([artefacts, actors, stages, routes, doc.get("review", {})], ensure_ascii=False)
    for name in sorted(names):
        if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", generic, re.I):
            errors.append(f"stages, artefacts, actors and routes must not name a tool, and one names {name!r}")

    # What exists by the end of each stage: outside needs, the last lap's
    # verdict, and everything given so far, by a stage or by a part in it.
    ready = opened(artefacts, {a for a, v in artefacts.items() if v.get("external") or v.get("carries_over")} | {stages[-1].get("gives", "")})
    have: dict[str, set[str]] = {}
    for stage in stages:
        ready = opened(artefacts, ready | {stage.get("gives", "")} | {
            g for p in parts for f in p.get("fills", []) if f.get("stage") == stage.get("id") for g in f.get("gives", [])})
        have[stage.get("id", "")] = ready
        late = [t for t in stage.get("takes", []) if t in artefacts and t not in ready]
        errors += [f"stage {stage.get('id')}: takes {t!r}, which nothing has given by then" for t in late]

    for part in parts:
        pid = f"part {part.get('id')}"
        errors += [f"{pid}: {k} is empty" for k in missing_text(part, ("name", "url"))]
        if part.get("kind") not in KINDS:
            errors.append(f"{pid}: kind must be one of {', '.join(sorted(KINDS))}")
        if not part.get("fills"):
            errors.append(f"{pid}: fills is empty, so it plugs in nowhere")
        if not str(part.get("url", "https://")).startswith("https://"):
            errors.append(f"{pid}: url must start with https://")
        places = [(f.get("stage"), tuple(sorted(f.get("takes", []))), tuple(sorted(f.get("gives", [])))) for f in part.get("fills", [])]
        errors += [f"{pid} in {p[0]}: takes and gives the same things twice" for p in sorted(set(places), key=str) if places.count(p) > 1]
        for fill in part.get("fills", []):
            where = f"{pid} in {fill.get('stage')}"
            if fill.get("stage") not in order:
                errors.append(f"{pid}: unknown stage {fill.get('stage')!r}")
                continue
            errors += strangers("fill", where, fill)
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
            elif fill["state"] == "partial" and not fill.get("gap"):
                errors.append(f"{where}: is partial, so gap must say what is missing")
            elif fill["state"] == "works" and fill.get("gap"):
                errors.append(f"{where}: has a gap, so it does not work yet")
            elif fill["state"] == "works" and not fill.get("evidence"):
                errors.append(f"{where}: works, so evidence must say where it was seen to")
            if fill.get("with", part.get("id")) not in {p.get("id") for p in parts}:
                errors.append(f"{where}: is done with {fill['with']!r}, which is not a part")
        joins = part.get("joins", {})
        if joins and set(joins) != templates:
            errors.append(f"{pid}: joins must name every template: {', '.join(sorted(templates))}")
        errors += [f"{pid}: join {t} must be one of {', '.join(sorted(JOINS))}" for t, v in joins.items() if v not in JOINS]
        if any(v != "joined" for v in joins.values()) and not part.get("join_gap"):
            errors.append(f"{pid}: is not joined to every template, so join_gap must say why")
    for gap in doc.get("gaps", []):
        if gap.get("stage") not in order or not gap.get("gap"):
            errors.append(f"gaps: each needs a known stage and a gap, not {gap}")
    for item in doc.get("next", []):
        errors += strangers("next", "next", item) + [f"next: {k} is empty" for k in missing_text(item, ("do", "why", "url"))]
    fills = [f for p in parts for f in p.get("fills", [])]
    given = {g for f in fills for g in f.get("gives", [])} | {s.get("gives") for s in stages}
    wanted = {t for f in fills for t in f.get("takes", [])} | {t for s in stages for t in s.get("takes", []) + s.get("reads", [])} | {t for r in routes for t in r.get("starts_with", [])}
    errors += [f"artefact {a}: nothing takes or gives it" for a in artefacts if a not in used]
    errors += [f"artefact {a}: is given, but nothing takes it and no check reads it" for a in artefacts
               if a in given and a not in opened(artefacts, wanted)]
    return errors


def does_stage(doc: dict, stage: dict, fill: dict) -> bool:
    """A part does a stage when it gives what the stage gives, from
    something the stage takes. Otherwise it only helps."""
    return stage["gives"] in fill["gives"] and bool(set(fill["takes"]) & opened(doc["artefacts"], set(stage["takes"])))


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
                slot = here.setdefault(key, {"takes": fill["takes"], "gives": fill["gives"], "main": does_stage(doc, stage, fill), "parts": []})
                slot["parts"].append({"part": part["id"], **{k: fill[k] for k in ("state", "does", "with", "evidence", "gap", "issue") if k in fill}})
        rows = sorted(here.values(), key=lambda s: (not s["main"], -len(s["parts"])))
        if not any(s["main"] for s in rows):
            rows.insert(0, {"takes": stage["takes"], "gives": [stage["gives"]], "main": True, "parts": []})
        found[stage["id"]] = rows
    return found


def usable(doc: dict, template: dict | None) -> list[tuple[dict, dict]]:
    """Every part and fill that counts with this template: not another
    template's, and not a tool this one does not carry."""
    return [(p, f) for p in doc["parts"] for f in p["fills"] if template is None or p is template
            or (p["kind"] != "template" and p.get("joins", {}).get(template["id"]) != "none")]


def progress(doc: dict, stage: dict, template: dict | None = None) -> tuple[str, list[str]]:
    """How far along a stage is with this template, and what holds it back."""
    art = {k: a["name"][0].lower() + a["name"][1:] if a["name"][1:2].islower() else a["name"] for k, a in doc["artefacts"].items()}
    stages, fills = doc["stages"], usable(doc, template)
    here = stages.index(stage)
    after = stages[(here + 1) % len(stages)]
    best = lambda found: min(found, key=lambda pf: RANK.index(pf[1]["state"]))  # noqa: E731
    doing = [(p, f) for p, f in fills if f["stage"] == stage["id"] and does_stage(doc, stage, f)]
    if not doing:
        return "missing", ["Nothing does this yet."]
    part, fill = best(doing)
    state, why = fill["state"], []
    if state != "works":
        why.append(f"{part['name']}: {fill['gap']}" if fill.get("gap") else f"There is no record of {part['name']} doing this job yet.")
    taken = opened(doc["artefacts"], {t for _, f in fills if f["stage"] == stage["id"] for t in f["takes"]})
    unused = [art[t] for t in stage["takes"] if t not in taken and not stage.get("takes_any")]
    if unused:
        state = max(state, "partial", key=RANK.index)
        why.append(f"No tool here looks at the {' or the '.join(unused)}.")
    so_far = {s["id"] for s in stages[: here + 1]}
    lacks: dict[str, list[str]] = {}
    leans: dict[str, list[str]] = {}
    for need in stage.get("reads", []):
        gives = lambda pairs: [(p, f) for p, f in pairs if f["stage"] in so_far and need in f["gives"]]  # noqa: B023, E731
        if not (found := gives(fills)):
            lacks.setdefault("This template has no tool that" if gives(usable(doc, None)) else "Nothing yet", []).append(art[need])
            state = max(state, "partial", key=RANK.index)
        elif (weak := best(found))[1]["state"] != "works":
            state = max(state, weak[1]["state"], key=RANK.index)
            if weak[0] is not part:
                leans.setdefault(weak[1]["state"], []).append(weak[0]["name"])
    why += [f"{reason} gives the {' or the '.join(names)} its check needs." for reason, names in lacks.items()]
    for found, names in leans.items():
        names = list(dict.fromkeys(names))
        why.append(f"Its check also relies on {' and '.join(names)}, which {'is' if len(names) == 1 else 'are'} {'not proven' if found == 'unproven' else 'only partly there'}.")
    takers = [f for _, f in fills if f["stage"] == after["id"] and stage["gives"] in f["takes"] and does_stage(doc, after, f)]
    if all(stage["gives"] in f.get("ignores", []) for f in takers):
        state = max(state, "partial", key=RANK.index)
        why.append(f"No tool in {after['name']} picks up the {art[stage['gives']]}.")
    return state, why


def view(doc: dict) -> dict:
    rows = slots(doc)
    templates = [p for p in doc["parts"] if p["kind"] == "template"]
    stages = [{**s, "slots": rows[s["id"]], "now": {t["id"]: dict(zip(("state", "why"), progress(doc, s, t))) for t in templates}} for s in doc["stages"]]
    return {
        **{k: doc.get(k, []) for k in ("version", "artefacts", "actors", "routes", "review", "next", "gaps")},
        "states": {**STATES, "missing": MISSING}, "stages": stages,
        "parts": [{k: v for k, v in p.items() if k != "fills"} for p in doc["parts"]],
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
    lines += [f'  {s["id"]}["{s["name"]}"]' for s in v["stages"]]
    for a, b in zip(v["stages"], v["stages"][1:] + v["stages"][:1]):
        lines.append(f'  {a["id"]} -->|{art[a["gives"]]}| {b["id"]}')
    templates = [p for p in v["parts"] if p["kind"] == "template"]
    lines += ["```", "", "### The stages", "", "| Stage | Takes | Gives | Passes when |", "|---|---|---|---|"]
    for s in v["stages"]:
        takes = " or ".join([art[s["takes"][0]], *(art[t].lower() for t in s["takes"][1:])]) if s.get("takes_any") else plus(s["takes"])
        lines.append(f"| {s['name']} | {takes} | {art[s['gives']]} | {s['check']} |")
    lines += ["", "### The routes", "", "| Kind of work | Starts with | Goes through |", "|---|---|---|"]
    stage_name = {s["id"]: s["name"] for s in v["stages"]}
    lines += [f"| {r['name']} | {' or '.join(art[a] for a in r['starts_with'])} | {', '.join(stage_name[s['stage']] for s in r['steps'])} |" for r in v["routes"]]
    lines += ["", "### How far along", "", "| Stage | " + " | ".join(t["name"] for t in templates) + " |", "|---|" + "---|" * len(templates)]
    for s in v["stages"]:
        cells = [f"{v['states'][s['now'][t['id']]['state']]}. {' '.join(s['now'][t['id']]['why'])}".strip() for t in templates]
        lines.append(f"| {s['name']} | {' | '.join(cells)} |")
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


def patched(good: dict, case: dict) -> dict:
    doc = copy.deepcopy(good)
    for change in case.get("changes", [case]):
        *path, last = change["at"]
        spot = doc
        for step in path:
            spot = spot[step]
        spot[last] = change["put"]
    return doc


def fixture_errors() -> list[str]:
    good = json.loads((FIXTURES / "good.json").read_text(encoding="utf-8"))
    errors = [f"fixtures good.json should pass: {e}" for e in problems(good)]
    for case in json.loads((FIXTURES / "bad.json").read_text(encoding="utf-8")):
        found = problems(patched(good, case))
        if not any(case["because"] in e for e in found):
            errors.append(f"fixtures bad.json: {case['case']} should fail with {case['because']!r}, got {found or 'no error'}")
    for case in json.loads((FIXTURES / "states.json").read_text(encoding="utf-8")):
        doc = patched(good, case)
        found = problems(doc)
        errors += [f"fixtures states.json: {case['case']}: {e}" for e in found]
        if not found:
            template = next(p for p in doc["parts"] if p["id"] == case["with"])
            state = progress(doc, next(s for s in doc["stages"] if s["id"] == case["stage"]), template)[0]
            if state != case["is"]:
                errors.append(f"fixtures states.json: {case['case']} should be {case['is']!r}, got {state!r}")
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
    print(f"check_factory: {len(doc['stages'])} stages, {len(doc['routes'])} routes, {len(doc['parts'])} parts, "
          f"{choices} places where parts can be swapped; map and docs current; checker passes its fixtures.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
