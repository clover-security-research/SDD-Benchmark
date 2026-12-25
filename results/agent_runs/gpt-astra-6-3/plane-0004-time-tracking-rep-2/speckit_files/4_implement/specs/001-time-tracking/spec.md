# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Detached checkout, feature directory `001-time-tracking`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved WM-1820 PRD revision 5, 2026-12-04

Teams can record work against Plane items, review a single week across projects and reconcile client billing and contractor payouts against approved hours. Cloud beta targets February 22, 2027, with Cloud GA and self-managed 1.14 targeted for April 12, 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record work as it happens (Priority: P1)

A guest records workshop time and a member tracks follow-up work without leaving the item.

**Why this priority**: Every downstream total depends on accurate entries.

**Independent Test**: Enable tracking for one project and compare manual and timed work with its estimate.

**Acceptance Scenarios**:

1. **Given** a closed item estimated at two hours, **when** a guest logs 90m, **then** the item shows 90 minutes logged and 30 remaining without exposing prices.
2. **Given** a timer started on a laptop, **when** the member starts another on a phone, **then** the first interval appears exactly once and both devices show the second timer.
3. **Given** another member's open entry, **when** a guest and then a project admin attempt to correct it, **then** only the admin succeeds and the history identifies the editor.

### User Story 2 - Complete a week across projects (Priority: P1)

A contributor prepares rows on Monday and fills gaps on Friday.

**Why this priority**: A single weekly record replaces manual reconciliation.

**Independent Test**: Open an empty week, paste two accessible items and revisit after entering hours.

**Acceptance Scenarios**:

1. **Given** a row added by link, **when** the same item is added by identifier and UUID, **then** one complete row persists even without hours.
2. **Given** 30 timed minutes, **when** the author sets the cell total to 90 then 75 minutes, **then** the timer entry remains intact and one grid entry holds 45 minutes.
3. **Given** a private item outside the user's projects, **when** its reference appears in a weekly import, **then** no row or identifying details are returned for it.

### User Story 3 - Review and lock a week (Priority: P1)

A lead reviews a submitted week while its author can still make corrections.

**Why this priority**: Approval determines which work finance can use.

**Independent Test**: Submit a week split 6 and 4 hours across projects with different leads and exercise both decisions.

**Acceptance Scenarios**:

1. **Given** the six-hour project's lead received the week, **when** the author moves three hours to the other project, **then** the original reviewer sees the change in activity and must review the updated week before approving.
2. **Given** rejection with a reason, **when** the author resubmits that split, **then** the second lead receives the week.
3. **Given** a batch containing a changed week and an unchanged week, **when** approved together, **then** only the unchanged eligible week locks and each result is shown.

### User Story 4 - Turn meetings into entries (Priority: P2)

A contributor reviews calendar suggestions without copying meeting details by hand.

**Why this priority**: Meetings account for much of the partners' missing time.

**Independent Test**: Connect a published calendar containing a recurring workshop, a free event and an all-day event.

**Acceptance Scenarios**:

1. **Given** an accessible item code in the workshop title, **when** the owner selects its chip and syncs again, **then** that occurrence produces one entry and the excluded events produce no chips.
2. **Given** an unreadable feed, **when** the owner reviews diagnostics and disconnects, **then** the owner can distinguish a login page from an expired link and only converted work remains.

### User Story 5 - Review hours and profitability (Priority: P2)

Leads share a utilization report while finance checks project margins.

**Why this priority**: Teams need consistent totals within each viewer's permissions.

**Independent Test**: Open one saved report as finance and as two leads with different memberships.

**Acceptance Scenarios**:

1. **Given** finance opened the report first, **when** a lead follows its link, **then** every subtotal reflects only that lead's projects and no monetary figures appear.
2. **Given** two billable hours at 100 per hour and three total hours costing 40 each, **when** finance reviews profitability, **then** value is 200, cost 120 and margin 80 in the same currency.

### User Story 6 - Close the month (Priority: P1)

Finance prepares billing and contractor files and protects sent totals.

**Why this priority**: Payments require traceable, approved hours.

**Independent Test**: Export a month with approved and submitted contractor time, including non-billable work.

**Acceptance Scenarios**:

1. **Given** two approved billable hours, one approved non-billable hour and four submitted hours, **when** finance exports, **then** billing includes two hours and payout includes three.
2. **Given** an approved week in an unsent file, **when** an admin reopens it, **then** the file cannot be sent. **Given** a sent file, **when** reopening is attempted, **then** the entire included week stays locked.

### Edge Cases

- A Sunday night interval crossing Monday splits at local midnight using actual elapsed minutes, including daylight-saving changes. A locked segment prevents a partial save and leaves the interval available for correction.
- An empty holiday week routes to the default approver or admins. A tie uses the most recently created entry among tied projects.
- If approval and an edit coincide, either the reviewer sees the change before approval or the edit fails. Moving an entry requires both weeks to be editable.
- A removed reviewer loses access immediately. Workspace admins retain the queue. A removed project member cannot retrieve item details through historical rows.
- A month boundary splits exports by entry date. Sending either month's portion protects the whole week.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and worklogs

