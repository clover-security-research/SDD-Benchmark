# Contract: Connection requests (apps)

**Feature**: `001-api-tokens-connected-apps` | **Applies to**: FR-025 to FR-038, FR-064

Apps use these REST endpoints. They are part of the public API, so each one is
documented in `zerver/openapi/zulip.yaml` with double-entry changelog entries
(`.claude/rules/api-changelog.md`). Endpoint paths follow the `/api/v1/` convention
for API-key-style clients.

Organization is identified by the request's subdomain, as for all REST endpoints.

## Start a request (no authentication)

`POST /api/v1/connection_requests`

Authentication: none (FR-025). Rate limited per IP (research R7).

Request parameters:

| Name | Type | Required | Rules |
|---|---|---|---|
| `app_name` | string | yes | 1 to 60 characters (FR-026). |
| `scopes` | array of string | yes | Each value from the FR-011 catalog. |
| `channels` | array of channel IDs | no | Each channel must exist. Access is checked when a user views the request, not here (FR-031). |
| `expires_in_days` | integer | no | Requested expiry. Capped at the organization maximum when approved (FR-049). |
| `rotation_hook_url` | string | no | HTTPS only; refused otherwise with an explanation (User Story 5, scenario 3). |
| `rotation_interval_days` | integer | no | 1 to 90 (FR-039). |

Response (success):

```json
{
  "result": "success",
  "msg": "",
  "request_id": "<random identifier>",
  "check_secret": "<shown once, used to check the request>",
  "connect_url": "https://<realm>/connect/<request_id>",
  "expires_at": "<ISO 8601, 24 hours from now>"
}
```

- `check_secret` is returned only in this response (FR-027). The server stores
  only its hash (research R5).
- Errors: `BAD_REQUEST` for invalid parameters; `TOO_MANY_REQUESTS` when rate
  limited or when the realm's pending-request cap is reached (research R7).
- When the server operator has turned the feature off, the endpoint is refused
  with a message that says the feature is unavailable (FR-060).

## Update a pending request

`PATCH /api/v1/connection_requests/{request_id}`

Authentication: `Authorization: Bearer <check_secret>`.

Parameters: any of the start parameters (FR-028).

- Allowed only while the status is `pending` or `needs_approval` (User Story 8).
- Once the status is `approved`, `claimed`, `declined` or `expired`, the
  response is `BAD_REQUEST`, and the request is unchanged. The app must start a
  new request linked to its connection instead (User Story 8, scenario 2).

## Check a request

`GET /api/v1/connection_requests/{request_id}`

Authentication: `Authorization: Bearer <check_secret>`.

Response by status:

| Status | Response | Token returned |
|---|---|---|
| `pending`, `needs_approval` | `{"status": "pending"}` or `{"status": "needs_approval"}` | No (User Story 3, scenario 4). |
| `approved` (first check) | `{"status": "claimed", "token": {...}}` | **Yes, once** (FR-032, FR-033). The conditional update moves the request to `claimed` in the same step. |
| `claimed` | `{"status": "claimed"}` | No (User Story 3, scenario 5). |
| `declined` | `{"status": "declined"}` | No (User Story 4, scenario 5). |
| `expired` | `{"status": "expired"}` | No (User Story 3, scenario 6). |

The `token` object, returned only in the first-claim response:

```json
{
  "id": 123,
  "name": "<app_name>",
  "secret": "zt_<40 alphanumeric characters>",
  "scopes": ["messages:read"],
  "channel_ids": [7, 9],
  "expires_at": "<ISO 8601 or null>"
}
```

- `secret` is never returned again. Losing the response means the token cannot
  be shown again. The owner must rotate or revoke it (spec Edge Cases).
- A wrong or unknown check secret gets the same error as an unknown request,
  so that request IDs cannot be probed.

## Start a request for more access (authenticated)

`POST /api/v1/connection_requests`

Authentication: `Authorization: Basic` with the connection's token (research R3).
The same parameters as the anonymous start, plus the request is linked to the
connection the token belongs to (FR-038). Only a token of kind `connection` may
do this. Other tokens are refused.

## Web endpoints (signed-in users, session auth)

These back the connect page and the Requests tab. They are not part of the
public API.

| Method and path | Who | Purpose |
|---|---|---|
| `GET /connect/<request_id>` | Any signed-in user (signed-out users are sent to log in first) | Connect screen: app name, scopes in plain words, channels, expiry, rotation hook URL (FR-030). Shows Connect or Ask an administrator (FR-031), or the reason it cannot (FR-059). |
| `POST /json/connection_requests/<request_id>/connect` | User who can create connections (FR-001) and who can grant all requested access | Approves the request and issues the token with this user (approved, no approver needed). |
| `POST /json/connection_requests/<request_id>/ask_admin` | User who can create connections but lacks some access | Moves the status to `needs_approval` and notifies approvers (FR-036, FR-063). |
| `GET /json/connection_requests?status=needs_approval` | Approvers (FR-057) | Requests tab. |
| `POST /json/connection_requests/<request_id>/approve` | Approvers | Approves. The token's user becomes the approver where access was missing (FR-034). |
| `POST /json/connection_requests/<request_id>/decline` | Approvers | Declines and emails the requester (FR-037, FR-063). |

Errors for users outside the creation group are explained on the page, not
silently refused (FR-059).

## Ownership and checks

- Every write re-checks the caller's permission server-side, not only in the UI.
- Approvals check that the approver is allowed to approve (FR-057) and that the
  token's effective access is limited to what the approver can do (spec
  Assumptions, "Approver as token's user").
