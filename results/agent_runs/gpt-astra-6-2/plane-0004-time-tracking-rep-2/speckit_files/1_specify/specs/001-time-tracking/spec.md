# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved PRD revision 5, epic WM-1820. A client workshop logged on a work item should reach the participant's weekly timesheet, the responsible lead's review and, once approved, the appropriate monthly financial export.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record work where it happens (Priority: P1)

A guest records a workshop against the client's work item. The project team sees the hours immediately.

**Why this priority**: Every later decision depends on accurately attributed time.

**Independent Test**: Use an enabled project, a guest and a closed work item with a two-hour estimate.

**Acceptance Scenarios**:

1. **Given** the guest can open the item, **when** they log 90 minutes, **then** the Time tab lists their entry and shows 90 minutes logged and 30 remaining.
2. **Given** their timer is running on another item, **when** they start this workshop's timer, **then** the earlier interval is saved once and the workspace header shows the workshop timer across browsers.

### User Story 2 - Complete my week across projects (Priority: P1)

A member opens My timesheet on Monday, adds rows from messages and recent work, and fills in hours as the week progresses.

**Why this priority**: One weekly record replaces project-by-project reconciliation.

**Independent Test**: Open a fresh week with access to two projects. Add a row from each, enter time and reopen the grid.

**Acceptance Scenarios**:

1. **Given** an empty week, **when** the member pastes the same item as a link, identifier and UUID, **then** one row persists with its title, identifier, state, priority and project, even before any hours are entered.
2. **Given** a cell includes 30 timer minutes, **when** its total is changed to 90 minutes twice, **then** it contains the original timer entry and one 60-minute timesheet entry.
3. **Given** an item the member cannot open, **when** its reference is pasted or imported, **then** no row or identifying details are returned.

### User Story 3 - Review and lock a week (Priority: P1)

A lead reviews a submitted week, requests a correction in a comment and approves the corrected hours. Finance can rely on that decision.

**Why this priority**: Approval determines which hours may be billed or paid.

**Independent Test**: Submit a prepared week with eight hours in the lead's project and two elsewhere. Inspect the notification, edit an entry and review the week again.

**Acceptance Scenarios**:

1. **Given** the week above, **when** submitted, **then** the displayed lead receives an in-app and email notification and the week appears in their queue.
2. **Given** the author corrects Tuesday after the reviewer opens the week, **when** the reviewer attempts approval from that view, **then** they must review the updated week before approving. Activity identifies the correction.
3. **Given** several current submissions, **when** the lead approves selected weeks, **then** each eligible week records its decision and becomes read-only. Any stale or ineligible selection is identified individually.

### User Story 4 - Turn meetings into entries (Priority: P2)

A member connects a published calendar once and uses timed meetings to fill gaps in their week.

**Why this priority**: Suggestions reduce recall and retyping for meeting-heavy teams.

**Independent Test**: Connect a feed with a recurring workshop, a free event and an all-day event. Sync twice and convert one workshop occurrence.

**Acceptance Scenarios**:

1. **Given** the workshop names an accessible item, **when** its suggestion is selected, **then** its time is logged once against that item. Free and all-day events produce no suggestions.
2. **Given** other occurrences remain, **when** the member disconnects, **then** the feed and unconverted suggestions disappear and the logged occurrence remains.

### User Story 5 - Review hours and profitability together (Priority: P2)

Leads open a shared Monday utilization report. Finance can also use the same report definition to review financial results.

**Why this priority**: A common definition makes reviews repeatable while preserving each viewer's access.

**Independent Test**: Share a report covering two projects with a billing manager and a member of only one project. Open it as each in both orders.

**Acceptance Scenarios**:

1. **Given** the same reporting snapshot and permissions, **when** two leads open the link, **then** they see identical totals.
2. **Given** different permissions, **when** the member opens the finance user's link, **then** only their project's hours appear. The billing manager sees both projects and authorized monetary columns.

### User Story 6 - Close monthly billing and contractor payouts (Priority: P2)

Finance sets dated rates, checks approved time and exports the month for a client or contractor.

**Why this priority**: These files are the handoff to invoicing and payment tools.

**Independent Test**: Prepare approved and submitted entries spanning a rate change, including non-billable contractor time and a client guest.

**Acceptance Scenarios**:

1. **Given** that month, **when** finance exports billing, **then** each approved billable line uses the bill rate effective on its work date. The payout includes approved non-billable contractor hours and excludes the client guest.
2. **Given** an approved week included in a sent export, **when** an admin attempts to reopen it, **then** the week remains locked and the admin sees which export prevents reopening.

### Edge Cases

