# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-24

**Status**: Draft specification for approved epic WM-1820

**Input**: Time Tracking PRD, revision 5. Teams need to record time where work happens, review a whole week together, and reconcile approved hours with client bills and contractor payouts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record work as it happens (Priority: P1)

A member or client guest opens a work item, starts a timer or records time after a workshop. The team sees the updated hours alongside the estimate. This is the smallest useful release because it replaces keeping a separate work diary.

**Independent test** — Enable tracking on a project, invite a guest and record a timed entry and a manual entry.

**Acceptance scenarios**

1. Given a guest who can log on a closed item, when they enter `1h 30m`, then the Time tab shows 90 minutes against their name and the logged total increases by 90 minutes.
2. Given a timer started on a laptop, when its owner switches items on another device, then the first interval is saved once and both devices show the new running item.
3. Given an engineer and a billing manager viewing the same billable entry, when each opens Time, then both see hours and only the billing manager sees the amount.

### User Story 2 - Fill in one week across projects (Priority: P1)

A contributor uses My timesheet to prepare rows on Monday and fill gaps on Friday. A single grid replaces reconciling separate project records.

**Independent test** — Open a week with entries in two projects, add an empty row by identifier and edit one day.

**Acceptance scenarios**

1. Given an accessible item outside recent history, when the owner pastes its link, then its identifier, title, state, priority and project appear and the empty row survives reopening the week.
2. Given 30 manual minutes and 15 grid minutes on Tuesday, when the owner changes the cell total to 60 minutes, then the manual entry remains 30 minutes and the single grid entry becomes 30 minutes.
3. Given a holiday week with no entries, when the owner submits it, then the approver sees a submitted week with zero hours.

### User Story 3 - Review and lock a week (Priority: P1)

A lead reviews a contributor's whole week and requests corrections in context. Finance needs an identifiable reviewer and a stable set of approved entries.

**Independent test** — Use a submitted week split between two projects and exercise comment, correction, rejection, resubmission and approval.

**Acceptance scenarios**

1. Given six hours on one project and two on another, when the author submits, then the six-hour project's eligible lead receives email and in-app notice and sees the week grouped by project.
2. Given an open review, when the author moves half an hour to another item, then the week stays submitted, the correction appears in activity and the reviewer must see the changed week before approving it.
3. Given a batch containing one changed week and two unchanged eligible weeks, when the lead approves selected weeks, then the two reviewed weeks lock and the changed week is identified for review.
4. Given an approved week, when an admin reopens it before any included export is marked sent, then it returns to submitted. Once an included export is sent, reopening is refused.

### User Story 4 - Turn meetings into time (Priority: P2)

A contributor connects their calendar and converts meetings into entries without retyping durations. This reduces the work of completing a meeting-heavy week.

**Independent test** — Connect a calendar containing a timed workshop, a free event and an all-day event, then convert the workshop.

**Acceptance scenarios**

1. Given a busy workshop referencing an accessible item, when sync completes, then the day shows a suggested workshop with the item preselected. One conversion creates one entry for the meeting duration.
2. Given an unreadable feed, when the owner opens Calendar, then they see the last sync and a bounded diagnostic. Disconnecting clears the connection and unused suggestions while preserving converted time.

### User Story 5 - Review hours and profitability (Priority: P2)

Leads compare project hours on Monday. Finance uses the same report definitions with access to effective rates and margins.

**Independent test** — Run and share a saved report with a finance user and two leads whose project memberships differ.

**Acceptance scenarios**

1. Given a report last opened by finance, when a lead follows its shared link, then every total reflects only their projects and they see only hours-based measures.
2. Given a project bill-rate override effective midmonth, when finance groups the month by client, then each billable entry uses its work date's rate and margin equals value less the cost of all included hours.

### User Story 6 - Close the billing month (Priority: P2)

Finance exports reviewed amounts by client and contractor. These records determine what finance invoices and pays externally.

**Independent test** — Prepare a month containing approved billable and non-billable work, submitted work, a client guest and a designated contractor.

**Acceptance scenarios**

1. Given two approved contractor hours at EUR 40 cost per hour, one of them billable at EUR 100, when finance exports the month, then billing includes EUR 100 and the contractor payout includes EUR 80.
2. Given a submitted entry and a client guest who is not a contractor, when finance generates payouts, then neither the submitted entry nor the client guest's time contributes to the payout.

### Edge Cases

