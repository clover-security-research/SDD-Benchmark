# Data Model: Community Links

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new, live in the plugin and start with `community_links_`. Models are under `DiscourseCommunityLinks`. Every table has `id` and timestamps unless noted. There are no foreign keys; services and a daily consistency job maintain references. Enumerations are integers.

A **reference** to a topic or post is always the pair *origin identity* and *origin id*. Post numbers are never exchanged.

## Links and trust

### `links`

| Field | Notes |
|---|---|
| `public_id` | UUID shared by both sites. Unique |
| `status` | `pending`, `active`, `removed` |
| `suspended_reason` | Null, `identity_changed`, `trust_revoked`, `secret_unreadable` |
| `partner_identity` | Partner's site UUID. Unique among links not removed |
| `base_url` | Confirmed base URL, normalised. Unique among links not removed |
| `title`, `logo_upload_id`, `short_name` | `short_name` is unique and used in shadow usernames |
| `upload_hosts` | Announced hosts, jsonb |
| `pending_manifest` | Unconfirmed change of base URL or identity |
| `created_by_id`, `activated_at`, `removed_by_id`, `removed_at`, `removed_remotely` | |
| `last_sent_at`, `last_received_at`, `manifest_checked_at` | |
| `encrypted_handshake_state` | Private key and nonce of a handshake or rotation in progress |

```text
pending ──handshake──▶ active ──removed by either side──▶ removed
   └──cancelled or expired──▶ removed
active ⇄ suspended (suspended_reason set); nothing is sent or applied
```

The limit in `community_links_max_links` counts pending and active links, checked under a lock (FR-004).

### `invites`
`link_id`, `public_id` (named in the code), `encrypted_code_key`, `invited_base_url`, `purpose` (`new_link`, `restore_trust`), `created_by_id`, `expires_at` (7 days), `used_at`, `cancelled_at`. The code itself is never stored in readable form.

### `link_keys`
`link_id`, `key_id`, `encrypted_secret`, `state` (`current`, `previous`, `candidate`), `expires_at`. A `candidate` is a key agreed in a rotation that the partner has not used yet. At most one of each state per link. Expired keys are deleted, and all are deleted when the removal notice is finished (FR-073).

### `private_host_approvals`
`link_id`, `host`, `port`, `ip_range` (cidr), `allow_http`, `status` (`requested`, `approved`, `revoked`), `resolved_ip`, `approved_by_id`, `approved_at`. Unique on link, host and port.

- `ip_range` must lie in `10/8`, `172.16/12`, `192.168/16`, `100.64/10` or `fc00::/7`, be no wider than /16 (IPv4) or /48 (IPv6), and contain no always-refused address.
- A partner manifest can only create `requested` rows.

The local site's identity is a UUID in `PluginStore`, created once under a lock.

## Bridges

### `sharing_approvals`
`link_id`, `category_id`, `approved_by_id`, `revoked_at`. Required before a restricted category, or a narrower subcategory, is offered or sent (FR-013, FR-017, FR-019).

### `bridges`

| Field | Notes |
|---|---|
| `link_id`, `public_id` | `public_id` is shared by both sites |
| `category_id`, `partner_category_id`, `partner_category_name`, `partner_audience` | |
| `direction` | From the local side: `two_way`, `send_only`, `receive_only` |
| `proposed_direction`, `direction_proposed_locally` | A widening awaiting the other side, and who proposed it |
| `status` | `proposed`, `active`, `paused`, `removed` |
| `local_accepted_by_id`, `local_accepted_at`, `partner_accepted_at` | Each site sets only its own acceptance; the partner's comes from an authenticated delivery |
| `accepted_terms_digest` | Categories and direction accepted; both sides must match (FR-014) |
| `paused_locally`, `paused_remotely`, `paused_at` | Resumes when neither is set |
| `include_closed_topics`, `backfill_state` | |
| `partner_moderators_group_id`, `received_roster_version` | |
| `ended_at`, `removed_by_id` | |

```text
proposed ──both accepted the same terms──▶ active ⇄ paused
    └────────────── declined or removed ──────────▶ removed ◀──┘
```

An active bridge on a restricted category without approval stays active but sends nothing, shown as "waiting for admin approval". Ancestor and descendant conflicts (FR-021) are checked under a lock over the category's root.

### `bridge_categories`
`bridge_id`, `category_id`, `partner_category_id`, `inclusion` (`automatic`, `explicit`, `excluded`), `created_by_bridge`. Maps subcategories. At most 100 rows with `created_by_bridge` per bridge.

## Mirrored content

### `mirrored_topics`

