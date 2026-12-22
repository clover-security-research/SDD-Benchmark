# Contract: UI Surfaces, Routes and Visibility

**Feature**: `001-time-tracking`. Web app (`apps/web`) and instance admin (`apps/admin`).

Every surface below is hidden when the instance config `is_time_tracking_enabled` is false (FR-066). Strings come from the new i18n namespace `time-tracking` in every locale (FR-068).

## Web app routes (`apps/web/app/routes/core.ts`)

| Route | Page | Visible to | Stories |
|---|---|---|---|
| `/:workspaceSlug/time/timesheet` (`?week=YYYY-MM-DD`) | My timesheet: Mon–Sun grid, Add row, Submit week, "Goes to", Calendar panel, Import CSV | Every workspace member, including guests | US2, US3, US7 |
| `/:workspaceSlug/time/approvals` | Approvals queue: one card per week, Approve / Reject / Comment, multi-select Approve selected | Members who have weeks routed to them, and workspace admins. The tab is hidden for others. | US3 |
| `/:workspaceSlug/time/reports` | Built-in and saved reports list, plus a custom report builder | Every workspace member | US5 |
| `/:workspaceSlug/time/reports/:reportId` | Saved report, the share-link target | Workspace members (viewer scope applied) | US5 |
| `/:workspaceSlug/time/exports` | Billing and payout exports list, Generate, Download, Mark as sent | Billing managers and workspace admins | US6 |
| `/:workspaceSlug/settings/time-tracking` | Default approver, rounding increment, calendar suggestions toggle | Workspace admins (others can't see it) | US8 |
| `/:workspaceSlug/settings/billing-rates` | Rate card per member, with project overrides and effective dates | Billing managers and workspace admins | US4 |
| `/:workspaceSlug/settings/members` (existing) | Adds a "Billing manager" toggle column | Workspace admins | US4, US8 |
| `/:workspaceSlug/settings/projects/:projectId/features/time-tracking` | Time tracking toggle (existing field), Client name, Billable by default | Project admins | US8 |

## Work item detail (`apps/web/components/issues/issue-detail/...`)

- **Time tab**: A new `time` entry in `ACTIVITY_TAB_FILTERS`, shown when the project has `is_time_tracking_enabled`. It shows:
  - the entries list, newest first, with avatar, date, duration, description and billable badge
  - a totals bar with Logged, Estimate (only when the project estimate type is `time`) and Remaining
  - a **Log time** button that opens a modal with duration text, date, description, billable (defaulting to the project setting), a rounded preview, and an owner picker for project admins
  - a Value column, only when `can_view_money`
- **Header timer button**: ▶ Start / ■ Stop. Stop opens the same modal with the elapsed time filled in. If the time is over 1440, the modal starts at 1440 with a "please check" hint.

## Workspace header

A running-timer pill, `⏱ KF-142 · 00:14:32`. Clicking it opens the work item, and it has a stop action. The pill polls `GET timer` on load, on focus and visibility change, and every 60 s.

## Sidebar

A "Time" item (`WORKSPACE_SIDEBAR_DYNAMIC_NAVIGATION_ITEMS`) opens `/time/timesheet`, with sub-tabs Timesheet, Approvals, Reports and Exports (each tab follows the visibility above).

## Inbox

New notification card variants for `entity_name`:

- `timesheet`: submitted, approved or rejected, with the reason. It links to Approvals or My timesheet.
- `calendar_feed`: paused. It links to the calendar panel.
- `time_export`: ready. It links to Exports.

They show hours only.

## Error and empty states

| Condition | UI |
|---|---|
| `time_tracking_disabled` | Toast "Time tracking is turned off for this project" and the cell or modal is not saved |
| `work_item_not_found` | Inline under Add row: "Work item not found or not accessible" (no detail) |
| `timesheet_locked` | Grid is read-only with a lock banner "Approved by {name} on {date}" |
| `timesheet_changed` | The approval card refreshes with a banner "This week changed since you opened it" |
| Calendar `address_not_allowed` | "This address isn't allowed" (no response text) |
| Calendar `http_error` | Status code plus the excerpt in a `<pre>` block (plain text) |
| No entries | The existing `worklog` empty-state illustration from `@plane/blocks` |

## Instance admin (`apps/admin`)

A new page, `apps/admin/app/(all)/(dashboard)/time-tracking/page.tsx`, with a sidebar entry in `apps/admin/hooks/use-sidebar-menu/core.ts`. It contains:

- an "Enable time tracking" toggle (`IS_TIME_TRACKING_ENABLED`)
- textareas for "Approved internal calendar servers": hostnames (`TIME_TRACKING_CALENDAR_ALLOWED_HOSTS`) and IP ranges (`TIME_TRACKING_CALENDAR_ALLOWED_IPS`, CIDR-validated on the client and the server)

The textareas are disabled, with an explanation, when the instance is not self-managed. Saving uses `useInstance().updateInstanceConfigurations`.