- A foreign-workspace link, inaccessible UUID or ambiguous identifier yields no item metadata or row. Search, paste, calendar matching and week import respect the same visibility rules.
- Concurrent timer stops, duplicate calendar conversions and retried grid saves must not duplicate time. A failed timer switch preserves the original interval for recovery.
- Moving time checks both weeks. A concurrent approval and edit must produce either a reviewed, locked revision or a changed week awaiting review. A partial lock is never visible.
- An approval assignment confers access to that week's entries for review only. A guest lead does not acquire project browsing, finance or export privileges through the assignment.
- Disabling tracking blocks new logging while retaining historical hours, approvals and export records. Refusing deletion of an item with approved time identifies the affected time.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Each entry belongs to one item, person, local work date and timesheet. Capture 1–1,440 whole minutes, optional description up to 2,000 characters, billable status and origin (timer, manual, timesheet, calendar or API). Accept durations including `1h 30m`, `1.5` hours and `90m`. |
| FR-002 | Show a timer beside the work-item assignee and the active item and elapsed time in the workspace header. Each person has one running timer across devices. Switching saves the previous interval. Stopping presents editable duration, description and billable status initially set from the project default. |
| FR-003 | Project members and guests may log as themselves on accessible items in tracking-enabled projects, including archived and closed items. For an authorized request to log in a disabled project, integrations receive status 400 and code `time_tracking_disabled`. Enforce item access before disclosing its tracking status. |
| FR-004 | Owners can edit or delete their open entries. Project admins may also log or edit for project participants. All entry points, including the public v1 time-entry interface used by desktop timers, apply the same identity, access, validation and lock rules. |
| FR-005 | Everyone able to open the item can view its Time tab in an enabled project. Replace the Worklog empty state with logged time, estimate and remaining time when a time estimate exists, and newest-first entries showing avatar, date, duration, description and billable status. Apply FR-018 to monetary values. |
| FR-006 | Workspace Time opens the owner's current ISO week. Create one sheet per workspace, person and Monday-start week in their timezone on first open or entry. Show Monday through Sunday with hours by item, including all accessible items logged that week and manually added rows even when empty. |
| FR-007 | Search items assigned to, created by, commented on or logged on by the owner in the last 30 days. Allow addition by Plane link, project identifier with issue number or item UUID regardless of recency. Grid, integration and weekly CSV import must resolve all three forms identically within the current workspace and item permissions. Return the same identifying details as the item overview. |
| FR-008 | Only the owner manages their grid rows. Each cell totals all sources and edits only the unique timesheet-origin entry for that item, person and date. Reject totals below the other entries' combined time. Removing an empty row removes no entries. |
| FR-009 | Each person may connect one read-only published ICS feed per workspace, including Google, Outlook, iCloud, Nextcloud, SOGo and Exchange. Store the secret address encrypted, display only its host and restrict suggestions and diagnostics to the owner. |
| FR-010 | Sync every 15 minutes for people who opened their timesheet within seven days. Permit Sync now once per minute. Show day chips for timed, busy events in the current and previous local week. Match identifiers in titles or descriptions against eligible items, otherwise require a selection. Repeated syncs update the same occurrence, including recurring meetings. |
| FR-011 | Allow up to five redirects, 20 seconds per fetch operation and a 5 MB response limit. Validate every destination including redirects against permitted calendar destinations. Public feeds work by default. Private feeds require an explicitly authorized customer network destination (see Assumptions). |
| FR-012 | Show last sync time, failure status or error name, and up to the first 2 KB of safe diagnostic text. Render plain text, redact secret addresses and credentials, and suppress content from disallowed destinations. After ten consecutive failures pause the feed and notify its owner. Disconnect removes its address and all unused suggestions. |
| FR-013 | Show the prospective approver before submission. On submission, including zero-hour weeks, record submission time and assign the lead of the project with most minutes, breaking ties by most recent entry. If unavailable, use the workspace default, then the workspace admin queue. Notify assigned reviewers in-app and by email. Keep routing fixed through submitted edits and recalculate on resubmission after rejection. |
| FR-014 | Owners may correct submitted entries without recall. Record creates, edits and deletes in work-item activity and submitted changes in week activity. Record submission, comments, approval, rejection reason and reopening with actor and time in week activity. |
| FR-015 | Approvals lists assigned submitted weeks, or all submitted weeks for workspace admins. Cards show person, total hours, billable hours and entries by project. Assigned reviewer or workspace admin may comment, reject with a required reason back to draft, or approve a reviewed revision. Bulk approval applies the same checks and reports each outcome. |
| FR-016 | Approval records reviewer and time and locks the entire week and every entry together against creation, update, movement or deletion from any source. Refuse deletion of an item containing approved time. Only workspace admins can reopen to submitted, and only if no sent export includes any entry from that week. |
| FR-017 | Workspace admins can grant or revoke billing-manager status to any workspace role. Only billing managers and workspace admins can read or maintain the rate card: dated default bill and cost rates per person, currencies and optional project-specific bill rates. Select the latest applicable rate effective on or before the work date, preferring an applicable project bill rate. |
| FR-018 | Across work items, reports, downloads and integrations, only billing managers and workspace admins may receive rates, value, cost, margin or other monetary derivatives. Billable status and billable hours are available to authorized hours viewers. |
| FR-019 | Offer Utilization by person, Hours by project and Profitability by project. Support date range, grouping by project, person, client, week or label, and filters for project, person, billable status and approval status. Show hours, billable hours and approved hours. Authorized finance viewers also see value (billable hours × bill rate), cost (all hours × cost rate) and margin (value less cost). |
| FR-020 | Any workspace participant can run, name, save and share report definitions. List saved reports in the workspace sidebar. Ordinary viewers see only their member projects, while billing managers and workspace admins see the whole workspace. Apply current permissions to details, totals and previously computed results on every open. Equivalent viewers opening the same definition share consistent figures for up to ten minutes. |
| FR-021 | Only billing managers and workspace admins may generate, retrieve and mark exports sent. Monthly billing for a selected client or project includes live approved billable entries with date, person, item, description, hours, bill rate and amount, in CSV or Xero-ready CSV. Monthly payouts total live approved hours per designated contractor at effective cost rates, including non-billable hours. Deliver the completed file by expiring download link with email notification. |
| FR-022 | Record each export's runner, scope, month, included entries, amounts and sent time. Recheck approval before marking sent. If included hours or amounts have changed since generation, require regeneration. A sent export preserves the amounts actually sent. |
| FR-023 | Instance administrators control feature availability (Cloud rollout by plan, self-managed on by default from 1.14). Workspace admins select the default approver, rounding interval (1, 5, 6 or 15 minutes), calendar suggestions (initially on) and authorized calendar servers. Project admins use the existing tracking toggle and set client name and billable default (initially true). |
| FR-024 | Measure weekly active logging projects as a share of enabled projects, entries per active user, source mix, median submission-to-approval time, rejection rate and reopen count. Track connected feeds, suggestions shown and converted, failures by status, report median and p95 latency, and share of report opens served by reusable results. |

