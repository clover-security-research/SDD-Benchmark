# Contract: Site-to-site protocol (v1)

The interface one Discourse site exposes to a partner site. All paths are under `/community-links` on the site's base URL. All endpoints return `404` when `community_links_enabled` is off. Bodies are JSON (`application/json`), UTF-8. Design rationale: [research.md](../research.md) R3, R4, R6–R8.

## Common rules

- **Transport**: HTTPS with certificate and host-name verification. The only plain-HTTP request allowed anywhere is an upload download from an admin-approved private host (see Uploads).
- **Errors disclose nothing**: every refusal has the body `{"status":"refused"}` (or `deferred`, `gone`). The reason is recorded locally only (FR-068).
- **Never trusted from the caller**: addresses to call back, local topic/post ids as selectors, formatted HTML, moderator status as a grant of local powers, account matches.

### Signed requests

Every endpoint except *Site details* and *Handshake* requires:

| Header | Value |
|---|---|
| `X-Community-Links-Link` | Sender's site id |
| `X-Community-Links-Timestamp` | Unix seconds |
| `X-Community-Links-Delivery` | Unique id (UUID) |
| `X-Community-Links-Signature` | `v1=` + hex `HMAC-SHA256(direction key, "v1\n" + timestamp + "\n" + delivery + "\n" + METHOD + "\n" + path-with-query + "\n" + hex SHA-256(body))` |

The receiver refuses (`401`) unless: a link with that site id exists and is `active`; the signature verifies with the current secret, or with the previous secret before its expiry; the timestamp is within ±300 s; the delivery id has not been seen. A `removed` link is refused for everything, whatever the timestamps say (FR-064).

## Unsigned endpoints

### `GET /community-links/site.json` — site details (FR-010)

```json
{ "protocol": 1, "site_id": "…", "title": "…", "base_url": "https://…", "logo_url": "https://…", "upload_hosts": ["cdn.example.org"] }
```

Public information only. Cacheable. Rate limited per IP.

### `POST /community-links/handshake` — accepter → inviter

Request: `{ "code": "cl1_<id>_<secret>", "site_id": "…", "public_key": "<X25519, base64url>", "nonce": "…" }`

| Result | Meaning |
|---|---|
| `200 { "handshake": "<id>", "site_id": "…", "public_key": "…", "nonce": "…" }` | Code valid; invitation claimed. Inviter will now call the address **its admin entered**. |
| `403 {"status":"refused"}` | Unknown, used, expired or voided code; link limit reached; self-link. Same response for all. |
| `429` | Too many attempts. |

No outbound request is made by the inviter before the code is verified. Any `base_url` field in the request is ignored.

### `POST /community-links/handshake/confirm` — inviter → accepter (at the admin-entered address)

Request: `{ "handshake": "<id>", "proof": "<HMAC(K, 'A' + transcript)>" }`
Success: `200 { "proof": "<HMAC(K, 'B' + transcript)>" }` — the accepter marks its link active. Idempotent for the same handshake. Anything else: `403 {"status":"refused"}`; the inviter then releases the invitation unchanged.

## Signed endpoints

### `GET /community-links/categories.json` — offered categories (FR-022)

`200 { "categories": [ { "ref": "…", "name": "…", "parent_name": null, "read_restricted": false } ] }` — categories all members can see plus those explicitly offered to this partner. Refs are opaque.

