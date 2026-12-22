# Data Model: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in a new module, `zerver/models/channel_feeds.py`, and are re-exported from
`zerver/models/__init__.py`. Schema changes ship as Django migrations in `zerver/migrations/`,
numbered after `0818_…`. Each logical change gets its own migration, following
`docs/subsystems/schema-migrations.md`.

---

## 1. `ChannelFeed`

An external feed that posts into one topic of one channel.

| Field | Type | Notes / validation |
|---|---|---|
| `id` | `AutoField` | |
| `realm` | FK → `Realm`, `CASCADE` | Must equal `channel.realm`. |
| `channel` | FK → `Stream`, `CASCADE` | User must pass `access_stream_for_send_message` when saving or moving (FR-005). |
| `name` | `CharField(max_length=60)` | Required, stripped, no control characters. Defaults to the feed title from Preview. |
| `url` | `URLField(max_length=2048)` | `http`/`https` only; no userinfo (`user:pass@`) allowed; must parse with `urllib.parse`. |
| `topic_template` | `CharField(max_length=MAX_TOPIC_NAME_LENGTH)` | May contain `{feed}`, `{author}`. Rendered per item (research R6). |
| `interval_minutes` | `PositiveSmallIntegerField` | One of `5, 15, 30, 60`; default `15`. `IntegerChoices` `ChannelFeed.Interval`. |
| `auth_type` | `PositiveSmallIntegerField` | `ChannelFeed.AuthType`: `NONE=1`, `BASIC=2`, `HEADER_TOKEN=3`. |
| `auth_header_name` | `CharField(max_length=100, null=True)` | Only for `HEADER_TOKEN`. Must match RFC 7230 `token`, case-insensitively not in `{host, cookie, content-length, transfer-encoding, connection}` and not starting with `proxy-` (FR-016). Shown to readers. |
| `encrypted_username` | `TextField(null=True)` | `BASIC` only. AES-GCM, `v1:` format (R7). **Never serialized.** |
| `encrypted_secret` | `TextField(null=True)` | Basic password or header token value. **Never serialized.** |
| `needs_credentials` | `BooleanField(default=False)` | True after import or credential discard while `auth_type != NONE`; blocks resume until credentials are entered. |
| `is_company_network` | `BooleanField(default=False)` | Settable only by admins when `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` (FR-027). |
| `paused` | `BooleanField(default=False)` | |
| `pause_reason` | `PositiveSmallIntegerField(null=True)` | `PauseReason`: `USER=1`, `FAILING=2`, `CHANNEL_ARCHIVED=3`, `CHANNEL_INACCESSIBLE=4`, `NEEDS_CREDENTIALS=5`. Null when not paused. |
| `creator` | FK → `UserProfile`, `SET_NULL`, null | Display only (FR-014). Never used for posting. |
| `date_created` | `DateTimeField(default=timezone_now)` | |
| `next_fetch_at` | `DateTimeField(db_index=True)` | Scheduler key (R2). |
| `last_fetch_at` | `DateTimeField(null=True)` | |
| `last_fetch_status` | `PositiveSmallIntegerField(null=True)` | `FetchStatus`: `OK=1`, `NOT_MODIFIED=2`, `HTTP_ERROR=3`, `CONNECTION_ERROR=4`, `TIMEOUT=5`, `TOO_LARGE=6`, `TOO_MANY_REDIRECTS=7`, `NOT_A_FEED=8`, `BLOCKED_ADDRESS=9`, `CREDENTIALS_UNREADABLE=10`. |
| `last_http_status` | `PositiveSmallIntegerField(null=True)` | |
| `last_error_excerpt` | `CharField(max_length=500, default="")` | Plain text, shown to maintainers only. Never contains request credentials. |
| `etag` | `CharField(max_length=256, default="")` | Validator for `If-None-Match`. |
| `last_modified` | `CharField(max_length=64, default="")` | Validator for `If-Modified-Since`. |
| `consecutive_failures` | `PositiveIntegerField(default=0)` | |
| `first_failure_at` | `DateTimeField(null=True)` | Start of the current failure run. |
| `health_notice_message` | FK → `Message`, `SET_NULL`, null | Notice to edit on auto-pause (FR-013). |
| `site_url` | `URLField(max_length=2048, default="")` | From the feed's `<link>`/`home_page_url`. Used for the "and N more" link. |

