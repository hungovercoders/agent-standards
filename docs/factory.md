# The software factory

One file describes how we get from a need to a result:
[factory/factory.json](../factory/factory.json). The flow in it names no
tool. The tools are parts that plug into the flow, so any of them can be
swapped. `factory/map.html` is the same file as an interactive map; open it
in a browser. The reasoning is in decision record 0011.

The file describes and guides. It runs nothing: the work and its checks
stay in the tools.

## How it fits together

- An **artefact** is something passed along: an outcome, a spec, a change.
- A **stage** takes artefacts, gives one, and has a check that says when it
  is done. Each stage takes what the one before it gives, and the first
  takes what the last gives, so the flow is a loop. What its check needs to
  see is in `reads`.
- A **part** is a tool, skill or template. It says which stage it works in,
  what it takes and what it gives. Two parts that take the same and give
  the same in one stage can be swapped.
- A part that gives a stage's own output does the stage. Any other part in
  it helps. A stage is as far along as the best part that does it, but no
  better than partly there when its check needs something nothing gives, or
  when the next stage does not pick up its output.
- A part that should take something but does not yet lists it in `ignores`.
- Something that `carries_over` is made on one lap and used on the next.

## Changing it

1. Edit `factory/factory.json`.
2. Run `task factory:write` to redraw the map and the tables below.
3. Run `task check:factory`. It says what is wrong if the loop breaks, a
   stage names a tool, a part takes something nobody has made yet, or
   something is made that nobody uses.

| To… | Change |
|---|---|
| add a tool | a new entry in `parts`, with a `fills` for each stage it works in |
| swap a tool | add the new part with the same `takes` and `gives`, then remove the old one |
| record progress | the `state` of the part: `works`, `unproven` (built, never used for real) or `partial`. Anything but `works` needs a `gap` |
| say a template now carries a tool | that tool's `joins` |
| show a broken handover | `ignores` on the part that should take it |
| record a gap no part covers | `gaps` |
| change the flow itself | `stages`, with a decision record: every part depends on it |

Tickets point to the scenarios in the spec and do not restate them, so each
rule is written once.

Give two parts the same artefacts only if you would really swap one for the
other. A request checker and an event checker both check a change, but they
give different results, so they are different artefacts.

## The flow today

<!-- factory:start -->
Version 0.2.0, drawn by `task factory:write`.

```mermaid
flowchart TB
  intent["Intent<br/>Partly there"]:::partial
  discover["Discover<br/>Partly there"]:::partial
  specify["Specify<br/>Partly there"]:::partial
  plan["Plan<br/>Partly there"]:::partial
  build["Build<br/>Usable now"]:::works
  prove["Prove<br/>Partly there"]:::partial
  release["Release<br/>Built, not proven"]:::unproven
  run["Run<br/>Partly there"]:::partial
  learn["Learn<br/>Built, not proven"]:::unproven
  intent -->|Outcome| discover
  discover -->|Rules and examples| specify
  specify -->|Approved spec| plan
  plan -->|Tickets| build
  build -->|Draft change| prove
  prove -->|Proven change| release
  release -->|Running version| run
  run -->|Signals| learn
  learn -->|Verdict| intent
  classDef works stroke-width:3px
  classDef unproven stroke-dasharray:6 4
  classDef partial stroke-dasharray:6 4
  classDef missing stroke:#c81a0e,stroke-dasharray:2 4
```

### The stages

