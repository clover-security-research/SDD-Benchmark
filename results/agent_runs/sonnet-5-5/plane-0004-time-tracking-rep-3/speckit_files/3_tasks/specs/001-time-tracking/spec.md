# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Time Tracking PRD (WM-1820): worklogs on work items with a timer, a weekly workspace timesheet, calendar suggestions, submit & approve, a rate card, reports and billing/payout exports. The Time Tracking project switch already exists; the feature behind it does not."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest working on a work item in a project with time tracking on starts a timer from the work item, or enters a duration and date by hand. The work item gets a **Time** tab (replacing today's empty "Worklog" state) with a totals bar (logged, estimate if the project uses time estimates, remaining) and a list of entries, newest first. Each entry shows the person, date, duration, description and billable flag. A running timer is also visible in the workspace header, and exists once per person regardless of browser.

**Why this priority**: Everything else (timesheets, approval, reports, exports) is built from time entries. This is the smallest slice that delivers value and replaces the "second tool" workflow.

**Independent Test**: In a project with time tracking on, start and stop a timer on a work item, add a manual entry (`1h 30m`), and see both in the Time tab with correct totals.

**Acceptance Scenarios**:

1. **Given** a work item in a project with time tracking on, **When** the user starts the timer and stops it later, **Then** a form opens with the elapsed duration (editable), a description and a Billable toggle defaulting to the project's "Billable by default", and saving creates an entry dated for the user's local day.
2. **Given** a running timer on work item A, **When** the user starts a timer on work item B, **Then** the timer on A is stopped and saved as an entry and only B's timer runs.
3. **Given** the user enters `1h 30m`, `1.5` (hours) or `90m`, **When** they save, **Then** each is stored as 90 minutes.
4. **Given** a project with time tracking off, **When** anyone tries to log time (UI or API), **Then** it is refused with the code `time_tracking_disabled` and the Time tab/timer are not offered.
5. **Given** an archived or closed work item in a time-tracking project, **When** a member logs time, **Then** it is accepted.
6. **Given** a member who is not a project admin, **When** they try to log or edit time for someone else, **Then** it is refused; a project admin of that project can do so.
7. **Given** a duration of 0 minutes or more than 1,440 minutes, or a description over 2,000 characters, **When** saved, **Then** it is rejected with a clear message.
8. **Given** a viewer who is not a billing manager or workspace admin, **When** they open the Time tab, **Then** they see hours only — no per-entry value, bill rate or cost, directly or by implication (see FR-021).

---

### User Story 2 - Weekly timesheet across projects (Priority: P1)

A person opens **Time → My timesheet** and sees the current week (Mon–Sun) as a grid: rows are work items, cells are hours. They add rows by searching recent work items (assigned, created, commented on, or logged time on in the last 30 days) or by pasting a work-item link, identifier (`KF-142`) or UUID. Each row shows identifier, title, state, priority and project. Typing in a cell creates or updates their single "timesheet" entry for that work item and day; timer and manual entries appear in the same cells.

**Why this priority**: The timesheet is the unit of submission and approval and the main place most people will log time.

**Independent Test**: Open the current week, paste a work-item link, type hours into two days, and confirm the entries also appear in the work item's Time tab.

**Acceptance Scenarios**:

1. **Given** no timesheet exists for the week, **When** the user first opens the week or logs the first entry, **Then** one is created; there is never more than one per person per week.
2. **Given** a pasted link, identifier or UUID of a work item the user can access, **When** they add the row, **Then** the row appears with identifier, title, state, priority and project; link, identifier and UUID behave identically.
3. **Given** a pasted link, identifier or UUID of a work item the user cannot access, in a project they are not part of, in another workspace, or that does not exist, **When** they add it, **Then** the response is the same "not found" outcome in all cases and no details of the work item are revealed.
4. **Given** a row with no hours, **When** the user leaves and returns to the week, **Then** the row is still there.
5. **Given** the user's timezone, **When** an entry is saved, **Then** its week is the ISO week (Monday start) of its date in that timezone.
6. **Given** a week with zero hours, **When** the user submits, **Then** submission is allowed.
7. **Given** a week in the same timezone-adjusted boundary (e.g. Sunday 23:30 local), **When** a timer is stopped, **Then** the entry lands on the user's local date at the time it was started.
8. **Given** a week imported from a CSV (migration from another tool), **When** rows reference work items by link or identifier, **Then** they resolve exactly as in the grid, with the same access rules.