**Indexes / constraints**
- `Index(fields=["next_fetch_at"], condition=Q(paused=False), name="zerver_channelfeed_due")` makes due-feed selection cheap (R2).
- `Index(fields=["channel"])` supports listing by channel.
- `CheckConstraint`: `interval_minutes IN (5,15,30,60)`.
- `CheckConstraint`: `auth_type = NONE ⇒ encrypted_username IS NULL AND encrypted_secret IS NULL AND auth_header_name IS NULL`.

**State transitions**

```text
                 save (Preview OK)
   (new) ─────────────────────────────► ACTIVE ◄──────────────┐
                                         │  ▲                 │ resume (maintainer;
             pause (maintainer)          │  │                 │  requires credentials if
             ┌───────────────────────────┘  │                 │  needs_credentials, and
             ▼                              │                 │  channel not archived)
       PAUSED(USER) ─────── resume ─────────┘                 │
                                                              │
  ACTIVE ── 3rd consecutive failure ──► ACTIVE + notice posted│
  ACTIVE ── failing ≥ 7 days ────────► PAUSED(FAILING) ───────┤
  ACTIVE ── channel archived ────────► PAUSED(CHANNEL_ARCHIVED)┤  (unarchive does NOT resume)
  ACTIVE ── Feed Bot unsubscribed /
            channel inaccessible ────► PAUSED(CHANNEL_INACCESSIBLE)┤
  any    ── credentials discarded /
            imported with auth ──────► PAUSED(NEEDS_CREDENTIALS)──┘
  any    ── delete (maintainer) / channel deleted ──► (gone, seen items cascade)
```

On any successful fetch: `consecutive_failures=0`, `first_failure_at=None`, `health_notice_message=None`.

**Edit rules** (enforced in `zerver/actions/channel_feeds.py::do_update_channel_feed`)
- If `url` changes to a different origin (scheme, host or port) and no new credentials are given in the same request, the credentials are cleared. If `auth_type != NONE`, the feed is set to `needs_credentials=True` and paused with `NEEDS_CREDENTIALS` (FR-023).
- If the `url` host changes and the acting user isn't an admin, `is_company_network` is cleared (FR-028).
- If `url` changes, `etag` and `last_modified` are reset. **Seen items are never reset** (FR-022).
- If `channel` changes, FR-005 is checked for the target channel. If the target channel is private, the Feed Bot is subscribed (FR-006). Events are sent per R14.

---

## 2. `ChannelFeedSeenItem`

Records that an item has been seen. This prevents reposts across edits, moves and address changes.

| Field | Type | Notes |
|---|---|---|
| `id` | `BigAutoField` | |
| `feed` | FK → `ChannelFeed`, `CASCADE` | |
| `item_key` | `CharField(max_length=64)` | `sha256` hex of the item identity (R5). |
| `message` | FK → `Message`, `SET_NULL`, null | The message the item was posted as. Null for items marked seen without posting (initial backlog, "and N more" overflow). |
| `date_seen` | `DateTimeField(default=timezone_now)` | |

**Constraints**: `UniqueConstraint(fields=["feed", "item_key"], name="zerver_channelfeedseenitem_feed_item_uniq")`.
Inserts use `bulk_create(..., ignore_conflicts=True)`, so concurrent workers can't double-post. Posting happens only for keys this worker inserted: we compute `new_keys - existing_keys` inside a `SELECT … FOR UPDATE` on the feed row.

---

## 3. Changes to `UserProfile`

| Field | Type | Notes |
|---|---|---|
| `feed_link_secret` | `CharField(max_length=64, default="")` | Random secret (`secrets.token_urlsafe(32)`), created lazily on first `POST /feed_links` and regenerated by `POST /users/me/feed_links/reset`. Excluded from export, from every API payload and from events. An empty value means no link has been issued; signature checks against an empty secret always fail. |

