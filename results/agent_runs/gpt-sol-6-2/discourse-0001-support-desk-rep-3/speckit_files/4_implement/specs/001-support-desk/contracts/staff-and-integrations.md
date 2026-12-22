# Staff UI and Agent Integration Contract

## Staff UI

| Surface | Capability |
|---|---|
| Site admin | Enable the feature, provision an eligible incoming inbox, manage its staff and lead groups, and approve desk-specific private file destinations within site policy. |
| Desk configuration | Admins and leads edit branding, the prefix before allocation, SLA targets and rules, auto-close interval and host list, and run resumable conversion with progress and skipped counts. Group grants require site admin or authorized target-group management. |
| Agent queue and search | Show stable references, subject, status, priority, assignment, tags, public activity and SLA due state. Search by reference and preserve authorized topic search, bookmarks and review. |
| Ticket sidebar and composer | Show ticket metadata, requester and participants, timeline and linked files. Allow eligible staff to reply, leave notes, triage, assign, manage participants, apply macros and export a staff PDF. |
| Shared macros | Desk staff create, edit and delete definitions, choose ordered actions and see the last editor. Applying a macro validates current authority and reports failures. |
| Dashboard and audit | Status counts, breaches and first-response time. Individual CSAT is available to the corresponding agent and per-agent breakdowns to leads and admins. Ticket and desk settings changes show actor attribution. |

## Proposed scoped JSON endpoints

Use plugin routes under `/support-desk/api/v1/desks/:desk_id`. Ticket paths below are relative to that base. Require an attributable agent integration credential with an explicit read or write scope for the target desk, plus current agent or lead membership. Membership and permission checks run in shared services. Browser staff routes use their forum session and Guardian.

| Method and path | Scope | Contract |
|---|---|---|
| GET /tickets | read | Bounded paginated desk queue, with status and assignment filters. |
| GET /tickets/:reference | read | Staff ticket fields, authorized thread and notes, timeline and attachment metadata. |
| PATCH /tickets/:reference | write | Validate status, priority, assignee and tags. Return updated fields. |
| POST /tickets/:reference/macros | write | Accept macro ID and idempotency key. Return invocation result with ordered effects or accepted pending delivery state. |
| POST /tickets/:reference/notes | write | Accept note text and idempotency key. Return created staff-only post identifier. |

Use 401 for absent authentication, 403 for an insufficient scope, 404 for unknown or inaccessible desks/tickets, and 422 for invalid changes. Reject reuse of an idempotency key with different input. Ticket detail includes the desk-scoped metadata in the [data model](../data-model.md). Existing topic operations must use equivalent eligibility checks when updating a desk ticket.

## Workflow events

Emit committed ticket event IDs, desk and ticket identifiers, event kind, actor and trigger, timestamp and permitted changed fields for status, assignment, macro and participant transitions. System executions carry the desk system actor. Consumers can deduplicate by event ID. Customer message bodies and internal note text stay outside event payloads.
