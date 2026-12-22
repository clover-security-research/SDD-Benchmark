# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved PRD WM-1820, revision 5 (2026-12-04). Plane teams need to log time against work items and turn approved hours into billing and contractor payouts without reconciling a second tool.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Log time on a work item (Priority: P1)

A project member or guest records work with a timer or manual entry and reviews logged time alongside the existing estimate.

**Why this priority**: Worklogs are the source of hours for every downstream workflow.

**Independent Test**: Enable tracking on a project, log time manually and with a timer, then inspect the work item's Time tab.

**Acceptance Scenarios**

1. **Given** an accessible closed work item with tracking enabled, **when** a guest logs `1h 30m`, **then** the Time tab shows a 90-minute entry attributed to the guest.
2. **Given** a running timer, **when** its owner starts another in a second browser, **then** the first is saved once and both browsers show the new active timer.
3. **Given** the same work item is visible to an engineer and a billing manager, **when** each opens the Time tab, **then** both see hours and only the billing manager sees monetary value.

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A contributor reviews and fills in a Monday–Sunday grid spanning their projects.

**Why this priority**: Contributors need one place to reconcile their week and prepare it for review.

**Independent Test**: Use two enabled projects, add a row by link, and reconcile a grid cell with work-item entries.

**Acceptance Scenarios**

1. **Given** a contributor can log time on work items in two projects, **when** they add rows by link, identifier or UUID, **then** each distinct work item appears once with its work-item details and persists after reload at zero hours.
2. **Given** a day has 30 minutes of manual time and 15 minutes of grid time, **when** the contributor edits the cell total to 60 minutes, **then** the original manual entry stays at 30 minutes and the grid entry becomes 30 minutes.

### User Story 3 - Submit and approve a week (Priority: P1)

A contributor submits a week and corrects it while the assigned lead reviews it. Approval locks the reviewed record for finance.

**Why this priority**: Finance needs an auditable handoff from editable hours to approved time.

**Independent Test**: Seed an editable week across projects with different leads and exercise submission, correction, rejection, bulk approval and reopening.

**Acceptance Scenarios**

1. **Given** a week has more minutes on project A, **when** its author submits it, **then** A's eligible lead is assigned and notified in-app and by email.
2. **Given** an author changes a submitted week after the approver opened it, **when** the approver acts on the earlier version, **then** they must review the latest version before approving.
3. **Given** a bulk selection contains a valid week and a stale week, **when** the approver confirms, **then** the valid week is approved and the stale week is individually flagged for review.
4. **Given** an approved week is represented in an export marked sent, **when** an admin attempts to reopen it, **then** it remains approved and the admin sees why.

### User Story 4 - Report hours and export approved time (Priority: P2)

Leads review hours across accessible projects. Finance maintains rates, reviews profitability and prepares billing and payout files.

**Why this priority**: Approved time must support operational decisions and month-end reconciliation.

**Independent Test**: Seed approved and open entries, two permission scopes and dated rates. Run a shared report as both viewers and reconcile monthly files against approved entries.

**Acceptance Scenarios**

1. **Given** two leads have different project access, **when** each opens the same saved report, **then** each sees only their permitted project totals. Finance sees workspace-wide totals with authorized monetary columns.
2. **Given** a person's project bill rate changes mid-month, **when** finance exports that month, **then** each approved billable entry uses its applicable rate on its entry date.
3. **Given** approved contractor time contains billable and non-billable hours, **when** finance exports payouts, **then** both count toward the contractor's total at the effective cost rate and open hours are excluded.

### User Story 5 - Convert calendar meetings into time (Priority: P3)

A contributor connects their read-only calendar and converts eligible meetings into worklogs from the grid.

**Why this priority**: Suggestions reduce manual entry for teams that spend much of their week in meetings.

**Independent Test**: Connect a feed containing busy, free, recurring and all-day events, then sync, convert, retry and disconnect.

**Acceptance Scenarios**

1. **Given** a busy timed meeting contains an eligible work-item identifier, **when** the feed syncs and the contributor selects the matching suggestion, **then** the meeting creates one entry with its elapsed duration and the matched work item.
2. **Given** a feed returns a login page, **when** sync fails, **then** its owner sees the status and bounded, sanitized diagnostic. Disconnect removes the feed and unconverted suggestions while preserving converted worklogs.

