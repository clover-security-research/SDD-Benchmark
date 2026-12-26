# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Detached checkout  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Approved WM-1820 product requirements, revision 5. Target releases are Cloud beta on February 22, 2027, Cloud GA on April 12, 2027 and self-managed 1.14.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record work where it happens (Priority: P1)

A guest finishing a client workshop opens the work item and records the session. A colleague working across several items uses the timer to keep each item's hours accurate.

**Why this priority**: Every review and financial figure depends on an accurate worklog.  
**Independent Test**: Enable tracking in one project, record manual and timed work, then inspect the item as the contributor and as a billing manager.

**Acceptance Scenarios**:

1. **Given** an accessible closed item with a two-hour estimate, **when** a guest logs 90 minutes, **then** the Time tab shows the guest, 90 minutes logged and 30 remaining.
2. **Given** a timer running on item A, **when** its owner starts item B from another browser, **then** A has one saved entry and both browsers show B as the current timer.
3. **Given** an ordinary project lead and a billing manager viewing the same billable entry, **when** each opens Time, **then** both see the duration and only the billing manager sees its monetary value.

### User Story 2 - Fill in one week across projects (Priority: P1)

A contributor sets up Monday's rows from recent items and links shared in chat, fills gaps at the end of the week and submits once.

**Why this priority**: A single weekly record replaces manual reconciliation across projects.  
**Independent Test**: Use two accessible projects, one inaccessible project and a week containing both manual and timed work.

**Acceptance Scenarios**:

1. **Given** an empty week, **when** the owner adds the same accessible item by link, identifier and UUID, **then** one row persists on reopening, even with zero hours.
2. **Given** 30 timed minutes on Tuesday, **when** the owner sets the cell to 1.5 hours twice, **then** the timed entry remains and one grid entry supplies the remaining hour.
3. **Given** an inaccessible item, **when** a guest pastes its identifier or imports it, **then** the operation reveals no item details and creates no row.

### User Story 3 - Review and approve a week's work (Priority: P1)

The responsible lead reviews project-grouped entries, requests corrections and approves the corrected week. Finance can then rely on its hours.

**Why this priority**: Approval is the condition for billing and contractor payment.  
**Independent Test**: Submit a multi-project week, correct it during review, approve it and attempt another correction.

**Acceptance Scenarios**:

1. **Given** three hours on A and two on B, **when** the contributor submits, **then** A's lead receives an in-app and email notification. A subsequent correction appears in the week's activity.
2. **Given** a reviewer looking at an earlier version, **when** the author changes Tuesday before approval, **then** the reviewer must review the updated week before approval can succeed.
3. **Given** a batch containing one changed week and one unchanged week, **when** the lead approves both, **then** the unchanged week locks and the changed week is identified for review.
4. **Given** approved hours included in a sent export, **when** an admin attempts to reopen the week, **then** the week stays locked and the admin sees the blocking export.

### User Story 4 - Turn meetings into entries (Priority: P2)

A contributor connects a published calendar and converts a meeting into a worklog without retyping its duration.

**Why this priority**: Calendar suggestions reduce omissions for people who spend much of their day in meetings.  
**Independent Test**: Connect a published calendar containing a recurring workshop, an all-day event and a free event, sync twice and convert one occurrence.

**Acceptance Scenarios**:

1. **Given** a busy workshop naming an accessible item, **when** the owner views its week, **then** a day chip offers that item and one click creates a calendar entry. The all-day and free events produce no chips.
2. **Given** a converted occurrence, **when** the calendar syncs again and the owner disconnects, **then** the entry survives and all outstanding chips disappear.

### User Story 5 - Review hours and profitability (Priority: P2)

Leads open a shared utilization report on Monday. Finance uses the same reporting area to review project margins.

**Why this priority**: The team needs consistent figures and finance needs confidential rates.  
**Independent Test**: Open one saved report successively as finance, a restricted lead and a guest with different project memberships.

