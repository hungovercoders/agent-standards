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
  it helps. A stage is as far along as the best part that does it, held back
  by the weakest thing its check reads, and by a next stage that does not
  pick up its output. It is worked out for each template, and a tool the
  template does not carry does not count.
- A part that asks again for what it should have been handed, or never
  looks at it, lists it in `ignores`.
- A **route** is the way one kind of work goes. Only a new outcome visits
  every stage. A step may take something other than its stage does, and then
  `passes` says what is asked of it instead. The check follows each route and
  fails if a step takes what nothing has given. `standing` marks what a live
  service already has, such as its spec. A stage marked `never_skip` is on every route.
- `review` says which changes always need a person. Nothing enforces it yet.
- `with` on a fill names the part that does the work underneath, so the two
  are not offered as a swap.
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
| record progress | the `state` of the part, by the rule below |
| say a template now carries a tool | that tool's `joins` |
| show a broken handover | `ignores` on the part that should take it |
| record a gap no part covers | `gaps` |
| change what to do first | `next` |
| change the flow itself | `stages` or `routes`, with a decision record: every part depends on it |

Every state follows one rule:

- `works`: we have seen it do this job, in recorded tests or real use, and
  nothing is missing. `evidence` says where. For Release and Run only a real
  cloud counts.
- `unproven`: nothing is missing, but there is no such record yet.
- `partial`: something it should do is missing, and `gap` says what.

A tool goes on the map when ordinary work passes through it. Setup done once
per repo, such as `repo-ci-setup`, and specialist skills stay in
[the catalog](catalog.md).

Tickets point to the scenarios in the spec and do not restate them, so each
rule is written once.

Give two parts the same artefacts only if you would really swap one for the
other. A request checker and an event checker both check a change, but they
give different results, so they are different artefacts.

## The flow today

<!-- factory:start -->
Version 0.4.0, drawn by `task factory:write`.

```mermaid
flowchart TB
  intent["Intent"]
  discover["Discover"]
  specify["Specify"]
  plan["Plan"]
  build["Build"]
  prove["Prove"]
  release["Release"]
  run["Run"]
  learn["Learn"]
  intent -->|Outcome| discover
  discover -->|Rules and examples| specify
  specify -->|Approved spec| plan
  plan -->|Tickets| build
  build -->|Draft change| prove
  prove -->|Proven change| release
  release -->|Running version| run
  run -->|Signals| learn
  learn -->|Verdict| intent
```

### The stages

| Stage | Takes | Gives | Passes when |
|---|---|---|---|
| Intent | A need or verdict | Outcome | The outcome has a date, a source for its evidence, and either a number to move or a clear test of done. One named owner has agreed it. |
| Discover | Outcome | Rules and examples | Every rule has an example and serves the outcome, and every open question has someone to answer it. |
| Specify | Rules and examples + Outcome | Approved spec | The spec passes its own checks, says how we will see whether the outcome happened, and the owner has tried a mock of it and approved it. |
| Plan | Approved spec | Tickets | Each ticket can go live alone, and points to the scenarios it makes pass without restating them. |
| Build | Tickets + Approved spec | Draft change | How it would be built was written down before the code, the one command that means done passes on the author's machine, and the spec has not been edited to get there. |
| Prove | Draft change + Approved spec + Tickets | Proven change | Every check passes away from the author's machine, the change has had the review its risk asks for, and it cannot be merged otherwise. |
| Release | Proven change | Running version | The running version answers real requests, and sends real events if it has any, as its contracts say. The version before it can be brought back. |
| Run | Running version + Service targets | Signals | Every service target is measured, an alarm reaches a person, and the outcome's evidence is being collected. |
| Learn | Signals + Outcome | Verdict | The result has been compared with the outcome on its date, and its owner has decided to continue, change or stop. |

### The routes

| Kind of work | Starts with | Goes through |
|---|---|---|
| New outcome | A need | Intent, Discover, Specify, Plan, Build, Prove, Release, Run, Learn |
| Everyday job | Tickets | Plan, Build, Prove, Release, Run |
| Bug | Tickets | Specify, Build, Prove, Release, Run |
| Incident | Signals | Run, Release, Specify, Build, Prove, Release, Run |
| Upkeep | An upgrade or Quality results | Build, Prove, Release, Run |

### How far along