| Stage | Takes | Gives | Passes when | Today |
|---|---|---|---|---|
| Intent | A need or verdict | Outcome | The outcome has a measure, a starting point, a target, a date and a source for its evidence, and one named owner has agreed it. | Partly there |
| Discover | Outcome | Rules and examples | Every rule has an example and serves the outcome, and every open question has someone to answer it. | Partly there |
| Specify | Rules and examples | Approved spec | The spec passes its own checks, says how the outcome's number will be counted, and the owner has tried a mock of it and approved it. | Partly there |
| Plan | Approved spec | Tickets | Each ticket can go live alone, and points to the scenarios it makes pass without restating them. | Partly there |
| Build | Tickets + Approved spec | Draft change | The approach was written down before the code, the one command that means done passes on the author's machine, and the spec has not been edited to get there. | Usable now |
| Prove | Draft change + Approved spec | Proven change | Every check passes away from the author's machine, a person has reviewed the change against its ticket, and it cannot be merged otherwise. | Partly there |
| Release | Proven change | Running version | The running version passes a smoke test, and the version before it can be brought back. | Built, not proven |
| Run | Running version | Signals | Every service target is measured, an alarm reaches a person, and the outcome's own number is being counted. | Partly there |
| Learn | Signals + Outcome | Verdict | The result has been compared with the outcome on its date, and its owner has decided to continue, change or stop. | Built, not proven |

### The broken joins

- **Run**: its check needs outcome count, which nothing gives yet.
- **Intent to Discover**: nothing in Discover picks up the outcome.
- **Discover to Specify**: nothing in Specify picks up the rules and examples.
- **Specify to Plan**: nothing in Plan picks up the approved spec.

### The parts

A row with more than one part is a choice: any of them fits.

| Stage | Takes | Gives | Parts |
|---|---|---|---|
| Intent | A need + Score + Service report | Outcome | linear-objectives (built, not proven) |
| Intent | A need | Outcome | linear-initiative (built, not proven) |
| Discover | Outcome | Rules and examples | requirements-to-gherkin (partly there) |
| Specify | Rules and examples | Approved spec | write-spec (partly there) **or** sysspec (partly there) |
| Specify | Approved spec | Mock | sysspec (usable now) **or** AWS API template (usable now) **or** Cloudflare API template (usable now) **or** apic (usable now) |
| Specify | Rules and examples | Scenarios | requirements-to-gherkin (usable now) **or** gherkin-feature-authoring (usable now) |
| Specify | Rules and examples | Service targets | write-nfrs (usable now) |
| Specify | Approved spec | Pinned spec | sysspec (partly there) |
| Specify | Rules and examples | HTTP contract | openapi-authoring (usable now) |
| Specify | Rules and examples | Event contract | asyncapi-authoring (usable now) |
| Specify | Rules and examples | Data contract | odcs-authoring (usable now) |
| Plan | Work plan + Approved spec | Tickets | linear-issue (partly there) |
| Plan | Approved spec | Tickets | work-breakdown (partly there) |
| Plan | Outcome | Work plan | linear-project (built, not proven) |
| Build | Tickets + Approved spec | Draft change | AWS API template (usable now) **or** Cloudflare API template (usable now) |
| Build | Tickets + Pinned spec | Draft change | sysspec (partly there) |
| Build | Quality results | Draft change | slopstopper-steward (usable now) |
| Build | Tickets | Approach | linear-deliver (built, not proven) |
| Build | Draft change | Change note | commit-and-pr (usable now) |
| Prove | Draft change + Test results | Proven change | GitHub rules (partly there) |
| Prove | Draft change + Approved spec | Test results | AWS API template (usable now) **or** Cloudflare API template (usable now) |
| Prove | Draft change + Tickets | Ticket review | linear-deliver (built, not proven) |
| Prove | Draft change | Quality results | slopstopper (usable now) |
| Prove | Draft change | Standard results | api-standard (usable now) |
| Release | Proven change | Running version | AWS API template (built, not proven) **or** Cloudflare API template (built, not proven) |
| Release | Running version + HTTP contract | Request results | apic (built, not proven) |
| Release | Running version + Event contract | Event results | evic (built, not proven) |
| Run | Running version | Signals | AWS API template (built, not proven) **or** Cloudflare API template (built, not proven) |
| Run | Signals | Service report | linear-service-level-check (built, not proven) |
| Learn | Signals + Outcome | Verdict | linear-project (built, not proven) |
| Learn | Signals + Outcome | Score | linear-objectives (built, not proven) |
| Learn | Signals | A need | linear-triage (built, not proven) |
<!-- factory:end -->
