# Contract: REST API

**Feature**: `001-api-tokens-connected-apps` | **Documented in**:
`zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature
level ZF-XXXXXX).` and an `api_docs/unmerged.d/ZF-XXXXXX.md` changelog entry
(see `.claude/rules/api-changelog.md`). All paths are under `/api/v1/`
(Basic auth) and `/json/` (web session) as usual, unless noted.

Common conventions:
- Success: `{"result": "success", "msg": "", ...}`. Errors: Zulip's
  standard `{"result": "error", "code": ..., "msg": ...}`.
- **Token-management endpoints are marked `🔒`**: they accept a web session
  or the Full access key only; a token gets `403 MISSING_SCOPE` (FR-010).
- Secrets (`token`, `poll_secret`, `signing_secret`) appear **only** in
  the responses explicitly listed below (FR-006).
- Timestamps are UNIX seconds (integers), as elsewhere in the Zulip API.

## Token object (`ApiToken`)

```json
{
  "id": 17,
  "kind": "personal" | "bot" | "connection",
  "name": "Report script",
  "user_id": 10,
  "requested_by_user_id": null,
  "approved_by_user_id": null,
  "scopes": ["messages:read"],
  "allowed_channel_ids": [5, 9] | null,
  "last_four": "a9Zq",
  "date_created": 1765530000,
  "expires_at": 1768122000,
  "last_used_at": 1765540000 | null,
  "revoked_at": null,
  "rotation_interval_days": 30 | null,
  "rotation_hook_url": "https://vault.example.com/hook" | null,
  "next_rotation_at": 1768000000 | null,
  "can_edit": true
}
```
`can_edit` is `false` for requesters of approver-owned connections and for
administrators viewing others' tokens (they may only revoke) (FR-028).

## Endpoints

### `GET /tokens/me` — describe the current token (any token)
Auth: a token (any scope). With the Full access key or a session:
`400 BAD_REQUEST` "Not authenticated with an API token."
Response: `{"id", "name", "scopes", "allowed_channel_ids", "expires_at"}`.

### `GET /tokens` 🔒 — list
Query: `user_id` (optional; admins any user in realm, bot owners their
bots), `include_revoked` (bool, default false — "recently revoked" view,
30 days). Non-admins see tokens they own, their bots' tokens and
connections they requested (US5-AS2). Admins see all (US5-AS1).
Response: `{"tokens": [Token, ...]}`.

### `POST /tokens` 🔒 — create (FR-001, FR-002, FR-011)
Params: `name` (str 1–60), `scopes` (JSON list, non-empty),
`allowed_channel_ids` (JSON list | omitted), `expires_in_days` (7|30|90|365)
**or** `expires_at` (timestamp), `user_id` (optional, a bot the caller
owns), `rotation_interval_days` (1–90, requires hook),
`rotation_hook_url` (https).
Response: `{"token": "zt_…", "id": 17, "signing_secret": "…" | null}` —
the only time `token` is returned for a created token.
Errors: `403` not in `can_create_api_tokens_group` / guest; `400`
"You have reached the limit of 50 active API tokens." (10 for bots);
`400` expiry beyond maximum; `400` "Invalid channel ID" for inaccessible
channels (US2-AS7); `400` non-https hook.

### `PATCH /tokens/{id}` 🔒 — edit (token's user only)
Params: `name`, `scopes`, `allowed_channel_ids` (`null` is refused: a
channel-limited token cannot become unlimited by edit; use a new token),
`expires_at` (shorten only), `rotation_interval_days`, `rotation_hook_url`
(`""` clears). Increases of access record `API_TOKEN_ACCESS_INCREASED`.
Enabling rotation/hook the first time returns `{"signing_secret": "…"}`.
Changes take effect on the next request and on open event queues (FR-018).

### `POST /tokens/{id}/rotate` 🔒 — manual rotation (FR-034)
Params: `revoke_previous_immediately` (bool, default false).
Response: `{"token": "zt_…", "previous_valid_until": 1765616400 | null}`.

### `POST /tokens/{id}/test_delivery` 🔒 (FR-037)
Sends a sample payload (`"token": "zt_test_…"` placeholder, never a real
secret). Response: `{"delivered": true|false, "status_code": 200 | null,
"error": null | "destination_not_allowed" | "timeout" | "redirect" |
"connection_error"}`. For `destination_not_allowed` the UI names the
`[http_proxy] allow_addresses`/`allow_ranges` server settings.

### `DELETE /tokens/{id}` 🔒 — revoke / disconnect (FR-039, FR-041)
Allowed for: token's user; requester of a connection (disconnect); realm
administrators (any token in the realm). Idempotent.

