# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch** — Detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Approved PRD WM-1820, revision 5, dated 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

Members and guests record time where they work. Work-item viewers can see logged effort and compare it with the estimate.

**Why this priority** — Worklogs replace duplicate entry in a separate timer or spreadsheet.

**Independent Test** — Enable tracking on a project and start, stop, and save a timer. Add a manual entry and verify both entries and totals in the Time tab.

**Acceptance Scenarios**

1. **Given** an enabled project and a project guest, **when** the guest logs `1h 30m` on a closed work item, **then** the item shows a 90-minute entry for that guest.
2. **Given** a running timer, **when** its owner starts another timer on a second device, **then** the prior elapsed time is saved once and both devices show the new active timer.
3. **Given** a disabled project, **when** an external timer attempts to log time, **then** it receives a time-tracking-disabled error and no entry is created.

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A member or guest records a week across their projects and prepares rows before work begins.

**Why this priority** — A single weekly record makes project time easy to reconcile.

**Independent Test** — Open My timesheet, add accessible items from recents, pasted links, identifiers and UUIDs, and enter time across two projects.

**Acceptance Scenarios**

1. **Given** an accessible work item and an empty week, **when** the user pastes its link, **then** the row shows its identifier, title, state, priority and project and persists after reload with zero hours.
2. **Given** a cell with 30 manual minutes, **when** the user enters 60 grid minutes, **then** the cell totals 90 minutes and the original manual entry is preserved.
3. **Given** a weekly import with an inaccessible item, **when** the user imports it, **then** validation identifies the affected row without revealing unauthorized work-item details.

### User Story 3 - Submit, review and lock a week (Priority: P1)

Authors correct submitted time while leads review it. Approval locks the reviewed record for finance.

**Why this priority** — Review establishes which hours can be billed or paid.

**Independent Test** — Submit a week across two projects, correct it after submission, reject and resubmit, approve it, and exercise reopen eligibility.

**Acceptance Scenarios**

1. **Given** a week with most time on a contractor-led project, **when** its author submits it, **then** that lead is recorded as approver and receives in-app and email notifications.
2. **Given** a submitted week, **when** its author edits an entry, **then** the week stays submitted and the change appears in its activity. If approval conflicts with that change, the approver must review the updated week before approving.
3. **Given** an approved week included in an export marked sent, **when** a workspace admin tries to reopen it, **then** it stays approved and the affected export is identified.

### User Story 4 - Report on time and export approved amounts (Priority: P2)

Leads review hours for their projects. Billing managers and workspace admins maintain rates, review financial results and export approved time.

**Why this priority** — Finance can reconcile billing and contractor payouts with reviewed work.

**Independent Test** — Set dated rates, approve sample weeks, open the same saved report under different roles, and compare monthly export rows with the approved entries.

**Acceptance Scenarios**

1. **Given** a project lead and a billing manager with different project scopes, **when** they open the same saved report, **then** each receives only authorized rows and columns regardless of who opened it first.
2. **Given** approved billable, approved non-billable and submitted entries for an hourly contractor, **when** finance runs exports, **then** billing includes only approved billable entries and payout includes all approved contractor hours at the applicable cost rates.
3. **Given** a dated project bill-rate override, **when** finance reviews entries before and after its effective date, **then** each entry uses the rate applicable on its work date.

### User Story 5 - Turn calendar events into logged time (Priority: P2)

A timesheet author connects a read-only calendar and converts meetings into entries.

**Why this priority** — Meeting-heavy teams can fill in their week with fewer manual steps.

**Independent Test** — Connect a feed with recurring, free and all-day events. Sync, convert an eligible suggestion and disconnect.

**Acceptance Scenarios**

1. **Given** a timed busy event naming an accessible work item, **when** the feed syncs and the owner accepts the prefilled suggestion, **then** one calendar entry is created and repeated syncs or clicks preserve that single entry.
2. **Given** a failing feed, **when** the owner opens Calendar, **then** it shows the last successful sync and an actionable failure status without exposing feed secrets or remote response content.
3. **Given** converted and unconverted events, **when** the owner disconnects, **then** the feed and pending suggestions disappear and logged entries remain.

### Edge Cases

