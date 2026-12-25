# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Detached checkout, feature directory `001-time-tracking`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: WM-1820, approved PRD revision 5, 2026-12-04. Teams need to record work once in Plane, review a week across projects and reconcile approved hours with client bills and contractor payouts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record work where it happens (Priority: P1)

A project member or client guest records time without copying work-item details into another tool.

**Why this priority**: Every downstream total depends on accurate entries.

**Independent Test**: Enable tracking in one project and compare the item history and totals after manual and timed work.

**Acceptance Scenarios**:

1. **Given** a guest can access a closed item with a two-hour estimate, **When** they log 1.5 hours, **Then** Time shows their 90 minutes and 30 minutes remaining without a monetary amount.
2. **Given** a timer running on a laptop, **When** the person starts another on a phone, **Then** the first interval is saved once and both devices show the new timer.
3. **Given** tracking is off, **When** a project admin attempts to log for a colleague, **Then** Plane explains that tracking is disabled and records nothing.

### User Story 2 - Complete a week across projects (Priority: P1)

A contributor prepares empty rows on Monday and fills gaps between existing entries before submitting.

**Why this priority**: One weekly record replaces manual reconciliation.

**Independent Test**: Open a week with seeded time in two projects, add a third row, reload and edit one day.

**Acceptance Scenarios**:

1. **Given** a pasted link and a unique work-item ID for the same accessible item, **When** both are added, **Then** one row with the correct project and item details survives reload even without hours.
2. **Given** 30 timed minutes, **When** the contributor enters 60 grid minutes and revises them to 45, **Then** the cell totals 75 minutes and the timed entry remains intact.
3. **Given** a holiday week, **When** the owner submits zero hours, **Then** the displayed fallback reviewer receives the week.

### User Story 3 - Review and lock a week (Priority: P1)

A lead reviews the entire week, requests corrections and approves the final figures.

**Why this priority**: Finance needs evidence that the exported work was reviewed.

**Independent Test**: Use submitted weeks with different project totals and exercise comment, correction, rejection, resubmission and bulk approval.

**Acceptance Scenarios**:

1. **Given** equal time in two projects, **When** the owner submits, **Then** the lead of the project with the latest entry receives both notifications.
2. **Given** a lead has opened a week, **When** its author changes a duration before approval, **Then** activity shows the correction and the lead must review the updated figures before approving.
3. **Given** two selected weeks, **When** one has already been rejected, **Then** only the eligible week locks and the reviewer sees each outcome.
4. **Given** approved hours in a sent export, **When** an admin tries to reopen the week or delete the item, **Then** both actions fail with a reference to the protected time.

### User Story 4 - Reconcile rates and monthly exports (Priority: P1)

Finance maintains dated rates and produces separate records for clients and contractors.

**Why this priority**: Incorrect or unapproved amounts directly affect payments.

**Independent Test**: Compare monthly files against known approved and pending entries spanning a rate change and month boundary.

**Acceptance Scenarios**:

1. **Given** an approved contractor hour billed at a project override of 120 and another approved non-billable hour costing 40 per hour each, **When** finance exports both, **Then** billing totals 120 and payout totals 80 in the applicable currency.
2. **Given** a submitted hour and an approved hour outside the month, **When** either export runs, **Then** neither hour appears.
3. **Given** a guest granted billing manager access, **When** an admin revokes it, **Then** the guest loses rate, financial report and export access immediately.

### User Story 5 - Review shared reports (Priority: P2)

Leads compare hours and finance checks profitability from a shared report definition.

**Why this priority**: Shared figures support staffing and client reviews.

**Independent Test**: Open the same saved report as finance and as leads with different memberships.

**Acceptance Scenarios**:

1. **Given** finance has opened an all-project report, **When** a single-project lead follows its link, **Then** only that project's hours contribute to rows and totals and no financial figures are delivered.
2. **Given** two viewers with identical access and unchanged data, **When** they open the same saved filters, **Then** their figures match.

