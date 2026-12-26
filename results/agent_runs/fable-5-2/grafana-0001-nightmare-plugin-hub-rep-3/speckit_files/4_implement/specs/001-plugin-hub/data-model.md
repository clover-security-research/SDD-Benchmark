# Phase 1 Data Model: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by one migration set in `pkg/services/sqlstore/migrations/pluginhub/`. Every table has
`account_id` and is reachable only through `store.ForAccount(accountID)` (research R5). Timestamps are UTC. "Actor"
columns store the Grafana identity UID (`user:<uid>` / `service-account:<uid>`) plus, where a comparison is needed,
the numeric user ID.

Spec entities map as follows:

| Spec entity | Representation |
|---|---|
| Account | `account_id` value from `[plugin_hub] account_id`; no table |
| Stack | `plugin_hub_stack` |
| Catalog Entry | `plugin_hub_entry` |
| Signed Manifest | `plugin_hub_entry.manifest` (raw) + `manifest_json` (parsed) |
| Account Signing Key | `plugin_hub_signing_key` |
| Trusted Keyring | Grafana domain: existing key store (unchanged). Account domain: `plugin_hub_signing_key` rows of the account |
| Artifact Source | `[plugin_hub] artifact_store_url`, `allowed_hosts` + `plugin_hub_artifact_host` |
| Shared Configuration Template | `plugin_hub_entry_template` + `plugin_hub_entry_template_secret` |
| Installation, Pin | `plugin_hub_installation` (pin is a column group) |
| Internal Plugin Designation | `[plugin_hub] internal_plugin_ids` + `plugin_hub_internal_plugin` |
| Audit Record | `plugin_hub_event` |

---

## plugin_hub_entry

One version of one plugin in an account's catalog (FR-004). Rows are insert-once; the only mutable columns are the
lifecycle columns, changed by conditional updates (research R9). There is no update path for anything else (FR-009).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | internal only, never exposed |
| `uid` | varchar(40) unique | random; the external identifier |
| `account_id` | varchar(190) | |
| `plugin_id` | varchar(190) | from verified `plugin.json` |
| `version` | varchar(64) | from verified `plugin.json`; must equal manifest version |
| `plugin_type` | varchar(32) | `datasource` / `panel` / `app` |
| `has_backend` | bool | from verified `plugin.json` |
| `signature_level` | varchar(32) | result of verification; always `private` for Hub entries |
| `signing_key_fingerprint` | varchar(64) | key that verified the manifest |
| `artifact_url` | text | the submitted source location |
| `artifact_sha256` | char(64) | digest of the exact archive bytes |
| `artifact_size` | bigint | |
| `manifest` | text | clear-signed `MANIFEST.txt` as received |
| `manifest_json` | text | parsed manifest (files, keyId, rootUrls, assets) |
| `review_summary` | text (JSON) | research R8; contains no secret values |
| `template_digest` | char(64) null | keyed digest of the template (below); null if no template |
| `status` | varchar(16) | `submitted` / `approved` / `revoked` |
| `submitted_by`, `submitted_by_id` | varchar, bigint | |
| `submitted_at` | datetime | |
| `approved_by`, `approved_by_id`, `approved_at` | nullable | |
| `approved_artifact_sha256`, `approved_template_digest` | nullable | what the approval was bound to (FR-014) |
| `revoked_by`, `revoked_at`, `revoke_reason` | nullable | `revoke_reason` ∈ `declined`, `revoked` + free text note |

Indexes: unique `(account_id, plugin_id, version)` (FR-006); `(account_id, status)`; `(account_id, plugin_id, status)`.

**Validation at insert** (all from verified content, research R6): plugin ID passes the identity checks (R7);
signature verified in the account domain with an `active` key; `version` is non-empty; if a template is present
`plugin_type = datasource`.

**State machine** (FR-005):

```text
            approve (curator, not the submitter)
submitted ───────────────────────────────────────▶ approved
    │                                                 │
    │ decline (curator)                revoke (curator)│
    ▼                                                 ▼
 revoked ◀────────────────────────────────────────────┘      revoked is final
```

**Visibility** (FR-010): `approved` → any signed-in user of the account. `submitted` / `revoked` → the submitter,
holders of `plugins.catalog:curate`, holders of `plugins.catalog.trust:read`. Everyone else gets not-found.
Installed-but-revoked versions are surfaced to install-permission holders through the installation view, not by
widening entry visibility.

## plugin_hub_entry_template

