# Data Model: Community Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables are created by plugin migrations under `plugins/discourse-community-links/db/migrate/`, prefixed `community_link_`. Types are PostgreSQL. Foreign keys to core tables (`users`, `topics`, `posts`, `categories`, `groups`, `uploads`) are indexed. Timestamps are `created_at` and `updated_at` unless noted.

Spec key entities map to tables as follows: Community Link, Link Invitation, Bridge, Mirrored Topic, Mirrored Post, Remote Author Account, Delivery, Imported Upload. The match table is an addition required by R-08.

---

## community_link_links (Community Link)

One row per confirmed or pending relationship with one partner site.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `partner_title` | string, not null | Shown on confirmation (FR-002) |
| `partner_base_url` | string, not null | Base address, validated as http or https |
| `partner_handle` | string, not null, unique | Short link handle used in shadow usernames (FR-028) |
| `partner_protocol_version` | integer, not null | Must equal the supported version (FR-007, A-12) |
| `partner_upload_hosts` | string array, default `[]` | Refreshed daily (FR-039) |
| `status` | string enum, not null | `pending`, `active`, `removed` (FR-002, FR-043) |
| `secret_current` | text, encrypted | Current shared secret (FR-005) |
| `secret_previous` | text, encrypted, nullable | Accepted for 24 hours after rotation (FR-005) |
| `secret_previous_expires_at` | timestamp, nullable | |
| `removed_at` | timestamp, nullable | Starts the 72-hour inbound grace window (FR-043) |
| `removed_by_user_id` | FK users, nullable | |
| `created_by_user_id` | FK users, not null | |
| `last_outbound_success_at` | timestamp, nullable | Activity page (FR-004) |
| `last_inbound_success_at` | timestamp, nullable | Activity page (FR-004) |

**Constraints**: unique on `partner_handle`; partial index on `status` for `active`.

**Validation**: at most `community_links_max_links` links in `pending` or `active` (FR-003). Refused at creation and at acceptance.

**State transitions**:
```text
pending --(both sites confirm)--> active --(either admin removes)--> removed
pending --(admin cancels or invitation expires)--> removed
```

---

## community_link_invitations (Link Invitation)

Single-use, 7-day codes. The code itself is never stored (spec line 240).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | Embedded in the code, so the redeeming site can look the row up |
| `code_digest` | string, not null | SHA-256 of the high-entropy secret part of the code |
| `link_id` | FK, nullable | Set when the link row is created |
| `expires_at` | timestamp, not null | `created_at + 7 days` (FR-001) |
| `used_at` | timestamp, nullable | Set on redemption; single use |
| `created_by_user_id` | FK users, not null | |

**Validation**: a code is redeemed only if it is unused, unexpired and the digest matches (spec US1 scenario 3).

**State transitions**: `created --(redeemed)--> used`, `created --(time passes)--> expired`.

---

## community_link_bridges (Bridge)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `link_id` | FK, not null | |
| `local_category_id` | FK categories, not null | |
| `remote_category_id` | integer, not null | The partner's category identifier |
| `remote_category_title` | string, not null | Shown in the proposal |
| `direction` | string enum, not null | `two_way` (default), `receive_only`, `send_only` (FR-010) |
| `status` | string enum, not null | `proposed`, `active`, `paused`, `removed` |
| `local_accepted_by_user_id` | FK users, nullable | |
| `remote_accepted` | boolean, default false | Partner acceptance is reported by delivery |
| `backfill_count` | integer, default 30 | 0 disables backfill (FR-016) |
| `partner_moderators_group_id` | FK groups, not null | Staff-only, no owners (FR-031) |
| `paused_at` | timestamp, nullable | Held activity expires 7 days after this (US7 scenario 3) |
| `removed_at` | timestamp, nullable | |

**Constraints**:
- Unique on `(link_id, remote_category_id)` for proposals still open.
- A category tree must not overlap another bridge on the same site (FR-015, A-10). Enforced in the service layer on proposal, because the check spans a category and its descendants.
- A topic may be mirrored on at most one bridge (enforced through `community_link_topics.bridge_id` being single-valued).

**State transitions**:
```text
proposed --(both sides accept)--> active
active <--(pause / resume)--> paused
active | paused | proposed --(remove, or partner reports gone)--> removed
```
Acceptance triggers backfill (FR-011, FR-016).

---

## community_link_topics (Mirrored Topic)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `topic_id` | FK topics, unique | The local copy |
| `link_id` | FK, not null | |
| `bridge_id` | FK, not null | Carries the topic (FR-015) |
| `origin` | string enum, not null | `local` or `remote`: which site created the original |
| `origin_topic_id` | integer, not null | Identifier on the origin site |
| `origin_bridged_category_id` | integer, nullable | Where the copy was last bridged (A-7) |
| `last_applied_origin_seq` | bigint, default 0 | Per-topic ordering (R-05, FR-023) |

