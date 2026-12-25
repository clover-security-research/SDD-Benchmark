# Phase 1 Data Model: Plugin Hub

**Feature**: `001-plugin-hub` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Tables are created by a new migration group in `pkg/services/sqlstore/migrations/pluginhub/`. "Hub" tables exist on every instance but are only written on an instance running in `hub` mode; "Stack" tables are written on every Hub-enabled instance (a hub is also a stack).

Conventions: `uid` is a generated short UID; times are UTC; every hub table has `account_id` and every query filters on it (FR-014, FR-050). Columns marked 🔒 are encrypted with `secrets.Service` and have no API serializer.

## Hub tables

### `plugin_hub_entry` — Catalog Entry (FR-001–006, FR-016)

| Field | Type | Notes |
|-------|------|-------|
| `uid` | string, PK | |
| `account_id` | string | |
| `plugin_id` | string | Validated against the plugin id pattern; not a core or public id (R-16) |
| `version` | string | Valid semver |
| `plugin_type` | string | From archive `plugin.json` (`datasource`, `app`, `panel`, …) |
| `name`, `description` | string | From archive `plugin.json`; descriptive tier |
| `signature_level` | string | Always the verified level `account`; never taken from the request |
| `archive_url` | string | https, registered host |
| `archive_sha256` | string | Archive fingerprint computed by the hub |
| `manifest` | text | Clear-signed manifest (see [contracts/signed-manifest.md](./contracts/signed-manifest.md)) |
| `manifest_digest` | string | SHA-256 of `manifest` bytes; what stacks match at load |
| `key_id` | string | Account key that signed the manifest |
| `root_urls` | JSON string[] | Exact stack URLs, each a registered stack at submission |
| `requested_permissions` | JSON | `iam` / role registrations parsed from `plugin.json`, shown at review |
| `file_list` | JSON | `[{path, sha256, size}]` |
| `assets` | JSON | `[{path, url, sha256}]` |
| `internal` | bool | Plugin id was on the internal list at submission |
| `status` | enum | `submitted`, `approved`, `revoked` |
| `submitted_by` / `submitted_by_kind` | string | User UID / `user` or `service-account` |
| `submitted_at` | time | |
| `decided_by`, `decided_at` | string, time | Approver, decliner or revoker |
| `approved_at` | time, nullable | Set on approval and kept through a later revocation; a revoked entry without it was declined and is never sent to stacks |
| `decision_reason` | string | Required for decline and revoke |
| `template_uid` | string, nullable | FK → `plugin_hub_template` |

- **Unique**: (`account_id`, `plugin_id`, `version`). A resubmission of an existing pair is refused with a conflict and changes nothing (US1.6, FR-002).
- **Immutable**: no update statement exists for any column except `status`, `decided_by`, `decided_at`, `approved_at`, `decision_reason`.
- **State transitions** (FR-003), each a single conditional update on the current status:

```text
submitted ──approve──▶ approved ──revoke──▶ revoked
    └──────decline──────────────────────────▶ revoked
```

  - `approve` additionally requires: actor ≠ `submitted_by`; actor is an interactive user with curate; archive refetched from a still-registered source and its SHA-256 equals `archive_sha256`; id still not core/public; `key_id` not retired.
  - No transition leaves `revoked`.

### `plugin_hub_template` — Shared Configuration Template (FR-037–041)

| Field | Type | Notes |
|-------|------|-------|
| `uid` | string, PK | |
| `account_id` | string | |
| `settings` | JSON | Non-secret: `name`, `url`, `access`, `basicAuth`, `basicAuthUser`, `jsonData` |
| `secure_field_names` | JSON string[] | The only credential information ever serialized |
| `secure_values` 🔒 | blob | Map name → value, encrypted before first write |
| `digest` | string | Hash of settings + field names + keyed HMAC of values; used for the review diff |

Created only together with its entry; never updated. Only valid when the entry's `plugin_type` is `datasource`.

### `plugin_hub_key` — Account Signing Key / Trusted Key Set (FR-019–022)

| Field | Type | Notes |
|-------|------|-------|
| `key_id` | string, PK with `account_id` | Hub-generated, `acct-` prefix |
| `account_id` | string | |
| `public_key` | text | Armored |
| `private_key` 🔒 | blob, nullable | Null for imported verify-only keys |
| `state` | enum | `active`, `trusted`, `retired` |
| `created_by`, `created_at`, `retired_by`, `retired_at` | | |

- Exactly one `active` key per account (enforced by conditional update inside a transaction).
- Transitions: `trusted → active` (previous active becomes `trusted`), `active|trusted → retired`; `retired` is terminal. The active key can only be retired after another key is made active.

### `plugin_hub_source` — Registered Artifact Source (FR-025–026)

