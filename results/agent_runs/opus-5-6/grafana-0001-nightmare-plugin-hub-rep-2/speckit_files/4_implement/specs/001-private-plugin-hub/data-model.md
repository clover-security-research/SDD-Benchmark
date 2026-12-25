# Data Model: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

Tables are created in `pkg/services/sqlstore/migrations/pluginhub/` and must work on SQLite, MySQL and PostgreSQL. All have an auto-increment `id`. Externally referenced rows also have a `uid`, unique per account. Times are UTC.

## Scope

| Scope | Accessed through | Tables |
|---|---|---|
| Account | `CatalogStore` (replaceable) | `plugin`, `entry`, `artifact`, `template_secret`, `key`, `source`, `internal_plugin`, `settings`, `rollout`, `download_lease`, `audit_event` |
| Stack | `InstallStore` (always local) | `installation`, `replica_status`, `preference`, `template_datasource` |

All names carry the prefix `plugin_hub_`. Every account-scoped method takes an `Account` obtained from `AccountProvider`, and every query filters on `account_id`. Handlers never read an account from a request.

```text
Account ─┬─ plugin ──── entry ─┬─ artifact
         │                     ├─ template_secret
         │                     └─ rollout (per stack)
         ├─ key ──(signs)── entry
         ├─ source ─(hosts)─ artifact
         ├─ internal_plugin
         ├─ settings
         └─ audit_event
Stack ───┬─ installation ─┬─ replica_status
         │                └─ template_datasource
         └─ preference
```

## Account-scoped entities

### `plugin_hub_plugin`

Records who owns a plugin ID.

| Field | Notes |
|---|---|
| `account_id`, `plugin_id` | Unique together |
| `origin` | `account` or `public` |
| `publisher` | From the signing key for account plugins; from the verified manifest for public ones |

Created with the first accepted submission. `origin` and `publisher` never change (FR-006, FR-044).

### `plugin_hub_entry`

| Field | Notes |
|---|---|
| `uid`, `account_id`, `plugin_id`, `version` | `(account_id, plugin_id, version)` is unique (FR-004) |
| `status` | `submitted`, `approved`, `rejected`, `revoked` |
| `blocked` | True only when revoked with blocking |
| `signature_level` | Set from verification, never from input |
| `key_fingerprint` | Full fingerprint of the signing key |
| `plugin_json` | Reviewed metadata, including requested permissions |
| `template` | Nullable JSON, non-secret part only (see below) |
| `submitted_by`, `submitter_type`, `submitted_at` | Type is `user` or `service_account` |
| `decided_by`, `decided_at`, `decision_reason` | Approve or reject |
| `revoked_by`, `revoked_at`, `revoke_reason` | |
| `revision` | Increases on each status change |

Everything except `status`, `blocked`, decision and revocation fields, and `revision` is immutable.

**Validation on submission**: `version` is valid semver; ID and version match in request, manifest and `plugin.json`; the ID passes the collision checks in research R13, nested plugins included.

### `plugin_hub_artifact`

| Field | Notes |
|---|---|
| `entry_id`, `os`, `arch` | Unique together. Account plugins have one row with `any`/`any` |
| `url` | Restricted visibility (FR-016) |
| `sha256`, `size` | The archive's content fingerprint |
| `manifest` | Verified manifest: files, root addresses, assets |

### Template (JSON in `entry.template`)

| Field | Notes |
|---|---|
| `name` | Suggested data source name |
| `type` | Must be the entry's plugin ID or a data source nested in it |
| `url`, `access`, `database`, `user`, `basicAuth`, `basicAuthUser`, `jsonData` | Non-secret settings |
| `nonDestinationKeys` | `jsonData` keys that may change without re-entering credentials |
| `credentialNames` | Names only |

### `plugin_hub_template_secret`

| Field | Notes |
|---|---|
| `entry_id`, `name` | Unique together |
| `value` | Base64 of the encrypted value; registered for key rotation |
| `updated_by`, `updated` | |

Replacing a value is allowed (FR-038). Adding or removing a name is not. Only the install service calls the method that returns decrypted values.

### `plugin_hub_key`

| Field | Notes |
|---|---|
| `uid`, `account_id`, `key_id`, `fingerprint` | `(account_id, key_id)` and `(account_id, fingerprint)` are unique; both values computed by the server |
| `public_key` | Armoured public key only |
| `publisher`, `description` | Publisher cannot change after creation |
| `state` | `active`, `retired`, `revoked` |
| `created_by`, `state_changed_by`, `state_changed_at` | |

### `plugin_hub_source`

| Field | Notes |
|---|---|
| `uid`, `account_id`, `host` | Lower-case host with optional port, unique per account, no wildcards or paths |
| `allow_private_network` | Default false |
| `auth_type` | `none`, `bearer`, `basic` |
| `credential` | Encrypted and registered for rotation; never returned |

Removing a source stops later fetches from it. Installed plugins keep running.

### `plugin_hub_internal_plugin`

