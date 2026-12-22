# Data Model: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

All models live in a new `zerver/models/channel_feeds.py`, re-exported from
`zerver/models/__init__.py`. Schema changes come with Django migrations in `zerver/migrations/`
(numbered after `0818_…`), following `docs/subsystems/schema-migrations.md`.

---

## ChannelFeed

An external feed subscription owned by an organization. It posts into one channel.

| Field | Type | Notes / validation |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK `Realm`, CASCADE | Must equal `channel.realm` |
| `channel` | FK `Stream`, CASCADE | FR-019: deleting the channel deletes the feed. Saving requires the acting user to be able to post (FR-006) |
| `name` | CharField(`MAX_NAME_LENGTH=60`) | Required, stripped. Defaults to the feed's `<title>` (truncated) |
| `url` | CharField(`MAX_URL_LENGTH=2048`) | `http`/`https` only. No `user:pass@` (FR-034). Never shown to non-maintainers (FR-035) |
| `topic_template` | CharField(120) | Only `{feed}` and `{author}` are allowed. Rendered topic is truncated to `MAX_TOPIC_NAME_LENGTH`. If the rendered topic is empty, `name` is used |
| `polling_interval_minutes` | PositiveSmallIntegerField | One of `5, 15, 30, 60`. Default 15 |
| `auth_type` | PositiveSmallIntegerField (IntegerChoices `AuthType`) | `NONE=1`, `BASIC=2`, `HEADER=3` |
| `auth_username` | CharField(255), default `""` | Used when `auth_type=BASIC` |
| `auth_header_name` | CharField(255), default `""` | Used when `auth_type=HEADER`. Must be a valid HTTP token, and not `Host`, `Cookie`, `Content-Length`, or hop-by-hop headers |
| `encrypted_secret` | BinaryField, null | AES-GCM `nonce‖ciphertext` (research R5). **Write-only**: never serialized, exported, or logged |
| `on_company_network` | BooleanField, default False | Only admins can set it (FR-027). Never imported (FR-046) |
| `paused_reason` | PositiveSmallIntegerField, null (IntegerChoices `PausedReason`) | `null` = active. `BY_USER=1`, `FAILURES=2`, `NEEDS_CREDENTIALS=3` |
| `creator` | FK `UserProfile`, SET_NULL, null | For display only. Grants maintainer rights while the creator can access the channel (FR-017, R17) |
| `date_created` | DateTimeField, default now | |
| `first_fetch_pending` | BooleanField, default True | First-fetch rule (FR-008, FR-023) |
| `next_fetch_time` | DateTimeField, db_index | Scheduler key |
| `last_fetch_time` | DateTimeField, null | |
| `last_fetch_status` | CharField(32), default `""` | Machine code: `ok`, `not_modified`, `http_error`, `timeout`, `too_large`, `too_many_redirects`, `bad_redirect`, `connection_error`, `parse_error`, `cross_host_redirect`, `company_network_disabled`, `cannot_post`, `credentials_unavailable` |
| `last_fetch_error` | CharField(255), default `""` | Short human-readable detail (HTTP status, error class). **No response body** is stored here |
| `etag` | CharField(255), default `""` | Validator for `If-None-Match` |
| `last_modified_header` | CharField(64), default `""` | Validator for `If-Modified-Since` |
| `site_url` | CharField(2048), default `""` | The feed's `<link>`, used by the "and N more" message |
| `consecutive_failures` | PositiveIntegerField, default 0 | |
| `first_failure_time` | DateTimeField, null | Start of the current failure run (spec Assumptions) |
| `failure_notice_message` | FK `Message`, SET_NULL, null | The single notice for the current failure run (FR-015/016) |

**Indexes / constraints**
- Partial index on `(next_fetch_time)` `WHERE paused_reason IS NULL`, for the scheduler query.
- Index on `(channel_id)`, for the Feeds panel and channel deletion.
- `CheckConstraint`: `polling_interval_minutes IN (5,15,30,60)`.
- No uniqueness on `(channel, url)`. Duplicates are allowed, and the UI warns about them (spec edge case).

**Derived (not stored)**
- `url_host`: `urlsplit(url).hostname` (with port if not the default one). Shown to every
  user who can access the channel.
- `has_secret`: `encrypted_secret is not None`.
- `is_fetchable`: `paused_reason is None and not channel.deactivated and
  channel_feeds_available(realm) and (not on_company_network or
  settings.CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK)`.

### State transitions

```text
                 create / import (no secret needed)
                         │
                         ▼
   ┌──────────────── ACTIVE (paused_reason=NULL) ◄──────────────────────┐
   │   user pauses        │  ▲ success resets failures                  │ user resumes
   │                      │  │                                          │ (requires secret if auth≠NONE)
   ▼                      ▼  │                                          │
PAUSED_BY_USER      FAILING (consecutive_failures ≥ 1)                  │
   │                      │  3rd failure → post notice                  │
   │                      │  failure & now-first_failure ≥ 7d           │
   │                      ▼                                             │
   │               PAUSED_FAILURES (notice edited) ─────────────────────┤
   │                                                                    │
   └──────────────────────── user resumes ──────────────────────────────┘

 import / realm-import with auth≠NONE ──► PAUSED_NEEDS_CREDENTIALS ── secret entered ──► ACTIVE
 channel archived: state unchanged, scheduler skips; on unarchive first_fetch_pending=True
 url changed: first_fetch_pending=True; cross-host change clears secret (FR-024)
```