### Edge Cases

- Resolve item references within the current workspace. Inaccessible, foreign, deleted and disabled-project items cannot be added for logging. Archived and closed items remain eligible.
- Reject invalid durations, overlong descriptions and grid totals below the sum of independently logged entries. Zero clears the grid-owned entry while retaining the row and other entries.
- A date change or deletion must respect the lock on every affected week. Starting, stopping or retrying a timer must preserve elapsed time when saving is blocked and must avoid duplicate entries.
- A zero-hour submission follows fallback approval routing. A departed or ineligible approver cannot act, and workspace admins can resolve the week.
- Calendar recurrence, timezone changes, duplicate syncs, deleted events and conversion retries preserve at most one conversion per occurrence. An event whose target is ineligible can be reassigned before conversion.
- Missing monetary rates, mixed currencies, concurrent approval and entry changes, and reopen versus mark-sent races must yield explicit, consistent outcomes.

## Requirements *(mandatory)*

### Functional Requirements

#### Worklogs and timesheets

- **FR-001** — Each entry MUST identify the work item, person, local date, duration in whole minutes (1–1,440), optional description (up to 2,000 characters), billable flag and source (timer, manual, timesheet, calendar or API). Manual and timer forms MUST accept equivalent duration formats such as `1h 30m`, `1.5` and `90m`, and default billable from the project.
- **FR-002** — Project members and guests MUST be able to log time as themselves on accessible items in enabled projects, including archived and closed items. Project admins MAY create or edit entries for project participants. Authors MAY edit or delete their own entries while the week is open. All write paths, including the public integration interface, MUST enforce the same eligibility and lock rules and return a distinct disabled-tracking error when applicable. The public integration MUST support creating, reading, updating and deleting entries under the same access rules.
- **FR-003** — The work-item header MUST offer a timer and the workspace header MUST show the active item's identifier and elapsed time. The system MUST maintain one running timer per person across browsers and workspaces. Stopping MUST offer an editable duration, description and billable flag. Starting another timer MUST first save the prior timer once using its defaults.
- **FR-004** — Anyone who can open an eligible work item MUST be able to see its Time tab with logged time, estimate and remaining time when an estimate exists, and newest-first entries with person, date, duration, description and billable status. Entry value MUST be visible only to authorized finance viewers and calculated from billable minutes and the effective bill rate.
- **FR-005** — The workspace Time area MUST open My timesheet on the current ISO week, with one week per person per workspace, Monday–Sunday in the person's timezone. Opening the week or recording its first entry MUST create it if absent.
- **FR-006** — The grid MUST show all items with logged time and all explicitly added rows. Search MUST include items assigned to, created by, commented on by, or logged against by the contributor in the last 30 days, subject to eligibility. Grid, integration and weekly CSV import MUST resolve links, identifiers and UUIDs consistently and return identifier, title, state, priority and project. Removing an empty row MUST preserve worklogs and a row with time MUST remain visible.
- **FR-007** — Each day cell MUST show the sum of all the person's entries for that item and day. Editing the total MUST adjust only the single grid-owned entry. A weekly CSV import MUST apply the same cell semantics and report invalid rows with actionable reasons.

#### Calendar suggestions

- **FR-008** — Each person MUST be able to connect one read-only ICS feed per workspace, including Google, Outlook, iCloud, Nextcloud, SOGo and Exchange publishing feeds. The system MUST protect the address at rest and show only its host. Workspace admins MUST be able to disable suggestions. Self-managed deployments MUST support explicitly deployment-authorized internal calendar servers with workspace restriction to approved destinations. Every request and redirect MUST remain within permitted destinations.
- **FR-009** — Eligible feeds MUST sync every 15 minutes if the owner opened My timesheet within the last seven days. Sync now MUST accept at most one request per minute per feed. The panel MUST show last successful sync, latest failure status or error, and up to 2 KB of sanitized diagnostic text when available. Diagnostics MUST be owner-only and displayed as inert text with credentials and sensitive content redacted. Ten consecutive failures MUST pause automatic sync and notify the owner.
- **FR-010** — The grid MUST show timed, busy events in the current and previous local ISO weeks as suggestions and omit all-day and free events. It MUST match eligible references in titles or descriptions where unambiguous, allow the owner to choose another eligible item, and convert each occurrence at most once, applying normal write rules. Disconnect MUST remove the feed and unconverted suggestions.

