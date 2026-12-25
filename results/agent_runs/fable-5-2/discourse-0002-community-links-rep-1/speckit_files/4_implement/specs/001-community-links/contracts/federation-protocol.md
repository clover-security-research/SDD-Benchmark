# Contract: Site-to-site protocol (version 1)

**Feature**: `001-community-links` | Audience: the two linked Discourse sites. Design rationale is in [../research.md](../research.md) §4, §5 and §10; entities are in [../data-model.md](../data-model.md).

All endpoints are under `/community-links` on each site, speak JSON (UTF-8), require `https`, ignore cookies and sessions, and skip CSRF. When `community_links_enabled` is off every endpoint answers `404`.

## 1. Manifest (public)

`GET /community-links/manifest.json` — no authentication (FR-007).

```json
{
  "protocol_version": 1,
  "site_id": "0b7f4c0e-6c9e-4f2e-9a43-0c1d2e3f4a5b",
  "title": "Northwind Community",
  "base_url": "https://forum.northwind.example",
  "logo_url": "https://forum.northwind.example/uploads/default/original/1X/logo.png",
  "upload_hosts": ["forum.northwind.example", "cdn.northwind.example"],
  "categories_url": "https://forum.northwind.example/community-links/categories",
  "handshake_url": "https://forum.northwind.example/community-links/handshake",
  "deliveries_url": "https://forum.northwind.example/community-links/deliveries"
}
```

Reader rules: `protocol_version` must be `1`; `base_url` must equal the address the manifest was fetched from (after normalisation); the three `*_url` values must be on the `base_url` host; `upload_hosts` are hostnames only (max 20). Unknown fields are ignored.

## 2. Handshake

`POST /community-links/handshake` — authenticated by the handshake key derived from the link code.

Request:

```json
{
  "protocol_version": 1,
  "invitation": "<invitation id from the link code>",
  "site_id": "<acceptor site id>",
  "base_url": "https://forum.acceptor.example",
  "title": "Acceptor Community",
  "nonce": "<16 random bytes, base64url>",
  "proof": "<hex HMAC-SHA256(handshake_key, 'accept\n' + invitation + '\n' + site_id + '\n' + base_url + '\n' + nonce)>"
}
```

Success `200`:

```json
{
  "site_id": "<inviter site id>",
  "title": "Inviter Community",
  "proof": "<hex HMAC-SHA256(handshake_key, 'confirm\n' + invitation + '\n' + inviter site_id + '\n' + acceptor site_id + '\n' + nonce)>"
}
```

Every failure — unknown, used or expired invitation; bad proof; address mismatch; identity already linked or equal to the inviter's own; manifest check failed; link maximum reached — returns `404 {"error":"invalid_link_code"}`. Rate limited per IP and globally; over the limit returns `429`. The inviter records the specific reason in its own logs only.

The acceptor must verify `proof` and that `site_id` equals the one in the inviter's manifest before activating its side. An invitation is consumed by the first request whose proof verifies, whether or not the remaining checks pass.

## 3. Signed requests

Used by sections 4 and 5. Headers:

| Header | Value |
|---|---|
| `X-Community-Links-Site` | Sender's site id |
| `X-Community-Links-Timestamp` | Unix seconds when the request was sent |
| `X-Community-Links-Signature` | `v1=` + hex HMAC-SHA256(link secret, `"v1\n" + timestamp + "\n" + METHOD + "\n" + path-with-query + "\n" + hex sha256(raw body)`) |

The receiver answers `401 {"error":"unauthorized"}`, identically, when: the site id matches no link, the signature matches neither the current nor an unexpired previous secret, or the timestamp is more than 5 minutes from its clock. Comparison is constant-time.

After authentication, a link that is `removed` answers `403 {"error":"link_removed"}` to everything except a `link.remove` delivery.

## 4. Offered categories

`GET /community-links/categories` — signed; link must be active (FR-013).

```json
{
  "categories": [
    { "id": 12, "name": "Support", "slug": "support", "parent_id": null, "bridged": false },
    { "id": 15, "name": "Billing", "slug": "billing", "parent_id": 12, "bridged": false }
  ]
}
```

Only categories every member of the offering site can see (not read-restricted). `bridged` is true when the category is already inside a bridged tree.

## 5. Deliveries

`POST /community-links/deliveries` — signed.

Envelope:

```json
{
  "id": "<delivery uuid>",
  "kind": "post.create",
  "bridge": "<bridge uid or null for link-level kinds>",
  "queued_at": "2027-02-08T10:15:30.123Z",
  "topic": { "site": "<origin site id>", "id": 4821 },
  "seq": 7,
  "payload": { }
}
```

`topic` and `seq` are present for content, moderation and flag kinds. `seq` increases by one per delivery for the same shared topic in one direction.

### Responses