---

### User Story 3 - Submit and approve a week (Priority: P1)

The person clicks **Submit week**; the timesheet shows beforehand who it goes to ("Goes to: Ana Ruiz"). The approver is the lead of the project where the person logged most minutes that week (tie: project of the most recent entry); if that project has no lead, the workspace's default approver; if none, every workspace admin sees it. The approver (notified in-app and by email) opens **Time → Approvals**, sees one card per week (person, total hours, billable hours, entries grouped by project), and can comment, **Reject** (with a reason; week returns to draft) or **Approve**, individually or via **Approve selected**. Approved weeks and all their entries are locked.

**Why this priority**: Approved time is the only time that may reach billing and payouts; without it the feature cannot feed finance.

**Independent Test**: Submit a week with entries in two projects, verify routing to the lead of the larger project, approve it as that lead, and verify entries can no longer be edited or deleted.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** submitted, **Then** it becomes `submitted`, the approver is computed and stored, and they are notified in-app and by email.
2. **Given** a submitted week, **When** its author edits entries, **Then** edits are allowed without recalling the week, and each edit appears in the week's activity.
3. **Given** an approver who loaded the queue and then the author changed an entry, **When** the approver clicks Approve, **Then** the approval is refused with a "this week changed since you opened it — review again" message and the card refreshes; nothing is approved that the approver did not see.
4. **Given** a submitted week, **When** the approver approves, **Then** the week and all its entries become `approved`, with who and when recorded, and no entry can be added, edited, moved or deleted in that week by anyone (including project admins, via UI, timer stop, calendar conversion or API).
5. **Given** a week being approved while the author concurrently saves a cell, **When** both complete, **Then** the end state is consistent: either the new edit is included and was visible to the approver's check, or it is rejected as locked — never an unlocked entry inside an approved week or an approved week containing an unseen edit.
6. **Given** a rejected week, **When** the approver submits a reason, **Then** the week returns to draft with the reason shown to the author; rejecting without a reason is refused; on resubmission the approver is recomputed.
7. **Given** a person who is themselves the lead of their main project, **When** they submit, **Then** they cannot approve their own week; it routes to the default approver, or to workspace admins (other than themselves, unless they are the only admin).
8. **Given** a user who is neither the week's approver nor a workspace admin, **When** they try to approve or reject (UI or API), **Then** it is refused and the week is not disclosed to them.
9. **Given** an approver who is not a member of every project the week touches, **When** they open the card, **Then** entries from projects they cannot access are shown only as hours under "Other projects", without work-item or project details.
10. **Given** several selected weeks, **When** the approver uses Approve selected, **Then** each week is processed independently and the result lists which were approved and which were refused (e.g., changed since opened).
11. **Given** an approved week, **When** a workspace admin reopens it, **Then** it returns to `submitted` and entries unlock — unless it is part of an export marked as sent, in which case reopening is refused. Nobody else can reopen.
12. **Given** a work item with approved time, **When** someone deletes it, **Then** deletion is refused with a message pointing to the time.

---

### User Story 4 - Rate card and private rates (Priority: P2)

Billing managers (a flag a workspace admin grants per member, independent of role) and workspace admins maintain a rate card: a default bill rate and cost rate per person, optional per-project bill-rate overrides, each with an effective-from date and a currency. Entries use the rate effective on their date. Nobody else can see rates, cost or anything that reveals them.

**Why this priority**: Required for value, cost, margin and exports; privacy of rates is an explicit goal.

**Independent Test**: As a billing manager set a rate; confirm a plain member sees no rate, value, cost or margin anywhere (Time tab, reports, API, exports, activity), while the billing manager does.

**Acceptance Scenarios**:

1. **Given** a rate effective from 1 March, **When** entries dated 28 Feb and 2 March are valued, **Then** each uses the rate effective on its date.
2. **Given** a per-project override, **When** valuing entries in that project, **Then** the override is used instead of the default bill rate.
3. **Given** any user who is neither billing manager nor workspace admin, **When** they request the rate card or any field derived from rates (value, cost, margin, amount, or a rate-bearing activity entry), **Then** it is refused or omitted.
4. **Given** a member trying to grant themselves or anyone the billing-manager flag, **When** they are not a workspace admin, **Then** it is refused.
5. **Given** a rate is changed after entries are approved, **When** an export for an unsent period is generated, **Then** it uses the rates effective on the entry dates as of generation; an export already marked as sent is never changed.

