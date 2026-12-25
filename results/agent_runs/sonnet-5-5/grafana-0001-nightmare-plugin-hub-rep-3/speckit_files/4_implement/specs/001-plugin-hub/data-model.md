# Data Model: Plugin Hub

All tables carry `account_id` and every query filters on it (FR-002). Names use the `plugin_hub_` prefix; migrations live in `pkg/services/sqlstore/migrations/`.

## catalog_entry (`plugin_hub_entry`)
| Field | Notes |
|---|---|
| id | primary key |
| account_id | tenant scope, indexed |
| plugin_id, version | **unique (account_id, plugin_id, version)** — duplicate submit rejected |
| signature_level | `private` for stored entries (public entries are never stored; they are merged from the public catalog at read time) |
| archive_location | untrusted; re-validated against sources on every fetch |
| manifest | parsed signed manifest (JSON): file list + checksums, key ID, allowed root URLs, listed assets |
| requested_permissions | JSON summary from plugin.json |
| status | `submitted` → `approved` → `revoked` |
| submitter_id, approver_id | approver ≠ submitter enforced |
| template_id | optional FK to template |
| created_at, approved_at, revoked_at | |

Immutable after creation except `status`, `approver_id`, timestamps (FR-008).

**Transitions**: submitted→approved (curate, not submitter); approved→revoked (curate). No other transitions; revoked is terminal.

## signing_key (`plugin_hub_key`)
account_id, key_id (unique per account), public_key, state (`active` | `retired` | `revoked`), created_by, created_at, state_changed_at. Authorised level is always `private`. Validation: Grafana public keys are rejected on add (FR-013). Retired: no new signatures accepted, existing verify. Revoked: existing fail.

## shared_template (`plugin_hub_template`)
id, account_id, entry_id, settings (JSON, non-secret, schema-validated, data-source plugins only), secure_fields (encrypted blob via secrets service; write-only), secure_field_names (plain list, safe to expose). No read path returns secure values.

## artifact_source (`plugin_hub_source`)
id, account_id, kind (`public` | `private_store` | `registered_host`), host, allow_internal (bool, explicit admin opt-in for internal-network hosts), created_by, created_at. `public` is system-defined and only valid for public entries.

## install_record (`plugin_hub_install`)
id, account_id, stack_id/org_id, plugin_id, installed_version, status (`installing` | `installed` | `failed` | `flagged_revoked` | `deactivated`), failure_reason, pin_version (nullable), pin_scope (`stack` | `account`), allow_major (bool), auto_provision (stack opt-in flag, kept in stack settings table `plugin_hub_stack_policy`), updated_at.
Pin precedence: stack pin > account pin; revocation > any pin.

## install_job (`plugin_hub_job`)
id, account_id, stack_id, entry_id, state (`queued` | `running` | `done` | `failed`), attempts, reason, timestamps. Drives provisioning fan-out and the per-account concurrency limit.

## audit_event
Emitted through the audit facility (not necessarily a table): actor, action, plugin_id, version, target_stack, outcome (`success` | `denied` | `failed`), timestamp. Contains no credential or plugin content.

## Relationships
Account 1—* entry, key, source, install_record; entry 0..1—1 template; entry 1—* install_record (by plugin_id+version); stack policy 1—* install_record.
