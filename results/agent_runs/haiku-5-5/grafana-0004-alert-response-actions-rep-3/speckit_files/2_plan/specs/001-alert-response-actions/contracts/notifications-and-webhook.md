# Contract: Notifications and Webhook Payload

Covers FR-016, FR-017, FR-020, FR-023, FR-024, FR-025 and User Story 7. Links are defined in [response-links.md](./response-links.md).

## Buttons in Slack, Microsoft Teams and email

For a rule with Response Actions enabled, the built-in notification templates add:

| Button | Channel behaviour | Link operation |
|--------|-------------------|----------------|
| Acknowledge | Open URL (Slack, Teams, email). No Grafana login required to confirm. | `acknowledge` |
| Silence 1h / Silence 4h / Silence 24h | Open URL. No Grafana login required to confirm. | `silence` with `duration` |
| Run: `<action>` (one per manual attachment) | Open URL. Login required, then confirmation (FR-017). | `run` |

Teams uses open-URL buttons only (Assumptions, PRD open question 2). No bot-based Adaptive Card execution is part of this contract.

Template variable: `ResponseLinks` is available in the alert template data:

```text
{{ .ResponseLinks.Acknowledge }}
{{ .ResponseLinks.Silence1h }}
{{ .ResponseLinks.Silence4h }}
{{ .ResponseLinks.Silence24h }}
{{ range .ResponseLinks.Runs }}{{ .Name }} {{ .URL }}{{ end }}
```

Each value is an absolute URL. Values are computed per alert instance and per episode.

## Template helper: `responseLink`

Available in notification templates (FR-020):

```text
{{ responseLink "silence" "duration" "8h" "scope" "labels" "matchers" "region=eu-west" }}
{{ responseLink "acknowledge" }}
{{ responseLink "run" "action" "act-restart-worker" }}
```

| Argument | Rules |
|----------|-------|
| operation (first) | `acknowledge`, `silence`, `run`. `approve` is not available to templates. |
| `duration` | Go duration. Default `1h` when omitted (User Story 7 scenario 2). |
| `scope` | `instance` (default), `rule`, `labels`. `labels` requires `matchers`. |
| `matchers` | Pairs of `name=value`. Values may use the alert's labels, e.g. `{{ .Labels.region }}`. |
| `comment` | Free text, escaped for the target. |
| `action` | Action UID, required for `run`. |

Invalid arguments make the template render fail with an error that names the helper and the argument. Rendering uses `missingkey=error`, so a missing label is an error and not an empty value.

## Template preview (FR-024)

The notification template preview renders `responseLink` against sample data. The preview output shows the link URL with a `[sample]` marker in the signature position, so previews cannot be used as live links.

## Webhook contact point payload (FR-023)

Webhook payloads from a rule with Response Actions include a `responseLinks` object alongside the existing alert fields:

```json
{
  "receiver": "ops-webhook",
  "status": "firing",
  "alerts": [
    {
      "status": "firing",
      "labels": {"alertname": "HighCPU", "host": "web-1"},
      "annotations": {},
      "fingerprint": "abc123",
      "responseLinks": {
        "acknowledge": "https://grafana.example.com/alerting/response/acknowledge?p=...&s=...",
        "silence_1h": "https://grafana.example.com/alerting/response/silence?p=...&s=...",
        "silence_4h": "https://grafana.example.com/alerting/response/silence?p=...&s=...",
        "silence_24h": "https://grafana.example.com/alerting/response/silence?p=...&s=...",
        "run_restart_worker": "https://grafana.example.com/alerting/response/run?p=...&s=..."
      }
    }
  ]
}
```

- Keys are exactly `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, plus `run_<action>` for each manual action attached to the rule (FR-023).
- `responseLinks` is omitted when the rule has no Response Actions or response buttons are disabled for the organisation. Existing consumers see no change for rules without the feature.
- The payload contract is additive. Existing fields and their order are unchanged, so current webhook consumers keep working.

## Backwards compatibility

- Notifications for rules without attachments are byte-for-byte unchanged (apart from the absence of new fields).
- Previously sent links keep working for as long as the rule exists (Assumptions), and they refuse with a clear message when buttons are disabled (FR-025).
