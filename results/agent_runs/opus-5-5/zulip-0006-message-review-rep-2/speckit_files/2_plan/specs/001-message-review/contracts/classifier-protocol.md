# Contract: Classifier HTTP protocol (Message Review)

**Feature**: `001-message-review` | **Implemented in**: `zerver/lib/message_review_classifier.py` and `zerver/worker/message_review_classifier.py` | **Documented for operators in**: help center `message-review.mdx` (classifier section) and the API documentation page `api_docs/message-review-classifier.md`

## Transport

- `POST {classifier_url}`, `Content-Type: application/json`, `User-Agent: ZulipMessageReview/{ZULIP_VERSION}`,
  `X-Zulip-Message-Review-Version: 1`.
- Sent through `OutgoingSession(role="message_review_classifier", timeout=10)`. In production, this means
  the Smokescreen outgoing proxy, which refuses private/internal addresses unless the server administrator
  allows them with `[http_proxy] allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf` (FR-032).
- The `Authorization` header is reserved for a future shared-secret feature (research R-11).

## Request body

```json
{
  "protocol_version": 1,
  "realm": {"url": "https://example.zulipchat.com"},
  "held_message": {
    "id": 17,
    "version": 2,
    "channel": {"id": 9, "name": "help"},
    "topic": "installing on Windows",
    "content": "raw Markdown",
    "sender": {"id": 31, "role": "member", "account_age_days": 2},
    "attachments": [{"name": "screenshot.png", "size": 48213}]
  }
}
```

`role` ∈ `owner|administrator|moderator|member|guest`. Admins and moderators are never held, so in
practice it is `member` or `guest`. For bot senders it is the owner's role. Only the fields above are
sent (FR-029).

## Response

`2xx` with a JSON body:

```json
{"verdict": "approve" | "reject" | "review", "reason": "optional string"}
```

`reason` is truncated to 1,000 characters and shown to reviewers and, for a `reject`, to the sender as the
rejection reason. Unknown extra keys are ignored.

## Outcome mapping (FR-030, FR-031)

| Outcome | Retry? | Result on the item |
|---|---|---|
| Valid verdict for the current version, `approve` | n/a | Approved, `via=classifier` (delivered; permission re-check applies). |
| Valid verdict for the current version, `reject` | n/a | Rejected, `via=classifier`, sender notified. |
| Valid verdict, `review` | n/a | Stays pending; verdict + reason shown. |
| Valid verdict for a superseded version | n/a | Not applied; `classified` history entry with `stale: true`. |
| Connection error, or HTTP 5xx | Once, ~30 s later | After the retry fails: stays pending, `classifier_error` shown. |
| Timeout (> 10 s), HTTP 4xx, non-JSON / invalid verdict | No | Stays pending, `classifier_error` shown. |
| Proxy refusal (address not allowed) | No | Stays pending, error "Address not allowed by this server's outgoing request policy" (FR-032, US7-7). |

A classifier verdict on the current version applies even if a reviewer holds a claim (edge case).

## Sample test payload

`POST /realm/message_review_classifier/test` sends this fixed body. It contains no real user content
(FR-033):

```json
{
  "protocol_version": 1,
  "test": true,
  "realm": {"url": "<realm url>"},
  "held_message": {
    "id": 0, "version": 1,
    "channel": {"id": 0, "name": "sample channel"},
    "topic": "sample topic",
    "content": "This is a sample message sent by Zulip to test your classifier.",
    "sender": {"id": 0, "role": "member", "account_age_days": 1},
    "attachments": []
  }
}
```
