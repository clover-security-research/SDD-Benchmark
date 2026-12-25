# Phase 1 Data Model: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by migrations under `pkg/services/sqlstore/migrations/pluginhub/` and are
prefixed `plugin_hub_`. "A" = lives on the catalog authority, "S" = lives on every stack (the
authority is also a stack, so it has both sets). Because an authority serves exactly one account
(research R1), no table carries an account column.

Secret columns hold ciphertext produced by `secrets.Service`; they are never selected into a DTO.

## Entities

### Catalog Entry — `plugin_hub_entry` (A)

| Field | Type | Notes |
|-------|------|-------|
| `uid` | string, PK | random, opaque |
| `plugin_id` | string | from the archive's `plugin.json`, must equal the submitted ID |
| `version` | string | semver, from `plugin.json` |
| `kind` | enum | `submitted_build`, `adopted` |
| `origin` | enum | always `private` (public plugins are listed by reference, not stored) |
| `signature_level` | enum | set by the system from the signature that verifies; always `private` |
| `archive_url` | string | immutable; empty for `adopted` |
| `archive_sha256` | string | immutable |
| `content_digest` | string | SHA-256 over canonical `{pluginId, version, files}`; immutable |
| `files` | JSON | `{path: sha256}`, includes declared assets |
| `assets` | JSON | `[{url, path, sha256}]` as declared and verified at submission |
| `plugin_json` | JSON | parsed manifest summary source (name, description, type, dependencies) |
| `has_backend` | bool | `backend`/`executable` in `plugin.json`, or executable files present |
| `requested_permissions` | JSON | `iam` permissions and `roles` from `plugin.json` |
| `status` | enum | `submitted`, `approved`, `revoked` |
| `status_reason` | string | reason given on decline/revoke |
| `submitted_by` | string | user UID, set by the system |
| `submitted_at` | timestamp | |
| `decided_by` | string | approver or revoker UID |
| `approved_at` / `revoked_at` | timestamp | |
| `has_template` | bool | |

Rules

- Unique `(plugin_id, version)` — a duplicate submission is refused, never overwritten (FR-009).
- No update path exists for any field except `status`, `status_reason`, `decided_by`, and the two
  decision timestamps (FR-009).
- `status`, `submitted_by`, `decided_by`, `signature_level` are never read from request bodies
  (FR-008).
- `plugin_id` must not be a core plugin, an installed non-private plugin, or a public-catalog ID
  (FR-011).
- For `submitted → approved`: actor ≠ `submitted_by` (FR-004).

State transitions (FR-010), each a conditional update `WHERE status = <from>` so that concurrent
approve/revoke yields exactly one winner:

```text
submitted ──approve──▶ approved ──revoke──▶ revoked (terminal)
    └────────decline─────────────────────▶ revoked (terminal)
```

Side effects: `→ revoked` deletes the entry's template secrets in the same transaction (FR-041)
and removes it from the approved index immediately (FR-017).

### Entry Signature — `plugin_hub_entry_signature` (A)

| Field | Type | Notes |
|-------|------|-------|
| `entry_uid` | FK | |
| `key_id` | FK → signing key | |
| `manifest` | text | the clear-signed `MANIFEST.txt` |
| `root_urls_hash` | string | to detect when re-signing is needed after the stack register changes |
| `signed_at` | timestamp | |

Unique `(entry_uid, key_id)`. One row per active key (rotation overlap, FR-035).

### Shared Configuration Template — `plugin_hub_template` + `plugin_hub_template_secret` (A)

`plugin_hub_template`: `entry_uid` (PK/FK), `ds_name`, `ds_type` (= `plugin_id`), `url`, `access`,
`basic_auth`, `basic_auth_user`, `json_data` (JSON, non-secret), `secret_field_names` (JSON list).

`plugin_hub_template_secret`: `entry_uid`, `field_name`, `value` (**secret**). Unique
`(entry_uid, field_name)`. Rows are deleted on decline/revoke; `secret_field_names` is kept so
history still shows which fields existed.

Rules: `json_data` keys and secret field names must be disjoint; secret values are write-only for
every role (FR-038); immutable with the entry (FR-009).

### Signing Key — `plugin_hub_signing_key` (A)

| Field | Type | Notes |
|-------|------|-------|
| `key_id` | string, PK | PGP key ID; must not equal a Grafana key ID |
| `public_key` | text | armored |
| `private_key` | blob | **secret**; never returned by any API |
| `level` | enum | always `private` (FR-030) |
| `state` | enum | `active`, `retired` |
| `created_by`, `created_at`, `retired_by`, `retired_at` | | |

`active → retired` is one-way. At least one active key must exist before submissions are accepted.

### Permitted Artifact Host — `plugin_hub_allowed_host` (A)

`host` (PK, lower-case, optional `:port`), `is_artifact_store` (bool, at most one true),
`auth_type` (`none`, `basic`, `bearer`), `auth_user`, `auth_secret` (**secret**), `created_by`,
`created_at`. The effective list also includes `[plugin_hub] allowed_hosts` from configuration
(read-only in the API).

### Internal Plugin Designation — `plugin_hub_internal_plugin` (A)