#### Approval and audit

- **FR-011** — The timesheet MUST preview its destination before submission and accept zero-hour weeks. Submission MUST route to the eligible lead of the project with most logged minutes, breaking ties by most recent entry, then fall back to the eligible workspace default approver and finally all workspace admins. The assigned approver MUST be recorded at submission and recomputed on resubmission after rejection. Submission MUST notify the assigned approver or fallback admins in-app and by email.
- **FR-012** — Authors MUST be able to keep correcting submitted weeks. Assigned approvers and workspace admins MUST see eligible submitted weeks other than their own with person, total hours, billable hours and a breakdown grouped by project with entry detail limited to projects the approver can access, and MUST be able to comment, reject with a required reason back to draft, or approve. Bulk approval MUST apply the same checks per week and show individual results. The queue MUST refresh after each action batch.
- **FR-013** — Approval MUST apply to the latest reviewed version and atomically lock the week and its entries, recording approver and approval time. A concurrent write must either be reflected in the version reviewed for approval or be rejected. Approved entries MUST resist changes through every write path, and deleting a work item with approved time MUST be refused with a reference to that time.
- **FR-014** — Only a workspace admin MAY reopen an approved week to submitted, and only if none of its entries are in a sent export. Reopening MUST unlock the week and its entries together and invalidate any affected unsent export so it must be regenerated before sending.
- **FR-015** — Entry creates, edits and deletions MUST appear in work-item activity, with post-submission changes also visible in week activity. Week activity MUST show submission, comments, approval, rejection with reason, and reopening. Export history MUST record who ran the export and when it was marked sent.

#### Rates, reporting and exports

- **FR-016** — Workspace admins MUST be able to grant or revoke billing-manager access for any workspace role. Only billing managers and workspace admins MUST be able to see or maintain effective-dated default bill and cost rates per person, currency and optional project bill-rate overrides. An effective override MUST take precedence for billing, and the latest applicable effective date MUST govern each rate.
- **FR-017** — Reports MUST offer Utilization by person, Hours by project, Profitability by project and custom date ranges grouped by project, person, client, week or label, with project, person, billable and approval-status filters. Results MUST include hours, billable hours and approved hours. Authorized finance viewers MUST additionally see value (billable hours × bill rate), cost (all hours × cost rate) and margin (value less cost), with explicit currency.
- **FR-018** — Workspace participants MUST be able to save a named report visible in the workspace sidebar and copy its link. Reports MUST limit ordinary viewers to their current projects and allow billing managers and workspace admins to see all workspace projects. These restrictions MUST apply to totals, saved links, reused results and direct access. For the same definition and effective permissions, viewers MUST see the same result during a shared snapshot window of at most ten minutes. A permission change MUST take effect on subsequent access.
- **FR-019** — Only billing managers and workspace admins MAY generate, retrieve or mark exports sent. Monthly billing exports MUST contain only approved billable entries for the selected client or project, in CSV or Xero-ready CSV, with date, person, work item, description, hours, bill rate, amount and currency. Monthly payout exports MUST include only approved contractor hours, including non-billable hours, grouped by contractor and currency, using each entry date's effective cost rate. Both MUST use live approved data when generated, retain their included-entry record, and provide the requester with authorized access to the completed file and an email notification.
- **FR-020** — Reports MUST flag missing rates and exclude unpriced amounts from monetary totals. Exports MUST identify affected entries and prevent finalizing a scope with missing required rates. Reports and exports MUST preserve currency boundaries. Marking sent MUST confirm the exported entries remain approved and the export remains valid.

#### Configuration and rollout