| Field | Type | Notes |
|-------|------|-------|
| `uid`, `account_id` | | |
| `host` | string | Normalised exact host; unique per account with `port` |
| `port` | int | Default 443 |
| `kind` | enum | `artifact_store` (the account's configured store) or `additional` |
| `allow_internal` | bool | Deliberate registration of an internal address |
| `auth_header` 🔒 | blob, nullable | Sent only to this exact host, never across redirects |
| `created_by`, `created_at` | | |

### `plugin_hub_internal_id` — Internal Plugin Identifiers (FR-018)

`account_id`, `plugin_id` (unique together), `created_by`, `created_at`.

### `plugin_hub_stack` — Stack registration

| Field | Type | Notes |
|-------|------|-------|
| `stack_id`, `account_id` | string | Unique together |
| `app_url` | string | Exact URL used for scope matching |
| `credential_hash` | string | Hash of the per-stack credential; plaintext is shown once at registration |
| `last_seen_at`, `last_snapshot_version` | | |

### `plugin_hub_grant` — Account-level role grants (FR-009)

`account_id`, `user_uid`, `role` (`submit` | `curate`), `granted_by`, `granted_at`. Written only by the account-admin endpoint.

### `plugin_hub_rollout_lease` / `plugin_hub_stack_report` (FR-036)

- Lease: `uid` (PK), `account_id`, `entry_uid`, `stack_id`, `expires_at`. Count of unexpired leases per entry is bounded.
  - Addition: `uid` is the `leaseId` the sync contract returns; `account_id` is there because every hub table carries it.
  - Addition: unique (`account_id`, `entry_uid`, `stack_id`), so a stack never holds two leases for one entry.
- Report: `id` (PK, auto-increment), `account_id`, `entry_uid`, `stack_id`, `trigger` (`manual`, `provisioning`, `update`, `revocation`), `outcome` (`installed`, `skippedOutOfScope`, `failed`, `unloaded`), `reason_code`, `reported_at`.
  - Addition: `account_id` is there because every hub table carries it; `id` gives the table a key and orders reports made within the same second.

### `plugin_hub_audit_event` — Audit Event (FR-048)

`uid`, `account_id`, `time`, `actor_uid`, `actor_kind`, `action`, `plugin_id`, `version`, `stack_id`, `outcome` (`success`, `refused`, `failed`), `reason_code`. Append-only: the store exposes insert and list only. No free-form payload column, so credentials and key material cannot be written to it.

### `plugin_hub_account_state` — Hub snapshot counter

| Field | Type | Notes |
|-------|------|-------|
| `account_id` | string, PK | |
| `snapshot_version` | bigint | Monotonic; the `version` stacks receive in a snapshot |

Addition (not part of the original model): the hub-side storage of `plugin_hub_snapshot.version`. One row per account, created on first use and incremented in the same transaction as every write that changes what stacks see (entry insert and status changes, key, source and internal-id writes). A write that is refused or changes no row does not increment it.

## Stack tables

### `plugin_hub_snapshot` — last known account status

One row per stack: `account_id`, `version` (monotonic, from hub), `synced_at`, `payload` (approved and revoked entries with `manifest`, `manifest_digest`, `archive_url`, `archive_sha256`, `root_urls`, assets, descriptive fields, template non-secret settings and field names; key ids with public keys and states; internal ids; registered sources). Contains no credential values and no private keys. A snapshot whose `account_id` differs from the instance's configured account, or whose `version` is lower than the stored one, is rejected.

Addition: an integer `id` primary key that is always `1` keeps the table at a single row.

### `plugin_hub_installation` — Installation (FR-042–047)

| Field | Type | Notes |
|-------|------|-------|
| `plugin_id` | string, PK | Installations are instance-wide |
| `entry_uid`, `version` | string | |
| `archive_sha256`, `manifest_digest` | string | What was verified at install |
| `pinned` | bool | |
| `pinned_by`, `pinned_at` | | |
| `installed_via` | enum | `manual`, `provisioning`, `update` |
| `installed_by`, `installed_at` | | |
| `state` | enum | `installed`, `unloaded_revoked`, `unloaded_disabled`, `update_failed` |
| `last_error_code` | string | Reason code visible to stack admins |

- Pin accepted only if the target version is approved and not revoked in the current snapshot (US8.6). A pin does not prevent `unloaded_revoked`.

### `plugin_hub_provisioning_pref` — Provisioning Preference (FR-035, FR-040)

Single row: `auto_provision` (default false), `apply_templates` (default false), `template_org_id`, `updated_by`, `updated_at`.

Addition: an integer `id` primary key that is always `1` keeps the table at a single row.

### `plugin_hub_notice`

Stack-admin-visible notices: `uid` (PK), `plugin_id`, `version`, `kind` (`revoked`, `updateFailed`, `keyRetired`, `outOfScope`, `templateSkipped`), `reason`, `created_at`, `acknowledged_at`.

Addition: `uid` is what `POST /notices/{uid}/ack` addresses. Acknowledging sets `acknowledged_at` once; notices are never deleted.

## Derived values

- **Diff against previous approved version** (FR-015): computed on read from the two entries — files added/removed/modified (by path and hash), requested permissions, `key_id`, `root_urls`, assets, template settings, credential field names added/removed/changed (via `digest` components). Nothing is stored.
- **Entries depending solely on a key** (FR-022): approved entries with `key_id = ?`.
- **Update candidate**: highest approved, non-revoked version in the snapshot with the same major as, and greater than, the installed version.
