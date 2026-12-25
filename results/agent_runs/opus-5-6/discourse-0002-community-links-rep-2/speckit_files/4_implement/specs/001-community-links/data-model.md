# Data Model: Community Links

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

All tables are prefixed `community_links_` and live in the plugin's `db/migrate`. Ids and foreign ids are `bigint`; all tables have timestamps. "Site id" is a UUID. Enums are integers. No existing table is altered.

## Relationships

```text
Link 1─* Host            Link 1─* Secret          Link 0..1─1 Invitation
Link 1─* Bridge 1─* BridgeCategory
Link 1─* RemoteUser 0..1─1 AccountConnection
Bridge 1─* PartnerModerator *─1 RemoteUser
Bridge 1─* SharedTopic 1─* SharedPost 1─* SharedFile
Link 1─* OutboundChange  Link 1─* InboundChange
```

## Link (`links`)

| Field | Notes |
|-------|-------|
| `uuid` | Shared by both sites; unique |
| `partner_site_id`, `partner_url` | Fixed once set. A refresh never changes them (FR-011) |
| `partner_title`, `partner_logo_upload_id`, `partner_protocol_version` | Untrusted; refreshed daily |
| `handle` | Lowercase letters and digits, 2 to 8 characters; unique among links not removed |
| `status` | `pending`, `active`, `removed` |
| `error_state` | null, `secret_unreadable`, `identity_mismatch`, `rekeying`, `unsupported_version` |
| `last_sent_at`, `last_received_at` | Last success each way (FR-009) |
| `next_attempt_at`, `failure_count` | Link-wide back-off |
| `refreshed_at`, `removed_at`, `removed_by` (`local`, `partner`), `created_by_id` | |

Unique: `partner_site_id` where status is not `removed` (FR-006).

```text
pending ──handshake done──▶ active ──either admin, notice, or link_ended──▶ removed (final)
   └──cancelled or expired──▶ removed
```

The maximum number of links is checked under an advisory lock, counting pending and active.

## Invitation (`invitations`)

`link_id`, `uuid` (unique), `partner_url` (address it was issued for), `encrypted_proof_key`, `expires_at` (7 days), `status`: `pending → accepting → used`, or `expired`, `cancelled`. `accepting` returns to `pending` after 10 minutes if the callback fails. The code itself is never stored.

## Secret (`secrets`)

`link_id`, `key_id`, `encrypted_secret`, `status` (`current`, `previous`, `pending`), `expires_at`. At most one of each status per link. `previous` expires after 24 hours or when revoked. All are deleted when a link is fully closed (research R14).

## Host (`hosts`)

`link_id`, `hostname`, `kind` (`site`, `files`), `private_network`, `status` (`allowed`, `awaiting_approval`, `not_permitted`), `allow_http`, `approved_by_id`, `approved_at`, `last_listed_at`. Unique: link and hostname.

- A public host becomes `allowed` when listed. A private one starts as `awaiting_approval`.
- A host that was public and now resolves privately returns to `awaiting_approval`.
- `allow_http` is only valid on an approved private host (FR-016).
- The stored status is for display and approval; `AddressPolicy` still checks every connection.

## Bridge (`bridges`)

| Field | Notes |
|-------|-------|
| `uuid`, `link_id` | |
| `category_id` | Local category |
| `partner_category_id`, `partner_category_name` | |
| `direction` | `two_way`, `receive_only`, `send_only`, from this site's view |
| `status` | `proposed`, `active`, `paused`, `declined`, `removed` |
| `pause_reason`, `paused_by` | `manager`, `partner`, `audience_narrowed` |
| `agreed_audience` | jsonb: `everyone`, `login_required`, `group_ids` |
| `partner_audience` | jsonb summary shown before agreeing |
| `terms_version`, `pending_terms` | New direction or included subcategories, until both agree |
| `allow_partner_moderation` | This site's choice; default true |
| `partner_allows_moderation` | The other site's choice |
| `backfill` | `all`, `open_only`, `none` |
| `partner_mods_group_id` | |
| `proposed_by_id`, `accepted_by_id`, `activated_at`, `removed_at` | |

```text
proposed ──accepted──▶ active ◀──resume──▶ paused
    └─declined               └──────────────┴──▶ removed (final)
```

Rules: the category, its parents and its subcategories may not be covered by another bridge that is `proposed`, `active` or `paused` (FR-024), checked under an advisory lock. A resume after `audience_narrowed` requires a local manager's confirmation and stores the new audience. Changed terms do not apply until both sides agree; the old terms continue.

## BridgeCategory (`bridge_categories`)

`bridge_id`, `category_id`, `partner_category_id`, `explicitly_included`, `included_by_id`, `created_by_link`. Unique: bridge and `partner_category_id`; bridge and `category_id`. Maximum 50 `created_by_link` per bridge (FR-022). A subcategory with a narrower audience and no explicit inclusion is simply absent.

## OfferedCategory (`offered_categories`)

