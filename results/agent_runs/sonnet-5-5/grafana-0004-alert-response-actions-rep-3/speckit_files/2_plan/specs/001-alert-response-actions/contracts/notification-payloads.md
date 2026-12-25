# Contract: Notification Payloads

Applies only to alerts of rules with at least one attachment, when the toggle and the org setting are on. Other notifications are unchanged.

## Webhook contact point

Each alert in the payload `alerts[]` gains:

```json
"responseLinks": {
  "acknowledge": "https://grafana.example/alerting/respond?v=1&...",
  "silence1h":   "...",
  "silence4h":   "...",
  "silence24h":  "...",
  "run": [{"action": "Restart ingestion worker", "url": "..."}]
}
```

## Slack (bot token and incoming webhook), Teams, email

Buttons: Acknowledge, Silence 1h, Silence 4h, Silence 24h, and one `Run: <action>` per Manual action. Teams uses open-URL buttons only. Email renders the same links as buttons. The layout lives in `github.com/grafana/alerting`. Grafana's contract with it is the per-alert `ResponseLinks` data (also reachable from templates as `.ResponseLinks`). Pending-approval notices carry Approve and Reject links (login required).

## Internal carrier

The sender writes the links as a JSON annotation named `__response_links__` on the outgoing alert. Reserved double-underscore annotations are hidden from user-facing annotation rendering, as other internal annotations are.