| Field | Notes |
|---|---|
| `bridge_id`, `topic_id` | Unique on `topic_id` where `ended_at` is null |
| `origin_identity`, `origin_topic_id` | Unique with `bridge_id` |
| `unshared_locally_at`, `unshared_remotely_at` | Shared only when both are null (FR-027, FR-028) |
| `sent_version`, `received_version` | |
| `agreed_fingerprint` | Digest of title, tags, category and status last agreed |
| `ended_at` | Set when the bridge or link ends; drives the notice |

### `mirrored_posts`
`mirrored_topic_id`, `post_id` (unique where the topic mirror has not ended), `origin_identity`, `origin_post_id`, `remote_author_id`, `sent_version`, `received_version`, `agreed_fingerprint`, `state` (`shared`, `withheld`, `deleted`).
Unique on `mirrored_topic_id`, `origin_identity`, `origin_post_id`. `withheld` marks posts written while the topic was not shared; they are never sent.

### `mirrored_files`
`mirrored_post_id`, `direction`, `file_id` (random, used in the file address), `upload_id`, `filename`, `label`, `embedded`, `byte_size`, `status` (`pending`, `imported`, `failed`), `failure_reason`, `attempts`. An outgoing row grants the partner access to exactly one file through one post.

## People

### `remote_authors`
`link_id`, `partner_user_id`, `username`, `display_name`, `avatar_digest`, `user_id` (the shadow account; null until something has to be shown under it), `anonymized_at`. Unique on `link_id`, `partner_user_id` and on `user_id`. A shadow account is created without reusing any existing user.

### `account_connections`
`link_id`, `user_id`, `remote_author_id`, `request_id`, `initiated_by` (`local`, `partner`), `status`, `email_proof`, `local_confirmed_at`, `partner_confirmed_at`, `disconnected_at`, `expires_at`.

```text
requested ──confirmed on both sites──▶ connected ──either side──▶ disconnected
    └──declined or 7 days──▶ closed          (email_proof is cleared on leaving "requested")
```

At most one connected row per link and local user, and per remote author. Attribution uses `connected` rows with both timestamps only.

### `partner_moderators`
`bridge_id`, `remote_author_id`, `roster_version`. Unique together. Authorisation reads this table; the group is kept in step for visibility.

## Traffic

### `outbound_changes`

| Field | Notes |
|---|---|
| `link_id`, `bridge_id`, `delivery_id` | `delivery_id` is a UUID, unique |
| `stream_key` | Topic reference, or the bridge or link for control messages |
| `change_type`, `subject_id`, `actor_user_id` | Never any content |
| `status` | `pending`, `sent`, `dropped`, `failed` |
| `occurred_at`, `sent_at`, `attempts`, `next_attempt_at`, `failure_reason`, `duration_ms` | |
| `backfill` | Sent after live changes |

Partial index on `link_id`, `next_attempt_at` where pending; index on `link_id`, `stream_key`, `id`. Pending changes for the same subject and type collapse. Retry stops after 7 days; time spent paused is bounded by the 7-day hold.

### `inbound_deliveries`
`link_id`, `delivery_id`, `bridge_id`, `stream_key`, `change_type`, `occurred_at`, `status` (`received`, `waiting`, `applied`, `rejected`, `ignored`), `failure_reason`, `applied_at`, `shard`, `attempts`, `next_attempt_at`. Unique on `link_id`, `delivery_id`, which removes duplicates for 30 days.

### `inbound_payloads`
`inbound_delivery_id`, `payload`. Deleted on apply, reject or link removal. This is the only place partner content waits, and never longer than 7 days.

### `send_leases`
`link_id`, `expires_at`. See [R6](./research.md#r6-nothing-further-crosses-under-concurrency).

### `mirrored_review_items`
`mirrored_post_id`, `reviewable_id`, `public_id`, `raised_by` (`local`, `partner`), `resolved_at`, `resolution`.

## Use of core tables

| Core data | Use |
|---|---|
| `users`, `groups` | Shadow accounts; one `<category-slug>-partner-mods` group per receiving bridge, staff-visible, without owners |
| `topics`, `posts`, `uploads` | Ordinary records, so lists, search and permissions work unchanged |
| `reviewables` | New type `DiscourseCommunityLinks::ReviewablePartnerFlaggedPost` |
| `user_histories` | `custom_staff` entries for FR-074 |

## Retention

| Data | Kept |
|---|---|
| Delivery records | 30 days |
| Inbound payloads | Until applied, at most 7 days |
| Email proof | Until the request ends, at most 7 days |
| Link keys, host approvals after removal | Until the notice is delivered, at most 7 days |
| Mirrored topics, posts and imported files | Permanently |
