# Events the API publishes

Part of the `write-spec` skill: read it when the repository has the publish component and something the API does must be announced.

What other services are told is specified too: a scenario says when an
event is published, and `specs/contracts/asyncapi.v<N>.yaml` says what it is, as a `send`
operation. Ask the user, and confirm:

- **what others need to know happened** - name each event for the thing and
  what happened to it, in the past tense: "a beer was retired" (type
  `...beer.retired.v1`, message and operations `_v1`). One event per thing;
- **what it carries.** Enough for a subscriber to act without calling back,
  and nothing private: an event is read by services you do not know. Every
  property is a promise, so start small; adding one later is not breaking;
- **when it is not published** - a request that was refused changes
  nothing, so it publishes nothing. Write that scenario;
- **who subscribes**, if they know. How a subscriber is let in, and what
  it reads (the CloudEvent itself, or the platform's envelope around it),
  is in `docs/platform.md` (Subscribers): record each one where it says,
  and tell the user how a subscriber reads an event.

State the promise to the user, because it is the template's and not theirs
to choose: an event is delivered at least once, and events about one thing
may arrive out of order. Put it in the contract's `info.description`.

Write a scenario for each event, tagged with its `send` operation and the
operation that causes it, and one for a refused request. Then
`task asyncapi:check`, `asyncapi:lint`, `asyncapi:compat` and
`asyncapi:examples`. A published event has subscribers: a breaking change
is a new type alongside the old one (`docs/spec.md`).