### User Story 6 - Convert meetings to time (Priority: P2)

A contributor uses a published calendar to recover meeting time without retyping it.

**Why this priority**: Meeting-heavy teams can complete weeks faster.

**Independent Test**: Connect a feed with recurring, free and all-day meetings, convert an occurrence, sync again and disconnect.

**Acceptance Scenarios**:

1. **Given** a busy timed meeting naming an eligible item, **When** the owner clicks its chip twice, **Then** exactly one entry appears and repeat sync keeps it converted.
2. **Given** an unmatched meeting, **When** the owner selects an eligible item and converts it, **Then** the duration counts on that day and survives disconnection.
3. **Given** ten consecutive failed reads, **When** the owner opens Calendar, **Then** the feed is paused, the owner has been notified and safe diagnostics explain the last failure.

### Edge Cases

- A Sunday-to-Monday timer crosses two local weeks. Split at local midnight using elapsed time even across daylight-saving changes. If any portion is locked, preserve the interval for correction without partial saves.
- A move between dates, items or people requires permission and an unlocked week at both ends. An approval racing a write must either include the reviewed change or refuse the conflicting action.
- Unknown, inaccessible and foreign-workspace references give the same unavailable result without revealing metadata. A pasted link never causes Plane to retrieve an external page.
- If a reviewer loses eligibility, workspace admins retain the queue. A project with no lead and a zero-hour week both use fallback routing.
- Reopening invalidates affected unsent files for delivery. A sent file protects every contributing week, including days outside its month.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and worklogs

- **FR-01** Instance admins control availability by Cloud plan or instance, enabled by default for self-managed 1.14. Project admins use the existing Features switch, set an optional client name up to 255 characters and choose default billability (initially on). Disabled projects reject new time with the stable reason `time_tracking_disabled` and retain history.
- **FR-02** Workspace admins alone manage default approver, fixed Monday start, rounding, calendar availability (initially on), permitted network calendar servers and the billing manager designation in Members. Any active workspace role can hold that designation, initially off.
- **FR-03** Active project members including guests may log only their own time on accessible enabled items, including closed and archived items. Project admins may also create, edit and delete entries for members of that project. Owners may edit or delete their entries until approval. Apply the same restrictions to desktop integrations through Plane's public interface, imports and all interactive actions.
- **FR-04** Require item, person, local date, 1–1,440 minutes, billability and origin (timer, manual, timesheet, calendar or api). Allow an optional description up to 2,000 characters. Accept equivalent inputs such as 1h 30m, 1.5 and 90m. Apply project defaults and workspace rounding consistently.
- **FR-05** Everyone able to open a tracked item sees Time replacing the Worklog placeholder, logged total, time estimate and remaining when available, and newest entries first with avatar, date, duration, description and billable state. Only authorized finance viewers see entry value. Show Log time and a header timer to eligible contributors.
- **FR-06** Show the running item and elapsed time in the workspace header. Maintain one timer per person across devices and workspaces. Switching saves the prior interval before starting another. Explicit stop offers editable duration, description and billability. Stale controls refresh without duplicating time or stopping a newer timer.

#### Weekly records

- **FR-07** Workspace Time opens My timesheet for the current local ISO week. Create exactly one record per workspace, person and Monday on first open or first entry. Allow week navigation and show Monday through Sunday in hours.
- **FR-08** Include all logged items and persistent added rows in the owner's grid. Show identifier, title, state, priority and project. Removing an empty row removes no time. Rows with time remain visible. Search items assigned to, created by, commented on or logged against by the person within 30 days.
- **FR-09** Resolve pasted Plane links, project identifiers and work-item UUIDs identically in the grid, public integration and weekly CSV import. Check current workspace, project, item access and tracking before returning details or accepting time. Reject mismatched row, owner, date or week. Report invalid import lines without silently dropping time.
- **FR-10** Maintain one grid-origin entry per item, person and day. Show its editable component separately from the combined cell total across all sources. Clearing it leaves other entries unchanged.

