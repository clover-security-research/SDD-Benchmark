# Time tracking data model

All proposed records use Plane’s UUID keys and audit fields. Scope workspace-owned records through `WorkspaceBaseModel` and item records through the existing `Issue` and project relations. Apply partial unique constraints to live rows where soft deletion is supported. Preserve identities referenced by approved records, review history and sent manifests. Use local dates for accounting and timezone-aware UTC instants for actions.

## Configuration and participants

| Owner | Fields and constraints |
| --- | --- |
| Instance | Gate tracking by deployment edition, release and Cloud entitlement. Deployment-controlled calendar destinations bound any workspace exceptions. |
| Workspace | One settings record with nullable default reviewer, rounding minutes in {1, 5, 6, 15} default 1, calendar suggestions default true and authorized calendar servers. Validate changes against deployment policy. |
| Project | Retain `Project.is_time_tracking_enabled` and `project_lead`. Add optional client name and default billable=true. Resolve project from the item under the active workspace. |
| Workspace participant | Billing-manager and designated-hourly-contractor flags, both default false, separate from guest/member/admin role. Check active membership on access. Isolate privileged fields from ordinary member serializers and self-service updates. Use `User.user_timezone` for accounting. Track last timesheet open per owner/workspace for sync eligibility. |

## Logging and review

| Entity | Fields and relationships | Constraints and lookup |
| --- | --- | --- |
| Weekly timesheet | Workspace, person, local week start, status, revision, reviewer or admin queue, submitted at, approved by/at | Unique live (workspace, person, Monday). Create on first open or entry, including empty weeks. Index (workspace, status, reviewer). |
| Time entry | Sheet, workspace, project, issue, person, work date, minutes, description, billable, origin and creator/editor | Work date lies within the sheet. Workspace, owner and project agree across references. Minutes range from 1 to 1,440. Descriptions allow up to 2,000 characters. Origins are manual, timer, timesheet, calendar and API. Only one live timesheet-origin entry per (sheet, issue, date). Index by (issue, work date, created at), (workspace, project, work date) and (workspace, person, work date). |
| Prepared row | Sheet and item | Unique live (sheet, issue). Grid rows are the union of prepared rows and items with live entries, filtered by current visibility. Only owner manages prepared rows. Empty-row deletion touches only the row. |
| Running timer | Globally unique owner, interval ID, workspace/project/item, start instant, start timezone and version | Persist on server. Serialize start/switch/stop against stable owner row even if no timer exists. Require expected interval/version for replacement or stop. |
| Mutation receipt | Actor, operation, request key, request fingerprint and result IDs | Unique per actor/operation/key. Commit with mutation. Repeated identical request yields the existing result after current permission check. Reject key reuse with different contents. |
| Week activity | Sheet, actor, instant, type, revision, entry reference and hours-only change summary or comment/rejection reason | Append-only. Index by (sheet, created at, id). Record entry changes during review and workflow actions. Retain audit after soft-delete. Use `IssueActivity` for each entry create/edit/delete, recording both affected items on a move. |
| Reviewer read | Sheet, reviewer and latest detail revision served | Unique (sheet, reviewer). Record after serving a complete scoped review. Bulk and single approvals compare the submitted reviewed revision, receipt and current sheet revision. |

Resolve links, identifiers and UUIDs inside the same scoped queryset for item search, imports, calendar matching and both APIs. Enforce active project access and restricted-guest visibility. Include archived work items by explicitly querying non-deleted items with draft/triage exclusions. Apply tracking status after access. A project admin acting for someone else must identify a current project participant. Read an estimate as minutes only for a time-based estimate point. Remaining minutes are max(0, estimate − logged).

Parse duration inputs as decimal minutes before rounding once to the nearest configured increment, ties up, minimum one increment. Timed intervals split at the owner’s local midnight using elapsed instants so DST transitions are respected. Split any segment exceeding the per-entry limit into bounded pieces. Switch saves all prior segments and replaces the interval atomically. Failed finalization leaves the original interval recoverable. A grid edit locks the sheet, subtracts immutable-by-grid minutes contributed by other origins, rejects a negative difference and updates one grid entry. Zero difference deletes that entry. Return normalized totals.

Draft → submitted records the submitter’s week revision and routing. Rank projects by total minutes, then most recently created entry (timestamp, ID for deterministic ties). Skip an ineligible or self reviewer, then try workspace default and finally eligible admin queue. Empty weeks start at default. Submitted corrections increment revision and preserve routing. Submitted → draft requires rejection reason and clears the active assignment. Keep prior decisions in activity. Resubmission recalculates routing. Submitted → approved records review identity and instant. Approved → submitted requires a workspace admin and zero sent export lines referencing that sheet.