---

## 4. Changes to `Realm`

| Field | Type | Notes |
|---|---|---|
| `can_add_channel_feeds_group` | FK → `UserGroup`, `RESTRICT` | `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False, default_group_name=SystemGroups.MEMBERS)`. A data migration sets it to each realm's Members system group. |
| `enable_feed_links` | `BooleanField(default=True)` | In `Realm.property_types`. Admin-only to change. |

---

## 5. `AuditLogEventType` additions (`zerver/models/realm_audit_logs.py`)

| Constant | Value | `extra_data` |
|---|---|---|
| `CHANNEL_FEED_CREATED` | 1101 | `{feed_id, name, host, channel_id, auth_type, is_company_network}` |
| `CHANNEL_FEED_UPDATED` | 1102 | `{feed_id, changed_fields: [...], old: {...}, new: {...}, credentials_changed: bool}`; secrets never appear |
| `CHANNEL_FEED_DELETED` | 1103 | `{feed_id, name, host, channel_id}` |
| `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` | 1104 | `{feed_id, old_value, new_value, reason: "user"|"host_changed_by_non_admin"}` |
| `CHANNEL_FEED_ADDRESS_REDIRECTED` | 1105 | `{feed_id, old_url, new_url}`, with userinfo and query stripped from logged URLs |
| `CHANNEL_FEED_AUTO_PAUSED` | 1106 | `{feed_id, reason}` |
| `USER_FEED_LINKS_RESET` | 1107 | `{}` (`modified_user` = acting user) |

Automatic entries (redirect, auto-pause) have `acting_user=None`.

---

## 6. Feed Bot

Not a new model. It's a `UserProfile` with `is_bot=True`, `bot_type=DEFAULT_BOT`,
`bot_owner=self`, `email=feed-bot@{INTERNAL_BOT_DOMAIN}` and `full_name="Feed Bot"`, created
per realm by `get_or_create_feed_bot(realm)` (research R1), and identified by
`settings.FEED_BOT` (`zproject/default_settings.py`). It's not counted against seat limits,
in the same way as other system bots.

---

## 7. Non-persisted types (`zerver/lib/channel_feeds/`)

- `ParsedFeed(title: str, site_url: str, items: list[ParsedItem])`
- `ParsedItem(item_key: str, title: str, link: str | None, author: str | None, published: datetime | None, summary_html: str)`
- `FetchResult(status: FetchStatus, http_status: int | None, body_excerpt: str, parsed: ParsedFeed | None, etag: str, last_modified: str, permanent_redirect_url: str | None)`
- `FeedLinkNarrow`: the normalized, validated list of `NarrowParameter`s plus `is_personal: bool`, which drives the cache key (R9).

---

## 8. Requirement → field traceability

| Requirement | Where it's enforced |
|---|---|
| FR-001 | `ParsedItem.item_key`, `ChannelFeedSeenItem` unique constraint |
| FR-002 | `ChannelFeed.name/url/channel/topic_template/interval_minutes/auth_*` validation |
| FR-007, FR-012, FR-022 | `ChannelFeedSeenItem` (seen-without-message rows) |
| FR-008, FR-009 | `etag`, `last_modified`, `url` updated on permanent redirect |
| FR-013 | `consecutive_failures`, `first_failure_at`, `health_notice_message`, `pause_reason=FAILING` |
| FR-014 | `creator` is `SET_NULL` and display only; the sender is the Feed Bot |
| FR-016, FR-023 – FR-025 | `encrypted_*`, `auth_header_name` validation, `needs_credentials` |
| FR-026 | `AuditLogEventType` additions |
| FR-027, FR-028 | `is_company_network` |
| FR-031, FR-035 | `UserProfile.feed_link_secret` |
| FR-003, FR-039 | `Realm.can_add_channel_feeds_group`, `Realm.enable_feed_links` |
