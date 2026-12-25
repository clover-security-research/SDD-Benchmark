# Contract: Change in `github.com/grafana/alerting`

This work is in another repository. Grafana's buttons depend on it (see [research R6](../research.md#r6-buttons-and-responselink-need-a-change-in-grafanaalerting)). All changes are additive: without the annotation, output is byte-for-byte unchanged.

## Order of delivery

1. Merge the change below in `grafana/alerting`.
2. Bump the module in `go.mod` here and wire the message recorder.
3. Update Mimir's dependency for remote Alertmanagers.

During development, add a local checkout with `go work use <path>`. Do not commit that change.

## New package `responselinks`

- Parses `__alert_response_ref__`.
- Builds and signs links as defined in [response-links.md](./response-links.md), and passes its shared test vectors.
- Returns, for a list of alerts, the buttons for each firing alert.

Depends only on the standard library and the library's `models`.

## Templates

- `ExtendedAlert.ResponseLinks`, JSON `responseLinks,omitempty`: a list of `{ "type": "acknowledge" | "silence" | "run", "label": "Silence 4h", "url": "…", "duration": "4h", "actionUid": "…" }`. Set only when `buttons` is true.
- An unexported field on `ExtendedAlert` carries the parsed reference for `responseLink`. It must not be reachable from templates or JSON.
- `responseLink` is registered for Grafana and Mimir template kinds, including `TemplateDefinition.Validate` and `TestTemplate`.

Webhook payloads get `responseLinks` through `ExtendedAlert`. Custom webhook payloads can use `.Alerts[i].ResponseLinks`.

## Removing the annotation

The annotation is a credential, and receivers that copy all annotations would send it to other systems. The library must remove it before a receiver uses the alerts, in at least:

- `receivers/alertmanager/v1`, which posts the raw annotations of every alert. Grafana confirmed this leak in the current version;
- the `v0mimir*` receivers, which use the upstream template data with all annotations.

Until a released version does this, `links.NotificationsBuildLinks` in Grafana stays `false` and alerts carry no annotation. Task T069 sets it to `true`.

## Buttons

For every firing alert with `buttons: true`: Acknowledge, Silence 1h, Silence 4h, Silence 24h, then one "Run: <name>" per manual action. At most 5 alerts; after that, one "View all alerts in Grafana" link. Each group names its alert with the alert name and the labels that differ within the group.

| Channel | Rendering | Limits |
|---|---|---|
| Slack v1 (token and incoming webhook) | `blocks` in a second attachment: a `section` naming the alert and `actions` with URL buttons. The current attachment is unchanged | URL 3,000 characters, button text 75, 25 elements per `actions` block, 50 blocks |
| Teams v1 | A `TextBlock` and an `ActionSet` of `Action.OpenUrl` per alert, before "View URL" | About 28 KB per message |
| Email v1 | `ResponseLinks` in `Alerts` data. The template is in this repository: `emails/templates/ng_alert_notification.mjml` and `.txt` | |
| `v0mimir*` receivers | Not changed | |

If a limit is exceeded, drop buttons in this order: Run buttons beyond the first three, buttons for the last alerts, then all buttons, always keeping the Grafana link when possible. Never shorten alert content for buttons. If Slack answers `invalid_blocks` or `invalid_attachments`, or Teams rejects the size, send once more without buttons.

Alert names, labels and action names are user data: escape them for each channel.

## Message recorder

```go
// GrafanaAlertmanagerOpts
ResponseMessageRecorder ResponseMessageRecorder // optional

type ResponseMessageRecorder interface {
    RecordMessage(ctx context.Context, m ResponseMessage)
}

type ResponseMessage struct {
    IntegrationUID string
    Channel        string
    MessageTS      string
    Alerts         []AlertRef // org, rule, inst, start
}
```

Called only by Slack v1 with a token, after a successful send. It must not block or affect delivery.

## Acceptance

- For every receiver, the annotation and its key are absent from everything that is sent.
- Golden tests for each channel: no annotation, one alert, a group of 5 and of 6, resolved alerts, limits exceeded.
- A failure while building links never makes `Notify` fail.
- No link or key appears in logs. Slack currently logs its whole payload at debug level: redact link fragments there.
