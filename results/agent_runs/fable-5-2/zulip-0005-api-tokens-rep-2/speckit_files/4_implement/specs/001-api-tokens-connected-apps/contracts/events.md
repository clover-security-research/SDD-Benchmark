# Contract: Real-time Events, Notifications and Emails

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R6, R11, R13)

## New events for the web app

Delivered only to session and Full access key queues, never to a queue
opened with a token. None contains a secret.

### `api_token`

```json
{"type": "api_token", "op": "add", "api_token": { …Token… }}
{"type": "api_token", "op": "update", "api_token_id": 41, "data": {"name": "…"}}
{"type": "api_token", "op": "remove", "api_token_id": 41}
```

Recipients: the token's user, the owner of the token's bot, the requester of
the connection, and organization administrators. The `Token` object is the
one in [rest-api.md](./rest-api.md#token-object), shaped for each recipient
(a requester of an elevated connection receives the reduced form).

### `app_connection_request`

```json
{"type": "app_connection_request", "op": "add", "request": { …Request… }}
{"type": "app_connection_request", "op": "update", "request": { …Request… }}
{"type": "app_connection_request", "op": "remove", "request_id": "k3…"}
```

Recipients: members of `can_approve_app_connections_group` (requests
awaiting approval) and the bound requester.

### Initial state (`POST /register`)

- `realm_can_create_api_tokens_group`,
  `realm_can_approve_app_connections_group`,
  `realm_max_api_token_lifetime_days`, with the `realm` fetch type.
- `server_api_tokens_enabled`.
- Token and request lists are fetched by the settings panels through the
  REST API when opened, not included in the initial state.

## Event delivery to token queues

See [scope-catalog.md](./scope-catalog.md#real-time-event-types-by-scope).
A queue opened with a token:

- can be read and deleted only with that same token;
- receives only event types its scopes allow, and for a channel-limited
  token only events for listed channels;
- stops when the token is revoked, expires or is disabled; narrows when its
  channels are reduced; and requires re-authentication when a previous
  secret's overlap ends.

After such a stop the client's next `GET /events` receives the invalid
credentials response (or `BAD_EVENT_QUEUE_ID` if it re-authenticated with a
still-valid secret).

## Notification Bot direct messages

App and token names are rendered as literal text (research R13).

| When | To | Content |
|---|---|---|
| Ask an administrator | Every approver | Requester, app name (marked unverified), link to the Requests tab entry. |
| Request approved | Requester | App name, who approved, what was granted. |
| Request declined | Requester | App name, who declined. |
| Request expired while awaiting approval | Requester | App name. |
| Token revoked by someone else | Token's user, and requester if different | Name, who revoked it. |
| Rotation deliveries exhausted | Token's user | Name, last outcome code, how to rotate manually. No payload. |

## Emails

Templates in `templates/zerver/emails/`.

| Template | To | Content |
|---|---|---|
| `api_token_created` | Token's user | Name, scopes in plain words, channels, expiry, link to manage or revoke. For connections: app name (unverified) and requester. Never the secret. |
| `api_token_expiring` | Token's user, and requester if different | Sent 7 days and 1 day before expiry. Name, expiry, link. |
