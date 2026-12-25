# Data Model: Plugin Hub

All tables carry `account_id` and every query filters by it (FR-002, SC-004).

## CatalogEntry (`plugin_hub_entry`)
| Field | Notes |
|---|---|
| id, account_id | PK; unique `(account_id, plugin_id, version)` |
| plugin_id, version | Semver; version immutable once approved |
| origin | `public` \| `private` |
| signature_level | `grafana` \| `commercial` \| `community` \| `private` \| `private-glob`; must be consistent with origin (FR-010) |
| source_ref | Path/identifier only, resolved against the allowed source at fetch time |
| manifest_json | Parsed signed manifest (files + checksums, keyId, rootUrls, assets) |
| permissions_json | Requested plugin permissions, shown to curators |
| status | `submitted` → `approved` → `revoked` (no other transitions) |
| submitted_by, submitted_at | Immutable |
| approved_by, approved_at | `approved_by ≠ submitted_by` |
| revoked_by, revoked_at, revoke_reason | |
| template_id | Optional FK to Template |

**Transitions**: `submitted → approved` (curate, different user, conditional update so exactly one wins); `approved → revoked` (curate); a submission rejected at validation never becomes an entry. A template change creates a new reviewable version of the entry.

## AccountKey (`plugin_hub_key`)
`id, account_id, key_id, public_key, state (active|rotating|revoked), not_after (transition end), created_by, created_at, revoked_at`. Private keys are never stored. The upstream Grafana public keys live in a separate store (FR-025).

## Template (`plugin_hub_template`)
`id, account_id, entry_id, settings_json (non-secret), secret_fields (name + encrypted_value)`. Outbound DTOs expose `secretFields: [{name, isSet}]` only.

## Installation (`plugin_hub_installation`)
`id, account_id, org_id/stack_id, entry_id, plugin_id, version, pinned_version?, auto_provisioned, last_verification (ok|failed + reason), flagged (revoked-in-use), installed_at`.

## Pin (`plugin_hub_pin`)
`id, account_id, scope (account|stack), stack_id?, plugin_id, version, set_by, set_at`. A stack pin overrides an account pin. A pin on a later-revoked version stays recorded and the plugin is flagged.

## AllowedSource (`plugin_hub_source`)
`id, account_id, kind (artifact_store|registered_host), host, allow_internal (bool, explicit), created_by`. The public Grafana source comes from configuration.

## StackSettings (`plugin_hub_stack_settings`)
`account_id, stack_id, auto_provision (bool), changed_by, changed_at`. Default is false.

## AuditEvent
Emitted, not necessarily stored by Hub: `{actor | "system", action, plugin_id, version, stack_id, time, result}`. The type has no field capable of holding secret values.

## Validation rules
- Submission: signature valid, key in the account keyring and not revoked, level matches how it was signed, file list matches the manifest, `rootUrls` present; duplicate `(plugin, version)` rejected.
- Install: status = approved, source permitted, every file checksum-valid, no unlisted files, no path escape.
- Update: same major version, approved and not revoked, not pinned.
