# Skill catalog

Sixteen skills in six families. You don't run them by hand: an agent picks a
skill when your request matches its description, so ask for the outcome
("commit this", "open a draft PR", "check my agent setup"). To force one,
name it ("use the instructions-doctor skill"), or in Claude Code type
`/agent-standards:instructions-doctor`.

## Everyday work: `GROUP=work`

| Skill | Use when |
|---|---|
| `commit-and-pr` | creating a branch, committing, pushing, opening a PR, or marking a draft ready |

This one owns every branch, commit and PR. Other skills hand off to it
rather than writing their own.

## Setup and hygiene: `GROUP=setup`

| Skill | Use when |
|---|---|
| `repo-ci-setup` | a repo needs the standard `ci` job, or a PR waits forever on the `ci` check |
| `instructions-doctor` | checking that instructions sit in the right layer and don't compete with the shared skills |

Run `instructions-doctor` once after installing, and again whenever agents
behave inconsistently. Run `repo-ci-setup` once per repo.

## Repo health: `GROUP=repo`

| Skill | Use when |
|---|---|
| `repo-health` | the whole repo needs putting right in one pass: adopting it, before a handover, a periodic tidy |
| `bus-factor` | knowledge lives in people's heads, someone is leaving, or newcomers get stuck |
| `repo-consistency-checker` | docs, comments or config may no longer match the code, or a fact is stated twice |
| `repo-declutter` | docs or comments are true but too long, or carry history that belongs in git |
| `repo-optimization` | making a repo cheap for agents: AGENTS.md, routes into docs/, one task runner |

Each single skill answers one question: is knowledge missing, is what's
written true and said once, is it longer than it needs to be, can an agent
find it cheaply. `repo-health` runs the four in that order. Rulesets and the
`ci` check are `repo-ci-setup`'s.

## API design: `GROUP=api`

| Skill | Use when |
|---|---|
| `openapi-authoring` | writing, reviewing or upgrading a REST API spec (OpenAPI/Swagger) |
| `asyncapi-authoring` | describing events, topics or queues (AsyncAPI), or migrating 2.x to 3.x |
| `api-security` | reviewing or designing an API against the OWASP API Top 10, or fixing an auth bug |
| `api-standard` | checking an API or template against the hungovercoders API standard, or making a template prove it conforms |
| `write-spec` | specifying or changing an API built on a hungovercoders template: features first, then the contracts |
| `write-nfrs` | capturing an API's retention, rate limit, SLOs, recovery and cost, each in its one home |

## Data contracts: `GROUP=data`

| Skill | Use when |
|---|---|
| `odcs-authoring` | writing or reviewing a data contract (ODCS YAML): schema, quality rules, SLAs |

## Requirements: `GROUP=bdd`

| Skill | Use when |
|---|---|
| `requirements-to-gherkin` | a vague idea, story or meeting notes need turning into testable requirements, or questions for stakeholders |

The authoring and repo-health skills came from dataGriff/skills because
their evals showed lift over the baseline (decision 0010); `api-standard`,
`write-spec` and `write-nfrs` were written here, the last two lifted out of
the API templates. Each skill's results are in
`skills/<name>/evals/latest-results.md`.

## Evidence

Checks passed with each skill and without it, over all of its evals, from
its `evals/latest-results.md`. Lift is the difference in points; token cost
is with the skill over without. `task marketplace:write` regenerates this
table; `task check` fails when it is stale.

<!-- evidence:start -->
| Skill | With skill | Baseline | Lift | Token cost | Run |
|---|---|---|---|---|---|
| `commit-and-pr` | not measured |  |  |  |  |
| `repo-ci-setup` | not measured |  |  |  |  |
| `instructions-doctor` | not measured |  |  |  |  |
| `repo-health` | 48/50 | 33/50 | +30 points | 2.68x | 2026-10-25 |
| `bus-factor` | 32/32 | 25/32 | +22 points | 1.39x | 2026-10-15 |
| `repo-consistency-checker` | 30/34 | 26/34 | +12 points | 1.43x | 2026-09-12 |
| `repo-declutter` | 23/23 | 18/23 | +22 points | 1.07x | 2026-09-22 |
| `repo-optimization` | 36/36 | 34/36 | +6 points | 0.64x | 2026-10-25 |
| `openapi-authoring` | 21/21 | 19/21 | +10 points | 1.19x | 2026-09-02 |
| `asyncapi-authoring` | 22/23 | 19/23 | +13 points | 1.02x | 2026-09-02 |
| `api-security` | 23/24 | 20/24 | +12 points | 2.08x | 2026-09-03 |
| `api-standard` | not measured |  |  |  |  |
| `write-spec` | not measured |  |  |  |  |
| `write-nfrs` | not measured |  |  |  |  |
| `odcs-authoring` | 12/12 | 7/12 | +42 points | 0.93x | 2026-09-02 |
| `requirements-to-gherkin` | 17/17 | 15/17 | +12 points | 1.41x | 2026-09-03 |
<!-- evidence:end -->

## Install only what you use

Every installed skill's name and description load into every conversation,
whether or not it triggers.

```bash
task install:skills GROUP=work          # one family
task install:skills SKILLS=commit-and-pr
```

The Claude Code plugin installs everything. To set it up, read
[install.md](install.md) when you're installing for the first time.

## Beyond this repo

Skills from outside this repo, such as Cloudflare's for platform work,
are listed by tier in [external-skills.md](external-skills.md); read it
when you start platform or practice work.