| Stage | AWS API template | Cloudflare API template |
|---|---|---|
| Intent | Partly there. No tool in Discover picks up the outcome. | Partly there. No tool in Discover picks up the outcome. |
| Discover | Partly there. requirements-to-gherkin: It never asks which outcome the rules serve. No tool in Specify picks up the rules and examples. | Partly there. requirements-to-gherkin: It never asks which outcome the rules serve. No tool in Specify picks up the rules and examples. |
| Specify | Partly there. write-spec: It does not pick up the page of rules and examples, so questions get asked twice. No tool here looks at the outcome. No tool in Plan picks up the approved spec. | Partly there. write-spec: It does not pick up the page of rules and examples, so questions get asked twice. No tool here looks at the outcome. No tool in Plan picks up the approved spec. |
| Plan | Partly there. linear-issue: It does not know about the spec. A ticket restates its acceptance criteria when it should point to the scenarios. | Partly there. linear-issue: It does not know about the spec. A ticket restates its acceptance criteria when it should point to the scenarios. |
| Build | Usable now. | Usable now. |
| Prove | Partly there. GitHub rules: Not switched on. None of the eight repos we checked on 29 December 2026 had a protected main branch, and the rules ask for no approval. This template has no tool that gives the quality results its check needs. Its check also relies on api-standard, which is only partly there. | Partly there. GitHub rules: Not switched on. None of the eight repos we checked on 29 December 2026 had a protected main branch, and the rules ask for no approval. This template has no tool that gives the quality results its check needs. Its check also relies on api-standard, which is only partly there. |
| Release | Built, not proven. AWS API template: No real deploy is recorded yet. Its check also relies on apic and evic, which are not proven. | Partly there. Cloudflare API template: No real deploy is recorded yet, and the pipeline runs no smoke test after one. This template has no tool that gives the request results or the event results its check needs. |
| Run | Partly there. AWS API template: No alarm has fired on a live service, as far as the repo shows. Nothing yet gives the outcome evidence its check needs. | Partly there. Cloudflare API template: No alert has fired on a live service, as far as the repo shows. Nothing yet gives the outcome evidence its check needs. |
| Learn | Partly there. Nothing yet gives the outcome evidence its check needs. No tool in Intent picks up the verdict. | Partly there. Nothing yet gives the outcome evidence its check needs. No tool in Intent picks up the verdict. |

### The parts

A row with more than one part is a choice: any of them fits.

| Stage | Takes | Gives | Parts |
|---|---|---|---|
| Intent | A need + Score + Service report | Outcome | linear-objectives (usable now) |
| Intent | A need | Outcome | linear-initiative (usable now) |
| Discover | Outcome | Rules and examples | requirements-to-gherkin (partly there) |
| Discover | A need | Idea | linear-project (usable now) |
| Specify | Rules and examples | Draft spec + Approved spec | write-spec (partly there) **or** sysspec (partly there) |
| Specify | Draft spec | Mock | sysspec (usable now) **or** AWS API template (usable now) **or** Cloudflare API template (usable now) **or** apic (usable now) |
| Specify | Rules and examples | Scenarios | requirements-to-gherkin (usable now) **or** gherkin-feature-authoring (usable now) |
| Specify | Rules and examples | Service targets | write-nfrs (partly there) |
| Specify | Approved spec | Pinned spec | sysspec (partly there) |
| Specify | Rules and examples | HTTP contract | openapi-authoring (usable now) |
| Specify | Rules and examples | Event contract | asyncapi-authoring (usable now) |
| Specify | Rules and examples | Data contract | odcs-authoring (usable now) |
| Plan | Work plan + Approved spec | Tickets | linear-issue (partly there) |
| Plan | Approved spec | Tickets | work-breakdown (partly there) |
| Plan | Idea + Outcome | Work plan | linear-project (usable now) |
| Build | Tickets + Approved spec | Draft change | AWS API template (usable now) **or** Cloudflare API template (usable now) |
| Build | Tickets + Pinned spec | Draft change | sysspec (partly there) |
| Build | Tickets | Written approach | linear-deliver (usable now) |
| Build | Draft change | Change note | commit-and-pr (usable now) |
| Build | An upgrade | Draft change | slopstopper-steward (usable now) |
| Build | Quality results | Draft change | slopstopper-steward (built, not proven) |
| Prove | Draft change + Test results | Proven change | GitHub rules (partly there) |
| Prove | Draft change + Approved spec | Test results | AWS API template (usable now) **or** Cloudflare API template (usable now) |
| Prove | Draft change + Tickets | Ticket review | linear-deliver (usable now) |
| Prove | Draft change | Quality results | slopstopper (usable now) |
| Prove | Draft change | Standard results | api-standard (partly there) |
| Release | Proven change | Running version | AWS API template (built, not proven) **or** Cloudflare API template (built, not proven) |
| Release | Running version | Previous version | AWS API template (built, not proven) **or** Cloudflare API template (built, not proven) |
| Release | Running version + HTTP contract | Request results | apic (built, not proven) |
| Release | Running version + Event contract | Event results | evic (built, not proven) |
| Run | Running version + Service targets | Signals | AWS API template (built, not proven) **or** Cloudflare API template (built, not proven) |
| Run | Signals | Service report | linear-service-level-check (usable now) |
| Run | Signals | Tickets | linear-triage (usable now) |
| Learn | Signals + Outcome | Score + Verdict | linear-objectives (usable now) |
| Learn | Signals + Outcome | Score | linear-project (usable now) |
<!-- factory:end -->
