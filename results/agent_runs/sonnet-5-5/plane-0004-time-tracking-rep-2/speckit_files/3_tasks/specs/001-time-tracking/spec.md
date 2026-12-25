# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Time Tracking — Worklogs, Timesheets & Billable Reports (Jira epic WM-1820, doc rev 5). Time logging on work items, a weekly cross-project timesheet, calendar suggestions, submit/approve, rate card, reports and billing/payout exports."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A member or guest opens a work item in a project that has time tracking on. They start a timer (visible in the work item and in the workspace header), or add an entry by hand (`1h 30m`, `1.5`, `90m`) with a date, description and billable flag. The work item's **Time** tab shows logged / estimate / remaining and the entries, newest first.

**Why this priority**: Without logged time nothing else has value. It is the smallest slice that replaces "Worklog" empty state and is usable alone.

**Independent Test**: In a time-tracking project, start and stop a timer on one item and add a manual entry on another; both show in the Time tab with correct totals.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on, **When** a member starts the timer and stops it, **Then** a form offers an editable duration, description and Billable toggle (defaulting to the project's setting) and saving creates an entry.
2. **Given** a running timer on item A, **When** the person starts a timer on item B, **Then** A's timer is stopped and saved as an entry and B's timer runs.
3. **Given** a project with time tracking off, **When** anyone tries to log time (any entry point, including the public API), **Then** it is refused with the code `time_tracking_disabled`.
4. **Given** a closed or archived work item in a tracked project, **When** time is logged, **Then** it is accepted.
5. **Given** a guest or member, **When** they try to log or edit time as someone else, **Then** it is refused; **Given** a project admin, **Then** they can log or edit time for any member of their project.
6. **Given** a timer started on one device, **When** the person opens Plane on another browser, **Then** the same running timer is shown and can be stopped there.
7. **Given** an entry whose duration is outside 1–1,440 minutes or whose description exceeds 2,000 characters, **Then** it is rejected with a clear message.
8. **Given** a viewer who is not a billing manager or workspace admin, **When** they open the Time tab, **Then** they see hours only — no value, rate or cost of any entry.

---

### User Story 2 - Weekly timesheet (Priority: P1)

Each person has one timesheet per week (Mon–Sun, in their timezone) across all projects. Rows are work items; cells are hours. Rows come from time already logged that week, from searching recent work items (assigned, created, commented on or logged on in the last 30 days), or from pasting a work-item link, identifier (`KF-142`) or UUID. Typing in a cell creates/updates the person's single timesheet entry for that item and day; timer and manual entries appear in the same cells.

**Why this priority**: It is the weekly artefact approvals, billing and payouts are built on.

**Independent Test**: Open the current week, paste a link and an identifier, enter hours, reload; rows and hours persist, including a row with no hours.

**Acceptance Scenarios**:

1. **Given** a pasted full link, an identifier, or a UUID of an item the person can access, **When** added, **Then** the row shows identifier, title, state, priority and project, identically for all three forms.
2. **Given** a link or identifier for an item the person cannot access, in another workspace, or that does not exist, **Then** the same neutral "not found" message is returned, revealing nothing about its existence.
3. **Given** a row with no hours, **When** the week is reopened later, **Then** the row is still there.
4. **Given** a week with zero hours, **When** the person submits, **Then** submission succeeds (holidays).
5. **Given** the same week opened for the first time, **Then** the timesheet is created automatically; there is never more than one per person per week.
6. **Given** a row with hours, **When** the person tries to remove it, **Then** they are told hours exist and must choose to delete them first (no silent loss).
7. **Given** a CSV of a week (Harvest migration) with links/identifiers, **When** imported, **Then** rows resolve exactly like pasted values and unresolvable lines are reported individually.

---

### User Story 3 - Submit and approve a week (Priority: P1)

The person submits the week; it is routed to one approver, shown before submission ("Goes to: Ana Ruiz"). The week stays editable by its author until approved (no recall). The approver sees a queue of cards (person, total and billable hours, entries grouped by project), can comment, reject with a reason (back to draft) or approve, singly or in bulk. Approved weeks and their entries are locked; only a workspace admin can reopen one (back to submitted) and only if it is not in an export marked as sent.

**Why this priority**: Approval makes time trustworthy; exports depend on it.

**Independent Test**: Submit a week with entries in two projects; the lead of the larger project sees it, approves it, and all entries become uneditable.

**Acceptance Scenarios**:

1. **Given** entries in several projects, **When** submitted, **Then** the approver is the lead of the project with most minutes that week (ties: project of the most recent entry), stored at submission and recomputed on re-submission after rejection.
2. **Given** that project has no lead, or the lead is the submitter themselves, **Then** the workspace default approver is used; if none, or it is also the submitter, every other workspace admin sees the week. Nobody can approve their own week unless they are the only workspace admin able to (see Assumptions).
3. **Given** a week with no entries, **Then** routing uses the default approver / admins.
4. **Given** a submitted week, **When** the author edits entries, **Then** edits are allowed and recorded in the week's activity; **When** the author changed the week after the approver loaded it, **Then** approving is refused with a "week changed, review again" notice so approvers never approve content they have not seen.
5. **Given** a rejection, **Then** a reason is mandatory, the week returns to draft and the author is notified.
6. **Given** "Approve selected" over several weeks, **Then** each is approved independently and the result lists any that failed and why.
7. **Given** an approved week, **When** anyone (including project admins and the author) edits or deletes an entry — including concurrently with the approval — **Then** it is refused; the lock cannot be bypassed by a write racing the approval.
8. **Given** an approved week, **When** a non-admin tries to reopen, or an admin tries while it is in a sent export, **Then** it is refused with the reason.
9. **Given** a submitted week, **Then** the approver is notified in-app and by email; neither contains rates or values.
10. **Given** a week that includes projects the approver is not a member of, **Then** the approver sees only hour totals for those entries, not their work item or project details.

---

### User Story 4 - Rates, reports and exports (Priority: P2)

Billing managers and workspace admins maintain a rate card (default bill and cost rate per person, optional per-project bill-rate overrides, with effective-from dates). Everyone in the workspace can open reports (3 built-ins plus custom by date range, grouping by project/person/client/week/label, and filters); reports can be saved and shared by link. Billing managers and admins also see value, cost and margin, and can run a **Billing export** (approved billable entries for a client/project and month; CSV or Xero-ready CSV) and a **Payout export** (approved hours per contractor for a month × cost rate), and mark an export as sent.

**Why this priority**: Turns approved time into money, but depends on P1 stories.

**Independent Test**: With approved entries and rates set, run a billing export for a month and verify every row and amount; confirm a regular member sees hours only.

**Acceptance Scenarios**:

1. **Given** a member who is not billing manager/admin, **Then** the rate card, every bill/cost rate, value, cost and margin — in reports, the Time tab, exports, notifications, activity and the public API — are never shown, including derived figures from which a rate could be calculated (value or cost per person, profitability reports).
2. **Given** a member of projects A and B only, **Then** reports include only A and B; admins and billing managers see all projects; a guest sees only their own entries.
3. **Given** a rate change with an effective-from date, **Then** entries dated on/after it use the new rate and earlier entries keep the old one; once a week is approved, the rates used for its entries are fixed and later rate-card edits never change approved amounts or exports already generated.
4. **Given** approved entries and open/submitted entries, **Then** both exports contain approved entries only, read from live data.
5. **Given** an entry with no applicable rate, **Then** the export is not generated and lists the entries missing a rate.
6. **Given** a payout export covering several currencies, **Then** one file per currency is produced.
7. **Given** an export marked as sent, **Then** its weeks can't be reopened and the export records who ran it and when it was sent.
8. **Given** a saved report opened by many people with the same visibility within ten minutes, **Then** they see identical figures; people with different visibility (project scope or rate privilege) never see each other's figures, and a revoked member does not keep access through a cached result.
9. **Given** report opens, **Then** reports are at most ten minutes stale; exports are always current.

---

### User Story 5 - Calendar suggestions (Priority: P3)

A person connects one calendar feed address (Google secret iCal, Outlook, iCloud, Nextcloud/SOGo, on-prem Exchange). Events of the current and previous week appear as grey suggestions in their timesheet; an identifier (`KF-142`) in the title/description pre-fills the work item; one click turns a suggestion into an entry. The panel shows last sync, a **Sync now** button (at most once a minute), and, on failure, the status and the start of the response so people can diagnose it.

**Why this priority**: Accelerates timesheet filling; not needed for billing.

**Independent Test**: Connect a feed with a meeting titled with an identifier; the suggestion appears pre-filled and converts into an entry.

**Acceptance Scenarios**:

1. **Given** a feed address, **Then** only its host is ever shown back; the full address is stored protected and never displayed or logged.
2. **Given** all-day or "free" events, **Then** no suggestion is created; recurring events produce one suggestion per occurrence and re-syncing never duplicates.
3. **Given** a feed on a private/internal address, **When** its host is not on the workspace's "calendar servers on your network" list (set by workspace admins only), **Then** it is refused; if listed, it is fetched. The same rule applies to every redirect hop (up to 5), so a public feed cannot redirect Plane into a private network, and listed hosts cannot be used to reach unlisted ones.
4. **Given** a failed read, **Then** the panel shows the status and up to the first 2 KB of the response — but only when the response came from a destination that passed the checks above; for refused destinations only a generic reason is shown, never content or resolved addresses.
5. **Given** 10 consecutive failures, **Then** the feed pauses and the person is notified; disconnecting deletes the address and all unconverted suggestions.
6. **Given** the workspace has calendar suggestions switched off, **Then** no feed is read and the panel is unavailable.
7. **Given** suggestions contain meeting titles, **Then** they are visible to their owner only.

---

### User Story 6 - Workspace and project configuration (Priority: P2)

Workspace admins set the default approver, rounding (1, 5, 6 or 15 minutes), calendar on/off and the network calendar servers list, and grant the billing-manager flag per member. Project admins set the existing time tracking toggle, client name and billable-by-default. Instance admins have a Time tracking feature flag.

**Independent Test**: Change each setting as the proper role and observe effects; confirm others cannot change them.

**Acceptance Scenarios**:

1. **Given** the instance flag is off, **Then** no time tracking UI or endpoints are available.
2. **Given** rounding of 15 minutes, **Then** new entries are rounded to the nearest 15 (never to zero) on save.
3. **Given** non-admins, **Then** they cannot change workspace settings or grant billing manager.

### Edge Cases

- Timer left running for days: it is capped at 24h per entry when stopped, and the person is asked to adjust.
- Midnight crossing and timezone changes: an entry belongs to the date the person chooses/the timer started; week membership uses the timezone in effect when the entry date is set.
- Time tracking turned off on a project later: existing entries and approvals remain; new logging is refused.
- Work item or project deletion with approved time is refused with a message pointing to the time; with unapproved time the entries are deleted with it.
- A member removed from a project/workspace: their entries remain; timesheet remains approvable.
- A project lead who is a guest/contractor can approve and sees only what the visibility rule above allows.
- A rate card edit with retroactive effective-from date affects only non-approved entries.
- Two people approving or editing the same week simultaneously: exactly one outcome wins and the other is told.
- Billing-manager flag held by a guest: grants access to workspace-wide time data and rates; admins are warned when granting.
- Sum of an individual's entries exceeding 24h in one day: allowed but flagged.

## Requirements *(mandatory)*

### Functional Requirements

**Worklogs**

- **FR-001**: An entry MUST have a work item, person, date, duration 1–1,440 minutes, optional description ≤ 2,000 characters, billable flag, and a source (timer, manual, timesheet, calendar, API).
- **FR-002**: The system MUST allow one running timer per person; starting another stops and saves the first. The timer MUST be shared across the person's devices.
- **FR-003**: Time MUST be loggable only on work items of projects with time tracking on (otherwise refused with code `time_tracking_disabled`), including archived and closed items.
- **FR-004**: Members and guests MUST log only as themselves; project admins MAY log or edit for any member of their project.
- **FR-005**: Authors MUST be able to edit/delete their own entries until their week is approved.
- **FR-006**: The public API MUST expose time entries under the same rules (including privacy of rates and locking).
- **FR-007**: The Time tab MUST show logged, estimate (when used) and remaining, and entries newest first. Anyone who can open the work item sees the tab but only entries they are allowed to see: members see all entries of the item; guests see only their own. Value per entry is shown only to billing managers and workspace admins.

**Timesheets**

- **FR-008**: There MUST be exactly one timesheet per person per ISO week (Monday start, person's timezone), created on first entry or first open.
- **FR-009**: Rows MUST be addable from search, link, identifier or UUID, resolved server-side identically for the grid, API and CSV import, with access checks and non-revealing errors.
- **FR-010**: Rows MUST persist with no hours; removing a row that has hours MUST require deleting the hours first.
- **FR-011**: Submit MUST be allowed with zero hours.
- **FR-012**: Each cell MUST map to the person's single timesheet entry for item and day; edits MUST be possible while submitted.

**Calendar**

- **FR-013**: One feed per person per workspace; address stored protected, only host shown.
- **FR-014**: Feeds MUST be read every 15 minutes while the person opened the timesheet in the last 7 days, and on Sync now (max once per minute); fetch limits: 20 s, 5 MB, 5 redirects.
- **FR-015**: Suggestions MUST cover the current and previous week, exclude all-day and "free" events, be de-duplicated per event and occurrence, and pre-fill an item when an identifier appears in title/description (subject to the person's access).
- **FR-016**: Every fetch destination, including each redirect hop and each resolved address, MUST be checked against the public-address rule unless the host is on the admin-managed network list.
- **FR-017**: The panel MUST show last sync and, on failure, status and ≤ 2 KB of response as constrained in User Story 5. Failures count; at 10 the feed pauses and the owner is notified.

**Approval**

- **FR-018**: Approver routing MUST follow User Story 3 (largest-minutes project's lead → default approver → admins), exclude the submitter, be shown before submission, and be recomputed on resubmission.
- **FR-019**: Approve/Reject MUST be available only to the week's approver and workspace admins; approve requires status submitted and that the week is unchanged since the approver loaded it; reject requires a reason.
- **FR-020**: Approval MUST atomically mark the week and all its entries approved, record who/when, and freeze rates used.
- **FR-021**: Approved entries MUST NOT be editable or deletable by anyone; reopen by workspace admins only, blocked when in a sent export.
- **FR-022**: The approvals queue MUST refresh after each action batch.
- **FR-023**: Submit, approve, reject, reopen and every post-submission edit MUST be recorded in the week's activity; entry create/update/delete in the work item's activity. Activity and notifications MUST NOT contain rates or values.

**Rates**

- **FR-024**: A rate card MUST hold default bill and cost rate per person with currency, optional per-project bill-rate overrides, and effective-from dates; entries use the rate effective on their date.
- **FR-025**: The rate card, and any figure from which a rate can be derived, MUST be visible only to billing managers and workspace admins.

**Reports & exports**

- **FR-026**: Reports MUST offer Utilization by person, Hours by project, Profitability by project (privileged viewers only) and custom reports (date range, group by project/person/client/week/label, filters on project/person/billable/approval status).
- **FR-027**: Columns: Hours, Billable hours, Approved hours for everyone; Value, Cost, Margin only for billing managers and workspace admins.
- **FR-028**: Reports MUST be scoped to the viewer's projects (all for admins/billing managers; own entries for guests).
- **FR-029**: Reports can be saved (visible to all workspace members, each seeing only what their own scope allows) and shared by link.
- **FR-030**: Built-in and saved reports MUST open in ≤ 1.5 s for 95% of opens at up to 2 million entries; figures MAY be up to 10 minutes stale and MUST be identical for viewers with identical visibility; cached results MUST never cross visibility boundaries.
- **FR-031**: Billing export (client or project, month; CSV or Xero-ready CSV) and Payout export (month, per contractor, per currency) MUST include only approved entries, read live data, and be blocked when rates are missing.
- **FR-032**: Exports MUST be delivered as a downloadable file link, restricted to billing managers/admins, record who ran them, and support "mark as sent".
- **FR-033**: Project settings MUST include client name and billable-by-default; workspace settings as in User Story 6.

### Key Entities

- **Time entry**: one person's minutes on a work item and date; billable flag, source, approval state mirrored from its week.
- **Timesheet**: one person's week; status draft/submitted/approved; approver, approval stamps, rejection reason.
- **Timesheet row**: a work item kept on a week even without hours.
- **Running timer**: the person's single active timer.
- **Calendar feed / suggestion**: the person's feed (protected address, status, failure count, paused) and the events derived from it.
- **Rate**: bill/cost rate per person (optionally per project) with currency and effective date; frozen onto entries at approval.
- **Billing-manager flag**: workspace-member attribute granting rate, cost and export access.
- **Saved report / Export**: named report definition; generated billing/payout file with period, scope, creator and sent date.
- **Week activity**: the audit trail of a timesheet.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of users can log time (timer, grid cell or calendar suggestion) in under 10 seconds from where they are.
- **SC-002**: 95% of built-in and saved report opens complete in under 1.5 seconds on workspaces with up to 2 million entries, including 60 people opening the same report within a few minutes.
- **SC-003**: Zero cases in testing where a non-privileged viewer can see or compute any person's bill or cost rate from any screen, notification, export, activity entry or API response.
- **SC-004**: 100% of billing and payout export rows come from approved entries; zero approved entries change after approval except by admin reopen.
- **SC-005**: Median submit-to-approve time is under 24 hours in design-partner workspaces.
- **SC-006**: At least 70% of calendar sync failures are diagnosed by users from the panel without a support ticket.
- **SC-007**: Manual month-end reconciliation with outside tools falls (reported by 38% of surveyed admins today) to under 10% of adopting workspaces; time-tracking support tickets fall by 50% within two quarters of GA.
- **SC-008**: The feature behaves identically on Cloud and self-managed releases.

## Assumptions

- Week start is fixed to Monday in v1; Sunday weeks are out of scope.
- Logged time on cycle/module charts is out of scope for v1.
- A "non-billable reason" list is out of v1.
- Payout export: one file per currency; "contractor" means a person with a cost rate included in the export scope chosen by the billing manager.
- Timer conflicts across devices: the latest start wins, and the earlier timer is saved.
- Goal 4 (rate privacy) overrides the PRD's value-per-entry in the Time tab and the Value column in reports for non-privileged viewers; project leads see hours only. Giving leads cost visibility for their projects is a possible later change.
- Rounding rounds to the nearest increment, minimum one increment.
- If the only eligible approver is the submitter (e.g. sole workspace admin), self-approval is permitted and flagged in the week's activity.
- Billing-manager flag is allowed for any role including guests, as specified; granting it shows a warning.
- Guests see only their own time entries and report rows; approvers see non-member project entries as totals only.
- Rates are snapshotted onto entries at approval; before approval they are resolved live.
- Invoicing, payroll, automatic capture, estimate changes and two-way calendar sync are out of scope.
- Rollout: instance flag on by default from 1.14; Cloud per plan.
