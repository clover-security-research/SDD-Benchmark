# Contract: Public API (`/api/v1`, documented in OpenAPI)

Paths and field names are provisional; they must be written into `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip X.Y (feature level ZF-XXXXXX).` notes and an `api_docs/unmerged.d/ZF-*.md` entry.

Common error shape is Zulip's: `{"result": "error", "msg": "...", "code": "..."}`. New error codes: `API_TOKEN_SCOPE` (scope or channel limit refused), `API_TOKEN_REQUEST_EXPIRED`, `API_TOKEN_REQUEST_CONFLICT` (stale `version`).

Token secrets use the format `zat_` + 40 alphanumerics and are used exactly like an API key: basic auth with the owner's email, or the `api_key` URL parameter of incoming-webhook URLs (which needs `send_messages`).

## GET `/api/v1/api_tokens/current`

Auth: any valid token (scope not required). A full-access key returns `{"kind": "full_access_key", "scopes": [all nine]}`.

Response 200:

```json
{
  "result": "success", "msg": "",
  "id": 12, "name": "Reporting tool", "kind": "personal",
  "scopes": ["read_messages", "read_channels"],
  "channel_ids": [4, 9], "channels": [{"id": 4, "name": "project-a"}, {"id": 9, "name": "project-b"}],
  "expires_at": 1798000000
}
```

(FR-015). `channel_ids` is `null` when unlimited. Channels the owner can no longer access are omitted.

## POST `/api/v1/api_token_requests` (no authentication; rate limited)

Body (form or JSON, following Zulip conventions): `app_name` (1–60 chars), `scopes` (list), optional `channel_ids`, optional `expiry_days`, optional `rotation_destination_url`, optional `rotation_interval_days`, optional `existing_token_id`.

Response 200: `{"request_id": "<32 chars>", "polling_secret": "<shown once>", "connect_url": "https://org.example.com/connect/<request_id>", "expires_at": <unix>}`.

Errors: 400 invalid scope/name/interval/destination; 429 rate limited. Grants nothing (FR-016).

## GET `/api/v1/api_token_requests/{request_id}` (no auth; `polling_secret` parameter)

Responses (`status` field):

| status | extra fields |
|---|---|
| `pending` | — |
| `needs_approval` | — |
| `approved` | `api_key` (token secret), `email` (owner's email), `expires_at` — returned exactly once; the server then marks the request claimed |
| `claimed` | — (no secret) |
| `declined`, `expired` | — |

Wrong secret, unknown id, or another realm's id: identical 404-style error, indistinguishable (R10). Rate limited per IP and request.

## PATCH `/api/v1/api_token_requests/{request_id}` (no auth; `polling_secret`)

Body: any of `scopes`, `channel_ids`, `app_name`, `expiry_days`, `rotation_destination_url`, `rotation_interval_days`. Only in pending states. Increments `version`. Returns the new representation. 400 if no longer pending.

## Enforcement behaviour visible to all existing endpoints

For token-authenticated requests, any endpoint may additionally return `403`/`API_TOKEN_SCOPE` when the token lacks the access type, the route has no access type, or a channel-limited token is used with a route not safe for channel limits. Expired/revoked tokens return the same error as an invalid API key.

## Realm properties (documented in `/register`, `PATCH /realm`, realm update events)

`can_create_api_tokens_group`, `can_approve_api_token_connections_group` (group setting values), `api_token_max_lifetime_days` (null, 30, 90, 180, 365).
