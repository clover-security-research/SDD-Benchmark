# Contract: Partner protocol (site ↔ site)

Base path `/community-links/partner/`. JSON only (`Content-Type: application/json`). Max request body 1 MB (rejected with 413 before parsing). All endpoints except `manifest` and `categories` require a signature.

## Signature
Headers:
- `X-CL-Link`: receiver-side link id (sender learns it at handshake)
- `X-CL-Timestamp`: unix seconds; rejected beyond ±10 minutes
- `X-CL-Delivery-Id`: UUID, unique per message (duplicate key, 30 days)
- `X-CL-Signature`: hex `HMAC-SHA256(secret, "<timestamp>.<delivery-id>.<raw body>")`

Receiver: look up link (must be `active`, except `handshake`); try current secret, then previous secret while `previous_secret_expires_at` is in the future; constant-time compare. Any failure → `401` with an empty body. Removed/unknown/pending link → `403` (same shape). Feature disabled → `404`.

## Public endpoints (unsigned, GET)
- `GET manifest` → `{ "version": 1, "site_id", "title", "base_url", "logo_url", "upload_hosts": [], "categories_url", "protocol_versions": [1] }`
- `GET categories` → `{ "categories": [ { "id", "name", "slug", "parent_id" } ] }` — only categories visible to everyone (FR-007, FR-032).

## Signed endpoints (POST)
| Endpoint | Purpose | Body (summary) | Responses |
|----------|---------|----------------|-----------|
| `handshake` | Complete invitation (unsigned except the one-time token in the body) | `{ token, manifest_url, display_name, link_id }` | 200 `{ link_id, secret, fingerprint_salt }` once; 410 expired/used; 409 cap/duplicate/self link |
| `rotate` | New secret acknowledged | `{ new_secret_hint }` (secret itself delivered inside the old-signed response) | 200 |
| `unlink` | Link removed | `{ removed_at }` | 200 (idempotent) |
| `bridges` | Propose / accept / pause / resume / remove | `{ action, bridge_id, partner_bridge_id, category_id, direction }` | 200; 410 `gone` (bridge unknown → sender marks removed locally) |
| `deliveries` | One mirrored event | see below | 202 accepted; 200 duplicate; 409 retry later (parent missing); 410 gone; 422 refused (malformed/oversize/not allowed) |

### Delivery body
```json
{
  "event": "topic.created | post.created | post.edited | post.deleted | post.recovered | topic.status | topic.moved | topic.edited | flag.created | flag.resolved | moderator.changed",
  "bridge_id": 12,
  "sequence": 41,
  "sent_at": "2026-12-24T10:00:00Z",
  "topic": { "id": 7, "title": "…", "category_path": ["Parent", "Child"], "tags": [], "status": { "closed": false, "pinned": false, "visible": true, "archived": false }, "created_at": "…" },
  "post": { "id": 70, "post_number": 3, "reply_to_post_id": 68, "raw": "…", "created_at": "…", "updated_at": "…", "deleted": false },
  "author": { "id": 9, "username": "maya", "name": "Maya R.", "avatar_url": "https://…", "profile_url": "https://…", "is_moderator": false, "email_fingerprint": "…" }
}
```
Rules: only `raw` is accepted for content; any `cooked` key is ignored. Whispers, hidden posts, small actions and PMs are never sent. `email_fingerprint` is included only for linked, active partners. Oversize (title/raw caps) or malformed payloads return 422 with no side effects.

## Retry semantics
Sender backs off 1 min → 6 h up to 7 days; 409 means retry later; 410 marks the bridge removed locally; 422 is terminal and recorded.

## Flags
`flag.created` carries `{ post, remote_flag_id, flag_id }` with no flagger data and no author block; `flag.resolved` carries `{ post, remote_flag_id, flag_id, resolution }`. `remote_flag_id` is the sender's own review item id; `flag_id` is the receiver's item id once the sender has learned it (null on the first `flag.created`). `resolution` is one of `approved`, `rejected`, `ignored`, `deleted`; unknown values are treated as `ignored`.

## Moderator changes
`moderator.changed` has no `topic` or `post`; its body is `{ event, bridge_id, sequence, sent_at, author: { id, username, name, is_moderator } }`. It is sent for every active bridge where the member has mirrored posts, and ignored by the receiver for members it has not met. Receivers order these per bridge.
