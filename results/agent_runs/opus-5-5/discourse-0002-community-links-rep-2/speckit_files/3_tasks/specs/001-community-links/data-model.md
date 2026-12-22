# Data Model: Community Links

**Feature**: `001-community-links` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the plugin, are created by migrations in `plugins/discourse-community-links/db/migrate`, and are prefixed `discourse_community_links_`. The short names below drop that prefix. Index names are given explicitly so they stay under PostgreSQL's 63-character limit (`.skills/discourse-migration`). Timestamps (`created_at`, `updated_at`) are on every table unless noted. Enum-like columns are integers backed by `Enum` classes on the model, following core convention.

## Entity overview

```text
Link 1───* Bridge 1───* BridgeIncludedCategory
 │            │ 1───* MirroredTopic 1───* MirroredPost
 │            │ 1───* PartnerModRequest
 │            │ 1───* MirroredReview
 │            │ 1───1 Group (partner-mods, core)
 │            └──── Category (core, bridged)
 ├──* RemoteUser ───1 User (core: shadow or linked local)
 ├──* AccountLink ──1 User (core)
 ├──* PrivateHostApproval
 ├──* Delivery
 └──* TopicSequence (per bridge × topic key)
```

---

## Link (`links`)

A trust relationship with one partner site.

| Field | Type | Rules |
|---|---|---|
| id | bigint PK | |
| uuid | uuid, not null, unique | Public identifier used in protocol headers; generated locally by the inviter, adopted by the acceptor |
| status | int, not null | `pending`(0), `awaiting_confirmation`(1), `active`(2), `removed`(3) |
| role | int, not null | `inviter`(0) / `acceptor`(1) |
| partner_site_id | string(64), null until handshake | From the partner manifest; immutable once set |
| partner_title | string(255), not null | Invite: admin-entered display name; replaced by the manifest title after the handshake; refreshed daily |
| partner_base_url | string(1000), not null | `https://` only; normalised (no path or trailing slash); unique among non-removed links |
| partner_logo_url | string(1000) | Shown only through the local image proxy |
| partner_protocol_version | int | Must be compatible with `Protocol::VERSION` |
| upload_hosts | string[] default `{}` | From the manifest; lowercase hostnames only, max 20 entries, each ≤ 253 chars |
| handle | string(10), not null | `/\A[a-z0-9]{2,10}\z/`, unique per site among non-removed links |
| code_digest | string(64) | SHA-256 hex of the code token; nulled once used |
| code_expires_at | datetime | created_at + 7 days |
| code_used_at | datetime | Set once; single use |
| secret_ciphertext | text | `SecretBox`-encrypted 32-byte secret; never serialised |
| previous_secret_ciphertext | text | Kept for 24 h after rotation |
| rotated_at | datetime | |
| handshake_private_key_ciphertext | text | Inviter only, during `awaiting_confirmation`; wiped on activation or expiry |
| activated_at, removed_at | datetime | |
| removed_reason | int | `admin`(0), `partner`(1), `gone`(2), `handshake_failed`(3) |
| created_by_id | int FK users | |
| last_success_in_at, last_success_out_at | datetime | Denormalised for the list (FR-005) |

**Indexes**: `uuid` unique; `(handle)` unique `WHERE status <> 3`; `(partner_base_url)` unique `WHERE status <> 3`.

**Validations**: Count of non-removed links ≤ `community_links_max_links` (FR-001). The base URL host is not an IP literal.

**State transitions**:

```text
inviter:  pending ──handshake ok──▶ awaiting_confirmation ──signed link_confirmed──▶ active
          pending ──code expired / admin cancel──▶ removed
          awaiting_confirmation ──10 min timeout──▶ removed(handshake_failed)
acceptor: (no row) ──handshake + confirm ok──▶ active
active ──admin remove / link_removed received / 410 scope=link──▶ removed   (terminal)
```

## PrivateHostApproval (`private_host_approvals`)

Per-link admin approval to reach a host at private addresses (FR-040, FR-041).

| Field | Type | Rules |
|---|---|---|
| link_id | FK links, not null | |
| hostname | string(253), not null | Lowercase; must be the partner base host or in `link.upload_hosts` |
| status | int | `pending`(0), `approved`(1), `revoked`(2) |
| allow_http | boolean default false | FR-039 |
| detected_at | datetime | When the manifest refresh first saw it resolve to a private IP |
| decided_by_id | FK users | |
| decided_at | datetime | |

