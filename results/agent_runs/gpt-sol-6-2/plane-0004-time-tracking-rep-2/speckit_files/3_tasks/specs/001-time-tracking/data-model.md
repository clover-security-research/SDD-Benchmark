# Time Tracking Data Model

Use Plane UUID/audit conventions and workspace foreign keys. Enforce scope through services and validate referenced records inside transactions.

| Entity | Fields, relationships and invariants |
|---|---|
| Timesheet | Workspace, owner, Monday local date, status, review version, approver or admin queue, submitted timestamp, approver actor and time, approval generation, last opened timestamp at owner/workspace level. Unique workspace/owner/week. |
| Timesheet row | Week and work item, unique pair, plus explicit-add marker. Display explicit rows and rows with entries. Remove only empty rows. |
| Time entry | Week, work item, person via week owner, local date, integer minutes 1–1,440, description at most 2,000 characters, billable, source, audit actor/timestamps. Date must belong to week and item to workspace. Partial uniqueness on week/item/date for timesheet source. Approval is derived from week status. |
| Running timer | Person unique globally, workspace and item, UTC start instant, local start date, optional frozen stop instant. Frozen timer persists until save or explicit discard. |
| Calendar connection | Unique workspace/owner, encrypted URL, generation, display host, last attempt and success, sanitized failure category/excerpt, consecutive failure count, pause flag, next due time, manual throttle timestamp. |
| Suggestion and conversion | Connection generation and occurrence identity (UID plus original recurrence identity or occurrence start), start/end and optional matched accessible work item. Keep a durable mapping from occurrence identity to converted entry or tombstone after deletion. Disconnect removes pending suggestions and connection secrets while preserving conversion lineage and entries. |
| Membership and settings | Instance feature switch, workspace default approver/increment/calendar enabled/destination policy, project existing toggle/client/default billable, workspace member billing manager/hourly contractor flags. Defaults from FR-028. |
| Member rate | Workspace, person, rate kind (bill or cost), optional project for bill override, decimal amount, currency code, inclusive effective date. One version per scope/kind/date. Use latest applicable date; missing rate remains missing. |
| Saved report | Workspace, creator, name, normalized typed definition, revision and audit fields. Visibility across workspace, with viewer-scoped results. |
| Export and line | Workspace, creator, type, format, month, scope, job state, file references per currency, sent actor/time. Immutable snapshot lines contain entry identity, approval generation, canonical exported fields, rates, currency and rounded amounts. |
| Activity and delivery | Actor, timestamp, workspace and related item/week/export, action and allowed metadata. Durable delivery identity per event, recipient and channel. |

## State and locking

- A week begins draft on first open or entry. Submit sets routing and moves to submitted. Reject records reason and returns to draft. Approval checks the reviewed version and records a new approval generation. Reopen returns to submitted and invalidates the prior approval generation for dispatch.
- Increment the review version on entry or row content changes and state transitions. Comments are audit events and do not change reviewed hours. Lock both weeks for date moves. Compare versions inside approval. Validate every CSV row before writes and recheck eligibility under locks to prevent partial imports.
- Acquire serialization locks in a consistent order: timer actor where applicable, affected issues sorted by ID, a workspace finance/settings lock when pricing or dispatch is involved, then weeks sorted by ID. For an approval discovered from a week, collect issue IDs before locking, then recheck the reviewed version and issue set inside the transaction. Reopen and dispatch serialize on source weeks. Dispatch also serializes with any operation that changes eligible scope or valuation, including new approvals, pricing and contractor/client settings.
- Refuse deletion of an item with approved time before side effects. Audit all deletion entry points and cascades. Protect snapshot references from destructive cascades while preserving historical IDs after eligible later deletion of unsent source entries.
- Index week workspace/owner/date and approval queue lookups, entry workspace/date/project access through item and week, entry issue/date, rate scope/effective date, feed due time, and export source lookup by week/entry. Validate index selection with real query plans at target volume.