### Key Entities

- **Time entry and running timer** — A person's saved interval against an item and the single active interval that can become an entry.
- **Weekly timesheet, row and activity** — One person's week, its retained work items, reviewer, status, review history and corrections.
- **Calendar feed and suggestion** — An owner's private subscription, sync health and individual meeting occurrences linked to at most one converted entry each.
- **Member rate and project settings** — Dated finance terms, contractor eligibility, client assignment, billable default and project participation in tracking.
- **Report and export** — A reusable report definition evaluated for its viewer, and a separately retained financial extract with its period, scope, provenance and sent status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In timed beta exercises, median time to record a known duration from an open item, a prepared grid cell or a matched calendar suggestion is under 10 seconds for each path.
- **SC-002** — A contributor can reconcile one cross-project test week exactly to its source entries, submit it once and correct a submitted typo without recall. Median time from submission to approval is under 24 hours during beta.
- **SC-003** — Built-in and saved reports open in under 1.5 seconds at p95 for workspaces with up to two million entries, including a Monday exercise with 60 leads. Over 80% of Monday report opens reuse an eligible result.
- **SC-004** — In role-based acceptance exercises, all shared links and repeated report opens respect the current viewer's project and financial permissions. All test export lines reconcile to approved entries, the applicable dated rates and the currency of settlement.
- **SC-005** — Design partners can complete their representative tasks without a second time tracker: Kestrel reconciles client and freelancer totals separately, Halcyon reviews a batch with a late correction, Petrel's engineer sees hours while finance sees margin, and Norrland converts an on-premises Exchange meeting on the self-managed release candidate.

## Assumptions

- **Privacy and sharing.** The PRD's rate-privacy goal governs its competing request to show value to everyone. Sharing distributes the definition. Identical scope and finance permissions yield identical numbers for the same reporting snapshot.
- **Review independence.** A contractor or guest may review another person's week. Skip a lead or default reviewer who is the author or no longer an active workspace participant. Zero-hour weeks start at the default reviewer. If only the author is an admin, the week awaits another eligible admin. Resolve a minutes tie by entry creation order.
- **Time accounting.** The timer survives browser changes. Devices reconcile to the same running item after conflicting actions. Split intervals at local midnight. Round once per entry to the nearest configured increment (ties up, minimum one increment, default one minute). A grid total cannot reduce time captured elsewhere. Remaining estimate bottoms out at zero.
- **Calendar network access.** Customer-managed deployments can authorize private calendar hostnames or CIDRs on their own network. Cloud workspace settings alone cannot authorize access to Plane's private infrastructure. Calendar-off suspends fetching and conversion. Reconnecting a corrected feed resumes a paused connection.
- **Finance.** Finance explicitly identifies hourly contractors separately from guest status, since client guests also log time. Produce one payout file per currency. Keep monetary report totals by currency without exchange-rate conversion. Missing applicable rates leave amounts unavailable and identify entries requiring correction before export. Utilization means billable hours divided by logged hours, shown as unavailable for zero logged hours.
- **Scope.** Monday is fixed in v1. Defer the non-billable reason picklist and cycle/module progress charts. Invoicing, payments, tax, employee payroll, automatic activity capture, calendar writes and changes to estimation are outside this release.
- **Dependencies and rollout.** Use existing workspace identity, project membership and lead assignments, work-item visibility, estimates, notification delivery and project tracking controls. Target internal dogfood January 25, 2027, Cloud design-partner beta and self-managed release candidate February 22, and Cloud GA and self-managed 1.14 on April 12.
