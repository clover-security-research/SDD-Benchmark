# Contract: Response Links

Covers the buttons on notifications, the `responseLink` template function, the signed link format and the two public endpoints (FR-036 to FR-048). Design reasons are in [research R11 and R12](../research.md).

## Two kinds of link

| Button | Address | Carries authority | Login |
|---|---|---|---|
| Acknowledge, Silence | `<external address>/alerting/respond#t=<token>` | yes, signed token | not needed |
| Run: \<action\> | `<external address>/alerting/grafana/<ruleUID>/view?tab=instances&runAction=<attachmentUID>&instance=<fingerprint>&src=<channel>` | no | required |
| Approve, Reject | `<external address>/alerting/response-actions/runs/<runUID>?intent=approve\|reject&src=<channel>` | no | required |

All addresses start with the instance's configured external address. The second and third kind only open a page; the action happens when a signed-in, permitted user presses **Confirm** there (FR-044).

## Token

```text
v1.<base64url(payload)>.<base64url(HMAC-SHA256(key, "v1." + base64url(payload)))>
```

The key is the org's link key named by `kid`. The payload is JSON:

| Field | Meaning |
|---|---|
| `kid` | key identifier |
| `org` | org ID |
| `rule` | rule UID |
| `fp` | alert instance fingerprint |
| `lbl` | the alert instance's labels (always present; shown on the confirmation page and used for scope `instance`) |
| `op` | `ack` or `silence` |
| `dur` | silence duration in seconds (`silence` only) |
| `scope` | `instance`, `rule` or `labels` (`silence` only) |
| `m` | list of `{name, value, isRegex, isEqual}` for scope `labels` |
| `c` | comment |
| `iat`, `exp` | issue and expiry time, Unix seconds |
| `id` | random 96-bit identifier |

Rules:

- The signature is checked over the received bytes in constant time, before the payload is parsed.
- Any other version prefix, an unknown `kid`, a missing field or an unknown field is refused.
- A link longer than 2,000 characters is not issued; the instance gets a "Respond in Grafana" link instead.
- Tokens are never written to logs or metrics.

## Public endpoints

Both are `POST`, take `application/json`, need no session and are rate-limited per client address and per org (`429` when exceeded). Neither sets a cookie.

### `POST /api/public/alerting/response-links/describe`

Request: `{ "token": "…" }`. Has no effect.

```json
{
  "operation": "silence",
  "ruleTitle": "High error rate",
  "matchers": [{ "name": "__alert_rule_uid__", "value": "…", "isEqual": true, "isRegex": false }],
  "durationSeconds": 14400,
  "comment": "",
  "expiresAt": "2027-01-02T10:00:00Z",
  "alreadyUsed": false,
  "signedInAs": null
}
```

`matchers` and `durationSeconds` are exactly what **Confirm** will create, after the server-side limits below.

### `POST /api/public/alerting/response-links/confirm`

Request: `{ "token": "…", "name": "Jonas" }`. `name` is optional, at most 64 characters, and is stored as unverified.

Response `200`: `{ "result": "silenced" | "acknowledged" | "already_silenced" | "already_acknowledged", "silenceID": "…", "endsAt": "…" }`.

### Refusals

Both endpoints answer a refused link with `410` and one of these reasons. The page shows a message and how to respond in Grafana instead.

| `reason` | When |
|---|---|
| `invalid` | signature does not match, or the token is malformed (no further detail is given) |
| `expired` | `exp` has passed |
| `rule_not_found` | the rule no longer exists |
| `links_disabled` | the org admin turned response links off |
| `feature_disabled` | the feature toggle or the operator setting is off |

### What Confirm does

- Checks everything again; the result of `describe` is not trusted.
- **Silence**: matchers by scope — `instance`: one equality matcher per label in `lbl`; `rule`: none; `labels`: `m`. The server then always adds `__alert_rule_uid__ = <rule>`. Duration is `dur`, default 1 hour, cut to `max_link_silence_duration`. The silence's creator is `response-link` without a session, or the signed-in user. The comment starts with `[via response link]` and, when a name was given, `by "<name>" (unverified)`.
- **Acknowledge**: stores an acknowledgement with actor `response_link` (plus the unverified name) or the signed-in user.
- **Idempotency**: the link's `id` is recorded before anything is created. A second confirmation returns `already_…` and creates nothing.

## Default buttons

Present on a notification when the feature is on, the org switch is on and the alert's rule has at least one response action attached.

| Contact point | Form |
|---|---|
| Slack (bot token and incoming webhook) | link buttons |
| Microsoft Teams | open-in-browser buttons |
| Email | links in the message |
| Webhook | `responseLinks` object on each alert |

```json
"responseLinks": {
  "acknowledge": "…",
  "silence1h": "…", "silence4h": "…", "silence24h": "…",
  "run": [{ "name": "Restart ingestion worker", "url": "…" }]
}
```

In a grouped notification the first five alert instances get their own buttons; the rest get one link to the rule in Grafana. Links expire `link_validity` after the notification was rendered (default 7 days). With a remote Alertmanager no buttons are rendered in the preview.

## Template function `responseLink`

```text
{{ responseLink . "silence" "scope" "labels" "matchers" (dict "region" .Labels.region) "duration" "8h" "comment" "Regional maintenance" }}
{{ responseLink . "acknowledge" }}
```

- The first argument is the alert being rendered. The link always refers to that alert's org, rule and instance; there is no parameter for a different rule or org.
- Operations: `acknowledge`, `silence`.
- Parameters, as name and value pairs:
  - `scope`: `instance` (default), `rule` or `labels`.
  - `matchers`: required for scope `labels`. A map of label name to value gives equality matchers. A list of maps with `name`, `value` and optional `regex` and `equal` gives other kinds.
  - `duration`: a duration such as `90m` or `8h`; default `1h`.
  - `comment`: text.
- Values taken from alert data are used only as values. A value cannot add a matcher or a parameter, whatever characters it contains.
- Errors, reported when the template is previewed or saved and when it is rendered: unknown operation, unknown parameter, parameter without a value, scope `labels` without matchers, invalid duration, duration above `max_link_silence_duration`.
- In the template preview the function returns `<external address>/alerting/respond#preview`, which performs nothing.
- When the feature or the org switch is off, the function returns an empty string.
