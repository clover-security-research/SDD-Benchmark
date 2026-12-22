# Contract: Community Links site-to-site protocol v1

**Feature**: `001-community-links` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Discourse-to-Discourse only. All bodies are `application/json; charset=utf-8`. All outbound calls go through `CommunityLinks::SafeFetcher` (research R4): HTTPS required unless the host is an admin-approved private host for the link; ≤ 3 redirects, each re-validated; connect timeout 5 s, total timeout 15 s (uploads 30 s). These endpoints skip CSRF, XHR checks and `login_required` redirects, but are only served when `community_links_enabled` is on (otherwise `404` for discovery, `503 {"error":"disabled"}` for the rest so partners retry and fail visibly).

## 1. Discovery — `GET /.well-known/discourse-community-links`

Public, unauthenticated, cacheable 1 h. Response `200`:

```json
{
  "protocol_versions": [1],
  "site_id": "c1f8…",            // stable: Discourse.site_id-like UUID stored in plugin store on first enable
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://…/logo.png",
  "upload_hosts": ["cdn.northwind.example"],
  "endpoints": {
    "handshake_claim": "/community-links/v1/handshake/claim",
    "handshake_verify": "/community-links/v1/handshake/verify",
    "inbox": "/community-links/v1/inbox",
    "offered_categories": "/community-links/v1/offered-categories",
    "control": "/community-links/v1/control"
  }
}
```

Refreshed daily for every active link (`Jobs::CommunityLinks::RefreshPartnerDescriptions`). A refresh may change title/logo/upload hosts; hosts resolving to private addresses are never fetched unless already in `approved_private_hosts` (FR-035). A changed `site_id` is reported as an error on the link and not applied.

## 2. Link code format

`dcl1.` + base64url(JSON) without padding:

```json
{ "v": 1, "u": "https://site-a.example", "l": "<link uuid>", "t": "<base64url 32 random bytes>" }
```

Codes that fail to decode, have `v ≠ 1`, or a `u` that is not `https` (unless the accepting admin approves it as a private host in the preview) are rejected locally. Tampering with any field makes the claim fail (token digest / link uuid mismatch) and still consumes nothing on A unless the token itself is valid.

## 3. Handshake

### 3.1 `POST /community-links/v1/handshake/claim` (on inviter A, called by acceptor B)

Request:

```json
{
  "link_uuid": "…",
  "token": "…",
  "nonce": "<base64url 32 bytes>",
  "site": { "site_id": "…", "base_url": "https://site-b.example", "title": "…", "logo_url": "…", "upload_hosts": ["…"] }
}
```

Server steps: rate limit 10/min per IP → atomically consume invitation → check link `pending` and `uuid` matches → host(`site.base_url`) == `intended_host` → `GET {site.base_url}/community-links/v1/handshake/verify?link_uuid=…&nonce=…` returns `200 {"ok":true}` → max-links check → generate `secret`, `fingerprint_key` → link `active` → staff action log.

Responses:

| Status | Body | Meaning |
|---|---|---|
| `200` | `{"link_uuid","site":{discovery fields of A},"handle_suggestion","secret":"<b64>","fingerprint_key":"<b64>","protocol_version":1}` | Link active on A; B stores it active |
| `410` | `{"error":"invitation_invalid"}` | unknown, used, or expired code (indistinguishable on purpose) |
| `409` | `{"error":"address_mismatch"}` / `{"error":"already_linked"}` / `{"error":"max_links"}` | |
| `422` | `{"error":"verification_failed"}` | callback did not confirm |

### 3.2 `GET /community-links/v1/handshake/verify` (on acceptor B, called by A)

Returns `200 {"ok":true}` iff Redis holds the outstanding `(link_uuid, nonce)` (10-minute TTL, deleted on use); else `404`.

## 4. Signed requests (all post-handshake calls)

Headers:

