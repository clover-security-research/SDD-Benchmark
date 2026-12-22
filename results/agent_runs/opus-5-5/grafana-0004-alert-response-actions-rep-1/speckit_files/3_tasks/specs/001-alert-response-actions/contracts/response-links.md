# Contract: Response Links, Notification Payloads and the Respond Endpoint

**Spec FRs**: FR-026–FR-037, story 4, story 6 | **Research**: R10, R11, R12, R16

## 1. Link URL

```text
{root_url}/alerting/respond?t=<token>
```

`token` is `base64url(payload) "." base64url(HMAC-SHA256(K, payload))`, where `K = HKDF-SHA256(secret_key, info="grafana-alerting-response-links-v1")`.

Payload, as canonical JSON with sorted keys and no whitespace:

```json
{ "v": 1, "o": 1, "r": "abc", "f": "8f2c0e1d9a7b3c44", "op": "silence",
  "p": { "duration": "4h", "scope": "instance", "src": "slack" }, "iat": 1765534800 }
```

- The signature covers **every** field, including all of `p` (FR-028). Changing any byte makes the token invalid.
- Preview tokens look like `preview.<base64url(payload)>` and are always refused.

Parameter rules per operation are in [data-model.md §8](../data-model.md#8-response-link-not-stored).

---

## 2. Default links attached to notifications (FR-027)

A notification gets links only when **all** of these hold: the feature is enabled, the org's `responseLinksEnabled` is true, and the alert's rule (`__alert_rule_uid__`) has at least one attachment.

| Key | Label | Operation |
|---|---|---|
| `acknowledge` | Acknowledge | `ack` |
| `silence_1h` | Silence 1h | `silence`, `duration=1h`, `scope=instance` |
| `silence_4h` | Silence 4h | `silence`, `duration=4h`, `scope=instance` |
| `silence_24h` | Silence 24h | `silence`, `duration=24h`, `scope=instance` |
| `run_<actionUid>` | Run: <action name> | `run`, `action=<actionUid>`, one per **manual** attachment |
| `approve` / `reject` | Approve / Reject | only on approval-request alerts (research R16) |

---

## 3. Per-channel rendering (implemented in `github.com/grafana/alerting`)

| Channel | Rendering |
|---|---|
| Slack (bot token and incoming webhook) | an `actions` block per alert, with `button` elements of `{ text, url }`. Nothing changes in contact point configuration, because URL buttons need no interactivity endpoint. |
| Microsoft Teams | Adaptive Card `Action.OpenUrl` per link |
| Email | a button row per alert in the `ng_alert_notification` template |
| Webhook | a new optional field `responseLinks` on every alert object in the payload |

Webhook alert object addition:

```json
{
  "status": "firing",
  "labels": { "alertname": "Matchmaking queue depth", "region": "eu-west" },
  "responseLinks": {
    "acknowledge": "https://grafana.example.com/alerting/respond?t=...",
    "silence_1h": "https://...",
    "silence_4h": "https://...",
    "silence_24h": "https://...",
    "run_restart-ingest": "https://..."
  }
}
```

- `responseLinks` is left out when no links apply, so existing consumers see no change.
- The template data field `.Alerts[].ResponseLinks` is a `map[string]{Label, URL}` and is available to custom templates.

---

## 4. `responseLink` template function (FR-035, story 6)

```gotemplate
{{ responseLink . "silence" "duration" "8h" "scope" "labels" "matchers" (printf "region=%s" .Labels.region) "comment" "Region maintenance" }}
```

- **Arguments**: the alert (`ExtendedAlert`), then the operation (`ack`, `silence` or `run`), then parameter key/value pairs. `matchers` uses the Alertmanager matcher syntax, comma-separated.
- **Returns**: a signed URL string.
- **On validation failure** it returns `[invalid response link: <reason>]` and does not fail the whole notification. Failure cases:
  - `labels` scope with no matchers;
  - matchers that do not match the alert's labels;
  - a duration above the maximum or unparseable;
  - an unknown operation;
  - `run` for an action that is not a manual attachment.
- **Template preview** (`/api/alertmanager/grafana/config/api/v1/templates/test`) returns preview links (`.../alerting/respond?t=preview....`). The respond page shows them as "Preview link: cannot be used".

---

## 5. Respond endpoint (anonymous)

The HTML route `GET /alerting/respond` is served without sign-in. The frontend route has `allowAnonymous: true` and `chromeless: true`.

### 5.1 Describe (safe, changes nothing): `GET /api/alerting/respond?t=<token>`

**200**:

```json
{
  "valid": true,
  "operation": "silence",
  "requiresLogin": false,
  "org": { "id": 1 },
  "rule": { "uid": "abc", "title": "Matchmaking queue depth" },
  "instance": { "fingerprint": "8f2c...", "labels": { "region": "eu-west" }, "found": true },
  "effect": {
    "silence": { "matchers": [{"name":"__alert_rule_uid__","type":"=","value":"abc"}, {"name":"region","type":"=","value":"eu-west"}],
                 "duration": "4h", "endsAt": "2026-12-12T14:00:00Z", "comment": "" }
  },
  "existingSilenceId": null,
  "expiresAt": "2027-01-11T10:00:00Z"
}
```

When `valid: false`, the response is 200 with `reason` set to one of the following, plus `alertUrl` when the rule still exists:

`invalid_signature`, `expired`, `rule_deleted`, `links_disabled`, `org_mismatch`, `instance_not_found`, `duration_too_long`, `matchers_do_not_cover_instance`, `preview_link`, `rate_limited`.

- No rule or label data is returned for `invalid_signature`.
- For `op` values `run`, `approve` and `reject`, the response is `{ "valid": true, "requiresLogin": true, "redirect": "/alerting/runs/new?rule=abc&action=restart-ingest&fp=8f2c...&src=slack" }` (or `/alerting/runs/{runUid}?src=slack`). The redirect target needs a normal login, and the user's own permissions apply (FR-032).

### 5.2 Confirm: `POST /api/alerting/respond`

Request body (JSON only; form posts are refused):

```json
{ "t": "<token>", "name": "Jonas" }
```

- `name` is optional, at most 64 characters, and control characters are stripped.
- **Every** check from 5.1 runs again.
- **200** for an acknowledgement: `{ "result": "acknowledged", "acknowledgementId": ..., "actor": { "kind": "link", "name": "Jonas", "verified": false } }`.
- **200** for a silence: `{ "result": "silence_created" | "silence_exists", "silenceId": "...", "endsAt": "..." }`. If an active silence created from the same token exists, it is returned instead of creating another one (FR-034).
- Silence `createdBy` is `via response link (unverified: Jonas)`, or `via response link` without a name.
- **400** with `reason` for invalid links. **429** with `reason: rate_limited` when a limit is hit (per org and per IP; FR-036). **404** when the feature is off.
- `run`, `approve` and `reject` tokens are **never** executed here. They return **400** `requires_login`.

Every successful confirmation increments `grafana_alerting_response_link_uses_total{operation}`.
