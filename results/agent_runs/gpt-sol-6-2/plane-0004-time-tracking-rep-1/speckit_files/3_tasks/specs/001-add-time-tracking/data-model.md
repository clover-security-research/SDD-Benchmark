# Data Model — Time Tracking

Use Plane's UUID and timestamp conventions. Scope new entities to their workspace except the user-global timer. Keep authorization dependent on current memberships, with historical attribution retained for departed users. Database uniqueness and checks cover row identity and local invariants. The shared transaction service validates cross-row scope and state.

## Entries and review

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Time entry | UUID, workspace, issue, person, week, local date, minutes, description, billable, source, actor, timestamps, deletion marker | Issue and week belong to the workspace, person owns the week, date is within the week. Minutes 1–1,440, description ≤2,000 characters. Source is timer, manual, timesheet, calendar or API and is set by the write path. At most one live timesheet-source entry per week/item/date. |
| Timesheet | Workspace, person, Monday date, state, content version, routing mode, assigned reviewer and dominant project when applicable, submission and approval timestamps, approved-by | Unique workspace/person/Monday. State is draft, submitted or approved. Week governs entry lock. |
| Timesheet row | Week, issue, added by, created at | Unique week/item. Explicit rows retain zero-hour items. Entries also imply rows in the read projection. |
| Timer | Unique owner, UUID, workspace, issue, UTC start, captured local date and billable default, optional stop-request UTC instant | One active or pending timer per person across workspaces. Confirm stop validates expected UUID and clears timer only after saving time. |
| Mutation receipt | Actor, operation, idempotency key, request fingerprint, result locator | Scope retries to the original request. Serialize creation with the mutation. Reject reuse with different inputs. |
| Week activity | Week, actor, event, occurred-at, content version, reason or comment, scoped entry-change data | Append-only. Filter entry detail by project access. Persist entry audit to existing issue activity in the same write transaction. |

Create or retrieve the week atomically on first open or entry write. Convert a supplied date to its Monday using date arithmetic. Determine the current local week from the owner's timezone and leave historical dates as stored. Check and lock both weeks on a date move. Grid writes subtract non-grid minutes from the requested total and reject a negative result, remove the grid entry on zero, or replace it on positive. Use a new open week when a date move requires it. Project disablement blocks subsequent entry writes, while authorized users retain access to historical review and finance.

Draft → submitted records assignment and version, including for zero hours. Submitted entry changes increment version and keep assignment. Rejection requires a reason and returns to draft. Approval requires the exact version viewed and records approver and time. Reopen returns to submitted with assignment preserved, increments version, clears the current approval fields and retains historical approvals in activity. Comments append activity independently of entry content version. An unassigned fallback is represented by admin routing, with recipients computed from active independent admins.

## Finance and configuration

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Workspace time settings | Workspace, default approver, rounding increment, calendar enabled, permitted internal destinations | One row per workspace. Default 1 minute, choices 1/5/6/15. Calendar defaults on. Workspace internal restrictions narrow deployment authorization. |
| Project / estimate point | Existing tracking switch, optional client name and default billable on Project, optional estimate minutes on EstimatePoint | Native estimate labels remain intact. Optional mapping supplies the time estimate for remaining minutes. |
| Billing grant / contractor profile | Workspace and person, active finance grant or hourly-contractor classification, actor and timestamps | Unique per workspace/person. Grants effective only for active workspace participants. Grant and contractor classification independent. |
| Rate | Workspace, person, bill or cost kind, optional project, effective date, decimal hourly amount, ISO currency | Unique person/scope/kind/effective date in workspace, including default scope. Amount nonnegative. Project override applies to bill only. Latest applicable date resolves each kind and currency comes from the selected rate. |
| Saved report | Workspace, owner, name, validated definition, timestamps | Definition holds dimensions, range, filters and preset. Saved links identify the definition. Requests always derive viewer access afresh. |
| Export | Workspace, requester, month, kind, format, scope, generation state, private artifact references, errors, timestamps and sent actor | Queued → processing → ready, blocked or failed. Ready → sent or invalidated. Regeneration creates a new export. |
| Export entry | Export, entry, week, captured version, frozen detail, applicable rate, minutes, amount and currency | Unique export/entry, indexed by week and entry. Persist before file publication. Keep included membership and file reconciliation data after sent. |

Use indexes for issue newest-first history, weekly grid lookups, active submitted review queues, workspace/date/project reports, latest rate lookups and export membership joins. Keep decimal calculation precision through aggregation, quantize output amounts to currency precision and document CSV precision. Missing required rates are explicit even if the rest of the scope is priced. Use an hours-only projection for ordinary viewers.

## Calendar

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Calendar feed | Workspace, owner, encrypted URL, host, generation, stable source fingerprint, refresh timestamps, last status and sanitized diagnostic, failure count, pause state | One feed per workspace/owner. Fingerprint keyed from normalized URL for deduplication across reconnects. URL never returned by reads. |
| Timesheet usage | Workspace, owner, last My timesheet open | Unique workspace/owner. Supports seven-day scheduling independently of week rows. |
| Suggestion | Feed, UID, original recurrence occurrence key, UTC interval, display title, optional matched issue, sync revision | Unique feed/UID/occurrence. Show timed busy events only in current and previous local ISO weeks. Remove unconverted suggestions absent in successful refresh. |
| Conversion receipt | Workspace, owner, stable source fingerprint, UID, original occurrence key, resulting entry reference | Unique source occurrence for the owner. Preserve on disconnect and when the worklog is deleted. Conversion and receipt creation are atomic. |

Use bounded sync claims with a generation check before persisting results. Recurrence overrides and timezone changes preserve the original identity, while elapsed duration uses UTC instants. Manual admission is atomic and limited to once per minute per feed. Pause automatic sync after ten consecutive failures, notify once per pause, resume after successful explicit sync or replacement.

## Transaction boundaries

- For shared time writes and deletion, acquire any timer-owner lock first, then issue rows in stable UUID order, then affected week rows in stable order. Create missing week rows with uniqueness and retry conflict recovery. Recheck access and approval after locking. Approve by locking the week and checking the expected version in that transaction. Issue deletion checks all affected weeks and refuses any approved time, with an authorized reference.
- Reopen and mark-sent lock affected weeks before export rows. Reopen rejects any sent membership and invalidates affected unsent jobs or artifacts. Generation selects live approved entries in a consistent database snapshot, captures membership and versions, and publishes only after locking and revalidating those same weeks. An intervening reopen or revision invalidates publication, even if the week was since reapproved.
- Use idempotent worker transitions and post-commit notifications. Orphaned storage writes from a failed publication remain private and are cleaned up. A worker retry must preserve export history and avoid duplicating notification delivery.