**Constraints**: unique on `(link_id, origin, origin_topic_id)`. This is what makes duplicate topic creation a no-op.

---

## community_link_posts (Mirrored Post)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `post_id` | FK posts, unique | |
| `community_link_topic_id` | FK, not null | |
| `origin_post_id` | integer, not null | Identifier on the origin site |
| `origin_post_number` | integer, not null | Used to resolve reply parents (R-05) |
| `origin_parent_post_number` | integer, nullable | Waiting-for-parent check |

**Constraints**: unique on `(community_link_topic_id, origin_post_id)`.

---

## community_link_deliveries (Delivery)

One change sent between the sites. Kept 30 days (FR-024).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `link_id` | FK, not null | |
| `bridge_id` | FK, nullable | Absent for link-level operations |
| `direction` | string enum, not null | `inbound`, `outbound` |
| `delivery_uuid` | uuid, unique, not null | `X-CL-Delivery-Id` (FR-024) |
| `operation` | string, not null | One of the operations in `contracts/delivery-api.md` |
| `origin_seq` | bigint, not null | Per-link sequence, assigned on origin (R-04, R-05) |
| `payload` | jsonb, not null | Stripped of any email address or private setting (A-17) |
| `status` | string enum, not null | `queued`, `held`, `applied`, `duplicate`, `waiting_parent`, `failed`, `rejected`, `dropped` |
| `attempts` | integer, default 0 | |
| `next_attempt_at` | timestamp, nullable | Backoff for outbound (FR-025), 10 × 30 s for waiting parents |
| `last_error` | text, nullable | Shown on the activity page (FR-047) |
| `upload_failures` | jsonb, default `[]` | Per-upload failure record (FR-036, FR-038) |

**Indexes**: `(link_id, direction, status, origin_seq)` for lane processing; `(delivery_uuid)` unique; `(created_at)` for retention.

**State transitions**:
```text
outbound:  queued --(sent, 2xx)--> applied-remotely
           queued --(error)--> queued (attempts += 1, next_attempt_at set)
           queued --(bridge paused)--> held
           queued --(7 days elapsed)--> failed
held --(resume, within 7 days)--> queued
held --(7 days elapsed)--> dropped
inbound:   received --> applied | duplicate | waiting_parent | rejected
waiting_parent --(parent arrives)--> applied
waiting_parent --(10 retries exhausted)--> failed
```

---

## community_link_remote_authors (Remote Author Account)

One row per partner person per link (FR-027).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `link_id` | FK, not null | |
| `partner_person_key` | string, not null | Partner's stable user identifier |
| `user_id` | FK users, unique, not null | The non-login account |
| `partner_username` | string, not null | |
| `partner_display_name` | string, nullable | |
| `partner_profile_url` | string, not null | Used for the "Member of" link (FR-027) |
| `avatar_upload_id` | FK uploads, nullable | Re-hosted locally |
| `email_fingerprint` | string, nullable | Last value the partner sent (R-08) |
| `moderator` | boolean, default false | Mirrors the partner's moderator claim (FR-032) |

**Constraints**: unique on `(link_id, partner_person_key)`.

---

## community_link_user_matches (Matched local account)

Supports FR-029 and A-13. Added per R-08.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `link_id` | FK, not null | |
| `user_id` | FK users, not null | Active local account |
| `email_fingerprint` | string, not null | Keyed HMAC of the primary email |
| `partner_person_key` | string, nullable | Set when a partner person matches this account |

**Constraints**:
- Unique on `(link_id, user_id)`: a local account matches at most one partner person per link (A-13).
- Unique on `(link_id, email_fingerprint)` where `partner_person_key` is set.

**Maintenance**: rebuilt on secret rotation, on primary-email change, and on deactivation or reactivation (R-08).

---

## community_link_uploads (Imported Upload)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `link_id` | FK, not null | |
| `upload_id` | FK uploads, nullable | Set when the import succeeds |
| `source_url` | string, not null | Kept in the post when import fails (FR-038) |
| `status` | string enum, not null | `imported`, `too_large`, `host_refused`, `failed` |
| `error` | text, nullable | |

---

## Relationships

```text
community_link_links 1 ── * community_link_invitations
community_link_links 1 ── * community_link_bridges
community_link_links 1 ── * community_link_deliveries
community_link_links 1 ── * community_link_remote_authors
community_link_links 1 ── * community_link_user_matches
community_link_bridges 1 ── * community_link_topics
community_link_topics 1 ── * community_link_posts
community_link_remote_authors 1 ── 1 users
```

Mirrored topics and posts link to the core `topics` and `posts` tables, so the receiving site's notifications, search and digests apply without change (FR-019).
