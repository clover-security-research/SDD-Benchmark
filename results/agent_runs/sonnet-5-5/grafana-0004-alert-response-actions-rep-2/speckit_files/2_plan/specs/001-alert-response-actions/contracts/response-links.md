# Contract: Response links

## Token

`t = base64url(payload) + "." + base64url(HMAC-SHA256(key, payload))`

Payload (JSON, all fields signed; the URL carries nothing else that is trusted):

```json
{"v":1,"org":1,"rule":"abc123","fp":"9f3c…","op":"silence",
 "p":{"duration":"4h","scope":"instance","matchers":"","comment":""}}
```

`op` ∈ `ack | silence | run`; for `run`, `p.action` holds the action UID. `key` is derived from the server secret key for the purpose `alert-response-links`. Verification uses constant-time comparison and rejects an unknown `v`. Tokens do not expire (spec Assumption 9).

URL form: `{appURL}/alerting/response/{t}`

## Page route (SPA, anonymous index allowed)

`GET /alerting/response/{t}` serves the app shell without requiring login (`reqNoAuth` + `hs.Index`). It changes nothing.

## Public API

| Method | Path | Auth | Behaviour |
|--------|------|------|-----------|
| GET | `/api/alerting/response-links/{t}` | none | Read-only. `200 {op, rule:{uid,title}, instance:{labels}, summary, duration, scope, matchers, requiresLogin, needsName, action?}`; `400 invalid_link` on any signature/parameter failure; `403 disabled` when the org switch is off; `404 rule_gone`. Never mutates, so pre-fetches are safe |
| POST | `/api/alerting/response-links/{t}/confirm` | none for `ack`/`silence`; session required for `run` (`401` with `loginUrl`) | body `{name?}` (required when anonymous; recorded as unverified). Creates the silence/ack. `200 {result, silenceId?}` |

Confirm rules:

- Rejected with `invalid_link` when the signature fails. Signing covers every parameter, so changing `duration`, `scope`, `matchers` or `comment` fails verification (SC-005).
- Scope resolution: `instance` → matchers equal the instance labels; `rule` → matcher on `__alert_rule_uid__`; `labels` → the signed matcher list, always AND-ed with the rule UID matcher so a link cannot silence other rules.
- Duration default `1h`, capped by `max_silence_duration`.
- Duplicate silence (same matchers, ends no earlier) returns the existing silence.
- Ack and silence are written to the instance timeline with attribution; logged-in users are identified by account, anonymous users by the supplied name marked unverified.
- `run` confirm creates a run with trigger `link`, then follows the normal manual-run checks (rule folder write access, instance currently firing, input validation). It returns the run UID for redirect to `/alerting/response-actions/runs/{uid}`.
- Anonymous endpoints are rate limited per IP and return no rule data on an invalid token.

## Template function

`responseLink "<op>" "k=v" ...` returns a link for the alert being rendered, for example `responseLink "silence" "scope=labels" "matchers=region=eu" "duration=8h"`. Parameters are validated at render time; invalid values render an error that appears in template preview.

## Webhook payload addition

```json
"responseLinks": {
  "acknowledge": "…", "silence_1h": "…", "silence_4h": "…", "silence_24h": "…",
  "run_restart-worker": "…"
}
```

Present only when the rule has attachments and the feature and org switch are on. Receivers for Slack (token and webhook), Teams and email add the same links as buttons: Acknowledge, Silence 1h/4h/24h, and "Run: <action>" for each manual action. Implemented through a provider interface in `github.com/grafana/alerting` (research R7).
