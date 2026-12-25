# Contract: Notification Surfaces

**Owner**: template functions in `pkg/services/ngalert/state/template/funcs.go`; validation in `pkg/services/ngalert/notifier/templates.go`; default buttons and webhook payload in the integration layer (`github.com/grafana/alerting`, see R-08) | **Feature**: [../spec.md](../spec.md) | **Research**: [R-08](../research.md#r-08-notification-surfaces-template-functions-default-buttons-and-responselinks)

This contract covers what notification authors and chat users see: the template functions, the default buttons, and the webhook `responseLinks` object.

## Template functions

Each function returns a response link URL (see [response-links.md](./response-links.md)). The current alert provides the rule UID, namespace, instance fingerprint and organisation at render time.

| Function | Signature in templates | Operation | Notes |
| -------------------- | --------------------------------------------------------------------- | --------- | ----- |
| `responseAck` | `{{ responseAck }}` or `{{ responseAck "comment text" }}` | `ack` | Comment is optional. |
| `responseSilence` | `{{ responseSilence "8h" }}`, `{{ responseSilence "8h" "region" "eu-west-1" }}` | `silence` | Duration first. Scope and matchers are named parameters, see below. |
| `responseRun` | `{{ responseRun "<attachment-uid>" }}` | `run` | Requires the attachment to exist on the rule (checked at save and preview). |

Silence named parameters, given as key-value pairs after the duration:

| Name | Values | Default |
| ---------- | ------------------------------------------------ | ------- |
| `scope` | `instance`, `rule`, `labels` | `instance` |
| `matchers` | a label matcher list such as `region=eu-west-1,team=db` (required when `scope = labels`) | none |
| `comment` | any text, max 500 characters | none |

Duration defaults to `1h` when the call omits it (FR-034, spec User Story 6 scenario 2). Duration zero, negative or unparseable: refused.

Validation (FR-036):
- Unknown function, unknown parameter name, unknown scope, or a `run` attachment that does not exist are reported when the template is **saved** or **previewed**. The message names the invalid part, for example `unknown parameter "scopee" in responseSilence`.
- Template preview (FR-037) renders the same functions against the sample alert data, so authors see the link that would be sent.

## Default buttons

Slack, Microsoft Teams and email notifications for a rule that has response actions include (FR-027):

| Button label | Operation | Shown when |
| --------------------- | --------- | ---------- |
| Acknowledge | `ack` | Response buttons are on for the organisation. |
| Silence 1h | `silence` (`1h`, scope `instance`) | Same. |
| Silence 4h | `silence` (`4h`, scope `instance`) | Same. |
| Silence 24h | `silence` (`24h`, scope `instance`) | Same. |
| Run: `<action name>` | `run` | One per **manual** attachment on the rule. |

Rules:
- Teams uses open-link actions only, not bot actions (spec Assumptions, open question 2).
- Slack buttons are link buttons and need no Slack app interactivity endpoint, so existing Slack contact points keep working (spec Assumptions).
- With response buttons off for the organisation, new messages carry no response buttons; links in older messages are refused (FR-038).
- A notification template can replace the default set with its own buttons using the template functions above.

**Dependency**: the default buttons and the webhook payload are produced by the integration layer in `github.com/grafana/alerting`. The plan's notification PR depends on confirming the module's template-data or default-template hook (R-08). This is the only place where the design relies on code outside the repository.

## Webhook contact point payload

The webhook payload (FR-028) gains a `responseLinks` object. Keys are fixed names so custom chat bots can rely on them:

```json
{
  "...": "existing webhook fields unchanged",
  "responseLinks": {
    "acknowledge": "<url>",
    "silence_1h": "<url>",
    "silence_4h": "<url>",
    "silence_24h": "<url>",
    "run_<attachment-uid>": "<url>"
  }
}
```

- `acknowledge` and each `silence_<duration>` key are always present when response buttons are on.
- `run_<attachment-uid>` appears once per manual attachment. The key uses the attachment UID, not the action name, so keys stay valid when an action is renamed.
- When response buttons are off, `responseLinks` is omitted entirely.
- Existing consumers that ignore unknown fields are unaffected.

## Chat attribution

- Chat users have no Grafana identity. Their actions are attributed to the display name the chat platform supplies (spec Assumptions). The name is shown as provided.
- The confirmation text in the chat thread is the result returned to the responder (for example "Silenced for 4h by <display name>"), and the same actor appears on the alert timeline (FR-035).

## Compatibility

- Adding template functions is additive. Existing templates keep rendering the same text.
- The `responseLinks` key naming is part of this contract. Renaming a key is a breaking change for chat bots and needs a new version of the webhook payload.