Non-secret part of a shared configuration template (FR-034). Insert-once with the entry.

| Column | Type | Notes |
|---|---|---|
| `entry_id` | bigint PK/FK | |
| `account_id` | varchar(190) | |
| `name` | varchar(190) | data source name to create |
| `url` | text | destination the credentials are sent to; shown to curators and installers |
| `basic_auth`, `basic_auth_user` | bool, varchar | |
| `json_data` | text (JSON) | non-secret settings (auth mode etc.) |
| `secure_field_names` | text (JSON array) | names only |
| `digest_salt` | varbinary(32) | random; never exposed |

`template_digest` on the entry = HMAC-SHA256(`digest_salt`, canonical JSON of non-secret settings ‖ sorted secret
names ‖ secret plaintexts). It lets install confirm the template still equals what was approved without a guessable
hash of the secrets.

## plugin_hub_entry_template_secret

| Column | Type | Notes |
|---|---|---|
| `entry_id` | bigint FK | |
| `account_id` | varchar(190) | |
| `name` | varchar(190) | `secureJsonData` key |
| `encrypted_value` | blob | `secrets.Service.Encrypt` output |

Unique `(entry_id, name)`. Read by exactly two code paths: creating the managed data source at install, and sealing
for a member stack inside a lease. No DTO maps this table (FR-035).

## plugin_hub_signing_key

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `account_id` | varchar(190) | |
| `fingerprint` | varchar(64) | full OpenPGP fingerprint |
| `key_id` | varchar(16) | value manifests name in `keyId` |
| `label` | varchar(190) | |
| `origin` | varchar(16) | `managed` / `imported` |
| `public_key` | text | armored |
| `encrypted_private_key` | blob null | managed keys on the authority only; no read path except the signer |
| `state` | varchar(16) | `active` / `retired` / `revoked` |
| `created_by`, `created_at`, `retired_at`, `revoked_at`, `revoked_by` | | |

Unique `(account_id, fingerprint)` and `(account_id, key_id)`. Registration is refused if `key_id` exists in the
Grafana key domain (research R14).

```text
active ──retire──▶ retired ──revoke──▶ revoked (final)
   └──────────────revoke──────────────▶
```

| State | New submissions / signing | Install, update, load |
|---|---|---|
| active | accepted | accepted |
| retired | refused | accepted |
| revoked | refused | refused (FR-031) |

On member stacks this table holds public keys and states only (replicated by sync).

## plugin_hub_artifact_host

Admin-registered additional artifact hosts (FR-020, FR-021).

| Column | Type | Notes |
|---|---|---|
| `id`, `account_id` | | |
| `host` | varchar(253) | lower-case, IDNA-normalised, exact |
| `port` | int | default 443 |
| `internal` | bool | permits private/unique-local/CGNAT destination addresses for this host only |
| `created_by`, `created_at` | | |

Unique `(account_id, host, port)`. The effective permitted set is these rows ∪ the configured artifact store host ∪
`[plugin_hub] allowed_hosts`; configuration-sourced hosts are listed read-only with their provenance.

## plugin_hub_internal_plugin

`(account_id, plugin_id)` unique, `created_by`, `created_at`. Descriptive only (FR-033); joined into entry DTOs as
`internal: true`. Not read by any verification code.

## plugin_hub_stack

One row for the local instance on every instance; on the authority, also one row per enrolled member.

| Column | Type | Notes |
|---|---|---|
| `id`, `account_id` | | |
| `stack_id` | varchar(190) | `[environment] stack_id` or `local` |
| `root_url` | text | used to tell a submitter/curator which stacks an entry's `rootUrls` cover |
| `auto_provision` | bool | default false (FR-025) |
| `auto_provision_by`, `auto_provision_org_id`, `auto_provision_at` | nullable | who opted in, and the org for template data sources |
| `sealing_public_key` | varbinary(32) null | members: registered at enrolment |
| `encrypted_sealing_private_key` | blob null | local row on a member only |
| `token_hash` | varchar(64) null | authority: hash of the member's sync token |
| `state` | varchar(16) | `enrolled` / `removed` |
| `last_sync_at` | datetime null | |

Unique `(account_id, stack_id)`.

## plugin_hub_installation

The record that a Hub entry is installed on a stack (spec "Installation" and "Pin").