`category_id` (unique), `offered_by_id`. Only needed for categories not readable by everyone (FR-018).

## RemoteUser (`remote_users`)

`link_id`, `remote_id`, `username`, `name`, `avatar_ref`, `shadow_user_id` (unique when present), `anonymized_at`. Unique: link and `remote_id`. No email field exists, and an unexpected one in a payload is ignored (FR-044).

## AccountConnection (`account_connections`)

`link_id`, `user_id`, `remote_user_id`, `status`, `token_digest`, `session_digest`, `expires_at`, `connected_at`, `ended_at`.

```text
started ──confirmed on partner──▶ confirmed ──same session returns──▶ active ──▶ ended
```

Unique where `active`: link and `user_id`; link and `remote_user_id`. A shadow account cannot be connected.

**Whose account a post belongs to**: the connected member if active and able to read the local category; otherwise the shadow account. A suspended or silenced connected member's post is refused, **not** moved to the shadow account (US7 scenario 3).

## PartnerModerator (`partner_moderators`)

`bridge_id`, `remote_user_id`, `confirmed_at`. Unique: bridge and remote user. Effective only when the bridge is active, two-way and allows partner moderation, and `confirmed_at` is within 48 hours. Acting directly on this site also needs category group moderation to be on; turning it off does not pause the bridge.

## SharedTopic (`topics`)

| Field | Notes |
|-------|-------|
| `bridge_id`, `topic_id` | `topic_id` unique |
| `home_site_id`, `home_topic_id` | Unique together |
| `status` | `active`, `stopped`, `ended` |
| `stopped_at`, `stop_reason` | Reason is never shown to the partner |
| `field_versions` | jsonb: per field, time and site of last change (research R7) |
| `title_withheld` | |

`active ⇄ stopped` on leaving and rejoining the permitted audience; either becomes `ended` with the bridge or link.

## SharedPost (`posts`)

| Field | Notes |
|-------|-------|
| `shared_topic_id`, `post_id` | `post_id` unique when present |
| `home_site_id`, `home_post_id` | Unique together: a post is created at most once |
| `remote_user_id` | For posts from the partner |
| `synced_version` | Last home version applied or sent |
| `withheld`, `text_withheld` | Research R6 |
| `edited_locally_at` | Set by a local edit to a partner's post; later partner text is ignored |
| `via_connected_account` | For metrics |

For posts moved by `PostMover`, rows follow the `post_moved` and `first_post_moved` events (the first post gets a new id). The destination topic is then judged as in FR-031.

## SharedFile (`files`)

`shared_post_id`, `file_ref`, `filename`, `size`, `upload_id`, `status` (`waiting`, `copied`, `failed`, `awaiting_host`), `failure_reason`, `placeholder`. Unique: shared post and `file_ref`. `awaiting_host` files are retried when a host is approved.

## OutboundChange (`outbound_changes`)

`uuid`, `link_id`, `bridge_id`, `topic_key`, `kind`, `target_type`, `target_id`, `details` (jsonb: ids, flags and times only), `backfill`, `occurred_at`, `status` (`waiting`, `sent`, `dropped`, `failed`), `attempts`, `reason`, `sent_at`.

Never contains post text. Index: link and id where `waiting`. `dropped` means the content was no longer eligible.

## InboundChange (`inbound_changes`)

`uuid`, `link_id`, `bridge_id`, `topic_key`, `kind`, `payload` (jsonb), `occurred_at`, `received_at`, `status` (`waiting`, `applied`, `refused`, `failed`), `reason`, `applied_at`. Unique: link and `uuid`.

`payload` is set to null in the same transaction that records any final status, and whenever the link is removed.

Both change tables are pruned after 30 days. Pruning must not run earlier than the 7-day age limit, or a replay could be applied twice. Activity figures are read from these tables; their `reason` is always one of a fixed list, never text from the partner or from a network error.

## Site identity

`PluginStore` (`discourse-community-links`): `site_id`, `site_url`. Created when the feature is first enabled. A mismatch between `site_url` and the current address stops all link traffic.

## Settings

| Setting | Default | Notes |
|---------|---------|-------|
| `community_links_enabled` | false | client; validator requires `enable_category_group_moderation` and says how to turn it on |
| `community_links_max_links` | 10 | min 1 |
| `community_links_backfill_topics` | 30 | min 0, max 500 |
| `community_links_upload_max_size_mb` | 25 | min 1, max 100 |
| `community_links_permitted_private_ranges` | empty | **GlobalSetting**, operator only |

## Changes to existing content

| Event | Effect |
|-------|--------|
| Local category deleted | Its bridge is removed |
| Topic deleted for good at home | Copy is erased |
| Topic deleted for good on the other site | Our original is unaffected (FR-056) |
| Local user deleted or anonymized | Connection ends; the partner anonymizes the shadow account |
| Partner-mods group altered outside the plugin | Rebuilt from `partner_moderators`; no effect on powers |
