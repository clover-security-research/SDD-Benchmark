# Contract: Classifier (outbound HTTP)

**Feature**: [../spec.md](../spec.md) (FR-045 to FR-051, User Story 7) | **Research**: [../research.md](../research.md) (R9)

Zulip is the client. The classifier is a service run by the organization.

## Which address is used

| Channel `review_classifier_policy` | Address |
|---|---|
| `custom` | the channel's `review_classifier_url` |
| `organization_default` | the organization's `default_review_classifier_url`, if set |
| `disabled` | none |

## Where requests may go

- Every request (real and test) is sent through the server's outgoing proxy with `zerver/lib/outgoing_http.py`. With the default configuration the proxy refuses the server itself, link-local and cloud metadata addresses, and all private ranges. The server's operator can permit specific internal addresses with `[http_proxy] allow_addresses` / `allow_ranges` in `zulip.conf`.
- If a production server has no outgoing proxy, no classifier request is made.
- Redirects are not followed; a 3xx response is a failure.
- Accepted addresses: `http` or `https`, with a hostname, without a user-info part.
- A refused destination is reported to the administrator as "destination not allowed", and for a held message as a classifier failure.

## Request

`POST <address>`, `Content-Type: application/json`, timeout 10 seconds.

```json
{
  "held_message_id": 17,
  "version": 2,
  "organization": {"id": 2, "host": "example.zulipchat.com"},
  "channel": {"id": 5, "name": "help"},
  "topic": "licensing",
  "content": "raw Markdown of the message",
  "sender": {"id": 31, "role": "member", "account_age_days": 3},
  "attachments": [{"name": "screenshot.png", "size": 48211}]
}
```

Sent when a message is held and after each sender edit (FR-046). Attachment contents are not sent. For a bot, `sender` describes the bot.

The **test** request has the same shape with fixed sample values and `"test": true`; it never contains real content (FR-050).

## Response

HTTP 200 with a JSON object, at most 64 KiB:

```json
{"verdict": "approve", "reason": "optional short text"}
```

| `verdict` | Effect |
|---|---|
| `approve` | The message is delivered, if it is still pending, still at the version that was sent, and the sender may still post. Recorded as decided by the classifier. |
| `reject` | The message is rejected under the same pending and version conditions. Recorded as decided by the classifier. |
| `review` | The message stays in the queue; `reason` is shown to reviewers. |

`reason` is cut to 500 characters and handled as plain text everywhere.

## Failures

| Case | Handling |
|---|---|
| Connection failure, timeout, HTTP 5xx | One retry 30 seconds later; then failure. |
| HTTP 3xx, 4xx, non-JSON body, unknown `verdict`, body over the cap | Failure, no retry. |
| Destination not allowed | Failure, no request made. |
| Verdict arrives for an older version or a resolved message | Ignored. |

On failure the message stays pending for a person and reviewers see that the classifier failed (FR-048). Reviewers can act at any time, whether or not a verdict has arrived.
