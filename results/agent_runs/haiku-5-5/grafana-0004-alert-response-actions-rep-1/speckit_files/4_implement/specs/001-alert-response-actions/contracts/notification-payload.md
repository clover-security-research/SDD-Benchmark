# Contract: Notification Payloads and Template Function

**Feature**: `001-alert-response-actions` | **Research**: [../research.md](../research.md) (R5) | **Links**: [response-links.md](./response-links.md)

## 1. Chat and email buttons (Slack, Microsoft Teams, email)

For a rule with response actions, the notification includes:

| Button | Link operation | Notes |
|---|---|---|
| **Acknowledge** | `acknowledge` | Chat-only path (FR-022) |
| **Silence 1h** | `silence`, `dur=1h`, `scope=instance` | Chat-only path |
| **Silence 4h** | `silence`, `dur=4h`, `scope=instance` | Chat-only path |
| **Silence 24h** | `silence`, `dur=24h`, `scope=instance` | Chat-only path |
| **Run: <action name>** | `run`, `action`, `attachment` | One per **manual** attachment (FR-020). Requires Grafana login |

Rendering rules:

- **Slack**: link buttons. Teams: Adaptive Card `Action.OpenUrl` only (spec Assumptions; no `Action.Execute`). Email: a row of text links plus the same URLs.
- A channel that does not support link buttons falls back to text links so each action stays reachable (FR-020, edge case).
- When the org has response buttons off, buttons are not rendered for new notifications. Existing messages keep their buttons, which refuse on press (edge case).
- The link text `Run: <action name>` uses the action name escaped for the target format.

## 2. Webhook contact-point payload

Webhook payloads for such rules include a `responseLinks` object alongside the standard alert payload (FR-021):

```json
{
  "receiver": "ops-webhook",
  "status": "firing",
  "alerts": [
    {
      "status": "firing",
      "labels": { "alertname": "IngestLag", "host": "ingest-07" },
      "fingerprint": "a1b2c3d4e5f60718",
      "responseLinks": {
        "acknowledge": "https://grafana.example.com/alerting/respond/eyJ2IjoxLC...",
        "silence_1h": "https://grafana.example.com/alerting/respond/...",
        "silence_4h": "https://grafana.example.com/alerting/respond/...",
        "silence_24h": "https://grafana.example.com/alerting/respond/...",
        "run_restart-worker": "https://grafana.example.com/alerting/respond/..."
      }
    }
  ]
}
```

- Keys are exactly `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action>` for each manual action (FR-021). `<action>` is the action's URL-safe slug. The slug is unique per rule; duplicates get a numeric suffix.
- The object is present only for rules with response actions. Existing webhook consumers see no change otherwise.
- **Cross-repo note (verified, T007)**: the module has no per-alert link input. Webhook can carry links only through the per-alert `enrichments` mechanism (`receivers/util.go:246`, `templates/template_data.go:133`), which emits the key `enrichments`, not `responseLinks`. A top-level `responseLinks` needs a `grafana/alerting` change (a field on `ExtendedAlert` and webhook emission) plus a version bump in `go.mod`. If the enrichments path is used instead, the contract key becomes `enrichments.responseLinks`. Section 1 (Slack, Teams, email buttons) needs the same module change in those builders.

## 3. Template function `responseLink`

Notification template authors can place their own buttons (FR-026, User Story 6):

```go-template
{{ responseLink "silence" (dict "duration" "8h" "scope" "labels" "matchers" "region=eu-west-1" "comment" "Region maintenance") }}
```

| Parameter | Required | Values | Default |
|---|---|---|---|
| operation (first positional) | yes | `acknowledge`, `silence`, `run`, `approve` | none |
| `duration` | for `silence` | duration string, for example `8h` | `1h` |
| `scope` | no | `instance`, `rule`, `labels` | `instance` |
| `matchers` | for `scope=labels` | comma-separated `name=value` matchers | none |
| `comment` | no | text | empty |
| `action` | for `run`/`approve` | action name or UID | none |

Output: the signed URL string for the current alert instance. The function is registered in `pkg/services/ngalert/state/template/funcs.go` alongside existing template functions.

**Errors** (shown in the template editor and in previews, FR-026, US6.2):

- Unknown operation: `responseLink: unknown operation "<value>"; expected acknowledge, silence, run or approve`.
- Malformed duration or matchers: names the parameter and the expected form.
- `scope=labels` without `matchers`: refused.
- `run`/`approve` in a template without a manual action on the rule: refused at render time with a clear message.

**Preview**: the template preview renders response links with sample data (FR-029). Preview links are marked as examples and are refused if used (they reference a sample fingerprint that is never alerting).

## 4. Compatibility

- The `responseLink` function is only registered when the `alertingResponseActions` toggle is enabled. With the toggle off, a template that uses it fails validation with the standard unknown-function error.
- Existing templates and contact points are unaffected.

## 5. Implementation status and cross-repo change

- **In this repo (done)**: `pkg/services/ngalert/notifier/response_links.go` builds the link set for an instance (Acknowledge, Silence 1h/4h/24h, one Run per manual action with unique slugs), returns nothing when response buttons are off, renders the links as Slack buttons or as escaped text links for email and other channels, and attaches the webhook `responseLinks` object through the module's per-alert extra data (`WithResponseLinkExtraData`). Until the change below lands, the webhook key is `enrichments.responseLinks`.
- **Cross-repo change required in `grafana/alerting`** (not made here; the module is pinned in `go.mod`):
  1. A per-alert link input for the Slack, Microsoft Teams and email builders, so each alert can carry its link buttons. Today Slack buttons are static per contact point and Teams and email content comes from templates only.
  2. A `responseLinks` field on `templates.ExtendedAlert`, emitted by the webhook builder at the alert level, so the webhook object matches section 2 exactly.
  3. A version bump in `go.mod` once the module change is released.
- **Not wired in this repo yet**: the alert pipeline does not call `WithResponseLinkExtraData` (it needs the link set per alert, in alert order), and the notification-template engine is the module's, so `responseLink` is registered only for the state template path (`state/template`).
