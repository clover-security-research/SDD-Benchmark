# Contract: Response Links

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) R10 – R12

Covers FR-032 to FR-044: the link format, how it is verified, the template function, the webhook field and the confirmation page.

## Link

```text
<grafana root URL>/alerting/respond?t=<token>
```

`<token>` is a JWS in compact form, signed with ES256 by Grafana's signing-key service under the key prefix `alerting-response-link`.

Protected header:

| Field | Value |
|---|---|
| `alg` | `ES256` |
| `kid` | Key id; must start with the link key prefix |
| `typ` | `grafana-response-link+jws` |

Payload:

| Claim | Meaning | Present |
|---|---|---|
| `v` | Format version, `1` | always |
| `org` | Org id | always |
| `rul` | Rule UID | always |
| `fp` | Fingerprint of the instance's labels | always |
| `lbl` | The instance's labels (private `__…__` labels left out) | always |
| `op` | `acknowledge`, `silence` or `run` | always |
| `dur` | Silence duration in seconds | `silence` |
| `scp` | `instance`, `rule` or `labels` | `silence` |
| `mch` | List of `{ "n": name, "v": value, "t": "=" \| "!=" \| "=~" \| "!~" }` | `silence` with `scp = labels` |
| `cmt` | Comment, at most 256 characters | optional |
| `act` | Action UID | `run` |
| `rcv` | Contact point the notification was sent to | when known |
| `iat` | Issue time, seconds | always |

Nothing outside the token influences what the link does.

## Verification

A link is accepted only if all of these hold, checked in this order. Any failure refuses the link and changes nothing.

1. The feature toggle and the operator's `enabled` setting are on.
2. The token parses; `alg`, `typ` and the `kid` prefix are exactly as above; the signature verifies with the key named by `kid`.
3. `v` is supported, and every claim required for `op` is present and well formed.
4. `iat` is not in the future (one minute of tolerance) and `iat + link_validity` has not passed.
5. The org exists, has response buttons enabled, and `iat` is later than the org's `links_valid_after`.
6. The rule `rul` exists in `org`.
7. For `silence`: `dur` is greater than zero and not above `max_link_silence_duration`.

Refusals are logged with the reason and a hash of the token, and counted in `response_link_uses_total` with `result="refused"`.

## What each operation does

| `op` | Needs login | Effect on confirmation |
|---|---|---|
| `acknowledge` | No | Adds an acknowledgement for the instance. Nothing else changes (FR-040) |
| `silence` | No | Creates a silence of `dur` seconds, created by the actions service identity, with `createdBy` set to `response link: <name> (unverified)` and the comment from `cmt` |
| `run` | Yes | After login, opens the Grafana confirm page for the manual run; the run endpoint enforces the same permissions as any manual run |

Silence matchers by scope:

| `scp` | Matchers |
|---|---|
| `instance` (default) | `__alert_rule_uid__ = rul` and one equality matcher for each label in `lbl` |
| `rule` | `__alert_rule_uid__ = rul` |
| `labels` | `__alert_rule_uid__ = rul` and the matchers in `mch` |

The rule matcher is always added by the server, so a no-login silence can never match another rule's alerts (FR-038).

Repeats: confirming the same silence link again while its silence is still active returns that silence instead of creating a second one. Confirming an acknowledge link again records a further acknowledgement.

## Default links per alert

When buttons are enabled for the org, each alert of a Grafana-managed rule gets these named links:

| Name | Link |
|---|---|
| `acknowledge` | `op = acknowledge` |
| `silence_1h`, `silence_4h`, `silence_24h` | `op = silence`, `scp = instance`, the matching duration (durations above the operator's maximum are left out) |
| `run_<action uid>` | `op = run`, one per manual attachment of the rule |

If a token would make the link longer than 2,000 characters, that alert gets one link to its page in Grafana instead, labelled as needing login.

Button labels: **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h**, **Run: \<action name\>**. Slack, Teams and email show them per alert. When a channel's limits cannot hold the buttons for every alert in a grouped message, the message shows the buttons it can and a "More alerts in Grafana" link; buttons are never dropped without that link.

## Template function `responseLink`

Available in notification templates of Grafana-kind contact points.

```text
{{ responseLink <alert> <operation> [<name> <value>]... }}
```

| Parameter | Operations | Value |
|---|---|---|
| `"duration"` | `silence` | Go duration string, for example `"8h"`; default `1h`; above the maximum is a template error |
| `"scope"` | `silence` | `"instance"` (default), `"rule"`, `"labels"` |
| `"matchers"` | `silence` with scope `labels` | A map of label name to value (equality), or a list of matcher objects. Never a string to be parsed |
| `"comment"` | `acknowledge`, `silence` | Text, at most 256 characters |
| `"action"` | `run` | Action UID; must be attached to the alert's rule in manual mode |

Example:

```text
{{ range .Alerts }}
<{{ responseLink . "silence" "duration" "8h" "scope" "labels" "matchers" (dict "region" .Labels.region) }}|Silence region 8h>
{{ end }}
```

The function returns the complete signed URL. Values taken from alert data are placed in the signed payload as literal values. Unknown operations or parameters are template errors. For alerts that do not come from a Grafana-managed rule, and when buttons are off, it returns an empty string.

**Preview**: in the template test and preview path the function and the default links return `<root URL>/alerting/respond?t=preview`, which never verifies (FR-043).

## Webhook payload

Each alert object in the webhook contact point payload gains:

```json
"responseLinks": {
  "acknowledge": "https://grafana.example.com/alerting/respond?t=…",
  "silence_1h": "…",
  "silence_4h": "…",
  "silence_24h": "…",
  "run_restart-ingest": "…"
}
```

When the notification contains exactly one alert, the same object is also present at the top level of the payload. The field is absent when buttons are off.

## Confirmation page

`GET /alerting/respond?t=<token>`:

- Valid `acknowledge` or `silence` link: shows the rule title, the instance's labels, the operation, and for a silence the exact matchers and the duration; whether the instance is still firing; a text field "Your name" (required, at most 64 characters) and a **Confirm** button.
- Valid `run` link: shows the action and the instance and a **Log in to continue** button.
- Refused link: explains that the link cannot be used and offers **Continue in Grafana**, which leads to the login-protected page for the alert. The same wording is used for altered and unknown links.

`POST /alerting/respond` with form fields `t` and `name`: verifies again, applies the rate limits, performs the operation, and shows the outcome ("Silenced for 4h", "Acknowledged").

Guarantees:

- `GET` never changes state.
- Response headers: `X-Frame-Options: deny`; `Content-Security-Policy: default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'`; `Referrer-Policy: no-referrer`; `Cache-Control: no-store`.
- The page loads no third-party resources and needs no JavaScript.
- `name` is stripped of control characters, limited to 64 characters, stored and shown as plain text with the marker "unverified", and escaped for the target format when forwarded to chat.
- Rate limits: 5 confirmations per link per minute and 30 per source address per minute; above that the answer is `429`.

## Approve and Reject links

Approval notices carry plain Grafana URLs to the run page (`/alerting/response-actions/runs/<run uid>?decision=approve|reject`). They carry no capability: the page requires login, shows the captured request, and the decision is made only by an explicit click that calls the approve or reject API (FR-032).
