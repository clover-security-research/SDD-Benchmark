# Contract: Web UI surfaces, routes and client modules

**Feature**: `001-time-tracking` | App: `apps/web` (React Router, MobX). Routes are added in `apps/web/app/routes/core.ts`.
All surfaces are hidden when the instance flag `IS_TIME_TRACKING_ENABLED` is off.

## Routes & screens

| Route | Screen | Story |
|---|---|---|
| `:workspaceSlug/time/timesheet` (`?week=YYYY-MM-DD`) | My timesheet: week grid, add row box (search, paste link/identifier/UUID), "Goes to: …", Submit week, status banner, calendar chips, CSV import | US2, US3, US7 |
| `:workspaceSlug/time/approvals` | Approval cards, comments, Approve, Reject (reason dialog), multi-select "Approve selected" with per-week outcome toast list | US3 |
| `:workspaceSlug/time/reports` | Built-in report tabs + custom builder; "as of HH:MM" label | US5 |
| `:workspaceSlug/time/reports/:reportId` | Saved/shared report, computed for the viewer | US5 |
| `:workspaceSlug/time/exports` | Billing/payout export forms, history, Download, Mark as sent (admins & billing managers only; route guarded) | US6 |
| `:workspaceSlug/settings/time-tracking` | Default approver, rounding, calendar suggestions, "Calendar servers on your network" (admins) | US8 |
| `:workspaceSlug/settings/billing-rates` | Rate card + audit log (admins & billing managers) | US4 |
| `:workspaceSlug/settings/members` (existing) | New "Billing manager" toggle column (admins only) | US4 |
| `:workspaceSlug/settings/projects/:projectId/time-tracking` | Client name, Billable by default (project admins) | US8 |
| Work item detail / peek overview (existing) | New **Time** tab in the activity tabs; timer button in header | US1 |
| Workspace header (existing) | Running timer chip `⏱ KF-142 · 00:14:32`, click → stop form | US1 |
| Timesheet side panel | Calendar feed panel: host, last sync, status, plain-text excerpt in `<pre>`, Sync now, Disconnect | US7 |

## Client modules

| Layer | Path |
|---|---|
| Types | `packages/types/src/time-tracking/{entry,timesheet,approval,rate,report,export,calendar,settings}.ts` |
| Constants | `packages/constants/src/time-tracking.ts` |
| Utils | `packages/utils/src/time-tracking/{duration,week}.ts` (`parseDuration`, `formatMinutes`, `getWeekStart`) |
| Services | `packages/services/src/time-tracking/{time-entry,timer,timesheet,approval,rate-card,report,export,calendar,settings}.service.ts` |
| Stores | `apps/web/store/time-tracking/*.store.ts`, registered on `RootStore` as `timeTracking` |
| Hooks | `apps/web/hooks/store/time-tracking/use-*.ts` |
| Components | `apps/web/components/time-tracking/**` |
| i18n | `packages/i18n/src/locales/<lang>/time-tracking.json` (all locales, same keys) |

## UI invariants (tested)

- Money is rendered only when the API returned it. Components never compute value from rate on the client.
- The calendar response excerpt is rendered as a text node in `<pre>`. No HTML rendering and no auto-linking.
- The full calendar URL is never displayed. After save the input is cleared and only `host` is shown.
- Approve sends the `version` of the card as rendered. On `timesheet_changed` the card is replaced by the returned fresh card and a notice is shown.
- The timer elapsed time is derived from the server `started_at` and `server_now` offset, so ticking is local only.
- Daily totals over 24 h show a warning, not an error (edge case).
