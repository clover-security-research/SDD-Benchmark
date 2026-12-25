# Data Model: Email-In Channel Posting

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Each maps to an existing model where one exists.

## 1. Channel Inbound Address → `ChannelEmailAddress` (extend)

Existing model: `zerver/models/streams.py` (~L496). Fields today: `realm`, `channel`, `creator`, `sender`, `email_token` (unique, 32 chars), `date_created`, `deactivated`. Unique together on `(channel, creator, sender)`.

Changes:

| Field | Change | Reason |
|---|---|---|
| `sender` | Keep for now; stop using it as the posting identity for email. Posting identity comes from the authenticated From match (FR-009, FR-011). | Existing rows default to the gateway bot. |
| `email_token` | Keep. Rotation (FR-005) replaces this value and records the old one as invalid. | Replacement must make the old address stop posting. |
| `deactivated` | Repurpose as the per-channel enable flag or add `email_in_enabled` with default `False` (FR-004). Decide during implementation. Recommended: add a new `email_in_enabled` boolean, default `False`, and keep `deactivated` for the existing meaning. | Off until enabled. |
| `unique_together` | Revisit. Recommended: a single active row per channel, unique on `channel` (with `realm` in the index). | One address per channel (FR-001). |

Validation rules:

- `email_token` is unguessable and specific to the channel (FR-001). Generated with the existing generator, `generate_email_token_for_stream` (`zerver/models/streams.py`, L22).
- Replacing the token deletes or invalidates the previous row so that `decode_stream_email_address` raises for the old token (FR-005).
- The address form is `channel+<channel_id>+<token>@<gateway_host>` (FR-001, contracts/inbound-address-format.md).

State transitions:

```text
(no row) --create on first view by admin/subscriber--> disabled
disabled --admin enables--> enabled
enabled  --admin disables--> disabled
enabled|disabled --admin rotates token--> enabled|disabled (new token; old token invalid)
any --channel archived or deactivated--> rejected at post time (FR-013); row kept
```

## 2. Reply Address → `MissedMessageEmailAddress` (extend)

Existing model: `zerver/models/scheduled_jobs.py` (~L52). Fields: `message` (FK), `user_profile` (FK), `email_token` (unique, 34 chars), `timestamp`, `times_used`.

Changes:

- Created for channel notifications as well as missed-message notifications (FR-017). Today only `email_notifications.py` creates them, and only for missed messages.
- Token generation stays random (`generate_missed_message_token`, FR-018).
- No expiry field (FR-019). Access is checked at reply time against `user_profile` (active, realm member, channel access).
- The reply path verifies that the authenticated From account equals `user_profile` (FR-020). Requires a join from the email's sender to the account, which the inbound-auth module provides.
- `times_used` continues to count accepted replies (audit).

Validation rules:

- Token unique and unguessable (FR-018).
- Lookup is by `email_token` only, resolved server-side (FR-018).

Indexes: `email_token` unique (exists). Add an index on `user_profile_id` if reply-history queries are added; not required for the core path.

## 3. Inbound Email Audit → new `InboundEmailAudit` (new table)

Purpose: FR-038 and SC-009.

| Field | Type | Notes |
|---|---|---|
| `id` | auto | |
| `realm` | FK `Realm`, nullable | Null when no realm resolved (unknown address). |
| `sender_address` | `EmailField` | From address as received (after normalization). |
| `sender_auth_result` | short char | `pass`, `fail`, `missing`, `untrusted`. Never a value that grants access. |
| `resolved_user` | FK `UserProfile`, nullable | Set only on match. |
| `target_channel` | FK `Stream`, nullable | Set only when resolved. |
| `kind` | char enum | `channel_post`, `reply`, `catch_all`, `bounce`. |
| `outcome` | char enum | `posted`, `bounced`, `dropped_auth`, `dropped_automatic`. |
| `reason` | char, nullable | Short machine-readable reason, not free text. |
| `timestamp` | `DateTimeField(db_index=True)` | |

Notes:

- Do not store message bodies here (privacy, A19). Sender address is stored as the spec requires (FR-038).
- Rows for `dropped_auth` must not trigger bounce sending (FR-008).

## 4. Raw Inbound Email → new `InboundEmailRaw` (new table) or file store

Purpose: FR-039, troubleshooting, admin-only.

| Field | Type | Notes |
|---|---|---|
| `id` | auto | |
| `received_at` | `DateTimeField(db_index=True)` | Used by the retention job. |
| `raw_bytes_path` or `raw_bytes` | file-store path (preferred) | Avoid large DB rows. Path resolved through the existing upload backend's private-storage helper, to be confirmed. |
| `audit` | FK `InboundEmailAudit`, nullable | Links the raw mail to its outcome. |

Retention: a scheduled job deletes rows and files older than 7 days (FR-039). Access is restricted to server administrators (for example, via a `manage.py` command, not a realm-admin API).

## 5. Bounce → not persisted

A bounce is an outbound email (existing `send_email` path) with a reason and a quoted subject and body (FR-034). The audit row records `kind=bounce` and the reason. No separate table.

Constraints:

- Never includes attachments (FR-035).
- Names the target channel only if the sender can access it (FR-034).
- Not sent to unauthenticated senders (FR-008).

## 6. Catch-All Setting → server setting

- `EMAIL_IN_CATCH_ALL_CHANNEL`: name or ID of a channel in the owning realm, default `None` (off) (FR-036, FR-037, A16). Settings live in `zproject/default_settings.py` with `EMAIL_IN_` prefix.

## 7. Trusted Image Host → server setting

- `EMAIL_IN_TRUSTED_IMAGE_HOSTS`: list of hostnames or CIDRs allowed to bypass the private-address block (FR-027). Default empty.

## 8. Sender-authentication trust → server setting

- `EMAIL_IN_TRUSTED_AUTHSERV_IDS`: list of `authserv-id` values whose `Authentication-Results` headers are trusted (research.md, Decision 1). Default empty, which means the feature cannot attribute mail (fail closed).

## 9. Server switches

- `EMAIL_IN_ENABLED`: master switch (FR-006). Default `False`.
- `EMAIL_IN_RATE_LIMIT_PER_SENDER_PER_HOUR`: default `20` (FR-032, A15).
- `EMAIL_IN_REMOTE_IMAGE_MAX_PER_MESSAGE`: default `20` (plan.md Scale/Scope).

## Relationships

```text
Realm 1─* ChannelEmailAddress *─1 Stream (channel)
UserProfile 1─* MissedMessageEmailAddress *─1 Message
InboundEmailAudit *─0..1 UserProfile
InboundEmailAudit *─0..1 Stream
InboundEmailAudit 1─0..1 InboundEmailRaw
```

## Migration plan

Per `docs/subsystems/schema-migrations.md`:

1. Additive migration: add `email_in_enabled` (default `False`) and new indexes. Add `InboundEmailAudit` and `InboundEmailRaw`. Safe to deploy first.
2. Data migration: no backfill of `email_in_enabled` (all channels off by default, FR-004). Existing `ChannelEmailAddress` rows remain valid for the token-based lookup, but their `sender`-based attribution stops applying once the feature is on. Confirm with the WG before dropping `unique_together` (research.md, unresolved item 3).
3. Constraint change for one-row-per-channel: separate migration after data is verified to have no duplicates per channel.

Each migration is its own commit (AGENTS.md commit discipline).
