# The platform

What `write-spec` and `write-nfrs` need to know about this template's
platform, and nothing else. Each section is named by those skills; keep
the headings. Everything here is a fact of the template, not a choice for
the API's owner.

## Owner

Where the business domain and the team that own the API are recorded, what
else the owner must say before anything deploys (a monthly budget, say),
and the task that shows what is set.

## What the platform answers

Each status the platform answers before the handler runs (often `401` and
`429`), and the body it sends: a `Problem`, or something else that the
contract must document. Which layer verifies the bearer JWT.

## Subscribers

How a subscriber to the published events is let in (a queue of its own, an
account allowed on the bus), where it is recorded, and what it reads: the
CloudEvent itself, or the platform's envelope around it.

## Data

The `production` server's `type` and `location` for the bucket, any
storage setting the platform offers (compression, say), and how another
reader is let in.

## Requirements

| Requirement | Home | Proven by |
| --- | --- | --- |
| How often a caller may call | the shape of root `x-rate-limit` | the test of the deployed limit |
| Availability and latency alerts | the alert each SLO becomes | |
| How it recovers | what the platform keeps restorable, and the runbook section | |
| What it may cost | a budget, a per-request limit, or the account's usage notifications | |
| Who owns it | the file of the Owner section | the check that refuses to deploy without it |
| Platform checks | the tasks write-nfrs runs after the shared gates | |
