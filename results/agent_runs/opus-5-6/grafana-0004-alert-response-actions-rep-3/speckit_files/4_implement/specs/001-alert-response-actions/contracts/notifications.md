# Contract: Notifications and Templates

Changes to `github.com/grafana/alerting` are marked **[library]**. All are optional: without an issuer, output is unchanged.

## Issuer interface [library]

```go
type ResponseLinkIssuer interface {
    // DefaultLinks returns the standard buttons for a firing alert, or nil.
    DefaultLinks(ctx context.Context, alert AlertRef) []ResponseLink
    // CustomLink returns an empty string when the parameters are invalid.
    CustomLink(ctx context.Context, alert AlertRef, op string, params ResponseLinkParams) string
    // MessageSent reports a delivered message that can be replied to.
    MessageSent(ctx context.Context, ref MessageRef)
}
```

`AlertRef` holds the rule UID, instance ID, start time, status and labels, captured by the notifier. The org is a property of the issuer, never of the alert. Methods must not return errors that fail a notification.

## Default buttons

Added for firing Grafana-managed alerts whose rule has at least one attached action, when the feature and the org switch are on. Resolved alerts get none.

Order: **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h**, then **Run: \<action\>** per manual attachment. Each group is labelled with the alert it belongs to: name plus the labels that differ within the notification. Limits per channel are in [research.md R13](../research.md#r13-buttons-in-notifications).

## Webhook payload

```json
"alerts": [{
  "responseLinks": [
    { "operation": "silence", "label": "Silence 4h", "url": "https://grafana.example.com/alert-response#t=…", "expiresAt": "…" },
    { "operation": "run", "label": "Run: Restart ingest worker", "url": "https://grafana.example.com/alerting/response-actions/run?…" }
  ]
}]
```

The field is omitted when empty.

## Template function `responseLink` [library]

```text
responseLink ALERT OPERATION [NAME VALUE]...
```

| Name | Value | Default |
|---|---|---|
| `duration` | Prometheus duration, up to `7d` | `1h` |
| `scope` | `instance`, `rule`, `labels` | `instance` |
| `matchers` | `coll.Dict` of label to literal value | required for `labels` |
| `comment` | text | generated |

`OPERATION` is `acknowledge` or `silence`. Use `with`, so that an omitted button leaves nothing behind:

```text
{{ range .Alerts.Firing }}
{{ with responseLink . "silence" "scope" "labels" "duration" "8h" "matchers" (coll.Dict "region" .Labels.region) }}
Silence region 8h: {{ . }}
{{ end }}{{ end }}
```

Returns an empty string and logs the reason when: the first argument is not an alert from the notification, the alert is resolved, it has no Grafana rule, a parameter is invalid, a matcher is empty, or the feature is off. Unknown parameter names are template errors at save time where detectable.

Previews and test notifications return `https://grafana.example.com/alert-response#sample`. The page explains that this is a sample.

## Thread replies

Posted after an acknowledgement, silence, decision or finished run, for Slack contact points with a bot token. Self-entered names are shown as `"name" (unverified)`, with Slack control characters escaped. A failed reply is logged and does not affect the operation.

## Approval requests

`NotifyReceiver` **[library]** sends to the action's contact point: action, rule, alert, requester, redacted request, expiry, and **Approve** and **Reject** links to the run page. The links carry no authority.

## Support in preview

| Setup | Actions, runs, approvals in Grafana | Buttons and `responseLink` | Approval requests by contact point |
|---|---|---|---|
| Built-in Alertmanager | yes | yes | yes |
| Remote primary Alertmanager | yes | no | no |
| External Alertmanager only | yes | no | yes |
| Mimir-style integration versions | yes | webhook, Slack, Teams, email: no | no buttons |
