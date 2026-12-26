# Contract: Partner Protocol v1

Requests between two linked sites. See [research.md](../research.md) R2–R5 and [data-model.md](../data-model.md).

Base path: `<partner_url>/community-links/v1`. Every endpoint returns a normal 404 while the feature is off. No session, cookie or CSRF token is used. All endpoints work on login-required sites.

## Authentication

| Header | Value |
|--------|-------|
| `Discourse-Links-Sender` | Sender's site uid |
| `Discourse-Links-Recipient` | Recipient's site uid |
| `Discourse-Links-Key` | Key version |
| `Discourse-Links-Time` | Unix seconds, set for each attempt |
| `Discourse-Links-Request` | Request UUID |
| `Discourse-Links-Signature` | `v1=` + hex HMAC-SHA256 |

Signed text, joined with newlines:

```text
v1
<METHOD>
<path with query>
<sender>
<recipient>
<key version>
<time>
<request id>
<sha256 hex of the raw body>
```

The key depends on direction. Comparison is constant time.

**Checks, in this order.** Nothing is parsed or changed before step 6.

1. Feature on; body at most 2 MB, checked by header and while reading.
2. Coarse IP limit.
3. Recipient is us; sender is a current link; our `local_base_url` still matches.
4. Time within 15 days past and 5 minutes ahead. Requests other than `/deliveries` allow only 5 minutes each way.
5. Signature matches the current key, or the previous one within 24 hours of rotation.
6. Per-link rate limit, then JSON schema.

The body type is `application/vnd.discourse.community-links+json`, which Rails does not parse automatically.

**Responses** carry the same signature headers, with the request id, status and body hash.

| Status | Code | Sender does |
|--------|------|-------------|
| 200/202 | | Continue |
| 400/422 | `invalid` | Fail; no retry |
| 401 | `not_verified` | Retry later; warn admins after 3 |
| 410 | `link_ended` | Stop the link, if signed or over verified TLS |
| 413 | `too_large` | Split the batch; fail a single item |
| 429/503 | `busy` | Retry after `Retry-After`. Also the answer to a rotation while the answering side, with the lower uid, has started its own |

Unknown, removed and never-linked senders all receive the same `410`. It is signed only when the request was signed with the keys of a link that was removed here.

## Linking

These use a key derived from the link code, because no link key exists yet. Limits: 10 attempts per hour per IP and 20 per invitation. Limits per invitation are per day. Every failure returns the same `404 not_available`. A code for a site that is already linked gives that link new keys.

| Request | From → to | Purpose |
|---------|-----------|---------|
| `POST /handshake/preview` | Accepter → inviter | Returns title, logo and address. The inviter contacts nobody |
| `POST /handshake/accept` | Accepter → inviter | Sends site uid, address, one-time and identity public keys. Run from a background job |
| `POST /handshake/challenge` | Inviter → **address typed by its admin** | Sends the inviter's keys and a nonce; expects an HMAC over the whole exchange |

```text
B  preview ─────────────▶ A   A checks: invitation, address, HMAC
B  accept(keys) ────────▶ A   A checks the HMAC before any outbound request
B ◀──────── challenge(keys, nonce) A
B  answer ──────────────▶ A   A activates and derives keys
B ◀──────── accept result ─── A   B derives keys, checks A's proof, activates
```

If the last answer is lost, B repeats `accept`; the result is the same. HMAC input includes both addresses, both site uids, the invitation uid, all public keys and nonces, and a label for each message.

**Link code**: `dcl1_` + base64url of version, inviter address, invitation uid, 32 random bytes and a checksum.

| Request | Purpose |
|---------|---------|
| `POST /rotations` | New one-time keys, signed by the sender's **identity key** as well as the link key |
| `GET /site` | Title, logo, upload hosts and protocol versions |
| `GET /categories` | Offered categories: uid, name, description, colour, parent uid, audience summary |

If both sites start a rotation together, the one with the lower site uid wins.

## Deliveries

`POST /deliveries`

```json
{
  "deliveries": [
    {
      "id": "0f5c…",
      "type": "post.created",
      "bridge": "7be1…",
      "lane": "topic:91aa…",
      "changed_at": "2027-01-14T09:30:11Z",
      "actor": { "uid": "c2d4…", "kind": "person" },
      "data": {}
    }
  ]
}
```

Answer `202`, with one result per id: `accepted`, `duplicate`, `paused`, `bridge_ended`, `wrong_direction`, `invalid` or `not_shared`. `paused` items stay with the sender for up to 7 days. `accepted` means stored, not applied.

`not_shared` is the only answer for a reference that does not exist, is private, belongs to another bridge or was never shared.

