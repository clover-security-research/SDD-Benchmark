# Data Model: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-11-24

All changes are to existing Django models in `zerver/models/`, with one
schema migration per model change in `zerver/migrations/` (numbered after the
latest migration at implementation time; currently `0818_…`). The research
decisions are in [research.md](./research.md) (R4–R6, R9).

Per AGENTS.md, **database migrations call for a pause and discussion** with
maintainers. The changes below are small (new nullable/defaulted columns and a
constraint swap on a small table). None of them rewrites large tables.

---

## 1. `Stream` (existing, `zerver/models/streams.py`)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `email_in_enabled` | `BooleanField` | `False` (`db_default=False`) | New. Gates the canonical channel address and sender attribution (FR-003). Added to `Stream.API_FIELDS`. |

**Rules**
- Only users who pass the channel-administration check (`can_administer_channel_group`, or organization administrators) can change it.
- Every change writes a `RealmAuditLog` entry (`CHANNEL_PROPERTY_CHANGED`, `extra_data = {property: "email_in_enabled", old_value, new_value}`) and sends a `stream`/`update` event with `property: "email_in_enabled"`.
- Turning it on when there is no canonical address creates one (see §2) with `creator = acting_user`.
- Turning it off doesn't delete the canonical address. It only stops it from being accepted, so turning it back on restores the same address.
- `db_default` is used so the migration doesn't rewrite the `zerver_stream` table.

## 2. `ChannelEmailAddress` (existing, `zerver/models/streams.py`)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `realm` | FK `Realm` | — | existing |
| `channel` | FK `Stream` | — | existing |
| `creator` | FK `UserProfile`, null | — | existing. For the canonical address: the admin who enabled email-in or last regenerated it. Used for the permission check when the sender isn't attributed (FR-010). |
| `sender` | FK `UserProfile` | — | existing. For the canonical address: always the realm's Email Gateway bot (the "gateway identity"). |
| `email_token` | `CharField(32)`, unique | `generate_email_token_for_stream` | existing |
| `date_created` | `DateTimeField` | now | existing. Updated on regeneration. |
| `deactivated` | `BooleanField` | `False` | existing. Set in bulk on channel archival and cleared on unarchive. |
| `is_channel_address` | `BooleanField` | `False` (`db_default=False`) | **New.** `True` for the single canonical channel address (`channel+<id>+<token>@…`). |

**Constraints (replacing `unique_together = ("channel", "creator", "sender")`)**
- `UniqueConstraint(fields=["channel", "creator", "sender"], condition=Q(is_channel_address=False), name="zerver_channelemailaddress_channel_creator_sender_uniq")`. Legacy per-user addresses keep their current uniqueness.
- `UniqueConstraint(fields=["channel"], condition=Q(is_channel_address=True), name="zerver_channelemailaddress_one_channel_address")`. At most one canonical address per channel.
- The existing `(realm, channel)` index stays.

**Rules / validation**
- An inbound `channel+<id>+<token>` address resolves only if a row exists with `email_token = token`, `is_channel_address = True`, `channel_id = id`, `deactivated = False`, the channel is not archived, `channel.email_in_enabled`, and `settings.EMAIL_IN_ENABLED`.
- Legacy addresses (`<name>.<token>` / `<token>`) resolve only to rows with `is_channel_address = False`. The canonical token can't be used in legacy form, which would skip the `email_in_enabled` and channel-id checks.
- **Regeneration** (FR-006): inside `transaction.atomic`, `select_for_update` the row, then set `email_token = generate_email_token_for_stream()`, `creator = acting_user`, `date_created = now`. Write a `RealmAuditLog` entry (new event type `CHANNEL_EMAIL_ADDRESS_REGENERATED`, no token in `extra_data`).
- Legacy rows are unchanged. `GET /streams/{id}/email_address` keeps creating them per user.

**State**

```text
(none) --enable email-in--> Active(token T1)
Active(T1) --regenerate--> Active(T2)      # T1 stops working immediately
Active --disable email-in--> Dormant       # row kept, mail rejected
Dormant --enable email-in--> Active(same token)
Active/Dormant --archive channel--> Deactivated (deactivated=True)
Deactivated --unarchive--> previous state
channel hard-deleted --> row deleted (CASCADE)
```

## 3. `MissedMessageEmailAddress` (existing, `zerver/models/scheduled_jobs.py`) — "Reply token"

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `message` | FK `Message` | — | existing. The message the notification was about. The current channel/topic are read from it when the reply is processed. |
| `user_profile` | FK `UserProfile` | — | existing. The only user the reply can be posted as. |
| `email_token` | `CharField(34)`, unique | — | existing. Legacy: `"mm" + 32 hex`. New reply token: 32 hex. |
| `timestamp` | `DateTimeField` | now | existing (creation time) |
| `times_used` | `PositiveIntegerField` | 0 | existing |
| `expires_at` | `DateTimeField`, null, `db_index=True` | `None` | **New.** `NULL` = legacy unlimited `mm` token. Non-null = reply token with limits. |

