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
- **Cross-repo note**: the payload is produced through the `grafana/alerting` module used by the notifier. The field addition may need a change and a version bump in that module (research.md, Findings). Tracked as a dependency in tasks.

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
