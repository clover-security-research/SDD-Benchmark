# Data Model: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in a new module `zerver/models/api_tokens.py`, re-exported from `zerver/models/__init__.py` like the other model modules. Schema changes ship as new migrations after `0818_…` (one migration for new tables, one for `Realm` fields with a `RunPython` backfill of the two group-setting foreign keys to the system groups, following the pattern of earlier `can_*_group` migrations). No existing data is migrated; `UserProfile.api_key` is untouched.

---

## ApiTokenScope (Python enum, not a table)

`zerver/lib/api_token_scopes.py`

| Name (API string) | Bit | Plain-language label (FR-015) |
|---|---|---|
| `read_messages` | 1 | Read messages (history, search, real-time events) |
| `send_messages` | 2 | Send messages (send, reactions, upload) |
| `manage_messages` | 4 | Manage messages (edit, move, delete) |
| `read_channels` | 8 | Read channels (list channels, subscribers, topics) |
| `manage_channels` | 16 | Manage channels (create, settings, subscriptions) |
| `read_users` | 32 | Read users (users, profiles, presence) |
| `manage_users` | 64 | Manage users (deactivate/reactivate, roles, groups) |
| `manage_organization` | 128 | Manage organization (settings, custom emoji, linkifiers, playgrounds) |
| `download_files` | 256 | Download files |

Bits are persisted, so values are never reused or renumbered. The Full access key is treated as having every scope (FR-012) simply by never carrying `api_token_limits`.

## ApiToken

Table `zerver_apitoken`. One credential belonging to one user.

| Field | Type | Notes / validation |
|---|---|---|
| `id` | AutoField | Exposed as `token_id`. |
| `realm` | FK `Realm`, CASCADE | Must equal `user.realm`. |
| `user` | FK `UserProfile`, CASCADE | **Token's user** (FR-003). Human or bot. Guests never (FR-001). |
| `kind` | PositiveSmallInteger | `PERSONAL=1`, `BOT=2`, `CONNECTION=3`. |
| `name` | CharField(60) | 1–60 chars after strip (FR-002); for connections defaults to the app name, user-renamable. |
| `app_name` | CharField(60), null | Connections only; app-provided, displayed as unverified plain text. |
| `scopes` | PositiveIntegerField | Bitmask of `ApiTokenScope`; non-zero (FR-002). |
| `has_channel_limit` | Boolean | `False` = no limit. `True` with zero `ApiTokenChannel` rows is rejected at write time (Edge case "empty channel list"); if all listed channels later disappear the token simply has no channel access. |
| `secret_hash` | CharField(64), unique | `sha256(secret)` hex (FR-006). |
| `secret_last_four` | CharField(4) | Shown in lists. |
| `previous_secret_hash` | CharField(64), unique, null | Set on rotation. |
| `previous_secret_valid_until` | DateTime, null | `rotated_at + 24h` (FR-031). Only the immediately previous secret is kept. |
| `date_created` | DateTime, default now | |
| `created_by` | FK `UserProfile`, SET_NULL, null | Bot owner for bot tokens; approver/user for connections. |
| `expires_at` | DateTime, null, indexed | Null only if realm has no max lifetime (FR-040). Never extended by rotation (FR-031). |
| `last_used_at` | DateTime, null | Updated with hourly sampling (research R10). |
| `revoked_at` | DateTime, null, indexed | Non-null ⇒ token is dead. |
| `revoked_by` | FK `UserProfile`, SET_NULL, null | Null for system revocations. |
| `revocation_reason` | PositiveSmallInteger, null | `USER=1`, `ADMIN=2`, `REQUESTER=3`, `USER_DEACTIVATED=4`, `REQUESTER_DEACTIVATED=5`, `PASSWORD_CHANGED=6`, `UNCLAIMED=7`, `FEATURE_DISABLED` not stored (feature flag is checked at auth). |
| `rotation_interval_days` | PositiveSmallInteger, null | 1–90 (FR-031). |
| `next_rotation_at` | DateTime, null, indexed | `last rotation + interval`; cleared when rotation disabled. |
| `rotation_destination` | URLField(2048), null | https only; validated per research R8. Editable only by token's user (FR-037). |
| `rotation_signing_secret` | CharField(64), null | Random 256-bit hex. Stored retrievably (required to compute HMAC), like `Service.token` for outgoing webhooks; shown once when rotation is enabled, never returned again (FR-044). |
| `requested_by` | FK `UserProfile`, SET_NULL, null | Connections: the requester (FR-026). |
| `approved_by` | FK `UserProfile`, SET_NULL, null | Connections: who approved (self or approver). |
| `expiry_reminder_sent_days` | PositiveSmallInteger, null | 7 or 1; prevents duplicate reminders (FR-042). |

