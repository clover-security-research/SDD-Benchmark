# Contract: Delivery payloads

**Scope**: Outbound messages for email and the four chat services (FR-031, FR-032, FR-033, FR-034). Each message shows the label, the build (job and number), the result and the link (FR-032). The "Send test" message uses the same shape with the text `Test message from Jenkins Shared Build Links` and the same fields.

Transport rules for every chat channel (R-6):
- `POST` with `Content-Type: application/json; charset=UTF-8`.
- Through the controller's configured outbound proxy (`ProxyConfiguration.createProxy()`).
- Redirects followed (FR-034, US6 scenario 4).
- 30-second timeout per attempt (FR-034).
- Response status and body are returned to the dialog exactly as received (FR-033). Only the stored copy is trimmed.
- Retry schedule: attempts at 0, +1, +5 and +15 minutes (FR-037). Failures visible on the link list until a retry succeeds.

Values used in the templates below:

| Placeholder | Source |
|---|---|
| `{label}` | `SharedLink.label` |
| `{job}` | Job display name of the shared build |
| `{build}` | Build display name and number, e.g. `release #142` |
| `{result}` | Build result, or `RUNNING` while in progress |
| `{url}` | Full link URL (`<root or resource root>/share/<id>/`) |
| `{expiry}` | Expiry in ISO-8601, or `no expiry (kept build)` |

## Email (Mailer plugin)

Provided by the Mailer plugin through `SharedLinkDeliveryChannel` (R-5). Core does not send mail itself.

- Subject: `Shared build: {job} {build} ({result})`
- Plain-text body (required), HTML body optional:

```text
{label}

{job} {build} finished with {result}.
Open the shared build: {url}
This link expires: {expiry}
```

## Slack and Mattermost

Incoming-webhook JSON, Slack-compatible.

```json
{
  "text": "Shared build: {label}",
  "blocks": [
    { "type": "section", "text": { "type": "mrkdwn",
        "text": "*{label}*\n{job} {build}: *{result}*" } },
    { "type": "section", "text": { "type": "mrkdwn", "text": "<{url}|Open shared build>" } }
  ]
}
```

Mattermost accepts the same payload through its Slack-compatible incoming webhooks (`text` is used when `blocks` is ignored).

## Microsoft Teams

Incoming webhook for Teams Workflows, posting an Adaptive Card.

```json
{
  "type": "message",
  "attachments": [
    {
      "contentType": "application/vnd.microsoft.card.adaptive",
      "content": {
        "type": "AdaptiveCard",
        "version": "1.4",
        "body": [
          { "type": "TextBlock", "text": "{label}", "weight": "Bolder", "wrap": true },
          { "type": "TextBlock", "text": "{job} {build}: {result}", "wrap": true },
          { "type": "TextBlock", "text": "Expires: {expiry}", "wrap": true }
        ],
        "actions": [ { "type": "Action.OpenUrl", "title": "Open shared build", "url": "{url}" } ]
      }
    }
  ]
}
```

**Verify during implementation**: the current Teams webhook format; the test in `SharedLinkWebhookChannelTest` pins the fields above.

## Google Chat

Incoming webhook with a Cards v2 message.

```json
{
  "cardsV2": [
    {
      "cardId": "shared-build",
      "card": {
        "header": { "title": "{label}", "subtitle": "{job} {build}" },
        "sections": [
          { "widgets": [
              { "textParagraph": { "text": "Result: {result}" } },
              { "buttonList": { "buttons": [
                  { "text": "Open shared build", "onClick": { "openLink": { "url": "{url}" } } }
              ] } }
          ] }
        ]
      }
    }
  ]
}
```

**Verify during implementation**: the Cards v2 field names against the current Google Chat reference.

## Test send

- Posts a sample message with `label` = the label being entered in the dialog (or the saved link's label) and `url` = the link's URL.
- The dialog shows: `HTTP <status>` and the response body as received. A redirect is shown as the final status after following it, with the chain noted.
- A timeout or network failure shows the local error text instead of a status (FR-033 applies to responses only).

## Retry failure record

The link list shows, per destination: channel, last status (or local error), attempts used, and next attempt time when one is pending. Destinations are shown with the host only; the full webhook URL is shown only to its sharer on the Share dialog (it is a secret for the service).
