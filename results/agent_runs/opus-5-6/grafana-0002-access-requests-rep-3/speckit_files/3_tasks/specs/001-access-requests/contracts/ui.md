# Contract: User interface

**Spec**: [../spec.md](../spec.md) | **API**: [http-api.md](./http-api.md)

All of it is behind the `accessRequests` toggle. With it off, every page behaves as it does today. Strings use `@grafana/i18n`; interactive elements get versioned `@grafana/e2e-selectors`.

| Place | File | Change |
|---|---|---|
| Dashboard error | `features/dashboard/containers/DashboardPageError.tsx` | On 403 or 404, show `RequestAccessPage`. Not for snapshots, provisioning previews or public dashboards |
| Folder error | `features/browse-dashboards/BrowseDashboardsPage.tsx` | Handle the folder query's error, which it ignores today |
| Data source error | `features/datasources/components/EditDataSource.tsx` | Same, when data source requests are available |
| Link to another org | App shell, before the page loads | If `orgId` is not the current org after load, show the request page and call no resource API |
| Dashboard **⋯** menu | `features/dashboard-scene/scene/new-toolbar` and `NavToolbarActions.tsx` | **Request elevation**, hidden when unavailable |
| Team page | `features/teams/TeamPages.tsx` | **Request to join**, for signed-in users who are not members, including when the team cannot be loaded |
| Policy tab | Folder, team and data source pages, next to *Permissions* | `PolicyEditor` |
| Contact point page | `alerting/unified/components/contact-points/EditContactPoint.tsx` | Signing secret for Slack contact points |
| Top bar | `core/components/AppChrome/TopBar` | Inbox link with pending count, refreshed every 60 s while visible |
| Administration | *Users and access → Access requests* | Org settings, default policy, active and overdue grants |

## Request page

1. Call preview. If it returns 404, show the original error.
2. Form: level, duration (default filled in), justification with a counter. Permanent appears only if allowed.
3. After submitting, show the state and timeline. Poll every 5 s while visible, slowing to 30 s after 5 minutes.
4. When the grant is active, reload permissions, check that the target loads, then open it. If it does not load within 60 s, offer a **Try again** button.
5. State that access created using the grant ends with it (FR-029), before submitting an Edit or Admin request or an elevation, and again once it is granted.

## Approver page

The same route, using the approver view. **Approve** and **Deny** are always explicit clicks. `?action=approve` in a link is ignored. After a 409 the page shows the existing decision.

## Policy editor

- States that an on-call approval satisfies a two-person policy.
- The elevation section is read-only unless `canEditDelegation`, with a warning that admins of a listed team decide who is in it.
- Saved secrets show as "configured" and are cleared when type or address changes.
- When buttons need confirmation, shows who must confirm and why.

All user text is rendered as text by React. `dangerouslySetInnerHTML` and the Markdown renderer must not be used for it.
