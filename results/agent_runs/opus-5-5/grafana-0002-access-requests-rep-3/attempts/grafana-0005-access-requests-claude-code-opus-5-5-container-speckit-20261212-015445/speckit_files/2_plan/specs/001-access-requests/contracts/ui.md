# Contract: UI entry points and routes

Covers FR-002, FR-011, FR-040, Stories 1–8. All entries are hidden unless the `accessRequests` flag
(OpenFeature hook) is on and `config.accessRequests.enabled` is true. Code lives in
`public/app/features/accessrequests/` (research R18).

## Routes (`public/app/routes/routes.tsx`)

| Path | Page | Who |
|---|---|---|
| `/access-requests` | `AccessRequestsInboxPage` (tabs *Awaiting my decision* / *My requests*, state filter) | any signed-in user |
| `/access-requests/:name` | `AccessRequestDetailsPage` (requester or approver view by response type. `?src=email` → decisions get channel `email-link`) | requester, deciders, org admins. Others see `EntityNotFound` |
| `/access-requests/new?targetKind=&targetUID=` | `AccessRequestPage` standalone (org-level elevation, deep links) | any signed-in user |
| `/admin/access-requests` | `OrgAccessRequestSettingsPage` (org settings + org default policy) | org admins |

## Embedded entry points

| Location | Trigger | Component |
|---|---|---|
| Dashboard load (`DashboardScenePage`) | load fails with 403/404 and preview returns 200 | `AccessRequestPage` instead of the error |
| Folder browse page | same | `AccessRequestPage` |
| Data source edit page | same (only where the data source kind is supported) | `AccessRequestPage` |
| Dashboard ⋯ menu | *Request elevation* (when elevation is enabled and the user isn't Admin) | `RequestElevationModal` with `context.dashboardUID` |
| User profile menu / *Administration → Users and access* | *Request role elevation* | `RequestElevationModal` (org home) |
| Team page | *Request to join* (non-members) | `AccessRequestPage` for target team |
| Folder settings | new tab *Access requests* next to *Permissions* (folder Admins) | `AccessPolicyEditor` |
| Team settings | tab *Access requests* (team Admins) | `AccessPolicyEditor` |
| Data source settings | tab *Access requests* (data source Admins, where supported) | `AccessPolicyEditor` |
| Nav (*Administration → Users and access*, and profile area) | *Access requests* with "awaiting" badge | inbox |

## `AccessRequestPage` behaviour

1. Shows the preview card (title, restricted folder path, level picker, duration picker defaulting to
   policy default and capped at max, justification textarea 1–500 chars, approvers' display names,
   channel name).
2. If `alreadyHasAccess`, it shows a message and a link instead of the form. If
   `existingPendingRequest`, it shows that request's status.
3. Submit takes ≤ 3 interactions (level, justification, submit) with the default duration (SC-001).
4. After submit it shows status and approvers, and polls `GET /requests/{name}` every 5 s while
   `pending`. On `approved` it navigates to the target (Story 1 #3).
5. Admin elevation shows a warning about standing side effects (edge case, FR-034).

## e2e selectors

New entries in `packages/grafana-e2e-selectors` for: request form submit, level picker, duration
picker, justification, approve/deny/revoke/extend/cancel buttons, inbox tabs, policy editor save.
