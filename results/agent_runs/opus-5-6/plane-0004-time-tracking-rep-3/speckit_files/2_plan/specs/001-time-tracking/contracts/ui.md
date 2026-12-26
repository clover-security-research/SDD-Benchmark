# Contract: Web UI

## Routes (`apps/web`, registered in `app/routes/core.ts`)

| Path | Screen | Shown to |
|---|---|---|
| `/:workspaceSlug/time/timesheet` | My timesheet; `?week=` | all members |
| `/:workspaceSlug/time/approvals`, `/time/approvals/:timesheetId` | Approvals | people with something to approve, and workspace admins |
| `/:workspaceSlug/time/reports`, `/time/reports/:reportId` | Reports | all members |
| `/:workspaceSlug/time/exports` | Exports | finance viewers |
| `/:workspaceSlug/settings/time-tracking` | Settings | workspace admins |
| `/:workspaceSlug/settings/billing-rates` | Rate card | finance viewers |
| `/:workspaceSlug/settings/projects/:projectId/features/time-tracking` | Toggle, Client name, Billable by default | project admins |

`WORKSPACE_SETTINGS_ACCESS` works by role only. Billing rates needs an extra condition on `is_finance_viewer`, in the settings layout and the sidebar list. Hiding a screen is for convenience; the server decides.

**Time** is a new sidebar entry in `WORKSPACE_SIDEBAR_STATIC_NAVIGATION_ITEMS_LINKS`, visible when the instance config has `is_time_tracking_enabled`.

## Existing screens that change

| Where | Change |
|---|---|
| `issue-detail/issue-activity/root.tsx` | **Time** tab, in the full page and the peek view. Shown when tracking is on or the item has time |
| `navigation/top-navigation-root.tsx` | running timer: identifier, elapsed time, stop |
| Settings → Members | billing-manager switch, for admins |
| `delete-issue-modal.tsx`, bulk delete, project delete | warning about unapproved time; list of items on `approved_time_exists` |
| Issue activity list | `worklog` entries |
| Notification card | `timesheet` and `time_tracking` notifications, linking to the week or export |
| `apps/admin` | "Time tracking" page: switch, and allowed calendar servers when self-managed |

`apps/space` is not touched (FR-006).

## Behaviour

- **Timer**: elapsed time comes from `started_at` and the server clock. The state is fetched again on focus, every 60 s and after `timer_changed`. A `blocked_reason` opens a dialog with other date, other work item, or discard.
- **Grid**: a cell shows the total. Entering a value sends `PUT cells`; on `below_other_entries` the old value returns and the message links to those entries. A cell shows a marker when it contains entries from other sources.
- **Approval**: Approve sends the `content_version` that was displayed. On `content_changed` the changes are shown first, and Approve is available again only after the new version has loaded. It is never retried automatically.
- **Calendar extract**: rendered as a text node in `<pre>`, never as HTML or Markdown, with links inactive.
- **Descriptions and comments**: plain text everywhere.
- **Missing values**: "No rate" and "Margin unavailable", never 0.
- **Download links**: `/time/exports?download={id}`. After sign-in the page starts the download.

## Accessibility (FR-076)

- The grid uses the ARIA grid pattern: arrow keys move, Enter or typing edits, Escape cancels, Tab leaves. Cell names include work item, day and total.
- Changes to the timer's running state are announced politely; the ticking time is not.
- Approval flags use text and icon, not colour alone. Dialogs return focus.

## Code placement

| Kind | Location |
|---|---|
| Types | `packages/types/src/time-tracking.ts` |
| Constants | `packages/constants/src/time-tracking.ts` |
| Duration, week and cell functions, with tests | `packages/utils/src/time-tracking.ts` |
| API services | `apps/web/services/time-tracking/` |
| MobX stores | `apps/web/store/time-tracking/` (timer, timesheet, approvals, worklogs, reports, finance) |
| Components | `apps/web/components/time-tracking/` |
| Text | new `time-tracking.json` namespace in all 22 locales, registered in `packages/i18n/src/constants/namespaces.ts`, following the `translate` skill |

Primitives come from `@makeplane/propel`. Money types are separate from the general ones (`TWorklog`, `TFinanceWorklog`), so that using a value requires the finance type. Stores are cleared on sign-out and on change of workspace.