| Header | Value |
|---|---|
| `Community-Link-Id` | link UUID |
| `Community-Link-Timestamp` | Unix seconds at send time (re-generated on each retry) |
| `Community-Link-Delivery-Id` | UUID (stable across retries of the same delivery; random for GET/control) |
| `Community-Link-Signature` | `v1=` + hex HMAC-SHA256(secret, canonical string) |

Canonical string: `"v1\n{link_id}\n{timestamp}\n{delivery_id}\n{METHOD}\n{path_with_query}\n{hex sha256(body)}"`.

Verification order (each failure → response, no side effects):

1. Link exists by UUID and `status = active` → else `410 {"error":"link_gone"}` (removed links always 410, irrespective of timestamps — FR-037).
2. `|now − timestamp| ≤ 300 s` → else `401 {"error":"stale"}`.
3. Signature equals HMAC with current secret, or with previous secret if `secret_rotated_at > now − 24 h` (constant-time compare) → else `401 {"error":"bad_signature"}`.
4. Body ≤ 2 MB → else `413`.
5. Rate limit 60/s per link (burst) → else `429` with `Retry-After`.

## 5. Inbox — `POST /community-links/v1/inbox`

Body (one delivery per request):

```json
{
  "delivery_id": "…",                 // equals header
  "event": "post.created",
  "bridge_uuid": "…",                 // absent for link-level events
  "queued_at": "2027-02-08T10:00:00Z",
  "ordering_key": "…", "sequence": 12, // content events only
  "actor": { …author block… },         // who caused the change
  "data": { …event-specific… }
}
```

After §4: reject if `queued_at` older than 7 days (`422 {"error":"expired"}`). `INSERT … ON CONFLICT DO NOTHING`; return `202 {"status":"accepted"}` for new **and** duplicate ids (idempotent). All scope/state checks that need DB lookups beyond the link (bridge state, direction, target ownership) happen at apply time and end as `rejected` in the activity log; the sender is told via the response only for link-level failures. A delivery whose `bridge_uuid` refers to a bridge that is `removed` locally returns `410 {"error":"bridge_gone"}` so the sender marks the bridge removed.

### 5.1 Common objects

**Ref** (identifies content by origin site identifiers, FR-023):

```json
{ "origin": "<site_id>", "topic_id": 123, "post_id": 456 }
```

**Author block** (`actor` and `data.author`):

```json
{
  "user_id": 42, "username": "maya", "name": "Maya R.",
  "avatar_url": "https://…/user_avatar/…/maya/240/1.png",
  "profile_url": "https://site-a.example/u/maya",
  "email_fingerprint": "<hex hmac>",   // per-link; never the email
  "moderates_bridge": true,            // sender: actor is in a moderation group of its bridged category (or staff)
  "origin": "<site_id>"                // if the author is itself a mirrored user from the *receiver* (echo of matched/shadow), receiver maps back to its own user
}
```

If `origin` equals the receiver's own `site_id`, `user_id` is the receiver's local user id and the receiver uses that account only if it already authored mirrored content on this bridge (prevents choosing arbitrary local users).

**Category path**: `[{ "id": 7, "name": "Hardware", "slug": "hardware" }, …]` from bridged root (exclusive) down to topic category.

**Upload list**: `[{ "url": "https://cdn…/original/1X/abc.png", "short_url": "upload://xyz.png", "original_filename": "abc.png", "filesize": 12345, "sha1": "…" }]`.

### 5.2 Event catalogue (v1)