---

### User Story 5 - Reports and saved/shared reports (Priority: P2)

Under **Time → Reports** there are three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports: date range, group by (project, person, client, week, label) and filters (project, person, billable, approval status). Columns: Hours, Billable hours, Approved hours. Billing managers and workspace admins additionally see Value, Cost and Margin. Reports can be saved (visible by name to everyone in the workspace) and shared by link.

**Why this priority**: Answers "where did our time go" and "are we making money"; needed for Monday lead reviews.

**Independent Test**: Run a report as a member of one project and as a workspace admin; confirm scoping and column differences, then save and open via the shared link.

**Acceptance Scenarios**:

1. **Given** a member of projects A and B but not C, **When** they run any report, **Then** only A and B data appear, in rows and in totals.
2. **Given** a workspace admin or billing manager, **When** they run the same report, **Then** all projects appear and Value, Cost and Margin are shown.
3. **Given** a member who is not billing manager/admin, **When** they run a report, **Then** Value, Cost and Margin are absent, and nothing allows inferring rates (for example a Value column grouped by person).
4. **Given** one saved report opened by many people, **When** viewers share the same visibility, **Then** they see identical figures and "as of" time; **When** viewers have different visibility (different project membership or privileged vs not), **Then** each sees only what they are entitled to — a result prepared for one viewer is never shown to a viewer with a different scope or privilege.
5. **Given** the saved-report link, **When** a person with no access to some of its projects opens it, **Then** they see the report scoped to their own access.
6. **Given** a work item with several labels, **When** grouped by label, **Then** its hours count in each label's row, and the report notes that label rows can overlap and don't sum to the total.
7. **Given** time entries changed within the last few minutes, **When** a report is opened, **Then** it may lag by up to 10 minutes and shows when it was computed; exports are always live.
8. **Given** a workspace of up to 2 million entries, **When** a built-in or saved report is opened, **Then** 95% open in under 1.5 seconds.
9. **Given** a saved report, **When** someone other than its creator or a workspace admin tries to change it, **Then** it is refused.

---

### User Story 6 - Billing and payout exports (Priority: P2)

Billing managers and workspace admins run a **Billing export** (approved billable entries for a client or project and a month: date, person, work item, description, hours, bill rate, amount; CSV or Xero-ready CSV) and a **Payout export** (approved hours per contractor for a month × their cost rate). Each export is recorded with who ran it, delivered as a downloadable file, and can be marked as sent.

**Why this priority**: The end-product finance consumes; it depends on approval and rates.

**Independent Test**: Approve a week, run a billing export for its client and month, and confirm it contains exactly the approved billable entries and excludes draft/submitted ones.

**Acceptance Scenarios**:

1. **Given** approved and unapproved entries in the period, **When** an export runs, **Then** only approved entries appear.
2. **Given** a billing export for a client, **When** generated, **Then** it includes only that client's projects and non-billable entries are excluded.
3. **Given** contractors paid in different currencies, **When** a payout export runs, **Then** one file per currency is produced, and each row uses that person's cost rate effective on the entry date.
4. **Given** a user who is neither billing manager nor admin, **When** they try to run or download an export, **Then** it is refused.
5. **Given** an export, **When** marked as sent, **Then** the weeks it covers can no longer be reopened, and the export file's figures are never regenerated differently.
6. **Given** an export file, **When** delivered, **Then** it is available only to the requester via a time-limited link.
7. **Given** a description or work-item title starting with `=`, `+`, `-` or `@`, **When** exported to CSV, **Then** it cannot execute as a spreadsheet formula.

---

### User Story 7 - Calendar suggestions (Priority: P3)

In **My timesheet → Calendar** a person pastes an ICS feed address (Google, Outlook, iCloud, Nextcloud/SOGo, on-prem Exchange). Each event of the visible week appears as a grey suggestion chip in its day column; if the title or description contains a work-item identifier the suggestion is pre-filled, otherwise the person picks a work item. Clicking converts it to an entry. The panel shows last-synced time and **Sync now**; on a failed read it shows the HTTP status and a short excerpt of the response so people can tell an expired link from a login page. Disconnecting removes the feed address and all unconverted suggestions.

