# Contract: Partner protocol (site ⇄ site)

**Feature**: `001-community-links` | Protocol version `1` | See [research.md](../research.md) R3–R12 and [data-model.md](../data-model.md).

Endpoints one Discourse site exposes to a linked partner site. All paths are relative to the site's base URL (including any subfolder). All bodies are JSON (UTF-8). All endpoints answer `404` when `community_links_enabled` is off. They skip CSRF, XHR and login-required checks and never use a user session.

The caller is a **separate party**. Every field is validated by a service contract; unknown fields are dropped; nothing in a body is used as a local record id except through the lookups defined here.

## 1. Transport and authentication

- HTTPS only, normal certificate and hostname verification.
- Signed requests carry:

  | Header | Value |
  |---|---|
  | `X-Community-Links-Version` | `1` |
  | `X-Community-Links-Link` | The link's `public_id` |
  | `X-Community-Links-Timestamp` | Unix seconds |
  | `X-Community-Links-Signature` | `v1=<hex>` = HMAC-SHA256(secret, `METHOD \n PATH?QUERY \n TIMESTAMP \n hex(sha256(body))`) |

- The receiver refuses with `401` when: the link is unknown, not `active`, the timestamp is more than 5 minutes off, or the signature matches neither the current secret nor an unexpired previous secret. The `401` body is the same in all cases.
- Signed **responses** (same header scheme, computed over status + body) are required for `bridge_gone` and `link_removed`; unsigned ones are treated as ordinary failures.
- Request body limit: 1 MB. Rate limits: per link and per IP; `429` with `Retry-After`.

### Error body

```json
{ "error": "not_shared", "message": "Human-readable, non-sensitive" }
```

Codes: `unauthorized`, `invalid`, `rate_limited`, `link_removed`, `bridge_gone`, `bridge_inactive`, `direction_closed`, `not_shared`, `stale`, `too_old`, `not_offered`, `limit_reached`.

## 2. Manifest (public)

`GET /community-links/manifest.json` — unauthenticated, cacheable 5 minutes.

```json
{
  "version": 1,
  "site_id": "0b6c…",
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://community.northwind.example/uploads/…/logo.png",
  "upload_hosts": ["cdn.northwind.example"]
}
```

Contains nothing that is not already public on the site. `upload_hosts` are hostnames only. The consumer treats every value as untrusted: hosts are subject to the host policy (research R11), `title` is displayed escaped, `base_url` must equal the address the link was created with.

## 3. Handshake

### 3.1 `POST /community-links/handshake` (acceptor → inviter, unsigned, MAC'd with the code)

```json
{
  "invitation_id": "uuid",
  "site_id": "acceptor site id",
  "base_url": "https://employees.northwind.example",
  "nonce": "base64url(16 bytes)",
  "mac": "hex HMAC-SHA256(token-derived key, canonical(body without mac))"
}
```

| Result | Status |
|---|---|
| Accepted; inviter will call back | `202` |
| Unknown, used, expired, void, wrong MAC, or `base_url` ≠ invited address | `403 invalid` (one indistinguishable answer) |
| Link cap reached on inviter | `409 limit_reached` |
| Too many attempts | `429` |

### 3.2 `POST /community-links/handshake/confirm` (inviter → acceptor, at the invited address)

```json
{
  "invitation_id": "uuid",
  "link_id": "uuid (public id both sides will use)",
  "site_id": "inviter site id",
  "secret": "base64url(32 bytes)",
  "pairing_public_key": "PEM",
  "nonce": "echo of 3.1 nonce",
  "mac": "hex HMAC-SHA256(token-derived key, canonical(body without mac))"
}
```

Acceptor answers `200`:

```json
{ "confirmation": "hex HMAC-SHA256(secret, link_id || nonce)", "pairing_public_key": "PEM" }
```

- The acceptor accepts only if it has a pending acceptance for `invitation_id` that a local admin confirmed, and the MAC verifies.
- The inviter activates the link and consumes the invitation only on a valid `confirmation`; otherwise it counts a failed attempt and discards the generated secret.

## 4. Link-level calls (signed)

| Endpoint | Purpose | Notes |
|---|---|---|
| `POST /community-links/link/rotate` | Deliver a new secret | Body `{ "secret": "…" }`. Receiver keeps the old one for 24 h |
| `POST /community-links/link/remove` | Authenticated removal notice (FR-059/060) | Receiver marks link and bridges removed, discards secrets, answers `200`. Idempotent |
| `GET /community-links/categories` | Offered categories for this link (FR-013) | See 4.1 |
| `POST /community-links/bridges` | Propose a bridge | See 4.2 |
| `POST /community-links/bridges/:bridge_id/:event` | `accept`, `decline`, `pause`, `resume`, `remove` | `404 bridge_gone` (signed) if the bridge does not belong to this link |
| `POST /community-links/pairing/evaluate` | Blind evaluation for pairing (FR-040) | See 4.3 |
| `GET /community-links/media/:token` | Download a shared file (FR-058) | See 4.4 |

### 4.1 Offered categories

```json
{ "categories": [
  { "id": 12, "name": "Product feedback", "parent_id": null, "restricted": false },
  { "id": 31, "name": "Partners", "parent_id": null, "restricted": true, "audience": ["partners", "staff"] }
] }
```

Contains categories readable by all members, plus restricted categories explicitly offered to this link. Nothing else.

### 4.2 Propose a bridge

```json
{
  "bridge_id": "uuid",
  "category_id": 12,
  "proposer_category": { "id": 7, "name": "Feedback", "restricted": false, "audience": [] },
  "direction": "two_way"
}
```

