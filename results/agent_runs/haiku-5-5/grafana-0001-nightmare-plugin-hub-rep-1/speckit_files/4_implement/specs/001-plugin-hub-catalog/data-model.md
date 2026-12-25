# Data Model: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

**Feature**: `001-plugin-hub-catalog` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Every table carries `account_id` and every query filters on it (FR-008). Timestamps are UTC. Identifiers are opaque strings unless stated. The entities come from the spec's Key Entities section.

## Entities

### CatalogEntry

One plugin version offered through Plugin Hub.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `id` | string | Primary key. |
| `account_id` | string | Owning account. |
| `plugin_id` | string | Plugin identifier from the manifest. |
| `version` | string | Semantic version (see Validation). |
| `signature_level` | enum | `grafana`, `commercial`, `private` (spec Assumptions). |
| `source_host` | string | Host of the archive source. Must be the public distribution or an allowlisted host at install time. |
| `source_path` | string | Archive location on that host. Never supplied by a client on install (FR-014). |
| `archive_checksum` | string | SHA-256 of the archive. Used for version immutability (FR-007). |
| `manifest` | JSON | Parsed manifest, including `files`, `keyId`, `rootUrls`, `signatureType`, `signedByOrg`. |
| `manifest_hash` | string | Hash of the canonical manifest, used with `archive_checksum` for content identity. |
| `status` | enum | `submitted`, `approved`, `revoked`. |
| `submitted_by` | string | User ID of the submitter. |
| `approved_by` | string, nullable | Set on approval. Must differ from `submitted_by` (FR-004). |
| `approved_at` | timestamp, nullable | |
| `revoked_by` | string, nullable | |
| `revoked_at` | timestamp, nullable | |
| `template_id` | string, nullable | Shared configuration template (data-source plugins only). |
| `created_at` | timestamp | |

**Unique**: `(account_id, plugin_id, version)`. A second submission with the same key and a different `archive_checksum` or `manifest_hash` is rejected (FR-007). The same content is an idempotent no-op.

### ReviewDecision

Records each curator action on an entry. Feeds the audit trail; not a separate workflow object.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `entry_id` | string | FK to CatalogEntry. |
| `actor` | string | User ID. |
| `decision` | enum | `approve`, `revoke`. |
| `comment` | string, nullable | Optional, no links required. |
| `at` | timestamp | |

### ReviewPackage (computed, not stored)

Built on demand for a curator from the entry and the most recently approved version of the same `plugin_id`.

- `manifest_summary`: `plugin`, `version`, `keyId`, `signedByOrg`, file count.
- `file_list`: paths and per-file hashes from `manifest.files`.
- `requested_permissions`: plugin permissions declared by the build.
- `diff`: file-level diff against the last approved version, or `null` with `no_prior_version: true`.

### AccountSigningKey and AccountKeyring

Keyring entries for one account.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `account_id` | string | |
| `key_id` | string | Matches the manifest `keyId`. Unique per account. |
| `kind` | enum | `account` (account signing key) or `grafana_public` (current Grafana public key). |
| `public_key` | text | Armored public key. |
| `lifecycle` | enum | `active`, `retired`. Applies to `account` keys. `grafana_public` keys are written only by the published-key sync. |
| `added_by` | string | Account admin. Null for `grafana_public`. |
| `retired_by` | string, nullable | |
| `retired_at` | timestamp, nullable | |

**Constraint**: No write path accepts `kind = grafana_public` from an account admin request (FR-021).

### InternalPluginDesignation

| Field | Type | Notes |
| ----- | ---- | ----- |
| `account_id` | string | |
| `plugin_id` | string | Unique per account. |
| `designated_by` | string | Account admin. |
| `designated_at` | timestamp | |

### Pin

| Field | Type | Notes |
| ----- | ---- | ----- |
| `account_id` | string | |
| `plugin_id` | string | Unique per account. |
| `version` | string | Must reference an approved, non-revoked entry at pin time. |
| `pinned_by` | string | Account admin. |
| `pinned_at` | timestamp | |

### StackInstallation

A plugin installed in one stack or organization.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `id` | string | |
| `account_id` | string | |
| `stack_id` | string | Target stack. |
| `org_id` | string, nullable | Target organization within the stack, if scoped. |
| `plugin_id` | string | |
| `installed_version` | string | |
| `entry_id` | string | The CatalogEntry it was installed from. |
| `flags` | set | Any of `revoked`, `source_removed`, `major_upgrade_available`, `install_failed`, `update_failed`. |
| `pinned` | bool | Derived from Pin at check time; cached for display. |
| `auto_provision` | bool | Stack opted into auto-provisioning (FR-028). |
| `state` | enum | `installing`, `installed`, `failed`. Staged installs remain `installing` until the move completes (research D8). |
| `updated_at` | timestamp | |

**Unique**: `(account_id, stack_id, plugin_id)`.

### ArtifactSourceAllowlist