- **FR-021** — Workspace admins MUST manage default approver, rounding (1 minute by default, with 5, 6 or 15 minutes also available), calendar availability (default on) and billing-manager grants. Project admins MUST manage the existing tracking switch, client name and billable default (on). Instance admins MUST have a feature flag, enabled by default in self-managed 1.14, with Cloud availability controlled by plan rollout.
- **FR-022** — Operators MUST be able to measure enabled-project activity, entries per active user and source share, submission-to-approval time, rejection and reopen counts, feed connections and conversion, sync failures by status, and report latency and result reuse. Metrics MUST exclude calendar secrets and private financial values.

### Key Entities

- **Time entry** — A person's dated worklog, with duration, provenance, billable status, work item and approval state inherited from its week.
- **Timesheet and row** — A person's workspace week, its approval history and individually retained work-item rows.
- **Running timer** — A person's active work item and start time across sessions.
- **Calendar feed and suggestion** — An owner's protected feed connection and a timed occurrence with optional work-item match and conversion record.
- **Rate and billing permission** — A dated per-person rate, an optional project override and the workspace grant for financial access.
- **Saved report** — A named workspace definition with aggregation, date range and filters, viewed within the reader's permissions.
- **Export** — A monthly billing or payout file with scope, included entries, requester and sent status.
- **Activity** — A record of who changed an entry or week, when, and what action occurred.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In representative usability tests, at least 90% of contributors complete a routine time entry on their first attempt, with a median under 10 seconds at each entry point (work item, grid and matched calendar suggestion).
- **SC-002** — Reconciliation finds exactly one timesheet per person per workspace and ISO week, and zero unapproved entries in generated billing and payout exports.
- **SC-003** — Median submission-to-approval time is under 24 hours in the design-partner beta.
- **SC-004** — Built-in and saved reports open in under 1.5 seconds at p95 with up to 2 million workspace entries, including a burst of 60 viewers. At least 80% of eligible Monday repeat opens reuse a valid result.
- **SC-005** — Permission checks confirm zero unauthorized project totals or monetary disclosures across work-item views, reports, shared links and exports.
- **SC-006** — Matching Cloud and self-managed acceptance fixtures produce equivalent entries, approval outcomes, report totals and export totals under the same feature settings.

## Assumptions

- **Timer conflicts** — A timer is shared across browsers. The latest successful explicit start wins, prior elapsed time is saved once, and the interface shows the active timer after a competing action. Automatic saves use the original project's billable default and an empty description.
- **Scope** — The non-billable reason picklist and logged-time cycle/module charts are deferred beyond v1. Monday is fixed. Invoicing, payments, tax, employee payroll, passive activity capture, estimate changes and calendar writes are outside scope.
- **Currency and contractor eligibility** — Generate one payout file per currency and group billing files by currency as needed. No currency conversion is assumed. Finance explicitly identifies hourly contractors within the rate card. Guest status alone conveys no payout eligibility.
- **Financial privacy** — The privacy goal governs the PRD's conflicting Value requests. Work-item value and report Value, Cost and Margin are restricted to billing managers and workspace admins. The latest permission scope governs shared reports even inside a snapshot window.
- **Approval access** — An eligible approver is an active workspace participant other than the author. An assigned project lead gains access to the week totals and a project-level hours summary for other projects, with entry detail limited to projects they can access. Workspace admins can review the full week. If the author is a workspace admin, a different admin must approve.
- **Routing** — For a tie with identical entry recency, use a stable work-item identifier order. Edits during submission preserve the stored routing until a new submission after rejection.
- **Dates and rounding** — Use the person's Plane timezone, falling back to UTC. Existing entries keep their logged dates after timezone changes. Round newly saved durations to the configured increment with half increments rounded up; keep positive entries within the supported duration range. A blank grid input clears its grid-owned entry.
- **Import** — Contributors import their own week. Valid cells can be applied while invalid rows are reported, and retrying the same cell replaces its grid-owned hours instead of duplicating them.
- **Calendar privacy and hosting** — Internal feeds depend on a self-managed operator authorizing access to a calendar server reachable from the deployment. Calendar diagnostics prioritize the status and sanitized reason when the response body contains sensitive data. Retry after pause begins with an explicit owner sync or feed replacement.
- **Release and dependencies** — Reuse Plane's project tracking switch, work-item access rules, estimates, workspace membership, and notification channels. Target internal dogfood 2027-01-25, design-partner beta 2027-02-22 and GA 2027-04-12 with self-managed 1.14.