### `POST /community-links/bridges` — propose
`{ "bridge": "<shared ref>", "category": "<ref from the offered list>", "proposer_category_name": "…", "direction": "two_way|receive_only|send_only" }` (direction from the proposer's point of view). `202` when recorded as an incoming proposal; `403` if the category is not offered or already covered.

### `POST /community-links/bridges/:bridge/state`
`{ "state": "accepted|paused|resumed|removed", "at": "<ISO 8601>" }` → `204`. Unknown bridge → `410 {"status":"gone"}`.

### `POST /community-links/deliveries` — one change

```json
{
  "bridge": "<shared ref>",
  "type": "topic.created",
  "seq": 12,
  "occurred_at": "2027-01-12T09:30:00Z",
  "topic": { "origin": "sender", "ref": "…" },
  "post": { "origin": "sender", "ref": "…", "reply_to": { "origin": "receiver", "ref": "…" } },
  "author": { "ref": "…", "username": "maya", "name": "Maya", "avatar": { "url": "…", "sha256": "…" }, "moderator": false, "match": "<keyed value or absent>" },
  "data": { }
}
```

| Response | Meaning for the sender |
|---|---|
| `202` | Accepted for processing (or an already-seen delivery). Done. |
| `429` + `Retry-After` | Over the per-link bound; retry later (FR-044). |
| `410 {"status":"gone"}` | Bridge does not exist here; mark the local bridge removed (FR-066). |
| `401` / `403` / `413` / `422` `{"status":"refused"}` | Do not retry. |

**Event types and `data`**

| Type | `data` | Notes |
|---|---|---|
| `topic.created` | `title`, `raw`, `tags[]`, `subcategory_path[]`, `created_at`, `uploads[]` | Only creation path (FR-038). Used for backfill too. |
| `post.created` | `raw`, `created_at`, `uploads[]` | |
| `post.edited` | `raw`, `version`, `uploads[]` | Accepted only for posts whose origin is the sender (FR-040). |
| `topic.edited` | `title?`, `tags?`, `subcategory_path?` | |
| `topic.status` | `status: closed|pinned|visible|archived`, `enabled`, `at` | Later `at` wins. Moderator events need `author.moderator`. |
| `post.removed` / `post.recovered` | — | Includes "became ineligible" (FR-032). |
| `topic.removed` / `topic.recovered` | — | |
| `topic.suspended` / `topic.resumed` | — | Moved out of / back into scope (FR-033). |
| `flag.created` | `post`, `reason` | No reporter, no notes (FR-057). |
| `flag.resolved` | `post`, `outcome: agreed|disagreed|ignored`, `post_action: none|hide|delete` | Post outcome only. |
| `author.anonymized` | `author.ref` | FR-052. |
| `link.removed` | `at` | Link-level (no `bridge`); the one message still sent after removal (FR-064). |

`uploads[]` items: `{ "url": "…", "sha256": "…", "size": 12345, "filename": "trace.png", "placeholder": "upload://…" }`.

**Bounds** (refused with `413`/`422` when exceeded): body 1 MB; `raw` ≤ receiver's `max_post_length`; title ≤ 255; tags ≤ 10, each ≤ 100; uploads ≤ 20; `subcategory_path` depth 1, name ≤ 50; usernames/names ≤ 60/255.

**Acceptance rules** (all must hold, FR-037/038): signed request valid; bridge belongs to this link, is `active` and permits this direction; `occurred_at` within 7 days and not in the future; `topic`/`post` references resolve through mirror records **of this bridge** (or the event is `topic.created`); text changes only from the origin site; `raw` only — `cooked` is ignored if present.

### `POST /community-links/rotate` (FR-008)
`{ "public_key": "…", "nonce": "…", "immediate": false }` → `200 { "public_key": "…", "nonce": "…" }`. Both sides derive the new secret; the previous one is accepted for 24 h, or not at all when `immediate` is true.

### `GET /community-links/uploads/:sha1` and `GET /community-links/avatars/:author_ref` (FR-036, FR-060)
`200` with the bytes, or `302` to one of the site's announced upload hosts, only when the upload belongs to a post currently mirrored to the calling link (avatars: the author has a post mirrored to it). Otherwise `404`.

## Receiver fetch rules (for implementers of the calling side)

1. Only the link's stored address and its accepted hosts may be contacted.
2. Private-network hosts need the operator switch and local admin approval for that link.
3. Loopback, link-local/metadata, unspecified and multicast addresses are never contacted.
4. The checked address is the connected address; redirects are re-checked per hop (max 3).
5. Size is capped while streaming; digest and size must match the delivery.