### `GET /tokens/{id}/activity` 🔒 — Activity tab (FR-046)
Admins, and the token's user for their own tokens. Query: `anchor`,
`num_events`. Response: `{"events": [{"type": "created", "time": …,
"acting_user_id": …, "ip_address": "…" | null, "endpoint": "…" | null,
"extra_data": {…}}]}`.

## Connection requests

### `POST /api_token_requests` — start (unauthenticated, FR-020, FR-021)
Params: `app_name`, `scopes`, `allowed_channel_ids` (optional),
`expires_in_days` (optional), `rotation_hook_url` (optional),
`upgrade_token` (optional — the current `zt_…` secret of the connection to
upgrade, FR-031).
Response: `{"request_id": "…", "poll_secret": "zp_…", "connect_url":
"https://org.zulipchat.com/connect-app/<request_id>", "version": 1}`.
Errors: `400` tokens disabled for this organization/server;
`429 RATE_LIMIT_HIT` (per IP / per realm); `400` too many open requests;
`401 INVALID_API_KEY` if `upgrade_token` is not an active connection token
of this realm.

### `PATCH /api_token_requests/{request_id}` — modify (poll secret, FR-023)
Params: `poll_secret` + any of the start fields. Only in `pending`/
`needs_approval`; otherwise `400` "This request can no longer be
changed." Response: `{"version": n}`.

### `POST /api_token_requests/{request_id}/claim` — poll (FR-029)
Params: `poll_secret`. Wrong secret or unknown id: `404` "Invalid request"
(identical for both, US3-AS4).
Response: `{"status": "pending" | "needs_approval" | "declined" |
"expired" | "claimed"}` or exactly once `{"status": "approved", "token":
"zt_…", "token_id": 17, "expires_at": …, "signing_secret": "…" | null}`.
Upgrade requests return `{"status": "approved", "token_id": 17}` without a
secret (the app keeps its existing one).

### `GET /api_token_requests` 🔒 — Requests tab
Approvers (`can_approve_app_connections_group`): all `needs_approval`
requests in the realm. Others: their own. Each item includes
`request_id`, `app_name`, `requester_id`, `scopes`, `allowed_channel_ids`,
`expires_in_days`, `rotation_hook_url`, `upgrade_of_token_id`, `version`,
`status`, `date_created`, and for the viewer `missing_scopes` /
`missing_channel_ids` (items the viewer cannot grant, US4-AS3).

### `POST /api_token_requests/{request_id}/connect` 🔒 — self-approve (FR-025)
Params: `version`. Only by the bound requester, only if every scope and
channel is within their access. Stale `version`: HTTP 400 with error
code `REQUEST_CHANGED` "This request changed — please review it again."

### `POST /api_token_requests/{request_id}/ask_admin` 🔒 (FR-026)
Params: `version`. Moves to `needs_approval` and DMs approvers once.

### `POST /api_token_requests/{request_id}/approve` 🔒 (FR-027)
Params: `version`. Only members of `can_approve_app_connections_group`
(non-guests) who personally hold all requested (for upgrades: resulting)
access. Stale version → `REQUEST_CHANGED`. Token's user = approver.

### `POST /api_token_requests/{request_id}/decline` 🔒 (FR-030)
Requester or approver.

## Organization settings (via existing `PATCH /realm`)

- `can_create_api_tokens_group` (group-setting value; admins)
- `can_approve_app_connections_group` (group-setting value; owners only)
- `api_token_max_lifetime_days` (`null`, 30, 90, 180, 365; admins)

Returned in `POST /register` `realm_*` initial state and `realm`/
`update_dict` events, as for other realm settings. `GET /server_settings`
and `POST /register` additionally return `api_tokens_enabled` (server
setting) so clients can hide the UI.

## Authentication changes (existing endpoints)

- HTTP Basic `email:zt_…` and `?api_key=zt_…` (uploads, incoming webhooks)
  accepted (FR-007). Wrong email, expired, revoked, rotated-out, disabled
  server setting, unclaimed: `401 INVALID_API_KEY` with the same message as
  today (FR-008).
- New error code `MISSING_SCOPE` (HTTP 403), documented in
  `api_docs/rest-error-handling.md`:
  `{"code": "MISSING_SCOPE", "msg": "This API token does not have the required scope: messages:send", "required_scope": "messages:send"}`.

## Web pages (not REST)

- `GET /connect-app/<request_id>` — server-rendered connection screen,
  login required (research R8). Shows app name (escaped, with
  "not verified by Zulip" warning), plain-word scopes, channels, expiry,
  hook URL, "will act as <you|the approver>", and **Connect** / **Ask an
  administrator** / **Decline** buttons posting `version`.
