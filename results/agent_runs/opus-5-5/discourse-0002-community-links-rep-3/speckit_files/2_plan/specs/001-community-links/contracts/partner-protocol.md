# Contract: Site-to-site partner protocol (v1)

**Feature**: `001-community-links` | See [research.md](../research.md) R3–R9, R17 and [data-model.md](../data-model.md).

This is the wire contract between two Discourse sites running the plugin. All URLs are relative to the partner's `base_url`, which is always `https://<host>` on port 443. All bodies are `application/json; charset=utf-8` and at most 1 MB.

## Transport rules (both directions)

- HTTPS with certificate and hostname verification (FR-005). The sender uses `FinalDestination::FaradayAdapter` and validates the URL with `FinalDestination.new(url).validate_uri` before every request. Redirects on API calls are **not followed**: a 3xx response is treated as a failure.
- Timeouts: 5 s open, 15 s total.
- If the feature is disabled on the receiver, or category group moderation is off, every endpoint below except the manifest returns `503 {"error":"feature_unavailable"}`. The manifest returns 404.

## Signed requests

Every endpoint marked **signed** requires these headers:

| Header | Value |
|---|---|
| `Discourse-Community-Link` | Sender's `site_id` (UUID) |
| `Discourse-Community-Link-Timestamp` | Unix seconds |
| `Discourse-Community-Link-Signature` | `v1=` + hex `HMAC-SHA256(secret, "#{ts}.#{METHOD}.#{path}.#{hex sha256(body)}")` |

Verification order (the first failure stops processing):

1. Feature enabled.
2. A link exists with `partner_site_id = header`. Otherwise `401 {"error":"unknown_link"}`.
3. Link `status = removed` → `404 {"error":"link_gone"}`, whatever timestamp is claimed. The only exception is `DELETE /community-links/link`, which answers `200` idempotently. Link `status = pending` → `401`.
4. `|now - ts| ≤ 300 s`. Otherwise `401 {"error":"stale"}`.
5. The signature matches the current secret, or the previous secret while `rotated_at > now - 24h`. The comparison is constant-time. Otherwise `401 {"error":"bad_signature"}`.
6. Per-link rate limit (`community_links_inbound_rate_limit_per_minute`). Otherwise `429` with `Retry-After`.

Error body shape: `{"error": "<code>", "message": "<english text, informational>"}`.

---

## 1. Manifest — `GET /.well-known/community-links.json` (public)

`Cache-Control: public, max-age=300` (FR-009).

```json
{
  "protocol_version": 1,
  "site_id": "7d1c…-uuid",
  "title": "Northwind Community",
  "base_url": "https://community.northwind.example",
  "logo_url": "https://cdn.northwind.example/uploads/logo.png",
  "upload_hosts": ["cdn.northwind.example"],
  "offered_categories_url": "/community-links/offered-categories"
}
```

The consumer accepts announced `upload_hosts` that resolve to public addresses. A host that resolves to an internal address is stored as pending admin approval (FR-031).

## 2. Handshake — `POST /community-links/handshake` (authenticated by link code)

Called by the accepting site B on the inviting site A.

Request:

```json
{
  "protocol_version": 1,
  "invitation_id": 42,
  "nonce": "<base64url 32 bytes from code>",
  "site_id": "<B site_id>",
  "base_url": "https://b.example",
  "display_name": "Lumen",
  "public_key": "<base64 X25519 public key>"
}
```

A then:

1. Locks the invitation, compares `sha256(nonce)` with the stored digest in constant time, and requires `used_at IS NULL` and `expires_at > now`.
2. Fetches B's manifest from `base_url` and requires `manifest.site_id == site_id` and `manifest.base_url == base_url`.
3. Marks the invitation used.
4. Derives the secret (research R4) and activates the link.

| Response | Meaning |
|---|---|
| `200 {"site_id","public_key","title","base_url","logo_url","handle_suggestion"}` | Link active on A; B derives the secret and stores its link as active |
| `410 {"error":"code_expired"}` / `409 {"error":"code_used"}` / `401 {"error":"code_invalid"}` | Nothing is stored on either side (US1 AS4) |
| `422 {"error":"limit_reached"}` | A has reached the maximum number of links |
| `422 {"error":"manifest_mismatch"}` | B's base URL does not serve the claimed `site_id` |

## 3. Rotate secret — `POST /community-links/rotate` (signed, current secret)

Request: `{"public_key": "<new X25519 pub>"}` → Response: `200 {"public_key": "<partner new pub>"}`. Both sides derive the new secret with salt = `sha256(both public keys)` and move the old secret to `previous` (FR-006).

## 4. Remove link — `DELETE /community-links/link` (signed)

Request: `{"removed_at": "<iso8601>"}`. The receiver marks the link and all its bridges removed, cancels its outbound queue, sets `shared_until` on mirrored topics, wipes the secret, and logs the action as performed by the system on the partner's behalf (US5). Response: `200 {}`. The call is idempotent.

## 5. Offered categories — `GET /community-links/offered-categories` (signed)

Response `200`:

```json
{ "categories": [ { "id": 12, "name": "Product help", "slug": "product-help", "parent_id": null, "color": "0088CC", "description_excerpt": "…" } ] }
```

The list contains only categories visible to anonymous users on the responding site (FR-011).

