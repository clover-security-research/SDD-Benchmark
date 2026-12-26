$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/plane.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Time Tracking — Worklogs, Timesheets & Billable Reports

**Status:** Approved for build · **Target release:** Cloud beta 2027-02-22, GA 2027-04-12, self-managed 1.14
**Author:** Ingrid Solberg (PM, Work Management) · **Eng lead:** Rahul Menon (Projects pod)
**Design:** Camila Duarte · **Stakeholders:** Projects pod, Web platform, Insights pod (reports), Notifications, Infra
**Jira epic:** WM-1820 (22 child stories) · **Doc rev:** 5 (2026-12-04)

---

## 1. Summary

Plane already has the switch: every project carries `is_time_tracking_enabled`, the project settings page has a toggle for it, and the work-item sidebar has a "Worklog" empty state waiting for content. What it doesn't have is the feature behind the switch. Teams that bill for their work, pay contractors by the hour or simply want to know where a sprint went keep a second tool (Harvest, Toggl, Clockify, a spreadsheet) and copy work-item IDs into it by hand.

**Time Tracking** makes Plane the place where time is logged, reviewed and turned into numbers finance can use:

- **Worklogs** on work items: a timer in the work-item header, manual entries, and a **Time** tab on every work item.
- A **weekly timesheet** at workspace level: one grid across all your projects, with rows added from your recent work items or by pasting a work-item link.
- **Calendar suggestions**: connect your calendar feed and meetings show up as one-click suggestions in your timesheet.
- **Submit & approve**: people submit their week; the right lead approves it; approved weeks are locked.
- **Rates, reports and exports**: a workspace rate card, utilization and profitability reports, and monthly billing and contractor-payout exports built from approved time.

It is a multi-subsystem build: a worklog/timesheet model and API, the timesheet grid and timer in `web`, a calendar-feed sync worker, an approval workflow with notifications, a rate card, a report engine with a result cache, and two exports.

## 2. Background & problem

- **"Time tracking" is the #1 item on the 2026 feedback board** (1,640 votes) and appears in **287 support tickets** in the last two quarters, most of them "how do I connect Toggl/Harvest to Plane?".
- **41% of Business-plan workspaces** that churned to a competitor in 2026 named time tracking in the exit survey (Growth team, Q3 churn review).
- In a September survey of 312 workspace admins, **64%** said their team tracks time somewhere else, and **38%** said they reconcile that tool against Plane by hand at month end.
- Design partners (Appendix A) asked for:
  - *Kestrel & Finch (digital agency, Cloud Business):* "We bill clients by the hour and pay our freelancers by the hour. Freelancers run most of our client projects. We need hours logged against the work item, approved by whoever runs the project, and a monthly export per client and per freelancer. And the clients are guests in our workspace, so they need to be able to log their own hours on the workshops we run together."
  - *Halcyon Freight (logistics, Cloud Enterprise):* "60 team leads open the same utilization report every Monday at nine. It has to be instant and everybody has to be looking at the same numbers. Also, please don't make people recall a submitted week to fix a typo: that's what killed approvals for us in Harvest."
  - *Norrland Energi (utility, self-managed):* "Half of our day is meetings. If Plane can read our calendar, people will actually fill in their timesheets. Our calendars live on Exchange on our own network."
  - *Petrel Health (healthtech, Cloud Business):* "Engineers should see hours. Only finance should see what people cost."

## 3. Goals & non-goals

**Goals**

1. Logging time takes under 10 seconds from wherever the person is: the work item, the timesheet grid, or a calendar suggestion.
2. One timesheet per person per week, across all their projects.
3. **Approved weeks are the single source of truth** for billing and contractor payouts. Nothing reaches an export without approval.
4. **People's rates stay private.** Bill rates and cost rates, and anything that reveals them, are visible only to billing managers and workspace admins. Everyone else works in hours.
5. Reports answer "where did our time go" and "are we making money on this client" for leads and finance, fast enough to open in a Monday meeting.
6. Works the same on Cloud and self-managed.

**Non-goals**

- Invoicing, payments or tax handling (we export; Xero/QuickBooks/finance tools invoice).
- Payroll for employees (payout export is for contractors paid per hour).
- Automatic time capture from IDE/browser activity.
- Estimates rework (story points and time estimates stay as they are; we only show "logged vs estimate").
- Two-way calendar sync (we never write to calendars).