| Event | `data` | Receiver behaviour | Authorisation at receiver |
|---|---|---|---|
| `topic.created` | `{topic: {ref, title, tags[], category_path, created_at, closed, pinned, visible, archived}, post: {ref, raw, author, uploads[], created_at}}` | create local topic in mapped category (FR-012), mirrored_topic+post rows | bridge active & direction allows receive |
| `topic.snapshot` | `topic` as above + `posts: [{ref, raw, author, uploads, reply_to: ref?, created_at, deleted}]` | upsert (backfill, rejoin) | as above |
| `topic.edited` | `{topic: {ref, title?, tags?, category_path?}}` | revise; in-tree move | target mirrored on this bridge |
| `topic.status_changed` | `{topic: {ref}, status: "closed"\|"pinned"\|"visible"\|"archived", enabled: bool, until?: iso8601}` | `TopicStatusUpdater` | target mirrored; actor `moderates_bridge` (or topic owner for `closed`) |
| `topic.left_bridge` | `{topic: {ref}}` | state `left`, close copy (`closed_by_bridge`) | target mirrored |
| `post.created` | `{post: {ref, topic_ref, raw, author, uploads, reply_to: ref?, created_at}}` | append; missing parent → retry ≤ 10 × 30 s | topic mirrored on this bridge |
| `post.edited` | `{post: {ref, raw, uploads, edit_reason?}}` | `PostRevisor` | post mirrored; actor is author or `moderates_bridge` |
| `post.deleted` / `post.recovered` | `{post: {ref}}` (first post ⇒ topic) | `PostDestroyer` / recover | post mirrored; actor author or `moderates_bridge` |
| `post.positioned` | `{post: {ref}, position: 17}` | set `sort_order` | sender is topic origin |
| `flag.created` | `{reviewable_ref: {origin, id}, post: {ref}, flag_type: "spam"\|"inappropriate"\|"off_topic"\|"illegal"\|"notify_moderators"\|"other", message?, flagger: author}` | create `ReviewableFlaggedPost` + score, mapping row | post mirrored |
| `flag.resolved` | `{reviewable_ref, outcome: "agreed"\|"disagreed"\|"ignored", resolved_by: {username, site_title}}` | transition local reviewable, history note | mapping exists |
| `bridge.proposed` | `{bridge: {uuid, proposer_category: {id,name}, target_category_id, direction}}` | create bridge `proposed`, `proposed_by_side: partner` | target category offered |
| `bridge.accepted` / `bridge.declined` / `bridge.paused` / `bridge.resumed` / `bridge.removed` | `{bridge: {uuid}}` | state transition (data-model §3) | bridge exists on link |
| `author.moderator_changed` | `{author, moderates_bridge: bool}` | update partner moderators (FR-030) | bridge exists |
| `link.removed` | `{}` | link → removed (FR-037) | — |

Unknown events → delivery `rejected` with `unknown_event` (forward compatibility, no error to sender).

Content constraints at receiver: `raw` ≤ `max_post_length` and passes blocked watched words (else `rejected` + warning, FR-022); `title` validated by topic title length rules; tags are applied only if they already exist locally and are allowed in the target category (partners never create tags); `created_at` clamped to `[bridge.accepted_at − 10 years, now]` for snapshot, `now` for live events.

### 5.3 Direction enforcement

Sender: never builds content events for a bridge whose local direction is `receive_only`. Receiver: rejects content events for a bridge whose local direction is `send_only` (FR-011). Control events always allowed.

## 6. Offered categories — `GET /community-links/v1/offered-categories`

Signed (§4). Response `200`:

```json
{ "categories": [ { "id": 7, "name": "Hardware", "slug": "hardware", "parent_path": ["Products"], "public": true, "bridged": false } ] }
```

Only categories with `community_links_offerable = true` and no live bridge.

## 7. Control — `POST /community-links/v1/control`

Signed (§4), synchronous; used where both sides must agree immediately.

| `action` | Body | Effect |
|---|---|---|
| `rotate_secret` | `{"action":"rotate_secret","new_secret":"<b64>"}` signed with **current** secret | receiver sets `previous_secret = secret`, `secret = new`, `secret_rotated_at = now`; `200`. Initiator commits only on `200`. |

## 8. Sender retry policy

Retry on network error, `5xx`, `429`, `503`: back-off `min(6 h, 1 min × 2^(attempt−1))` with ±10 % jitter, give up 7 days after `queued_at` → `failed`. `410 link_gone` → link removed locally; `410 bridge_gone` → bridge removed locally. `401 stale` → one immediate re-sign/retry, then normal back-off. Other `4xx` → `failed` with body as `last_error`.
