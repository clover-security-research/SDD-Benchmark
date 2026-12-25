# Contract: Site-to-site link API

**Feature**: 001-community-links | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This is the interface one Discourse site exposes to a linked partner. It is derived from the spec (FR-001–FR-040) and from the design in [../research.md](../research.md). The authoritative wire format is PRD §7, which is **not in this repository**. Fields marked **RECONCILE** must be checked against PRD §7 before the inbound endpoints are implemented.

## General rules

- Transport: HTTPS only, except plain HTTP for media hosts the partner announced (FR-033). Base address is the partner's `partner_base_url`.
- Bodies: `application/json`, UTF-8. Raw body is signed exactly as sent.
- Authentication: every site-to-site request carries signature headers (below). There is no session, no CSRF token and no cookie. Inbound controllers skip session and CSRF filters and rely solely on signature verification, as webhook-style controllers do.
- Signature: `HMAC-SHA256(key, timestamp + "." + nonce + "." + raw_body)`, hex-encoded. The key is the current link secret. The receiver also accepts the previous secret for 24 h after rotation (FR-005). Timestamps outside a ±5 minute skew are rejected.
- Dedupe: each item carries `delivery_id` (UUID v4). A repeated `delivery_id` for the same link is answered `200` with `{"status": "duplicate"}` and not applied (FR-021).
- Errors: `401` bad or missing signature; `403` link not active or item type refused; `404` unknown link or bridge; `409` item parked is not an error (returns `202`), so the sender does not retry parked items; `410` link or bridge removed (`gone`, FR-022); `413` body over the size limit; `422` invalid payload; `429` rate limited (sender retries per D3).
- Success: `200` with `{"status": "applied" | "queued" | "duplicate"}`. `202` when the receiver parked the item.

### Signature headers (RECONCILE with PRD §7)

| Header | Value |
|---|---|
| `X-CL-Link` | Sender's `partner_site_id` as the receiver knows it, plus the link handle |
| `X-CL-Timestamp` | Unix seconds |
| `X-CL-Nonce` | Random 16 bytes, hex |
| `X-CL-Signature` | HMAC as above |

## Endpoints

### Link handshake

| Method and path | Auth | Purpose | Spec |
|---|---|---|---|
| `GET /community-links/manifest` | Public, rate-limited | Returns this site's manifest: `partner_site_id`, `title`, `logo_url`, `base_url`, `upload_hosts` (each with `allow_http`), `protocol_version`, `generated_at` | FR-037, US1 |
| `POST /community-links/invitations/accept` | Code only (no signature yet) | Receiver submits the one-time code; returns the inviter's manifest for the confirmation screen. Does not store anything until confirmed locally | FR-002, FR-003 |
| `POST /community-links/links/confirm` | Signed with the proposed secret | Final handshake. Sender provides its manifest and a fresh secret; receiver confirms. Link becomes `active` on both sides | FR-003, US1 |
| `POST /community-links/links/rotate` | Signed (current secret) | Sender announces a new secret. Receiver stores it as current and keeps the old one as previous for 24 h | FR-005 |
| `POST /community-links/links/remove` | Signed | Removal notice. Receiver stops outbound for all bridges of the link and shows the notice. Inbound items queued before `sent_at` are accepted for 72 h (FR-039, FR-040) | FR-038–FR-040 |

Invitation shape (the code is shown once, FR-002):

```json
{ "invitation_code": "string, 32+ chars", "expires_at": "ISO-8601, 7 days after creation" }
```

### Bridge management

| Method and path | Auth | Purpose | Spec |
|---|---|---|---|
| `POST /community-links/bridges/propose` | Signed | Proposal from a bridge manager: `partner_category_ref` (sender's category), `direction` from the receiver's perspective, `proposal_id` | FR-007, FR-009 |
| `POST /community-links/bridges/accept` | Signed | Receiver's bridge manager accepted; bridge becomes `active` on both sides; backfill queued | FR-009, FR-013 |
| `POST /community-links/bridges/pause` / `resume` | Signed | Pause or resume; resume releases held items in order | FR-011 |
| `POST /community-links/bridges/remove` | Signed | Removal; partner replies `410` to later items for that bridge | FR-011, FR-022 |

### Mirroring items

All items are `POST /community-links/items` with a common envelope. One endpoint, typed by `item_type`, keeps the signature and dedupe logic in one place.

```json
{
  "delivery_id": "uuid",
  "item_type": "topic_create | post_create | post_edit | topic_status | topic_move | post_delete | post_recover | flag | reviewable_resolved | moderator_status | upload | backfill_topic | category_created",
  "bridge_ref": "string, sender's bridge identifier",
  "sequence": 12,
  "sent_at": "ISO-8601",
  "author": {
    "partner_user_ref": "string",
    "username": "string",
    "display_name": "string",
    "avatar_url": "https url on an announced host, or null",
    "profile_url": "https url on the partner base address",
    "moderator": true
  },
  "topic": { "origin_topic_ref": "string", "title": "string", "category_ref": "string", "tags": ["string"] },
  "post": { "origin_post_ref": "string", "post_number": 1, "raw": "markdown source, never HTML", "edited_at": "ISO-8601 or null", "uploads": [ { "origin_ref": "string", "url": "https url", "filename": "string", "bytes": 0 } ] },
  "status": { "closed": false, "pinned": false, "unlisted": false, "archived": false }
}
```

Rules:

- `raw` is the only content field trusted. Any `cooked` or rendered HTML from the partner is ignored and never stored for display (FR-019).
- `topic.origin_topic_ref` and `post.origin_post_ref` are always the **origin site's** identifiers (PRD §7, spec Assumptions).
- Items whose `item_type` is `topic_move` must include the destination category ref; if the destination is outside the bridged tree the receiver treats it as a removal from the bridge for that topic (FR-018).
- `moderator` drives moderation-group membership on the receiver (FR-029). `false` removes the author from the group on the next item (spec Edge Cases).
- `flag` and `reviewable_resolved` reference `post.origin_post_ref`; resolution on one side resolves the twin (FR-031).
- Never included: whispers, hidden posts, small-action posts, PMs (FR-015). Sender filters before enqueue.

### Upload fetching

The receiver fetches `post.uploads[].url` only if the host is in the partner's announced `upload_hosts` (FR-033) and the URL's base matches the partner base address or an announced host. Redirects ≤ 3, each re-checked; size cap from receiver settings; 30 s read timeout (FR-034). Failure keeps the original link and records `last_error` (FR-035).

## Response to unreachable sender requests (sender side)

- `2xx` → `sent`, update `last_delivered_out_at`.
- `202` → `sent` (parked on receiver).
- `410` → mark bridge `removed` locally; stop sending for it (FR-022).
- `401`/`403` → `failed` immediately with `last_error`; no retry.
- Network error, `429`, `5xx` → retry per backoff (research D3) until 7 days, then `failed`.

## Fields to reconcile with PRD §7 before beta

1. Header names and canonical signing string (RECONCILE).
2. Exact fingerprint input and key derivation (`fingerprint_key` in research D8). Spec fixes the input as the lowercased primary email, but the key is a design choice here (RECONCILE).
3. Manifest field names and `protocol_version` semantics (RECONCILE).
4. `bridge_ref` and `partner_category_ref` formats (RECONCILE).
5. Whether `flag` items carry the flagger's identity or only a count (RECONCILE).
6. `author.email_fingerprint` (keyed digest for matching, research D8) and `topic.in_bridged_tree` (boolean, moves out and back in) are added to the item envelope (RECONCILE).
