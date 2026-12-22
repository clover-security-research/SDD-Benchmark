# Contract: Response Links (tokens, confirmation page, public endpoints)

**Feature**: `001-alert-response-actions` | Related: FR-029–FR-037, research R10 and R12.

## 1. Link URL shape

```text
<root_url>/alerting/respond#t=<token>
```

- The token is carried in the URL **fragment**, so it never reaches server access logs, proxies or `Referer` headers.
- The page also accepts `?t=<token>`, for clients that drop fragments. In that case the page calls `history.replaceState` to move the token into the fragment.
- `root_url` is Grafana's configured `[server] root_url`, the same base used for `.ExternalURL`.

## 2. Token format (version 1)

```text
token   = "v1." base64url(deflate(payload)) "." base64url(HMAC-SHA256(key[kid], "v1." base64url(deflate(payload))))
payload = JSON object:
{
  "kid": "k7Qe",                // signing key id
  "jti": "Zx81...",             // 96-bit random, base64url
  "org": 1,
  "rule": "r-matchmaking",
  "fp": "8f2c3a...",            // instance fingerprint
  "lbl": { "alertname": "...", "region": "eu-west" },   // instance labels; OR
  "lref": "sha256hex",          // when labels are stored server-side (URL > 2,000 chars)
  "op": "ack" | "silence" | "run" | "approve" | "reject",
  "p": {                        // operation parameters (all signed)
    "d": "4h",                  // silence duration
    "s": "instance" | "rule" | "labels",
    "m": ["region=eu-west"],    // matchers for scope=labels (Alertmanager matcher syntax)
    "c": "Silenced from chat",  // optional comment
    "a": "drain-service",       // action uid (op=run)
    "r": "run-9",               // run uid (op=approve|reject)
    "src": "slack"              // origin integration, used for approval source
  },
  "iat": 1765620000,
  "exp": 1766224800,            // iat + link_validity (default 7d)
  "prv": false                  // true for template-preview links; never confirmable
}
```

**Signing requirements**
- The HMAC covers every byte of the encoded payload, so changing any field invalidates the signature (FR-029).
- Verification uses a constant-time comparison.
- Unknown `kid`, revoked `kid`, `exp ≤ now`, `prv=true`, an org with links disabled, a deleted rule, a data-source-managed rule, or the feature being disabled all produce the same generic refusal: `410 linkNoLongerValid`, with the message "This link is no longer valid. Open Grafana to respond to this alert." plus a link to the rule page (spec edge case "Expired link").

## 3. Default buttons (FR-028)

These are generated for each alert from a rule that has at least one attachment, while the feature and org links are enabled:

| Key (`responseLinks` in webhook) | Button title | op | params |
|---|---|---|---|
| `acknowledge` | Acknowledge | `ack` | none |
| `silence_1h` | Silence 1h | `silence` | `d=1h, s=instance` |
| `silence_4h` | Silence 4h | `silence` | `d=4h, s=instance` |
| `silence_24h` | Silence 24h | `silence` | `d=24h, s=instance` |
| `run_<slug(action name)>` | Run: <action name> | `run` | `a=<action uid>` (one per **manual** attachment) |
| `approve` / `reject` | Approve / Reject | `approve` / `reject` | `r=<run uid>` (only on the synthetic approval-request alert) |

`slug` lower-cases the name, replaces runs of non-`[a-z0-9]` characters with `_`, and trims to 40 characters. Duplicate slugs get the suffix `_2`, `_3`, and so on.

## 4. `responseLink` template function (FR-033)

```gotemplate
{{ range .Alerts.Firing }}
  <{{ responseLink . "silence" "scope=labels" (printf "matchers=region=%s" .Labels.region) "duration=8h" }}|Silence region 8h>
{{ end }}
```

- **Signature**: `responseLink(alert ExtendedAlert, op string, params ...string) (string, error)`. Each param is `key=value`, with keys `duration`, `scope`, `matchers` (comma-separated matchers), `comment` and `action` (an action name or UID, for `op=run`).
- **Errors**: invalid op or parameter values (unknown key, unparsable duration, duration above `max_link_silence_duration`, invalid matcher, unknown or unattached action) produce a template execution error. Notification delivery handles that error the way it handles other template errors.
- **Preview**: in the template preview and test API the function returns links signed with `prv=true` against the sample data.
- **No provider**: outside Grafana-managed alerts, or when the feature is off, the function returns an empty string.

