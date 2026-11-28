# Cleaning Operations Hub

**A four-database operating system for a small cleaning business: client defaults, dated visits, daily helper earnings, and expenses.**

This showcase explains an existing workspace design created by the repository owner and provides a new, independent offline reference implementation using fictional data. It does not connect to a live business or install a Notion template automatically.

## The problem

A recurring client has a usual charge, but a specific visit can have a different charge or staffing arrangement. A helper can earn one agreed day amount while visiting several houses. A calendar booking does not prove that work happened, a billed amount does not prove payment, and an expense record does not prove that its receipt is saved.

Keeping these facts in a single calendar or an informal chat makes it easy to overwrite history, count a day rate more than once, or expose financial details in a shared schedule.

## The solution

The workspace separates four kinds of record and gives the calendar a narrower job: display scheduled visits with a stable identity for each visit.

```mermaid
flowchart LR
    C[Clients: recurring defaults] --> J[Jobs Log: dated visits]
    C --> W[Workers: daily earnings]
    J --> R[Confirmed updates and dated reporting]
    W --> R
    E[Expenses: costs and receipt metadata] --> R
    J --> P[Non-financial calendar projection]
    C --> B[Read-only recovery design]
    J --> B
    W --> B
    E --> B
    B --> M[Operator downloads and copies backup]
```

Workers' **Houses Done** relation points to Clients. Reconcile it with the work date; it is not a direct relation to a specific visit.

| Before | Design choice | What it helps prevent |
| --- | --- | --- |
| One usual charge reused for every question | Client defaults and dated visit values stay separate | A special visit rewriting the recurring agreement |
| Several houses treated as several day rates | One confirmed daily earnings record per worker/date in the demo | Multiplying an agreed day amount |
| Calendar title used as the only identity | Source marker uses the visit identifier | Merging two visits for the same client on one day |
| All business details copied into a shared event | Calendar projection uses a short field allowlist | Charges or helper pay leaking into schedule text |
| Booking treated as completion or payment | Explicit confirmation and separate facts | Reporting planned work as completed or billed as received |
| A folder called backup treated as proof of recovery | Data, schema, relations and coverage recorded together | Mistaking an incomplete export for a recoverable copy |

These are design goals and behaviors demonstrated by tests, not measured business outcomes.

## Try it in one minute

Requires Python 3.10 or later. No packages, accounts, API calls or credentials are needed.

```sh
python -B demo.py
python -B -m unittest discover -s tests -v
```

The fictional example changes one visit charge while retaining the client default, projects three same-day visits, repeats the projection without creating duplicates, records one daily earnings amount, and reports a local snapshot manifest. Amounts are arbitrary demonstration units, not actual rates.

Expected calendar counts:

```text
First run:  created 3, updated 0
Repeat:     created 0, updated 0, already current 3
```

`demo.py` only prints results. The calendar is an in-memory list. The snapshot function returns a Python object; it does not export a live workspace, create a download, or copy anything to cloud storage.

## What is documented and what runs here

| Item | Evidence or implementation boundary |
| --- | --- |
| Four-source workspace, 37 properties, views, relation targets and listed templates | Documented structure supplied by the owner, observed November 28, 2026; logical names only in `schema/` |
| Scheduled calendar projection and read-only backup workflow | Saved task settings were enabled in the supplied handoff; successful executions were not independently verified |
| Offline update, projection, reporting and snapshot functions | New reference code in this repository, exercised with fictional fixtures and tests |
| Visit status, completion confirmation, customer payment received and helper paid fields | Explicit demo extensions; equivalent dedicated properties in the original workspace are UNKNOWN |
| Notion formula expressions and native buttons/automations | UNKNOWN; documented formula behavior is recorded separately from exact formula source |
| Connector identities, custom assistant configurations, live deployment and scheduler compatibility | UNKNOWN; no connector or background scheduler is implemented here |

The owner's existing `cleaning-business-scheduler` repository is a separate project. This repository presents the broader operating model. Their live bindings and compatibility have not been established.

## Rules the reference demonstrates

- Update an existing visit only after explicit confirmation. Keep the previous value in history and leave the client's recurring defaults alone.
- Keep missing amounts unknown. Reports list known subtotals and the records excluded because values were missing.
- Keep billed, received, earned, paid and operating expenses separate. The documented visit-level `Net Profit` behavior subtracts two helper fields before other expenses; it is not complete business profit.
- Record an agreed day amount once. Do not infer a worker payment from an earnings record.
- Search calendar source markers before creating an event. An ambiguous marker or an unmarked legacy match requires review. Preserve unrelated events. Retain an existing cancelled event with a cancelled title.
- Project scheduled visits only, within the demo's prior-two-day/next-30-day window. Completed history does not create new events.
- Treat configured calendar blocks as display conventions. The fictional demo's UTC hours are not arrival commitments, routing decisions or measured service durations.
- Do not create future visits from `BI-monthly`: its cadence needs clarification. Frequency is metadata in this demo.

## Build your own

1. Read [the data model](docs/DATA-MODEL.md) and [the setup guide](docs/SETUP.md). Create the four sources or map equivalent existing sources without replacing history.
2. Copy `template.example.json` to a local, ignored `template.local.json`. Replace the fictional business, branding, services and schedule with your own design inputs. The demo reads only `schedules.calendar_demo` from **template.example.json**; use a code change to select your local file.
3. Use [BUILD-WITH-AI.md](BUILD-WITH-AI.md) with ChatGPT, Codex, Claude, or another provider. Provider and branding choices are independent inputs.
4. Resolve unknown formulas, lifecycle/payment fields, permissions, identities and capacity rules before adding adapters. Read-only discovery comes first; review proposed writes against a test workspace.
5. Run the tests with fictional data and check a repeat projection, a cancellation, an unknown amount and a partial backup.

## Folder layout

```text
operations.py                         Pure offline business rules
demo.py                               Fictional end-to-end example
sample-data/operation.json            Fictional clients, visits and costs
schema/notion-structure.example.json  Logical four-source structure
docs/DATA-MODEL.md                    Source semantics and demo mapping
docs/SETUP.md                         Setup, unknowns and recovery design
BUILD-WITH-AI.md                      Provider-neutral rebuild instructions
template.example.json                Fictional rebuild inputs
tests/                               Behavioral tests
```

Licensed under the [MIT License](LICENSE).