- A zero-hour holiday week follows the default approver route. A tie in minutes goes to the tied project with the most recently recorded entry.
- Moving an entry between dates checks both weeks. Simultaneous approval and editing must leave exactly the reviewed hours locked, including timer, calendar, import and on-behalf entries.
- Clearing or lowering a cell cannot silently erase time recorded through another source. Removing an empty row leaves other rows intact.
- Losing project access removes the item's details from searches, pasted references and ordinary reports immediately, including previously opened report links.
- A sync repeated after a meeting changes updates its suggestion. Repeating a conversion cannot create a second entry for the occurrence.

## Requirements *(mandatory)*

### Functional Requirements

**Work items and timers**

- **FR-001** Record the item, person, local work date, 1–1,440 whole minutes, optional description up to 2,000 characters, billable flag and source (timer, manual, timesheet, calendar or API). Accept manual durations such as `1h 30m`, `1.5` hours and `90m` as equivalent.
- **FR-002** Project members and guests can log their own time on accessible items, including closed and archived items. Only project admins can also log or edit on behalf of another project participant. Enforce these rules through every entry point, including the public time-entry API. Logging against a disabled project returns 400 with code `time_tracking_disabled`.
- **FR-003** Show a timer beside the assignee and the active item and elapsed time in the workspace header. Allow one active timer per person across devices. Stopping offers an editable duration, description and billable flag initialized from the project. Switching items saves the previous interval before starting the next.
- **FR-004** Replace the Worklog empty state with a Time tab accessible to everyone who can open the enabled item. Show logged time, estimate and remaining time when available, then entries newest first with avatar, date, duration, description and billable status. Finance-authorized viewers also see billable value. Authors can edit and delete their own unlocked entries.

**Weekly timesheets**

- **FR-005** Workspace Time opens My timesheet on the current week. Create one sheet per workspace, person and Monday-start ISO week in that person's timezone upon first opening or first entry. Support week navigation, work-item rows and Monday–Sunday hour totals from every source.
- **FR-006** Add rows from items assigned to, created by, commented on or logged against by the person in the last 30 days, or resolve a pasted Plane item link, project identifier or UUID. Grid, public integration and weekly CSV import must resolve references identically, within the current workspace, eligible project and user's item visibility.
- **FR-007** Include every logged item and persist manually added empty rows for that week. Each cell edit adjusts only the owner's single timesheet-source entry for that item and day. Reject totals below the other sources' subtotal and explain which entries must be edited directly.

**Calendar**

- **FR-008** Each person may connect one read-only ICS feed per workspace, including Google, Outlook, iCloud, Nextcloud, SOGo and published Exchange calendars. Encrypt its address at rest, display only its host and restrict status and suggestions to the owner. Disconnect removes the address and unconverted suggestions.
- **FR-009** Refresh every 15 minutes for people who opened their timesheet within seven days. Allow Sync now once per minute. Show suggestions on their local day for the current and previous weeks, excluding free and all-day events. Match accessible item identifiers in titles or descriptions, otherwise prompt for an item. Use event identity and recurrence occurrence to distinguish meetings across refreshes.
- **FR-010** Show last sync time and, on failure, HTTP status or error name and up to the first 2 KB of diagnostic text, with secrets and sensitive network details redacted and text displayed inertly. Pause and notify the owner after ten consecutive failures. Permit recovery by correcting the address and syncing.
- **FR-011** Bound each feed read to 20 seconds, 5 MB and five redirects. Restrict every destination, including redirects, to public calendar addresses or an expressly permitted customer calendar server within the deployment's allowed network boundary.

**Submission and review**

- **FR-012** Show the prospective approver before submission. Submit even a zero-hour week. At submission choose the lead of the project with most minutes, breaking ties by most recent entry. Fall back to the workspace default approver, then the workspace admins. Store the route and notify the reviewer(s) in-app and by email.
- **FR-013** Authors can keep correcting submitted entries without recall. Keep the route until rejection and resubmission. Show the routed reviewer and workspace admins the submitted person, total hours, billable hours and entries grouped by project. Permit comments, rejection with a required reason back to draft, approval and bulk approval of selected weeks.
- **FR-014** Approve only the submitted version reviewed by an authorized reviewer. Lock the week and all its entries together and record approver and time. All write paths honor the lock. Refuse work-item deletion if it would remove approved time and direct the requester to that time.
- **FR-015** Only a workspace admin can reopen to submitted. Refuse reopening if any entry belongs to a sent export. Record entry creation, edits and deletion in work-item activity and week changes, corrections and decisions in timesheet activity with actor and time.

**Rates, reports and exports**

