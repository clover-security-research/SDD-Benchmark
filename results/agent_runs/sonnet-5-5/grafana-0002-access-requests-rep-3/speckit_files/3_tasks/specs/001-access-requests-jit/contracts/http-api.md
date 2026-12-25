# Contract: HTTP API

Base: `/api/access-requests`. All routes require a signed-in user except the Slack interaction route. All routes respond `404` when the feature toggle or the org switch is off. JSON bodies, errors as `{ "message": string, "messageId": string }`. Reads never return secrets.

| Method and path | Purpose | Authorisation | Main errors |
|---|---|---|---|
| `POST /preview` | the card before submission (FR-009), for `{kind, targetType, targetUid, orgId?}` | signed in; rate limited (FR-006) | 404 unknown target; 429 |
| `POST /` | create a request (FR-001 to FR-008) | signed in, self only | 400 validation or home mismatch (FR-015); 409 duplicate or already has access; 403 kind not allowed; 429 |
| `GET /` | inbox: `?role=requester\|approver&state=&page=` | own requests; approver or org admin for the approver view | |
| `GET /{uid}` | the full card and timeline (FR-010 to FR-012) | requester, resolved approver, or org admin | 404 for everyone else |
| `POST /{uid}/decisions` | `{outcome: approve\|deny}`, channel `web` | resolved approver or org admin, not the requester, standing access (FR-016, FR-021) | 403; 409 already decided |
| `POST /{uid}/cancel` | cancel a pending request | requester | 409 |
| `POST /{uid}/revoke` | end an active grant early (FR-036) | approver or org admin, standing | 409 |
| `POST /{uid}/extend` | `{durationSeconds, justification}` creates a linked request (FR-034) | requester of the active grant | 409 grant ended; 400 over the policy maximum |
| `GET /policies?scopeType=&scopeUid=` | read the policy with its effective limits and warnings (FR-040) | `access.policies:write` or read of the home | |
| `PUT /policies` | create or update a policy | `access.policies:write` standing (FR-039) | 400 invalid; 403 |
| `POST /policies/test-source` | run the on-call lookup, return `{status, body}` (FR-047) | `access.policies:write` | 400 blocked address |
| `GET/PUT /org-settings` | org switches (FR-042) | org admin | |
| `POST /slack/interactions` | Slack button callback | HMAC signature only; see slack-interactivity.md | 401 on bad signature |

## Create request body
```json
{
  "kind": "resource|team|role",
  "targetType": "dashboard|folder|datasource|team|org",
  "targetUid": "string",
  "level": "View|Edit|Admin|Query|Member|Editor",
  "durationSeconds": 7200,
  "justification": "up to 500 chars, plain text",
  "homeType": "folder|team|datasource|org",
  "homeUid": "optional, must equal the derived home",
  "viewedDashboardUid": "role elevation only",
  "orgId": "optional, cross-org"
}
```
Response `201`: `{uid, state, approvers:[{login,name}], autoApproved:boolean, expiresAt}`.

## Card response (shape)
`{uid, kind, state, level, durationSeconds, justification, requester:{login,name}, target:{title, folderPath, description}, approvers:[{login,name}], timeline:[{outcome, by, channel, at}], grant?:{startsAt, endsAt, state}, details?: {...}}`. The `details` object (dashboards in a folder, data source URL/database/user, admin holders, where notified) is returned only to approvers and org admins.