When a feed is resumed from any paused state: `consecutive_failures=0`,
`first_failure_time=NULL`, `failure_notice_message=NULL`, `next_fetch_time=now`.

---

## ChannelFeedItem

The record of one item seen in a feed. It prevents reposts (FR-008, FR-023, SC-003).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `feed` | FK `ChannelFeed`, CASCADE | |
| `identity_hash` | CharField(64) | sha256 hex of guid/id → link → title+content (research R3) |
| `message` | FK `Message`, SET_NULL, null | `null` for items recorded but not posted (first fetch, overflow) |
| `date_first_seen` | DateTimeField, default now | |

**Constraints**: `UniqueConstraint(feed, identity_hash)`. Inserts use
`bulk_create(ignore_conflicts=True)` inside the feed-row lock, so concurrent duplicates are
impossible.

---

## UserFeedLinkKey

A per-user secret for signing feed links (FR-037, FR-042).

| Field | Type | Notes |
|---|---|---|
| `user_profile` | OneToOne `UserProfile`, CASCADE | |
| `secret` | CharField(43) | `secrets.token_urlsafe(32)`. Replaced on reset |
| `date_created` | DateTimeField | Updated on reset. Also serves as `key_version` in cache keys (R13) |

The row is created lazily by `get_or_create_user_feed_link_key(user)` when the user first
asks for a signed link. It is not included in realm export (R21).

---

## Realm (modified)

| Field | Type | Notes |
|---|---|---|
| `can_add_feeds_group` | FK `UserGroup`, RESTRICT | `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False, default_group_name=SystemGroups.MEMBERS)` (FR-048). Migration: add nullable → backfill the role:members group per realm → non-null |

---

## Feed Bot (UserProfile row, no schema change)

A per-realm bot. `email=feed-bot@<realm host>`, `full_name="Feed Bot"`,
`bot_type=DEFAULT_BOT`, `bot_owner=None`, `is_active=True`. It is created lazily by
`get_or_create_feed_bot(realm)`, and identified with a new
`settings.FEED_BOT_EMAIL_TEMPLATE = "feed-bot@%s"` lookup, using the same pattern as
`DISABLED_REALM_INTERNAL_BOTS`. It is excluded from the "Add a feed" channel picker logic and
can't be deactivated while feeds exist (if it is deactivated anyway, fetches fail with
`cannot_post`). See research R6.

---

## RealmAuditLog event types (new, `zerver/models/realm_audit_logs.py`)

| Constant | Value | `modified_user` | `extra_data` |
|---|---|---|---|
| `CHANNEL_FEED_CREATED` | 1101 | — | `{"feed_id", "channel_id", "url_host"}` |
| `CHANNEL_FEED_UPDATED` | 1102 | — | `{"feed_id", "changed_fields": [names]}`. Never values of `url` or secrets (FR-050, SC-005) |
| `CHANNEL_FEED_DELETED` | 1103 | — | `{"feed_id", "channel_id", "url_host"}` |
| `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` | 1104 | — | `{"feed_id", "old_value", "new_value"}` |
| `USER_FEED_LINKS_RESET` | 1110 | acting user | `{}` |

`modified_stream` = the feed's channel for 1101–1104. `acting_user` is set for every
user-initiated change. The only system-initiated entry is the automatic pause after 7 days
of failures. It is recorded as `CHANNEL_FEED_UPDATED` with `acting_user=None` and
`extra_data.reason="failures"`.

---

## Relationships

```text
Realm 1───* ChannelFeed *───1 Stream
                 │ 1
                 └──* ChannelFeedItem *──0..1 Message
ChannelFeed *──0..1 UserProfile (creator)
ChannelFeed *──0..1 Message (failure_notice_message)
UserProfile 1──0..1 UserFeedLinkKey
Realm 1──0..1 UserProfile (Feed Bot)
Realm *──1 UserGroup (can_add_feeds_group)
```

## Validation rules summary (mapped to requirements)

| Rule | Where enforced | Req |
|---|---|---|
| URL scheme http/https, no userinfo, ≤2048 chars | `validate_feed_url` | FR-003, FR-034 |
| Interval ∈ {5,15,30,60} | typed_endpoint `Literal` + DB check | FR-003 |
| Topic template vars ⊆ {`{feed}`,`{author}`} | `validate_topic_template` | FR-003 |
| Acting user in `can_add_feeds_group` (create/preview/import) | `check_can_add_feeds` | FR-001, FR-048, US7 |
| Acting user can post in channel | `access_stream_for_send_message` (dry run) | FR-006, FR-022 |
| Maintainer predicate | `is_feed_maintainer` | FR-020, FR-035 |
| Company-network fields admin-only | `access_channel_feed_for_update` | FR-027, FR-029 |
| Secret requires key | `encrypt_feed_secret` | FR-033 |
| Cross-host URL change clears secret | `do_update_channel_feed` | FR-024 |
