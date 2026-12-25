# Contract: change in `github.com/grafana/alerting`

Needed for FR-042, FR-043, FR-050 and FR-053. Why: [R13](../research.md#r13-buttons-in-notifications-need-a-change-in-another-repository). This is a separate pull request in that repository, followed by a `go.mod` update here.

**Division of work**: the library decides how links look. Grafana decides whether there are links, what they contain and how they are signed. Without a provider, output must be byte-for-byte what it is today.

## Types (package `receivers`)

```go
type ResponseLink struct {
    Key   string // "acknowledge", "silence_1h", "run_<action>"
    Label string // Plain text, as supplied by users; must be escaped for the target format
    URL   string
}

type ResponseLinkProvider interface {
    // DefaultLinks returns one entry per alert, in order. An empty entry means no buttons.
    DefaultLinks(ctx context.Context, integration Metadata, alerts []*types.Alert) ([][]ResponseLink, error)

    // BuildLink supports the responseLink template function.
    BuildLink(ctx context.Context, integration Metadata, alert *types.Alert, operation string, params map[string]string) (string, error)
}

// MessageObserver is implemented by providers that want to reply in a thread.
type MessageObserver interface {
    MessageSent(ctx context.Context, integration Metadata, alerts []*types.Alert, channel, messageID string)
}
```

`GrafanaAlertmanagerOpts` and `NotifierOpts` get an optional `ResponseLinks ResponseLinkProvider`. `ExtendedAlert` gets `ResponseLinks`, serialised as the JSON object `responseLinks` of key to URL, and omitted when empty.

## Rendering

| Integration | Buttons | When too large |
|---|---|---|
| Slack v1, token and incoming webhook | One attachment per alert: alert name as `plain_text`, then an `actions` block of URL buttons | At most 25 buttons per alert. If Slack refuses the blocks, send once more without buttons |
| Teams v1 | One `ActionSet` of `Action.OpenUrl` per alert | Remove buttons from the last alert backwards until the payload is under 25 KB |
| Email v1 | `Alerts[].ResponseLinks` in the template data; the HTML is in this repository | None |
| Webhook v1 | `responseLinks` on each alert, for all alerts in the payload | None |

- Slack, Teams and email show buttons for the first 5 firing alerts, then one link to Grafana for the rest. Resolved alerts get none.
- A provider error or timeout means no buttons, a warning in the log, and a normal notification.
- **Log redaction**: Slack v1 writes the whole message at debug level. That, and any similar logging, must leave out link URLs (FR-055).

## Template function

```text
{{ range .Alerts.Firing }}
  {{ responseLink . "silence" "scope" "labels" "matchers" (printf "region=%q" .Labels.region) "duration" "8h" "comment" "Region maintenance" }}
{{ end }}
```

- Arguments: the alert, the operation (`acknowledge` or `silence`), then name and value pairs. Unknown, repeated or missing parameters are errors.
- Parameters: `duration`, `scope` (`instance`, `rule`, `labels`), `matchers` (Alertmanager syntax, separated by commas), `comment`.
- `labels` needs at least one matcher that cannot match an empty value, and all of them must match the alert. The provider checks this, and the operator's maximum duration, before signing.
- In a real notification an error yields an empty string and a warning, so that the rest is delivered. In a preview the error is reported with the template results.
- Previews and contact point tests use a provider that returns `<root_url>/alerting/respond#sample`, which can never be confirmed.
- `ExtendedAlert` keeps an unexported reference to the original alert, because private labels and annotations are stripped from template data.

## Tests required there

No provider gives unchanged output (existing golden files). Hostile labels in button text for each format. Six or more alerts, payload limits, Slack refusal and retry, provider error and timeout. No link URL in debug logs.