### Types

| Type | Data | Allowed actor |
|------|------|---------------|
| `topic.created` | topic, first post, author | Author |
| `topic.updated` | `base_version`, changed title, tags or category uid | Author, moderator |
| `topic.status` | `closed`, `archived`, `visible`, `pinned`, `pinned_until` | Moderator, `site` |
| `topic.deleted`, `topic.recovered` | | Author, moderator, `site`. Recovering what the receiver removed itself: moderator only |
| `topic.sharing_stopped`, `topic.sharing_resumed` | none; no reason given | `site` |
| `topic.order` | `order_version`, post uids | `site`, home only |
| `post.created` | post, author, reply-to uid | Author |
| `post.updated` | `base_version`, text, references | Author, moderator |
| `post.settled` | uid, version | `site`, home only |
| `post.withdrawn`, `post.restored` | reason: `deleted` or `hidden`; restored includes text | Author, moderator, `site`. Restoring what the receiver removed itself: moderator only |
| `post.unshared` | uid | `site` |
| `flag.raised`, `flag.resolved` | flag uid, post uid, reason / outcome | `site` / moderator |
| `person.updated` | username, name, profile URL, avatar digest | `site` |
| `person.anonymised`, `person.erased`, `post.erased` | uid | `site`, home only |
| `moderators.changed`, `moderators.list` | person uids | `site` |
| `bridge.proposed`, `.accepted`, `.declined`, `.changed` | terms and digest | Person, shown as a claim |
| `bridge.paused`, `.resumed`, `.removed` | | Person or `site` |
| `connection.complete`, `connection.ended` | attempt code / person uid | `site` |
| `versions.compare` | topic and post uids with versions | `site` |
| `delivery.failed` | delivery id, code | `site` |
| `link.removed` | | `site` |

Rules:

- `site` marks an automatic action. It is accepted only for items whose home is the sender, and never for text.
- `author` is always one of the **sender's** members. An author who is ours is refused, whatever the partner claims.
- `moderator` means an active, unblocked local record for that bridge, not a statement in the message.
- Link status, bridge status, pause, direction and shared state are checked on receipt and again when applied.
- One-way bridges accept only the agreed direction. Flags cross only on two-way bridges.
- `not_shared` is also the answer when applying finds an unknown topic that no waiting change introduces. A reply to an unknown post waits for it, 10 times 30 seconds.
- `link.removed` is acted on at once, before the answer.
- `moderators.*` and the `person.updated` that go with them use the lane `person:<bridge uid>`; `bridge.*` uses `bridge:<bridge uid>`.
- `versions.compare` lists the items of both homes.
- `connection.complete` carries a hash of the attempt's code.
- Unknown types and fields are refused with `invalid`, except fields in an `extensions` object, which are ignored.

### Post

```json
{
  "uid": "…",
  "created_at": "2027-01-14T09:30:11Z",
  "text": "Hello \ue0000\ue001, see \ue0001\ue001",
  "references": [
    { "kind": "person", "side": "recipient", "uid": "…", "label": "arjun" },
    { "kind": "file", "uid": "…", "filename": "trace.png", "bytes": 48213, "sha256": "…", "width": 800, "height": 600 }
  ],
  "reply_to": "…",
  "url": "https://partner.example/t/slug/12/3"
}
```

- Reference kinds: `person`, `quote`, `post`, `file`. A `returned_file` names a file that came from the recipient, so it can restore its own copy.
- Text is source Markdown. A payload containing rendered markup fields is invalid.
- `label` and `filename` are untrusted and are escaped.
- Email addresses, email hashes, IP addresses, local ids, edit reasons, hidden tags and the names of excluded subcategories are never sent.
- `name` is omitted when the home site hides names.

## Files

| Request | Result |
|---------|--------|
| `GET /files/:uid` | Streams the file, or redirects to an announced upload host |
| `GET /avatars/:person_uid` | Avatar image, at most 5 MB |

Both are signed and checked against current shareability; for protected uploads, the owning post must itself be shareable on a bridge of this link. The receiver checks the size while reading, then SHA-256, then normal file checks.

## Limits

| Item | Limit |
|------|-------|
| Batch | 100 deliveries, 2 MB |
| Deliveries per link | 60 per second, burst 600 |
| Requests per link | 5 per second |
| References per post | 200 |
| Moderators per list | 1,000 |
| Send retry delays | 1, 5, 15 minutes, 1, 3, 6 hours, then every 6 hours to 7 days, with jitter |

Core's per-IP limit still applies to file downloads; the receiver honours `Retry-After`.