**Indexes**: `(link_id, hostname)` unique.

**Transitions**: `pending → approved → revoked`, and `pending → revoked`. Each decision is staff-logged (FR-045). Approval never permits loopback, link-local, metadata or `blocked_ip_blocks` addresses (research R-07).

## Bridge (`bridges`)

Ties one local category tree to one partner category.

| Field | Type | Rules |
|---|---|---|
| id | bigint PK | |
| uuid | uuid, unique | Shared by both sides (the proposer generates it) |
| link_id | FK links, not null | |
| category_id | FK categories, not null | Local bridged category |
| partner_category_id | int, not null | Partner's id (an opaque reference, never used locally as a local id) |
| partner_category_name | string(255) | Display only |
| direction | int, not null | `two_way`(0, default), `receive_only`(1), `send_only`(2). Stored from the **local** perspective; the partner stores the inverse |
| status | int, not null | `proposed_out`(0) (we proposed), `proposed_in`(1) (partner proposed), `active`(2), `paused`(3), `removed`(4) |
| paused_by | int | `local`(0) / `partner`(1) |
| partner_mods_group_id | FK groups | Created on activation (FR-032) |
| auto_created_category_count | int default 0 | Cap 50 |
| proposed_by_id, accepted_by_id | FK users | Local user ids, where applicable |
| accepted_at, ended_at | datetime | `ended_at` drives the end-of-sharing notice (FR-043) |

**Indexes**: `uuid` unique; `(link_id, category_id, partner_category_id)` unique `WHERE status <> 4`; `(category_id)`.