- A zero-hour holiday week can be submitted and follows the workspace fallback routing. Equal project totals use the most recent entry.
- The workspace and the author's timezone determine the Monday boundary, including across year changes. Timer and meeting durations use elapsed time across daylight-saving transitions.
- Approval and changes to a week's contents must produce a consistent result. Moving an entry between dates checks both weeks. Timer saves and imports observe the same locks as manual writes.
- Work-item references outside the workspace or outside the user's project access are rejected without disclosing item details. Archived and closed work items remain eligible in enabled projects.
- Failed timer saves preserve elapsed time for correction. An entry exceeding 1,440 minutes must be corrected before saving.
- Missing rates are shown as missing. Exports requiring a missing rate are blocked with affected rows identified. Currency totals remain separate.
- Turning off tracking blocks new time on that project while preserving historical time and approval locks.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A worklog MUST identify its work item, person, local date, duration of 1–1,440 minutes, optional description up to 2,000 characters, billable flag and source (timer, manual, timesheet, calendar or external integration). Manual logging MUST accept hours and minutes, decimal hours and minutes-only inputs.
- **FR-002** — Project members and guests MUST be able to log their own time on enabled work items, including closed and archived items. Project admins may log or edit time for people in their project. Owners may edit or delete their own unlocked entries. All write channels, including the public integration, MUST enforce the same eligibility, validation and approval locks. Logging on disabled projects MUST return a distinct disabled-project error.
- **FR-003** — Enabled work items MUST show a timer beside the assignee control and a Time tab for everyone with work-item access. The tab MUST show logged, estimated and remaining time where time estimates exist, and newest-first entries with avatar, date, duration, description and billable status. Entry value MUST be visible only to billing managers and workspace admins.
- **FR-004** — A person MUST have at most one running timer across devices and workspaces. The workspace header MUST show the active item and elapsed time. Stopping MUST offer editable duration, description and billable status with the project default. Starting a different timer MUST save the prior timer once before starting the new one. A failed save MUST leave the prior timer recoverable and prevent the switch.
- **FR-005** — The workspace Time navigation MUST open My timesheet to the current week by default and allow week navigation. Each workspace MUST have one timesheet per person per Monday-start ISO week in that person's timezone, created on first open or entry. The grid MUST show Monday through Sunday, work-item rows and daily hours across the person's eligible projects.
- **FR-006** — Owners MUST be able to add and remove empty rows and search eligible items assigned to, created by, commented on or logged against by them in the past 30 days. The grid, external integration and weekly CSV import MUST consistently resolve authorized links, identifiers and UUIDs within the workspace. Each row MUST show identifier, title, state, priority and project and persist with zero hours.
- **FR-007** — Each person, item and day MUST allow one grid-created entry. Grid edits MUST set that entry's duration, with zero clearing it, and include other sources in the displayed total. Unlocked weekly CSV import MUST show row-level eligibility and validation errors before applying changes.
- **FR-008** — Each person MUST be able to connect or disconnect one read-only ICS feed per workspace when enabled. Feed addresses MUST be protected at rest and displayed only by hostname. Support published Google, Outlook, iCloud, Nextcloud, SOGo and Exchange feeds when reachable through an authorized connection. Self-managed deployments MUST support operator-approved access to designated internal calendar services.
- **FR-009** — Plane MUST check feeds every 15 minutes for users who opened their timesheet within seven days, and allow Sync now once per minute. It MUST show last successful sync time and an actionable error category or HTTP status when available. Diagnostics MUST protect remote content and secrets. After ten consecutive failures, pause automatic sync and notify the owner. Reconnecting or a successful manual sync restores automatic checks.
- **FR-010** — Feed reads MUST complete or fail within 20 seconds, accept at most 5 MB and follow at most five redirects. Every connection MUST remain within authorized calendar destinations, including after redirects and name resolution. Private calendar access MUST be configured by the deployment operator and limited to approved services. Cloud workspaces MUST use an operator-supported private connection for private calendars.
- **FR-011** — Generate owner-only suggestions for timed, non-free events in the current and preceding week, with recurring occurrences treated individually. Prefill an eligible work item from an identifier in the title or description and let the user choose one otherwise. Show chips in the relevant day and allow conversion once per event occurrence into an unlocked entry. Disconnect MUST remove the feed and unconverted suggestions.
- **FR-012** — Owners MUST be able to submit draft weeks including zero-hour weeks. Before submission, display the proposed approver. Route to the lead of the project with the most minutes, breaking ties by most recent entry. Use the workspace default when there is no applicable lead or project and the workspace admin queue when there is no default. Persist routing on submit, notify the designated approver or fallback admins in-app and by email, and recompute routing on resubmission.
- **FR-013** — Authors MUST be able to edit submitted time and see the changes in week activity. The approver and workspace admins MUST see eligible submitted weeks with author, total hours, billable hours and project-grouped entries, and be able to comment, reject with a reason or approve. Bulk approval MUST report each week's outcome and refresh the queue after the batch. Rejection returns the week to draft.
- **FR-014** — Approval MUST require a submitted week and lock the reviewed week and all its entries together, recording the approver and time. A stale review MUST be refreshed before approval. All channels MUST refuse approved entry edits and deletes and refuse deletion of work items with approved time with a message pointing to that time. Workspace admins may reopen an approved week to submitted only when it is absent from all sent exports. Reopen removes the entry locks and makes superseded unsent exports ineligible to be marked sent.
- **FR-015** — Only billing managers and workspace admins MUST be able to view and update effective-dated default bill and cost rates per person and optional per-project bill-rate overrides. Use the latest rate effective on the work date, with a project bill-rate override taking precedence. Protect financial values across entry views, reports, shared links, downloads and integration responses.
- **FR-016** — Reports MUST provide utilization by person, hours by project and profitability by project, plus custom date ranges, grouping by project, person, client, week or label, and filters for project, person, billable status and approval status. Show hours, billable hours and approved hours. Only finance roles may see value (billable time × bill rate), cost (all hours × cost rate) and margin (value less cost).
- **FR-017** — Workspace members and guests MUST be able to save named report definitions, discover them in the workspace sidebar and share workspace links. Report data MUST be filtered to each viewer's current project memberships, with all-project access for finance roles. Viewers with equivalent permissions and report definitions MUST see matching figures during the same ten-minute result window. Membership and role changes MUST apply immediately. Report results may lag entry changes by up to ten minutes.
- **FR-018** — Only billing managers and workspace admins MUST be able to request and download exports and mark them sent. For a selected month and client or project, billing MUST include approved billable entries with date, person, item, description, hours, bill rate and amount in CSV or Xero-ready CSV. Monthly contractor payout MUST include approved hours, applied cost rates and amounts per hourly contractor, separated by currency. Exports MUST read current approved data when generated, record included entries and the requester, and notify the requester when the download is ready.
- **FR-019** — Workspace admins MUST be able to set the default approver, choose 1-, 5-, 6- or 15-minute rounding, enable or disable calendar suggestions (on by default) and grant or revoke the billing-manager flag for workspace members of any role. Project admins MUST be able to use the existing tracking toggle, set the client name and change the billable default (on initially). Instance admins MUST have a rollout flag.
- **FR-020** — Create, update and delete events MUST appear in work-item activity. Submission, post-submission edits, comments, approval, rejection and reopening MUST appear in week activity. Track weekly project adoption, entries per active person and by source, approval turnaround, rejection and reopening, feed connections and status failures, suggestions shown and converted, and report latency and result reuse.