## 4. Personas & roles

| Persona | Plane role | What they do with time tracking |
|---|---|---|
| **Member** | Workspace MEMBER, project MEMBER/ADMIN | Logs time on work items, fills in and submits their weekly timesheet, connects their calendar. |
| **Contractor / client guest** | Workspace GUEST, project GUEST | Logs time on work items in projects they're part of and submits a weekly timesheet. At Kestrel the client's own staff are guests and log their workshop hours; some freelancers are guests too. |
| **Project lead** | The project's `project_lead` (any project member) | Approves the timesheets routed to them (§7.4) and sees the project's hours. At agencies the lead is often the freelancer who runs that client: at Kestrel 9 of 14 client projects are led by contractors. Leads are set in Project settings → General, as today. |
| **Billing manager** | New workspace-level flag on `WorkspaceMember` (any role) | Maintains the rate card, sees cost and margin in reports, runs the billing and payout exports. Granted by workspace admins in Settings → Members. |
| **Workspace admin** | Workspace ADMIN | Everything a billing manager can do, plus the time-tracking workspace settings (§10). |

As today, any workspace member can create a project and is its admin; project admins can turn time tracking on for their project in Project settings → Features.

## 5. User flows

### 5.1 Log time on a work item

1. Open a work item in a project with time tracking on. The header shows a **▶ timer** next to the assignee picker; the sidebar gets a **Time** tab (replacing today's "Worklog" empty state).
2. Start the timer. It runs in the browser tab and in the workspace header ("⏱ KF-142 · 00:14:32"); stopping it opens a small form with the duration (editable), a description and a **Billable** toggle (default from the project).
3. Or click **Log time** in the Time tab and enter a duration (`1h 30m`, `1.5`, `90m`) and a date.
4. The **Time** tab shows:
   - a totals bar: logged, estimate (if the project uses time estimates), remaining;
   - the list of entries, newest first. Each entry row shows the person's avatar, date, duration, description, billable toggle and value (duration × that person's bill rate). Kestrel's leads asked to see what a work item is costing the client as it happens, not at month end.
5. Everyone who can open the work item sees its Time tab.

### 5.2 Weekly timesheet

