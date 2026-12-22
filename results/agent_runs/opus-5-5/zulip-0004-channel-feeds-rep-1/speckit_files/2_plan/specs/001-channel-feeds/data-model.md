# Data Model: Channel Feeds

**Feature**: `001-channel-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All models live in the `zerver` app. New tables go in a new module
`zerver/models/incoming_feeds.py`, re-exported from
`zerver/models/__init__.py` like the other model modules. Naming
rationale (`incoming_feed`, not `channel_feed`): [research.md R1](./research.md#r1-naming-channel-feed-already-means-something-in-zulip).

Schema changes require migrations (see
`docs/subsystems/schema-migrations.md`); AGENTS.md asks for a pause to
discuss them — this plan is that discussion's input.

---

## 1. `IncomingFeed` (new table `zerver_incomingfeed`)

An external feed subscription owned by an organization.

| Field | Type | Notes / validation |
|---|---|---|
| `id` | `AutoField` | |
| `realm` | FK `Realm`, `CASCADE` | Denormalised from `channel.realm` for realm-scoped queries/exports. Must equal `channel.realm_id`. |
| `name` | `CharField(max_length=60)` | Required, stripped, non-empty. Default: feed title (truncated). `MAX_NAME_LENGTH = 60`. |
| `url` | `TextField` | Full address, including query values. **Never serialised directly**; only via `redact_feed_url` (R9). Scheme `http`/`https`; no userinfo (FR-001); max 2,000 chars. |
| `channel` | FK `Stream`, `CASCADE` | Destination channel. FR-005 enforced on create/move. |
| `topic_template` | `CharField(max_length=MAX_TOPIC_NAME_LENGTH)` | May contain `{feed}`, `{author}`. Default `"{feed}"`. Empty rendered result → feed name; result truncated to `MAX_TOPIC_NAME_LENGTH`. |
| `interval_minutes` | `PositiveSmallIntegerField` | One of `5, 15, 30, 60` (`IntervalEnum`); default 15. |
| `auth_type` | `PositiveSmallIntegerField` | `AuthType.NONE=1`, `BASIC=2`, `HEADER=3`. |
| `auth_username` | `CharField(max_length=200, null=True)` | Basic username. Not secret (exported in OPML). |
| `auth_header_name` | `CharField(max_length=100, null=True)` | Header token name. Must be an RFC 7230 token and not in `FORBIDDEN_AUTH_HEADER_NAMES` (`host`, `content-length`, `transfer-encoding`, `connection`, `cookie`, `te`, `upgrade`, `proxy-*`, `keep-alive`, `trailer`, `expect`) (FR-027). |
| `encrypted_secret` | `BinaryField(null=True)` | AES-256-GCM `nonce‖ciphertext` of password/token; AD = `feed.id` + `secret_origin` (R8). **Never serialised or exported.** |
| `secret_origin` | `CharField(max_length=300, null=True)` | `scheme://host:port` the secret was entered for. If `origin(url) != secret_origin`, the secret is unusable and is cleared on save (FR-021). |
| `is_company_network` | `BooleanField(default=False)` | Only settable by admins when `settings.INCOMING_FEEDS_COMPANY_NETWORK_ENABLED` (FR-028/029). |
| `creator` | FK `UserProfile`, `SET_NULL`, null | Display only; never used for sending or permission after creation except FR-017 creator branch. |
| `date_created` | `DateTimeField(default=timezone_now)` | Preserved across edits (FR-020). |
| `paused` | `BooleanField(default=False)` | |
| `paused_reason` | `PositiveSmallIntegerField(null=True)` | `PausedReason.USER=1`, `FAILING=2`, `CHANNEL_ARCHIVED=3`, `PLAN=4`, `NEEDS_SECRET=5`. `NULL` when not paused. |
| `posted_initial_items` | `BooleanField(default=False)` | `False` until the first successful fetch applied FR-008's "three newest" rule. |
| `next_fetch_time` | `DateTimeField(db_index=True)` | Scheduler cursor (R3). Set to `now` on create/resume/URL change. |
| `etag` | `TextField(null=True)` | Conditional-request validator (FR-009). Cleared on URL change. |
| `last_modified` | `TextField(null=True)` | Ditto. |
| `last_fetch_time` | `DateTimeField(null=True)` | |
| `last_fetch_status` | `PositiveSmallIntegerField(null=True)` | `FetchStatus.OK`, `NOT_MODIFIED`, `HTTP_ERROR`, `CONNECTION_ERROR`, `TIMEOUT`, `TOO_LARGE`, `TOO_MANY_REDIRECTS`, `PARSE_ERROR`, `BLOCKED_ADDRESS`, `CANNOT_POST`, `NEEDS_SECRET`. |
| `last_fetch_http_status` | `PositiveSmallIntegerField(null=True)` | |
| `last_fetch_error` | `CharField(max_length=500, null=True)` | Short, human-readable; never contains secrets or unredacted URLs. |
| `consecutive_failures` | `PositiveIntegerField(default=0)` | Reset on success (FR-015). |
| `failure_run_started_at` | `DateTimeField(null=True)` | Time of first failure in the current run. |
| `failure_notice_message` | FK `Message`, `SET_NULL`, null | The single health notice for the current run. |