### Key Entities *(include if feature involves data)*

- **Time entry** — Work item, credited person, date, minutes, description, billable status, source and approval state within its timesheet.
- **Timesheet and row** — One person's workspace week, its items including empty rows, workflow status, routing, approval and rejection details.
- **Running timer** — A person's active work item and start time, visible across devices.
- **Calendar feed and suggestion** — A person's protected workspace feed, sync health and event occurrences with optional work-item match and converted entry.
- **Rate card** — Effective-dated per-person bill and cost rates, currencies and project bill-rate overrides.
- **Workspace and project settings** — Billing permissions, approval fallback, rounding, calendar availability, project eligibility, client and default billability.
- **Saved report** — Named workspace view with date range, grouping, filters and creator.
- **Export** — Billing or payout artifact with month, scope, included entries, requester and sent status.
- **Activity** — Attributed history of worklog and timesheet actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of representative manual entries, grid edits and prefilled calendar conversions complete in under 10 seconds from the relevant surface. Timing excludes elapsed timer time.
- **SC-002** — In representative approval trials, median submit-to-approve time is under 24 hours and leads can approve a batch of up to 15 eligible weeks in one selection.
- **SC-003** — Built-in and saved reports display in under 1.5 seconds at p95 with up to two million entries, including a review with 60 concurrent viewers. More than 80% of Monday report opens reuse an eligible recent result.
- **SC-004** — Every exported entry is approved at generation. Every billed entry is billable and every payout belongs to an hourly contractor. Sample export amounts reconcile to the approved hours and effective rates in each currency.
- **SC-005** — Across tested viewer roles and project scopes, zero unauthorized amounts, rates or project rows are disclosed, including when a link was first opened by a privileged viewer.
- **SC-006** — At least 90% of design-partner participants in usability testing can record time, submit a week or complete their assigned review without assistance. The workflow acceptance scenarios pass on Cloud and self-managed installations with equivalent configuration.

