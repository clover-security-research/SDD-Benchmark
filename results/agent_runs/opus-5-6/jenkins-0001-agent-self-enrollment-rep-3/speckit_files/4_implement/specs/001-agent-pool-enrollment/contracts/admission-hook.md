# Contract: Admission Hook

Jenkins is the client. Address and proxy rules are in [research.md](../research.md) R14.

## Request

```http
POST <configured URL>
Content-Type: application/json
X-Jenkins-Pool-Secret: <shared secret, if set>
```

The recognized enrollment fields exactly as the machine sent them, plus `pool` and `tokenNote`. The enrollment token is never sent.

*Test hook* sends the same shape with invented values, `"test": true`, and the header `X-Jenkins-Pool-Test: true`.

## Answer

Status `200` with JSON of at most 64 KB:

```json
{ "allow": true, "reason": "known host", "labels": ["rack-12"] }
```

| Field | Rule |
|---|---|
| `allow` | Boolean, required |
| `reason` | Optional string; control characters removed, cut to 500 characters |
| `labels` | Optional array of ≤ 100 strings; filtered like machine labels |

## Outcomes

| Event | Enrollment |
|---|---|
| Valid, `allow: true` | Continues |
| Valid, `allow: false` | 403 `denied_by_hook` |
| No status line received: approved host not resolved, connection or TLS failure, 10-second limit | *If the hook is unreachable* decides; default 503 `hook_failed` |
| Status line received, then anything else: other status, bad JSON or types, too large, cut off | 503 `hook_failed` |
| Destination blocked, more than 5 redirects, or `https` → `http` | 503 `hook_failed` |

## Redirects

301, 302, 303, 307 and 308 keep the method and body. Every hop is checked like the first. `X-Jenkins-Pool-Secret` is sent only when scheme, host and port equal the configured ones.

## Test hook

`POST /agent-pools/<pool>/testHook`, with a crumb, for the pool's maintainers and administrators. Tests the *saved* settings. Shows status, headers and the first 2 KB of the body as escaped plain text, or the reason nothing was sent. Creates no agent and uses no token.
