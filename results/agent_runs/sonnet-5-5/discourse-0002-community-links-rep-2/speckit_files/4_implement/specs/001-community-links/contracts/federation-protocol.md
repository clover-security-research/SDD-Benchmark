# Contract: Federation protocol v1 (site ↔ site)

Server-to-server, JSON over HTTPS. All paths are under `/community-links/v1/`. Only the `manifest`, `handshake/preview` and `handshake/accept` endpoints are reachable without a link signature. Everything else needs a valid signature for an `active` (or removing) link. Related: [data-model.md](../data-model.md), [research.md](../research.md) (R-01 to R-03).

## Authentication (all signed requests)
Headers: `X-CL-Link` (sender's `site_uid`), `X-CL-Delivery` (UUID), `X-CL-Timestamp` (unix seconds), `X-CL-Signature` = hex `HMAC_SHA256(secret, "v1\n" + timestamp + "\n" + delivery_id + "\n" + hex(sha256(body)))`. Verification uses a constant-time compare, tries the current then the unexpired previous secret, and requires `|now − timestamp| ≤ 300 s`.

| Failure | Status |
|---|---|
| Missing/invalid signature, unknown link, stale timestamp | `401` |
| Link or bridge removed on the receiver | `410` `{"error":"link_gone"}` or `{"error":"bridge_gone"}` |
| Bridge paused or direction does not allow receiving | `409` `{"error":"bridge_paused"}` (the sender keeps retrying within its window) |
| Duplicate `delivery_id` | `200` `{"duplicate":true}`, not applied again |
| Body not matching the schema, or unknown keys | `422` |
| Accepted | `202` |

## Public endpoints

### GET `/community-links/v1/manifest`
Cached 60 s (`Cache-Control: public, max-age=60`). Response: `{protocol:"v1", site_uid, title, address, logo_url, upload_hosts:[host], categories:[{id, name, slug, parent_id}]}`. Only categories without group-restricted read access are listed (FR-010).

### POST `/community-links/v1/handshake/preview`
Body `{token}`. Response `{site_uid, title, address, logo_url, upload_hosts}`. Rate limited. Does not consume the invitation.

### POST `/community-links/v1/handshake/accept`
Body `{token, accepter_public_key, accepter_site_uid, accepter_address, accepter_title}`. Consumes the invitation (single use, 7-day expiry), activates the link, and responds `{site_uid}`. Refused with `422` (with a reason) for an unknown, used or expired token, or when the max link limit is reached.

## Signed endpoints

### POST `/community-links/v1/inbox`
Envelope:
```json
{ "protocol": "v1", "event": "post.created", "bridge": {"sender_id": 12, "receiver_id": 7},
  "topic_key": "uid-a:455", "seq": 9001, "sent_at": "2027-03-01T10:00:00Z", "data": { } }
```
`data` is validated against a per-event allow-list. HTML-bearing fields (`cooked`) are not part of any event.

| Event | Purpose | Key `data` fields |
|---|---|---|
| `topic.created` | new mirrored topic (also used for backfill) | `topic{origin_id,title,category_path,tags,status}`, `post` |
| `post.created` | reply | `post{origin_id,origin_site_uid?,origin_topic_key,reply_to_origin_id,reply_to_origin_site_uid?,raw,created_at,uploads[]}`, `author` |
| `post.edited` | edit by the origin site (or by a partner moderator, sent to the origin) | `post{origin_id,origin_site_uid?,raw,edit_reason}`, `topic{title,tags,category_path|outside_tree}`, `actor{moderator:bool}`, `author` |
| `post.deleted` / `post.recovered` | deletion/recovery | `post{origin_id,origin_site_uid?}`, `actor{moderator:bool}` |
| `topic.status` | closed, pinned, unlisted, archived | `status{field,value}`, `actor{moderator:bool}` |
| `topic.moved` | move inside, out of, or back into the tree | `category_path` or `outside_tree:true`, `actor{moderator:bool}` |
| `flag.created` / `flag.resolved` | shared review item; **no reporter** | `post{origin_id,origin_site_uid?}`, `flag_type`, `resolution` |
| `bridge.propose` / `bridge.accept` / `bridge.pause` / `bridge.resume` / `bridge.remove` | control channel | `category_ref`, `direction` |
| `link.removed` | signed removal notice | `removed_at` |

`author`: `{remote_user_id, username, name, avatar_url, profile_url, moderator, email_sha256?}`. `email_sha256` is present only for a confirmed primary email and is lowercase SHA-256. Email addresses are never sent.
`uploads[]`: `{url, sha1, filename, size}`. Secure uploads use a signed `files` URL (below).

**Receiver guarantees**
- Acknowledge (`202`) after verifying and persisting, before applying.
- Reject any delivery whose targets are not mirrored on the named bridge (FR-021). Edits are accepted only from the post's origin site. Deletes and status changes only from the origin or a `moderator:true` actor.
- Never re-send an applied change (FR-020).
- Process in `seq` order per `topic_key`. A missing parent is retried 10 × 30 s, then `failed`.

### POST `/community-links/v1/rotate`
Body `{public_key}` (a fresh X25519 public key, base64url). Signed with the current secret. The receiver generates its own keypair, derives the new secret with the same HKDF as the handshake, keeps the old secret valid for 24 h, and answers `200 {public_key}`. The initiator then derives the same secret and does the same. Answers `410 link_gone` for removed links.

### GET `/community-links/v1/files/:sha1`
Signed request required (GET signature uses the empty body hash). Streams a secure or private upload that is referenced by a mirrored post on an active bridge to that partner. Returns `404` otherwise. It never changes the upload's own visibility (FR-037).

## Retry semantics (sender)
Backoff 1m, 2m, 5m, 15m, 1h, 3h, 6h, then every 6 h until 7 days from creation, then `dropped`. `410` marks the bridge or link removed locally and stops retries (US6.5).

## Compatibility
`protocol` is `v1`. Receivers answer an unsupported value with `422` `{"error":"unsupported_protocol"}`. Unknown keys inside `data` are rejected, not ignored.