| Status | Body | Meaning for the sender |
|---|---|---|
| `202` | `{"status":"accepted"}` | Stored; will be applied. Mark sent. |
| `200` | `{"status":"duplicate"}` | Already received. Mark sent. |
| `200` | `{"status":"ok"}` | Link-level kind handled synchronously. |
| `400` | `{"error":"invalid"}` | Malformed; do not retry. Mark failed. |
| `401` | `{"error":"unauthorized"}` | See §3. Retry on schedule (covers clock skew, rotation races). |
| `403` | `{"error":"link_removed"}` | Mark the link removed locally; discard queue. |
| `409` | `{"error":"bridge_paused"}` | Hold this bridge's queue; retry on schedule. |
| `409` | `{"error":"wrong_direction"}` | Do not retry. Mark failed. |
| `410` | `{"error":"bridge_gone"}` | Mark the bridge removed locally; discard its queue (FR-056). |
| `413` | `{"error":"too_large"}` | Do not retry. Mark failed. |
| `422` | `{"error":"expired"}` | `queued_at` older than 7 days. Mark failed. |
| `429` | `{"error":"rate_limited"}` | Retry on schedule. |
| `5xx`, timeout | — | Retry on schedule (1 min, 5 min, 15 min, 1 h, 3 h, then every 6 h, for 7 days). |

Refusals discovered while applying (`not_shared`, `not_moderator`, `author_sanctioned`, `prerequisite_missing`) are recorded on the receiver's delivery row and are not reported back.

### Shared objects

Author / actor:

```json
{
  "id": 318,
  "username": "maya",
  "name": "Maya Okafor",
  "avatar_url": "https://cdn.northwind.example/user_avatar/.../maya/288/7_2.png",
  "email_fingerprint": "<hex sha256 of lowercased primary email; omitted if unconfirmed>",
  "moderator": false
}
```

`moderator` states whether the person moderates the sender's side of this bridge (bridge manager of the sender's bridged category). No email address is ever sent.

Reference to a topic or post: `{ "site": "<origin site id>", "id": <id on that site> }` (FR-031).

### Kinds and payloads

Link level (`bridge: null`):

| Kind | Payload | Effect |
|---|---|---|
| `link.remove` | `{}` | Receiver ends the link and all its bridges. Acknowledged with `200` even if already removed. |
| `link.rotate` | `{ "nonce": "<32 random bytes, base64url>" }` | Both sides derive the new secret; the old one stays valid 24 h. |

Bridge lifecycle (handled synchronously; `bridge` is set):

| Kind | Payload | Effect |
|---|---|---|
| `bridge.propose` | `{ "category_id": <receiver's category>, "partner_category": { "id", "name" }, "direction": "two_way" \| "receive_only" \| "send_only" }` | Creates a `proposed` bridge on the receiver. `direction` is from the **sender's** point of view; the receiver stores the mirror. Refused (`400`) if the category is unknown or already in a bridged tree. |
| `bridge.accept` | `{}` | Both sides become `active`. |
| `bridge.decline` | `{}` | Both sides `removed`. |
| `bridge.pause` / `bridge.resume` | `{}` | Sets / clears the partner-pause flag. |
| `bridge.remove` | `{}` | Both sides `removed`. |

Content (applied asynchronously, in `seq` order):

| Kind | Payload |
|---|---|
| `topic.create` | `{ "title", "category_path": [ { "slug", "name" } ... ], "tags": [..], "created_at", "closed", "archived", "visible", "pinned", "first_post": <post object> }` |
| `post.create` | `<post object>` |
| `post.edit` | `{ "post": <ref>, "raw", "edit_reason"?, "title"?, "tags"?, "category_path"?, "actor": <author>, "edited_at" }` |
| `topic.unshare` | `{}` — the topic became a personal message; sharing of this topic ends. |

Post object:

```json
{
  "post": { "site": "<origin>", "id": 99120 },
  "reply_to": { "site": "<origin>", "id": 99100 },
  "raw": "Source text only. Upload references are absolute URLs on the sender's announced hosts.",
  "created_at": "2027-02-08T10:15:29.000Z",
  "author": { }
}
```

`category_path` is relative to the sender's bridged category (empty array = the bridged category itself). A `cooked` field, if present, is ignored (FR-028).

Moderation (FR-043, FR-044):

| Kind | Payload |
|---|---|
| `topic.status` | `{ "status": "closed" \| "archived" \| "visible" \| "pinned", "enabled": true \| false, "actor": <author> }` |
| `topic.delete` / `topic.recover` | `{ "actor": <author> }` |
| `post.delete` / `post.recover` | `{ "post": <ref>, "actor": <author> }` |

Applied only if `actor.moderator` is true, or the kind is `post.delete` / `post.recover` and the actor is that post's author. `pinned` is applied within the category only.

Flags (FR-045):

| Kind | Payload |
|---|---|
| `flag.create` | `{ "flag": "<flag uuid>", "post": <ref>, "type": "spam" \| "inappropriate" \| "off_topic" \| "illegal" \| "other", "message"? }` — no flagger identity |
| `flag.resolve` | `{ "flag": "<flag uuid>", "outcome": "approved" \| "rejected" \| "ignored" }` |

### Receiver acceptance rules (in order)

1. Feature enabled, body within the size limit, signed (§3), per-link rate limit.
2. Link is `active` (or kind is `link.remove`).
3. `queued_at` not older than 7 days and not more than 5 minutes in the future.
4. `id` not seen before for this link (else `duplicate`).
5. For kinds with a bridge: the bridge belongs to this link; it is not removed (`410`), not paused (`409`), and for content, moderation and flag kinds it receives in our direction (`409 wrong_direction`).
6. When applying: every topic or post reference resolves to a record shared on **this** bridge (FR-026), except the new topic of `topic.create`; the author's local account is allowed to post; moderation actor rules hold.