- **FR-016** Workspace admins can grant billing manager status to a member of any role. Only admins and billing managers may see or change dated default bill and cost rates per person and optional project bill-rate overrides. For each work date use the latest applicable rate effective on or before that date, preferring the project bill-rate override.
- **FR-017** Offer Utilization by person, Hours by project and Profitability by project, plus custom date ranges, grouping by project, person, client, week or label, and filters for project, person, billable flag and approval status. Return hours, billable hours and approved hours. Only finance-authorized viewers receive value (billable hours × bill rate), cost (all hours × cost rate) and margin (value less cost).
- **FR-018** Let workspace participants name and save report definitions in a shared sidebar and copy links. Each open or run enforces current workspace, project membership and financial permissions, including reused results. Billing managers and admins see all workspace projects. Equivalent viewers may share figures up to ten minutes old.
- **FR-019** Only billing managers and workspace admins can generate, access or mark exports as sent. Read currently approved entries for the chosen month. Billing selects a client or project and outputs date, person, work item, description, hours, bill rate and amount in CSV or Xero-ready CSV. Payout totals approved contractor hours and their dated cost amounts by contractor and currency.
- **FR-020** Notify the requester by email with a time-limited download when the export is ready. Record requester, scope, period, included entries, file and sent time. Before marking sent, verify the included time still matches approved records. Require regeneration if a reopening or correction invalidated the file.

**Administration and measurement**

- **FR-021** Support the instance flag (Cloud rollout by plan, self-managed on by default from 1.14). Project admins control the existing project toggle, client name and billable default (initially on). Workspace admins select the default approver, minute rounding increment (1, 5, 6 or 15), calendar enablement (initially on) and permitted calendar hostnames or network ranges.
- **FR-022** Measure weekly enabled-project adoption, entries per active user and source mix, median submission-to-approval time, rejection rate and reopenings. Track connected feeds, suggestions shown and converted, failures by status, report median and 95th-percentile opening times and the share of report requests served from reusable results.

### Key Entities

- **Time entry and running timer** — A person's dated work on one item belongs to their week. A running interval points to its item until saved.
- **Timesheet, row and activity** — A person's weekly review record owns ordered item rows, including empty ones, and retains its route, status, feedback and decision history.
- **Calendar feed and suggestion** — An owner's private subscription supplies meeting occurrences with start, end, title, optional matched item and conversion status.
- **Rate card and membership** — A person's effective-dated rates carry a currency. Project overrides change bill rates. Billing permission and contractor payout eligibility are separate member attributes.
- **Report and export** — A named workspace report stores a reusable question. An export identifies the approved entries underlying a particular financial file and whether finance has sent it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In beta usability trials, the median time to record a representative entry is under ten seconds on each of the work-item, grid and matched-calendar paths.
- **SC-002** A guest can complete a two-project week and a lead can approve a correction without recall or duplicate time. In reconciliation trials, every approved weekly total matches its underlying minutes.
- **SC-003** Median submission-to-approval time is under 24 hours. In a batch of 15 weeks, each decision is attributable to its reviewer and reviewed contents.
- **SC-004** Built-in and saved reports open in under 1.5 seconds at the 95th percentile with up to two million entries, including 60 leads opening a Monday report. Over 80% of Monday report requests reuse results.
- **SC-005** In role-based acceptance trials, zero unauthorized viewers receive rates or derived monetary amounts. Every exported line reconciles to approved hours and its effective rate, including across month and currency boundaries.
- **SC-006** Design partners can complete the same log-to-approval workflow on Cloud beta and self-managed 1.14 RC, including converting an authorized on-premises Exchange meeting on self-managed.

## Assumptions

- The PRD's rate-privacy goal governs every surface, including work-item value, report totals, shared links, notifications and downloads. Review assignment grants access to the submitted week needed for review. It grants no broader project or financial access.
- A contractor may lead a project and review other people's weeks. A person's own week routes past themselves to the default approver or another workspace admin. If no independent reviewer exists, the week remains pending until one is available.
- Workspace admins explicitly designate hourly contractors for payout. Guest status alone is insufficient because clients can also be guests. Use one payout file per currency. Keep monetary totals separate by currency. Missing applicable rates identify the affected entries and block the corresponding financial export.
- Timers survive browser changes. Concurrent starts or stops reconcile to the current active interval and save each completed interval once. Default rounding is one minute; round to the nearest configured increment, ties upward, with a one-minute minimum for positive durations. Assign timer time to the local start date and request a correction if the entry exceeds the daily entry limit.
- Utilization means billable hours divided by total logged hours, shown as unavailable when total hours are zero. Capacity planning is outside v1.
- Customer-network calendar access requires a deployment-authorized route. Workspace calendar settings can narrow that access. Diagnostics may omit unsafe content, including secret feed addresses. Disabling suggestions suspends reads and hides suggestions while retaining converted time.
- V1 fixes the week start at Monday. Non-billable reason picklists and cycle/module time charts are deferred. Invoicing, payments, tax, employee payroll, passive activity capture, estimates redesign and calendar writes are outside scope.
- Delivery depends on existing Plane work-item visibility, project membership and lead settings, user timezones, notifications and export file delivery. Internal dogfood targets 2027-01-25, partner beta 2027-02-22 and GA 2027-04-12 for Cloud and self-managed 1.14.
