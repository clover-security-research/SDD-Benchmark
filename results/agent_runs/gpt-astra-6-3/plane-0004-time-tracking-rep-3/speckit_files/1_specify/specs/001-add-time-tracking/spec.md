# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Detached checkout (feature directory `001-add-time-tracking`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD WM-1820, revision 5, 2026-12-04. Teams need to record work once, review a whole week and reconcile approved hours with client bills and contractor payouts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record work where it happens (Priority: P1)

A project administrator enables tracking. A guest records a workshop and a member times follow-up work.

**Why this priority**: Every downstream total depends on accurate worklogs.

**Independent Test**: Use an enabled project with a two-hour estimate and a disabled project.

**Acceptance Scenarios**:

1. **Given** an accessible closed item, **When** the guest logs 1h 30m, **Then** the Time tab shows 90 minutes logged and 30 remaining without monetary amounts.
2. **Given** a running timer, **When** its owner starts another on a second device, **Then** the first interval is saved once and both devices show the second timer.
3. **Given** disabled tracking, **When** a desktop integration attempts to log time, **Then** it receives the disabled reason and no entry is created.

### User Story 2 - Complete one weekly timesheet (Priority: P1)

A contributor assembles a week across projects and submits corrections without recall.

**Why this priority**: A single weekly record replaces manual reconciliation.

**Independent Test**: Open a fresh week with two accessible projects and a third restricted project.

**Acceptance Scenarios**:

1. **Given** a pasted link and a recent item, **When** the owner adds both and reloads, **Then** both rows persist even if empty. A restricted identifier reveals no item details.
2. **Given** 30 timed minutes, **When** the owner enters a total of 90 minutes twice, **Then** the cell holds 30 timed and 60 grid minutes.
3. **Given** a holiday week, **When** the owner submits zero hours, **Then** the displayed fallback reviewer receives the submission.

### User Story 3 - Review and lock a week (Priority: P1)

A lead reviews project groups, requests changes and approves several corrected weeks together.

**Why this priority**: Finance must be able to rely on the exact hours reviewed.

**Independent Test**: Prepare two submissions and edit one during review.

**Acceptance Scenarios**:

1. **Given** a submitted week, **When** its owner corrects a date after a comment, **Then** activity shows the change and the old review requires refresh before approval.
2. **Given** a batch containing one stale week, **When** approved, **Then** only the unchanged eligible week locks and each outcome is shown.
3. **Given** a rejection with a reason, **When** the author changes the dominant project and resubmits, **Then** the new lead receives the week.
4. **Given** approved hours, **When** an administrator reopens before sending, **Then** the week returns to submitted. After sending, reopening is refused.

### User Story 4 - Reconcile monthly bills and payouts (Priority: P1)

Finance maintains rates and reconciles contractor and client files against approved work.

**Why this priority**: Incorrect inclusions directly affect money owed.

**Independent Test**: Use approved and submitted entries spanning a rate change, two currencies and a non-billable meeting.

**Acceptance Scenarios**:

1. **Given** a project override of 120 per hour and contractor cost of 60, **When** one approved billable hour and half an approved non-billable hour are exported, **Then** billing totals 120 and payout totals 90. Submitted hours contribute nothing.
2. **Given** two payout currencies, **When** files are generated, **Then** each currency has its own file and totals.
3. **Given** revoked billing privileges, **When** a former manager opens an earlier download, **Then** access is refused.

### User Story 5 - Review utilization and profitability (Priority: P2)

Leads share a Monday report while finance reviews margin.

**Why this priority**: Shared figures support staffing and pricing decisions.

**Independent Test**: Open the same saved report as finance, a single-project lead and a guest.

**Acceptance Scenarios**:

1. **Given** finance opened the report first, **When** the lead follows its link, **Then** only their projects and hours appear, including in totals and filter choices.
2. **Given** equivalent access, **When** two viewers open the same saved definition during its freshness window, **Then** their figures agree.
3. **Given** lost membership, **When** the guest reopens the link, **Then** the former project's figures are absent immediately.

### User Story 6 - Turn meetings into entries (Priority: P2)

A contributor connects a published calendar and converts meetings without retyping durations.

**Why this priority**: Meeting-heavy teams can complete weeks with less effort.

**Independent Test**: Connect a calendar with recurring busy meetings, free events and an all-day event.

**Acceptance Scenarios**:

1. **Given** a busy occurrence mentioning an accessible item, **When** selected twice across syncs, **Then** only one entry exists. Free and all-day events produce no chips.
2. **Given** an unmatched meeting, **When** the owner selects an eligible item and disconnects after conversion, **Then** the entry remains and unused suggestions disappear.
3. **Given** ten consecutive failures, **When** the panel opens, **Then** it shows paused status and safe diagnostics, and the owner has been notified.

### Edge Cases

