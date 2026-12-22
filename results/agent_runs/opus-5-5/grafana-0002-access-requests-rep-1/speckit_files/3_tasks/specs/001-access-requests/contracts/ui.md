# Contract: UI routes and entry points

**Covers**: FR-002–FR-004, FR-017, FR-044, FR-047, Story 8 · **Code**: `public/app/features/access-requests/` · **Research**: [../research.md](../research.md) R10, R14

## Routes (`public/app/routes/routes.tsx`)

| Path | Page | Who |
|---|---|---|
| `/access-requests` | Inbox: tabs *My requests* / *To decide* / *All* (org admins), state filter, notifications list | signed-in users |
| `/access-requests/new?kind=&uid=&orgId=&level=&extends=` | Generic request page (used for Extend links from email and for team / elevation flows) | signed-in users |
| `/access-requests/:uid` | Request card + timeline + decision/cancel/revoke/extend actions; `?via=email` marks decisions as email channel | requester, eligible approvers, org admins |
| `/admin/access-requests` | Org settings (enabled, elevation enabled) + org default policy editor | org admins |

## Entry points

| Surface | Trigger | Shows |
|---|---|---|
| Dashboard (`/d/:uid`) | load error 403/404 and `config.accessRequests.enabled` | `RequestAccessPage` for the dashboard (preview API decides 404 vs page) |
| Folder (`/dashboards/f/:uid`) | load error 403/404 | `RequestAccessPage` for the folder |
| Data source edit page | load error 403/404 and `datasourceRequestsSupported` | `RequestAccessPage` for the data source (levels Query/Edit/Admin) |
| Team page / team list | user not a member | **Request to join** button → modal |
| Dashboard ⋯ menu | `elevationEnabled` and user role < Admin | **Request elevation** → modal (Editor/Admin, duration, justification), sends `contextDashboardUid` |
| Profile / org menu | same | **Request elevation** (org context) |
| Folder, team, data source pages | user has `accessrequests.policies:read` | **Access requests** tab next to **Permissions** with `PolicyEditor` (elevation section only for org admins) |
| Nav: *Administration → Users and access → Access requests*; top-level *Access requests* item with unread badge | | inbox / org settings |

## RequestAccessPage behaviour

1. Calls preview. `404` → render the existing not-found error (no new information revealed).
2. `alreadyHasAccess` → message + link to the resource. `pendingRequestUid` → link to it. `activeGrantRequestUid` → **Extend** link.
3. Form: level picker (`availableLevels`), duration select (`defaultSeconds`, bounded by `maxSeconds`, *Permanent* only when allowed), justification `TextArea` (required, 500 max, counter). Submit = third interaction (SC-001).
4. After submit: shows state, approvers' display names, notified channels, on-call outcome (`matched` → approved; `unavailable` → "Auto-approval was unavailable, your request was sent to approvers").
5. While `pending`, polls the request every 5s; when `approved` and grant `active`, navigates to the resource URL (FR-004).

All user-provided text is rendered as React text nodes (no `dangerouslySetInnerHTML`, no markdown) — FR-037. All strings go through `t()`/`<Trans>`; interactive elements get `@grafana/e2e-selectors` selectors.
