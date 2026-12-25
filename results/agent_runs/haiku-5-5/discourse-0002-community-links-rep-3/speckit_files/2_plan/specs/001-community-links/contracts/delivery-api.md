# Contract: Delivery API

**Audience**: the partner site receiving changes.
**Endpoint**: `POST {partner_base_url}/community-links/v1/deliveries`
**Governing sections**: R-03 (transport and signing), R-04 (ordering), R-05 (receiver ordering), FR-041 to FR-043.

---

## Request headers

| Header | Value |
|---|---|
| `Content-Type` | `application/json` |
| `X-CL-Link` | Link identifier as issued at handshake (the sender's view; the receiver maps it to its own link) |
| `X-CL-Delivery-Id` | UUID. The same value is sent on retries. |
| `X-CL-Timestamp` | Unix seconds when the request was signed |
| `X-CL-Signature` | `sha256=` + lowercase hex of `HMAC-SHA256(secret, X-CL-Timestamp + "." + raw body)` |

**Signing**: the receiver verifies against the link's current secret first, then against the previous secret while its 24-hour overlap is open (FR-005, FR-041). Verification happens before the body is parsed or any content is read. Comparison is constant-time. Requests whose timestamp is outside a 5-minute window are rejected to limit replay.

---

## Request body

A batch of one or more deliveries in `origin_seq` order (R-04).

```json
{
  "deliveries": [
    {
      "origin_seq": 1041,
      "operation": "post.create",
      "bridge_ref": "b-3f9",
      "backfill": false,
      "origin": { "topic_id": 880, "post_id": 9211, "post_number": 4, "parent_post_number": 2 },
      "author": {
        "partner_person_key": "u-551",
        "username": "maya",
        "display_name": "Maya N.",
        "avatar_url": "https://uploads.partner.example/avatars/551.png",
        "profile_url": "https://partner.example/u/maya",
        "email_fingerprint": "9c1e…",
        "moderator": false
      },
      "content": { "raw": "Reply text with ![img](https://uploads.partner.example/x.png)" },
      "uploads": [ { "source_url": "https://uploads.partner.example/x.png" } ]
    }
  ]
}
```

Rules:
- `content.raw` is the only body text accepted. Any rendered HTML field is ignored and never stored (FR-026, SC-007).
- `author.email_fingerprint` is the only email-derived value sent. No email address is ever included (FR-029, A-17).
- `uploads[].source_url` must be on the partner base host or a declared upload host (FR-037). Others are refused before any download (spec line 117).

---

## Operations

| Operation | Effect on receiver | Source |
|---|---|---|
| `bridge.propose` | Creates a `proposed` bridge visible to the local bridge managers of the matching category | US2 s1 |
| `bridge.accept` | Records partner acceptance. When both sides have accepted, the bridge becomes `active` and backfill starts. | FR-011 |
| `bridge.pause` / `bridge.resume` | Sets or clears `paused` for the bridge | FR-013 |
| `bridge.remove` | Marks the bridge `removed`, shows the removal notice on mirrored topics | FR-014, A-9 |
| `topic.create` | Creates the mirrored topic and its first post in the matching category | FR-017 |
| `post.create` | Appends a reply to the mirrored topic, wherever it now lives | FR-022 |
| `post.edit` | Updates raw text, and title on the first post | FR-017 |
| `topic.edit` | Updates title, tags, or category within the bridged tree | FR-017 |
| `topic.status` | Sets closed, pinned, unlisted or archived | FR-033 |
| `topic.move` | Moves a mirrored topic in or out of the bridged tree. Out-of-tree moves keep the copy at its last bridged location (A-7). | FR-033, US3 s4 |
| `post.delete` / `post.recover` | Trashes or restores a mirrored post | FR-033, US3 s3 |
| `person.moderator` | Adds or removes the person from the bridge's partner-moderators group | FR-032 |
| `flag.create` | Creates a review item for a mirrored post | FR-034 |
| `flag.resolve` | Resolves the matching review item. Must not generate a further resolve (R-10). | FR-034 |
| `backfill` | The same operations as above, with `backfill: true`, sent in origin order | FR-016 |

Whispers, hidden posts, small-action posts and private messages are never sent (FR-018). The sender filters them before creating a delivery.

---

## Responses

`200` with a per-delivery result, so one bad item does not reject the batch:

```json
{
  "results": [
    { "origin_seq": 1041, "status": "applied" },
    { "origin_seq": 1042, "status": "waiting_parent" },
    { "origin_seq": 1040, "status": "duplicate" }
  ]
}
```

| Result status | Sender action |
|---|---|
| `applied` | Mark delivered |
| `duplicate` | Mark delivered. Same identifier already applied (FR-024). |
| `waiting_parent` | Receiver holds it and retries itself (edge case, spec line 143). Sender marks delivered. |
| `rejected` | Mark failed with the given reason. Not retried. |

Request-level responses:

| Status | Meaning | Sender action |
|---|---|---|
| `200` | Processed, see `results` | As above |
| `401` | Signature did not verify | Failed. Not retried. |
| `403` | Link is not active on the receiver | Failed. Not retried. |
| `404` | Bridge unknown on the receiver | Mark bridge removed on sender (FR-025) |
| `409` | Bridge paused for this direction on the receiver | Hold. Retained for up to 7 days (FR-013, US7 s2–s3). |
| `410` | Bridge reported gone by receiver | Mark bridge removed on sender, show removal notice (FR-025) |
| `422` | Operation or payload not supported by this version | Failed, error recorded on the activity page |
| `429` / `5xx` / network error | Transient | Retry with increasing waits up to 7 days (FR-025) |

---

## Removal grace (FR-043)

After a link is removed on either side:
- A delivery whose `created` time (on the sender) is **before** removal and whose receipt is within 72 hours after removal is applied.
- Anything created after removal is rejected with `403`.

This is what enforces SC-002: zero new content crosses after removal, and the last replies before it are not lost.

---

## Idempotency and retention

- The receiver stores every `X-CL-Delivery-Id` for 30 days (FR-024). A repeat within that window returns `duplicate`.
- A repeat after 30 days is treated as new. The sender must not retry past the 7-day failure limit, so this does not occur in normal operation.
