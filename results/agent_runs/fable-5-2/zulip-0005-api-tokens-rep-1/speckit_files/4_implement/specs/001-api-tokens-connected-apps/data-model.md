# Phase 1 Data Model: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/api_tokens.py` and are exported from `zerver/models/__init__.py`.
All four new tables are listed in `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (R19). Field
names are the planned ones; types are Django field types.

## Scope catalog (constant, not a table)

`ApiTokenScope` (a `StrEnum` in `zerver/lib/api_tokens.py`):

| Value | Touches messages or uploads (needs a channel list on approver-backed tokens) | Needs an administrator to grant |
|-------|:---:|:---:|
| `messages:read` | yes | no |
| `messages:send` | yes | no |
| `messages:manage` | yes | no |
| `uploads:read` | yes | no |
| `channels:read` | no | no |
| `channels:manage` | no | no |
| `users:read` | no | no |
| `users:manage` | no | yes |
| `organization:manage` | no | yes |

## `ApiToken`

One scoped credential. Never holds a secret.

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm`, CASCADE | Organization the token works in. |
| `user_profile` | FK `UserProfile`, CASCADE | The **token's user**: a human or a bot. Requests act as this user. |
| `kind` | `PositiveSmallIntegerField` | `PERSONAL = 1`, `BOT = 2`, `CONNECTION = 3`. |
| `name` | `CharField(max_length=60)` | For connections, the app's self-declared name until renamed. |
| `scopes` | `ArrayField(CharField)` | Non-empty; each value in `ApiTokenScope`. |
| `is_channel_limited` | `BooleanField(default=False)` | Explicit flag, so a list that becomes empty never means "all channels". |
| `channels` | M2M `Stream` through `ApiTokenChannel` | Meaningful only when `is_channel_limited`. |
| `expires_at` | `DateTimeField` | Required; there is no "never". |
| `created_at` | `DateTimeField` | |
| `created_by` | FK `UserProfile`, SET_NULL, null | Who created it (the bot's owner for bot tokens). |
| `requested_by` | FK `UserProfile`, SET_NULL, null | Connections only: the requester. |
| `approved_by` | FK `UserProfile`, SET_NULL, null | Connections only: who approved. Equals `requested_by` for a self-approved connection. |
| `counted_against` | FK `UserProfile`, CASCADE | Whose 50/10 limit this token counts toward (R15). |
| `last_used_at` | `DateTimeField(null=True)` | Updated at most once a minute. |
| `rotation_interval_days` | `PositiveSmallIntegerField(null=True)` | 1–90; null means automatic rotation is off. Requires `rotation_hook_url`. |
| `rotation_hook_url` | `URLField(null=True, max_length=…)` | `https` only. |
| `rotation_signing_secret` | `CharField(null=True)` | Shown once when rotation is turned on; stored so deliveries can be signed. |
| `next_rotation_at` | `DateTimeField(null=True, db_index=True)` | When the next automatic rotation or retry is due. |
| `rotation_started_at` | `DateTimeField(null=True)` | Set while a rotation's delivery is being retried. |
| `rotation_failed_attempts` | `PositiveSmallIntegerField(default=0)` | 0–6 within one rotation. |
| `expiry_reminder_7d_sent` / `expiry_reminder_1d_sent` | `BooleanField(default=False)` | Reset when the expiry is changed. |
| `revoked_at` | `DateTimeField(null=True)` | Non-null means revoked or disconnected. |
| `revoked_by` | FK `UserProfile`, SET_NULL, null | Null for automatic revocations. |
| `revocation_reason` | `PositiveSmallIntegerField(null=True)` | `REVOKED_BY_USER`, `REVOKED_BY_ADMIN`, `USER_DEACTIVATED`, `PASSWORD_CHANGED`, `UNCLAIMED`. |

**Indexes**: `(user_profile, revoked_at)`, `(requested_by)`, `(realm, revoked_at)`,
`(counted_against)` partial on `revoked_at IS NULL`, `next_rotation_at`.

**Validation rules**

- `name` 1–60 characters, single line (FR-001).
- `scopes` non-empty and from the catalog (FR-002).
- `expires_at` in the future and not later than *now + realm maximum* at creation, approval and
  every expiry edit (FR-012, FR-054).
- `kind = BOT` requires `user_profile.is_bot` and the creator to be the bot's current owner.
- `kind = CONNECTION` with `approved_by != requested_by` (approver-backed) requires
  `is_channel_limited` whenever any scope touches messages or uploads (FR-030).
- Each channel added must be accessible, with content access, to the token's user at that moment
  (FR-019). The requester of an approver-backed connection may only remove channels and shorten
  the expiry (FR-034).
- At most 50 unrevoked, unexpired tokens per human `counted_against`, 10 per bot (FR-011).

**Derived state**

- *Active*: `revoked_at IS NULL AND expires_at > now` and at least one valid `ApiTokenSecret`.
- *Awaiting claim*: active by dates but has no secret yet (approved connection not yet claimed).
- *Approver-backed*: `kind = CONNECTION AND approved_by != requested_by`.

**Who may do what** (enforced in `zerver/lib/api_tokens.py`, used by every view)

| Actor | View | Edit / rotate / set hook | Revoke |
|-------|:---:|:---:|:---:|
| Token's user (human) | yes | yes | yes |
| Owner of the bot that is the token's user | yes | yes | yes |
| Connection's requester | yes | yes, cannot widen | yes |
| Organization administrator (not one of the above) | yes | no | yes |
| Anyone else | no | no | no |

## `ApiTokenChannel`

| Field | Type | Notes |
|-------|------|-------|
| `token` | FK `ApiToken`, CASCADE | |
| `stream` | FK `Stream`, CASCADE | Archived channels stay listed and are shown as unavailable. |

Unique on `(token, stream)`.

## `ApiTokenSecret`

One secret of a token. Normally one row; more during rotation overlap.

| Field | Type | Notes |
|-------|------|-------|
| `token` | FK `ApiToken`, CASCADE | |
| `secret_hash` | `CharField(max_length=64, unique=True)` | Hex SHA-256 of the full `zt_…` secret. |
| `last_four` | `CharField(max_length=4)` | For display. |
| `created_at` | `DateTimeField` | |
| `valid_until` | `DateTimeField(null=True)` | Null for the current secret; rotation sets it to 24 hours later. |

A secret authenticates when its token is active and `valid_until` is null or in the future.

## `ApiTokenConnectionRequest`

An app's proposal for access.

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm`, CASCADE | From the subdomain the app called. |
| `request_id` | `CharField(max_length=32, unique=True)` | Random; appears in the connect link. |
| `poll_secret_hash` | `CharField(max_length=64)` | Hex SHA-256 of the poll secret. |
| `app_name` | `CharField(max_length=60)` | Single line, no control characters. |
| `scopes` | `ArrayField(CharField)` | |
| `channel_ids` | `ArrayField(IntegerField)` | As supplied; not validated against existing channels (FR-021). |
| `requested_expiry_days` | `PositiveSmallIntegerField(null=True)` | Null means 90 days or the realm maximum, whichever is shorter. |
| `rotation_hook_url` | `URLField(null=True)` | |
| `rotation_interval_days` | `PositiveSmallIntegerField(null=True)` | |
| `version` | `PositiveIntegerField(default=1)` | Incremented by every app update. |
| `status` | `PositiveSmallIntegerField` | See below. |
| `requester` | FK `UserProfile`, CASCADE, null | Set when a user clicks **Connect** or **Ask an administrator**. |
| `requester_confirmed_version` | `PositiveIntegerField(null=True)` | Version the requester asked approval for. |
| `approvers_notified_at` | `DateTimeField(null=True)` | Approvers are notified once per request. |
| `decided_by` | FK `UserProfile`, SET_NULL, null | |
| `decided_at` | `DateTimeField(null=True)` | |
| `expands_token` | FK `ApiToken`, CASCADE, null | Set for an expansion request. |
| `issued_token` | FK `ApiToken`, SET_NULL, null | The token created or expanded on approval. |
| `created_at` | `DateTimeField` | |
| `expires_at` | `DateTimeField(db_index=True)` | `created_at` + 24 hours; never extended (FR-022). |

**Status transitions**

```text
PENDING ──(user: Connect, version matches, all within user's access)──────────► APPROVED
PENDING ──(user: Ask an administrator, version matches)────────────────────────► NEEDS_APPROVAL
NEEDS_APPROVAL ──(approver: Approve, version == requester_confirmed_version,
                  all within approver's access, requester still eligible)──────► APPROVED
NEEDS_APPROVAL ──(approver: Decline)───────────────────────────────────────────► DECLINED
NEEDS_APPROVAL ──(app: update)──────────────────────────────────────────────────► PENDING
PENDING ──(user: Decline)───────────────────────────────────────────────────────► DECLINED
APPROVED ──(app: claim; atomic, exactly one winner)─────────────────────────────► CLAIMED
PENDING | NEEDS_APPROVAL | APPROVED ──(expires_at passed)───────────────────────► EXPIRED
```

- The app may update only in `PENDING` and `NEEDS_APPROVAL`.
- Every user transition runs under `select_for_update` on the row and compares the submitted
  `version`; `DECLINED`, `CLAIMED` and `EXPIRED` are final. A second approver's decision finds a
  status other than `NEEDS_APPROVAL` and is told it was already decided.
- `EXPIRED` is computed from `expires_at` on every read, so it does not depend on the hourly
  command having run; an `APPROVED` request that expires has its unclaimed token revoked.
- For an expansion request, approval adds the scopes and channels to `expands_token`, the only
  permitted approver is that token's user, and `CLAIMED` returns no secret.

## `ApiTokenActivity`

The per-token Activity view.

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm`, CASCADE | |
| `token` | FK `ApiToken`, CASCADE | Removed with the token, 90 days after revocation. |
| `event_type` | `PositiveSmallIntegerField` | `CREATED`, `REQUESTED`, `APPROVED`, `CLAIMED`, `ACCESS_CHANGED`, `RENAMED`, `HOOK_CHANGED`, `ROTATED`, `HOOK_DELIVERED`, `HOOK_FAILED`, `REVOKED`, `USED`. |
| `acting_user` | FK `UserProfile`, SET_NULL, null | Null for automatic events and `USED`. |
| `timestamp` | `DateTimeField` | |
| `source_address` | `GenericIPAddressField(null=True)` | For `USED` and user actions. |
| `operation` | `CharField(null=True)` | For `USED`: the view function name. |
| `extra_data` | `JSONField(default=dict)` | Old and new values for changes, HTTP status for hook outcomes. Never a secret. |

Index `(token, timestamp)`. `USED` rows older than 90 days are deleted by the hourly command.

## Changes to existing models

### `Realm`

| Field | Type | Default |
|-------|------|---------|
| `can_create_api_tokens_group` | FK `UserGroup`, RESTRICT | Members system group |
| `can_approve_api_token_connections_group` | FK `UserGroup`, RESTRICT | Administrators system group |
| `api_token_max_lifetime_days` | `PositiveSmallIntegerField(null=True)` | null (no maximum) |

The two group settings are added to `REALM_PERMISSION_GROUP_SETTINGS` and follow the existing
three-migration pattern for group settings (add nullable, backfill, make non-null), as
`can_create_bots_group` did. `api_token_max_lifetime_days` is added to `property_types`.

### `RealmAuditLog`

- New nullable column `acting_api_token_id` (`IntegerField`, not a foreign key), defaulting to the
  current request's token id (R11).
- New `AuditLogEventType` values: `API_TOKEN_CREATED`, `API_TOKEN_CONNECTION_APPROVED`,
  `API_TOKEN_ACCESS_CHANGED`, `API_TOKEN_REVOKED`. `extra_data` carries the token id, name, kind,
  scopes, channel ids, expiry, rotation hook host, requester id and approver id; `modified_user`
  is the token's user and `acting_user` is who did it.

### `ClientDescriptor` (in-memory, serialized on restart)

New attributes `api_token_id`, `api_token_event_types`, `api_token_channel_ids`,
`api_token_expires_at`, all defaulting to `None` in `from_dict` for queues saved before the
upgrade.

## Migrations

New migrations in `zerver/migrations/`, numbered after
`0818_usersetting_web_right_click_opens_message_actions_menu`:

1. Create `ApiToken`, `ApiTokenChannel`, `ApiTokenSecret`, `ApiTokenConnectionRequest`,
   `ApiTokenActivity`.
2. Add the two realm group settings as nullable, and `api_token_max_lifetime_days`.
3. Backfill the two group settings for existing realms.
4. Make the two group settings non-null.
5. Add `RealmAuditLog.acting_api_token_id`.

All are additive, need no downtime, and are reversible. Adding a nullable column without a
database default to `RealmAuditLog` does not rewrite the table.
