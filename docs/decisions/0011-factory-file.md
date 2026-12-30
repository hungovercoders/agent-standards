# 0011: The factory is one file, and its stages name no tool

## Context

We are building a software factory out of separate repos: templates,
skills, apic, evic, sysspec, slopstopper. Each documents itself, and
nothing says how a need becomes a result through all of them, what one
hands to the next, or which could be replaced. A map drawn by hand went
out of date within days.

## Decision

- `factory/factory.json` describes the flow as stages. Each has what it
  takes, what it gives and the check it must pass. Stages never name a
  tool, and a check enforces that.
- Tools are parts. Each says which stage it works in, what it takes and
  what it gives. Two parts with the same answers can be swapped, so
  composability is worked out from the file and not claimed in prose.
- Not all work goes all the way round. `routes` give each kind of work its
  own way through the same stages, and none may skip Prove. Where smaller
  work brings less to a stage, the route says what is asked instead.
- A tool counts as working only with evidence: recorded tests or real use.
- How much review a change needs depends on its risk: contracts, access,
  data and infrastructure always get a person, and small green upkeep may
  not. This is a rule we state, not one a tool enforces yet.
- Everything made must be used: taken by a stage or a part, or read by a
  stage's check. A handover that no part picks up holds the stage back.
- A ticket points to the scenarios it makes pass and does not restate
  them. The spec is the one home of a requirement.
- The map and the tables are drawn from the file, and `task check` fails
  when they are stale.
- The file lives here, with the other things every repo shares, and not in
  a repo of its own. It is JSON because our scripts use only the standard
  library.
- It describes and guides. It does not run anything: the work and its
  checks stay in the tools.

## Consequences

- A new tool, or a new platform, has a list of what it must take and give
  before it counts as a swap.
- A stage no tool does shows as missing, which is how gaps are found.
- Changing a stage changes what every part has to fit, so it needs a new
  decision record. Changing a part does not.
- Our Linear tickets carry acceptance criteria of their own today, so
  `linear-issue` has to change in its repo before this holds.
- Whether a part `works` is typed in by a person. No check can see that
  a tool has changed in its own repo, so whoever changes one updates it here.
- A skill that reads the file and guides a piece of work through it comes
  later, once a service has been deployed for real.