**Rules / validation**
- Created as a reply token (with `expires_at = timestamp + settings.EMAIL_IN_REPLY_TOKEN_LIFETIME`, default 30 days) only when `settings.EMAIL_IN_ENABLED` and the notification's message is a channel message. Otherwise a legacy `mm` token is created as today (FR-020).
- A reply token can be used only if `now < expires_at` and `times_used < settings.EMAIL_IN_REPLY_TOKEN_MAX_USES` (default 10). The use count goes up with a conditional atomic update (`filter(id=…, times_used__lt=max).update(times_used=F("times_used") + 1)`). If no row is updated, the token is used up.
- Every use rechecks: `user_profile.is_active`, realm not deactivated, `access_stream_for_send_message(user_profile, current_channel)` and the topic policy (through `check_send_message`).
- Rejected when the authenticated sender resolves to a different active user in the same realm (FR-019).
- Rows with `expires_at < now - 7 days` are deleted by a daily cleanup command.

**State**

```text
Issued --reply (valid, permitted)--> Issued(times_used+1)
Issued --times_used reaches max--> Exhausted   # further replies rejected
Issued --now >= expires_at--> Expired           # further replies rejected
Expired --7 days--> Deleted
```

## 4. `Realm` (existing, `zerver/models/realms.py`) — "Email-in organization settings"

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `email_in_catch_all_channel` | FK `Stream`, null, `on_delete=SET_NULL`, `related_name="+"` | `None` | **New.** `NULL` = catch-all off (FR-030). |
| `email_in_remote_images_enabled` | `BooleanField` | `True` (`db_default=True`) | **New.** FR-026. |

**Rules / validation**
- Only organization administrators can change them, via `PATCH /realm` (`email_in_catch_all_channel_id`, with `-1` = disable, following `zulip_update_announcements_stream_id`; `email_in_remote_images_enabled` in `Realm.property_types`).
- `email_in_catch_all_channel_id` must name a channel in the realm with `invite_only=True` that is not archived (FR-031). This is checked when set **and** when each catch-all message is processed.
- Changes send `realm`/`update` (or `update_dict` for the channel id, matching the other `*_stream_id` settings) events and write `RealmAuditLog` `REALM_PROPERTY_CHANGED`.
- Catch-all applies only to realms reachable through `settings.EMAIL_GATEWAY_CATCH_ALL_REALMS` (R9).

## 5. Inbound message audit record (log entry, not a table)

Written once per processed inbound message to the `zerver.lib.email_mirror`
logger (R11). It is a log line and has no schema migration.

| Field | Source |
|-------|--------|
| `outcome` | one of `posted`, `rejected`, `catch_all`, `dropped` |
| `reason` | reason code (see [contracts/error-reply-email.md](./contracts/error-reply-email.md)) or `-` |
| `error_reply_sent` | bool |
| `from` | claimed `From` address |
| `dmarc` | authentication result (`pass`, `fail`, `none`, `temperror`, `permerror`, `untrusted`) |
| `user_id` | attributed / token user id or `-` |
| `channel_id` | target channel id or `-` |
| `realm` | realm `string_id` or `-` |
| `message_id` | RFC 5322 `Message-ID` |
| timestamp | provided by the log formatter |

Gateway recipient addresses are passed through `redact_email_address` before they are logged.

## 6. Queue payloads (transient)

- `email_mirror` queue event: existing `{rcpt_to, msg_base64}` plus **new optional** `sender_authentication: {"dmarc": str, "header_from": str} | None` and `mail_from: str | None` (envelope sender, for the empty-return-path check). Older events without these keys are treated as unauthenticated.
- `deferred_work` event `email_mirror_fetch_remote_images`: `{message_id: int, realm_id: int, urls: list[str] (≤ 10), expected_content_sha256: str}`. The content hash lets the handler skip the update if someone edited the message in the meantime.

Full payload contracts: [contracts/queue-events.md](./contracts/queue-events.md).

## Entity relationships

```text
Realm 1───* Stream 1───0..1 ChannelEmailAddress(is_channel_address=True)
                 1───*    ChannelEmailAddress(is_channel_address=False)  (legacy, per user)
Realm 0..1──> Stream (email_in_catch_all_channel, private only)
UserProfile 1───* MissedMessageEmailAddress *───1 Message ──> Recipient ──> Stream (current)
```
