# Contract: Partner Protocol v1 (site to site)

Base path: `/community-links/v1`. JSON over HTTPS. Plain HTTP is allowed only to admin-approved private hosts. The protocol version is announced in `describe`, and incompatible versions are refused at link time.

## Authentication (all except `describe` and `handshake`)

Headers:

- `X-CL-Link`: the receiver's link uuid.
- `X-CL-Timestamp`: unix seconds, accepted within ±5 minutes.
- `X-CL-Delivery`: delivery uuid.
- `X-CL-Signature`: hex `HMAC-SHA256(secret, METHOD "\n" PATH "\n" TIMESTAMP "\n" DELIVERY "\n" hex(SHA256(body)))`.

The signature is compared in constant time against the current secret, then the previous secret while its 24 h window is open. Pre-checks run in this order, and any failure ends the request:

1. Feature enabled.
2. Link `active`.
3. Bridge `active` and direction allows the inbound change.
4. Delivery id not seen in the last 30 days.

## Endpoints

| Method and path | Auth | Success | Errors |
|---|---|---|---|
| `GET /describe` | none | 200 `{protocol_version, title, url, logo_url, upload_hosts[], categories[{uuid,name,parent_uuid}]}`. Only categories visible to everyone. | 404 if feature disabled |
| `POST /handshake` | invite token | 200 `{nonce, link_uuid, title, url}` | 410 expired or used, 422 malformed, 409 limit reached |
| `POST /bridges` | signed | 201 propose, `{bridge_uuid}` | 404 unknown category, 422 |
| `POST /bridges/:uuid/accept`, `/pause`, `/resume` | signed | 204 | 410 `bridge_gone` |
| `DELETE /bridges/:uuid` | signed | 204 | |
| `POST /deliveries` | signed | 202 accepted, queued for apply (also 202 for duplicate) | 401 bad signature, 403 link or bridge not active or direction, 410 `bridge_gone`, 429 per-link rate cap (retryable), 413 too large |
| `POST /links/removed` | signed | 204. Link is marked removed. | |
| `POST /links/rotate` `{secret}` | signed (current secret) | 204. The new secret becomes current and the old one stays valid for 24 h. | 422 malformed |

## Delivery body

```json
{
  "event": "post_created",
  "topic_uuid": "…", "post_uuid": "…", "sequence": 7,
  "occurred_at": "2026-12-24T12:00:00Z",
  "bridge_uuid": "…",
  "author": {"uuid": "…", "username": "maya", "name": "Maya", "avatar_url": "…", "profile_url": "…",
             "email_match": "<per-link hmac>", "email_verified": true, "is_moderator": false},
  "data": {"raw": "source text", "reply_to_post_uuid": "…", "title": "…", "category_uuid": "…", "tags": []}
}
```

Rules:

- Only `raw` source text is carried. Cooked HTML is never sent or accepted.
- Whispers, hidden posts, small actions and PMs are never sent.
- No email address and no flagger identity appears anywhere.
- Body size is bounded by the maximum post size plus overhead.

## Behaviors

- **Ordering**: applied by `sequence` per topic. A gap is retried. A duplicate is a no-op.
- **Missing parent**: the receiver retries up to 10 times, 30 s apart, then marks the delivery `failed`.
- **Rate cap**: over the cap the receiver answers 429, which the sender treats as retryable.
- **Removal**: after unlink, every delivery gets 410 `link_removed`, whenever the sender queued it.