**Indexes / constraints**

- `Index(fields=["next_fetch_time"], condition=Q(paused=False), name="zerver_incomingfeed_due")` – scheduler scan.
- `Index(fields=["channel"])` – Channel settings → Feeds.
- `Index(fields=["realm"])`.
- `CheckConstraint`: `interval_minutes IN (5, 15, 30, 60)`; `(auth_type = NONE) OR (encrypted_secret IS NOT NULL OR paused)`.

**Derived values (not stored)**

- `url_host` = `urlsplit(url).hostname` (panel column, FR-022).
- `redacted_url` = `redact_feed_url(url)`; `url_has_hidden_values`.
- `has_secret` = `encrypted_secret is not None` (FR-024 "a secret is set").

### State transitions

```text
                 create / import (no secret needed)
                         │
                         ▼
   ┌──────────────► ACTIVE (paused=False) ◄─────────────────────────┐
   │                     │  fetch ok → failures=0                   │
   │                     │  fetch fail ×3 → notice posted           │
   │                     │  fetch fail ≥7d since run start          │
   │                     ▼                                          │
   │          PAUSED(reason=FAILING) + notice edited                │
   │                                                                │
   │ resume / edit   PAUSED(USER)  ◄── maintainer pauses            │
   │ (maintainer)    PAUSED(CHANNEL_ARCHIVED) ◄── do_deactivate_stream
   │                 PAUSED(PLAN) ◄── plan downgrade                │
   └──────────────── PAUSED(NEEDS_SECRET) ◄── import / origin change│
                         (resume allowed only once secret entered) ─┘

   delete (maintainer) or channel row deleted → row and its items removed
```

Resume (any reason) sets `paused=False`, `paused_reason=NULL`,
`next_fetch_time=now`, `consecutive_failures=0`,
`failure_run_started_at=NULL`. Resume from `NEEDS_SECRET` requires
`auth_type == NONE` or a usable secret, and no hidden query values
left from an import. Resume from `PLAN` requires
`realm.incoming_feeds_available()`.

---

## 2. `IncomingFeedItem` (new table `zerver_incomingfeeditem`)

Record that an item of a feed has been seen (R7).

| Field | Type | Notes |
|---|---|---|
| `id` | `BigAutoField` | Large table. |
| `feed` | FK `IncomingFeed`, `CASCADE` | |
| `item_key_hash` | `BinaryField(max_length=32)` | SHA-256 of the item key (guid/id → link → `title\0date`) (FR-002). |
| `message` | FK `Message`, `SET_NULL`, null | Set if posted; `NULL` for "seen but not posted" (FR-008, FR-014). |
| `date_seen` | `DateTimeField(default=timezone_now)` | |

**Constraints**: `UniqueConstraint(fields=["feed", "item_key_hash"],
name="zerver_incomingfeeditem_feed_item_key_unique")`.

**Retention**: rows are kept for the feed's lifetime (needed for
SC-003). To bound growth for very chatty feeds, items not present in
the last 30 fetch responses and older than 180 days may be pruned by
the worker; an item that reappears after pruning is treated as new.
(This is a reasonable default recorded here; it does not affect any
acceptance scenario.)

---

## 3. `UserProfile.feed_link_secret` (new column)

| Field | Type | Notes |
|---|---|---|
| `feed_link_secret` | `CharField(max_length=32, default=generate_feed_link_secret)` | Random; never serialised, never in events, never in realm export (listed with `api_key` in `zerver/lib/export.py` exclusions). Rotated by `do_reset_feed_link_secret`, `do_deactivate_user`, and `do_reactivate_realm` (FR-037, FR-039). |

Migration: add field with a callable default in a 3-step pattern
(add nullable → backfill with random values in batches → set
non-null), as other per-user random fields have been added.