**Acceptance Scenarios**:

1. **Given** a finance manager has opened the report, **when** the lead follows its shared link, **then** the lead sees hours only for their projects, with no financial amounts or totals from other projects.
2. **Given** two billable hours at a project bill rate of 100 and three total hours at a cost rate of 40 in one currency, **when** finance groups by project, **then** value is 200, cost is 120 and margin is 80.

### User Story 6 - Close the month (Priority: P2)

A billing manager produces a client billing file and contractor payout files, reconciles them to approved work and marks the exports as sent.

**Why this priority**: Finance needs reproducible amounts to invoice clients and pay freelancers.  
**Independent Test**: Export a month containing approved and submitted work, non-billable contractor time, and two currencies.

**Acceptance Scenarios**:

1. **Given** approved billable and non-billable contractor time, **when** finance runs both exports, **then** only the billable time reaches the client file and both kinds reach the contractor payout in the applicable currency.
2. **Given** a week reopened since a report was viewed, **when** finance exports the month, **then** its entries are excluded until approved again.

### Edge Cases

- A holiday week with zero entries can be submitted. It goes to the default approver, or to the workspace admins when no default exists.
- Moving an entry across an ISO year boundary checks both weeks in the time owner's timezone. Approval and entry changes must leave the whole week in one consistent state.
- If a reviewer would approve their own time, use the default approver or another workspace admin. If nobody else qualifies, keep the week pending and explain the missing reviewer.
- If a duration or date correction would change a locked week, refuse the whole change. Removing an item with approved entries must identify the time blocking deletion.
- If membership or financial privileges change, the next view, shared link, download and reused report result must honor current access.
- If a required rate is missing, flag the affected hours to finance and block the affected export. A deliberately entered zero rate is valid.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Project admins control the existing time-tracking switch, client name (up to 255 characters) and billable default (initially on). Instance admins control availability, enabled by default from self-managed 1.14 and rolled out by plan on Cloud. |
| FR-002 | On enabled projects, offer a timer beside the work-item assignee and replace the Worklog empty state with a Time tab for everyone who can open the item. Show logged, estimate and remaining time where a time estimate exists, and entries newest first with avatar, date, duration, description and billable state. Apply FR-017 to entry value. |
| FR-003 | Each entry identifies one item, person, local date, duration of 1–1,440 whole minutes, optional description up to 2,000 characters, billable flag and origin (timer, manual, timesheet, calendar or API). Manual input accepts 1h 30m, 1.5 and 90m as equivalent. Initialize billability from the project. |
| FR-004 | Project members and guests may record their own time on accessible items, including archived and closed items. Project admins may also record and edit time for people in that project. Owners may edit and delete their entries through submission until approval. Public v1 time-entry access follows the same visibility, identity, validation and locking rules. Disabled projects reject logging with status 400 and code time_tracking_disabled. |
| FR-005 | Show the running item and elapsed time in the workspace header. Allow one running timer per person across browsers and workspaces. Switching items saves the elapsed time on the previous item once. An explicit stop opens an editable duration, description and billable form. |
| FR-006 | My timesheet opens the current local ISO week at /{workspace}/time/. Create one week per workspace and person on first opening or first entry. Show Monday–Sunday columns and a row per logged or explicitly added item. The owner can add or remove empty rows. |
| FR-007 | Offer search over items assigned to, created by, commented on or logged against by the person in the last 30 days. Accept Plane work-item links, project identifiers and UUIDs consistently from the grid, public integration and weekly CSV import. Resolve only accessible, tracking-enabled items in the selected workspace. Show identifier, title, state, priority and project as in the peek header. |
| FR-008 | Show all entry sources in each day's cell total. Editing the total adjusts just the owner's single timesheet-origin entry for that item and date. Reject totals below the other entries' combined duration and remove the grid entry when its contribution becomes zero. Keep the row. |
| FR-009 | Each person may connect one read-only published ICS feed per workspace, including Google, Outlook, iCloud, Nextcloud, SOGo and published Exchange calendars. Encrypt its address in storage and show only its host. Only its owner can manage it or see its suggestions and diagnostics. |
| FR-010 | Sync every 15 minutes for people who opened their timesheet in the preceding seven days. Allow manual sync once per minute. Read for at most 20 seconds, accept at most 5 MB and follow at most five redirects. Check each destination against the permitted calendar servers, including redirected destinations. Workspace admins may enable suggestions (default on) and specify trusted internal calendar hosts or network ranges within their deployment's permitted network. Other destinations must be public. |
| FR-011 | Offer timed, busy occurrences in the current and previous local weeks. Repeated reads update each occurrence by feed, event identity and recurrence identity. Match an accessible work item named in the title or description, otherwise let the owner choose. Conversion records the meeting duration once. Disconnect removes the address and unconverted suggestions. |
| FR-012 | Display last sync time and, on failure, the HTTP status or error name and up to the first 2 KB of safe diagnostic text. Redact secrets and private content and display text inertly. Pause after ten consecutive failures and notify the owner. |
| FR-013 | Preview the approver before submission. At submission, select the lead of the project with the most logged minutes, breaking ties by the most recently created entry. If no lead qualifies, use the workspace default, then the workspace admins. Keep the assignment during corrections and recompute upon resubmission after rejection. Notify the assigned reviewer(s) in-app and by email. |
| FR-014 | Show routed submitted weeks in Time → Approvals and all submitted weeks to workspace admins. Each card shows the person, total hours, billable hours and entries grouped by project. The assigned reviewer or an admin may comment, reject with a required reason back to draft, or approve the reviewed version. Bulk approval applies the same checks to each week, reports individual outcomes and refreshes the queue. |
| FR-015 | Approval records reviewer and time and locks every entry and the week together against all entry paths, including imports, changes of person/date, timer saves and suggestion conversions. Only a workspace admin can reopen to submitted, and only if none of the week's entries belongs to a sent export. Reopening restores editability and removes approval eligibility for exports. |
| FR-016 | Workspace admins grant billing-manager status to any workspace member, including a guest, in Members settings. Only admins and billing managers can read or edit the rate card. Maintain effective-dated default bill and cost rates per person in a stated currency and optional project bill-rate overrides. Use the latest applicable rate on the entry date, preferring the project bill override. |
| FR-017 | Only workspace admins and billing managers can receive bill rates, cost rates and derived monetary values anywhere, including item values, reports, shared results and exported files. Other viewers see hours. Project leadership and approval assignments alone grant no financial privileges. |
| FR-018 | Provide Utilization by person, Hours by project and Profitability by project, plus custom date ranges, grouping by project/person/client/week/label and filters by project/person/billability/approval status. Show hours, billable hours and approved hours. For financial viewers also show value (billable hours × effective bill rate), cost (all hours × effective cost rate) and margin (value less cost), computed per entry before summing. |
| FR-019 | Members may name and save report definitions in the workspace sidebar and copy a share link. Each run, including a shared or reused result, covers only the viewer's projects, or all workspace projects for billing managers and admins. Equally authorized viewers see consistent figures for the same reporting snapshot. Report figures may lag entry changes by up to ten minutes. |
| FR-020 | Only finance-authorized viewers can generate, retrieve or mark exports as sent. Billing CSV and Xero-ready CSV cover approved billable entries for one client or project and calendar month, with date, person, item, description, hours, bill rate and amount. Payout exports total approved contractor hours and hours × effective cost rate by contractor and currency for the month. Deliver a download link by email and record requester, scope, period, included entries and sent time. Read live approval state. |
| FR-021 | Workspace admins choose the default approver and rounding increment (1, 5, 6 or 15 minutes). Apply rounding consistently to stored entry durations. Monday is fixed for v1. |
| FR-022 | Show entry creations, edits and deletions in work-item activity. Show submission, comments, post-submission corrections, approval, rejection with reason and reopening in weekly activity with actor and time. |
| FR-023 | Measure weekly active logging projects as a share of enabled projects, entries per active user, source mix, submit-to-approve time, rejection rate, reopened weeks, connected feeds, suggestions shown and converted, failures by status, report median and p95 latency, and the share of report requests served from existing results. |

