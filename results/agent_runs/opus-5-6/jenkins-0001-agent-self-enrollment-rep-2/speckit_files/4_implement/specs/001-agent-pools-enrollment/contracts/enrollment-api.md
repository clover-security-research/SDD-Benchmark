# Contract: Enrollment API

## Request

```http
POST <root>/agent-pools/<pool>/enroll
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "name": "build-17",
  "hostname": "build-17.corp.example",
  "os": "linux",
  "arch": "amd64",
  "java": "21.0.9",
  "labels": ["docker", "cuda12"],
  "executors": 2,
  "facts": { "image": "ami-0abc", "gpu": "A100" }
}
```

- Every field is optional; the body must be a JSON object (`{}` is valid). Unknown fields are ignored and not forwarded. Wrong types are 400.
- `null` or blank `name` falls through to `hostname`, then to `<pool>-<8 hex>`.
- Limits: see [data-model.md](../data-model.md#request-limits).
- No Jenkins login, session or crumb. Any session or login sent is ignored, except that core itself answers 401 to an `Authorization: Basic` header with wrong credentials before the feature sees the request. The exemption covers only `POST` to this exact path; other methods, extra slashes, encoded characters and trailing paths get normal Jenkins handling.

## Success: 200

One line, no extra whitespace, keys in exactly this order (the shell snippets rely on it):

```json
{"name":"build-17","secret":"<64 hex>","url":"https://ci.example/","webSocket":true,"workDir":"/home/jenkins/agent","ignoredLabels":["release-signing"]}
```

`ignoredLabels` is present only when labels were dropped. `url` is the configured root URL, never derived from the request.

## Errors

`{"error":"<code>","message":"<text>"}`

| Status | Code | Meaning | Client should |
|---|---|---|---|
| 400 | `invalid_request` | Malformed JSON, wrong type or out of range | Stop |
| 400 | `invalid_name` | Name unusable after normalising | Stop |
| 401 | `invalid_token` | Unknown pool; or missing, unknown, expired, revoked or wrong-pool token. Identical answer in all cases | Stop |
| 403 | `hook_refused` | Hook said no; `message` is its reason | Stop |
| 409 | `pool_full` | Ceiling reached | Retry |
| 409 | `token_exhausted` | No uses left | Stop |
| 409 | `name_unavailable` | Name in use, reserved, being enrolled, conflicting with a label, or not permitted. Does not say which | Retry |
| 413 | `body_too_large` | Over 64 KB | Stop |
| 500 | `internal_error` | Unexpected; details only in the controller log | Retry |
| 503 | `hook_unreachable` | No usable hook answer and the pool refuses | Retry |
| 503 | `overloaded` | Capacity reached or timed out; has `Retry-After` | Retry |
| 503 | `controller_not_configured` | No root URL configured | Retry |

A 503 without this JSON body means Jenkins is starting or a proxy answered: retry.

All answers carry `Content-Type: application/json;charset=UTF-8`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`. A 401 also carries `WWW-Authenticate: Bearer`.

## Order of checks

1. Token valid for this pool (401)
2. Body size, syntax, ranges (413, 400)
3. Root URL configured (503)
4. Name normalised (400), then available (409)
5. Uses left, then slot free (409); all claimed together
6. Hook (403, 503)
7. Repeat 1, 4 and the ceiling, with current settings; recompute labels
8. Create or refresh the agent

A failure after step 5 releases the claims.

## Returning machines

| Existing node with that name (ignoring case) | Result |
|---|---|
| None | New agent |
| Member of this pool, no channel | Refreshed; no slot needed |
| Member of a pool that permits moves here, no channel | Moved; needs a slot |
| Connected, not a pool agent, or other pool without permission | 409; node unchanged |

Every success counts one use. A client that loses the response and retries spends another use, so single-use tokens may need replacing after a network failure.
