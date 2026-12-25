# Data Model: Plugin Hub

All tables carry `account_id` and all queries filter on it (FR-035). IDs are `int64` autoincrement unless noted. Timestamps are UTC.

## plugin_hub_entry (Catalog Entry)
| Field | Type | Notes |
|-------|------|-------|
| id | int64 | PK |
| account_id | string | indexed |
| plugin_id | string | not equal to any public or built-in plugin ID (FR-016) |
| version | string | semver |
| signature_level | enum | `private`, `private-glob` (public/commercial entries are projected from the grafana.com repo, not stored) |
| source_url | string | validated against the allowlist at submit and again at install |
| manifest | JSON | parsed signed manifest: ID, version, signing key ID, root URLs, asset list, file checksums |
| manifest_sha256 | string | digest of the stored manifest, used for the immutability check |
| executes_server_code | bool | derived at submit |
| status | enum | `submitted`, `approved`, `revoked` |
| submitted_by / submitted_at | int64 / time | |
| approved_by / approved_at | int64 / time, null | |
| revoked_by / revoked_at | int64 / time, null | |

- Unique `(account_id, plugin_id, version)` where status ≠ `revoked`. A revoked row doesn't block resubmission, which lets the second submission replace it (edge case).
- **Validation**: signature must verify against the account keyring at submit (Story 1.2). The source must pass allowlist classification (Story 1.4). The root URL must match the configured instance URL for private levels.
- **Immutability**: once `approved`, only status and revoke fields may change. The store rejects updates to manifest, source_url or version.
- **State transitions**:
  - `submitted → approved`: requires curate, and approver ≠ submitter unless `allow_self_approval`.
  - `approved → revoked`: requires curate.
  - `submitted → revoked` (reject): requires curate.
  - No other transitions, and `revoked` is terminal.

## plugin_hub_key (Signing Key / Keyring)
| Field | Type | Notes |
|-------|------|-------|
| id | int64 | PK |
| account_id | string | |
| key_id | string | OpenPGP key ID, unique per account |
| public_key | text | armored public key |
| state | enum | `active`, `retired` |
| added_by / added_at / retired_by / retired_at | | |

Only keys explicitly added by an account admin appear here. Grafana upstream keys are never copied in (FR-013).

## plugin_hub_host (Artifact Source / Host Allowlist)
| Field | Type | Notes |
|-------|------|-------|
| id | int64 | PK |
| account_id | string | |
| host | string | lower-case hostname or IP literal, unique per account |
| allow_internal | bool | explicit opt-in for loopback/private/link-local targets |
| added_by / added_at | | |

The account's artifact store is stored in `plugin_hub_setting.artifact_store_url`.

## plugin_hub_setting
| Field | Type | Notes |
|-------|------|-------|
| account_id | string | PK |
| enabled | bool | |
| allow_self_approval | bool | default false |
| artifact_store_url | string | |
| install_rate_per_minute | int | default 10 |
| internal_plugin_ids | JSON list | label only, no signature effect (FR-014) |
| allow_pin_by_installers | bool | |

## plugin_hub_template (Shared Configuration Template)
| Field | Type | Notes |
|-------|------|-------|
| entry_id | int64 | PK, FK to entry |
| settings | JSON | non-secret settings: url, access/auth mode, jsonData |
| secret_field_names | JSON list | names only |
| secret_ref | string | key into the secrets service namespace. Secret values are **not** stored in this table |

A template is only valid on data-source plugin entries. Its `settings` use an allowlist of keys (FR-028).

## plugin_hub_install (Installation)
| Field | Type | Notes |
|-------|------|-------|
| id | int64 | PK |
| account_id, org_id | | target stack/org |
| plugin_id | string | |
| installed_version | string | |
| entry_id | int64 | |
| pinned | bool | |
| pinned_version | string | when pinned |
| auto_provision | bool | stack opt-in |
| state | enum | `installed`, `failed`, `disabled` |
| last_error | string | no secrets |
| updated_at | time | |

Unique `(account_id, org_id, plugin_id)`.

## plugin_hub_audit (Audit Event)
| Field | Type | Notes |
|-------|------|-------|
| id | int64 | PK |
| account_id | string | |
| action | enum | submit, approve, revoke, install, pin, update, keyring_change, allowlist_change |
| actor | string | user ID or `system` |
| plugin_id, version | string | empty for keyring and allowlist changes |
| target_stack | string | |
| detail | JSON | redacted. Secret values are never written |
| created_at | time | |

## Relationships
Account 1—N Entry, Key, Host, Install, Audit. Setting is 1—1 with the account. Entry 1—0..1 Template. Entry 1—N Install (an install references the entry it came from).
