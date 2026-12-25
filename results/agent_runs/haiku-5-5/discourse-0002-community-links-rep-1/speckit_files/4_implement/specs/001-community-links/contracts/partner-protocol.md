# Contract: Partner Protocol (server to server)

**Feature**: `001-community-links` | **Protocol version**: `1` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md)

This is the interface one Discourse site with the plugin exposes to another. It is the only way content and moderation cross between sites. Both sites implement the same contract.

Base path on each site: `{base}/community-links/v1` (`{base}` is the site's base address).

## Common rules

- **Transport**: HTTPS only in production. Each request is sent by the caller through `FinalDestination::HTTP`; the receiver accepts only `application/json` bodies up to 5 MB, except file transfer.
- **Headers on every partner request**:
  - `X-Community-Links-Protocol: 1`
  - `X-Community-Links-Link: <link identifier>` (the link's public handle issued at handshake; not the secret)
  - `X-Community-Links-Timestamp: <unix seconds>`
  - `X-Community-Links-Delivery: <uuid>` (for deliveries; a fresh uuid per request)
  - `X-Community-Links-Signature: v1=<hex HMAC-SHA256>`
- **Signature**: `HMAC-SHA256(secret, timestamp + "." + delivery_uuid + "." + raw_body)`. For requests with no body, `raw_body` is the empty string. Compared in constant time. Accepted with the current secret, or with the previous secret until 24 hours after rotation (FR-005).
- **Clock skew**: timestamps more than 5 minutes from the receiver's clock are refused with `401`.
- **Errors**: JSON `{ "error": "<code>", "message": "<safe text>" }`. Messages never contain secrets, fingerprints or email addresses.

| Status | When |
|--------|------|
| `200` | Accepted, or duplicate of an accepted delivery (FR-040). Body includes `"status": "applied" \| "duplicate" \| "held"`. |
| `202` | Accepted for later application (held, waiting for parent or sequence). |
| `400` | Malformed body or unsupported protocol version. |
| `401` | Signature failure, stale timestamp, or unknown signature key. |
| `403` | Link is pending, removed, or inactive, or bridge is removed or unknown, or delivery was queued after removal (FR-047). |
| `404` | Unknown link handle or unknown bridge identifier. |
| `409` | Delivery identifier reused with a different body. |
| `413` | Body too large. |
| `429` | Rate limited for this link. Receiver sends `Retry-After`. |
| `5xx` | Transient failure. Sender retries (FR-043). |

---

## 1. Handshake

### 1.1 `GET /handshake/preview`

Shown to the accepting administrator before confirmation (User Story 1, scenario 2). Does **not** consume the invite.

**Auth**: invite token only (no signature, because no secret exists yet).

**Request query**: `token=<invite token>`

**Response `200`**:
```json
{
  "protocol_versions": [1],
  "title": "Partner community title",
  "base_address": "https://partner.example",
  "logo_url": "https://partner.example/uploads/...",
  "file_hosts": ["uploads.partner.example"],
  "expires_at": "2027-01-01T00:00:00Z"
}
```

**Errors**: `403` with `error: "invite_used"` or `error: "invite_expired"`, or `404` when the token is unknown.

### 1.2 `POST /handshake/accept`

Consumes the invite and creates the shared secret. Called only after the accepting administrator confirms.

**Auth**: invite token in the body.

**Request**:
```json
{
  "token": "<invite token>",
  "accepting_base_address": "https://this-site.example",
  "accepting_title": "This site title",
  "accepting_protocol_versions": [1]
}
```

**Response `200`** (the one and only time the secret is returned):
```json
{
  "link": "<link handle>",
  "secret": "<base64url, 256-bit>",
  "title": "Partner community title",
  "base_address": "https://partner.example",
  "file_hosts": ["uploads.partner.example"],
  "protocol_versions": [1]
}
```

**Rules**:
- Consumption is atomic. A second accept with the same token returns `403 invite_used` and creates nothing (User Story 1, scenario 4).
- The inviter sets its link to `active` only after the response is sent; the acceptor sets its link `active` after it stores the secret.
- If the acceptor never stores the secret, the inviter's link stays `active` but unused until an administrator removes it. This is documented in quickstart.md.

**Errors**: `403 invite_used`, `403 invite_expired`, `404 unknown_token`, `403 link_limit_reached` (FR-003).

---

## 2. Profile and categories

### 2.1 `GET /profile`

Signed (body empty).

**Response `200`**:
```json
{
  "title": "Partner community title",
  "base_address": "https://partner.example",
  "logo_url": "https://partner.example/uploads/...",
  "file_hosts": ["uploads.partner.example"],
  "protocol_versions": [1],
  "profile_version": 7
}
```

Read daily (FR-054). A changed `file_hosts` is applied on the next post with a file from the new host, without re-linking (User Story 6, scenario 5).

### 2.2 `GET /categories`

Signed. Lists **publicly visible** categories only (FR-009). Private category names are never included.

**Response `200`**:
```json
{
  "categories": [
    { "key": "cat-123", "name": "Support", "parent_key": null, "bridgeable": true },
    { "key": "cat-456", "name": "Support › Billing", "parent_key": "cat-123", "bridgeable": true }
  ]
}
```

`bridgeable` is `false` when the category already belongs to another bridge on that site, so the partner can show it as unavailable.

---

## 3. Bridges

### 3.1 `POST /bridges` (propose)

Signed. Sent by the proposing side. The partner stores the bridge as `proposed` and tells its own bridge managers.

**Request**:
```json
{
  "bridge": "<proposing bridge identifier>",
  "proposer_side": "local",
  "proposer_category_key": "cat-123",
  "partner_category_key": "cat-456",
  "direction": "two_way"
}
```

`direction` is `two_way`, `receive_only` or `send_only`, as seen from the **proposer**. The receiver inverts `receive_only` and `send_only` when it stores its own side (`receive_only` on A is `send_only` on B), so the two ends always agree.

**Response `201`**: `{ "bridge": "<partner bridge identifier>", "status": "proposed" }`

**Errors**: `403` when the proposer side is not a bridge manager on the partner (the partner checks the partner-side category exists and is publicly visible; FR-009). `409` when the partner category already belongs to another bridge.

### 3.2 `POST /bridges/{bridge}/accept`

Signed. Sent by the accepting side after its bridge manager accepts. Both sides then move to `active`, and the initial backfill starts (FR-008, FR-012).

**Response `200`**: `{ "bridge": "<bridge identifier>", "status": "active", "backfill_count": 30 }`

### 3.3 `POST /bridges/{bridge}/status`

Signed. Used for `paused`, `resumed` and `removed` (FR-013, FR-015).

**Request**: `{ "status": "paused" | "active" | "removed", "changed_at": "<ISO 8601>" }`

**Rules**:
- `paused`: receiver marks its side paused. Nothing is applied while paused.
- `active` after pause: queued deliveries are sent in order (FR-014).
- `removed`: receiver marks its side removed and stops applying changes from that moment (FR-015).

**Response `200`**: `{ "status": "<receiver status>" }`

If the receiver no longer has the bridge, it responds `404 bridge_unknown`. The sender then marks the bridge `removed` locally and stops its outbound changes (FR-043).

---

## 4. Content deliveries

### 4.1 `POST /deliveries`

Signed. Every topic, post, status, move, moderation and review change is one delivery. Bodies carry **raw Markdown**, never cooked HTML (FR-022).

**Common envelope**:
```json
{
  "event": "post_created",
  "bridge": "<bridge identifier>",
  "queued_at": "2027-02-08T10:00:00Z",
  "origin": { "site": "https://partner.example", "topic_id": "t-789", "topic_seq": 42 },
  "data": { }
}
```

`topic_seq` is the origin sequence for the topic (R-08). The receiver applies a topic's deliveries in `topic_seq` order, holding gaps.

**Event `data` shapes**:

| Event | `data` |
|-------|--------|
| `topic_created` | `{ "title": "...", "raw": "...", "category_key": "cat-123", "tags": ["a"], "status": { "closed": false, "pinned": false, "unlisted": false, "archived": false }, "post": { "origin_post_id": "p-1", "author": <author>, "created_at": "...", "attachments": [<file>] } }` |
| `post_created` | `{ "topic": "t-789", "post": { "origin_post_id": "p-2", "origin_parent_post_id": "p-1", "author": <author>, "raw": "...", "created_at": "...", "attachments": [<file>] } }` |
| `post_edited` | `{ "origin_post_id": "p-1", "title": "...", "raw": "...", "tags": ["a"], "category_key": "cat-123", "edited_at": "...", "attachments": [<file>] }` (title, tags and category are present only when changed) |
| `topic_status_changed` | `{ "closed": true, "pinned": false, "unlisted": false, "archived": false }` (only changed fields present) |
| `post_deleted` | `{ "origin_post_id": "p-2", "deleted_at": "..." }` |
| `post_recovered` | `{ "origin_post_id": "p-2" }` |
| `topic_moved` | `{ "category_key": "cat-456" }` (within the bridged tree only, FR-017; moves out are sent as `topic_moved` with `category_key: null` and `left_bridge: true`, and the receiver keeps the conversation, User Story 3 scenario 7) |
| `moderation_action` | `{ "action": "close" \| "pin" \| "unlist" \| "delete" \| "recover" \| "move", "origin_post_id": "p-2" \| null, "moderator": <author> }` |
| `flag_created` | `{ "origin_post_id": "p-2", "remote_reviewable_key": "r-55", "flag_type": "spam", "reason": "...", "flagger": <author> \| null }` |
| `review_resolved` | `{ "remote_reviewable_key": "r-55", "action": "approve" \| "reject" \| "ignore" \| "delete" }` |
| `author_moderator_changed` | `{ "author": <author>, "is_moderator": true }` (FR-030) |
| `backfill_topic` | Same as `topic_created` with the full post list under `data.posts` (up to all posts in the topic, in order) |

**`<author>` shape**:
```json
{
  "partner_user_key": "u-42",
  "username": "maya",
  "display_name": "Maya Chen",
  "avatar_url": "https://partner.example/user_avatar/...",
  "profile_url": "https://partner.example/u/maya",
  "primary_email_fingerprint": "<64 hex chars>",
  "is_moderator": false
}
```

**Privacy rules**:
- `primary_email_fingerprint` is the lowercase hex SHA-256 of the lowercased primary email (FR-027). No plain email is ever sent (FR-027).
- Never sent: whispers, hidden posts, small-action posts (FR-018), private messages, chat, likes, reactions, poll votes, solved status (v2).

**File object** (in `attachments`):
```json
{ "url": "https://uploads.partner.example/original/...", "filename": "photo.png", "bytes": 123456, "sha256": "<hex>" }
```

The receiver fetches a file only if its host matches the partner base host or an announced file host (FR-035).

**Response**:

| Status | Body |
|--------|------|
| `200` | `{ "status": "applied" }` or `{ "status": "duplicate" }` or `{ "status": "held" }` |
| `202` | `{ "status": "held", "retry_in_seconds": 30 }` (FR-042) |
| `422` | `{ "status": "failed", "reason": "parent_not_found" }` after 10 held attempts |

Retries from the sender are driven by `X-Community-Links-Delivery`. The receiver keeps a delivery seen within 30 days and returns `duplicate` (FR-040).

**Media failures** do not change the response. The post is applied, and a per-file failure is returned in `"media": [{ "url": "...", "status": "failed", "reason": "too_large" | "fetch_failed" | "host_not_allowed" }]` (FR-036).

---

## 5. Notices

### 5.1 `POST /link/removal`

Signed. Sent by the removing site (FR-045).

**Request**: `{ "removed_at": "2027-03-01T12:00:00Z" }`

**Response `200`**: `{ "status": "removed" }`

On receipt, the receiver marks the link `removed`, marks its bridges `removed`, shows the removal notice on affected topics (User Story 7, scenario 5), and keeps accepting inbound deliveries queued before `removed_at` for 72 hours (FR-047).

### 5.2 `POST /link/rotation`

Signed with the **current** secret, the one the receiver holds before the rotation (FR-005). The body carries the new secret, so it is the only message that moves a secret between sites. Sent by the rotating site when an administrator rotates the secret (admin-api `rotate-secret`). It is sent synchronously and never queued, so the secret is not stored in a `Delivery` body.

**Request**: `{ "secret": "<base64url, 256-bit>" }`

**Response `200`**: `{ "status": "rotated" }`

**Rules**:
- The receiver stores the new secret as current (encrypted at rest) and moves its previous current secret to the previous slot. The previous secret stays valid until 24 hours after the receiver's rotation time (FR-005).
- A notice that repeats the secret already stored as current changes nothing and returns `200`, so a retry after a lost response is safe.
- The sender stores its new secret only after it receives `200`. Any other outcome leaves the link on its current secret, so a failed rotation never breaks the link.
- Refused with the common errors (`400`, `401`, `403` for a link that is not active, `404`, `429`). A removed link is refused because the removal notice is the only message it accepts (FR-045).
- The secret is never returned, logged or included in an error message.

---

## 6. File transfer

Files are downloaded by the **receiver** from the URL in the delivery. The sender does not push files, except when a file that the receiver copied from a mirrored post is mirrored back out (FR-037), in which case the sender includes it in the delivery as a `data.attachments[].inline_base64` field only when the partner did not already have it (size limit applies).

The download request is a plain `GET` through `FinalDestination::HTTP`, not signed. Downloads time out after 30 seconds and follow at most 3 redirects, with every hop checked against the per-link allowance (R-02, R-13).

---

## Compatibility

- Protocol `1` is the only version in this contract. A receiver that does not support the sent version refuses with `400 unsupported_protocol` (R-19).
- Unknown `event` values are refused with `400 unknown_event` and not applied. Unknown extra fields are ignored, so either side may add optional fields in a later minor revision.