**Validations**: Proposing requires `enable_category_group_moderation`, an active link, and `guardian.can_manage_bridge?(category)` (admin, or a member of one of the category's moderation groups). `partner_category_id` must be in the partner's signed offered list at proposal time.

**State transitions**:

```text
proposed_out ──bridge_accepted (signed)──▶ active
proposed_in  ──local manager accepts────▶ active   (sends bridge_accepted)
proposed_*   ──decline / either side removes──▶ removed
active ⇄ paused     (either side's manager; bridge_paused / bridge_resumed)
active|paused ──remove / link removed / 410 scope=bridge──▶ removed (terminal)
```

## BridgeIncludedCategory (`bridge_included_categories`)

Explicit opt-in of a subcategory whose read access is stricter than the bridged category (FR-009).

| Field | Type | Rules |
|---|---|---|
| bridge_id | FK, not null | |
| category_id | FK categories, not null | Must be a descendant of `bridge.category_id` |
| included_by_id | FK users | |

**Index**: `(bridge_id, category_id)` unique.

## MirroredTopic (`mirrored_topics`)

| Field | Type | Rules |
|---|---|---|
| topic_id | FK topics, not null, **unique** | One bridge per topic (FR-011) |
| bridge_id | FK bridges, not null | |
| origin | int | `local`(0) / `partner`(1) |
| origin_site_id | string(64) | Site id of the origin site |
| origin_topic_id | bigint | Topic id on the origin site |
| in_tree | boolean default true | FR-015; set false on a move out |
| partner_topic_id | bigint | The partner's id for its copy (for local-origin topics, learned from the ack) |

**Indexes**: `topic_id` unique; `(bridge_id, origin_site_id, origin_topic_id)` unique (index `cl_mirrored_topics_origin`).

## MirroredPost (`mirrored_posts`)

| Field | Type | Rules |
|---|---|---|
| post_id | FK posts, not null, unique | |
| mirrored_topic_id | FK, not null | |
| bridge_id | FK, not null | Denormalised for scope checks |
| origin | int | `local`(0) / `partner`(1). Partner content edits are only allowed when `partner` (FR-017) |
| origin_site_id | string(64) | |
| origin_post_id | bigint | |
| last_applied_revision | int | Ignores stale edits |

**Indexes**: `post_id` unique; `(bridge_id, origin_site_id, origin_post_id)` unique (`cl_mirrored_posts_origin`).

## TopicSequence (`topic_sequences`)

Per-topic ordering counters (FR-022).

| Field | Type | Rules |
|---|---|---|
| bridge_id | FK | |
| topic_key | string(100) | `"#{origin_site_id}:#{origin_topic_id}"` |
| next_out | bigint default 1 | Next sequence number for outbound events |
| next_in | bigint default 1 | Next expected sequence number for inbound events |

**Index**: `(bridge_id, topic_key)` unique. No timestamps are needed beyond `updated_at`.

## RemoteUser (`remote_users`)

| Field | Type | Rules |
|---|---|---|
| link_id | FK, not null | |
| remote_user_id | bigint, not null | |
| remote_username | string(60) | Latest seen |
| remote_name | string(255) | Latest seen; display only |
| remote_avatar_url | string(1000) | Fetched through `SafeFetcher` |
| user_id | FK users, not null | Shadow user, or a confirmed linked local user |
| kind | int | `shadow`(0) / `linked`(1) |
| last_seen_at | datetime | |
| claimed_moderator | boolean default false | Latest partner claim |

**Indexes**: `(link_id, remote_user_id)` unique; `(user_id)`.

**Rules**:
- `kind = linked` only while a `confirmed` AccountLink exists for `(link, remote_user_id, user_id)`. On revocation it falls back to a shadow user: an existing one is reused or a new one is created.
- Shadow users have `staged = true`, a placeholder `.invalid` email, no password, no email notifications, and cannot be unstaged (research R-08).

## AccountLink (`account_links`)

| Field | Type | Rules |
|---|---|---|
| link_id | FK, not null | |
| user_id | FK users, not null | Local user |
| remote_user_id | bigint | Filled on confirmation |
| remote_username | string(60) | |
| status | int | `pending`(0), `confirmed`(1), `revoked`(2), `expired`(3) |
| direction | int | `initiated_here`(0) / `initiated_there`(1) |
| challenge_digest | string(64) | SHA-256 of a single-use challenge; nulled after use |
| challenge_expires_at | datetime | 30 minutes |
| suggest_by_email | boolean default false | Opt-in for FR-031 |
| confirmed_at, revoked_at | datetime | |

**Indexes**: `(link_id, user_id)` unique `WHERE status = 1`; `(link_id, remote_user_id)` unique `WHERE status = 1`.

**Transitions**: `pending → confirmed` (signed `account_link_confirm` with a matching challenge), `pending → expired`, and `confirmed → revoked` (either side; this sends `account_link_revoked`). Staff-logged (FR-045).

## PartnerModRequest (`partner_mod_requests`)

| Field | Type | Rules |
|---|---|---|
| bridge_id | FK, not null | |
| user_id | FK users, not null | A **linked local** account |
| status | int | `pending`(0), `approved`(1), `declined`(2), `withdrawn`(3) (partner later said `moderator: false`) |
| decided_by_id | FK users | Local bridge manager |
| decided_at | datetime | |

**Index**: `(bridge_id, user_id)` unique `WHERE status = 0`.

**Rules**: Approval adds the user to `bridge.partner_mods_group` only. A later `moderator: false` withdraws the request and removes the member automatically (FR-033). Approval and decline are staff-logged.

## MirroredReview (`mirrored_reviews`)

| Field | Type | Rules |
|---|---|---|
| bridge_id | FK | |
| reviewable_id | FK reviewables, unique | Local reviewable |
| mirrored_post_id | FK | Must belong to the same bridge |
| origin_site_id | string(64) | |
| origin_review_ref | string(100) | Partner's reviewable id |

**Index**: `(bridge_id, origin_site_id, origin_review_ref)` unique.

## Delivery (`deliveries`)

One inbound or outbound change. This is the outbox and inbox log, deduplication store and activity source (FR-024, FR-046).

| Field | Type | Rules |
|---|---|---|
| id | bigint PK | |
| link_id | FK, not null | |
| bridge_id | FK, null | Null for link-level events |
| delivery_id | uuid, not null | Sender-generated |
| direction | int | `inbound`(0) / `outbound`(1) |
| event | string(40) | One of the event names in [contracts/delivery-events.md](./contracts/delivery-events.md) |
| topic_key | string(100) | For ordering |
| sequence | bigint | Per-topic sequence number |
| status | int | `pending`(0), `held`(1), `delivered`(2), `applied`(3), `duplicate`(4), `rejected`(5), `failed`(6), `cancelled`(7), `dropped`(8), `waiting_parent`(9) |
| attempts | int default 0 | |
| next_attempt_at | datetime | |
| payload | jsonb | Outbound: built body (without signature). Inbound: parsed body, kept until applied, then trimmed to the envelope |
| last_error | string(1000) | Includes upload import errors (FR-038) |
| queued_at | datetime | Sender's claim (inbound), **informational only** |
| sent_at / received_at / applied_at | datetime | Latency for the activity page = applied_at − sent_at, clamped at ≥ 0 |
| created_at | datetime | Retention key (30 days) |

**Indexes**:
- `(link_id, direction, delivery_id)` unique (`cl_deliveries_dedupe`)
- `(status, next_attempt_at)` partial `WHERE status IN (0,1,9)` (`cl_deliveries_due`)
- `(bridge_id, topic_key, sequence)` (`cl_deliveries_order`)
- `(link_id, created_at)` (`cl_deliveries_activity`)

**Retention**: `CleanupDeliveries` deletes rows older than 30 days in batches.

## Core records touched (no schema change)

| Core model | Use |
|---|---|
| `User` / `UserOption` | Shadow users (staged, placeholder `.invalid` email, emails off) |
| `Group` / `CategoryModerationGroup` | Partner-mods group per bridge |
| `Category` / `CategoryGroup` / `CategoryCustomField` | Bridged trees; auto-created subcategories; `community_links_offered` flag |
| `Topic` / `Post` / `PostRevision` | Mirrored content through `PostCreator`, `PostRevisor`, `PostDestroyer`, `TopicStatusUpdater` |
| `Upload` / `UploadReference` | Re-hosted media through `UploadCreator` |
| `ReviewableFlaggedPost` / `PostAction` | Flag sync |
| `UserHistory` (custom staff actions) | FR-045 entries through `StaffActionLogger#log_custom` with these types: `community_links_link_invited`, `_link_accepted`, `_link_removed`, `_secret_rotated`, `_private_host_approved`, `_private_host_revoked`, `_bridge_proposed`, `_bridge_accepted`, `_bridge_paused`, `_bridge_resumed`, `_bridge_removed`, `_account_link_confirmed`, `_account_link_revoked`, `_partner_mod_approved`, `_partner_mod_declined` |
| `UserCustomField` | `community_links_suggest_<link_id>` email-suggestion opt-in (FR-031) |

## Service map (business logic, `Service::Base`)

| Service | Inputs (contract) | Policies | Effects |
|---|---|---|---|
| `Links::Invite` | base_url, title, handle? | admin; under max links; URL https and not an IP | Link `pending`, returns the one-time code, staff log |
| `Links::Preview` | code | admin; code format and version | Fetches the manifest through `SafeFetcher`; no persistence |
| `Links::Accept` | code, handle | admin; under max links; manifest matches | Handshake, then `active` and `link_confirmed`, staff log |
| `Links::Handshake` (federation) | link_uuid, token, partner manifest URL, public key | token valid/unused/unexpired; host matches invite | `awaiting_confirmation`, derived secret |
| `Links::RotateSecret` | link_id | admin; active | Signed rotation exchange, staff log |
| `Links::Remove` | link_id | admin | Cascade removal, cancels the outbox, `link_removed`, staff log |
| `Links::RefreshManifest` | link_id | — | Updates title, logo and hosts; flags `pending` private hosts |
| `PrivateHosts::Approve` / `Revoke` | link_id, hostname, allow_http | admin; host belongs to the link | Staff log |
| `Bridges::Propose` | link_id, category_id, partner_category_id, direction | `can_manage_bridge?`; category group moderation on; link active; partner offers the category | `proposed_out`, `bridge_proposed`, staff log |
| `Bridges::Accept` | bridge_id | `can_manage_bridge?` | `active`, partner-mods group, backfill, staff log |
| `Bridges::Pause` / `Resume` / `Remove` | bridge_id | `can_manage_bridge?` (admins: any) | Status change, event, staff log |
| `Bridges::IncludeCategory` | bridge_id, category_id | `can_manage_bridge?` on the subcategory | Inclusion row |
| `AccountLinks::Start` / `Confirm` / `Revoke` | link_id (+ challenge) | logged-in user, own account | Two-sided confirmation, staff log on confirm and revoke |
| `PartnerMods::Approve` / `Decline` | request_id | `can_manage_bridge?` | Group membership, staff log |
| `Inbound::Receive` | raw body, headers | signature, link and bridge status, dedupe, rate limit | Delivery row + `ApplyInbound` job |
| `Inbound::ApplyDelivery` | delivery_id | scope (R-06), order, retained checks | Local content changes |
| `Outbound::Enqueue` | event, record | bridge scope, direction, visibility | Outbox row + `DeliverOutbound` job |