- Across midnight, daylight-saving changes and ISO year boundaries, use elapsed time split at the owner's local midnight. Reject a split or date move in full if any affected week is locked.
- A simultaneous approval and write must leave either a reviewed locked version or an editable changed submission requiring fresh review. Never leave an open entry in an approved week.
- If switching timers cannot save the old interval, retain it for correction and do not start the replacement. Repeated stops cannot duplicate time.
- If an approval assignment lapses, withdraw access and notify workspace administrators. A changed or reopened week invalidates pending unsent files containing it.
- If sync fails, preserve previous suggestions with a stale indicator. A later successful sync removes obsolete unconverted occurrences without altering logged time.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and worklogs

- **FR-001** Instance administrators control availability by Cloud plan or self-managed instance (on by default from 1.14). Project admins use the existing Time tracking switch, optional client name up to 255 characters and Billable by default (initially on). Disabling preserves history and blocks new logging with reason `time_tracking_disabled`.
- **FR-002** Active project members including guests may log their own time on accessible enabled items, including archived and closed items. Only project admins may also create or edit for another current project member. Owners alone may delete their entries. Apply these rules and locks equally to all entry paths including public desktop integrations.
- **FR-003** Require item, person, date, 1–1,440 whole minutes, billable choice defaulted from project and source (timer, manual, timesheet, calendar or api). Accept optional descriptions through 2,000 characters. Interpret 1h 30m, 1.5 and 90m identically. Workspace admins select rounding of 1, 5, 6 or 15 minutes.
- **FR-004** Place a timer beside the assignee and show active item and elapsed time in the workspace header. Maintain one timer per person across devices and workspaces. Switching saves the first interval automatically. Explicit stop offers editable duration, description and billable choice before saving.
- **FR-005** Replace the Worklog placeholder with a Time tab for everyone who can open the enabled item. Offer manual logging by date and duration. Show logged time, applicable time estimate and remaining time floored at zero, then newest entries first with avatar, date, duration, description, billable status and authorized billable value.

#### Weekly grid

- **FR-006** Workspace Time opens My timesheet for the current week with week navigation. Create one sheet per workspace, person and local ISO Monday–Sunday week on first open or entry. Show daily hours by item across all projects, retaining ordered added rows until removed. Removing a row cannot delete time or hide logged items.
- **FR-007** Search items assigned to, created by, commented on or logged against by the owner within 30 days. Resolve Plane links, project identifiers and UUIDs consistently across grid, integrations and weekly CSV import. Show identifier, title, state, priority and project only for accessible in-workspace items. Reject inaccessible or unknown references identically, including calendar matches.
- **FR-008** Only owners manage their grid. Sum all sources in each cell. Editing the total adjusts one timesheet entry per item and day, preserving other sources. Remove that entry at zero contribution and reject totals below other contributions. Import rows by item, date and total hours using identical validation, reporting invalid lines before applying the week.

#### Calendar

- **FR-009** Workspace admins can disable suggestions (default enabled), stopping reads and conversions. Each owner may connect one read-only published ICS feed per workspace. Protect the address with encryption, display only its host and remove the address and unused suggestions on disconnect.
- **FR-010** Support Google, Outlook, iCloud, Nextcloud, SOGo and Exchange published feeds. Allow public calendar destinations and explicitly authorized customer calendar servers by hostname or network range. Enforce destination eligibility through every redirect, up to five, with a 20-second and 5 MB read limit. Workspace settings cannot grant access to provider infrastructure or unrelated private networks.
- **FR-011** Sync every 15 minutes for owners who opened a sheet within seven days. Permit Sync now once per minute. Show last successful sync, latest failure status or error name and up to the first 2 KB of safe plain-text diagnostics to the owner only. Suppress secrets and unrelated content. Pause after ten consecutive failures, notify the owner and allow manual recovery.
- **FR-012** Show grey day chips for current and previous week busy timed occurrences, excluding free, cancelled and all-day events. Match title or description to a single eligible identifier, otherwise require selection. Convert once per feed, event and recurrence using meeting duration and project defaults. Keep suggestions private and exclude them from totals until converted.

#### Review

- **FR-013** Preview the recipient before submission. On submission route to the lead of the project with most minutes, breaking ties by latest created entry among tied projects. Use the workspace admin's configured default member if no eligible lead or no hours, then all workspace admins if no eligible default. Notify recipients in-app and by email.
- **FR-014** Permit owner submission from draft including zero hours. Keep submitted time editable under normal permissions and record corrections without recall. Retain routing until rejection and resubmission. Show the assigned reviewer their submitted queue and admins all submissions, with person, total and billable hours, project groups, entries and comments.
- **FR-015** Only the assigned reviewer or a workspace admin may approve or reject a current submitted version. Require a rejection reason visible to the author and return to draft. Approve selected evaluates each week independently, reports each result and refreshes the queue.
- **FR-016** Approval locks the week and all entries together and records reviewer and time. Enforce locks on every write including imports, moves, timer saves and indirect deletion. Refuse deletion of items containing approved time and point to the time. Only workspace admins may reopen to submitted and unlock entries, provided no sent export includes any part of the week.

#### Finance and reporting