#### Calendar

- **FR-11** Allow one owner-only, read-only ICS subscription per person per workspace when enabled. Encrypt the address at rest and display only its host. Disconnect removes the address and unconverted suggestions. Turning suggestions off stops reads and conversions.
- **FR-12** Support published Google, Outlook, iCloud, Nextcloud, SOGo and Exchange calendars. Permit public destinations and explicitly authorized customer network calendar servers by hostname or CIDR. Apply destination checks at every connection and redirect, including address changes. Never grant access to platform services or other tenants. Limit reads to five redirects, 20 seconds and 5 MB.
- **FR-13** Refresh every 15 minutes for people who opened their timesheet in the past seven days. Allow Sync now once per minute. Show last successful sync and last failure status or error name with up to the first 2 KB of safe plain text. Redact secrets and omit unsafe content. Pause and notify the owner after ten consecutive failures. A successful manual retry resumes scheduling and resets failures.
- **FR-14** Show grey chips for current and previous local week timed busy occurrences only. Match title or description to an eligible identifier, otherwise require item selection. Refresh by feed, event identity and recurrence occurrence, removing obsolete unconverted chips. One click on a matched chip records its duration once. Never write to calendars.

#### Review and audit

- **FR-15** Preview the reviewer before submission. On owner submission of a draft, including an empty week, store the lead of the highest-minute project, breaking ties by latest entry creation. Fall back to the workspace default member then all workspace admins. Notify assigned reviewers in-app and by email and record submission time.
- **FR-16** Keep submitted time editable with visible activity and unchanged routing. Approvals shows assigned submitted weeks and all submissions for workspace admins. Each card shows person, total and billable hours and entries grouped by project. Allow reviewer comments and rejection with a mandatory reason visible to the owner. Rejection restores draft and resubmission recalculates routing.
- **FR-17** Only the current assigned reviewer or a workspace admin can approve or reject a submitted week. Confirm current permissions, status and reviewed contents for every individual or selected approval. Refresh the queue after each batch and show per-week results. Record approver and time and lock the entire week and all entries together.
- **FR-18** Prevent every addition, change, deletion or indirect removal affecting approved time. Refuse item deletion with directions to its approved entries. Only workspace admins may reopen to submitted, unlocking all entries together, provided no contributing export is marked sent.
- **FR-19** Record actor, time and changes for entry creation, correction and deletion in item activity and the affected week's history. Show submission, comments, rejection reason, approval and reopening in week activity. Preserve prior decisions across review cycles.

#### Finance and reporting

- **FR-20** Only billing managers and workspace admins may view or edit Billing rates or receive rates, value, cost, margin or other amounts revealing rates anywhere, including shared results, activity and integrations. Project leadership alone conveys no financial access.
- **FR-21** Maintain dated default hourly bill and cost rates per person with currency and optional project-specific bill overrides per person. Use the latest applicable rate effective on or before each work date, preferring applicable overrides for billing. Value equals billable hours times bill rate, cost equals all hours times cost rate and margin equals value less cost.
- **FR-22** Offer Utilization by person, Hours by project and Profitability by project plus custom inclusive date ranges, grouping by project, person, client, week or label and filtering by project, person, billability and approval status. Show hours, billable hours and approved hours plus permitted monetary totals.
- **FR-23** Allow workspace members including guests to name, save and share reports by link. List saved reports workspace-wide. Restrict ordinary viewers to current project memberships and finance viewers to their workspace's projects. Enforce current scope on every opening, including reused results, filters and totals. Equivalent viewers share consistent results for up to ten minutes. Permission and definition changes take effect immediately.
- **FR-24** Only finance viewers may run, retrieve or mark exports sent. Use live approved entries by work date in the selected month. Billing CSV and Xero-ready CSV cover one client or project and billable time only, with date, person, item, description, hours, bill rate and amount. Payout files total all approved hours and dated costs by designated contractor, excluding employees.
- **FR-25** Record export kind, month, scope, requester, contributing entries, file and sent time. Notify the requester by email with a protected download link when ready. Recheck eligibility before marking sent and refuse stale files. Preserve sent figures despite later rate changes.
- **FR-26** Measure weekly enabled-project adoption, entries per active user and source mix, median submission-to-approval time, rejection rate, reopen count, connected feeds, suggestions shown and converted, failure rate by status, median and 95th-percentile report opening time and Monday result reuse (target above 80%). Exclude private feed content and rates from usage measurements.

