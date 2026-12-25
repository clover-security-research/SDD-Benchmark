# Contract: Response Links and Public Endpoints

## Link format

```
<root_url>/alerting/respond?v=1&org=<id>&rule=<uid>&fp=<labels-fingerprint>&op=<ack|silence|run|approve|reject>
    &p=<base64url(canonical JSON params)>&exp=<unix seconds>&sig=<base64url HMAC-SHA256>
```

- `sig` covers `v, org, rule, fp, op, p, exp` in a fixed canonical order. A change to **any** field, including duration, scope or matchers, invalidates the link (FR-019).
- Key: HKDF-derived from the instance secret key with the purpose label `response-links`.
- Validity: `exp` = issue time + `link_validity` (default 7 d).
- `ack` and `silence` are usable with no login. `run`, `approve` and `reject` redirect to login and then to the in-app page. These three never act on GET or by link alone.

## Silence parameters (`p`)

| Key | Values | Default |
|---|---|---|
| `scope` | `instance`, `rule`, `labels` | `instance` |
| `matchers` | for `labels`: `[{name, value, isRegex, isEqual}]` | none |
| `duration` | Go duration, at most `max_silence_duration` unless `long: true` | `1h` |
| `long` | allows a duration above the cap; only set by template links | false |
| `comment` | at most 256 chars | empty |

Matcher rules: `instance` = equality matchers on every instance label; `rule` = the rule's identity label; `labels` = the given matchers. A silence is **refused** when the matcher set is empty or matches everything (FR-022).

## Public endpoints (no login)

| Method | Path | Behaviour |
|---|---|---|
| GET | `/alerting/respond` | SPA page. No state change. Shows a summary of the operation after calling `/api/alerting/respond/preview` |
| POST | `/api/alerting/respond/preview` | Body: the link fields. Verifies and returns `{operation, ruleTitle, instance, duration, matchers}`. Uniform `invalid_link` error for bad signature, expiry, deleted rule or buttons off |
| POST | `/api/alerting/respond/confirm` | Body: link fields + optional `{responderName}`. Performs ack or silence. Returns `{outcome, silenceId?, ackedAt?}` |

Checks on every call: signature (constant-time), expiry, rule exists in the org, org `response_buttons_enabled`, toggle on, silence matcher safety. Rate limits apply per source IP and per `sig`. Responses for invalid links are identical in body and timing class, so they reveal nothing beyond what a valid link proves (FR-024).

Actor: logged-in user ID if a session exists, otherwise `unverified` with the optional name, which is recorded in the silence comment and the ack row (FR-023, FR-027). The silence is created under the actions identity.

## Template function

`{{ responseLink "silence" "scope" "labels" "matchers" "region=eu" "duration" "8h" }}`

- Takes an operation and key/value pairs. Unknown operations or malformed parameters are errors at template save and render time (US6 scenario 4).
- Inside a notification template, the alert reference comes from the alert being rendered.
- Template preview renders links against sample data with a visible `sample` rule reference.