**Derived state**: *active* ⇔ `revoked_at IS NULL AND (expires_at IS NULL OR expires_at > now)`. Elevated connection ⇔ `kind=CONNECTION AND requested_by_id IS NOT NULL AND requested_by_id != user_id`.

**Indexes / constraints**: unique `secret_hash`; unique `previous_secret_hash` (nullable); index `(realm_id, revoked_at)`; index `(user_id, revoked_at)`; index `(requested_by_id)`; partial index on `next_rotation_at WHERE revoked_at IS NULL`; check constraint `scopes > 0`; check `rotation_interval_days BETWEEN 1 AND 90`.

**Permissions (who may do what)**

| Action | Token's user | Bot owner (bot tokens) | Requester (elevated connection) | Admin |
|---|---|---|---|---|
| View metadata / Activity | ✓ | ✓ | ✓ (metadata) | ✓ read-only |
| Rename | ✓ | ✓ | ✓ | – |
| Revoke / disconnect | ✓ | ✓ | ✓ | ✓ |
| Change scopes (narrow), channels, expiry, rotation, destination; rotate manually; test delivery | ✓ | ✓ | ✗ (FR-028) | ✗ |
| Widen scopes/channels | only via update request approved by token's user (FR-029) | ✓ (within bot's permissions) | ✗ | ✗ |

Every edit is re-validated: scopes/channels ⊆ what the token's user can currently do (FR-004, FR-019); expiry ≤ realm max (FR-040).

**State transitions**

```text
            create / approve+issue
                    │
                    ▼
   ┌──────────── ACTIVE ───────────┐
   │  rotate (manual/auto):         │
   │  previous ← current, new secret│ (stays ACTIVE)
   │                                │
   ▼ expires_at passes              ▼ revoke (user/admin/requester/system)
 EXPIRED                          REVOKED
   │                                │
   └──── 30 days (non-connection) ──┴── connections: removed from live lists immediately
                    │
                    ▼
                 DELETED (row removed; lifecycle history kept in RealmAuditLog)
```

## ApiTokenChannel

Table `zerver_apitokenchannel`. The token's channel list.

| Field | Type | Notes |
|---|---|---|
| `token` | FK `ApiToken`, CASCADE | |
| `stream` | FK `Stream`, CASCADE | Same realm. User must have content access when set (FR-019); re-checked per request. Deactivated (archived) streams are ignored at access time. |

Unique `(token, stream)`.

## ApiTokenConnectionRequest

Table `zerver_apitokenconnectionrequest`. An app's proposal for a connection token.

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Internal only. |
| `request_id` | CharField(32), unique | `secrets.token_urlsafe(24)`; used in URLs (FR-021). |
| `realm` | FK `Realm`, CASCADE | From the subdomain of the creating request. |
| `app_name` | CharField(60) | Required, plain text. |
| `scopes` | PositiveIntegerField | Non-zero bitmask. |
| `has_channel_limit` | Boolean | |
| `requested_expiry_days` | PositiveSmallInteger, null | Capped by realm max at approval. |
| `rotation_interval_days` | PositiveSmallInteger, null | Optional proposal. |
| `rotation_destination` | URLField(2048), null | Validated at create/update and again at approval (research R8). |
| `poll_secret_hash` | CharField(64), unique | `sha256(ztp_…)`. |
| `version` | PositiveIntegerField, default 1 | Incremented on every app update (FR-023). |
| `status` | PositiveSmallInteger | See transitions. |
| `requester` | FK `UserProfile`, SET_NULL, null | Bound on first Connect / Ask (Edge case "two users"). |
| `approver` | FK `UserProfile`, SET_NULL, null | Who approved or declined. |
| `updates_token` | FK `ApiToken`, CASCADE, null | Set for update requests (FR-029). |
| `issued_token` | FK `ApiToken`, SET_NULL, null | |
| `date_created` / `date_status_changed` / `approved_at` / `claimed_at` | DateTime | `approved_at`/`date_created` drive 24-hour expiries (FR-022). |
| `creator_ip` | GenericIPAddressField, null | For abuse investigation and rate limiting. |