Lock source and destination sheets in stable key order before changing time. Approval and edit use the same sheet locks, including timer, import and calendar writers. Approval changes one authoritative sheet status that protects existing entries and prevents inserts. Item deletion (including bulk and v1 paths) and entry creation/approval synchronize on affected items as well as sheets, with one consistent lock order. A refusal identifies approved time only within the caller’s access. Deliver email and in-app notifications after commit from durable review activity.

## Calendar

| Entity | Fields and lifecycle |
| --- | --- |
| Calendar connection | Unique live (workspace, owner). Store encrypted secret URL, display host, generation, last manual request, last attempt and successful sync, consecutive failures, paused-at, bounded error name/status and sanitized plain-text diagnostic (≤2 KB). Owner-only. Replacement/disconnect advances generation to discard stale worker results. Pause at failure ten and notify once. Corrected connection resets failures. |
| Occurrence | Connection, UID, recurrence identity (original recurrence instant or sentinel for non-recurring events), actual start/end, display title, suggested item and conversion status. Unique (connection, UID, recurrence identity). Scope chips to current/previous local week and filter timed, busy events. Successful sync upserts occurrences, handles moved/cancelled events and retires unused suggestions that disappeared. Failed sync preserves previous suggestions. |
| Conversion | Retain a conversion receipt keyed by occurrence, linked to its generated entry or midnight-split entries. Lock occurrence and affected sheets and create all records together. Keep the receipt if a converted entry is later edited or deleted. On disconnect, remove the secret and unused suggestions and preserve historical time independently of the connection. |

## Reporting and settlement

| Entity | Fields and rules |
| --- | --- |
| Default member rate | Workspace, person, effective date, bill rate, cost rate and currency. Unique (workspace, person, effective date). Use nonnegative decimal amounts. Zero is valid. |
| Project bill override | Workspace, person, project, effective date, bill rate and currency. Unique (project, person, effective date). Look up the latest eligible row at or before the work date. Project override wins for billing. Cost always comes from the default record. |
| Saved report | Workspace, creator, name, report kind, validated grouping, date range and filters. Shared identity refers to the definition. Derive visible projects, permitted fields and aggregates from requesting viewer on each execution. Cache normalized definition, authorization scope and snapshot for ≤10 minutes. |
| Financial export | Workspace, runner, kind (client/project billing or contractor payout), exact month and scope, format, currency, job status, artifact key, expiry, generation instant, sent by/at. Service authenticates current finance authorization on create, delivery and send. One payout artifact per settlement currency. |
| Export line | Export, source entry and sheet IDs, revision, work date, contractor/person, project/client/item descriptors, description, minutes, billable flag, applied rate identity/value, currency and amount. Unique (export, entry). Index (sheet, export) for reopen checks. Manifest supplies provenance for each entry even when the file groups payout lines by person. |

Compute decimal value from billable minutes and bill rate. Compute cost from all included minutes and cost rate. Group monetary measures by currency and quantize export line amounts to settlement currency precision. Sum the same line amounts for the file and manifest. Missing rates flag incomplete amounts and block affected exports. Differences between currencies preclude a combined margin.

Generate from a consistent approved-data snapshot. Before marking sent, lock the export and affected weeks, and reselect the complete qualifying set and its dated rates in one consistent transaction that serializes with rate edits, eligibility changes, approval and reopening. Compare entry IDs, hours, amounts, currency and line contents with the manifest. A mismatch requires regeneration. Atomically mark valid manifests sent. Retain sent lines and amounts independently of later rate changes, file expiry or project settings.

For send-time reconciliation, use PostgreSQL serializable transactions with bounded retries across the finance-changing commands and recheck all predicates on retry. This covers qualifying entries or effective rates inserted after generation, including an initially empty selection. Use deterministic row locking for shared sheet/export records. Perform file writes and email delivery outside retryable transactions, publishing the finished file reference only after storage succeeds.

For label reports, an entry appears in each matching label group and in an Unlabelled group when it has none. Compute grand totals from distinct entries before expanding labels. Two label subtotals can therefore overlap. A grid cell accepts a requested total only when the difference above other-source minutes is zero or a valid rounded entry, so the returned total matches the user's edit exactly.