`direction` is from the proposer's point of view (`two_way`, `receive_only`, `send_only`); the receiver stores the mirror image. `category_id` must currently be in the receiver's offered list for this link, else `422 not_offered`. The proposal is stored as `proposed`; nothing is mirrored until `accept` has been sent by the receiver.

### 4.3 Pairing evaluation

```json
{ "blinded": ["base64url…", "…"] }   →   { "evaluated": ["base64url…", "…"] }
```

At most 500 elements per request; daily budget per link. The evaluator learns only the count. No email address, hash of an email address, or user identifier appears in either direction.

### 4.4 Media

`token` identifies an upload by an opaque reference from a delivery's upload descriptor. The file is served (or a `302` to a short-lived URL on a host listed in the manifest's `upload_hosts`) only if the upload is referenced by a post currently shared with the calling link, or is the avatar of an author with such a post. Otherwise `404`. `Content-Disposition: attachment`; `X-Content-Type-Options: nosniff`.

## 5. Deliveries

`POST /community-links/deliveries` (signed)

```json
{
  "uid": "uuid",
  "bridge_id": "uuid",
  "kind": "post.created",
  "queued_at": "2027-02-08T10:15:04.120Z",
  "backfill": false,
  "topic": { "origin": "sender", "id": 4411, "sequence": 7 },
  "data": { }
}
```

### 5.1 Checks, in order

| # | Check | Failure |
|---|---|---|
| 1 | Authentic for an active link (section 1) | `401 unauthorized` |
| 2 | `queued_at` not older than 30 days, not more than 5 minutes ahead | `422 too_old` |
| 3 | `uid` not seen before on this link | `200 { "status": "duplicate" }`, nothing applied |
| 4 | `bridge_id` belongs to this link | `404 bridge_gone` (signed) |
| 5 | Bridge is `active` | `409 bridge_inactive` |
| 6 | Bridge is open for receiving | `409 direction_closed` |
| 7 | Topic resolves through shared topics of **this bridge** (research R6), or `kind` is `topic.created` with `origin: "sender"` | `422 not_shared` |
| 8 | Shared topic state is `active` (or kind is `topic.reshared` from the suspending side) | `409 not_shared` |
| 9 | Body valid for `kind` | `422 invalid` |

On success: `202 { "status": "accepted" }`. Application is asynchronous; later refusals (`author_restricted`, `actor_not_allowed`, `stale`) are recorded on the receiver's activity page and are not reported back.

`topic.origin` is relative to the request: `"sender"` means the topic started on the calling site; `"receiver"` means it started on the site receiving this call, in which case `id` is honoured **only** if that topic was previously sent by the receiver on this bridge.

### 5.2 Kinds and `data`

| Kind | `data` | Notes |
|---|---|---|
| `topic.created` | `title`, `tags[]`, `category_path[]`, `status{closed,archived,pinned,pinned_globally:false,visible}`, `first_post` (as `post.created`) | Only with `origin: "sender"` |
| `topic.updated` | Any of `title`, `tags[]`, `category_path[]`, `actor` | Tags created locally only if the actor's local identity may |
| `topic.status` | `status{…}`, `actor` | Closed, archived, pinned, unlisted and reversals |
| `topic.unshared` | — | Sender's topic left coverage (FR-031) |
| `topic.reshared` | — | Followed by reconcile deliveries |
| `post.created` | `post_id`, `post_number`, `reply_to_post_id?`, `raw`, `author`, `created_at`, `uploads[]`, `mentions[]` | |
| `post.edited` | `post_id`, `raw`, `actor`, `edit_reason?`, `uploads[]`, `mentions[]` | Conflict rule: later `queued_at` wins |
| `post.deleted` / `post.recovered` | `post_id`, `actor` | |
| `post.hidden` / `post.unhidden` | `post_id` | |
| `flag.created` | `post_id`, `flag_type` | No flagger, no message |
| `flag.resolved` | `post_id`, `outcome` ∈ `keep`, `hide`, `delete`, `disagree`, `ignore`; `actor` | Post-level only |
| `moderators.snapshot` | `moderators[]` of user references, `truncated` | Bridge-level; no `topic` |

Never present in any kind: `cooked`/HTML, email addresses, IP addresses, whispers, small actions, hidden or deleted post content, personal messages, flagger identity.

### 5.3 Shared structures

```json
"author": {
  "id": 9321, "username": "maya", "name": "Maya Okafor",
  "avatar": { "ref": "opaque", "sha256": "…", "filesize": 20480, "filename": "avatar.png" },
  "pairing_tag": "hex | null"
}
"actor":  { "id": 77, "username": "priya", "name": "Priya N." }
"uploads": [ { "ref": "opaque", "short_url": "upload://abc.png", "filename": "diagram.png", "filesize": 183442, "sha256": "…" } ]
"mentions": [ { "text": "@arjun", "kind": "user", "user": { "id": 51, "home": "receiver" } },
              { "text": "@designers", "kind": "group" } ]
```

- `pairing_tag` is present only when the author's email is verified on the sending site.
- `uploads[].ref` is exchanged for bytes at `GET /community-links/media/:token` on the sender; the receiver verifies `sha256` and `filesize` and applies its own type rules.
- Limits: `raw` ≤ the receiver's maximum post length (else refused `invalid`); ≤ 20 uploads per post; ≤ 50 mentions; ≤ 500 moderators.

## 6. Guarantees each side may rely on

- A delivery is applied at most once.
- Per topic, deliveries are applied in `sequence` order.
- A `2xx` means "received and authorised at the bridge level", not "applied".
- After either side removes the link, every signed call fails with `401`; there is no grace period.
- Changing protocol behaviour requires a new `X-Community-Links-Version`; unknown versions are refused with `400`.