**ApiTokenConnectionRequestChannel**: `(request FK CASCADE, stream FK CASCADE)`, unique pair. Channel names supplied by the app are resolved to stream IDs within the realm at create/update; unknown names are rejected without revealing whether a private channel exists (treated identically to inaccessible).

**Claim design (single delivery of the secret)**: approval creates the `ApiToken` with a freshly generated secret whose plaintext is encrypted with a key derived from the request's poll secret (HKDF-SHA256 of the poll secret, AES-GCM via the `cryptography` dependency already used with `AESGCM` in `zerver/views/auth.py`) and stored in `claim_ciphertext` (BinaryField, null). The server cannot decrypt it without the poll secret, which only the app has. The first successful claim decrypts, returns the secret, clears `claim_ciphertext` and sets status `CLAIMED` in the same transaction (`select_for_update`), so the secret is returned exactly once (FR-027). Self-approved update requests issue no new secret and therefore carry no ciphertext.

| Field (added) | Type | Notes |
|---|---|---|
| `claim_ciphertext` | BinaryField, null | Cleared on claim or expiry. |

**Status transitions**

```text
 PENDING(1) ──Connect (all grantable, version matches)──▶ APPROVED(3) ──claim──▶ CLAIMED(4)
    │  ▲                                                     │
    │  └── app update (version+1; re-evaluates grantability) │ 24h unclaimed → EXPIRED(6) + token revoked (UNCLAIMED)
    │                                                        │
    ├──Ask an administrator (binds requester)──▶ NEEDS_APPROVAL(2) ──approve──▶ APPROVED(3)
    │                                              │   ▲
    │                                              │   └── app update (version+1)
    │                                              └──decline──▶ DECLINED(5)
    └── 24h after creation without approval ──▶ EXPIRED(6)
```

Update requests (`updates_token` set) skip the claim step: on approval the existing token's scopes/channels are widened in place, its secret is unchanged (FR-029, US7 AS4), and status goes straight to `CLAIMED`.

## ApiTokenActivity

Table `zerver_apitokenactivity`. Per-token Activity tab (FR-045).

| Field | Type | Notes |
|---|---|---|
| `token` | FK `ApiToken`, CASCADE | History beyond token deletion lives in `RealmAuditLog`. |
| `event_type` | PositiveSmallInteger | `CREATED, REQUESTED, APPROVED, CLAIMED, SCOPES_CHANGED, CHANNELS_CHANGED, EXPIRY_CHANGED, ROTATION_SETTINGS_CHANGED, ROTATION_DESTINATION_CHANGED, ROTATED, DELIVERY_SUCCEEDED, DELIVERY_FAILED, RENAMED, REVOKED, USED`. |
| `acting_user` | FK `UserProfile`, SET_NULL, null | Null for system actions. |
| `event_time` | DateTime, indexed | |
| `ip_address` | GenericIPAddressField, null | Set for `USED`. |
| `endpoint` | CharField(120), null | `METHOD route` for `USED`, e.g. `GET messages`. |
| `extra_data` | JSONField | Old/new values (names, scope strings, channel IDs, status codes). Never secrets or response bodies. |

`USED` rows: at most one per (token, endpoint, hour); deleted after 90 days. Index `(token_id, event_time)`.

## ApiTokenRotationDelivery

