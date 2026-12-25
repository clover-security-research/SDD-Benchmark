# Contract: Partner Protocol, Version 1

Requests between two linked sites. JSON, UTF-8. Every endpoint returns 404 when the plugin is off.

## Endpoints

| Method and path | Authentication | Purpose |
|---|---|---|
| `GET /community-links/manifest.json` | None | Public description of the site |
| `POST /community-links/handshake` | MAC from the link code | Establish or restore trust |
| `GET /community-links/categories.json` | Signed | Categories offered to this partner |
| `POST /community-links/inbox` | Signed | Deliveries |
| `GET /community-links/files/:id` | Signed | One file from one shared post |

`files` is an addition to the four addresses fixed by the PRD; see [research R11](../research.md#r11-files). The endpoints work on `login_required` sites, take no cookies and never act as a signed-in user.

## Manifest

```json
{
  "protocol_version": 1,
  "site_id": "0b6f…",
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://…",
  "upload_hosts": ["files.northwind.example"],
  "categories_url": "https://community.northwind.example/community-links/categories.json"
}
```

Nothing else may appear in it. An unsupported `protocol_version` stops linking with an explanation.

## Handshake

The code is `dcl1.` followed by base64url JSON: inviting base URL, invite id and a 32-byte random key `K`. It is passed between admins outside the sites.

1. **Accept** (accepting site → inviting site): `step`, `invite_id`, `site_id`, `base_url`, `public_key`, `nonce`, `mac`. Answer: `202`, or `403` with no detail.
2. **Confirm** (inviting site → the base URL *stored in the invite*): `step`, `invite_id`, `site_id`, `public_key`, `nonce`, `mac`. Answer: `200` with a MAC made with the new secret.

- MAC keys come from `K` by HKDF with a separate label for each step. The MAC covers the whole message and the earlier step.
- Secret: `HKDF(X25519(shared) ‖ K, salt = both nonces, info = both site ids ‖ link id ‖ "v1")`.
- The invite is marked used, under a row lock, when step 2 succeeds. The accepting site answers a repeated identical step 2 with the same result.
- Refused: used, expired or cancelled invites; a base URL other than the invited one; the site's own identity; an identity or base URL already on another link.
- Limits: 10 attempts per IP and 5 per invite each hour. `K` and the code are never sent or logged.

## Signed requests

```text
X-Community-Links-Link:       <link public id>
X-Community-Links-Key:        <key id>
X-Community-Links-Timestamp:  <unix seconds>
X-Community-Links-Signature:  sha256=<hex HMAC-SHA256>
```

Signed string, joined by newlines: `v1`, method, path with query, sender `site_id`, link id, key id, timestamp, SHA-256 of the body.

- Comparison is constant-time. An unknown link, unknown key, wrong signature or refused timestamp returns `401 {"error":"unauthorized"}` after equivalent work.
- Bodies over 2 MB are refused before being read.
- Responses to signed requests carry a signature over the status, the request's signature and the body. A response ending a link or bridge is ignored unless its signature is valid.

## Categories

Returns `id`, `name`, `slug`, `description`, `parent_id` and `audience` (`open` or `restricted`) for open categories and those approved for this partner.

## Inbox

```json
{ "deliveries": [ {
  "id": "uuid", "type": "post.upsert", "bridge": "uuid", "stream": "…",
  "occurred_at": "2027-02-08T09:00:00Z", "version": 3,
  "actor": { "id": 41, "username": "arjun", "name": "Arjun" },
  "data": { }
} ] }
```

Up to 50 deliveries and 1 MB per request.

| Response | Sender does |
|---|---|
| `200` with a result per id: `accepted`, `duplicate`, `rejected` + `reason`, `paused` | Marks each; holds the bridge if paused |
| `401`, `404`, `5xx`, timeout | Retries with increasing delay, up to 7 days |
| `410`, signed, with `scope` `link` or `bridge` | Stops and marks it removed |
| `429` with `Retry-After` | Waits; nothing is lost |

Deliveries dated over 14 days ago or over 5 minutes ahead are `rejected`. The default limit is 3,000 deliveries a minute per link.

### Delivery types

| Type | Data | Accepted when |
|---|---|---|
| `topic.upsert` | reference, title, tags, category, status | New: originated by the sender and filed in this bridge's tree. Existing: from the origin site or its author through a confirmed connection |
| `topic.status` | reference, `closed`, `pinned`, `visible`, `archived` | Origin site, or a partner moderator on a two-way bridge |
| `topic.move` | reference, category | As `topic.status`, within the tree |
| `topic.unshared`, `topic.reshared` | reference only | The topic is mirrored on this bridge |
| `post.upsert` | see below | New: originated by the sender. Edit: origin site, or the author through a confirmed connection |
| `post.delete`, `post.recover` | reference only | Origin site, author, or a partner moderator on a two-way bridge |
| `posts.move` | references, destination reference | Origin site or partner moderator; the destination is mirrored on this bridge |
| `flag.created` | post reference, item id, reason type | Two-way bridge |
| `flag.resolved` | item id, `agreed`, `disagreed` or `ignored` | Two-way bridge; partner moderator |
| `moderators.roster` | version and full list of accounts | Bridge active or paused |
| `author.updated`, `author.anonymized` | account | Known account on this link |
| `connection.requested`, `.confirmed`, `.closed` | request id, account, email proof (`requested` only) | Link active |
| `bridge.proposed`, `.accepted`, `.changed`, `.paused`, `.resumed`, `.removed` | terms and their digest | Link active; records only the sender's own decision |
| `key.rotate` | public key, new key id | Signed with the current key |
| `manifest.changed` | none | Triggers a refresh |
| `mirror.summary` | versions and fingerprints of recent items | Origin site; the receiver asks for what differs |
| `receipt` | delivery id, `reason` | Never answered |
| `link.removed` | none | Always, while the key exists |

Removal, unsharing and `post.delete` are accepted for topics that are no longer shared, while the link is active (FR-029). Pins apply within the category only.

### `post.upsert` data

```json
{
  "ref": { "site": "…", "id": 901 },
  "topic": { "site": "…", "id": 77 },
  "reply_to": { "site": "…", "id": 899 },
  "author": { "id": 12, "username": "maya", "name": "Maya", "avatar_url": "…" },
  "raw": "…", "created_at": "…", "edited_at": "…",
  "mentions": { "arjun.nwi": { "site": "…", "id": 41 } },
  "quotes": [ { "username": "arjun", "post": { "site": "…", "id": 899 } } ],
  "files": [ { "token": "upload://…", "url": "…", "filename": "a.png", "size": 1200, "embedded": true } ]
}
```

`token` only marks the place in `raw`. It is never looked up on the receiving site.

## Rules for every delivery

1. The link is active and not suspended, the bridge is active, and the direction allows it. Checked on receipt and again, under lock, when applied. `link.removed` and bridge control messages are exempt from the bridge checks.
2. `site` in a reference is the sender's or the receiver's identity, and matches what is recorded.
3. A reference to the receiver's own content must already be mirrored **on this bridge**. Otherwise the reason is `unknown_reference`, whether or not the item exists.
4. The actor is authorised only as author, partner moderator or origin site. Rights of a matching local account are ignored.
5. Unknown fields are rejected, so rendered HTML, email addresses and values derived from them cannot be sent. The only exception is the proof in `connection.requested`.
6. An older `version` is `ignored`.
7. A reply whose parent is unknown waits 5 minutes, then is applied without the relationship. Other changes in the topic do not wait for it.

Reasons are fixed codes: `unknown_reference`, `not_allowed`, `direction`, `not_in_tree`, `author_blocked`, `content_blocked`, `too_large`, `invalid`, `too_old`, `sharing_ended`.
