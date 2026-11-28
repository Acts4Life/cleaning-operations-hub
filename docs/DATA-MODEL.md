# Data model and evidence boundaries

The schema file preserves the four logical sources, their 37 observed properties, listed select options, relation targets, linked views and visible template names. It contains no records or connection identifiers. A view is a lens over a source, not another independent database.

## Source model

| Source | Role | Important distinctions |
| --- | --- | --- |
| Clients | Recurring agreement and reference details | `Charged` is the usual charge. `Jobs` relates to Jobs Log. Address and Phone are schema fields only; the demo contains neither actual contacts nor locations. |
| Jobs Log | One dated visit | `Amount Charged` and the two named helper amount fields belong to that visit. `Client` relates to Clients. `Total Worker Pay` is a number field, not an observed formula. |
| Workers | Dated helper earnings | `Houses Done` relates to Clients. It needs the work date for reconciliation; there is no verified direct visit relation. Earnings do not prove payment. |
| Expenses | Operating cost and receipt availability | Receipt Yes/No records availability metadata. A receipt file location and invoice/customer-receipt workflow were not established. |

Clients exposes New, Active and Inactive statuses and a `New Client` template. Jobs Log exposes a `New Job` template. No Worker or Expense template was listed. Client frequency includes both `Bi-weekly` and `BI-monthly`; do not silently interpret the latter as every two months or twice per month.

The schema retains two separate unknown formula expressions:

- `Net Profit`: documented as Amount Charged less Helper B Amount less Helper A Amount. Other expenses are not subtracted. The exact Notion formula, including its blank handling, is UNKNOWN.
- `Number of Workers (calc)`: documented as counting the two named helper fields when their entered amount is greater than zero. The exact expression is UNKNOWN.

A third helper is a Worker Names option without a corresponding named amount field in the observed Jobs Log. This discrepancy must be resolved before treating these fields as complete staffing costs. The observed Workers earnings chart counts records grouped by ID #; it does not sum earnings.

## Independent offline representation

The demo uses JSON records with stable synthetic IDs. It is a reference implementation of selected rules, not an import/export format accepted by an existing application.

| Offline collection/field | Relationship to the documented design |
| --- | --- |
| `clients`, `usual_charge_units`, `frequency` | Logical client defaults; currency-free fictional units |
| `visits`, `client_id`, `date`, `amount_charged_units`, `helper_a_units`, `helper_b_units` | Dated visit information and the documented two-helper amount pattern |
| `worker_days`, `client_ids`, `earned_units` | Daily earnings with client references, matching the source's relation target |
| `expenses`, `amount_units`, `receipt_available` | Cost and receipt availability metadata |
| `status`, `completion_confirmed`, `payment_received_units`, `paid_units` | New demo-only lifecycle/payment fields; their original dedicated equivalents are UNKNOWN |
| `history` | New demo audit structure storing prior values for confirmed updates |

`visit_margin_before_operating_expenses` demonstrates the documented arithmetic with Decimal values. Unknown input produces an unknown result. It does not reproduce the missing Notion formula source. `summarize` reports only explicitly completed visits as billed, and reports missing amounts alongside known subtotals. It performs no payment reconciliation.

The daily earnings function stores a supplied agreed amount, not a calculated per-house rate. Repeating the same worker/date/ID and values is a no-op. A confirmed change updates the same daily record with history. It does not rewrite historical per-visit amounts or derive payment from earnings.

## Calendar projection

Every eligible visit has its own `NOTION-SYNC: visit-...` marker. Two visits can share a client and date. Matching by client/date alone would merge separate facts.

The in-memory adapter checks markers, reports ambiguous duplicates, and refuses to claim unmarked legacy events just because their title and date match. It returns counts for created, updated, already current, missing information and problems. It never deletes an event or writes an external calendar.

Event fields are limited to title, date, start, end, time zone, source marker and a fixed source-review description. Visit notes and all financial values are excluded. Live helper invitation rules, event colors, destination calendars and source URLs require a separately reviewed connector. They are documented design concerns, not implemented capabilities.