| Column | Type | Notes |
|---|---|---|
| `id`, `account_id`, `stack_id` | | |
| `plugin_id` | varchar(190) | |
| `entry_uid` | varchar(40) | entry currently installed |
| `version`, `artifact_sha256` | | copy of what was verified and installed |
| `origin` | varchar(16) | `manual` / `auto_provision` / `update` |
| `installed_by`, `installed_at`, `updated_at` | | |
| `pinned_version` | varchar(64) null | pin (FR-042) |
| `pinned_by`, `pinned_at` | nullable | |
| `datasource_org_id`, `datasource_uid` | nullable | template-created data source (FR-037, FR-039) |
| `last_attempt_at`, `last_error_code` | nullable | last failed install/update reason code |

Unique `(account_id, stack_id, plugin_id)`.

Rules:
- Created only from an `approved` entry of the same account (FR-018) after the full verification flow.
- `pinned_version`, when set, must be an approved version at the time of pinning; pinning to a version other than
  the installed one triggers an install of that version.
- Reconciler never changes `version` while `pinned_version` is set (SC-011), never lowers it, never crosses the
  major version on its own (FR-043).
- Derived, not stored: `revoked` (installed entry status is `revoked`), `updateAvailable`, `updateBlockedBy`
  (`pin` / `major` / `none`).
- On a member the rows are local; the authority receives a copy through reports for the fleet view.

## plugin_hub_lease (authority)

Rate limiting of fleet installs (FR-025).

| Column | Type | Notes |
|---|---|---|
| `id`, `account_id`, `stack_id`, `entry_uid` | | |
| `granted_at`, `expires_at` | datetime | TTL 10 min |
| `outcome` | varchar(16) null | `installed` / `failed` / `expired` |
| `reason_code` | varchar(64) null | |

A lease is granted only if the entry is `approved`, the stack is `enrolled`, and the account has fewer than
`max_concurrent_installs` unexpired leases without an outcome. Local installs on the authority take a lease the same
way.

## plugin_hub_event

Append-only audit trail (FR-047). No update or delete path; retention follows the instance's audit retention.

| Column | Type | Notes |
|---|---|---|
| `id`, `account_id` | | |
| `created_at` | datetime | |
| `action` | varchar(32) | `submit`, `approve`, `decline`, `revoke`, `install`, `uninstall`, `pin`, `unpin`, `update`, `auto_provision_change`, `sign`, `key_add`, `key_retire`, `key_revoke`, `host_add`, `host_remove`, `internal_add`, `internal_remove`, `stack_enrol`, `stack_remove` |
| `actor`, `actor_kind` | varchar | identity UID; `user` / `service-account` / `system` (reconciler) |
| `plugin_id`, `version`, `entry_uid` | nullable | |
| `stack_id` | nullable | target stack where applicable |
| `outcome` | varchar(16) | `success` / `refused` / `failed` |
| `reason_code` | varchar(64) null | required when refused on security grounds |
| `detail` | text (JSON) | allow-listed fields only: key fingerprint, host, digest, trigger; never template values |

Indexes: `(account_id, created_at)`, `(account_id, plugin_id, version)`, `(account_id, stack_id, created_at)`.

## Reason codes (shared by API errors, events, metrics `reason` label)

`signature_missing`, `signature_invalid`, `signature_key_unknown`, `signature_key_revoked`, `signature_key_retired`,
`signature_level_mismatch`, `signature_account_mismatch`, `signature_root_url_mismatch`, `files_modified`,
`files_unlisted`, `artifact_digest_mismatch`, `template_digest_mismatch`, `source_not_permitted`,
`source_redirect_not_permitted`, `source_address_not_permitted`, `source_unreachable`, `artifact_too_large`,
`archive_unsafe`, `asset_not_permitted`, `asset_mismatch`, `plugin_id_reserved`, `duplicate_version`,
`template_not_datasource`, `entry_not_approved`, `self_approval`, `conflict`, `rate_limited`, `load_failed`.

## Existing models touched

| Model | Change |
|---|---|
| `plugins.Signature` (`pkg/plugins/models.go`) | + `TrustDomain` (`grafana` / `account`); set by the calculator, never from the manifest |
| `signature.PluginManifest` | + optional `Assets map[string]string` (path → URL); ignored by the Grafana domain |
| `plugins.Installer` | + `AddVerified`, + `Unload` (used when an account key is revoked) |
| `setting.Cfg` | + `PluginHub` settings struct |
| `datasources.DataSource` | no schema change; Hub sets `ReadOnly` and records the UID in `plugin_hub_installation` |
