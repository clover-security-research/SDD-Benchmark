# Phase 1 Data Model: Channel Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/channel_feeds.py` and are exported from
`zerver/models/__init__.py`. Field names are proposals; types follow existing
models such as `zerver/models/scheduled_jobs.py` and
`zerver/models/channel_folders.py`. Schema changes need migrations after
`0818`; see `docs/subsystems/schema-migrations.md`.

## New: `ChannelFeed`

One external feed posting into one channel topic. Belongs to the
organization (FR-020).

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm`, cascade | Owner of the feed. Every query filters on it. |
| `name` | char, max 100 | Default: feed title. Feed-derived default is escaped when shown. |
| `url` | text/URL, max 2048 | `http`/`https` only; no user-info part. Full value visible to creator, owners, administrators (FR-033). |
| `stream` | FK `Stream`, cascade | Destination channel. |
| `topic_template` | char | May contain `{feed}`, `{author}`. |
| `interval_minutes` | small int | One of 5, 15, 30, 60; default 15. |
| `auth_type` | small int enum | `NONE`, `BASIC`, `HEADER_TOKEN`. The only authentication detail ever serialised. |
| `encrypted_credentials` | binary, nullable | Fernet ciphertext of a JSON object (username/password or header name/value). Never serialised, logged or exported (FR-029, FR-030). |
| `needs_credentials` | bool, default false | Set by OPML or organization import for feeds that had authentication (FR-059). |
| `is_company_network` | bool, default false | FR-034. |
| `company_network_host` | char, nullable | Host (and port) the mark was approved for (FR-037). Null unless marked. |
| `paused` | bool, default false | |
| `pause_reason` | small int enum, nullable | `MANUAL`, `FAILING` (7 days), `CHANNEL_ARCHIVED`, `NEEDS_CREDENTIALS`. |
| `creator` | FK `UserProfile`, `SET_NULL`, nullable | Display only; gives no rights (FR-020, FR-024). |
| `date_created` | datetime | |
| `initialized` | bool, default false | False until the first successful fetch has posted the three newest items (FR-008). |
| `next_fetch_at` | datetime, indexed | Scheduler selects on this. |
| `last_fetch_at` | datetime, nullable | |
| `last_fetch_status` | small int enum | `NEVER`, `OK`, `NOT_MODIFIED`, `CONNECTION_ERROR`, `TIMEOUT`, `TOO_LARGE`, `DESTINATION_REFUSED`, `HTTP_ERROR`, `NOT_A_FEED`, `CREDENTIALS_UNAVAILABLE`, `CANNOT_POST`. Also the analytics failure cause. |
| `last_http_status` | small int, nullable | |
| `consecutive_failures` | int, default 0 | |
| `first_failure_at` | datetime, nullable | Start of the current run of failures. |
| `failure_notice_message_id` | int, nullable | Notice for the current run; plain integer so message deletion does not affect the feed. |
| `moved_to_host` | char, nullable | Set when a permanent redirect to another site was seen and not adopted (FR-013); shown to maintainers. |
| `etag` | text, nullable | Cache validator (FR-011). Cleared when `url` changes. |
| `last_modified` | text, nullable | Cache validator. Cleared when `url` changes. |

**Indexes and constraints**

- Index on `(paused, next_fetch_at)` for the scheduler.
- Index on `(realm, stream)` for the channel panel and the per-realm limit.
- Check: `interval_minutes` in (5, 15, 30, 60).
- Check: `encrypted_credentials` is null when `auth_type = NONE`.
- Check: `company_network_host` is non-null exactly when
  `is_company_network`.
- No uniqueness on `(stream, url)`: the same address may feed two topics.

**Validation rules** (enforced in one function used by create, update and
import)

- URL scheme `http`/`https`; URL has no embedded username or password (edge
  case); `http` with authentication only for a company-network feed (edge
  case, FR-031).
- Header token: name is a valid header token, not on the deny list, no CR/LF
  in name or value (FR-009).
- Channel: actor has content access and may post (FR-004).
- Realm feed count below `MAX_CHANNEL_FEEDS_PER_REALM` (FR-010).
- Credentials key configured when `auth_type != NONE` (FR-030).
- `is_company_network` only as allowed by FR-034.
- Changing `url` without new credentials clears `encrypted_credentials` and
  sets `auth_type = NONE` (FR-032); it also clears `etag`, `last_modified`
  and `moved_to_host`.

**State transitions**

```text
                 save                      first successful fetch
  (new) ───────────────▶ running, ───────────────────────────────▶ running,
                         uninitialized                             initialized
                              │                                        │
       pause (user) ◀─────────┴────────────────────────────────────────┤
       channel archived ──▶ paused(CHANNEL_ARCHIVED)                    │
       7 days failing ────▶ paused(FAILING)                             │
       import with auth ──▶ paused(NEEDS_CREDENTIALS)                   │
                                                                        │
  paused ── resume (maintainer; channel active; credentials present     │
            if needed) ─────────────────────────────────────────────────┘