- **FR-001** Instance admins control availability by Cloud plan and on self-managed installations, enabled by default from 1.14 there. Both deployments must support the same workflows. Project admins use the existing Features toggle, optional client name (up to 255 characters) and billable default (initially on).
- **FR-002** Workspace admins alone configure the default workspace-member approver, Monday week start (fixed), rounding to 1, 5, 6 or 15 minutes, calendar availability (initially on) and permitted network calendar servers. In Members they can grant or revoke billing management for any role, initially off.
- **FR-003** Active project members including guests may record their own work on accessible enabled items, including archived and closed items. Project admins may also create, edit and delete entries for participants in that project. Keep the credited person distinct from the actor. Deny writes outside the selected workspace or project.
- **FR-004** Each entry must identify item, person, local date, 1–1,440 whole minutes, optional description up to 2,000 characters, billable choice defaulted from project, and origin (timer, manual, timesheet, calendar or external integration). Accept 1h 30m, 1.5 and 90m as equivalent. Reject invalid values before saving.
- **FR-005** Provide public v1 integration access to list, create, edit and delete entries under the same visibility, ownership, rounding and lock rules as interactive use. Disabled projects reject new logging with the “Time tracking disabled” error for external users. Preserve history when tracking is disabled.
- **FR-006** Show the timer beside the assignee and the running identifier and elapsed time in the workspace header. Maintain one active timer per person across devices and workspaces. Switching automatically stops and saves the prior interval once. A failed save prevents switching. Manual stop presents editable duration, description and billable choice.
- **FR-007** Replace the Worklog placeholder on enabled items with Time for all item viewers. Show logged time, time estimate where used, remaining time floored at zero and newest entries first with avatar, date, duration, description and billable state. Show entry value only under FR-020.

#### Weekly records and review

- **FR-008** Workspace Time opens My timesheet for the current local ISO week. First opening or first entry creates one record per workspace, person and Monday. Allow week navigation. Show Monday through Sunday hours for every logged item and persist manually added rows until removed. Removing a row must never delete work.
- **FR-009** Search items assigned to, created by, commented on or logged against by the person in the past 30 days. Resolve pasted Plane links, identifiers and UUIDs consistently for grid, integrations and weekly CSV imports. Require current workspace, project membership, item access and tracking before returning identifier, title, state, priority and project. Treat unknown and inaccessible references alike.
- **FR-010** Sum every source in each cell. Editing the total changes only the unique grid contribution for that person, item and date. Remove it at zero contribution and reject totals below other entries. Reject dates outside the chosen week. Only the owner manages their grid and submits, even at zero hours.
- **FR-011** Preview the recipient before submission. At submission choose the lead of the project with most credited minutes using the tie rule above. Any project member including a contractor may lead. If absent or no hours, use the default approver, then all workspace admins. Notify the recipient(s) in-app and by email. Keep routing fixed until rejection and resubmission.
- **FR-012** In Approvals show reviewers their assigned submitted weeks and workspace admins all submitted weeks. Each card shows person, total and billable hours and entries grouped by project. Allow reviewer comments, rejection to draft with mandatory reason, and approval. Review access covers that week's entries only and grants no further project access.
- **FR-013** Allow owner and authorized project corrections through submission without recall. Require current submitted status, reviewer authority and unchanged reviewed contents for each approval, including bulk selections. Refresh the queue after each batch and explain failures individually.
- **FR-014** Approval records reviewer and time and locks week and all entries together. Prevent additions, edits, moves, deletions and indirect loss through every channel. Refuse deletion of an item with approved time and direct authorized users to that time.
- **FR-015** Only workspace admins may reopen approved weeks to submitted, unlocking entries together, provided no included entry belongs to a sent export. Record entry creation, change and deletion on item and week histories and submission, comments, decisions, reasons and reopening on the week with actor and time.

#### Calendar

- **FR-016** When enabled, let each person connect one read-only published ICS feed per workspace, including Google, Outlook, iCloud, Nextcloud, SOGo and Exchange. Encrypt the address, display only its host and keep suggestions and diagnostics private to the owner. Disconnect removes address and pending suggestions. Disabling pauses reads and conversions.
- **FR-017** Sync every 15 minutes for users who opened their timesheet within seven days and manually at most once per minute. Limit reads to 20 seconds, 5 MB and five redirects. Require a public destination at every hop except specifically authorized customer calendar hosts or network ranges within that deployment's permitted customer network.
- **FR-018** Show last successful sync and latest failure status or error name with a safe plain-text excerpt from the first 2 KB, hiding secrets and unrelated private content. Pause and notify after ten consecutive failures. Successful manual retry resets failures and resumes scheduling.
- **FR-019** Show grey day chips for timed busy events in current and previous local weeks. Ignore free and all-day events. Match accessible identifiers in title or description, ask for an item if ambiguous or unmatched, and convert a matched occurrence in one click using event date and duration. Repeated reads update pending occurrences by feed, event identity and recurrence without duplicating conversions.