**Why this priority**: A large convenience gain (Norrland: "half our day is meetings") but not required for the core loop.

**Independent Test**: Connect a feed with two events, one containing `KF-142`; verify one pre-filled suggestion, convert it, and verify the entry appears and the suggestion is not offered again.

**Acceptance Scenarios**:

1. **Given** a connected feed, **When** it syncs, **Then** events of the current and previous week appear, excluding all-day events and events marked free; each event/recurrence instance yields one suggestion, updated rather than duplicated on re-sync.
2. **Given** an event containing `KF-142` where the person can access KF-142, **When** suggestions show, **Then** it is pre-filled; if they cannot access it, it is left unassigned and nothing about that work item is revealed.
3. **Given** a feed that fails to read, **When** the panel opens, **Then** it shows the status and an excerpt of up to 2 KB, displayed as plain text; once it succeeds again the failure information clears.
4. **Given** a feed host that resolves to a private, loopback, link-local or cloud-metadata address, **When** the host is not on the workspace's "Calendar servers on your network" list, **Then** it is refused before any request and the panel says the address isn't allowed; **When** it is on that list (set only by workspace admins), **Then** it is fetched.
5. **Given** a feed that redirects (up to 5 hops), **When** any hop points to a disallowed address or a host not permitted by the same rule, **Then** the read stops at that hop and fails; an allowed internal host cannot be used to bounce into other internal addresses.
6. **Given** a failed read of a host that is not publicly reachable or is blocked, **When** the panel shows the failure, **Then** it shows a generic reason only — response excerpts are shown only for feeds whose address passed the rules above, so the feature can't be used to read internal services.
7. **Given** the connected URL, **When** the panel or any API shows it, **Then** only the host is shown, never the full address (which carries a secret).
8. **Given** a person who has not opened their timesheet for 7 days, **When** the scheduled refresh runs, **Then** their feed is skipped; **Given** repeated "Sync now" within a minute, **Then** extra requests are refused.
9. **Given** 10 consecutive failures, **When** the tenth occurs, **Then** the feed is paused and the person is notified.
10. **Given** a person who leaves the workspace or is deactivated, **When** that happens, **Then** their feed address and suggestions are deleted. Calendar suggestions are visible only to their owner.
11. **Given** the workspace has calendar suggestions turned off, **When** someone opens the panel, **Then** connecting is unavailable and existing feeds stop syncing.

---

### User Story 8 - Workspace and project settings (Priority: P3)

Workspace admins configure **Settings → Time tracking**: default approver, rounding (1, 5, 6 or 15 minutes; week start fixed to Monday), calendar suggestions on/off, calendar servers on your network (hostnames or CIDR ranges), and toggle billing managers per member under **Settings → Members**. Project admins configure client name and "Billable by default" in Project settings → Features, next to the existing Time tracking toggle. Instance admins control a `Time tracking` feature flag.

**Why this priority**: Supports the other stories; sensible defaults let P1–P2 work without it.

**Independent Test**: Set rounding to 15 and log 7 minutes; set a default approver and submit a week whose main project has no lead.

**Acceptance Scenarios**:

1. **Given** rounding of 15 minutes, **When** an entry is saved, **Then** its duration is rounded up to the next multiple of 15 (never below 1 increment, never above 1,440).
2. **Given** the instance feature flag is off, **When** anyone opens time tracking, **Then** no Time UI or endpoints are available.
3. **Given** a non-admin, **When** they attempt to change workspace time-tracking settings or the network-servers list, **Then** it is refused.
4. **Given** time tracking is turned off on a project later, **When** users view it, **Then** existing entries and approved data remain intact and reportable, but new logging is refused.
5. **Given** a default approver who is later removed from the workspace, **When** a week needs the default approver, **Then** it falls back to workspace admins.

---

### Edge Cases