```

Failure counters within "running":

```text
ok ──fail──▶ failing(1) ──fail──▶ failing(2) ──fail──▶ failing(3): post one notice
   ◀─success (reset counters, clear notice id)──────────────┘
failing(n≥3) ──fail and first_failure_at ≥ 7 days ago──▶ paused(FAILING), edit notice
```

Resuming a feed clears the failure counters.

## New: `ChannelFeedItem`

A record that an item of a feed has been seen.

| Field | Type | Notes |
|-------|------|-------|
| `feed` | FK `ChannelFeed`, cascade | |
| `item_key` | char(64) | SHA-256 hex of kind prefix (`id`, `link`, `title+date`) and value. |
| `message_id` | int, nullable | Message it was posted as; null if recorded without posting (older than the first three, overflow beyond 10, or post not completed). |
| `first_seen` | datetime | |

- Unique constraint on `(feed, item_key)` (SC-003).
- Rows stay with the feed through edits and moves (FR-027).
- Growth is bounded by pruning rows older than a retention period **only**
  when the item is no longer present in the feed document; an item still
  listed is never pruned, so it cannot be reposted.

## New: `UserFeedLinkSecret`

| Field | Type | Notes |
|-------|------|-------|
| `user_profile` | one-to-one `UserProfile`, cascade | |
| `secret` | char | Random, at least 256 bits. Never serialised. |
| `generation` | int | Incremented on reset; part of stored-copy keys. |
| `date_updated` | datetime | |

- Created on first **Copy feed link**; replaced by **Reset my feed links**
  (FR-047).
- Listed in `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (FR-042).
- Not cached with `UserProfile`, not part of any API schema or event.

## Changed: `Realm`

| Field | Type | Notes |
|-------|------|-------|
| `can_add_channel_feeds_group` | FK `UserGroup` | Group permission setting; default `SystemGroups.MEMBERS`; `allow_nobody_group=True`, `allow_everyone_group=False` (FR-061). Needs the usual two-step migration for a new group setting on existing realms. |
| `enable_signed_feed_links` | bool, default true | D-10 / FR-055. Added to `Realm.property_types`. |

Both are exposed as `realm_*` fields in the `/register` response and
`realm` update events, like existing settings.

## Changed: `AuditLogEventType`

New values (numbers to be confirmed as unused at implementation):
`CHANNEL_FEED_CREATED`, `CHANNEL_FEED_UPDATED`, `CHANNEL_FEED_DELETED`,
`CHANNEL_FEED_COMPANY_NETWORK_CHANGED`, `USER_FEED_LINKS_RESET`,
`CHANNEL_FEEDS_EXPORTED`, `CHANNEL_FEEDS_IMPORTED`. `extra_data` carries the
feed ID, the names of changed fields, and the address host only. Never
credential values (FR-068).

## Not stored

- **Feed link**: derived from user, view and secret; nothing is stored per
  link.
- **Feed Bot**: a system bot user in the system bot realm, created from
  `INTERNAL_BOTS`; no new model.
- **Rendered feed copies**: memcached only, 5-minute expiry (research R-13).

## Server settings and secrets

| Name | Where | Default | Requirement |
|------|-------|---------|-------------|
| `CHANNEL_FEEDS_ENABLED` | `zproject/default_settings.py` | `True` | FR-062 |
| `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED` | same | `False` | FR-034 |
| `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES` | same | `[]` | FR-035 |
| `MAX_CHANNEL_FEEDS_PER_REALM` | same | `500` | FR-010 |
| `FEED_BOT` | same | `feed-bot@zulip.com` | FR-021 |
| `channel_feed_credentials_key` | `zulip-secrets.conf` via `scripts/setup/generate_secrets.py` | generated | FR-063 |
| `RATE_LIMITING_RULES` entries | `zproject/default_settings.py` | see research R-15 | FR-010, FR-053 |
