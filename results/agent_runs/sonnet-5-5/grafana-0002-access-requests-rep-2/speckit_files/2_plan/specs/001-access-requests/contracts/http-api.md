# Contract: HTTP API

Base path `/api/access-requests`. All routes require sign-in and the `accessRequests` toggle (and the org setting). Otherwise the behavior is that of the route not existing. Errors use Grafana's standard `{message}` body.

| Method & path | Who | Purpose |
|---|---|---|
| `GET /preview?kind=&uid=&orgId=` | Any signed-in user | Minimal card, or an identical generic `404 not available` for missing and unseen targets. Approvers get extended details. |
| `POST /` | Any signed-in user | Create. Body: `{kind, targetKind, targetUid, orgId?, homeKind, homeUid, level, durationSeconds?, permanent?, justification}`. `homeKind` and `homeUid` are required and must be valid. `201` with the request. `400` for duration above max, unnecessary, out-of-scope, kind not allowed. `409` for a duplicate or pending cap. |
| `GET /` | Signed-in | List. Query `role=requester\|approver`, `state=`, `limit`, `page`. |
| `GET /{uid}` | Requester, resolved approver, org admin | Card with timeline and decisions. |
| `POST /{uid}/decision` | Resolved approver, org admin (never the requester) | `{decision: approve\|deny, channel: web\|email}`. `200` the updated request. `409` already decided. `403` not eligible or above own authority. |
| `POST /{uid}/cancel` | Requester | Withdraw a pending request. |
| `POST /{uid}/revoke` | Resolved approver, org admin | End an active grant early. |
| `POST /{uid}/extend` | Requester | Opens a linked request. Body as create, minus target fields. |
| `GET/PUT/DELETE /policies/{homeKind}/{homeUid}` | Admin on home, org admin | Read, replace or remove a policy. Secure fields are returned as `{configured: bool}` only. `403` otherwise. |
| `GET/PUT /policies/org-default` | Org admin | Default policy and org switches (`enabled`, `roleElevationEnabled`). |
| `POST /policies/test-source` | Admin on home, org admin | Test an on-call source. Returns `{ok, status, emails[], error?}`, output size-limited, secrets never echoed. |
| `POST /slack/actions` | Slack only (no session) | Slack interactive payload. It verifies `X-Slack-Signature` and timestamp, and maps the user by email. `401` on invalid signature with no state change. |

Email decision links open the frontend route `/access-requests/{uid}`.

Frontend routes: `/access-requests` (inbox), `/access-requests/{uid}` (card), and the request page, rendered in place of not-found and forbidden for dashboards, folders and data sources.

## Contact point change
The Slack integration gets an optional secure setting `signingSecret`.

## Metrics
`grafana_access_requests_total{kind,state}`, `grafana_access_requests_decision_seconds{channel}`, `grafana_access_requests_active_grants`, `grafana_access_requests_oncall_errors_total{source}`, `grafana_access_requests_revert_failures_total`.