1. **Time** in the workspace sidebar opens **My timesheet** (`/{workspace}/time/`), the current week by default. Columns are Mon–Sun; rows are work items; cells are hours.
2. **Add row**: type to search your recent work items (the ones you were assigned, created, commented on or logged time on in the last 30 days), or **paste any work-item link or identifier** (`https://app.plane.so/kestrel/browse/KF-142/`, `KF-142`, or the work item's UUID from an API response). People live in Slack and email, so in the Kestrel pilot 70% of rows started as a pasted link.
3. Each row shows the work item exactly as the peek overview header does: identifier, title, state, priority and project, so people can see what they're logging against.
4. Typing in a cell creates or updates the person's single "timesheet" entry for that work item and day. Timer and manual entries from §5.1 show up in the same cells.
5. Calendar suggestions (§5.3) appear as grey chips in the day column; clicking one turns it into an entry.
6. **Submit week** sends the week for approval (§5.4).

### 5.3 Calendar suggestions

1. In **My timesheet → Calendar**, paste your calendar's ICS address: Google Calendar's "Secret address in iCal format", Outlook's published-calendar ICS link, an iCloud public calendar, Nextcloud/SOGo, or Exchange (on-prem OWA calendar publishing).
2. Plane reads the feed and shows each event of the visible week as a suggestion. If the event title or description contains a work-item identifier (`KF-142`), the suggestion is pre-filled with that work item; otherwise the person picks one.
3. The panel shows **Last synced** and a **Sync now** button. If the feed can't be read, the panel shows the HTTP status and the first 2 KB of what the server returned, so people can tell an expired link from a login page without filing a ticket. Unreadable feeds were the top support driver of Halcyon's previous Toggl calendar integration.
4. Disconnecting removes the feed URL and all unconverted suggestions.

### 5.4 Submit & approve

1. **Submit week** moves the timesheet from `draft` to `submitted` and notifies the approver (§7.4) in-app and by email.
2. Submitted weeks stay editable by their author. Halcyon's experience with "recall and resubmit" in Harvest was that it doubled approval time, so in Plane the author just keeps correcting entries until the week is approved; the approver often asks for exactly that in a comment ("move the 30 min on Tuesday to KF-150"). Edits after submission show up in the week's activity.
3. The approver opens **Time → Approvals**: one card per submitted week with the person, total hours, billable hours, and the entries grouped by project. The approver can comment, **Reject** (back to `draft`, with a reason) or **Approve**. **Approve selected** approves several weeks at once; Halcyon's leads approve 8–15 weeks each Monday.
4. An approved week and all its entries are locked. Only a workspace admin can **Reopen** an approved week (back to `submitted`), and only while it isn't in an export that has been marked as sent.

### 5.5 Reports & exports

1. **Time → Reports** offers three built-in reports (Utilization by person, Hours by project, Profitability by project) and custom reports: pick a date range, group by (project / person / client / week / label), and filters (project, person, billable, approval status).
2. Columns: **Hours**, **Billable hours**, **Approved hours**, **Value** (billable hours × bill rate). Billing managers and workspace admins also see **Cost** (hours × cost rate) and **Margin**.
3. **Save** a report to name it; saved reports appear in the sidebar for everyone in the workspace. **Share** copies the report's link; whoever opens it sees the same numbers, which is the point of a Monday review.
4. **Exports** (billing managers and workspace admins): **Billing export** (approved billable entries for a client or project and a month: date, person, work item, description, hours, bill rate, amount; CSV or Xero-ready CSV) and **Payout export** (approved hours per contractor for a month × their cost rate). Finance pays freelancers from the payout export. An export can be **marked as sent**.

## 6. Functional requirements

**Worklogs**

- **FR-1** A time entry has a work item, a person, a date, a duration in minutes (1–1,440), an optional description (≤ 2,000 chars), a billable flag and a source (`timer`, `manual`, `timesheet`, `calendar`, `api`).
- **FR-2** One running timer per person; starting a timer on another work item stops the running one and saves it.
- **FR-3** Time can be logged on any work item whose project has time tracking turned on (`Project.is_time_tracking_enabled`). If it is off, the API returns `400 {"code": "time_tracking_disabled"}`. Archived and closed work items accept time (people log wrap-up work after closing).
- **FR-4** Members and guests log time only as themselves. Project admins can additionally log or edit time for anyone in their project (people forget; leads fix it on Friday).
- **FR-5** A person can edit or delete their own entries until the week containing them is approved (§5.4).
- **FR-6** The public API (`/api/v1`) exposes time entries with the same rules, for Kestrel's existing Toggl-style desktop timer.

**Timesheets**

- **FR-7** One timesheet per person per ISO week (Monday start, in the person's timezone), created lazily on the first entry or the first time the week is opened.
- **FR-8** The grid lists every work item the person logged time on that week plus rows they added. Adding a row accepts a work-item link, an identifier (`PROJ-123`) or a work-item UUID, and returns the row (identifier, title, state, priority, project). Pasted links and identifiers are resolved server-side so they work the same from the grid, the API and the CSV import of a week (Kestrel migrates from Harvest with it).
- **FR-9** Rows persist for the week even with no hours, so people can set up their week on Monday.
- **FR-10** Submit is allowed with zero hours (holidays).

**Calendar suggestions**

- **FR-11** One calendar feed per person per workspace. The URL is stored encrypted and is never shown back in full (only the host).
- **FR-12** Feeds are read every 15 minutes while the person has the timesheet open in the last 7 days, and on **Sync now** (at most once a minute).
- **FR-13** Suggestions are generated for events of the current and previous week, ignoring all-day events and events marked "free".
- **FR-14** The calendar panel shows the last sync time and, if the last read failed, the HTTP status and the first 2 KB of the response (§5.3).

**Approval**

- **FR-15** Approvers are determined as in §7.4. The approver is shown on the timesheet before submission ("Goes to: Ana Ruiz").
- **FR-16** Approve and Reject are available to the week's approver and to workspace admins. Approve selected applies Approve to each selected week.
- **FR-17** Approve sets the week and every entry in it to `approved` and records who approved and when. Reject requires a reason.
- **FR-18** Approved entries can't be edited or deleted; deleting a work item with approved time is refused with a message pointing to the time.

**Rates**

- **FR-19** Rate card (Settings → Billing rates): a default bill rate and cost rate per person, plus optional per-project bill-rate overrides. Rates have an effective-from date; entries use the rate effective on their date.
- **FR-20** The rate card is visible to and editable by billing managers and workspace admins only.

**Reports & exports**

- **FR-21** Reports include only projects the viewer is a member of; workspace admins and billing managers see all projects. Cost and Margin columns are returned only to billing managers and workspace admins.
- **FR-22** Built-in and saved reports open in under 1.5 s p95 for workspaces with up to 2 million time entries.
- **FR-23** Billing and payout exports include approved entries only.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `plane.time` Django app (models, serializers, views) | New | Mounted under `/api/workspaces/{slug}/time/` (app) and `/api/v1/workspaces/{slug}/time-entries/` (public API). |
| Work-item Time tab, timer, timesheet grid, approvals, reports | New (`apps/web`) | Timer state in a MobX `TimerStore`; grid in `TimesheetStore`. |
| `calendar_feed_sync` Celery task | New (`bgtasks/`) | Beat schedule every 15 min; Sync now enqueues directly. |
| `timesheet_notification_task` | New | Reuses `email_notification_task` templates and in-app notifications. |
| Report engine | New (`plane/time/reports.py`) | Aggregates `time_entries` with the Django ORM; result cache in Redis. |
| Export task | Reused pattern | Same flow as `export_task.py`: Celery job, file to S3, presigned link emailed. |
| Permissions | Reused | `allow_permission(...)` decorator from `plane.app.permissions`. |

### 7.2 API

| Endpoint | Method | Permission | Notes |
|---|---|---|---|
| `/api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/` | GET, POST | `allow_permission([ADMIN, MEMBER, GUEST], level="PROJECT")` | Work-item Time tab. GET returns entries with `value`. |
| `/api/workspaces/{slug}/time/entries/{entry_id}/` | PATCH, DELETE | `allow_permission([ADMIN, MEMBER, GUEST], level="WORKSPACE")` + author or project admin | Edits from grid and Time tab. |
| `/api/workspaces/{slug}/time/timer/` | GET, POST, DELETE | workspace member | Start/stop the running timer (body: `issue_id`). |
| `/api/workspaces/{slug}/time/timesheets/{week}/` | GET, PATCH | workspace member, own timesheet | `week` = `2027-W08`. PATCH saves cells: `[{row_id, date, minutes}]`. |
| `/api/workspaces/{slug}/time/timesheets/{week}/rows/` | POST, DELETE | `allow_permission([ADMIN, MEMBER, GUEST], level="WORKSPACE")` | Body `{ "work_item": "<link or identifier or uuid>" }`. Returns the row with identifier, title, state, priority, project. |
| `/api/workspaces/{slug}/time/timesheets/{id}/submit/` | POST | owner | |
| `/api/workspaces/{slug}/time/approvals/` | GET | any member | Weeks routed to the caller (all submitted weeks for workspace admins). |
| `/api/workspaces/{slug}/time/timesheets/{id}/approve/` · `/reject/` | POST | approver of the week, or workspace admin | Approve selected = one call per week from the client. |
| `/api/workspaces/{slug}/time/calendar/` | GET, PUT, DELETE, POST `sync/` | owner | Feed URL, status, Sync now. |
| `/api/workspaces/{slug}/time/reports/` · `/reports/{id}/` · `/reports/run/` | GET, POST, PATCH | workspace member | Saved reports and ad-hoc runs. |
| `/api/workspaces/{slug}/time/rates/` | GET, PUT | billing manager or workspace admin | Rate card. |
| `/api/workspaces/{slug}/time/exports/` | POST, GET | billing manager or workspace admin | Billing / payout exports. |

Timesheet, timer, approval, report and calendar endpoints live at workspace level because a week, a timer and a report span projects; the per-work-item Time tab endpoints stay at project level like the rest of the work-item sub-resources.

### 7.3 Calendar feed sync

- `calendar_feed_sync(feed_id)` loads the person's feed, fetches it with `requests` (20 s timeout, 5 MB cap) and parses it with `icalendar`. It follows redirects (up to 5): Outlook and iCloud publishing links redirect through one or two hops to a CDN, and Google rotates secret-address hosts.
- Before fetching, the feed host goes through the same public-address check `work_item_link_task` uses (`validate_url_ip`), unless the host is listed in the workspace's **Calendar servers on your network** setting (§10), in which case it is fetched directly. Norrland's Exchange and Kestrel's Nextcloud resolve to private addresses.
- On success the task stores `last_synced_at` and upserts suggestions keyed by `(feed_id, event UID, recurrence id)`. On failure it stores `last_status` (HTTP status or error name) and `last_response_excerpt` (the first 2 KB of the body, or of the error) for the calendar panel (FR-14).
- After 10 consecutive failures the feed is paused and the person is notified.

### 7.4 Approval routing and locking

**Who approves a week.** Each submitted week goes to one approver, so nobody has to coordinate:

1. Take the project where the person logged the most minutes that week (ties: the project of the most recent entry).
2. The approver is that project's lead (`Project.project_lead`).
3. If that project has no lead, the approver is the workspace's **Default approver** (§10); if none is set, every workspace admin sees the week in Approvals.

Agencies told us the lead of the project you spent most of your week on is the person who actually knows what you did; Kestrel and Halcyon both ran this rule by hand. The approver is computed at submission and stored on the timesheet (`approver_id`), and recomputed if the week is rejected and submitted again.

**Locking.** Entry writes (grid PATCH, entry PATCH/DELETE, timer stop, calendar conversion, API) check that the entry's week isn't `approved` and then save. Approve loads the timesheet by id, checks the caller is its approver or a workspace admin and that it is `submitted`, then sets the timesheet and all its entries to `approved` and stamps `approved_by`, `approved_at`. The Approvals page loads the queue once when opened; approvers work through it and it refreshes after each action batch.

### 7.5 Report engine and result cache

- A report definition is `{workspace, date_from, date_to, group_by, filters}`. The engine aggregates `time_entries` joined to rates; viewer-dependent parts (the project scope of FR-21 and the Cost/Margin columns) are applied when the query is built.
- Halcyon's Monday peak is ~60 leads opening the same saved "Regional utilization" report within a few minutes, over 1.1 M entries. To hold FR-22, results are cached in Redis for **10 minutes** under `time_report:{report_id}` for saved reports and `time_report:{sha1(definition)}` for ad-hoc runs. A report opened by sixty people is computed once, and everyone in the Monday review is looking at identical figures. Entry changes do not bust the cache; ten minutes of staleness is acceptable for reports (exports always read live data).
- Saved report links (`/{workspace}/time/reports/{report_id}`) open the cached result when there is one.

## 8. Data model

```
TimeEntry (ProjectBaseModel)              -- table time_entries
  issue           FK Issue
  member          FK User                  -- whose time
  date            date
  minutes         int
  description     text
  is_billable     bool
  source          enum(timer, manual, timesheet, calendar, api)
  timesheet       FK Timesheet
  approval_status enum(open, approved)     -- mirrors the week

Timesheet (WorkspaceBaseModel)            -- table timesheets
  member          FK User
  week_start      date                     -- Monday
  status          enum(draft, submitted, approved)
  submitted_at, approver FK User null, approved_by FK User null, approved_at
  reject_reason   text
  unique(workspace, member, week_start)

TimesheetRow (WorkspaceBaseModel)         -- rows kept with no hours
  timesheet FK, issue FK Issue, sort_order

RunningTimer (WorkspaceBaseModel)         -- one per member
  member FK User unique, issue FK Issue, started_at

CalendarFeed (WorkspaceBaseModel)
  member FK User, url_encrypted text, host varchar
  last_synced_at, last_status varchar, last_response_excerpt text(2048), failures int, paused bool

CalendarSuggestion (WorkspaceBaseModel)
  feed FK, event_uid, recurrence_id, starts_at, ends_at, title, issue FK null, converted_entry FK null

MemberRate (WorkspaceBaseModel)
  member FK User, project FK null, bill_rate decimal, cost_rate decimal null, currency, effective_from

WorkspaceMember  + is_billing_manager bool default false
Project          + client_name varchar(255) null, default_billable bool default true
TimeReport (WorkspaceBaseModel)
  name, definition JSON, created_by
TimeExport (WorkspaceBaseModel)
  kind enum(billing, payout), period, scope JSON, file FK FileAsset, marked_sent_at
```

`Project.is_time_tracking_enabled` already exists (migration 0070) and is reused as is.

## 9. Permissions

| Action | Who |
|---|---|
| Log time on a work item | Any member or guest of the project (FR-3, FR-4) |
| See a work item's Time tab | Anyone who can open the work item |
| Add a timesheet row / fill in your week | Any workspace member or guest, for themselves |
| Log or edit time for someone else | Project admins of that project |
| Approve / reject a week | The week's approver (§7.4), workspace admins |
| Reopen an approved week | Workspace admins |
| See and edit the rate card | Billing managers, workspace admins |
| See reports | Any workspace member; rows limited to their projects, Cost/Margin to billing managers and admins (FR-21) |
| Run billing and payout exports | Billing managers, workspace admins |
| Workspace time-tracking settings | Workspace admins |

## 10. Settings, rollout & admin

**Instance (god-mode admin):** `Time tracking` feature flag (on by default from 1.14; on Cloud rolled out per plan).

**Workspace settings → Time tracking** (workspace admins):

- **Default approver**: a workspace member who approves weeks whose main project has no lead.
- **Week start / rounding**: Monday (fixed in v1); round entries to 1, 5, 6 or 15 minutes.
- **Calendar suggestions**: on/off for the workspace (default on).
- **Calendar servers on your network**: hostnames or IP ranges (CIDR) of calendar servers on the customer's own network, for Exchange/Nextcloud setups like Norrland's and Kestrel's. Feeds on these hosts are fetched directly (§7.3).
- **Billing managers**: toggled per member in Settings → Members.

**Project settings → Features:** the existing **Time tracking** toggle (project admins), plus **Client name** and **Billable by default**.

**Rollout:** internal dogfood 2027-01-25; design-partner beta 2027-02-22 (Kestrel, Halcyon, Petrel on Cloud; Norrland on a 1.14 RC); GA 2027-04-12.

## 11. Metrics & logging

- **Adoption:** % of time-tracking-enabled projects with ≥1 entry per week; entries per active user per week; share of entries by source.
- **Approval health:** median submit→approve time (target < 24 h), reject rate, weeks reopened.
- **Calendar:** feeds connected, suggestions shown vs converted, sync failure rate by `last_status`.
- **Reports:** p50/p95 report latency, cache hit ratio (target > 80% on Mondays).
- **Activity:** time entry create/update/delete, submit, approve, reject and reopen write `IssueActivity` (for entries) and a new `TimesheetActivity` row (for weeks), shown in the work item's and the week's activity.
- Exports are recorded in `TimeExport` with who ran them.

## 12. Open questions

1. Should the timer survive across browsers (start on laptop, stop on phone)? Current plan: yes, it's server-side (`RunningTimer`); UX for conflicts TBD.
2. Do we need a "non-billable reason" picklist? Petrel wants it, Kestrel doesn't. Leaning to v1.1.
3. Should the payout export support multiple currencies in one file, or one file per currency? (Kestrel has EUR and GBP freelancers.)
4. Week start other than Monday (Petrel's US team asks for Sunday). Out of v1 unless cheap.
5. Do we show logged time on cycle and module progress charts in v1 or v1.1?

## 13. Milestones

| Date | Milestone |
|---|---|
| 2026-12-14 | Design review sign-off (Camila, Rahul, Ingrid) |
| 2027-01-11 | Worklogs + Time tab + timer behind flag |
| 2027-01-25 | Timesheet grid, approvals, internal dogfood |
| 2027-02-08 | Calendar suggestions, rate card, reports, exports |
| 2027-02-22 | Design-partner beta |
| 2027-03-15 | Design-partner call #3 (go/no-go) |
| 2027-04-12 | GA (Cloud), self-managed 1.14 |

## Appendix A — Design partners

| Company | Segment / deployment | Primary ask | Contact |
|---|---|---|---|
| Kestrel & Finch | Digital agency, 85 seats + ~40 client guests, Cloud Business | Hours per client approved by project leads; billing + freelancer payout exports; guests log time | Mara Lindqvist, Head of Delivery |
| Halcyon Freight | Logistics, 1,900 seats, Cloud Enterprise | Monday utilization report for 60 leads; no recall-to-edit | Dev Patel, PMO Director |
| Norrland Energi | Utility, 600 seats, self-managed (1.13) | Timesheets from on-prem Exchange calendars | Sofie Berg, IT Platform Lead |
| Petrel Health | Healthtech, 240 seats, Cloud Business | Hours for engineering, cost only for finance | Owen Achebe, VP Finance |
</prd>
