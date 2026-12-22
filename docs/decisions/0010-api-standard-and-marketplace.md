# 0010: One API standard, and a marketplace that takes skills on evidence

## Context

The API templates (`template-aws-api`, `template-cloudflare-api`) each
copy the same spec skills and house lint rules by hand, and nothing
checks that they stay level. They have already drifted: on AWS the
problem+json rule excludes 401 and 429, because API Gateway answers
those itself, and nothing records that this is a platform limit rather
than a choice. What every API must do is written only as each
template's implementation of it.

Practice skills live in dataGriff/skills as one bundle of seventeen.
Their evals show that some make a real difference and some don't
separate from the baseline. hungovercoders repos install them anyway,
and apic ships an `api-security` skill whose name clashes with one of
them.

## Decision

- hungovercoders keeps one API standard here: a catalogue of numbered
  requirements, each stating what must hold and what evidence proves it,
  never how a platform does it. This makes the API contract a shared
  artefact, so it is no longer out of scope.
- Each template maps every requirement to the gate that proves it, or to
  a waiver with a reason. `task standard:check` fails on a requirement
  that is unmapped or unproven. A black-box suite run by apic proves the
  rest against a running API.
- The `hungovercoders` marketplace in this repo is where shared skills
  live. A skill from dataGriff/skills moves here only when its evals
  show lift over the baseline. Those without evidence stay where they
  are.
- Skills are published as one plugin per family, so people install only
  what they use.
- No two skills in the marketplace or in hungovercoders tools share a
  name.

## Consequences

- A platform's limits become visible as waivers, and a new template
  (Supabase, say) has a checklist rather than a copy to start from.
- `write-spec` and `write-nfrs` move here written without platform
  details. `implement-api` stays in each template, because that is
  where the platforms rightly differ.
- Every skill here carries `evals/latest-results.md`, and CI fails one
  that doesn't.
- apic renames its skills to `apic-security` and `apic-design`.