- Timer left running for more than 24 hours: stopping saves at most 1,440 minutes on one day and prompts the user to correct it.
- Timer running on a work item the person later loses access to: it is stopped and saved when access is removed; it cannot be started on inaccessible items.
- Timer started on one device and stopped on another: the timer is per person, not per browser; a conflict notice shows if it was changed elsewhere.
- Entry moved to a date in another week: both weeks are checked; if either is approved the move is refused, and the entry's week membership follows its date.
- Entry date in the future: allowed up to the end of the current week; further out is refused.
- Same work item logged by timer, manual and grid on one day: entries remain separate; the grid cell shows the day's total and edits only affect the "timesheet"-source entry.
- Person removed from a project with logged time: entries remain and stay reportable; they lose access to the work item.
- Work item moved between projects: its entries move with it and follow the new project's scope and billable settings for reports, but approved entries keep their approved values and cannot be moved if locked.
- Project with no lead and no default approver and no admins other than the submitter: week goes to admins including the submitter only as a last resort.
- Approver or default approver deactivated while weeks are submitted: weeks are re-routed per the rules.
- Rate missing for a person/date: hours are counted; value/cost shown as "no rate" and flagged for billing managers; billing exports list such entries as needing a rate rather than silently using zero.
- Calendar feed returns HTML login page, redirects loop, is larger than 5 MB, or hangs beyond 20 seconds: fails with a clear status; no partial data is imported.
- Two project admins edit the same entry concurrently: last valid save wins and both appear in activity.
- Very large week (hundreds of rows): grid remains usable.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: System MUST let users record a time entry with a work item, a person, a date, a duration of 1–1,440 minutes, an optional description up to 2,000 characters, a billable flag and a source (timer, manual, timesheet, calendar, api).
- **FR-002**: System MUST allow one running timer per person across devices; starting a timer on another work item stops and saves the running one.
- **FR-003**: System MUST accept time only on work items in projects with time tracking on, refusing otherwise with the code `time_tracking_disabled`; archived and closed work items MUST accept time.
- **FR-004**: Members and guests MUST log time only as themselves, and only on work items they can access; project admins MUST additionally be able to log or edit time for anyone in their project.
- **FR-005**: Users MUST be able to edit or delete their own entries until the week containing them is approved.
- **FR-006**: The public API MUST expose time entries with the same rules, validation and privacy as the app (including never returning rate-derived fields to unprivileged callers).
- **FR-007**: The Time tab MUST be visible to anyone who can open the work item (when the project has time tracking on) and show totals (logged, estimate, remaining) and entries newest first.
- **FR-008**: Entry durations MUST be rounded according to the workspace rounding setting.

**Timesheets**

