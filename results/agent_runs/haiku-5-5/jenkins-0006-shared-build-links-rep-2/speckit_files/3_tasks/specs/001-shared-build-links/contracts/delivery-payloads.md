# Contract: Delivery Payloads and Webhook Behaviour

Applies to FR-028 to FR-034 and to the delivery records in data-model.md. The webhook URL is a credential for the chat service. It is never written to logs in full, and is shown back to its owner only in the share dialog.

## Common content

Every message (email and chat) carries the same four fields (FR-029, US7 scenario 2):

| Field | Source |
|-------|--------|
| Label | The link's label |
| Build | Job display name and build display name (for example `release-app #42`) |
| Result | Build result, or "running" when it is not finished |
| Link | `<root URL>/share/<id>/` |

Sample text used by Send test (FR-030):

> Shared Build Links test message from {controller root URL}. Nothing has been shared yet.

Test messages are labelled as tests so they are not mistaken for a real link.

## Email

- Sent to each address in `recipients` as one message per delivery (FR-028, US7 scenario 3).
- Subject: `Shared build: {job display name} #{number} ({result})`.
- Body: the common content, in plain text, with the link on its own line.
- Uses the controller's mail settings through the Mailer plugin (research.md Decision 9).
- If mail is not configured, the dialog says so and the record is FAILED with "Mail is not configured on this controller." No success is reported (FR-028).

## Chat

Only `https` webhook URLs are accepted. The service is chosen by the sharer. Each service gets its own body, with the same four fields.

### Slack (incoming webhook)

```json
{
  "text": "Shared build: <label>",
  "blocks": [
    { "type": "section", "text": { "type": "mrkdwn", "text": "*<label>*\n<job> #<number> — <result>" } },
    { "type": "section", "text": { "type": "mrkdwn", "text": "<<link>|Open shared build>" } }
  ]
}
```

### Microsoft Teams (incoming webhook, Adaptive Card)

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
          { "type": "TextBlock", "text": "<label>", "weight": "Bolder" },
          { "type": "TextBlock", "text": "<job> #<number> — <result>", "wrap": true }
        ],
        "actions": [ { "type": "Action.OpenUrl", "title": "Open shared build", "url": "<link>" } ]
      }
    }
  ]
}
```

### Mattermost (incoming webhook)

```json
{
  "text": "**Shared build: <label>**\n<job> #<number> — <result>\n<link>"
}
```

### Google Chat (incoming webhook)

```json
{
  "cardsV2": [
    {
      "cardId": "shared-build",
      "card": {
        "header": { "title": "<label>", "subtitle": "<job> #<number> — <result>" },
        "sections": [ { "widgets": [ { "buttonList": { "buttons": [ { "text": "Open shared build", "onClick": { "openLink": { "url": "<link>" } } } ] } } ] } ]
      }
    }
  ]
}
```

Values are JSON-escaped. Labels and job names are plain text, and Markdown or mrkdwn characters in them are escaped for each service so they are not rendered as formatting.

## Webhook behaviour

| Rule | Source |
|------|--------|
| `https` only; other schemes refused in the dialog | Security |
| Redirects followed to the final destination | FR-034, spec edge case (regional endpoint) |
| Controller's outbound proxy used | FR-034, `Jenkins.getProxy()` |
| 30-second timeout for each post | FR-034 |
| Response status and body returned to the dialog exactly as received | FR-030, SC-008 |
| Body shown in full to the sharer; length capped only by the dialog's display limit | SC-008 |
| Full webhook URL not written to logs; host and service name only | Security |

### Send test

- Posts one sample message immediately (FR-030). Does not create a link, record a delivery of the real type, or count toward the five recent destinations until the sharer presses Send (decision for this plan).
- The dialog shows the status code and body, and the service's error text unchanged (spec US7 scenario 2, for example "Invalid webhook URL" or "channel_not_found").

## Retries and failure

| Attempt | When | Result if it fails |
|---------|------|--------------------|
| 1 | Immediately (or on build completion, for "Send when finished") | Schedule retry 1 |
| 2 (retry 1) | 1 minute after the first failure | Schedule retry 2 |
| 3 (retry 2) | 5 minutes after the first failure | Schedule retry 3 |
| 4 (retry 3) | 15 minutes after the first failure | FAILED (FR-033) |

- Each retry is run by `ShareLinkDeliveryWork` from the persisted `nextAttemptAt` (research.md Decision 11), so a restart does not lose or repeat a send.
- FAILED records stay visible on the build's link list with the last error. The link itself keeps working (spec edge case).
- A SENT record is never sent again (spec "delivered once").

## "Send when finished"

- Created as WAITING for a running build (FR-032).
- Moves to PENDING when the build completes or is aborted, and is then sent once (spec Open question 1, US7 scenario 4).