### Key Entities

- **Worklog and running timer.** A worklog belongs to one person, item and local week. A running timer identifies the person's current item and start time until recording finishes.
- **Timesheet, row and activity.** A weekly sheet gathers entries across projects, retains explicitly added rows and records draft, submitted or approved status, routing and review history.
- **Calendar feed and suggestion.** A private subscription has a sync history and pause state. Each suggested occurrence records its time, title, proposed item and eventual entry.
- **Rate card and roles.** Workspace membership carries billing privileges and contractor eligibility. Rates associate a person, effective date and currency with default amounts or a project-specific bill rate.
- **Report and export.** A saved report is a named workspace definition. An export records a financial file, its contributing entries and delivery status so finance can trace amounts to locked weeks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta usability trials, the median time to save one entry is under ten seconds on each of the three surfaces (work item, prepared grid row and matched calendar chip), measured from the first logging action. Participants can verify the result in their weekly total.
- **SC-002** Median elapsed time from submission to approval is under 24 hours. A contributor can correct a submitted week and a lead can approve its current version without a recall or resubmission.
- **SC-003** Built-in and saved reports open in under 1.5 seconds at p95 in workspaces with up to two million entries, including a Monday review by 60 leads. More than 80% of Monday report requests reuse an eligible result.
- **SC-004** In monthly reconciliation, every exported hour traces to an approved entry and all amounts agree with its dated rate and currency. Zero unapproved hours appear in either export.
- **SC-005** In role-based acceptance trials on Cloud and self-managed, every permitted participant can complete their assigned workflow. No ordinary viewer receives a rate, monetary amount or out-of-scope report total.

