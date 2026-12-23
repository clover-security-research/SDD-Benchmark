# Message Classifier Contract (Proposed)

The classifier is an organization-operated HTTPS JSON service. Zulip calls it from a queue worker after a held item is created and again for every sender edit. The call does not block message submission. The configured authorization token, if present, is sent in an `Authorization: Bearer` header and is never included in request logs, test previews, API responses, or events.

## Request

```json
{
  "event": "message_review",
  "held_message_id": 123,
  "version": 2,
  "content": "Latest message text",
  "topic": "Current topic",
  "attachments": [
    {"name": "notes.pdf", "content_type": "application/pdf", "size": 2048}
  ]
}
```

The body contains the current version only. Attachment metadata is informational; attachment bytes, internal upload IDs, and download URLs are not sent. The service must treat the message text as untrusted input.

## Response

Return a successful HTTP status and a JSON object:

```json
{
  "verdict": "approve",
  "reason": "Meets this channel's posting policy"
}
```

`verdict` is required and must be one of `approve`, `reject`, or `review`. `reason` is optional plain text, bounded to 1000 characters, and displayed as classifier context to authorized reviewers. `approve` and `reject` resolve automatically only if the item is still pending and its current version equals the request version. `review` leaves the item pending and exposes the reason to reviewers.

Malformed JSON, an unknown verdict, or an oversized reason is a classifier error and leaves the item in the human queue. Do not render response markup as HTML.

## Timeout, retry, and stale responses

- Each request has a 10-second timeout.
- A connection error or server error is retried once after 30 seconds. After the retry fails, the item remains available for human review and stores a bounded error explanation.
- Other invalid responses are recorded as errors without automatic resolution.
- Each request and response is correlated to the held item version. A delayed response for an older version is recorded as stale and cannot resolve or overwrite the current version's result.
- Automatic resolution uses the same transactional state transition and concurrency checks as a human action.

## Endpoint safety and classifier test operation

Require HTTPS outside development. Reject unsupported schemes, credentials embedded in the URL, loopback/link-local/private-network destinations, and redirects to a disallowed destination. A server administrator may explicitly allowlist an internal classifier endpoint for deployments that need one. Revalidate DNS resolution at connection time to reduce rebinding risk. Use the existing outbound HTTP wrapper and its proxy policy.

The administrator test operation sends a small fixed test payload, applies the same timeout and response validation, and returns whether the response was understood, HTTP status, elapsed time, and a sanitized preview capped at 1000 characters. It never returns the configured authorization token.