## 6. Bridges (signed)

| Method & path | Body | Effect |
|---|---|---|
| `POST /community-links/bridges` | `{"uuid","proposer_category":{"id","name"},"target_category_id","direction":"two_way|send_only|receive_only"}` | Creates a `proposed` bridge on the receiver with the **inverted** direction. `target_category_id` must be an offered category. Otherwise `422 {"error":"category_not_offered"}` |
| `POST /community-links/bridges/:uuid/accept` | `{}` | Proposer's bridge becomes `active`; both sides start the backfill |
| `PUT /community-links/bridges/:uuid` | `{"status":"paused|active"}` | Pause or resume |
| `DELETE /community-links/bridges/:uuid` | `{}` | Remove |

Unknown or removed bridge → `404 {"error":"bridge_gone"}`, after which the sender marks the bridge removed locally.

## 7. Deliveries — `POST /community-links/deliveries` (signed)

Request (batch, at most 50, in the sender's queue order):

```json
{
  "deliveries": [
    {
      "id": "c0a8…-uuid",
      "bridge": "b-uuid",
      "event": "post_created",
      "topic_key": "<origin site_id>:<origin topic id>",
      "sequence": 7,
      "queued_at": "2026-12-12T10:00:00Z",
      "data": { }
    }
  ]
}
```

Response `202`:

```json
{ "results": [ { "id": "c0a8…", "status": "accepted|duplicate|refused", "error": "bridge_gone|direction|..." } ] }
```

- `accepted` means stored for asynchronous application. The final outcome is visible only on the receiver's activity page.
- `refused` is final, and the sender marks the row `failed` with the error. `bridge_gone` also marks the bridge removed.
- `429` or `5xx` for the whole batch → the sender retries with backoff (1 min → 6 h, for up to 7 days).
- A bridge that is `paused` on the receiver → `refused` with `bridge_paused`. The sender keeps the row queued, because pausing is mirrored to both sides, so this only happens during a race.

### Common objects

```jsonc
// TopicRef / PostRef — always expressed from the ORIGIN site's perspective
{ "origin": "sender|receiver", "topic_id": 123 }            // TopicRef
{ "origin": "sender|receiver", "post_id": 456 }             // PostRef
// Author
{ "user_id": 9, "username": "maya", "name": "Maya R.", "avatar_url": "https://…", "profile_url": "https://…/u/maya",
  "email_key": "<hex HMAC, only if primary email verified>", "is_moderator": true }
// Upload
{ "url": "https://cdn.a.example/original/1X/abc.png", "sha1": "abc…", "original_filename": "x.png", "filesize": 12345 }
```

`origin: "receiver"` means "a topic or post that **you** sent me earlier on this bridge". The receiver resolves it **only** through its own `community_link_topics` / `community_link_posts` rows for this bridge, where the origin is local. A bare local id is never used (FR-021).

### Events (`event` → `data`)

| Event | `data` | Receiver behaviour |
|---|---|---|
| `topic_created` | `{topic:{origin:"sender",topic_id}, title, raw, tags:[], category_path:["sub-slug"], author, created_at, uploads:[], first_post_id}` | Create the local copy and the mapping rows (FR-014, FR-019) |
| `post_created` | `{topic:TopicRef, post_id, reply_to:PostRef?, raw, author, created_at, uploads:[]}` | Append a reply; retry if the parent or an earlier sequence is missing (FR-026, FR-027) |
| `post_edited` | `{post:PostRef, raw?, title?, tags?, category_path?, editor:Author, edit_reason?, uploads:[]}` | Revise the post or topic |
| `topic_status` | `{topic:TopicRef, status:"closed|pinned|visible|archived", enabled:bool, until?, actor:Author}` | `TopicStatusUpdater` as the actor's mapped identity |
| `post_deleted` / `post_recovered` | `{post:PostRef, actor:Author}` | `PostDestroyer` (a first post deletes or recovers the topic) |
| `topic_moved` | `{topic:TopicRef, category_path:[...], actor:Author}` | Move within the bridged tree |
| `topic_left_tree` | `{topic:TopicRef, actor:Author}` | Close the copy, add a translated notice, set `out_of_tree_at` (FR-028) |
| `topic_reentered_tree` | `{topic:TopicRef, category_path, actor}` | Clear `out_of_tree_at` and resume mirroring |
| `flag_created` | `{post:PostRef, reviewable_id, flag_type:"spam|inappropriate|off_topic|illegal|notify_moderators", reason?}` | Create a `ReviewableFlaggedPost` as the system user and store the mapping (FR-041) |
| `flag_resolved` | `{reviewable:{origin, id}, outcome:"agreed|disagreed|ignored"}` | Transition the linked reviewable |

Excluded content is never sent: whispers, hidden posts, small actions, PMs, and content of topics outside the tree (FR-020). If the receiver gets a `data` payload that contains `cooked`, it ignores that field (FR-025).

### Refusal codes (`results[].error`)

`unknown_bridge`, `bridge_gone`, `bridge_paused`, `direction`, `unknown_reference` (FR-021), `pm_reference`, `out_of_tree`, `other_bridge` (FR-016), `blocked_word`, `too_long`, `too_many_mentions` (FR-024), `invalid_payload`.
