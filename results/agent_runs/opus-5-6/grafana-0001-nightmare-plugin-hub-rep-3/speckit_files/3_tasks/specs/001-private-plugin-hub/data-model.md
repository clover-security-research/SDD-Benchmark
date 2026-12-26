# Data Model: Plugin Hub

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables use the `plugin_hub_` prefix and an auto-increment `id`. Times are UTC. Hub tables carry `account_id`, which comes from server-side context and never from a request. API identifiers are random `uid` values, not `id`.

- **Hub tables** exist on every deployment but are used only in `hub` and `standalone` mode.
- **Stack tables** describe the local deployment and are used in every mode.

## Relationships

```text
account ─┬─ stack ──────────┬─ stack_plugin        (reported state)
         ├─ key             ├─ rollout_target ─── rollout ─── entry
         ├─ source          └─ template_delivery ─ template ─ entry
         ├─ plugin_policy
         ├─ entry ─┬─ artifact (1..n)
         │         └─ template (0..1)
         └─ audit_event

installation ─── installation_node                 (local to a stack)
```

## Hub tables

### account

| Field | Notes |
|-------|-------|
| `account_id` | Unique. Generated on first start for self-managed |
| `approved_only` | FR-048, default `false` |
| `rollout_concurrency` | FR-046, default 10, range 1–100 |
| `claim_seq` | Incremented first in each claim transaction, to serialize claims |
| `updated`, `updated_by` | |

### entry

The Catalog Entry and its review decision.

| Field | Notes |
|-------|-------|
| `uid` | Unique |
| `account_id`, `plugin_id`, `version` | ID and version come from verified content |
| `rejection_no` | 0, or the row's own `id` once rejected |
| `origin` | `private` or `public` |
| `plugin_type`, `name` | From verified `plugin.json` |
| `signature_type`, `signing_key_id`, `signing_key_fingerprint`, `signed_by_org` | From the verified manifest |
| `manifest` | Verified manifest JSON: files with checksums, assets, `rootUrls`. For public entries, the union across platforms, used for review |
| `plugin_json` | Verified `plugin.json`, for review and comparison |
| `nested_ids` | IDs and aliases of the plugin and its nested plugins, for collision checks |
| `has_backend` | Whether server-side code is included |
| `grafana_dependency` | |
| `status` | `submitted`, `approved`, `rejected`, `revoked` |
| `submitted_by`, `submitted_at` | `system:public-catalog` for public entries |
| `requested_by` | Curator who requested review of a public plugin |
| `reviewed_by`, `reviewed_at`, `review_note` | `system:auto-approve` when a policy approved it; the note then names who set the policy |
| `revoked_by`, `revoked_at`, `revoke_reason`, `revoke_stop` | `revoke_stop` also stops running copies |
| `public_check` | `passed`, `pending` or `clash` (FR-009) |

**Unique**: `(account_id, plugin_id, version, rejection_no)`. This allows one live entry per version and any number of rejected ones, on all three databases.

**Index**: `(account_id, status)`.

The decision history of FR-007 consists of these fields and the entry's `audit_event` rows.

### artifact

| Field | Notes |
|-------|-------|
| `entry_id`, `platform` | Unique together. `any`, or for example `linux-amd64` |
| `location` | `https` address without user info |
| `sha256`, `size` | Fingerprint of the exact archive bytes |
| `manifest` | Verified manifest of this archive |

Private entries have exactly one row, with platform `any`. Public entries have one per published platform.

### template

| Field | Notes |
|-------|-------|
| `entry_id` | Unique |
| `settings` | JSON: address, access, authentication mode, `jsonData` |
| `secure_json_data` | Field name → encrypted value. The column name matches the existing key-rotation helper |
| `credentials_revision` | Increased on replacement |
| `updated`, `updated_by` | |

### template_delivery

`template_id`, `stack_id`, `credentials_revision`, `delivered_at`. Kept after revocation and uninstall, so curators can see where credentials must be rotated (FR-041).

### key

An account's Verification Key.

| Field | Notes |
|-------|-------|
| `account_id`, `key_id` | Unique together. 16 hexadecimal digits |
| `fingerprint`, `public_key`, `name` | |
| `state` | `active`, `retired`, `removed` |
| `created_by`, `created_at`, `retired_at`, `removed_at` | Removed rows are kept so that the identifier cannot be reused |

Grafana's keys are **not** stored here. They stay in their existing store.

### source

An Artifact Source: `account_id` + `host` (unique together; lower case, punycode, including the port if it is not 443), `auth_type` (`none`, `basic`, `bearer`), `username`, `secure_json_data` (encrypted), `created_by`, `updated`.

### plugin_policy

Internal Plugin Designation and automatic approval: `account_id` + `plugin_id` (unique together), `internal` (FR-027), `auto_approve_major` (empty means off; public plugins only, FR-016), `updated_by`, `updated`. `internal` and `auto_approve_major` cannot both be set.

### stack

| Field | Notes |
|-------|-------|
| `uid`, `account_id`, `name` | |
| `app_url` | Reported by the stack. For display and coverage hints only |
| `token_id`, `token_hash` | Unique `token_id`; SHA-256 of a 256-bit random secret. The token is shown once |
| `is_local` | The hub's own stack, which has no token |
| `auto_provision`, `grafana_version`, `platforms`, `last_seen` | Reported by the stack |
| `state` | `enrolled`, `removed` |