| Field | Type | Notes |
| ----- | ---- | ----- |
| `account_id` | string | |
| `host` | string | Normalized host (lowercase, no trailing dot). |
| `added_by` | string | |
| `added_at` | timestamp | |

**Unique**: `(account_id, host)`. The public grafana.com distribution is implicit and is not stored (spec Assumptions).

### SharedConfigTemplate

Attached to a data-source entry.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `id` | string | |
| `account_id` | string | |
| `entry_id` | string | |
| `non_secret_settings` | JSON | For example `url`, `authType`. Returned in detail views. |
| `secret_fields` | list of names | Names only. Returned in detail views. |
| `secret_refs` | map name to secrets-service ref | Opaque reference. Never returned to any client. |
| `configured` | map name to bool | True when a non-empty value was stored (FR-026). |

### AccountSettings

| Field | Type | Notes |
| ----- | ---- | ----- |
| `account_id` | string | Primary key. |
| `install_concurrency` | int | Default 10. Adjustable by an account admin (FR-036). |

### AuditEvent

| Field | Type | Notes |
| ----- | ---- | ----- |
| `id` | string | |
| `account_id` | string | |
| `action` | enum | `submit`, `approve`, `install`, `pin`, `unpin`, `update`, `revoke`, `key_add`, `key_retire`, `designation_add`, `designation_remove`, `downgrade`, `internal_load`. |
| `actor` | string | User ID, or `system` for background updates. |
| `plugin_id` | string | |
| `version` | string, nullable | |
| `target_stack_id` | string, nullable | |
| `at` | timestamp | |
| `detail` | JSON | Reason text, outcome, or key ID. No secret values. |

Written in the same transaction as the action it records (research D17).

## Relationships

- Account 1—* CatalogEntry, AccountSigningKey (and grafana_public keys), InternalPluginDesignation, Pin, StackInstallation, ArtifactSourceAllowlist, SharedConfigTemplate, AuditEvent.
- CatalogEntry 1—0..1 SharedConfigTemplate.
- CatalogEntry 1—* ReviewDecision.
- StackInstallation *—1 CatalogEntry (the version it was installed from).
- Pin references a CatalogEntry by `(plugin_id, version)`.

## Validation rules

- **Version**: must parse as semantic version. Non-semver values are accepted for storage but are never auto-updated (research open item 3).
- **Submission**: the archive checksum must match `manifest.files` for every listed file (FR-012). A manifest that lacks `keyId` is accepted only for `grafana` or `commercial` levels.
- **Approval**: approver holds the curate permission and is not `submitted_by` (FR-004). Entry must be `submitted`.
- **Revocation**: entry must be `approved`. Revoked entries cannot be approved again without a new version.
- **Pin**: target must be an `approved` entry that is not revoked (FR-034).
- **Automatic update candidate**: same major as installed, strictly greater than installed, `approved`, not revoked, and not revoked-source. Otherwise not a candidate (FR-032, FR-033, FR-037).
- **Designation change and keyring change**: actor must be an account admin (FR-020). Each change writes an AuditEvent.
- **Secret template field**: value must be stored through the secrets service. Empty or missing values set `configured = false` and do not fail the install (FR-026).
- **Host**: allowlisted host is normalized before comparison. A URL whose host is not the public distribution and not in the allowlist is refused before any connection (FR-010).

## State transitions

### CatalogEntry.status

```text
            approve (curator, not submitter)
submitted ───────────────────────────────────▶ approved
                                                  │
                                                  │ revoke (admin)
                                                  ▼
                                                revoked
```

- `submitted → approved`: FR-005. Records `approved_by`, `approved_at`.
- `approved → revoked`: FR-006. Blocks new installs and updates. Installed copies get the `revoked` flag on their StackInstallation.
- `submitted → revoked` is not allowed. Rejected submissions are deleted, not revoked (out of scope for a rejection workflow; see Open items).
- `revoked → approved` is not allowed. A corrected build is a new version.

### StackInstallation.state

```text
(none) ──install──▶ installing ──move+verify ok──▶ installed
                        │
                        └──verify or unpack fails──▶ failed  (prior installed version, if any, keeps running)
installed ──update ok──▶ installed (new version)
installed ──update fails──▶ installed (old version kept, flag update_failed reported)
installed ──revoked entry──▶ installed (flag revoked; not removed)
```

### AccountSigningKey.lifecycle

```text
active ──retire (account admin)──▶ retired
```

- A retired key rejects new installs and updates (FR-022).
- Already-installed plugins signed with a retired key still verify until the key is removed from the keyring by an admin action.

## Open items

- **Rejection workflow**: the spec does not define rejecting a submission. This model deletes rejected submissions and records a `submit` audit event only. A dedicated `rejected` status is deferred and flagged for review.
- **Key removal**: the model covers retirement. Removing a retired key from the keyring after all installs have moved on is operational; no state is defined for it here.
