# Contract: Connection requests

Two audiences use this contract: the **app** (not signed in; knows only
a request ID and a request secret) and **people** in the organization
(signed in through the web app).

## App-facing endpoints

Plain `path()` views under `/api/v1/`, CSRF-exempt, on the
organization's own address. The request secret travels only in `POST`
bodies. Every answer for a wrong secret is byte-for-byte the answer for
a request ID that does not exist. Rate limits are in research R13.

### `POST /api/v1/app_connections/requests` — start

| Parameter | Required | Notes |
|---|---|---|
| `app_name` | yes | 1–60 characters; refused if only whitespace or invisible characters |
| `scopes` | yes | JSON list, non-empty, all known |
| `channels` | no | JSON list of channel names. Never validated against existing channels in the response. |
| `expires_at` | no | Timestamp |
| `rotation_hook_url` | no | Must pass [rotation-hook.md](./rotation-hook.md) |

```json
{
  "result": "success",
  "msg": "",
  "request_id": "4c1f3f0e-6d0f-4c0e-9a57-0e3d3c9f7a11",
  "request_secret": "zr_…40 characters",
  "connect_url": "https://example.zulipchat.com/connect/4c1f3f0e-6d0f-4c0e-9a57-0e3d3c9f7a11",
  "expires_at": 1798761600
}
```

Nothing is granted and nobody is notified.

### `POST /api/v1/app_connections/requests/{request_id}/update`

Parameters: `request_secret`, plus any of the start parameters.
Accepted only while the status is `pending` or `needs_approval`.
Increments `version`. If it adds a scope or a channel, asks for a later
expiry, or changes the hook address while the status is
`needs_approval`, the status returns to `pending` and the request
leaves the approvers' list until the requester submits it again.

### `POST /api/v1/app_connections/requests/{request_id}/claim` — check

Parameter: `request_secret`.

| Status | Response |
|---|---|
| `pending`, `needs_approval` | `{"status": "pending"}` |
| `approved`, first successful call | `{"status": "approved", "secret": "zt_…", "email": "…", "token_id": 17, "scopes": […], "expires_at": …, "rotation_signing_secret": "zs_…"}` — status becomes `claimed` |
| `claimed` | `{"status": "claimed"}` |
| `declined` | `{"status": "declined"}` |
| `expired` | `{"status": "expired"}` |

Exactly one of several simultaneous calls gets the secret.
`rotation_signing_secret` is present only if a hook was requested. The
response lists scopes but not channel names; the app reads its own
channels with `GET /api_tokens/self`.

### `POST /api/v1/api_tokens/self/expansion_requests` — expand

Authenticated with the connection's **current** token secret (a
previous secret in its 24-hour period is not accepted). Parameters:
`scopes` and/or `channels` to add, optional `expires_at`. Creates a
request with `expands_token` set and returns the same body as start.
Without a valid current token the answer is the normal wrong-key
response and nothing is created.

## The connect screen

`GET /connect/{request_id}` is a server-rendered page behind
`zulip_login_required` for that organization; a visitor who is not
signed in is sent to sign in and returned here.

It shows: the app name with the statement that it was supplied by the
app and is not verified; "only continue if you started this connection
yourself"; each scope in plain words; channels; expiry (or a chooser
defaulting to 90 days when none was requested); the rotation hook's
host; whether this is a new connection or an expansion of a named
existing one. Items the viewer cannot grant are marked **Needs
approval**. Channels the viewer cannot see appear only as a count.

| Viewer | What they can do |
|---|---|
| Guest | Told they cannot connect apps; nothing else happens |
| Member not in `can_create_api_tokens_group` | Told they are not allowed to connect apps |
| Member, everything within their access | **Connect**, **Decline** |
| Member, something beyond their access | **Ask an administrator**, **Decline** |
| Not the requester and not an approver, after someone else acted | Same page as for a request that does not exist |

## People-facing endpoints

`rest_path` routes; web session or a human's Full access key; never a
token.

| Method and route | Who | Purpose |
|---|---|---|
| `GET /app_connections/requests` | approvers | Requests in `needs_approval`, latest version (the Requests tab) |
| `GET /app_connections/requests/{request_id}` | requester, approvers; any member while nobody has acted | One request as the viewer may see it, with `version` and per-item `needs_approval` flags |
| `POST /app_connections/requests/{request_id}/connect` | member for whom everything is within their own access | Parameters: `version`, optional `expires_at`. Makes the caller requester, approver and token's user. |
| `POST /app_connections/requests/{request_id}/ask` | member | Parameter: `version`. Makes the caller the requester, sets `needs_approval`, notifies approvers. |
| `POST /app_connections/requests/{request_id}/approve` | approver | Parameters: `version`, optional `expires_at`. |
| `POST /app_connections/requests/{request_id}/decline` | requester or approver | Parameter: `version`. |

### Rules for connect and approve

| Rule | Result when broken |
|---|---|
| `version` equals the current version | `EXPECTATION_MISMATCH`; the client reloads and shows the current version; nothing is granted |
| Status allows it (`pending` for connect and ask; `needs_approval` for approve) | Same error as a request that does not exist |
| Every scope and channel is within the acting person's own access now | Refused; the request stays open |
| Expiry is within the organization maximum | `BAD_REQUEST` |
| The token's user stays within 50 active tokens | Refused with an explanation |
| Approver is not the requester and a message scope is requested: channels are named | Refused: "this request must name its channels" |
| Expansion: the acting person is the token's user of the connection, is still an approver if not its requester, and has the added access | Refused: "a new connection is needed" |

On approval of a new connection a token row is created without a
secret; the secret is created at claim. On approval of an expansion the
existing token's scopes and channels are widened and its secret is
unchanged.

## Notifications

All direct messages come from Notification Bot, use gender-neutral
wording, and pass the app name through the plain-text helper.

| Event | To | Channel |
|---|---|---|
| Ask an administrator | every member of `can_approve_app_connections_group` | direct message with a link to the request |
| Approved, declined | requester | direct message |
| Connection approved, token created | token's user | email receipt: name, scopes, channels, expiry — never the secret |
| Token or connection ended by someone else | token's user and requester | direct message |
| Rotation delivery failed after all retries | token's user and requester | direct message, with the time the old secret stops |
| 7 days and 1 day before expiry | token's user and requester | email |
