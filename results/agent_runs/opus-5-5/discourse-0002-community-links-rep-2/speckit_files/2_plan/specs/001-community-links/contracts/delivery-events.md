# Contract: Delivery events (inbox payloads)

The envelope is in [federation-protocol.md §3](./federation-protocol.md#3-post-community-linksinbox-hmac-signed). All references to content use **origin references**: `{"site_id": "<origin site id>", "id": <id on that site>}`. The receiver resolves them **only** through its mapping tables for the same bridge (research R-06). A reference whose `site_id` is the receiver's own id is accepted only if that local topic or post is mirrored on this bridge and is inside its tree.

## Shared objects

**Author block**. Everything in it is an untrusted claim.

```json
{
  "remote_user_id": 381,
  "username": "maya",                 // ≤ 60, sanitised to username charset for the shadow username
  "name": "Maya Okafor",              // ≤ 255, plain text
  "avatar_url": "https://…/user_avatar/…/maya/240/…png",  // fetched only from allowed hosts
  "profile_url_path": "/u/maya",       // path only; joined with link base_url locally
  "moderator": false,                  // partner-mod claim (FR-033)
  "email_suggestion_hmac": "…"         // present only if the user opted in (FR-031); suggestion only
}
```

**Post body**

```json
{
  "ref": {"site_id": "c1f0…", "id": 99120},
  "reply_to": {"site_id": "…", "id": 99101},   // optional
  "author": { },
  "raw": "markdown ≤ max_post_length",
  "upload_urls": ["https://cdn.northwind.example/original/1X/abc.png"],  // absolute; subset referenced in raw
  "created_at": "…",                     // display only (post created_at); clamped to ≤ now
  "revision": 1
}
```

Keys named `cooked`, `html` or `cooked_html` anywhere in a payload make the delivery invalid (FR-021).

## Link-level events (no `bridge_uuid`)

| Event | Payload | Receiver effect |
|---|---|---|
| `link_confirmed` | `{}` | Inviter: `awaiting_confirmation → active` |
| `link_removed` | `{"removed_at": "…"}` | Local link removal cascade (no echo) |
| `secret_rotation_offer` | `{"public_key", "nonce"}` | Respond with `secret_rotation_accept` and switch after the ack |
| `secret_rotation_accept` | `{"public_key", "nonce"}` | Both sides: `previous = current; current = new; rotated_at = now` |
| `account_link_confirm` | `{"challenge", "remote_user": author block}` | Confirms a pending AccountLink (constant-time challenge match) |
| `account_link_revoked` | `{"remote_user_id"}` | Revokes the confirmed AccountLink; reattributes to a shadow user going forward |
| `manifest_changed` | `{}` | Triggers `RefreshManifest` now (hosts are still subject to approval rules) |

## Bridge control events

| Event | Payload | Receiver effect |
|---|---|---|
| `bridge_proposed` | `{"bridge_uuid", "proposer_category": {"id","name","slug"}, "target_category_id", "direction"}` | Creates `proposed_in` (the direction is inverted locally). `target_category_id` must be one we offer; otherwise `422` |
| `bridge_accepted` | `{}` | `proposed_out → active`; creates the partner-mods group; backfill |
| `bridge_declined` / `bridge_removed` | `{}` | → `removed`, `ended_at = now`, cancel the outbox |
| `bridge_paused` / `bridge_resumed` | `{}` | `active ⇄ paused` (`paused_by = partner`) |

## Content events (require an active bridge and the receive direction)

| Event | Payload | Receiver rules |
|---|---|---|
| `topic_created` | `{"topic": {"ref","title","tags":[],"category_path":[{"name","slug"}],"closed","pinned","visible","archived"}, "first_post": post body}` | The origin `site_id` must be the partner's. Creates the topic and a `mirrored_topics` row (`origin: partner`). Path and cap rules apply (research R-06) |
| `post_created` | `{"topic_ref", "post": post body}` | `topic_ref` must resolve on this bridge with `in_tree`; otherwise `waiting_parent` retry (10 × 30 s) and then fail; never starts tracking |
| `post_edited` | `{"post": post body, "title"?, "tags"?, "category_path"?}` | The target must be `origin: partner` (FR-017); stale `revision` is ignored |
| `post_deleted` / `post_recovered` | `{"post_ref", "actor": author block}` | Partner-origin post: allowed. Local-origin post: only as moderation (below) |
| `topic_status` | `{"topic_ref", "status": "closed"\|"pinned"\|"visible"\|"archived", "enabled": bool, "actor": author block}` | Moderation rules |
| `topic_moved` | `{"topic_ref", "category_path", "actor"}` | Moderation rules; the destination must stay inside the tree |
| `topic_moved_out` | `{"topic_ref"}` | Sets `in_tree = false` on our copy of a partner-origin topic; further partner content for it is rejected until `topic_moved_in` |
| `topic_moved_in` | `{"topic_ref", "topic": {title, tags, status flags}}` | Sets `in_tree = true`; applies the current title and status |
| `flag_created` | `{"post_ref", "flag_type": "spam"\|"inappropriate"\|"off_topic"\|"illegal"\|"notify_moderators", "message"?, "flagger": author block, "review_ref"}` | Creates a `ReviewableFlaggedPost` on the local copy + `mirrored_reviews` |
| `review_resolved` | `{"review_ref", "outcome": "agreed"\|"disagreed"\|"ignored", "actor"}` | Resolves only the reviewable mapped through `mirrored_reviews` on this bridge: `agreed` → `agree_and_keep`, `disagreed` → `disagree`, `ignored` → `ignore_and_do_nothing`. Post deletion travels separately as `post_deleted` |

### Moderation rules (FR-033, FR-034)

These apply to `post_deleted`/`post_recovered` on local-origin posts, and to all of `topic_status` and `topic_moved`.
1. The target resolves on this bridge and is `in_tree`.
2. `actor` resolves through `ResolveAuthor` to a user who is a member of `bridge.partner_mods_group`.
3. The action is performed *as that user* through core services, so Guardian limits it to category-group moderation of the target's category.
4. `pinned` means pinned within the category only. `pinned_globally` is never accepted.

Any failure rejects the delivery, and nothing changes.

## Events this side never emits

Whispers, hidden posts, small-action and moderator-action posts, PM topics, likes, reactions, polls and solved status (FR-014, scope). The outbound visibility filter is the source of truth. Receivers must also reject a `post_created` whose payload claims any `post_type` other than regular.