## 5. Confirmation page (frontend route `/alerting/respond`)

| Step | Behaviour |
|---|---|
| Open | No state change. The page calls `inspect` and renders the rule title, instance labels, operation, duration or scope, expiry, and an existing silence if one is already active. |
| Ack/Silence | Works without login. It shows an optional "Your name (optional, not verified)" field and a **Confirm** button. If the user is logged in, the page shows "You are signed in as X". |
| Run/Approve/Reject | If not signed in, the page redirects to `/login?redirectTo=/alerting/respond` and keeps the fragment. After login it shows the action and frozen request (for approve) and **Confirm**, then calls the authenticated endpoints in [response-actions-api.md](./response-actions-api.md). |
| Result | Ack: "Acknowledged". Silence: "Silenced until <time>" with a link to the silence (visible to users with access). Approve: "Approved (1 of 2)", "Already approved by you", or the executed result. Errors: clear messages, never stack traces. |

## 6. Public endpoints (no authentication required; session optional)

Both endpoints are rate limited per org and per client IP (`429 tooManyRequests`, FR-036). They accept only `Content-Type: application/json`.

**`POST /api/alerting/response-links/inspect`**

Request: `{ "token": "v1...." }`

`200`:
```json
{
  "operation": "silence",
  "requiresLogin": false,
  "org": { "id": 1 },
  "rule": { "uid": "r-matchmaking", "title": "Matchmaking queue depth" },
  "instance": { "fingerprint": "8f2c...", "labels": { "region": "eu-west", "alertname": "…" } },
  "params": { "duration": "4h", "scope": "instance", "matchers": ["alertname=…", "region=eu-west"] },
  "expiresAt": "2026-12-20T10:00:00Z",
  "existing": { "silenceId": "…", "endsAt": "…" }
}
```

`410 linkNoLongerValid` (see §2). `403 linksDisabled` with the message "Response buttons are turned off for this organization" (US2-8).

**`POST /api/alerting/response-links/confirm`** (ack and silence only)

Request: `{ "token": "v1....", "name": "Jonas" }`. `name` is optional, ≤ 100 chars, stripped of control characters, and stored as unverified.

| Case | Response |
|---|---|
| Silence created | `200 { "result": "silenced", "silenceId": "…", "endsAt": "…" }` |
| Same link confirmed again while its silence is active | `200 { "result": "already_silenced", "silenceId": "…", "endsAt": "…" }`. No new silence is created (spec edge case "Link replay"). |
| Acknowledged | `200 { "result": "acknowledged", "at": "…" }`. Idempotent per `jti`. |
| `op` is `run`, `approve` or `reject` | `400 loginRequired`. Those operations go through the authenticated endpoints. |
| Invalid, expired or revoked | `410 linkNoLongerValid` |
| Org links disabled | `403 linksDisabled` |

**Silence created from a link** (FR-034, FR-035)
- **Matchers**:
  - `instance`: equality matchers for every signed label, excluding `__`-prefixed private labels except `__alert_rule_uid__`.
  - `rule`: `__alert_rule_uid__=<rule>`.
  - `labels`: exactly the signed matcher list (FR-034). At least one matcher is required, and a matcher list that matches everything (for example only `=~".*"` matchers) is refused when the link is signed.
- `startsAt=now`, `endsAt=now+d`. Here `d ≤ max_link_silence_duration` (default 24h) and defaults to 1h.
- `createdBy`: the signed-in user's login if present, otherwise `response-link`.
- `comment`: `<c or "Silenced via response link"> — via response link <jti[0:8]>[, name (unverified): <name>]`.
- The silence is written to `alert_response_link_use` and to the audit table.

**Why `labels` scope is safe without login**: notification template authors (who need notification-template write access) choose the matchers. The matchers are signed at render time, so a holder of the link cannot widen them. The duration is still capped by `max_link_silence_duration`.
