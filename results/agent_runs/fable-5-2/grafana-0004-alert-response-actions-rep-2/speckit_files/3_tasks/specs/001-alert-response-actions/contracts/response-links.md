# Contract: Response Links, Buttons and the `responseLink` Function

**Feature**: `001-alert-response-actions` | Design: [../research.md](../research.md) R11, R12

## Link format

```text
{app_url}/alerting/respond/{token}
token   = base64url(payload) "." base64url(HMAC-SHA256(orgKey, payload))
payload = compact JSON, version 1
```

| Payload field | Meaning |
|---|---|
| `v` | format version (1) |
| `k` | signing key id |
| `o` | organisation id |
| `r` | rule UID |
| `i` | alert instance (labels hash) |
| `op` | `ack` or `silence` |
| `d` | silence duration in seconds (silence only; 3600 when absent) |
| `s` | silence scope: `instance` (default), `rule`, `labels` |
| `m` | matcher list (scope `labels` only) |
| `c` | comment, at most 200 characters |
| `exp` | expiry, Unix seconds |

Everything that determines the effect is inside the signed payload. The server never reads operation parameters from the query string or form.

## Endpoints (no login required unless the organisation says so)

| Method and path | Behaviour |
|---|---|
| `GET /alerting/respond/{token}` | Validates and shows a confirmation page. **Never changes anything.** |
| `POST /alerting/respond/{token}` | Form fields: `nonce` (from the page), optional `name` (≤ 100 characters). Performs the operation and shows the outcome. |

**Validation, in order, on both methods** — any failure renders a refusal page with a plain reason and a link to the equivalent step in Grafana (which requires login):

1. Feature enabled → otherwise 404.
2. Token well-formed, signature valid for the organisation's current key (constant-time) → otherwise 403 "This link is not valid."
3. `exp` not passed → 410 "This link has expired."
4. Organisation `linksMode` is not `off` → 403 "Response links are turned off for this organisation."
5. Rule exists in the organisation and is Grafana-managed → 410 "This alert rule no longer exists."
6. Silence duration ≤ operator maximum → 403.
7. `POST` only: nonce valid; rate limit not exceeded (429 with `Retry-After`); for scope `instance`, the instance is currently known → otherwise 409 "This alert instance is no longer known; nothing was silenced."

`linksMode = login_required`: steps 1–6 run, then the browser is sent to login and the confirmation continues inside Grafana with the same checks; the operation is attributed to the logged-in user.

**Confirmation page** — shows only the rule title and the effect ("Silence this alert for 4 hours", "Acknowledge this alert"). No labels, values, annotations, folder names or links to data. Headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `X-Robots-Tag: noindex`, and a content security policy that allows no scripts and only same-origin form posts.

**Effects**

- `ack`: one acknowledgement for the instance, visible on its timeline, attributed to the logged-in user or to the entered name marked *unverified*. No effect on evaluation or notifications.
- `silence`: one silence in the link's organisation, created under the actions identity, with matchers by scope — `instance`: rule UID plus every label of the instance, exact match; `rule`: rule UID; `labels`: the signed matchers. Comment starts with "Created from a response link". Visible and removable like any silence.
- Repeating a confirmation returns the earlier outcome and creates nothing new while the earlier silence is active.
- Every confirmed use is recorded (operation, time, actor, client address, user agent) and counted in `grafana_alerting_response_link_uses_total`.

## Buttons in notifications

For a firing alert of a rule with at least one attachment, when the feature is on and `linksMode` is not `off`, Grafana adds the reserved annotation `__responseLinks__` to the alert handed to the Grafana-managed Alertmanager:

```json
{
  "acknowledge": "https://…/alerting/respond/…",
  "silence1h": "https://…/alerting/respond/…",
  "silence4h": "https://…/alerting/respond/…",
  "silence24h": "https://…/alerting/respond/…",
  "run": [{ "name": "Restart worker", "actionUid": "restart-job", "url": "https://…/alerting/grafana/{ruleUid}/view?tab=instances&instance={labelsHash}&runAction=restart-job" }]
}
```

- `run` entries, and the Approve / Reject buttons in approval notifications (`…/alerting/actions/runs/{runUid}`), are plain links into Grafana. They carry no capability; login and the permission checks of [http-api.md](./http-api.md) apply.
- Users cannot set this annotation on a rule; it is not forwarded to external Alertmanager data sources.
- Rendering (companion change in `github.com/grafana/alerting`): Slack (both flavours), Microsoft Teams and email show the buttons in their default templates; webhook payloads carry the object as `responseLinks` on each alert. Template data exposes it as `.ResponseLinks` on each alert.

## Template function `responseLink`

```text
{{ responseLink "silence" (dict "duration" "2h" "scope" "labels" "matchers" "team=payments,env=prod" "comment" "Silenced from chat") }}
{{ responseLink "ack" }}
```

| Parameter | Values |
|---|---|
| operation | `ack`, `silence` |
| `duration` | Prometheus-style duration, ≤ operator maximum; default `1h` |
| `scope` | `instance` (default), `rule`, `labels` |
| `matchers` | required for and only allowed with `labels`; Alertmanager matcher syntax; a list that could match alerts lacking those labels is refused |
| `comment` | ≤ 200 characters |

- Must be called in the context of a single alert; it signs for that alert's rule and instance.
- Invalid arguments fail template rendering with a message naming the parameter.
- In template preview/test it returns `{app_url}/alerting/respond/preview`, which is refused by the endpoint.
- Returns an empty string when the feature or the organisation's links are off.
