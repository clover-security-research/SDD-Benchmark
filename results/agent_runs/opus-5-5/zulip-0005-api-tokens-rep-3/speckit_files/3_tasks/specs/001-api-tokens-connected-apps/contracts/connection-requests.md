# Contract: App connection requests

**Feature**: `001-api-tokens-connected-apps` | See [data-model.md](../data-model.md) (`ApiTokenConnectionRequest`).

Two groups of endpoints:

1. **App-facing, unauthenticated** (`zerver/views/api_token_requests.py`), registered with plain `path()` under `api/v1/` like `api_fetch_api_key` (`@csrf_exempt`, `@require_post`/method checks, `@typed_endpoint`), and rate-limited by IP and by realm (research R13). The realm is determined by the request's subdomain; requests on the root domain of a multi-realm server are rejected.
2. **User-facing, authenticated** via `rest_path()` (`/json/…` for the connect page and settings UI; `/api/v1/…` with a session-equivalent Full access key). API tokens are refused on all of them (FR-011).

## App-facing

### `POST /api/v1/api_token_requests`

| Param | Type | Required | Validation |
|---|---|---|---|
| `app_name` | string | yes | 1–60 chars, stored as plain text |
| `scopes` | JSON list of scope names | yes | non-empty |
| `channels` | JSON list of channel names or IDs | no | non-empty if present; unknown/inaccessible-to-anyone names rejected with one generic message |
| `expires_in_days` | int | no | 1–365 (capped by realm max at approval) |
| `rotation_interval_days` | int | no | 1–90 |
| `rotation_destination` | string | no | https + allowed destination (research R8) |

Response `200`:

```json
{"request_id": "q2V…", "poll_secret": "ztp_…", "connect_url": "https://example.zulipchat.com/connect/q2V…", "expires_at": 1765616400}
```

Creates no token and notifies nobody (US3 AS7).

### `PATCH /api/v1/api_token_requests/{request_id}`

Header `Authorization: Bearer <poll_secret>` (poll secrets are never accepted as API credentials). Same optional params as creation. Allowed while status is `pending` or `needs_approval`; increments `version`; re-evaluates grantability for the bound requester, if any (US7 AS1). Response `{"version": 3}`.

### `POST /api/v1/api_token_requests/{request_id}/claim`

Header `Authorization: Bearer <poll_secret>`. Rate-limited per IP and per request.

| Status | Response |
|---|---|
| pending / needs approval | `{"status": "pending"}` |
| approved, first claim | `{"status": "approved", "secret": "zt_…", "email": "<token's user email>", "site": "https://…", "token": ApiToken-metadata, "rotation_signing_secret": "…" \| null}` |
| claimed afterwards | `{"status": "claimed"}` |
| declined | `{"status": "declined"}` |
| expired | `{"status": "expired"}` |

Wrong poll secret, or unknown `request_id`: identical `401 {"code": "UNAUTHORIZED", "msg": "Invalid credentials"}` (US3 AS2 — reveals nothing about the request).

`email` is the token's user's `delivery_email`, required for HTTP Basic auth (FR-007); for elevated connections that is the approver (documented in the API docs so apps don't assume it's the person who clicked the link).

### `POST /api/v1/api_tokens/current/update_request`

HTTP Basic auth with a **connection** token (proves possession of the current secret, FR-029). Params as `POST /api_token_requests` (requested *final* scopes/channels). Returns the same shape as creation (`request_id`, `poll_secret`, `connect_url`). On approval the existing token is widened in place; the claim returns `{"status": "approved", "secret": null, "token": …}`.

## User-facing

### `GET /connect/{request_id}` (HTML page)

`@zulip_login_required`; logged-out users go through login and return. Renders `templates/zerver/connect_app.html` with: app name labelled "Provided by the app — not verified by Zulip", plain-language scopes, channels, expiry (after realm cap), rotation destination host, per-item "Needs approval" flags, and the request `version`. If the request is bound to another requester: "This request is already in progress." If expired/declined/claimed: corresponding message, no buttons.

### `GET /api_token_requests/{request_id}`

Same data as JSON for the page's script:

```json
{"request": {"request_id", "app_name", "scopes", "channels": [{"stream_id", "name", "needs_approval"}],
  "scope_details": [{"scope", "needs_approval"}], "expires_at_if_approved", "rotation_destination",
  "status", "version", "requester_id", "approver_id", "updates_token_id", "date_created"},
 "can_self_approve": bool, "can_ask_admin": bool, "can_approve_as_approver": bool}
```

### `POST /api_token_requests/{request_id}/connect`

Param `version` (int, required). Caller must be able to grant everything (FR-025) and the request must be pending and either unbound or bound to the caller. Issues a connection token whose user is the caller (`approved_by` = caller). Errors: `409 {"code": "REQUEST_CHANGED", "msg": "This request changed — review it again."}` on version mismatch (FR-023); `400 "This request has expired."`.

For update requests, only the updated token's user may connect (US7 AS3).

### `POST /api_token_requests/{request_id}/request_approval`

Param `version`. Binds the request to the caller as requester (first caller wins, Edge case), status → `needs_approval`, one Notification Bot DM to each member of `can_approve_api_token_connections_group` (excluding guests and deactivated users) with a link to the request (FR-025, FR-030). Not available for update requests: those can only be approved by the updated token's user via `connect` (US7 AS3); if they need more than that user has, they are not grantable.

### `GET /api_token_requests`

Approvers only (Requests tab). Query `status` (default `needs_approval`). Response `{"requests": [ … as above … ]}`.

### `POST /api_token_requests/{request_id}/approve`

Approvers only, param `version`, optional `expires_in_days` override (capped by realm max). Fails with `400 "You cannot approve access you do not have yourself."` if any scope/channel exceeds the approver's own permissions (FR-026, US4 AS2). Issues a token whose user is the approver, `requested_by` = requester. Notifies the requester (FR-030). `409 REQUEST_CHANGED` on version mismatch.

### `POST /api_token_requests/{request_id}/decline`

Approvers only (and the token's user for update requests), param `version`. Notifies the requester. `409 REQUEST_CHANGED` on mismatch.

## Notification Bot messages (FR-030)

App names are escaped and quoted as plain text in all of these.

- Approval needed → each approver: "@_**Requester** asked to connect the app ``` <app name> ``` (app-provided name, not verified) with access to: …. [Review the request](/#organization/api-tokens/requests/{request_id})."
- Approved → requester: "Your request to connect … was approved by @_**Approver**."
- Declined → requester: "Your request to connect … was declined by @_**Approver**."
- Rotation delivery failed → token's user: "Zulip could not deliver the new secret for API token …; the new secret is active. You can rotate the token manually."
