# Contract: Chat Messages

## Source message

Every formatter receives the same object and may not add data.

```ts
type AssistantChatMessage = {
  event: "NEW_REQUEST" | "CANCELLATION" | "RESCHEDULE" | "SAMPLE";
  principalName: string;
  eventTypeTitle: string;
  startsAt: string; // formatted in the principal's time zone, zone named
  attendee: { name: string; email: string };
  answers: { label: string; value: string }[]; // only questions with showInNotifications
  links: { accept?: string; decline?: string; reschedule?: string; cancel?: string };
};
```

- `accept` and `decline` appear only while the booking needs confirmation; `reschedule` and `cancel` only when possible.
- A reschedule that needs confirmation sends one `RESCHEDULE` message with accept and decline.
- Samples use fixed text and no links.
- All strings are untrusted, including names and event titles. Limits: 200 characters each, 500 per answer.

## Formats

| Product | Body | Buttons |
|---|---|---|
| Slack | `blocks` with `plain_text`; escaped `text` | `actions` block with URL buttons |
| Google Chat | `cardsV2`, HTML escaped | `buttonList` with `openLink` |
| Microsoft Teams | Adaptive Card in a `message` attachment, `RichTextBlock` | `Action.OpenUrl` |
| Mattermost | Markdown `text`, values in inline code | Markdown links |
| Rocket.Chat | `text` and `attachments`, values in inline code | Attachment URL buttons |
| Zulip | Slack-compatible `text`, values in inline code | Links |
| Generic | `{ version: 1, ...message }` with ISO times and the time zone | `links` |

## Required test inputs

Each formatter must render these as literal text in name, title and answer: `@channel`, `@all`, `<!everyone>`,
`<users/all>`, `@**all**`, `[x](https://evil.example)`, `<a href="https://evil.example">x</a>`,
`https://evil.example`, `*bold*`, runs of backticks, line breaks, and bidirectional override characters.

## Delivery

POST with `Content-Type: application/json`. Any 2xx is success. Three attempts over about 10 minutes, each
rechecking the feature, delegation, preference and booking. Logs hold the delivery id, status and latency only.