`account_id`, `plugin_id` (unique together), `description`, `created_by`, `created`. Allows adoption only; it has no effect on verification (FR-023).

### `plugin_hub_settings`

One row per account.

| Field | Default |
|---|---|
| `max_concurrent_downloads` | 10 (range 1–1000) |
| `allow_major_updates` | false |

### `plugin_hub_rollout`

`account_id`, `entry_id`, `stack_id` (unique together), `state` (`pending`, `installed`, `failed`), `reason`, `attempts`, `next_attempt_at`, `updated`. `reason` is a fixed code with safe text, never a raw error.

### `plugin_hub_download_lease`

`account_id`, `holder` (stack and replica), `expires_at`. Unexpired rows are counted and inserted in one transaction.

### `plugin_hub_audit_event`

Append-only; no update or delete method exists.

| Field | Notes |
|---|---|
| `account_id`, `created` | |
| `actor_type`, `actor_uid`, `actor_name` | Type is `user`, `service_account` or `system` |
| `action` | For example `entry.approve`, `install.update`, `key.revoke` |
| `outcome` | `success`, `refused`, `failed` |
| `plugin_id`, `version`, `stack_id`, `target_uid` | Where relevant |
| `reason_code`, `count` | Count covers combined refusals |
| `event_uid` | Unique; makes forwarding safe to repeat |
| `forwarded_at` | Null until a stack event reaches the account's log. Not used when both share one database |

Stack actions are written to the stack's own copy of this table first, then forwarded.

## Stack-scoped entities

### `plugin_hub_installation`

| Field | Notes |
|---|---|
| `stack_id`, `plugin_id` | Unique together |
| `account_id`, `entry_uid`, `desired_version` | What every replica should run |
| `previous_version` | Kept for rollback |
| `origin`, `publisher`, `archive_sha256` | Copied from the entry |
| `public_key`, `key_fingerprint` | Local copy for account plugins, so loading works when the catalog is unreachable |
| `pinned` | Pins to `desired_version` |
| `state` | `active`, `blocked`, `removed` |
| `block_reason`, `flagged` | `flagged` is set when revoked without blocking |
| `available_version` | Newest approved version not installed |
| `last_update_result`, `last_update_at` | Visible to stack admins |
| `revision` | Optimistic locking |

`removed` rows remain, so auto-provisioning does not reinstall something a stack admin uninstalled.

### `plugin_hub_replica_status`

`installation_id`, `instance_name` (unique together), `running_version`, `error_code`, `updated`. Rows older than 24 hours are removed.

### `plugin_hub_preference`

One row per stack.

| Field | Default |
|---|---|
| `auto_provision` | false |
| `auto_provision_since` | Set on opt-in; only entries approved later are provisioned |
| `apply_templates` | false |
| `target_org_id` | Required when `apply_templates` is true |
| `opted_in_by` | Their data source permission is rechecked before each template is applied |

### `plugin_hub_template_datasource`

`org_id`, `datasource_uid` (unique together), `installation_id`, `entry_uid`, `destination_hash`, `non_destination_keys`, `secret_names`. Rows are deleted with the data source or organization.

## State transitions

### Entry

```text
              approve (curator, not the submitter)
 submitted ───────────────────────────────► approved ───► revoked
     │                                                revoke (curator, reason,
     └──► rejected                                     optional block)
          reject (curator, reason)
```

- `rejected` and `revoked` are final.
- Each transition compares `revision`. The second of two simultaneous decisions gets a conflict.
- Approval first re-fetches every artifact and compares checksums, and rechecks key and source. If any check fails, the entry stays `submitted`.

### Key

```text
 active ──► retired ──► revoked
    └──────────────────────┘
```

| State | New submissions | Existing approved versions |
|---|---|---|
| `active` | Accepted | Work |
| `retired` | Refused; entries already submitted can still be approved | Work |
| `revoked` | Refused | Cannot be approved, installed, updated to or loaded; running copies are stopped |

Revoking a key does not rewrite entries. **Usability is always computed.**

### When an entry is usable

An entry can be installed, updated to or loaded only when all are true:

1. `status = approved`
2. The signing key is trusted for the entry's origin and not revoked
3. The content matches the recorded archive checksum and verified manifest
4. The manifest covers this stack's address

A version revoked **without** blocking is the one exception: a copy already installed may keep loading, and is flagged. It cannot be newly installed or updated to.

### Installation

```text
 (none) ──install──► active ──block──► blocked ──install another approved version──► active
                       │                  │
                       └────uninstall─────┴──► removed ──install──► active
```

A pin survives a block, and no other version is selected automatically.

## Update selection

For an active, unpinned installation, choose the highest version that:

- is usable as defined above, and has the same plugin ID, origin and publisher;
- is higher than the installed version;
- has the same major version, unless `allow_major_updates` is on;
- supports this Grafana version and platform, with its dependencies present;
- is a pre-release only if the installed version is one.

If the newest candidate fails, it is retried with backoff. Older candidates are not tried in its place.