### stack_plugin

Last reported state (FR-047): `stack_id` + `plugin_id` (unique together), `entry_uid`, `version`, `pinned`, `uninstalled`, `stopped`, `last_result`, `last_error_code`, `pending_version`, `reported_at`.

### rollout

`uid`, `account_id`, `entry_id`, `state` (`active`, `paused`, `completed`, `cancelled`), `created_at`, `paused_reason`, `resumed_by`.

### rollout_target

`rollout_id` + `stack_id` (unique together), `kind` (`install`, `update`), `state` (`pending`, `claimed`, `succeeded`, `failed`, `skipped`), `claimed_at`, `lease_expires`, `error_code`.

### audit_event

`uid`, `account_id`, `time`, `actor` (user, or `system:<component>`), `actor_login`, `action`, `outcome` (`success`, `denied`, `failed`), `plugin_id`, `version`, `entry_uid`, `stack_uid`, `authorized_by` (the approval behind an automated action), `details` (non-secret JSON).

Insert only. Also written on member stacks, for actions taken there.

## Stack tables

### installation

| Field | Notes |
|-------|-------|
| `plugin_id` | Unique |
| `entry_uid`, `version`, `origin`, `platform`, `sha256` | What is approved to run here |
| `dir_name` | Active directory. This is the switch point for updates (research R11) |
| `status` | `active`, `stopped` (revoked with stop), `uninstalled` |
| `pinned`, `pinned_by`, `pinned_at` | |
| `approved_at` | Needed for the retired-key rule |
| `entry_status` | Last known: `approved` or `revoked` |
| `installed_by`, `authorized_by`, `updated` | |
| `last_result`, `last_error_code`, `available_version` | |

Rows are kept as `uninstalled`, so that automatic provisioning does not reinstall the plugin.

### installation_node

`plugin_id` + `node` (unique together), `running_version`, `state`, `error_code`, `updated`. Shows whether a change or stop has reached every server.

### Values in the existing kvstore

Namespace `plugin.hub`:

| Key | Content |
|-----|---------|
| `account-id` | Generated account ID |
| `trust-state` | Last synchronized account keys with their states, and policy. Used at load time without contacting the hub |
| `provisioning` | Opt-in, target organization, and who confirmed it and when |
| `public-ids` | Last good list of public plugin IDs |

## State transitions

### Entry

```text
(verified submission) ──▶ submitted ──approve──▶ approved ──revoke──▶ revoked
                              └──────reject────▶ rejected
```

- Every transition is an `UPDATE … WHERE status = <expected>`. If no row changes, the caller gets a conflict with the current state.
- **Approve** also requires that the approver is not `submitted_by`, that the request names the fingerprints that were reviewed, that the signing key is still `active` (or, for public entries, still a known Grafana key), and that `public_check` is not `clash`.
- **Revoke** deletes template credentials and cancels open rollouts in the same transaction.
- A public plugin that appears later with the ID of an *approved* private entry sets `public_check` to `clash` for display. The private entry keeps working and takes precedence.

### Key

`active → retired → removed`, or `active → removed`. There is no way back.

### Installation

```text
(none/uninstalled) ──install──▶ active ──update/pin──▶ active
                                  ├──revoke with stop──▶ stopped ──install another version──▶ active
                                  └──uninstall──▶ uninstalled
```

A pin is a flag, not a state. It never prevents `stopped`.

### Rollout target

`pending → claimed → succeeded | failed`. A target becomes `skipped` when the stack reports that it is pinned, not opted in, incompatible, or that an admin uninstalled the plugin. An expired claim becomes `failed`. Skipped targets do not count as attempts.

## Validation rules

| Area | Rule | Requirement |
|------|------|-------------|
| Plugin ID | Lower-case letters, digits and single hyphens; at most 190 characters. Checked before use in a path | FR-006 |
| Version | Strict semantic version in canonical form. Build metadata is refused | FR-008 |
| ID collisions | The plugin ID, its aliases and every nested ID must not match a built-in or public plugin, or belong to a different plugin in the account | FR-009 |
| Internal IDs | Only the `private` origin is accepted for a designated ID | FR-027 |
| Manifest assets | `https`, relative non-escaping path, SHA-256 present, no overlap with `files` | FR-033 |
| Template | Data-source plugins only; no user info or secret-like query in the address; no secret-like ordinary field; no `teamHttpHeaders` | FR-037, FR-039 |
| Template size | 64 KiB of settings, 50 credential fields | FR-010 |
| Compatibility | `grafanaDependency` is met (ignoring the running version's pre-release suffix) and there is a build for this platform | Edge cases |
| Dependencies | Every declared plugin dependency is already installed. Otherwise the install is refused, listing what is missing | FR-035 |
| Existing plugin | If the ID is installed outside Hub, the request must include `adopt: true`. Built-in plugins cannot be adopted | FR-052 |
| Automatic update | Same major, higher version, not a pre-release, `approved`, compatible | FR-043 |
| Hosts | A host name or IP address with an optional port. No wildcard, path or scheme | FR-030 |

## Retention

Audit events, removed keys, rejected entries and delivery records are kept. An hourly job removes expired cache files and unused plugin directories, keeping the current and previous directory of each installation.