### Key Entities *(include if feature involves data)*

- **Workspace and project settings** define availability, membership privileges, rounding, review fallback, calendar access, client and billing defaults.
- **Time entry and running timer** associate a person and item with recorded work or an ongoing interval.
- **Timesheet, row and activity** unite a person's weekly entries, empty item rows, reviewer, decisions and change history.
- **Calendar feed and suggestion** connect private sync status to individual event occurrences and any resulting entry.
- **Rate card** associates effective dates and currencies with personal rates and project overrides.
- **Saved report** names a workspace analysis whose visible results depend on the viewer.
- **Export** records a monthly financial file, its provenance and the weeks protected by sending it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** In timed beta trials, at least 90% of participants record a standard entry in under ten seconds on each of an open item, a prepared grid row and a matched suggestion.
- **SC-02** At least 90% of pilot contributors independently complete and submit a multi-project week. Median submission-to-approval time is under 24 hours.
- **SC-03** At least 95% of built-in and saved reports open in under 1.5 seconds with up to two million entries, including a Monday exercise with 60 leads opening the same report within five minutes.
- **SC-04** In monthly reconciliation trials, every exported amount matches the approved source minutes and applicable rates to the currency's minor unit. Zero unapproved entries appear and no sent week can be reopened.
- **SC-05** Across role, sharing and access-change tests, zero unauthorized monetary figures or out-of-scope report hours are disclosed. All acceptance scenarios pass on Cloud and self-managed deployments.
- **SC-06** At least four of five pilot reviewers can explain a corrected week's final total from its history without assistance.

## Assumptions

- **Release and dependencies.** Reuse Plane's existing project toggle, item visibility, project leads, membership, local timezones, time estimates, activity, email and in-app notifications. Target internal use January 25, partner beta February 22 and Cloud GA April 12, 2027, with self-managed 1.14. Private calendar access requires a customer-authorized network path isolated from provider infrastructure.
- **Timer and week decisions.** Cross-browser continuity is included. The first valid simultaneous action wins. Monday stays fixed. Round each positive duration to the nearest configured 1 (default), 5, 6 or 15 minutes, ties upward, minimum one increment. Reject out-of-range manual input before rounding. Show zero remaining when over estimate.
- **Review authority.** To keep financial review independent, skip an owner who would review their own week and use the next eligible fallback, including for admin owners. If none exists, retain the submission pending another admin or eligible reviewer. Assignment permits review of the whole week only, without broader project access. A valid existing assignment survives reopening.
- **Privacy.** The PRD's rate privacy goal governs conflicting Value examples. Ordinary viewers see hours only, including in the profitability view. Calendar diagnostics prioritize confidentiality over raw excerpts.
- **Imports and reporting.** Weekly CSV rows specify item reference, local date and minutes. Validate the whole file before applying grid replacements and reject duplicate cells. Utilization means billable share of logged hours, shown as unavailable at zero hours. Count each entry once in grand totals even when listed under multiple labels.
- **Finance decisions.** Finance explicitly designates hourly contractors on the rate card independently of guest status. Produce one payout file per currency and separate monetary totals by currency without conversion. Round line amounts to currency precision before summing. Flag missing required rates as unavailable and block affected exports until resolved.
- **Deferred scope.** Non-billable reasons, alternate week starts and cycle or module chart changes are deferred beyond v1. Invoicing, payments, tax, employee payroll, passive activity capture, estimate changes and calendar write-back are excluded.