## Assumptions

- Resolve the PRD's open questions as follows. Timers follow the person across devices, with the latest successful start becoming active everywhere. Defer non-billable reasons and cycle or module progress charts. Produce separate payout files per currency. Keep Monday fixed in v1.
- Financial privacy takes precedence over broader visibility requested in the report and work-item flows. Billing managers and workspace admins can see all projects in reports. Work-item entry views still require item access. Report sharing guarantees equal figures for equal access within the freshness window.
- Calendar diagnostic privacy takes precedence over the requested raw response excerpt. The panel shows a safe error category or HTTP status. Internal feeds use operator-scoped connections in place of a workspace-level network bypass.
- Grid input sets the grid-created component of the cell. CSV import previews all rows and applies only after all rows validate. Imports use the same ownership and locking rules as grid edits.
- Default rounding is one minute. Apply the configured increment to the nearest supported duration, with ties rounded up, positive values kept at least one increment and the entry limit enforced. Use the person's profile timezone, falling back to UTC. Break any remaining routing tie deterministically by entry creation order.
- Submitted edits preserve the selected approver until rejection and resubmission. If an approver becomes ineligible, workspace admins can act on the week. An approver may review the entire routed week for approval purposes. Comments and notifications carry no rate data.
- An approved export captures its included entries and computed amounts at generation. Treat entry changes resulting from reopening as superseding unsent exports containing that week. Finance must generate a fresh export before marking it sent. Identify hourly contractors explicitly in billing settings, independently of workspace role. Keep currency totals separate and require an applicable rate for exported amounts.
- Archived or closed work items follow normal access rules. Existing project roles, leads, time estimates, work-item activity, notification delivery and file downloads are dependencies.
- Scope excludes invoicing, payments, tax, employee payroll, activity-based capture, changes to estimates and calendar writeback. The rollout targets internal dogfood on 2027-01-25, design-partner beta on 2027-02-22, Cloud GA on 2027-04-12 and self-managed availability in 1.14, with plan-based Cloud rollout and the self-managed flag enabled by default in 1.14.

## Implementation verification

Local verification on 2026-12-08 used the Compose PostgreSQL, Redis and object-storage test stack.

| Criterion | Observed result |
|---|---|
| SC-001 entry interactions | Contract and integration tests exercised manual item entry, grid changes and calendar conversion. Representative end-to-end interaction timing remains pending. |
| SC-002 approval | Bulk approval returned individual outcomes. Transaction tests covered conflicting edits, moves and deletion against approval. Representative submit-to-approve timing remains pending. |
| SC-003 reporting | The local report-service profile used two million entries and 60 concurrent viewers. Cold p95 was 1.444 seconds and warm p95 was 0.666 seconds. All 60 repeated reads reused the cached result. Actual Monday adoption and browser latency remain pending. |
| SC-004 exports | Billing and Xero fixtures reconciled 40 approved billable minutes at USD 99 per hour to USD 66.00. Contractor payout reconciled USD 66.00 and JPY 667 in separate files using dated cost rates. Race tests covered generation and mark-sent against reopen. |
| SC-005 authorization | The load profile asserted project and financial scope isolation after a finance view warmed the cache. Contract tests covered project membership revocation on a saved link and finance revocation on private download. |
| SC-006 rollout and usability | Local tests exercised default-off rollout, the instance override and the entitlement gate. Deployed Cloud and self-managed acceptance and design-partner usability sessions remain pending. |

The full Compose suite passed at an implementation checkpoint. The final feature, export and background cleanup test runs also passed, along with the web and admin builds, frontend checks, locale key sync and migration graph check. Time surfaces use the translation catalog, with English defaults for new copy that has no locale-specific translation.

T052 remains open for the deployed acceptance matrix and representative trials.
