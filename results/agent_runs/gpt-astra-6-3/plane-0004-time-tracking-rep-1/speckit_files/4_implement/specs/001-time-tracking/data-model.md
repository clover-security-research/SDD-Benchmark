# Phase 1 data model

Use Plane UUIDs, creation/update audit fields, foreign keys and active-row partial uniqueness where soft deletion applies. Validate workspace agreement through linked project, issue, membership and sheet on every write. Preserve historical actor IDs independently of active membership.

## Configuration and work

| Record | Fields and invariants |
|---|---|
| Instance entitlement | Cloud plan availability or instance switch, self-managed 1.14 enabled by default |
| Workspace time settings | Unique workspace, nullable default approver, Monday constant, increment in 1/5/6/15 default 1, calendar enabled by default, authorized hosts/CIDRs, policy revision |
| WorkspaceMember | Billing manager and hourly contractor flags default false, independently administered |
| Project | Tracking default off, optional client ≤255 characters, default billable true |
| Sheet | Unique workspace, user, Monday date. Status draft/submitted/approved, content revision, assigned reviewer or admin pool, submitted time, approver and approval time, last opened time |
| Row | Unique sheet and issue. Explicit pin persists without entries. Union pins with distinct logged issues for display |
| Entry | Sheet determines person and workspace. Issue determines project. Local date within sheet, integer minutes 1–1440, billable, description ≤2000 characters, origin manual/timer/timesheet/calendar/api, optional interval or occurrence ID. Unique live timesheet-origin entry per sheet, issue and date |
| Timer state | One per user globally, version retained while idle, interval UUID, workspace, issue, UTC start, timezone, optional frozen end and pending adjustments |
| Activity | Append-only sheet, optional entry and issue IDs, event, actor, timestamp, before/after work fields or decision, comment/reason, revision. Moves write both histories. Exclude rates and feed metadata |

Parse decimal hours and explicit hour/minute units exactly. Validate raw manual range first. Round to nearest increment with ties up and minimum one increment. A cleared grid value deletes only the grid component. Index entries by issue/newest, sheet/date and date/issue, sheets by workspace/status/Monday/person and reviewer/status. Use existing project and membership indexes for scoping.

## State and locking

Create sheets on first open or write using unique-key conflict recovery. In one atomic command lock affected users in UUID order for timer operations, then workspace coordination records in stable order for settlement-sensitive writes, affected issues and sheets in stable order, then entries. Re-read policy, references, versions and status under lock. Coordinate membership/settings changes through the same policy record. Increment both affected sheet revisions on moves. Commit activity with mutations and dispatch idempotent notifications after commit.

Idle → running → idle or replacement requires expected version. Freeze a blocked stop as pending correction with no entries or successor. A retry uses the preserved interval and current authority. Store a unique interval/segment key to avoid duplicate saves.

Draft → submitted stores the highest summed project’s active lead, ordering ties by newest creation then stable project ID. Skip self and ineligible leads, then try active default, then current non-owner admins. No candidate leaves the submission pending. Submitted edits retain assignment. Reject with reason → draft. Approve at reviewed revision → approved. Admin reopen → submitted preserves eligible assignment, otherwise use admin queue. Keep prior decisions in activity. Every transition increments revision. Derive entry lock from parent status. Block indirect mutations including bulk soft deletion, cascades, issue moves and purge jobs through shared guards and database protection for hard deletes.

## Calendar

Feed is unique by workspace and owner with ciphertext, host, generation, enabled/paused state, manual attempt time, last success, failure count, sanitized diagnostic and last scheduled attempt. Occurrence is unique by feed, UID and original recurrence ID (singleton sentinel for standalone events), with UTC bounds, local day, minimal display text, optional match, converted timestamp and entry reference. Lock occurrence during conversion. Keep a conversion marker through refresh and entry deletion. On disconnect erase credentials, diagnostics and unconverted events, retaining only minimal converted provenance. Discard late worker results if generation changed.

## Finance

- Rate rows hold workspace, person, effective date, ISO currency and nonnegative decimal hourly amounts. Default rows require bill and cost, overrides require project and bill only. Separate unique indexes on person/workspace/date for defaults and person/project/date for overrides support descending as-of lookup.
- SavedReport stores workspace, creator, name, normalized filter/group definition and revision. Never store viewer results in the definition.
- Export stores workspace, kind, month, scope, currency, requester, private object key, checksum, source fingerprint, state and sent timestamp. Immutable lines retain entry and sheet IDs, source fields, applied rate IDs and amounts. Index sheet/export for reopen checks.
- Queued → ready or failed. Build from a consistent approved snapshot. Recompute full scope including new qualifying entries, contractor flags, mappings and rates under the workspace settlement lock before publishing and sending. Differences → stale. Reopen invalidates unsent contributing files in the same transaction. Ready → sent protects every linked sheet permanently. Never rewrite sent lines or bytes.