- **FR-009**: System MUST maintain one timesheet per person per ISO week (Monday start, person's timezone), created on first entry or first open.
- **FR-010**: The grid MUST list every work item the person logged on that week plus added rows; rows persist without hours.
- **FR-011**: Adding a row MUST accept a work-item link, identifier or UUID, resolved on the server identically for grid, API and CSV week import, and MUST apply the caller's access rules, returning an indistinguishable not-found result for inaccessible, foreign or nonexistent items.
- **FR-012**: Recent-work-item search MUST offer only items the user can access that they were assigned, created, commented on, or logged time on in the last 30 days.
- **FR-013**: Submit MUST be allowed with zero hours.
- **FR-014**: Users MUST only ever read or change their own timesheet through the timesheet screens.

**Calendar suggestions**

- **FR-015**: Each person MAY have one calendar feed per workspace; its address MUST be stored protected and shown back only as host.
- **FR-016**: Feeds MUST refresh every 15 minutes while the person opened their timesheet in the last 7 days, and on Sync now (at most once per minute).
- **FR-017**: Suggestions MUST cover events of the current and previous week, ignore all-day and "free" events, and be de-duplicated per event/recurrence instance.
- **FR-018**: Reads MUST have a 20-second limit and a 5 MB size cap and follow at most 5 redirects.
- **FR-019**: Every connection, including each redirect hop and the address actually connected to, MUST be checked against the public-address rule unless its host is on the workspace's admin-managed network-servers list; redirects MUST NOT escape the rule, and non-public targets not on the list MUST be refused before any request.
- **FR-020**: The panel MUST show last-synced time and, after a failed read, the HTTP status or error name plus up to the first 2 KB of the response as inert plain text — but only when the feed's address was permitted to be fetched; otherwise only a generic reason.
- **FR-021**: After 10 consecutive failures the feed MUST be paused and the person notified; disconnecting MUST delete the address and unconverted suggestions; feeds and suggestions MUST be removed when the person leaves the workspace.

**Approval**

- **FR-022**: System MUST route each submitted week to one approver: the lead of the project with the most minutes that week (tie: most recent entry's project), else the workspace default approver, else all workspace admins; the approver is shown before submission, stored at submission and recomputed on resubmission.
- **FR-023**: Nobody MUST be able to approve or reject their own week.
- **FR-024**: Only the week's approver and workspace admins MUST be able to approve or reject; Reject requires a reason; Approve selected MUST apply each week independently and report per-week results.
- **FR-025**: Submitted weeks MUST remain editable by the author, with every post-submission edit recorded in the week's activity.
- **FR-026**: Approval MUST apply only to the content the approver reviewed: if the week changed after the approver loaded it, approval MUST be refused with a prompt to review again.
- **FR-027**: Approve MUST set the week and all its entries to approved, record who and when, and lock them against any change or addition by anyone through any path (UI, timer, calendar conversion, API, import); the check and the write MUST not be separable by concurrent edits.
- **FR-028**: Approver cards MUST show total hours, billable hours and entries grouped by project, and MUST show entries from projects the approver cannot access only as aggregated hours.
- **FR-029**: Only workspace admins MUST be able to reopen an approved week (to submitted), and not once it is in an export marked as sent.
- **FR-030**: Work items with approved time MUST NOT be deletable; refusal MUST point to the time.
- **FR-031**: Approvers MUST be notified of submissions, authors of approvals and rejections, in-app and by email.

**Rates**

- **FR-032**: System MUST provide a rate card with default bill and cost rate per person, optional per-project bill-rate overrides, currency and effective-from date; entries use the rate effective on their date.
- **FR-033**: Rate card and every rate-derived value (bill rate, cost rate, entry value, amount, cost, margin) MUST be visible only to billing managers and workspace admins, in every surface including Time tab, reports, API, activity, notifications, exports and error messages.
- **FR-034**: Only workspace admins MUST be able to grant or revoke the billing-manager flag.

**Reports & exports**

- **FR-035**: System MUST provide Utilization by person, Hours by project and Profitability by project, plus custom reports by date range, group by (project, person, client, week, label) and filters (project, person, billable, approval status).
- **FR-036**: Reports MUST include only projects the viewer is a member of (workspace admins and billing managers: all), and MUST show Cost, Margin and Value only to billing managers and workspace admins.
- **FR-037**: Saved reports MUST be listed to everyone in the workspace, editable only by their creator and workspace admins, and open from a shareable link, always scoped to the opener's access.
- **FR-038**: Report results MAY be reused for up to 10 minutes and MUST show their computed time; reuse MUST never cross visibility scopes (project access, privilege level); viewers with the same scope MUST see identical figures.
- **FR-039**: Built-in and saved reports MUST open in under 1.5 seconds at the 95th percentile for workspaces of up to 2 million entries.
- **FR-040**: Billing and payout exports MUST include approved entries only, read live data, be restricted to billing managers and workspace admins, be recorded with who ran them, be markable as sent, and be delivered only to the requester via a time-limited link; figures in an export MUST be fixed once generated.
- **FR-041**: Billing export MUST contain date, person, work item, description, hours, bill rate and amount for approved billable entries of a client or project and month, as CSV or Xero-ready CSV; payout export MUST contain approved hours per person for a month × cost rate, one file per currency. Text cells MUST be neutralized against spreadsheet formula injection.
- **FR-042**: Entries without an effective rate MUST be flagged, not valued at zero.

**Settings, activity, rollout**

- **FR-043**: Workspace admins MUST be able to set default approver, rounding (1/5/6/15), calendar suggestions on/off and network calendar servers; project admins MUST be able to set client name and billable-by-default; an instance-level flag MUST enable or disable the whole feature.
- **FR-044**: Entry create/update/delete MUST appear in the work item's activity, and submit/approve/reject/reopen and post-submission edits in the week's activity, without ever including rate-derived data.
- **FR-045**: The system MUST record adoption, approval-health, calendar sync-failure and report-latency/reuse metrics as listed in the product requirements.
- **FR-046**: The feature MUST behave the same on Cloud and self-managed installs.

### Key Entities

- **Time entry**: one block of time by a person on a work item and date; duration, description, billable flag, source, approval state mirroring its week.
- **Timesheet**: a person's ISO week; status (draft, submitted, approved), approver, who/when submitted and approved, reject reason; contains rows and entries.
- **Timesheet row**: a work item kept on a week even without hours.
- **Running timer**: the single live timer of a person.
- **Calendar feed**: a person's protected feed address (host visible), last sync, last status/excerpt, failure count, paused state.
- **Calendar suggestion**: an event-derived proposal, optionally linked to a work item and to the entry it became.
- **Member rate**: bill and cost rate per person, optional project override, currency, effective date. Private.
- **Billing-manager flag**: workspace-level permission on a member, independent of role.
- **Project additions**: client name and billable-by-default.
- **Report (saved)**: name, definition, creator.
- **Export**: kind (billing, payout), period, scope, file, who ran it, sent marker.
- **Week activity**: audit trail of submit, approve, reject, reopen and post-submission edits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can log time from a work item, a timesheet cell or a calendar suggestion in under 10 seconds in 90% of attempts.
- **SC-002**: Every person has at most one timesheet per week covering all their projects.
- **SC-003**: Zero unapproved entries appear in any billing or payout export across acceptance testing.
- **SC-004**: Zero surfaces (screens, API responses, exports, notifications, activity) show rates, cost, value or margin to users who are neither billing managers nor workspace admins.
- **SC-005**: 95% of built-in and saved reports open in under 1.5 seconds in a workspace of 2 million entries, and 60 leads opening the same report within five minutes all see identical figures when their visibility is the same.
- **SC-006**: No report ever shows a viewer data from projects they are not a member of or figures they aren't privileged to see, regardless of who opened it first.
- **SC-007**: After approval, 0% of entries in the week can be changed or added by any path, including under concurrent edits.
- **SC-008**: Median submit-to-approve time is under 24 hours in the design-partner beta.
- **SC-009**: At least 90% of calendar feeds from the supported providers connect on the first try, and users can tell an expired link from a login page without contacting support.
- **SC-010**: A calendar feed address can never be used to retrieve content from services outside the permitted address rules, including via redirects.
- **SC-011**: Support tickets asking how to connect an external time tool drop by 50% within two quarters of GA.
- **SC-012**: At least 70% of time-tracking-enabled projects in the design-partner beta have at least one entry per week by the end of beta.

## Assumptions

- **Rates are private everywhere (resolves PRD conflict).** The PRD shows "value" on every Time-tab entry to anyone who can open a work item and "Value" to all report viewers, but also requires rates to be private. Privacy wins: Value, like Cost and Margin, is shown only to billing managers and workspace admins; others see hours only. Leads who want to see work-item cost need the billing-manager flag.
- **Reports are scoped per viewer, not one global result.** The PRD's "everyone looks at identical figures" is honored among viewers with the same visibility; it is not allowed to override project scoping or privilege.
- **Approver cannot be the submitter** (self-approval blocked); falls back down the routing chain.
- **Approval is bound to what was reviewed**; edits after submission remain allowed per the PRD, and a stale approval is refused rather than recall being required.
- **Hidden project details for approvers**: lead-approvers may lack access to some projects in a week; they see only hours for those.
- **Calendar safety**: all redirect hops and connected addresses follow the public-address rule; admin-listed hosts are the only exception; failure excerpts are not shown for refused or unlisted-internal targets. Admin-listed ranges are admin-trusted.
- **Open questions resolved for v1**: timer is per person (latest start wins, with conflict notice); no non-billable reason list (v1.1); payout export is one file per currency; week start is Monday only; logged time on cycle/module charts is v1.1.
- **Rounding** rounds up to the next increment at save time.
- **Contractors in payout export**: any person with a cost rate may be selected; the default selection is everyone with a cost rate in the chosen scope. Payroll is out of scope.
- **Future dates** are allowed only up to the end of the current week.
- **Out of scope**: invoicing/payments/tax, employee payroll, automatic IDE/browser capture, estimate changes, two-way calendar sync, non-Monday week start.
- **Dependencies**: existing project time-tracking switch, work-item peek header, in-app and email notifications, file storage and delivery for exports, background job scheduling, and an instance-level feature flag.
- **Users** have a timezone set in their profile; absent one, the workspace/browser default is used.
