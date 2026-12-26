# Contract: Classifier

Zulip sends `POST` with `Content-Type: application/json` to the configured address through the outgoing proxy.

## Request

```json
{
  "held_message_id": 31,
  "version": 2,
  "test": false,
  "organization": {"id": 2, "name": "Halden", "url": "https://halden.example.com"},
  "channel": {"id": 9, "name": "citizen-feedback"},
  "topic": "Parking permits",
  "content": "How do I renew ...",
  "widget_content": null,
  "sender": {"id": 44, "role": 600, "account_age_days": 2},
  "attachments": [{"name": "form.pdf", "size": 48213}]
}
```

`content` is the Markdown source. A test uses fixed sample text, `held_message_id: 0`, `test: true`, and the tester as sender.

## Response

HTTP 2xx, at most 64 KB, within 10 seconds in total:

```json
{"verdict": "approve", "reason": "optional text"}
```

| Result | Effect |
|---|---|
| `approve` or `reject` for the current, unclaimed version | Resolved by the classifier |
| `review`, or any verdict on a claimed item | Verdict and reason shown to reviewers |
| Verdict for an older version | Discarded |
| Approved, but the sender may no longer post | Item waits, with the explanation shown |
| `connection_failed`, `timeout`, `server_error` (5xx) | One retry after 30 seconds, then waits with the error |
| `address_not_allowed`, `redirect`, `http_error` (other non-2xx), `response_too_large`, `invalid_response` | Waits with the error; no retry |

Reviewers are notified only when no attempt is pending.

## Test result

```json
{"status_code": 200, "duration_ms": 184, "verdict": "review", "reason": "unsure", "error": null, "raw_response": "..."}
```

`raw_response` is the first 2,000 characters and is present only for organization administrators; clients must show it as plain text. Tests aren't retried and are limited to 5 per minute per user.
