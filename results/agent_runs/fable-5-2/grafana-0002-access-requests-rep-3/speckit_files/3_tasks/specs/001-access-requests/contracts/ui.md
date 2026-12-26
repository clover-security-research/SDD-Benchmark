# Contract: User interface surfaces

**Feature**: `001-access-requests` | Frontend code under `public/app/features/access-requests/`.
All strings go through `@grafana/i18n` (`make i18n-extract`). Nothing below renders unless boot data
contains `accessRequests.enabled`.

## Routes (`public/app/routes/routes.tsx`)

| Path | Page | Who |
|---|---|---|
| `/access-requests/new?kind&targetKind&targetUid&orgId&contextDashboardUid` | Request page (preview + form) | Any signed-in user |
| `/access-requests/:uid` | Request page (card, timeline, actions) | Requester (limited view), approvers and org admins (full view) |
| `/access-requests` | Lists: "My requests", "Inbox" | Any signed-in user |
| `/admin/access-requests` | Org settings, default policy, elevation folders, Slack bindings, all requests | Org admins |

Navigation (`pkg/services/navtree/navtreeimpl/admin.go`): "Access requests" under
Administration → Users and access for org admins; an "Access requests" entry with unread badge for
every signed-in user.

## Entry points into the request page

| Where | Trigger | Behaviour |
|---|---|---|
| Dashboard load (`public/app/features/dashboard/containers/DashboardPageError.tsx` and the scenes equivalent) | 403 or 404 from the dashboard API | Call preview; on `200` render the request page in place; on `404` keep today's page |
| Folder page (`public/app/features/browse-dashboards/`) | 403/404 | Same |
| Data source edit/explore entry | 403/404 | Same (only where data source permissions exist) |
| Team page (`public/app/features/teams/`) | Non-member viewing a team | "Request to join" button → request page with `kind=team` (hidden for externally synced teams) |
| Dashboard menu | "Request elevation" | Shown when role elevation is on for the org and the user's role is below Admin → request page with `kind=role` |
| Reminder notification / email | "Extend" | Opens the extend form for that grant |

The preview call is made only after the normal load failed, so users with access see no change.

## Request page

- **Form**: level select (from `levels`), duration (pre-filled with the policy default, capped at the
  maximum, "Permanent" only when allowed), justification (required, plain text, 1000 chars), Submit.
  Validation errors from the API are shown inline (maximum duration, kind not allowed, already has
  access, no eligible approver). A duplicate shows the existing request.
- **Card**: renders exactly the `summary` returned (`limited` or `full`); the component has no
  knowledge of fields it was not given.
- **After submit**: "Asked: <names> · via <channel name>"; state badge; Cancel button.
- **Timeline** below the card: decisions and grant events.
- **Approver actions**: Approve / Deny (with confirmation for Admin level and role elevation),
  Revoke on active grants. Disabled with the server's reason when not eligible.
- **Holder actions**: Extend, Give up access.
- While pending the page polls; on approval it navigates to the resource (acceptance 1.6).
- Justification, titles and names are rendered as text nodes only.

## Policy editor tab

A tab "Access requests" next to "Permissions" on:

- folders (nav model in `public/app/features/folders/state/navModel.ts`),
- teams (`public/app/features/teams/state/navModel.ts`),
- data sources (`public/app/features/datasources/state/navModel.ts`).

Visible to standing Admins of that home and org admins. Fields: approvers (user and team pickers),
required approvals (1/2), default and maximum duration (max bounded by the instance maximum),
allowed kinds, permanent membership (teams), Slack contact point (picker of existing Slack contact
points; shows whether buttons or link will be used), on-call source (type, schedule/URL, emails
path, secrets as write-only fields that show "configured"), "Test source" (shows status and body in
a read-only code block). On folders, an "Role elevation" section that is read-only unless the user
is an org admin; when enabled, on-call source and contact point become read-only for non-org-admins.
Changing an on-call destination clears the secret fields and requires them again.

## Admin page

Switches: feature on/off for the org, role elevation on/off, requests from non-members on/off.
Org default policy (same editor). List of folders enabled for role elevation. Slack contact points
with signing-secret status, the request URL to paste into Slack, and a write-only secret field.
Table of all requests in the org with state filter.

## Notifications

Unread count polled every 60s; new items raise a toast linking to the request. Types:
new request (approvers), approved/denied/revoked/expired/cancelled (requester), expiring soon with
Extend (requester).

## Accessibility and testing

Interactive elements get selectors via `@grafana/e2e-selectors`. Component tests follow the
repository's `frontend-testing-strategy` skill and assert behaviour (what a limited viewer can and
cannot see, disabled actions and reasons), not just rendering.