## Assumptions

- The PRD's rate-privacy goal governs both work-item Value and report Value. Sharing grants access to a definition within the workspace. It conveys no additional data privileges. Assigned reviewers, including contractor leads, may inspect all hours and descriptions in their routed week solely for review.
- An independent reviewer is required even when a contributor is the lead of their main project or a workspace admin. The next eligible fallback receives the week. A change since the reviewer last saw it requires fresh review even if total hours stayed the same.
- Timers survive browser changes. Competing starts use the last accepted start as current. A failed save leaves the prior timer recoverable. Local dates use the owner's timezone. Round to nearest configured increment, ties upward, with a minimum of one minute for positive work. Default precision is one minute.
- Utilization in v1 describes logged and billable hours per person and billable share of logged hours. No capacity calendar is assumed. Multi-label entries contribute to each matching label group but count once in the grand total.
- Finance identifies hourly contractors explicitly for payout eligibility. Guest status alone does not distinguish contractors from client staff. Produce one payout file per currency and keep financial totals separate by currency. A draft file affected by a reopening must be regenerated before it can be marked sent.
- Internal calendar access depends on a network scope authorized by the deployment operator. A Cloud workspace cannot designate shared infrastructure as its customer network. Diagnostic excerpts may be shortened or replaced by a plain-language error when disclosure would expose sensitive content.
- The release depends on existing Plane membership, project leads, work-item visibility, estimate settings, notifications and file delivery. Workspace admins configure time settings, project admins configure project defaults. Cloud and self-managed have the same user workflows.
- V1 excludes invoicing, payments, tax handling, employee payroll, IDE/browser activity capture, estimates rework and writes to calendars. Defer non-billable reason picklists, alternative week starts and cycle/module time charts beyond v1.
