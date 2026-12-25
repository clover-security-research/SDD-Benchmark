# Contract: User Interface Surfaces

**Feature**: `001-time-tracking` | Screens and entry points the feature adds to `apps/web` and `apps/admin`.

## Web application routes (`apps/web/app/routes/core.ts`)

| Route | Screen | Visible to |
|-------|--------|------------|
| `/:workspaceSlug/time/` | My timesheet (week grid, add row, import, calendar panel, submit) | Members and guests |
| `/:workspaceSlug/time/approvals/` | Approvals list and week card | Members (weeks routed to them), workspace admins (all) |
| `/:workspaceSlug/time/reports/` | Built-in and custom reports | Members and guests (guests: own time) |
| `/:workspaceSlug/time/reports/:reportId/` | Saved report; target of shared links | Same |
| `/:workspaceSlug/time/exports/` | Run, list, download, mark as sent | Billing managers and workspace admins |
| `/:workspaceSlug/time/rates/` | Rate card | Billing managers and workspace admins |
| `/:workspaceSlug/settings/time-tracking/` | Workspace time settings | Workspace admins |

Navigation rules:

- The **Time** sidebar item and all routes above are shown only when `is_time_tracking_enabled` is true in the instance config.
- Exports and Rates links are shown from `time-tracking/me/`; hiding a link is a convenience only, the server decides on every request.
- A route opened without the right shows the standard not-authorised screen from the server's `403`/`404`, never data.

## Existing screens changed

| Screen | Change |
|--------|--------|
| Work-item detail, activity tab row (`components/issues/issue-detail/issue-activity/root.tsx`) | **Time** tab when the project has time tracking on: totals bar, entry list, Log time, Start/Stop timer. Replaces the empty Worklog state. |
| Workspace header | Running-timer chip with work-item identifier and elapsed time; Stop opens the save form. |
| Work-item activity feed | Renders `time_entry` activity ("Ana logged 1h 30m for Bo"). |
| Notifications list | Renders `timesheet` notifications (submitted, approved, rejected with reason, reopened, re-routed, calendar paused, export ready). |
| Project settings, Features | Client name and Billable by default beside the Time tracking toggle. |
| Workspace settings, Members | Billing manager toggle per member, workspace admins only. |
| Work-item and project delete dialogs | Warn about unapproved time; show the refusal when approved time exists. |

## Admin application (`apps/admin`)

A **Time tracking** page under the dashboard: feature on or off; on self-managed builds, the internal calendar servers switch and its permitted address ranges. The internal-servers controls are not rendered when `is_self_managed` is false.

## Presentation rules that carry requirements

1. **Money**: monetary columns and values render if and only if the payload contains them. No component derives or reconstructs a monetary figure, and no client-side role check decides whether to show one (FR-040).
2. **Calendar failure excerpt**: rendered as a text node inside a preformatted block. Never through `dangerouslySetInnerHTML`, a link, an iframe or the rich-text editor (FR-057).
3. **Feed address**: the input is cleared after saving; only the host from the server is displayed (FR-053).
4. **Inaccessible timesheet rows**: shown as "Work item no longer available" with the person's hours and read-only cells (FR-021).
5. **Not found**: adding a row shows one message for every `work_item_not_found`, whatever the cause (FR-017).
6. **Approvals**: the Approve action sends the `version` the card was loaded with; on `timesheet_changed` the card reloads and says the week changed (FR-030).
7. **Reports**: every result shows "Computed at" from the payload (FR-044).
8. **User text** (descriptions, comments, rejection reasons, event titles, client names) is rendered as plain text.
9. **Strings** come from the `time-tracking` i18n namespace; `en` is the source and all locales carry the same keys.
10. **Duration input** accepts `1h 30m`, `1.5` and `90m`; the server's parse is authoritative.
