# Contract: Outbound classifier HTTP

**Feature**: [../spec.md](../spec.md) | **Research**: D13

This is the contract the Zulip server expects from an organization's classifier service. It is called by a queue worker through `OutgoingSession` (`zerver/lib/outgoing_http.py`) with a 10-second timeout. Redirects are not followed. TLS verification follows the server default.

## Request

`POST <classifier URL>` with `Content-Type: application/json`.

```json
{
  "held_message_id": 123,
  "realm": {"id": 1, "name": "Example Org"},
  "channel": {"id": 5, "name": "cs201-section-4"},
  "topic": "homework",
  "content": "Raw Markdown of the latest version",
  "version": 2,
  "sender": {"id": 42, "role": "member", "account_age_days": 3},
  "attachments": [{"name": "photo.jpg", "size": 1234}]
}
```

Rules (FR-028):
- No attachment contents, only names and sizes.
- `version` lets the server discard stale verdicts (D14).
- The request contains no reviewer data and no session or API key.

## Response

HTTP 200 with a JSON body:

```json
{"verdict": "approve", "reason": "Routine question about course logistics."}
```

- `verdict` is one of `approve`, `reject`, `review`.
- `reason` is a string, shown to reviewers and, for `reject`, to the sender (US7-2).
- Any other `verdict`, a missing field, or a body that is not JSON is treated as an error (edge case, FR-027).

## Errors and retry

| Outcome | Behaviour |
|---|---|
| Timeout after 10 s | Error stored, item stays pending. One retry after 30 s (FR-027). |
| Connection error | Same as timeout |
| HTTP 5xx | Same as timeout |
| HTTP 4xx | Error stored; no retry (FR-027 retries only connection and server errors) |
| Malformed or unexpected verdict | Error stored; no retry |

On a stored error, reviewers see the error text on the item. A test preview (FR-029) returns the HTTP status, elapsed time and the first 2,000 characters of the body.
