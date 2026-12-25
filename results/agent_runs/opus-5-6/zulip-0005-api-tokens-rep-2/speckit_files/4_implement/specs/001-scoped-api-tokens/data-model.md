# Data Model: API Tokens & Connected Apps

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/api_tokens.py`. Times are UTC.

## ApiToken

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `user_profile` | FK UserProfile | The token's user |
| `kind` | small int | personal, bot, connection |
| `name` | char(60) | Control and invisible characters removed; not empty |
| `scopes` | JSON list of strings | At least one, all from the nine scopes |
| `has_channel_limit` | bool | True with no channels means no channel access |
| `channels` | M2M Stream | Used only when `has_channel_limit` |
| `created_by` | FK UserProfile | For a bot token, the owner who created it |
| `date_created`, `expires_at` | datetime | `expires_at` is required |
| `last_used_at`, `last_used_ip` | nullable | Written by the activity worker |
| `requester`, `approver` | nullable FK UserProfile | Connections only |
| `revoked_at`, `revoked_by`, `revoked_reason` | nullable | manual, disconnected, user deactivated, requester deactivated, password changed |
| `rotation_interval_days` | nullable small int | 1–90; requires `rotation_hook_url` |
| `rotation_hook_url` | URL, may be empty | `https` only |
| `rotation_signing_secret` | binary, nullable | Encrypted |
| `next_rotation_at` | nullable datetime | |
| `next_expiry_reminder_at` | nullable datetime | 7 days, then 1 day before expiry |

**Active** means not revoked and not past `expires_at`. An **elevated connection** has `requester != user_profile`.

**Indexes**: active tokens by `user_profile`, `requester` and `realm`; partial indexes on `next_rotation_at` and `next_expiry_reminder_at` for tokens not revoked.

Rows are never deleted by any user action.

### Rules

- At most 50 active tokens per human and 10 per bot, including approved but unclaimed connections. Checked with the user row locked.
- `expires_at` is in the future and no later than `date_created + max_api_token_lifetime_days`, when a maximum is set. Existing tokens over a lowered maximum are flagged, and comply on their next change of expiry.
- Every channel is in the same organization and accessible to the token's user when added.
- Scopes change only when an addition is approved.

## ApiTokenSecret

| Field | Type | Notes |
|---|---|---|
| `token` | FK ApiToken | |
| `secret_hash` | char(64), unique | SHA-256, hexadecimal |
| `last_four` | char(4) | |
| `created_at` | datetime | |
| `valid_until` | nullable datetime | Null for the current secret |

One row per token has a null `valid_until`, enforced by a partial unique index. Rotation sets the current row's `valid_until` to 24 hours ahead, or token expiry if sooner, ends any older row immediately, and inserts the new one.

## ApiTokenRotationDelivery

| Field | Type | Notes |
|---|---|---|
| `token` | FK ApiToken | |
| `encrypted_secret` | binary, nullable | Erased when the delivery finishes |
| `previous_valid_until` | datetime | Sent in the payload |
| `attempts` | small int | Up to 6 |
| `next_attempt_at` | nullable datetime | Also serves as the lease |
| `status` | small int | pending, succeeded, failed, canceled |
| `last_status_code`, `last_error` | nullable | No response body |

Starting another rotation or revoking the token cancels a pending delivery and erases its secret.

## ApiTokenRequest

| Field | Type | Notes |
|---|---|---|
| `request_id` | char(32), unique | Random; used in URLs |
| `realm` | FK Realm | |
| `polling_secret_hash` | char(64) | |
| `app_name` | char(60) | Shown as plain text, marked unverified |
| `target_token` | nullable FK ApiToken | Set for additions |
| `scopes` | JSON list | |
| `has_channel_limit` | bool | |
| `requested_channels` | JSON list | `{requested, stream_id or null}` |
| `requested_expires_in_days` | nullable int | Default 365, or the maximum if shorter |
| `rotation_hook_url`, `rotation_interval_days` | | Interval defaults to 30 when a hook is given |
| `version` | int | Starts at 1; increases on every app update |
| `status` | small int | See below |
| `requester`, `decided_by` | nullable FK UserProfile | |
| `approved_expires_at` | nullable datetime | |
| `created_token` | nullable FK ApiToken | |
| `date_created`, `escalated_at`, `decided_at`, `claimed_at` | datetime | |
| `deadline` | datetime | |

### States

| From | Action | To | Deadline |
|---|---|---|---|
| — | App proposes | `pending` | 24 hours after creation |
| `pending` | Requester with all access approves | `approved` | 24 hours after approval |
| `pending` | Requester asks an administrator | `needs_approval` | 7 days after asking |
| `needs_approval` | Eligible approver approves | `approved` | 24 hours after approval |
| `pending`, `needs_approval` | Eligible person declines | `declined` | — |
| `approved` | App claims, access still held | `claimed` | — |
| `approved` | App claims, access no longer held | `expired` | — |
| any undecided or approved | Deadline passes | `expired` | — |

- `expired` is computed from `deadline` on read, so no job is needed for correctness.
- All transitions lock the row. Approval also requires the shown `version` to match.
- Apps can update only `pending` and `needs_approval` requests. Updates never change `deadline`.
- Apps see `needs_approval` as `pending`.
- For additions, approval changes the target token immediately and moves straight to `claimed`. Only the token's user can approve; on an elevated connection its requester can only ask them.
- Declining an unclaimed request that no one has taken is allowed to anyone who could connect it.
- Deactivating the requester or approver expires their open requests.

## ApiTokenEvent

Permanent lifecycle history, separate from `RealmAuditLog`.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `token` | nullable FK ApiToken | Null until a requested token exists |
| `request` | nullable FK ApiTokenRequest | |
| `event_type` | small int | |
| `acting_user` | nullable FK UserProfile | Null for app or system actions |
| `event_time` | datetime | |
| `ip_address` | nullable | |
| `extra_data` | JSON | Old and new values; never a secret or response body |

**Types**: created, requested, request updated, escalated, approved, declined, claimed, renamed, channels changed, expiry changed, hook changed, rotation settings changed, access added, rotated, delivery succeeded, delivery failed, test delivery, revoked, expired.

## ApiTokenUsage

| Field | Type |
|---|---|
| `token` | FK ApiToken |
| `hour` | datetime, start of the hour |
| `endpoint` | char(50) |
| `ip_address` | IP address |
| `count` | int |
| `last_used_at` | datetime |

Unique on `(token, hour, endpoint, ip_address)`. Deleted after 90 days.

## Changes to existing models

| Model | Change |
|---|---|
| `Realm` | `can_create_api_tokens_group`: default Members, never Everyone |
| `Realm` | `can_approve_app_connections_group`: default Administrators, never Everyone, owners only can change |
| `Realm` | `max_api_token_lifetime_days`: nullable; 30, 90, 180 or 365 |
| `RealmAuditLog` | `acting_api_token`: nullable FK, callable default |
| `AbstractAttachment` | `uploaded_by_api_token`: nullable FK, `SET_NULL` |

`max_api_token_lifetime_days` joins `Realm.property_types`. The groups join `REALM_PERMISSION_GROUP_SETTINGS`.

## Migrations

Zulip Cloud runs the previous release against the new schema, so each step must work with old code.

1. Create the new tables.
2. Add the nullable maximum lifetime and nullable group columns.
3. Fill in the group defaults in batches.
4. Make the group columns required, following the most recent group-setting migrations.
5. Add the nullable columns to `RealmAuditLog`, `Attachment` and `ArchivedAttachment`, creating indexes concurrently.

Before step 4, confirm that realms created by the previous release during deployment do not violate the constraint; otherwise defer it as `docs/subsystems/schema-migrations.md` describes.
