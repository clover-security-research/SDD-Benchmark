# Contract: Classifier webhook (outbound)

**Feature**: [../spec.md](../spec.md) (FR-041 to FR-046) | **Research**: [../research.md](../research.md) R-14

The Zulip server calls a classifier operated by the organization. This is the interface the
organization's service must implement.

## Request

`POST <classifier address>` with `Content-Type: application/json`,
`User-Agent: ZulipMessageReview/<zulip version>`.

```json
{
  "held_message_id": 57,
  "version": 2,
  "test": false,
  "realm": {"id": 2, "url": "https://example.zulipchat.com"},
  "channel": {"id": 7, "name": "help"},
  "topic": "install issues",
  "content": "The message as the sender wrote it (Zulip Markdown).",
  "sender": {"id": 31, "role": "member", "account_age_days": 3},
  "attachments": [{"name": "screenshot.png", "size": 48213}]
}
```

- `sender.role` ∈ `owner`, `administrator`, `moderator`, `member`, `guest`. For a bot, the
  values describe the user whose rules apply (its owner, if active).
- No email address, name, IP address or attachment content is sent.
- Sent when a message is held and again after every sender edit (FR-042). `version` identifies
  which edit.

## Transport rules

| Rule | Value |
|------|-------|
| Schemes | `http`, `https` only |
| Timeout | 10 seconds for the whole request |
| Redirects | Not followed; a 3xx response is an error |
| Retries | One, 30 seconds later, after a connection error or a 5xx response. None after a timeout, a 4xx response or an unrecognizable body. |
| Response size | Read up to a fixed cap; larger is an error |
| Destination | Subject to the server's outgoing-request proxy. Loopback, private, link-local and cloud-metadata addresses are refused unless the server administrator has listed them in `http_proxy.allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf` (FR-045). |
| Authentication | Whatever the address itself carries (for example a token in the path or query); nothing else in this release (A-17). The address is shown only to people who can configure it. |

## Response

HTTP 2xx with a JSON object:

```json
{"verdict": "review", "reason": "Contains a link to an unknown domain"}
```

| Field | Type | Notes |
|-------|------|-------|
| `verdict` | `"approve"` \| `"reject"` \| `"review"` | Required, exact lower-case match. |
| `reason` | string | Optional; truncated to 500 characters; shown to reviewers, never to the sender. |

Unknown extra fields are ignored.

## What the server does with the answer

| Answer | Effect |
|--------|--------|
| `approve` | If the item is still waiting, unclaimed and at the `version` sent, and the sender could post it now: delivered, recorded as resolved by the classifier. Otherwise recorded in the history and not applied. |
| `reject` | Under the same waiting/unclaimed/version conditions: rejected, recorded as resolved by the classifier. The sender is told the message was not approved, without the reason. |
| `review` | Stays in the queue; verdict and reason shown to reviewers. |
| Anything else: non-2xx, timeout, connection error, invalid JSON, missing or unknown `verdict`, destination not allowed | Stays in the queue for a person; the error is shown to reviewers. **Never approved.** |

## Test request

`POST /streams/{stream_id}/review_classifier/test` sends, under the same transport rules and
without retry:

```json
{
  "held_message_id": 0,
  "version": 1,
  "test": true,
  "realm": {"id": 0, "url": "https://zulip.example.invalid"},
  "channel": {"id": 0, "name": "test-channel"},
  "topic": "Test topic",
  "content": "This is a test message from Zulip message review. It is not from a real user.",
  "sender": {"id": 0, "role": "member", "account_age_days": 0},
  "attachments": []
}
```

The caller is shown the status code, the time taken and at most the first 2,000 characters of
the body (FR-046). A classifier should answer a request with `"test": true` like any other.