---

## 4. `Realm.can_add_incoming_feeds_group` (new column)

FK `UserGroup`, `RESTRICT`, added to
`Realm.REALM_PERMISSION_GROUP_SETTINGS`:
`GroupPermissionSetting(allow_nobody_group=True,
allow_everyone_group=False, default_group_name=SystemGroups.MEMBERS)`
(FR-004). Migration backfills each realm's `role:members` system
group, following the pattern of earlier realm group-setting
migrations (add nullable → backfill → non-null).

---

## 5. Feed Bot (new realm internal bot)

`settings.REALM_INTERNAL_BOTS += [{"var_name": "FEED_BOT",
"email_template": "feed-bot@%s", "name": "Feed Bot"}]`,
`FEED_BOT = "feed-bot@zulip.com"` (R2). A `UserProfile` per realm,
`bot_type=DEFAULT_BOT`, `bot_owner=self`. Data migration creates it
for existing realms (via the same logic as
`setup_realm_internal_bots`, inlined in the migration as migrations
must not import app code that may change later). Added to
`zerver/lib/test_fixtures.py` checks automatically because they
already hash `REALM_INTERNAL_BOTS`.

---

## 6. `RealmAuditLog` event types (new values)

In `AuditLogEventType`:

| Name | Value block | `modified_*` | `extra_data` |
|---|---|---|---|
| `USER_FEED_LINKS_RESET` | `136` (next free in the 1xx user block) | `modified_user` | `{}` |
| `INCOMING_FEED_CREATED` | `950` (free range after `CHANNEL_FOLDER_*` 90x, like `NAVIGATION_VIEW_*` 85x) | — | `{"incoming_feed_id", "name", "channel_id", "url": redacted}` |
| `INCOMING_FEED_UPDATED` | `951` | — | `{"incoming_feed_id", "changed_fields": [names], "old_value"/"new_value"` for non-secret fields only, URLs redacted}` |
| `INCOMING_FEED_DELETED` | `952` | — | `{"incoming_feed_id", "name", "channel_id"}` |
| `INCOMING_FEED_COMPANY_NETWORK_CHANGED` | `953` | — | `{"incoming_feed_id", "old_value", "new_value"}` |

`acting_user` is always set (FR-046). Feed IDs live in `extra_data`
instead of a new FK so deleted feeds keep their history.

---

## 7. Server settings (`zproject/default_settings.py` / secrets)

| Setting | Default | Notes |
|---|---|---|
| `INCOMING_FEEDS_ENABLED` | `True` | Server-wide feeds-in switch (FR-048). |
| `INCOMING_FEEDS_COMPANY_NETWORK_ENABLED` | `False` | Forced `False` when `CORPORATE_ENABLED` (FR-028). |
| `INCOMING_FEEDS_DENIED_NETWORKS` | `[]` | Extra CIDRs blocked for company-network fetches (FR-030); built-in list is always applied. |
| `incoming_feeds_credentials_key` (secret) | generated | `zulip-secrets.conf`; if absent, auth feeds can't be added/edited (FR-025). |
| Rate-limit domains | see R13 | `incoming_feed_preview_by_user`, `feed_links_by_ip`. |

Documented in `zproject/prod_settings_template.py` and
`docs/production/` per the existing settings-documentation pattern.

---

## 8. Relationships summary

```text
Realm 1───* IncomingFeed *───1 Stream (channel)
              │  │
              │  └──* IncomingFeedItem ──0..1 Message
              ├──0..1 UserProfile (creator, display only)
              └──0..1 Message (failure_notice_message)
Realm 1───1 UserGroup (can_add_incoming_feeds_group)
Realm 1───1 UserProfile (Feed Bot, REALM_INTERNAL_BOTS)
UserProfile.feed_link_secret ── signs ──► feed links (not stored)
```

---

## 9. Realm export / import

- `zerver/lib/export.py`: add `zerver_incomingfeed` (excluding
  `encrypted_secret`, `secret_origin`, `etag`, `last_modified`, and with
  `url` replaced by its redacted form) and `zerver_incomingfeeditem`
  (needed so imported feeds don't repost) to the realm config;
  exclude `feed_link_secret` from `zerver_userprofile`.
- `zerver/lib/import_realm.py`: remap FKs; imported feeds with
  `auth_type != NONE` or with hidden query values get
  `paused=True, paused_reason=NEEDS_SECRET`; all get
  `is_company_network=False`; every user gets a fresh
  `feed_link_secret`.
