# Contract: Response Buttons in Notifications (FR-027, FR-028, FR-033)

**Feature**: `001-alert-response-actions` | Implementation: `github.com/grafana/alerting` (upstream PR plus a `go.mod` bump) and `emails/templates/` in this repository. See research R11.

## When buttons are present

A notification for alert *A* carries response buttons only when **all** of these hold:

1. `alertingResponseActions` is on and `[unified_alerting.response_actions] enabled = true`.
2. *A* comes from a Grafana-managed rule with at least one response-action attachment. The scheduler marks such alerts with the private annotation `__response_actions__`.
3. The org has response links enabled.

Otherwise payloads are **identical** to today's, with no empty fields. Existing contact points need no configuration change.

## Webhook (v1) payload

`responseLinks` is added to each element of `alerts[]`. When the notification contains exactly one alert, it is also mirrored at the top level.

```json
{
  "receiver": "ops-webhook",
  "status": "firing",
  "alerts": [
    {
      "status": "firing",
      "labels": { "alertname": "Matchmaking queue depth", "region": "eu-west" },
      "annotations": { "summary": "Queue depth 12k" },
      "fingerprint": "8f2c3a...",
      "silenceURL": "https://grafana.example.com/alerting/silence/new?...",
      "responseLinks": {
        "acknowledge": "https://grafana.example.com/alerting/respond#t=v1....",
        "silence_1h":  "https://grafana.example.com/alerting/respond#t=v1....",
        "silence_4h":  "https://grafana.example.com/alerting/respond#t=v1....",
        "silence_24h": "https://grafana.example.com/alerting/respond#t=v1....",
        "run_drain_service": "https://grafana.example.com/alerting/respond#t=v1...."
      }
    }
  ],
  "responseLinks": { "...": "same as alerts[0].responseLinks when len(alerts)==1" },
  "groupLabels": {}, "commonLabels": {}, "commonAnnotations": {}, "externalURL": "…", "version": "1", "groupKey": "…"
}
```

The keys are defined in [response-links.md §3](./response-links.md#3-default-buttons-fr-028). Approval-request alerts carry `approve` and `reject` instead of the default set.

## Slack (incoming webhook and bot token)

An `actions` block of URL buttons is appended for each alert that has links. It is capped at Slack's 25-element limit per block, so several blocks are used if needed, with at most 5 alerts' button sets per message. Beyond that, a context line reads "Open Grafana to respond to the other N alerts".

```json
{ "type": "actions", "elements": [
  { "type": "button", "text": { "type": "plain_text", "text": "Acknowledge" }, "url": "https://…#t=…" },
  { "type": "button", "text": { "type": "plain_text", "text": "Silence 1h" },  "url": "https://…#t=…" },
  { "type": "button", "text": { "type": "plain_text", "text": "Silence 4h" },  "url": "https://…#t=…" },
  { "type": "button", "text": { "type": "plain_text", "text": "Silence 24h" }, "url": "https://…#t=…" },
  { "type": "button", "text": { "type": "plain_text", "text": "Run: Drain service" }, "url": "https://…#t=…" }
]}
```

Button URLs must be at most 3,000 characters. The signer guarantees this by using `lref` (see [response-links.md §2](./response-links.md#2-token-format-version-1)). Thread updates ("Silenced by …") are best-effort and only possible for bot-token contact points. They are a non-goal for this plan (spec Assumptions).

## Microsoft Teams (v1)

One `Action.OpenUrl` per button is added to the existing `ActionSet`, after "View URL". Teams `Action.Execute` is out of scope (spec Assumptions).

## Email

`emails/templates/ng_alert_notification.mjml` and `.txt` render a button row per alert from `.ResponseButtons`, with `Title` and `URL`. The HTML is regenerated with the existing email build (`make` target in `emails/`).

## Template data additions (Grafana template kind)

| Field / function | Type | Description |
|---|---|---|
| `.Alerts[i].ResponseLinks` | `map[string]string` | Same keys as the webhook. Empty if not applicable |
| `.Alerts[i].ResponseButtons` | `[]{Key, Title, URL}` | Ordered for rendering |
| `responseLink` | func | See [response-links.md §4](./response-links.md#4-responselink-template-function-fr-033) |

## Approval-request notifications (FR-027)

When a run enters `pending_approval`, a synthetic alert is posted to the org Alertmanager:

- **labels**: the instance labels plus `__response_approval_run__=<runUID>`.
- **annotations**: `summary="Approval requested: <action> on <rule title>"` and `description="Requested by <user or 'automatic'>; quorum <n>; expires <time>"`.
- **startsAt**: now. **endsAt**: the run's `expires_at`. The alert is resolved early when the run leaves `pending_approval`.
- **buttons**: **Approve** and **Reject** only.

The alert follows the rule's normal routing. Its delivery is subject to the route's grouping timers (research R9 trade-off).
