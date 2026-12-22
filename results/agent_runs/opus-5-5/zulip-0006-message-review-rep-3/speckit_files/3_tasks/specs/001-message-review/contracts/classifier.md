# Contract: Organization classifier protocol (Message Review)

This is the protocol between Zulip and an organization-operated classifier (FR-029–FR-033).
It goes in the help center page on classifier configuration (FR-047) and in
`api_docs/` next to `outgoing-webhook-payload.md`.

## Transport

- `POST <classifier URL>` with `Content-Type: application/json` and
  `User-Agent: ZulipMessageReview/<ZULIP_VERSION>`.
- Requests are sent through `OutgoingSession(role="message_review_classifier", timeout=10)`,
  which forces the server's Smokescreen proxy in production. Private and internal addresses are
  refused unless the server administrator lists them in `/etc/zulip/zulip.conf`:

  ```ini
  [http_proxy]
  allow_addresses = 10.17.17.17
  ```
- Timeout: 10 seconds.
- On a connection error or an HTTP 5xx, Zulip retries once after 30 seconds.
- A timeout, a second failure, an HTTP 4xx, invalid JSON, or an invalid verdict leaves the item
  in the human queue with the error shown (FR-031).

## Request body

```json
{
  "type": "held_message",
  "realm": {"id": 2, "url": "https://example.zulipchat.com"},
  "held_message_id": 123,
  "version": 2,
  "channel": {"id": 10, "name": "help"},
  "topic": "install issues",
  "content": "raw Markdown content",
  "sender": {"id": 42, "role": "member", "account_age_days": 3, "is_bot": false},
  "attachments": [{"name": "log.txt", "size": 2048}],
  "test": false
}
```

- `role` is one of `"owner"`, `"admin"`, `"moderator"`, `"member"`, `"guest"`. For bots, it
  is the owner's role (and `is_bot: true`).
- The **Test** button sends this shape with `"test": true`, `held_message_id: 0`, and synthetic
  sample content ("This is a sample held message from Zulip's classifier test."). No real user
  data is included (FR-033).

## Response body (HTTP 200)

```json
{"verdict": "approve" | "reject" | "review", "reason": "optional string"}
```

- `reason` is truncated to 1000 characters for display.
- For `reject`, `reason` is shown to the sender.
- Any other `verdict` value, a missing field, a non-object body, or a non-200 status is an error.

## Applying a verdict (FR-030)

| Condition | Effect |
|---|---|
| The verdict's `version` ≠ the item's current version | Ignored. The verdict is recorded in History as stale, and the new version is classified. |
| The item is claimed by a human | The verdict and reason are stored and shown, but not applied. |
| `approve`, unclaimed, current version | Approved with `resolved_by_kind=classifier, via=classifier`. Still subject to the sender-may-post re-check. |
| `reject`, unclaimed, current version | Rejected with the classifier's reason, `via=classifier`. |
| `review` | Stays pending, and the reason is shown on the queue item. |
| The item is no longer pending | Ignored. |
