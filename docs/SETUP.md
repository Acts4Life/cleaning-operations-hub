# Setup and adaptation

## Run the offline example

Install Python 3.10 or later and run from the repository root:

```sh
python -B demo.py
python -B -m unittest discover -s tests -v
```

Only the standard library is used. The fictional schedule uses UTC. A future deployment using another IANA zone needs an available time-zone database; the reference rejects unknown zones.

No background task is installed. No messages, invitations, invoices, calendar events, payments or Notion updates are sent. The scripts read the checked-in fictional fixture and print a report.

## Recreate the workspace design

1. Inspect `schema/notion-structure.example.json`. Resolve Clients, Jobs Log, Workers and Expenses to your intended existing or test sources. Review the actual destination schema before any write.
2. Map relation targets exactly: Jobs Log Client to Clients, Clients Jobs to Jobs Log, and Workers Houses Done to Clients. Keep IDs and bindings local. A view is not a separate source.
3. Recreate the listed properties and select options deliberately. Preserve historical rows. Do not replace unknown formula expressions with guessed expressions; verify their definitions first.
4. Choose explicit fields or a separate journal for completion, customer receipts and helper payments. These were not verified as dedicated source properties. Decide how confirmation evidence will be stored.
5. Confirm workdays, capacity, travel buffers, timing rules, helper invitations and service durations. The handoff did not establish current routing rules. A broad calendar display window is not a capacity algorithm.
6. Review templates, native automation actions and buttons in the destination. Their definitions were UNKNOWN in the supplied materials.
7. Implement an adapter only after read-only discovery and preview. Require explicit scope, a stable visit identity, confirmation, duplicate checks, pagination, an audit record and a test-workspace run.

This repository supplies a rebuildable specification and offline examples. It does not contain a production connector. Saved source tasks being enabled does not establish that their outputs were delivered. Compatibility with another scheduler's configuration format remains UNKNOWN.

## Recovery design

The documented backup is read-only: discover all accessible sources, paginate through records, preserve data/schema/relations and meaningful page content, then verify counts and coverage before calling the result recoverable. A downloadable package is manually saved by the operator to their chosen storage location. Creating a ZIP alone is not a recovery test.

`recovery_snapshot` only returns a deep copy of the synthetic JSON fixture, the logical schema, explicit demo relations and a manifest. It reports `Partial` when an expected local collection is missing. Its `Successful demo snapshot` label is confined to those local collections; it makes no claim about any external workspace, attachments, page content or unavailable formula definitions.

For a real adapter, add data/schema/relation files per source and Markdown page content; retain stable local-to-destination references; verify complete pagination and expected counts; record inaccessible content, unsupported blocks and missing attachments; use Partial or Failed when recovery is incomplete. Preserve earlier packages. Exercise reconstruction in a disposable test workspace before claiming success.

The reference does not write a ZIP, upload a package, automate a cloud copy or restore a live workspace.
