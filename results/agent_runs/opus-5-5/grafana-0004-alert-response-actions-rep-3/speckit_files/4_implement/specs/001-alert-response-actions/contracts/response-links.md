# Contract: Response links, buttons and the `responseLink` template function

Covers FR-030 to FR-039 and FR-042. Design rationale: [research.md R8–R10](../research.md#r8-response-link-signing-review).

## Token

A JWS compact token, ES256. The header is `{"alg":"ES256","kid":"alerting-response-links-<YYYY-MM>-es256","typ":"JWT"}`.

| Claim | Type | Meaning |
|---|---|---|
| `org` | int | Org ID |
| `rule` | string | Rule UID |
| `fp` | string | Alert instance fingerprint, the Alertmanager `alert.Fingerprint()` in hex |
| `op` | string | `acknowledge` \| `silence` \| `run` \| `approve` |
| `p` | object | All parameters. `duration` (Go duration string), `scope` (`instance`\|`rule`\|`labels`), `matchers` (`[]{name, type, value}`, only for `scope=labels`), `comment`, `action` (action UID, only for `run`), `run` (run UID, only for `approve`). Absent keys take defaults: `scope=instance`, `duration=1h`. |
| `iat` | int | Issue time, unix seconds |
| `exp` | int | `iat + link_validity` |
| `jti` | string | 16 random bytes, base64url |

Verification rejects the token when any of the following is true:

- `alg` is not `ES256`.
- `kid` is not prefixed `alerting-response-links-`, or is not found in the JWKS.
- The signature is invalid.
- `now > exp`.
- `iat > now + 60s` (clock-skew allowance).
- `op` is unknown.
- `p` contains an unknown key.
- The org does not exist.

**URL**: `<root_url>/alerting/respond?t=<token>`. The JWS itself is URL-safe.

## Default buttons and the webhook `responseLinks` object

Buttons appear only for rules with at least one attachment, when the toggle is on, `[unified_alerting.response_actions] enabled` is true, and the org's `response_links_enabled` is true. The `grafana/alerting` provider adds them to `ExtendedAlert.ResponseLinks`:

| Key | Button label | Token `op`, params |
|---|---|---|
| `acknowledge` | Acknowledge | `acknowledge` |
| `silence_1h` | Silence 1h | `silence`, `{duration: "1h"}` |
| `silence_4h` | Silence 4h | `silence`, `{duration: "4h"}` |
| `silence_24h` | Silence 24h | `silence`, `{duration: "24h"}` |
| `run_<actionUID>` | Run: \<action name\> | `run`, `{action: <uid>}`, one per Manual attachment |

Default silence durations above `max_link_silence_duration` are omitted.

Per-integration rendering, implemented in `grafana/alerting`:

- **Slack** (bot token and incoming webhook): one `actions` block per alert, at most 5 alerts. Each element is `{"type":"button","text":{"type":"plain_text","text":"Silence 4h"},"url":"<link>"}`. There is no `action_id` callback handling, so no interactivity endpoint is needed.
- **Microsoft Teams** (v1, Adaptive Card): `Action.OpenUrl` items with `title` and `url`.
- **Email**: link buttons in `emails/templates/partials/alerting/instance_details.mjml`, next to the existing Silence button.
- **Webhook**: each alert in `alerts[]` gains:

  ```json
  "responseLinks": {"acknowledge": "...", "silence_1h": "...", "silence_4h": "...", "silence_24h": "...", "run_<actionUID>": "..."}
  ```

  The key is omitted when empty. This is additive and keeps the payload `version` unchanged.

## `responseLink` template function

```
{{ responseLink "<op>" ["key=value" ...] }}
```

- `op` is `acknowledge`, `silence` or `run`. For `run`, `action=<actionUID>` is required.
- Allowed keys are `duration`, `scope`, `matchers`, `comment` and `action`.
  - `matchers` is a comma-separated Alertmanager matcher list, for example `region=eu-west,env=~prod.*`, rendered from the template before signing.
  - Unknown keys, invalid durations, or `scope=labels` without matchers make the function return an error, which fails rendering. The preview shows the error.
- The function must be called inside an alert range, so the alert is available. For example:

  ```
  {{ range .Alerts }}{{ responseLink "silence" "scope=labels" (printf "matchers=region=%s" .Labels.region) "duration=8h" }}{{ end }}
  ```

  The spec's example uses nested `{{ }}`. The supported form is the `printf` equivalent shown here, because Go templates cannot nest actions. This is documented.
- It returns an empty string when buttons are disabled for the rule or org (FR-038), or when Grafana runs in remote-Alertmanager mode.
- **Preview** (`POST /api/alertmanager/grafana/config/api/v1/templates/test`): links are rendered with real structure against the sample alert, but `exp = iat`, so they are always refused if opened (FR-031).

## Confirmation page

`GET /alerting/respond?t=<token>` is served by `hs.Index` with no auth. The frontend route is chromeless, with `allowAnonymous: true`. Loading the page changes nothing (FR-033). The page calls `inspect`, shows the result, and offers **Confirm**. For anonymous operations it also shows an optional "Your name (unverified)" field.

### `POST /api/alerting/response-links/inspect`

No authentication. The request body is `{"token": "..."}`. Only `POST` is registered.

`200`:

```json
{
  "operation": "silence",
  "requiresLogin": false,
  "ruleTitle": "Ingestion lag > 5m",
  "instanceLabels": {"host": "ingest-07", "alertname": "..."},
  "silence": {"scope": "instance", "matchers": [{"name":"host","type":"=","value":"ingest-07"}], "duration": "4h", "clampedFrom": null},
  "action": null,
  "expiresAt": "2026-12-20T10:00:00Z"
}
```

Errors (rendered as a friendly page that explains how to respond from Grafana instead):

| Status | `messageId` |
|---|---|
| `400` | `alerting.responseLinks.invalid` (signature, format or unknown parameter) |
| `410` | `alerting.responseLinks.expired` |
| `403` | `alerting.responseLinks.disabled` (org setting off, toggle off, or feature disabled) (FR-038) |
| `404` | `alerting.responseLinks.ruleNotFound` |
| `429` | `alerting.responseLinks.rateLimited` |

`instanceLabels` comes from the current state cache. If the instance is no longer present, the page shows the rule title and the signed matchers only.

### `POST /api/alerting/response-links/confirm`

No authentication for `acknowledge` and `silence`.

Request body:

```json
{"token": "...", "displayName": "Jonas (optional, ≤100 chars)"}
```

| `op` | Behaviour | Success body |
|---|---|---|
| `acknowledge` | Inserts an acknowledgement with `actor_type=link` (or `user` if a session cookie is present and valid). Works even if the instance is no longer firing. | `{"result":"acknowledged","acknowledgement":{...}}` |
| `silence` | Claims `alert_response_link_use(org, jti, 'silence')`. If an active silence already exists for that claim, returns it with `alreadyExisted: true` (FR-036). Otherwise creates the silence as the *Alerting actions* service account. `createdBy` is `Alerting actions (response link)`, and the comment is `<signed comment or default> — via response link, name given: "<displayName>" (unverified)`. Matchers come from `scope` (FR-035). Duration is the signed duration clamped to `max_link_silence_duration`. Also inserts an audit row with `kind=silence`. | `{"result":"silenced","silence":{"id","matchers","endsAt"},"alreadyExisted":false}` |
| `run`, `approve` | With no valid session, returns `401` and `{"redirectTo":"/alerting/response-actions/run?rule=...&action=...&fp=..."}` (run) or `/alerting/response-actions/runs/<uid>?source=<integration>` (approve). With a valid session it still returns the redirect. Execution happens only through the authenticated runs API (FR-034). | — |

Errors are the same as for `inspect`. Rate limits apply first (FR-039): per source IP and per `jti`.

No other operation can be reached through a link, because the dispatcher is a closed `switch` on `op` (FR-034).

## Org setting effect

When `response_links_enabled=false`:

- `ExtendedAlert.ResponseLinks` is empty.
- `responseLink` returns `""`.
- `inspect` and `confirm` return `403 alerting.responseLinks.disabled` with the message "Response buttons are turned off for this organization" (US2-AS7).
