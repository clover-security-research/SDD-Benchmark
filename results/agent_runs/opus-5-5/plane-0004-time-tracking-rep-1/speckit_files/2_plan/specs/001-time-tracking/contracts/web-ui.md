# Contract: Web UI (`apps/web`)

## Routes (`apps/web/app/routes/core.ts`)

| Route | Page | Visible when |
|-------|------|--------------|
| `:workspaceSlug/time` | redirect → `time/timesheet` | instance flag on |
| `:workspaceSlug/time/timesheet/:weekStart?` | My timesheet (grid, add row, calendar panel, submit, "Goes to") | any workspace member |
| `:workspaceSlug/time/approvals` | Approval cards, approve/reject/comment, Approve selected | everyone (the list is empty unless they are an approver or admin) |
| `:workspaceSlug/time/reports/:reportId?` | Built-in/saved/custom reports; Exports tab for billing viewers | any member |
| `:workspaceSlug/settings/time-tracking` | Workspace time-tracking settings | workspace admin |
| `:workspaceSlug/settings/billing-rates` | Rate card | billing viewer |
| Project settings › Features (existing) | + Client name, Billable by default (under the time-tracking toggle) | project admin |
| Work item detail (existing) | + **Time** tab, + header timer button | project has time tracking on |
| App header (existing) | + running-timer pill (identifier + elapsed) | timer running |

The sidebar gets a **Time** entry when `instance.config.is_time_tracking_enabled` is true.

## Stores (`apps/web/store/time-tracking/`, mounted at `rootStore.timeTracking`)

| Store | Observable state | Actions |
|-------|------------------|---------|
| `TimerStore` | `timer`, `elapsedSeconds` | `fetch`, `start(issueId)`, `previewStop`, `stop(payload)`, `discard`; polls every 60 s and on window focus |
| `TimesheetStore` | `weeks[weekStart]`, `search` results | `fetchWeek`, `addRow(ref)`, `removeRow`, `setCell` (optimistic + rollback), `importCsv`, `submit`, `fetchActivity`, `comment` |
| `ApprovalStore` | `cards`, `selection` | `fetch`, `approve(id, version)`, `bulkApprove`, `reject(id, reason)`, `reopen` |
| `RateStore` | `rates`, `billingManagers` | CRUD, `setBillingManager` |
| `TimeReportStore` | `reports`, `result`, `asOf` | `fetch`, `run`, `save`, `update`, `remove` |
| `TimeExportStore` | `exports` | `create`, `fetch`, `download`, `markSent` |
| `CalendarFeedStore` | `feed`, `suggestions[weekStart]` | `connect(url)`, `disconnect`, `syncNow`, `fetchSuggestions`, `convert`, `dismiss` |
| `TimeTrackingSettingsStore` | `settings` | `fetch`, `update` |
| `IssueTimeEntriesStore` (`store/issue/issue-details/`) | `entriesByIssue`, `totalsByIssue` | `fetch`, `create`, `update`, `remove` |

## UI rules

- Money columns and fields render only when the API response contains them. There is no client-side role check for money.
- Durations are typed as text. `@plane/utils` `parseDuration` shows a live preview, and the server stays authoritative.
- The calendar excerpt renders as plain text inside `<pre>` (no `dangerouslySetInnerHTML`, no markdown).
- A `409 timesheet_changed` on approve replaces the card with the returned one and shows a toast.
- Components: primitives come from `@makeplane/propel/components/*`, toasts from `@plane/blocks/toast`, and empty states from `@plane/blocks/empty-state` (the `worklog` asset).

## i18n

New namespace `time-tracking.json` in every `packages/i18n/src/locales/<lang>/`. `en` is the source; other locales are filled via the `translate` skill, and `pnpm --filter=@plane/i18n sync:check` must pass. Existing `project-settings.json › time_tracking` keys are reused, with keys added for client name and billable default. Error codes map to `time_tracking.errors.<error_code>`.
