# Contract: Classifier

A service run by the organization. Zulip calls it when a message is held and after every edit.

## Request

`POST <address>` with `Content-Type: application/json`:

```json
{
  "held_message_id": 42,
  "version": 1,
  "is_test": false,
  "organization": {"id": 2, "name": "Example", "url": "https://chat.example.com"},
  "channel": {"id": 7, "name": "citizen-feedback"},
  "topic": "roads",
  "content": "The raw Markdown content",
  "sender": {"id": 10, "role": 600, "account_age_days": 1},
  "attachments": [{"name": "photo.png", "size": 20480}]
}
```

`role` uses the values of the users API. For a bot, `sender` describes the bot itself.

## Response

HTTP 200 with JSON of at most 64 KiB:

```json
{"verdict": "approve", "reason": "Optional text, shown to reviewers only"}
```

`verdict` is `approve`, `reject` or `review`. `reason` is cut at 1,000 characters.

## Outcomes

| Result | Effect |
|---|---|
| `approve`, `reject` on the latest version, unclaimed | Applied and recorded as the classifier's decision |
| Same, but a person has claimed the item | Shown as advice |
| Any answer for an older version | Ignored |
| `approve`, but delivery is blocked | Waits for a person, with the reason |
| `review` | Waits for a person, with the reason |
| Connection failure or HTTP 5xx | One retry after 30 seconds, then waits for a person |
| No complete answer in 10 seconds | Waits for a person |
| Other status, redirect, invalid JSON or verdict | Waits for a person |
| Address denied by the outgoing proxy | Waits for a person, "not permitted by the server's network rules" |

No failure ever delivers or rejects a message.

## Test

Sends the request above with `is_test: true`, `held_message_id: 0` and made-up content. Returns:

```json
{
  "outcome": "ok", "http_status": 200, "duration_ms": 184,
  "verdict": "approve", "reason": null, "response_excerpt": "{\"verdict\": \"approve\"}"
}
```

`outcome` is `ok`, `not_permitted`, `connection_error`, `timeout`, `bad_status` or `unreadable`. `response_excerpt` has at most 2,000 characters and is shown as plain text. It is empty for `not_permitted`.