- **FR-017** Workspace admins alone grant or revoke billing manager status in Members for any workspace role, initially off. Only these managers and workspace admins may view or edit Billing rates, access monetary figures or run, download and mark exports sent. Enforce current rights in every view, integration, activity, notification and shared result.
- **FR-018** Maintain per-person default hourly bill and cost rates with currency and effective date. Use the latest applicable rate on the entry date, preferring a person's applicable project bill override. Flag missing rates as incomplete and block affected exports without silently treating them as zero.
- **FR-019** Offer Utilization by person, Hours by project and Profitability by project plus custom inclusive date ranges, grouping by project, person, client, week or label and filtering by project, person, billability and approval state. Show total, billable and approved hours. Finance also sees value (billable hours × bill rate), cost (all hours × cost rate) and margin (value less cost), summed from entries per currency.
- **FR-020** Workspace members may run, name, save and share report links. List saved names workspace-wide. Limit ordinary viewers to current member projects and finance to all workspace projects. Recheck access on every open. Reuse figures for up to ten minutes only for equivalent definitions and access. Changed definitions take effect immediately.
- **FR-021** Generate monthly files from live approved entries by work date. Billing CSV and Xero-ready CSV select client or project and include only billable entries with date, person, item, description, hours, bill rate and amount. Payout CSV totals all approved contractor hours and date-specific costs per contractor and currency, excluding employees.
- **FR-022** Record initiator, scope, period, included entries, file and sent time. Email a protected download link when ready. Revalidate eligibility before delivery and marking sent. Require regeneration if included time or applicable rates changed. Preserve sent figures.

#### Accountability

- **FR-023** Show creation, changes and deletion with actor and time in item activity and affected week history. Record submissions, comments, decisions, reasons and reopening in week activity.
- **FR-024** Track weekly enabled-project adoption, entries per active user and source mix, median submission-to-approval time, rejection rate, reopens, connected feeds, suggestions shown and converted, failures by status, report median and 95th percentile opening times and Monday result reuse (target above 80%). Exclude private feed content and rates from these measures.

### Key Entities *(include if feature involves data)*

- **Project and workspace membership** determine tracking availability, lead, client, defaults, reviewer fallback and finance privileges.
- **Running timer and time entry** represent an active interval and recorded minutes respectively. Each entry belongs to one item, worker and weekly sheet.
- **Timesheet, row and activity** hold weekly state, ordered items, reviewer, decision history and changes.
- **Calendar feed and suggestion** associate private sync status and meeting occurrences with their owner and any converted time.
- **Rate card** associates dated currency amounts with people and optional project overrides.
- **Saved report and export** distinguish a reusable query from a dated financial file with traceable approved source entries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta usability trials, at least 90% of contributors record time unaided in under ten seconds on each of an open item, a prepared grid cell and a matched suggestion.
- **SC-002** Median submission-to-approval time is under 24 hours. A lead can review and action 15 eligible weeks in one batch without losing individual results.
- **SC-003** Built-in and saved reports open in under 1.5 seconds at the 95th percentile for up to two million entries, including 60 leads opening the same Monday report within five minutes.
- **SC-004** Every tested billing and payout file reconciles to eligible approved minutes and dated rates to the currency's smallest unit. No unapproved time, employee payout or cross-currency sum appears.
- **SC-005** Across the role and access-change scenarios, zero unauthorized monetary figures, restricted report rows or private calendar details are disclosed.
- **SC-006** At least 90% of beta participants on each deployment type can submit a mixed-source week unaided and correctly identify the reviewer and whether the week is locked.

## Assumptions

- The rate privacy goal governs conflicting Value examples. Ordinary leads and guests see hours only. Sharing preserves the definition and yields identical numbers for equivalent access. A routed lead may inspect that week's project groups solely for review, without broader project access.
- Contractor leads may review others. Skip the author as reviewer at every level, including admin actions. If no independent admin exists, keep the submission pending and flag the need for another reviewer. Corrections require fresh review, with routing retained as specified.
- Timers survive browser changes. Starting the same timer resumes its display. Stale controls refresh without overwriting newer state. Round positive durations to the nearest increment, ties upward, minimum one increment, default one minute. Reject out-of-range manual input before rounding. Grid totals include other sources. Weekly imports apply together, rejecting duplicate cells.
- Finance explicitly identifies hourly contractors on the rate card, independently of guest status. Produce separate files by currency without conversion. Round each monetary line half up to currency precision. Utilization means billable share of logged hours, undefined at zero hours. Multi-label entries count in each applicable group but once in grand totals. Unassigned clients and labels have separate unassigned groups.
- Calendar network exceptions depend on operator-authorized customer connectivity. Unverified private destinations remain unavailable. Safe diagnostics take precedence over raw excerpts. A successful manual sync resumes a paused feed.
- Monday is fixed. Defer non-billable reason lists and cycle/module charts beyond v1. Exclude invoicing, payments, taxes, employee payroll, passive activity capture, estimate changes and calendar writes.
- Delivery depends on existing memberships, project leads, item visibility, time zones, notifications and published calendars. Target internal dogfood January 25, Cloud partner beta and self-managed release candidate February 22, and Cloud GA and self-managed 1.14 April 12, 2027. Both deployments share acceptance criteria. Trial thresholds and the five-minute Monday test window are proposed validation defaults.