Table `zerver_apitokenrotationdelivery`. Pending delivery of a rotated secret.

| Field | Type | Notes |
|---|---|---|
| `token` | FK `ApiToken`, CASCADE | |
| `encrypted_payload` | BinaryField | Payload containing the new secret, encrypted at rest with AES-GCM under a key derived (HKDF) from `settings.SECRET_KEY`, via a small helper in `zerver/lib/api_tokens.py`; deleted after success or final failure. |
| `attempts` | PositiveSmallInteger | 0–6 (1 initial + 5 retries, FR-035). |
| `next_attempt_at` | DateTime, indexed | Backoff 5, 10, 20, 40, 45 min. |
| `last_status_code` | PositiveSmallInteger, null | |
| `last_result` | PositiveSmallInteger, null | `SUCCESS, HTTP_ERROR, TIMEOUT, NOT_ALLOWED, REDIRECT_NOT_FOLLOWED, CONNECTION_ERROR`. |

A newer rotation for the same token supersedes (deletes) an undelivered older delivery, since that secret is no longer the current one.

## RealmAuditLog additions

New `AuditLogEventType` values (research R10): `API_TOKEN_CREATED`, `API_TOKEN_APPROVED`, `API_TOKEN_SCOPES_WIDENED`, `API_TOKEN_CHANNELS_CHANGED`, `API_TOKEN_ROTATION_DESTINATION_CHANGED`, `API_TOKEN_REVOKED`, `API_TOKEN_CONNECTION_DECLINED`. `modified_user` = token's user; `acting_user` = actor (null for system); `extra_data` contains `token_id`, `name`, `kind`, `scopes`, `channel_ids`, `requested_by_id`, `revocation_reason`. Retained per the realm's normal audit-log retention, independent of `ApiToken` deletion (FR-046, FR-047). Automatic rotations, deliveries and usage are **not** written here.

## Realm additions

| Field | Type | Default | Edit permission |
|---|---|---|---|
| `can_create_api_tokens_group` | FK `UserGroup` (group-setting) | `role:members` | Administrators |
| `can_approve_api_token_connections_group` | FK `UserGroup` (group-setting) | `role:administrators` | Owners |
| `max_api_token_lifetime_days` | PositiveSmallInteger, null | null (none) | Administrators; allowed {null, 30, 90, 180, 365} |

Both group settings are registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `allow_everyone_group=False`; guests are additionally excluded in code (FR-001, FR-026). Changes go through the existing `do_change_realm_permission_group_setting` / `do_set_realm_property` actions, so they get existing `realm` update events and audit logs. Lowering `max_api_token_lifetime_days` shortens live tokens (FR-040).

## Non-persisted runtime types

- `ApiTokenLimits` (frozen dataclass, `zerver/lib/api_tokens.py`): `token_id: int`, `scopes: ApiTokenScope`, `channel_ids: frozenset[int] | None`. Attached as `UserProfile.api_token_limits` (class attribute default `None`) on the per-request user object, and as `RequestNotes.api_token`. Full access key and session requests have `None`.
- `EndpointTokenPolicy` (frozen dataclass, `zerver/lib/api_token_scopes.py`): `scope: ApiTokenScope | Literal["any"]`, `channel_limit_aware: bool`.
- `ClientDescriptor` (Tornado) gains `api_token_id`, `api_token_event_types`, `api_token_channel_ids`, persisted in its `to_dict`/`from_dict` for queue dumps across Tornado restarts.

## Relationships overview

```text
Realm 1─* ApiToken *─1 UserProfile (token's user)
                 │ *─0..1 UserProfile (requested_by / approved_by / created_by / revoked_by)
                 ├─* ApiTokenChannel *─1 Stream
                 ├─* ApiTokenActivity
                 └─* ApiTokenRotationDelivery
Realm 1─* ApiTokenConnectionRequest ─0..1 ApiToken (issued_token / updates_token)
                 └─* ApiTokenConnectionRequestChannel *─1 Stream
Realm 1─* RealmAuditLog (API_TOKEN_* events, survive token deletion)
```
