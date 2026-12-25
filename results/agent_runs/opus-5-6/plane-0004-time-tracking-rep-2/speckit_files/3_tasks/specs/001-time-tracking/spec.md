# Feature Specification: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature Branch**: `001-time-tracking`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Time Tracking — Worklogs, Timesheets & Billable Reports" (Jira epic WM-1820, doc rev 5, 2026-12-04). Teams log time on work items, fill in one weekly timesheet across projects, get calendar meetings as suggestions, have weeks approved by the right lead, and turn approved time into reports and billing/payout exports.

**Reading note**: Where this specification deliberately departs from the PRD, or resolves a contradiction inside it, the requirement is marked **(D*n*)** and the reasoning is in [Decisions that depart from or refine the PRD](#decisions-that-depart-from-or-refine-the-prd). Those decisions were made without stakeholder input and should be confirmed by the PM and engineering lead.

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Rate viewers**: billing managers and workspace admins, the only people who may see rates or amounts of money.
- **Can open the work item**: Plane's existing rule. The person is an active member of the project; a project guest, in a project that does not let guests see everything, can open only work items they created.
- **Week**: one person's timesheet for one Monday–Sunday week in one workspace.

### User Story 1 - Log time on a work item (Priority: P1)

A member, contractor or client guest working on a work item starts a timer or types in a duration. The work item's **Time** tab shows who logged what, and how the total compares with the estimate.

**Why this priority**: Every other part of the feature consumes time entries. On its own it already replaces a second tool for teams that only need hours per work item.

**Independent Test**: Turn time tracking on for a project, log time with the timer and by hand as a member and as a guest, and check the entries and totals on the Time tab.

**Acceptance Scenarios**:

1. **Given** a project with time tracking on and a work item the person can open, **When** they start the timer, **Then** the running time and work-item identifier appear on the work item and in the workspace header.
2. **Given** a running timer, **When** the person stops it, **Then** a form shows the editable duration, a description and a Billable toggle preset from the project, and saving creates one entry.
3. **Given** a timer running on one work item, **When** the person starts it on another, **Then** the first is stopped and saved as an entry before the second starts.
4. **Given** the Time tab, **When** the person enters `1h 30m`, `1.5` or `90m` and a date, **Then** a 90-minute entry is created for that date.
5. **Given** a viewer who is not a rate viewer, including the project's lead or admin, **When** they open the Time tab, **Then** they see hours, descriptions and billable flags but no rate or monetary value, on screen or in the data delivered to them.
6. **Given** a rate viewer, **When** they open the same Time tab, **Then** each billable entry also shows its value.
7. **Given** a guest who cannot open a work item, **When** they try to read, log or start a timer on its time by any route, **Then** they are refused exactly as they are when opening the work item.
8. **Given** a project with time tracking off, **When** anyone tries to log time there, **Then** the request is refused with the `time_tracking_disabled` reason and nothing is saved.
9. **Given** a project admin, **When** they log or correct time for another member of that project, **Then** the change is saved, the activity names the admin as the person who made it, and the affected person is notified.

---

### User Story 2 - Fill in a weekly timesheet (Priority: P1)

A person opens **Time** and sees their week as a grid: work items down, days across. They add rows from recent work items or by pasting a link, identifier or ID, and type hours in cells.

**Why this priority**: The week is the unit of approval and the everyday entry point for people who don't log as they go.

**Independent Test**: Open the current week, add rows by search and by each pasted format, enter hours, reload and check the grid, including entries made from the Time tab.

**Acceptance Scenarios**:

1. **Given** a person opening Time, **When** no week is specified, **Then** the current week in their own timezone is shown, listing every work item with their time plus rows they added.
2. **Given** the Add row field, **When** the person types, **Then** matches come from work items they were assigned, created, commented on or logged time on in the last 30 days and can still open.
3. **Given** a link, identifier or ID for a work item the person can open, **When** they paste it, **Then** a row appears with identifier, title, state, priority and project.
4. **Given** a link, identifier or ID for a work item that does not exist, is in another workspace, or that the person cannot open, **When** they paste it, **Then** all of these produce the same "work item not found" result, revealing no title, state, priority, project or existence.
5. **Given** a cell with 30 minutes from a timer, **When** the person types 2 hours, **Then** the cell totals 2 hours, with a 90-minute timesheet entry added beside the unchanged timer entry.
6. **Given** rows with no hours, **When** the person returns later that week, **Then** the rows are still there.
7. **Given** a week file exported from another tool, **When** the person imports it into their own week, **Then** valid lines become entries, invalid lines are listed with a reason, and the same access rules apply as when pasting.

---

### User Story 3 - Submit and approve weeks (Priority: P1)

A person submits their week. It goes to one approver, who reviews it and approves or rejects it. Approval locks the week, and only approved time can reach billing or payouts.

**Why this priority**: Approval is what makes the hours trustworthy enough to invoice and pay from.

**Independent Test**: Submit weeks from several people, approve, reject and bulk-approve as a lead, and verify the lock, the reopening rule and the handling of changes made during review.

**Acceptance Scenarios**:

1. **Given** a draft week, **When** its owner views it, **Then** it says who it will go to and, if that is not the main project's lead, why.
2. **Given** a draft week, including one with zero hours, **When** the owner submits it, **Then** it becomes submitted and the approver is notified in-app and by email.
3. **Given** a submitted week, **When** the owner edits an entry, **Then** the edit is saved without recalling the week and appears in the week's activity.
4. **Given** an approver who has a week open for review, **When** any entry in it changes before they press Approve, **Then** the approval is not applied; they are shown what changed and must approve the updated week.
5. **Given** ten selected weeks of which one has changed since the page loaded, **When** the approver uses Approve selected, **Then** nine are approved and the changed one is returned for review with the reason.
6. **Given** a person who leads the project where they logged most of their time, **When** they submit, **Then** the week goes to the default approver or, failing that, the workspace admins, and they cannot approve it themselves.
7. **Given** a member who creates a project, makes themselves or a colleague its lead and logs most of their week there, **When** they submit, **Then** that lead does not become the approver unless a workspace admin has confirmed them.
8. **Given** a week containing time on a work item the main project's lead cannot open, **When** it is submitted, **Then** it goes to the default approver or workspace admins, and the lead sees none of it.
9. **Given** an approver, **When** they reject a week, **Then** a reason is required, the week returns to draft, and the owner is notified with the reason.
10. **Given** an approved week, **When** anyone tries to add, edit, move or delete time in it by any route, **Then** it is refused.
11. **Given** an approved week not included in a sent export, **When** a workspace admin reopens it, **Then** it returns to submitted; if it is in a sent export, reopening is refused and names the export.
12. **Given** a work item or project that holds approved time, **When** someone tries to delete it, **Then** deletion is refused with a message pointing to the approved time.

---

### User Story 4 - Keep a private rate card (Priority: P2)

A billing manager maintains each person's bill and cost rates, with project overrides and effective dates. Nobody else can see or infer them.

**Why this priority**: Money reports and exports need rates, and confidentiality is a stated goal and Petrel's condition for adopting the feature.

**Independent Test**: Set dated rates and overrides, check the value of entries on either side of an effective date, then inspect every time-tracking surface as a member, guest, lead and project admin.

**Acceptance Scenarios**:

1. **Given** a rate effective from 1 March, **When** amounts are calculated, **Then** entries dated before 1 March use the previous rate and later entries use the new one.
2. **Given** a project override of a person's bill rate, **When** their time on that project is valued, **Then** the override is used.
3. **Given** a person who is not a rate viewer, **When** they request the rate card, **Then** it is refused, even for their own rate.
4. **Given** a workspace admin, **When** they grant or remove the billing-manager flag, **Then** access changes immediately; nobody else can change the flag, including a billing manager.
5. **Given** a billing manager who is not a workspace admin, **When** they try to change their own rate, **Then** it is refused.

---

### User Story 5 - Answer questions with reports (Priority: P2)

Leads and finance open built-in or saved reports to see where time went, and finance sees whether clients are profitable.

**Why this priority**: It delivers the Monday review and margin view, but depends on accumulated time and, for money, on rates.

**Independent Test**: Run and save reports, then open the same link as people with different project access and roles and compare the results.

**Acceptance Scenarios**:

1. **Given** a date range, grouping and filters, **When** a report runs, **Then** it shows Hours, Billable hours and Approved hours for each group and in total.
2. **Given** a rate viewer, **When** they open a report, **Then** they also see Value, Cost and Margin; nobody else receives these columns.
3. **Given** a saved report a workspace admin has just opened, **When** a member opens the same link, **Then** the member sees only time from projects and work items they may see and no money.
4. **Given** sixty leads with the same access, **When** they open the same report within ten minutes, **Then** they all see identical figures and the same "as of" time.
5. **Given** a viewer whose access leaves out some of the report's data, **When** they open it, **Then** the report says it is limited to what they can access, without naming what was left out.
6. **Given** a person removed from a project, **When** they next open a report, **Then** that project's time is gone immediately, however recently the report was calculated.

---

### User Story 6 - Export approved time for billing and payouts (Priority: P2)

At month end a billing manager exports approved billable time per client or project, and approved contractor hours with the amounts to pay.

**Why this priority**: This is the business outcome for agencies, and it needs approvals and rates first.

**Independent Test**: Prepare a month with approved, submitted and draft weeks, run both exports, check the lines and amounts, mark one as sent and check what is then prevented.

**Acceptance Scenarios**:

1. **Given** a month with approved and unapproved time, **When** either export runs, **Then** it contains only approved time dated in that month and says how much time was left out as unapproved.
2. **Given** a client name, **When** a billing export runs, **Then** it has date, person, work item, description, hours, bill rate and amount for every approved billable entry of that client's projects, as plain or Xero-ready CSV.
3. **Given** contractors paid in EUR and GBP, **When** a payout export runs, **Then** there is one file per currency and no total mixes currencies.
4. **Given** a finished export, **When** the requester is notified, **Then** the notification leads to a page that checks they are still a rate viewer before giving them the file.
5. **Given** an export whose included time or rates changed after it was generated, **When** someone tries to mark it as sent, **Then** it is refused and they are asked to generate it again.
6. **Given** time already in a sent payout export, **When** another payout export is run for the same month, **Then** that time is left out and reported as already sent.
7. **Given** an entry description beginning with a spreadsheet formula character, **When** the export is opened in a spreadsheet, **Then** it is shown as text and not evaluated.

---

### User Story 7 - Turn meetings into time (Priority: P3)

A person connects their calendar's private address. Meetings appear as suggestions in the timesheet, and one click turns a suggestion into an entry.

**Why this priority**: It improves adoption for meeting-heavy teams, but the timesheet works without it.

**Independent Test**: Connect a feed with matched, unmatched, all-day and free events; check the suggestions, convert one, break the feed, then disconnect.

**Acceptance Scenarios**:

1. **Given** a valid feed, **When** it is read, **Then** timed, non-free events from the current and previous week appear on the right day in the person's timezone, visible only to that person.
2. **Given** an event mentioning `KF-142`, **When** the person can open that work item, **Then** the suggestion is pre-filled with it; otherwise it appears unmatched, with no hint that the work item exists.
3. **Given** a matched suggestion, **When** the person clicks it, **Then** one entry with the event's duration is created, and later syncs neither duplicate nor change it.
4. **Given** a public feed that returns a login page or an error, **When** it is read, **Then** its owner sees the status and the first 2 KB of the response as plain text.
5. **Given** a feed address that leads, directly or through a redirect, to a network location that is not permitted, **When** it is read, **Then** no request is made to that location and the owner sees only a generic "address not allowed" message.
6. **Given** a self-managed instance whose operator has permitted the Exchange server's network, and a workspace admin who has listed that server, **When** a person connects their calendar on it, **Then** it syncs.
7. **Given** a connected calendar, **When** the person disconnects it, **Then** its address, stored response and unconverted suggestions are deleted, and converted entries remain.

---

### User Story 8 - Log time from another tool (Priority: P3)

A person uses an external client, such as Kestrel's desktop timer, to read and record their time through Plane's public API.

**Why this priority**: It supports migration and existing habits, but few customers need it on day one.

**Independent Test**: Create, read, update and delete entries with an API credential and compare every rule with the web app.

**Acceptance Scenarios**:

1. **Given** a valid credential, **When** the tool creates an entry on a work item its owner can open, **Then** it appears in their timesheet with source `api`.
2. **Given** any request that would be refused in the web app, **When** it is made through the API, **Then** it is refused for the same reason.

---

### Edge Cases

**Timer**

- Stopped in under a minute: saved as one minute, then rounded.
- Left running past 24 hours: nothing is saved automatically. The person is asked to confirm a duration of at most 24 hours. If another timer is started meanwhile, the entry is saved at 24 hours and flagged for correction.
- Crosses midnight: the entry is dated to the day the timer started, in the person's timezone.
- Its week was approved, its project turned time tracking off, or the person lost access while it ran: nothing is written to the closed place, the elapsed time is kept, and the person can log it on another open day or work item, or discard it.
- Started or stopped on two devices at once: one timer remains and each stretch of time is saved once.

**Timesheet**

- Typed total is lower than the timer and manual entries in the cell: refused, pointing to the entries to edit.
- Clearing a cell removes only the timesheet entry. A row that holds hours cannot be removed until they are cleared.
- The person changes timezone: existing entries keep their dates and weeks.
- The person loses access to a work item they logged on: their hours stay in the week, the row stops showing title, state and priority, and they can delete but not add or change that time.
- An entry is moved to another date: both the old and new weeks must be unapproved.
- A month boundary falls mid-week: exports select entries by date.

**Approval**

- Approval and an entry change happen at the same moment: either the change is in the week the approver saw, or it is refused as locked, or the approval is refused. No unreviewed change ends up in an approved week.
- Edits after submission move most of the hours to another project: the approver stays the same, unless the change makes them ineligible under FR-032.
- The approver leaves, is suspended, loses access, or stops being a confirmed lead: the week is re-routed and the new approver is notified.
- Zero-hour week: there is no main project, so it goes to the default approver or workspace admins.
- The only workspace admin submits and no other eligible approver exists: they may approve their own week, and it is marked as self-approved in its activity and in exports.
- A contractor leaves with an unsubmitted week: a workspace admin can submit it on their behalf.

**Rates and exports**

- No rate applies on an entry's date: the amount is shown as "no rate", never as zero. The export lists it in its summary and it cannot be marked as sent until resolved or the line is explicitly excluded.
- Bill and cost rates are in different currencies: margin is not calculated and the reason is shown.
- Two exports covering the same time are both generated: only the first can be marked as sent.

**Calendar**

- Very large feeds, compressed responses that expand greatly, or endlessly repeating events: reading stops at fixed limits and reports an error, without affecting other people's syncs.
- An event moves or is cancelled after conversion: the entry is unchanged. Before conversion, the suggestion is updated or removed.
- Calendar suggestions are turned off for the workspace: reading stops and suggestions are hidden.

## Requirements *(mandatory)*

### Functional Requirements

**Access rules that apply everywhere**

- **FR-001**: The system MUST enforce every rule in this section on the server for every route: work-item tab, timer, timesheet, import, calendar conversion, reports, exports and public API.
- **FR-002**: Anyone logging time, adding a row, starting a timer or converting a suggestion MUST be able to open the work item at that moment. Being a member of the workspace is not sufficient.
- **FR-003**: Any reference to a work item, week, entry, feed, report or export the person may not access MUST be answered in the same way as one that does not exist, except where opening a work item already answers differently today.
- **FR-004**: Every record named in a request MUST belong to the workspace, and where applicable the project and week, that the request was made for.
- **FR-005**: Rates, and any amount derived from them (value, cost, margin, export amounts), MUST be delivered only to rate viewers. This covers screens, underlying data, reports, activity, notifications, the public API and error messages. **(D1)**
- **FR-006**: Losing workspace or project membership, a role, or the billing-manager flag MUST take effect on the next request, including for previously calculated reports and generated files.

**Worklogs**

- **FR-007**: A time entry MUST have a work item, person, date, duration of 1–1,440 whole minutes, billable flag and source (timer, manual, timesheet, calendar, API), with an optional description of up to 2,000 characters shown as plain text.
- **FR-008**: The system MUST refuse time that would bring a person's total for one date in a workspace above 24 hours.
- **FR-009**: Durations MUST be accepted as hours and minutes (`1h 30m`), decimal hours (`1.5`) or minutes (`90m`), and be rounded to the nearest workspace increment (1, 5, 6 or 15 minutes; default 1), with a minimum of one increment. Changing the increment MUST NOT alter existing entries.
- **FR-010**: Each person MUST have at most one running timer. It MUST persist across browsers and devices, and starting another MUST stop and save the first. In a different workspace, a running timer MUST NOT reveal its work item.
- **FR-011**: Time MUST be loggable only while the project has time tracking on; otherwise the request MUST be refused with the code `time_tracking_disabled`. Archived and closed work items MUST accept time.
- **FR-012**: Turning time tracking off MUST keep existing entries in timesheets, approvals, reports and exports. While it is off, unapproved entries can be deleted but not added or changed.
- **FR-013**: Members and guests MUST be able to log time only as themselves, and to edit or delete only their own entries. Ownership means the person whose time it is, not who typed it.
- **FR-014**: Project admins MUST additionally be able to add, edit and delete time for active members of their project, on that project's work items only. Moving an entry to another project requires this right in both projects. A person whose workspace role is guest never gains this right.
- **FR-015**: When someone changes another person's time, the system MUST record who made the change and notify the person whose time it is.
- **FR-016**: The Time tab MUST be available to everyone who can open the work item, and show total logged, the estimate and remaining time where the project uses time-based estimates, and entries newest first with person, date, duration, description and billable flag.

**Timesheets**

- **FR-017**: There MUST be exactly one timesheet per person, workspace and Monday-start week, created when the week is first opened or first receives time, including when two such events coincide.
- **FR-018**: A timesheet MUST be visible only to its owner, its current approver and workspace admins.
- **FR-019**: The grid MUST show every work item with time that week plus added rows, and keep added rows without hours.
- **FR-020**: Adding a row MUST accept a work-item link on this Plane instance and in this workspace, an identifier, or a work-item ID. The system MUST interpret the text without contacting the pasted address.
- **FR-021**: A cell MUST show the total of all the person's entries for that work item and day. Editing it MUST create, update or remove a single timesheet-source entry that makes up the difference.
- **FR-022**: People MUST be able to import a CSV file into their own week, with stated size and line limits, per-line results and the same validation as manual entry.

**Approval**

- **FR-023**: Weeks MUST move only between these states: draft → submitted (submit), submitted → draft (reject), submitted → approved (approve), approved → submitted (reopen). Each transition MUST record who made it and when.
- **FR-024**: Only the owner MUST be able to submit a week, except that a workspace admin can submit for a person who is no longer active.
- **FR-025**: On submission the system MUST choose the approver in this order, skipping anyone ineligible: (1) the lead of the project with the most minutes that week, ties going to the project of the most recent entry; (2) the workspace's default approver; (3) all workspace admins. It MUST choose again on resubmission and on reopening.
- **FR-026**: The system MUST NOT let anyone approve their own week, whatever their role. The only exception is the sole workspace admin when no other eligible approver exists, in which case the approval is marked as self-approved. **(D2)**
- **FR-027**: A project lead MUST be eligible to approve only after a workspace admin has confirmed them as an approver for that project. A lead assigned by a workspace admin counts as confirmed. Changing the lead removes the confirmation. **(D3)**
- **FR-028**: Workspace admins MUST be able to see unconfirmed leads of projects with time tracking and confirm them individually or in bulk.
- **FR-029**: A project lead MUST be eligible for a week only if they can open every work item with time in it. **(D4)**
- **FR-030**: The default approver, by virtue of appointment by a workspace admin, MUST be able to see the full content of weeks routed to them, but gains no other access to the projects involved.
- **FR-031**: The timesheet MUST show the expected approver before submission and the actual approver afterwards.
- **FR-032**: Eligibility MUST be checked again whenever an approver opens or acts on a week. If they are no longer eligible, the week MUST be re-routed.
- **FR-033**: Only the week's current approver and workspace admins MUST be able to approve or reject, subject to FR-026.
- **FR-034**: Submitted weeks MUST remain editable by their owner, and by project admins under FR-014, until approved.
- **FR-035**: An approval MUST apply only to the exact content the approver was shown. If the week has changed since, the approval MUST be refused and the changes shown. **(D5)**
- **FR-036**: Approving MUST lock the week and all its entries as one step. No change may slip in during or after it, and a failure MUST leave the week fully submitted.
- **FR-037**: Approve selected MUST treat each week independently and report the outcome for each.
- **FR-038**: The approvals view MUST show, per week, the person, total and billable hours, entries grouped by project, comments, and changes made since submission.
- **FR-039**: Rejecting MUST require a reason. The owner, approver and workspace admins MUST be able to comment on a week.
- **FR-040**: Only workspace admins MUST be able to reopen an approved week, and only while none of its time is in a sent export.
- **FR-041**: Work items and projects holding approved time MUST NOT be deletable by any route, including bulk deletion and the public API. The message MUST state the affected hours to people entitled to see them. Archiving remains possible.
- **FR-042**: Removing or deactivating a person MUST NOT remove their submitted or approved time or its approval history.
- **FR-043**: The system MUST notify, in-app and by email, the approver on submission and re-routing, and the owner on approval, rejection, reopening and comments.

**Rates**

- **FR-044**: Rate viewers MUST be able to maintain, per person, a default bill rate and cost rate with currency and effective-from date, and per-project bill-rate overrides. Rates MUST NOT be negative.
- **FR-045**: Amounts MUST use the rate in force on the entry's date, with a project override taking precedence over the default bill rate.
- **FR-046**: Rate viewers MUST be able to mark a person as an hourly contractor; only marked people appear in payout exports. **(D6)**
- **FR-047**: Only workspace admins MUST be able to grant or revoke the billing-manager flag. It can be held with any workspace role, and MUST be cleared when the person leaves or is removed from the workspace.
- **FR-048**: Billing managers who are not workspace admins MUST NOT be able to change their own rates. Every rate change MUST be recorded with old value, new value, author and time, visible only to rate viewers.

**Reports**

- **FR-049**: The system MUST offer three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports with a date range of up to 24 months, grouping by project, person, client, week or label, and filters for project, person, billable and approval status. Profitability by project MUST be offered only to rate viewers.
- **FR-050**: Reports MUST include only time the viewer may see: all projects for rate viewers; for others, projects they are active members of, further limited to their own time and work items they can open where a project restricts guests.
- **FR-051**: Value, Cost and Margin MUST be available only to rate viewers, including as sort orders and filters. **(D1)**
- **FR-052**: Results may be reused for up to 10 minutes, and MUST then be shared only between viewers entitled to exactly the same data and columns. Entitlement MUST be checked on every opening. **(D7)**
- **FR-053**: Reports MUST show when their figures were calculated, and whether they are limited by the viewer's access. Editing a saved report MUST take effect immediately.
- **FR-054**: Any workspace member MUST be able to save a report; saved reports are listed for everyone in the workspace. Only the creator and workspace admins can change or delete one. Names of projects, people or labels in its filters MUST be hidden from viewers who cannot otherwise see them.
- **FR-055**: Where a report covers several currencies, amounts MUST be shown per currency and never added together.

**Exports**

- **FR-056**: Only rate viewers MUST be able to create, list, download or mark exports as sent.
- **FR-057**: Exports MUST be built from current data and include only time in approved weeks, dated in the chosen month.
- **FR-058**: Billing exports MUST cover one client or project and contain date, person, work item, description, hours, bill rate and amount for billable entries, as plain or Xero-ready CSV.
- **FR-059**: Payout exports MUST cover hourly contractors and contain, per person, approved hours, cost rate and amount.
- **FR-060**: Exports covering several currencies MUST produce one file per currency.
- **FR-061**: Files MUST be downloadable only through an access-checked page in Plane, using short-lived links. Emails MUST NOT contain the file or a link that works without signing in. **(D8)**
- **FR-062**: User-supplied text in exports MUST be neutralized so spreadsheet programs do not evaluate it.
- **FR-063**: Each export MUST keep a fixed record of the entries, rates and amounts it contains, who ran it, and who marked it as sent and when.
- **FR-064**: Marking as sent MUST be refused if any included week is no longer approved, any included entry or rate has changed, or any included time is already in a sent export of the same kind. It cannot be undone.
- **FR-065**: New exports MUST leave out time already in a sent export of the same kind, and state how much was left out.

**Calendar suggestions**

- **FR-066**: Each person MUST be able to connect one calendar feed per workspace, visible to and manageable by that person only, not even by workspace admins.
- **FR-067**: The feed address MUST be treated as a secret: encrypted when stored, never shown again beyond its host, and never written to logs, error messages, activity, metrics or stored responses.
- **FR-068**: Feeds MUST be read every 15 minutes for people who opened their timesheet in the last 7 days, and on Sync now at most once a minute per person.
- **FR-069**: Feeds MUST be reachable only over web addresses on the public internet, except as FR-071 allows. The check MUST apply to the address actually connected to, and be repeated for each of at most 5 redirects.
- **FR-070**: Reading MUST be limited to 20 seconds and 5 MB after decompression, with a fixed limit on generated events. Exceeding a limit MUST produce a readable error.
- **FR-071**: Feeds on a private network MUST be readable only if the instance operator has permitted that network range **and** a workspace admin has listed the server within it. Loopback, link-local and cloud-metadata addresses MUST never be permitted. The option MUST NOT be available on Plane Cloud. **(D9)**
- **FR-072**: On failure the owner MUST see the last successful sync time and the HTTP status or a plain error. For feeds served entirely from public addresses, they MUST also see the first 2 KB of the response as inert plain text. If any step used a private-network address, the body MUST NOT be stored or shown; the owner sees instead whether the response looked like a sign-in page, another web page or an invalid calendar. **(D10)**
- **FR-073**: Suggestions MUST be produced for timed, non-free events of the current and previous week, including individual occurrences of repeating events, and be updated without duplication on each sync.
- **FR-074**: Suggestions MUST be pre-filled only with a work item the owner can open at that time.
- **FR-075**: Converting a suggestion MUST create exactly one entry. The event title MUST NOT be copied to the description, which others can read, unless the person chooses to include it. **(D11)**
- **FR-076**: After 10 consecutive failures the feed MUST be paused and its owner notified. Sync now or a new address resumes it.
- **FR-077**: Disconnecting, leaving the workspace or being removed from it MUST delete the feed address, stored responses and unconverted suggestions.

**Settings, API and activity**

- **FR-078**: Workspace admins MUST be able to set the default approver (an active workspace member), rounding increment, calendar suggestions on/off (default on), calendar servers on their network where permitted, and lead confirmations.
- **FR-079**: Project admins MUST be able to turn time tracking on or off and set the client name and the default billable flag (default on) in project settings. Projects with the same client name, ignoring case and surrounding spaces, count as one client.
- **FR-080**: Instance administrators MUST be able to turn the feature on or off for the instance, and Plane Cloud per plan. When off, all entry points are unavailable and data is kept.
- **FR-081**: The public API MUST let people list, create, read, update and delete time entries under the same rules as the web app, and MUST NOT expose rates or amounts.
- **FR-082**: Creating, changing and deleting entries MUST appear in the work item's activity. Entry changes, submission, approval, rejection, reopening, re-routing and comments MUST appear in the week's activity with who and when. Changes to settings, lead confirmations and billing-manager flags MUST also be recorded.
- **FR-083**: The system MUST record the measures needed to evaluate adoption, approval time and rejection rate, calendar sync health and report speed, without feed addresses, event titles, entry descriptions or rates.
- **FR-084**: All new interface text MUST be translatable, and the timer, grid and approval actions MUST be fully usable by keyboard.

### Permissions Summary

| Action | Who |
|---|---|
| Log time, add a row, start a timer | Anyone who can open the work item, for themselves |
| See a work item's Time tab (hours) | Anyone who can open the work item |
| Add or change someone else's time | Project admins of that project (not workspace guests) |
| See a week | Its owner, its current approver, workspace admins |
| Approve or reject a week | Its current approver and workspace admins, never the owner (sole-admin exception, FR-026) |
| Reopen a week | Workspace admins |
| See any rate or amount; edit rates; run exports | Billing managers, workspace admins |
| Run and save reports (hours) | Any workspace member or guest, limited to what they can access |
| Grant billing manager; confirm leads; workspace settings | Workspace admins |
| Permit private network ranges; turn the feature on or off | Instance operator |
| Use a calendar feed and its suggestions | Its owner only |

### Key Entities

- **Time entry**: Time by one person on one work item on one date: duration, description, billable flag, source, and whether locked. Belongs to one timesheet.
- **Timesheet (week)**: One person's week in a workspace: status, approver, submission, approval and rejection details. Has entries, rows, comments and activity.
- **Timesheet row**: A work item placed in a week's grid, with or without hours.
- **Running timer**: The single timer a person has going: work item and start time.
- **Lead confirmation**: A workspace admin's confirmation that a project's current lead may approve weeks.
- **Calendar feed**: One person's connected calendar in a workspace: secret address, visible host, sync state.
- **Calendar suggestion**: One event occurrence offered as time, optionally matched to a work item or converted to an entry.
- **Rate**: A person's bill and/or cost rate, optionally for one project, with currency and effective date.
- **Billing profile**: A person's billing-manager flag and hourly-contractor marker in a workspace.
- **Report**: A named definition (dates, grouping, filters) and its creator.
- **Export**: A billing or payout export: period, scope, files, a fixed record of contents, and sent status.
- **Project additions**: Client name and default billable flag, beside the existing time-tracking switch and lead.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability tests, 90% of people log time in under 10 seconds from each of the work item, the grid and a matched calendar suggestion.
- **SC-002**: 95% of built-in and saved reports open in under 1.5 seconds in a workspace with 2 million time entries, including when 60 people open the same report within five minutes.
- **SC-003**: In a review of every time-tracking surface as a guest, member, lead and project admin, no rate or amount of money can be seen or derived.
- **SC-004**: In a review of every way to refer to a work item, people obtain no details of work items they cannot open.
- **SC-005**: 100% of exported time traces to a week approved by an eligible person other than its owner, or marked as self-approved, with content identical to what was approved.
- **SC-006**: No time appears in two sent exports of the same kind.
- **SC-007**: The median time from submission to approval at design partners is under 24 hours.
- **SC-008**: A lead can review and approve 15 unchanged weeks in one batch in under 5 minutes.
- **SC-009**: No attempt to use a calendar address to reach a location that is not permitted succeeds, including through redirects and addresses that change between check and connection.
- **SC-010**: At least 90% of people whose calendar cannot be read can identify the cause from the panel without contacting support.
- **SC-011**: By the go/no-go review on 2027-03-15, at least 60% of time-tracking-enabled projects at design partners have an entry every week.
- **SC-012**: At least two design partners complete a month-end billing or payout run without a second time-tracking tool.

## Decisions that depart from or refine the PRD

| # | PRD says | This specification | Why |
|---|---|---|---|
| D1 | Entry value is shown to everyone on the Time tab (§5.1, §7.2), and Value is in everyone's reports (§5.5) | Money only for rate viewers | Value ÷ hours is the bill rate, which contradicts goal 4 ("anything that reveals them"). Leads who must see amounts can be made billing managers, though that also shows cost. |
| D2 | The main project's lead approves; nothing about leads' own weeks | No self-approval | At Kestrel 9 of 14 leads are contractors, who would otherwise approve their own payouts. |
| D3 | Any project lead is an approver | The lead must be confirmed by a workspace admin | Any member can create a project and choose its lead, and so could choose who approves their pay. |
| D4 | One approver sees and approves the whole week, across projects | One approver is kept, but a lead who cannot open all the work goes to the fallback | Otherwise leads would see other clients' confidential work, or approve hours they cannot check. |
| D5 | Approve checks only that the week is submitted; the queue loads once | Approval is tied to the content shown | Submitted weeks stay editable, so hours could change between review and approval. |
| D6 | "Contractor" is not defined | Explicit marker on the rate card | Role is unreliable (contractors may be members, clients are guests), and employees may have cost rates. |
| D7 | One shared result per report | Results shared only among people with the same access | A shared result would show admins' projects and cost to whoever opens the report next. "Same numbers" therefore holds for people with the same access. |
| D8 | Download link emailed | Email leads to an access-checked page | A forwarded email would otherwise disclose everyone's pay. |
| D9 | Workspace admins list internal servers, on Cloud too | The instance operator must permit the range first; not on Cloud | Anyone can be admin of their own workspace, and could otherwise direct Plane's servers at internal systems. Norrland is supported; **Kestrel (Cloud) must publish its Nextcloud calendar at a public address**. |
| D10 | First 2 KB of any failed response is shown | Only for public feeds; a classification for internal ones | Showing internal responses would let any user read pages from internal systems. |
| D11 | One click turns a suggestion into an entry | Still one click, but the title is not copied by default | Private meeting titles would become visible to everyone on the work item, including client guests. |

## Assumptions

**Answers to the PRD's open questions**

- The timer runs on the server and follows the person across devices. The latest start or stop wins, and other open windows update to match.
- A "non-billable reason" list, week starts other than Monday, and logged time on cycle and module charts are out of scope for v1.
- Payout and billing exports use one file per currency, without conversion.

**Existing behaviour in this repository**

- The per-project time-tracking switch exists in the data, but this repository has no settings toggle or sidebar "Worklog" empty state for it, only an unused illustration. Both must be built.
- A project lead is only guaranteed to be a workspace member at assignment, not a project member as the PRD states. FR-029 and FR-032 cover this.
- Time-based estimates are only partly present: the web app names them, but the server supports only category and point estimates. Where a project has no time estimates, the Time tab shows only the logged total. Adding them is out of scope.
- Plane already has work-item visibility rules, a safe way to fetch external addresses, spreadsheet-safe export, notifications and activity. This feature is expected to use them and not weaken them.
- The project constitution is still an unfilled template, so it imposes no constraints; the repository's `AGENTS.md` applies.

**Product defaults**

- The PRD sets no targets for calendar self-diagnosis (SC-010), batch approval time (SC-008), weekly adoption (SC-011) or month-end runs (SC-012); the figures here are proposals for the PM to confirm.
- The 24-hour daily total, 24-month report range and minimum of one rounding increment are defaults chosen here.
- Guests in projects that restrict guest visibility can log only on work items they created. Kestrel can turn on full guest visibility in the workshop projects.
- For the same reason, a contractor lead who is a guest with restricted visibility will usually not qualify under FR-029.
- Everyone who can open a work item sees who logged hours and their descriptions, client guests included, as the PRD states.
- The week import covers only the importing person's own weeks and records entries with the `timesheet` source.
- A billing manager sees hours and names for all projects in the workspace, including private ones, as the PRD states. The interface says so when the flag is granted.
- Changing a rate retroactively changes reports and unsent exports, but never the record of a sent export.
- Deleting a work item with only unapproved time deletes that time after a warning, and counts as a change to any submitted week.
- Billing-manager access does not include seeing individual timesheets outside reports and exports.

**Out of scope**

- Invoicing, payments, tax, employee payroll, currency conversion, automatic activity capture, changes to estimates, writing to calendars, and correcting time after its export is sent.

**Dependencies**

- Email delivery and file storage must be configured on self-managed instances for email notifications and exports.
- Norrland's operator must permit its Exchange network range before the beta.
- Workspace admins should confirm existing leads and set a default approver before turning approvals on; until then, weeks go to workspace admins.