`plugin_id` (PK), `created_by`, `created_at`. Designation alone has no load-time effect (FR-036).
Adoption produces a Catalog Entry of kind `adopted` with status `approved`, `decided_by` = the
adopting admin and `status_reason` = `legacy adoption`; `adopted_on_stack` is recorded in the
audit event.

### Stack — `plugin_hub_stack` (A)

| Field | Type | Notes |
|-------|------|-------|
| `stack_id` | string, PK | |
| `name` | string | |
| `app_url` | string | exact root URL placed in `rootUrls` (FR-032) |
| `token_hash` | string | hash of the stack credential; empty for the authority's own stack |
| `auto_provision` | bool | mirror of the stack's own setting, for reporting |
| `last_seen_at` | timestamp | |

Registering, changing `app_url`, or removing a stack marks approved entries for re-signing.

### Install Lease — `plugin_hub_install_lease` (A)

`uid`, `stack_id`, `entry_uid`, `expires_at`. Count of unexpired rows ≤ `max_concurrent_installs`
(FR-027).

### Reported Installation — `plugin_hub_stack_installation` (A)

`stack_id`, `plugin_id`, `version`, `entry_uid`, `manifest_key_id`, `pinned` (bool), `source`,
`reported_at`. Used for the key-retirement impact list (FR-035), revocation notices and the
update-lag / pin-coverage metrics.

### Account Policy — key/value (A)

`allow_major_updates` (bool, default false) in `kvstore` namespace `plugin.hub`.

### Approved Index — `plugin_hub_approved_index` (S)

Stack-side copy of what the authority currently approves, used by the load-time approval check
and the updater: `entry_uid`, `plugin_id`, `version`, `content_digest`, `archive_sha256`,
`has_template`, `synced_at`. Replaced atomically at each sync. On the authority it is a view over
`plugin_hub_entry`. If it cannot be read, privately signed plugins do not load (fail closed).

### Installation — `plugin_hub_installation` (S)

| Field | Type | Notes |
|-------|------|-------|
| `plugin_id` | string, PK | one installed version per plugin per stack |
| `entry_uid` | string | |
| `version` | string | |
| `source` | enum | `manual`, `auto_provision`, `update`, `adoption` |
| `manifest_key_id` | string | key that signed the installed `MANIFEST.txt` |
| `state` | enum | `installed`, `blocked_revoked`, `blocked_unverified` |
| `last_error_code` | string | last failed update/install, from the fixed error set |
| `installed_by` | string | user UID or `system` |
| `installed_at`, `updated_at` | timestamp | |

### Pin — `plugin_hub_pin` (S)

`plugin_id` (PK), `version`, `entry_uid`, `stale` (bool), `pinned_by`, `pinned_at`. The pinned version must be an
approved entry at pin time. A pin stops automatic updates (FR-044) but not revocation (FR-047);
when the pinned entry is revoked the pin row is kept, flagged `stale`, and shown to the admin.

### Stack Setting — key/value (S)

`auto_provision` (bool, default false) in `kvstore` namespace `plugin.hub` (FR-048).

### Template Binding — `plugin_hub_template_datasource` (S)

`org_id`, `datasource_uid` (PK with `org_id`), `entry_uid`, `plugin_id`, `locked` (JSON:
`{type, url, access, jsonDataKeys[]}`), `secret_field_names` (JSON), `created_at`. Read by the data
source update guard (FR-040). Deleted on detach or when the data source is deleted.

### Audit Event — `plugin_hub_audit` (A and S)

`id`, `occurred_at`, `actor` (user UID or `system`), `action`, `plugin_id`, `version`, `entry_uid`,
`stack_id`, `outcome` (`success`, `refused`, `failed`), `reason_code`, `detail` (bounded, no
secrets, no URLs with query strings). Append-only: the store exposes insert and list only.

Actions: `submit`, `approve`, `decline`, `revoke`, `install`, `uninstall`, `pin`, `unpin`,
`update`, `adopt`, `auto_provision_set`, `key_add`, `key_retire`, `host_add`, `host_remove`,
`artifact_store_set`, `internal_plugin_add`, `internal_plugin_remove`, `policy_set`,
`stack_register`, `stack_remove`, `template_detach`, `integrity_mismatch`.

## Relationships

```text
Signing Key 1───* Entry Signature *───1 Catalog Entry 1───0..1 Template 1───* Template Secret
Stack 1───* Reported Installation *───1 Catalog Entry
Stack 1───* Install Lease
Internal Plugin 1───* Catalog Entry (kind = adopted)

(stack side)
Approved Index ◀── synced from Catalog Entry (status = approved)
Installation *───1 Approved Index row        Pin 0..1───1 Installation
Template Binding *───1 Installation
```

## Derived views (never stored)

- **Entry summary** (any signed-in user, approved entries only): name, plugin ID, version, origin,
  signature level, status, description.
- **Entry detail** (submitter of the entry, curators, holders of `plugins:install`, server
  admins): summary + archive host and URL, manifest summary, file list, `has_backend`, requested
  permissions, template non-secret settings, `secureFields: {name: true}`.
- **Review diff**: against the most recently approved entry of the same plugin ID — files added /
  removed / changed, permission changes, template field-name changes; `previous: null` when this
  is the first version.
