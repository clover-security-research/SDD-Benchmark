# Contract: Frontend Routes and Entry Points

The code lives in `public/app/features/access-requests/`. Every entry point is gated by `config.featureToggles.accessRequests && config.accessRequests?.enabled` and the org settings (`GET /api/access-requests/settings`). All user text is rendered as React text nodes only: no `dangerouslySetInnerHTML` and no markdown rendering (FR-043). Strings go through `t()` / `<Trans>` (`make i18n-extract`). Interactive elements get `@grafana/e2e-selectors`.

## Routes (`public/app/routes/routes.tsx`)

| Path | Component | Purpose |
|------|-----------|---------|
| `/access-requests` | `AccessRequestsInboxPage` | tabs: *To review*, *My requests*, *Active grants* (org admins: *All*) |
| `/access-requests/new` | `NewAccessRequestPage` | query: `kind`, `targetType`, `targetUid`, `orgId`, `homeType`, `homeUid` (generic entry, elevation, runbooks) |
| `/access-requests/:uid` | `AccessRequestPage` | request card, timeline, decide/cancel/revoke/extend; polls every 5s while pending, then navigates to `targetUrl` on approval (US1 AS4) |
| `/admin/access-requests` | `AccessRequestsAdminPage` | org default policy and org settings (org admins) |

## In-place request prompt (FR-003)

`<AccessRequestPrompt kind target orgId />` replaces the not-found or forbidden state in:

- the dashboard scene loader's 404/403 handling (`public/app/features/dashboard-scene/pages/`): target `dashboard`, `home` = folder from the preview response;
- the folder browse page `/dashboards/f/:uid` when the folder fetch returns 403/404;
- the data source edit page `/connections/datasources/edit/:uid` when the fetch returns 403/404.

If preview returns `404 notRequestable`, the original not-found UI is shown unchanged (FR-011, US8 AS3).

## Other entry points

- Dashboard **⋯** (more) menu: "Request elevation" opens a modal with role (*Editor* / *Admin*, only roles above the current one), duration and justification. It sends `home = { type: 'folder', uid: <dashboard folder uid> }` (FR-005, US3 AS1).
- User profile page (`/profile`): a "Request role elevation" button that uses the org home (US3 AS2).
- Team page: a "Request to join" button for non-members (US6).
- Folder, team and data source pages: an "Approval policy" tab next to *Permissions*, shown when `accessrequests.policies:read` holds on the home (FR-027).
- Nav: an "Access requests" item with a badge from `/api/access-requests/counts` (research R-11).
- Expiry reminder: the inbox *Active grants* tab and the email link (`/access-requests/:uid?action=extend`) open the extend modal.