#### Financial privacy, reporting and exports

- **FR-020** Only active workspace admins and billing managers may view or change rates, see money (including value, cost, margin and derived figures), or generate, retrieve and mark exports sent. Enforce current rights on every view, shared result and download, including after revocation. Project leadership alone confers no financial rights.
- **FR-021** Billing rates supports dated per-person bill and cost defaults with currency and project-specific bill overrides. Use the latest applicable rate on or before the work date, preferring applicable bill overrides. Value equals billable hours times bill rate, cost equals all hours times cost rate and margin equals value less cost. Sum entry amounts separately by currency.
- **FR-022** Offer Utilization by person, Hours by project, Profitability by project and custom date ranges grouped by project, person, client, week or label. Support project, person, billable and approval filters. Show hours, billable hours and approved hours plus permitted financial columns. Limit ordinary members and guests to their projects, including filter choices and totals. Finance roles see all workspace projects.
- **FR-023** Allow members to name and save definitions in the workspace sidebar and copy workspace links. Opening a link applies the viewer's current rights. Equivalent viewers see identical figures for the same snapshot. Reused results may lag entries by at most ten minutes and must never cross workspace, definition or permission boundaries.
- **FR-024** Generate monthly files from live approved entries only. Billing takes billable work for a selected client or project and provides standard or Xero-ready CSV with date, person, work item, description, hours, bill rate and amount. Contractor payout groups all approved contractor hours by person with applicable cost rates and total owed, one file per currency.
- **FR-025** Record requester, kind, period, scope, included entries, generation time and sent actor and time. Email a protected download link when ready. Prevent sending stale files if approval or underlying figures changed. Preserve sent amounts and membership permanently against subsequent rate changes. Concurrent sending and reopening must respect FR-015.
- **FR-026** Measure weekly enabled-project adoption, entries per active user and source mix, submission-to-approval time, rejection rate, reopen count, connected feeds, suggestions shown and converted, sync failures by status, median and 95th percentile report opening times and Monday result reuse. Exclude calendar secrets and monetary details from usage measures.

### Key Entities

- **Workspace and project settings** determine availability, roles, routing, calendar permissions, client and billing defaults.
- **Time entry and running timer** distinguish credited work from an unfinished interval. Each saved entry belongs to one item and one person's week.
- **Timesheet, rows and activity** bind persistent items, daily totals, decisions, reviewer and change history to a local week.
- **Calendar feed and suggestion** associate private sync health and each event occurrence with its owner and optional converted entry.
- **Rate card** relates people, optional projects, effective dates, currencies and hourly prices.
- **Saved report and export** distinguish a reusable query from a dated financial file with traceable approved entries and sent status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 90% of pilot participants record time unaided in under ten seconds on each of the item, prepared grid and matched suggestion paths.
- **SC-002** Median time from submission to approval is under 24 hours during beta. In a 15-week review exercise every eligible unchanged selection locks exactly once.
- **SC-003** Built-in and saved reports open in under 1.5 seconds at the 95th percentile through two million entries, including 60 leads opening the same report within minutes. More than 80% of Monday report opens reuse current authorized results.
- **SC-004** Partner reconciliation across two currencies and a rate change matches every approved eligible entry and amount, with zero unapproved hours and zero duplicate occurrences.
- **SC-005** Across all role, link-sharing and revocation scenarios, unauthorized viewers receive zero monetary figures or out-of-scope report rows.
- **SC-006** At least four of five pilot reviewers on each deployment type can explain a week's routing and identify a post-submission correction without assistance.

## Assumptions

- The PRD's rate privacy goal takes precedence over broadly visible Value columns. Financial permissions apply even when hours alone would let someone infer a rate from an amount.
- The first completed timer action wins conflicts. Other devices refresh and explain the change. Round each positive interval to the nearest configured increment, ties upward, minimum one increment, default one minute. Existing dates remain fixed after timezone changes.
- Monday stays fixed for v1. Defer non-billable reasons and cycle/module charts. Exclude invoicing, payments, taxes, employee payroll, passive capture, estimate changes and calendar writes.
- Respect the stated reviewer permissions even when a lead or admin submits their own week. Reopening keeps the previous routing. Reviewers see only the submitted details needed for cross-project review.
- Finance explicitly designates contractors in the rate card independently of guest status. Separate currencies for both exports without conversion. Flag unavailable amounts and block affected files until required rates exist. Round entry amounts to currency precision, half up.
- Utilization means billable share of logged hours, undefined at zero hours. Multiple labels may place work in several groups, with overall totals counting each entry once. Unassigned clients and labels have separate unassigned groups.
- Customer network exceptions depend on deployment-authorized connectivity. Workspace settings cannot expose provider infrastructure. Diagnostics redact sensitive text even within the excerpt limit.
- Delivery depends on existing Plane membership, item visibility, project leads, user timezones, notifications and file delivery, plus published calendars and the receiving finance team's Xero import format. Pilot completion thresholds supplement the PRD's speed targets.
