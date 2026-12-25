# Data Model: Private Plugin Hub

Tables are created by one migration, `pkg/services/sqlstore/migrations/plugin_hub_mig.go`. Every table has an auto-increment `id`; rows exposed through the API also have a `uid`. Every store method takes an `accountUID` and filters on it. Times are UTC. Large JSON uses `MEDIUMTEXT`, because MySQL's `TEXT` limit of 64 KB is too small for a large file list.

"Where" shows which instances write the table: **C** = catalog owner (`standalone` or `hub`), **S** = every stack. Members hold a read-only copy of approved and revoked entries, public halves of keys, hosts and settings.

## `plugin_hub_account` (C, copied to S)

| Field | Notes |
|---|---|
| `uid` | Unique. Created on first use; members receive theirs from the hub |
| `name`, `slug` | Used as `signedByOrgName` and `signedByOrg` |
| `revision` | Increases with every change that stacks need to see |
| `fetch_concurrency` | Default 5, range 1–50 |
| `address_patterns` | Extra `rootUrls` for Hub-signed plugins ([R6](./research.md#r6-account-keys-and-signing)) |

## `plugin_hub_entry` (C, copied to S)

One version of one plugin from one source.

| Field | Notes |
|---|---|
| `uid`, `account_uid` | |
| `source` | `private` or `public` |
| `plugin_id`, `version` | Read from the verified archive, not the request |
| `plugin_type`, `name` | From `plugin.json` |
| `status` | `submitted`, `approved`, `rejected`, `revoked` |
| `signature_type`, `signer`, `key_id` | Derived. `key_id` is empty until approval for unsigned submissions |
| `unsigned_on_submission` | Drives the curator warning |
| `artifacts` | JSON list of `{platform, url, sha256, size}`; private entries have one, with platform `any` |
| `manifest` | Full `MANIFEST.txt`, original or Hub-signed |
| `manifest_sha256` | Checked again at every load |
| `files`, `assets` | JSON lists with path, size and SHA-256 |
| `summary` | JSON: description, dependencies, backend flag, IAM permissions, roles, proxy routes, nested plugins |
| `template` | JSON, non-secret settings and secret field *names* only; nullable |
| `template_digest` | Covers all non-secret settings |
| `warnings` | For example, possible credential in a non-secret setting |
| `review_digest` | SHA-256 over artifacts, files, assets, manifest and template |
| `submitted_by_uid`, `submitted_by_login`, `submitted_at` | Login is a snapshot for display |
| `reviewed_by_uid`, `reviewed_by_login`, `reviewed_at`, `decision_reason` | |
| `revoked_by_uid`, `revoked_by_login`, `revoked_at`, `revoke_reason`, `revoke_stop` | |

**Unique**: (`account_uid`, `source`, `plugin_id`, `version`). This also refuses resubmission in any state.

**Validation**

- `plugin_id` must not be built in or, for private entries, a known public ID. The same applies to nested plugin IDs and aliases.
- `version` must be valid semantic versioning.
- The template is allowed only for data-source plugins.

**Transitions**

```text
submitted ──approve──▶ approved ──revoke──▶ revoked (final)
    └──────reject────▶ rejected (final)
```

Each transition is one `UPDATE … WHERE uid = ? AND account_uid = ? AND status = <expected>`. If no row changes, another decision won and the caller receives `409`. The transition, `revision` increase and audit row share a transaction. Reject and revoke require a reason. Approve also requires a matching `review_digest`, a reviewer other than the submitter, a signing key that is still active, and, for unsigned entries, creation of the signed manifest.

## `plugin_hub_submission` (C)

A temporary record of an attempt, deleted after 24 hours.

| Field | Notes |
|---|---|
| `uid`, `account_uid`, `submitted_by_uid` | Visible only to the submitter |
| `request` | JSON: source, URL, public ID/version, template without secrets |
| `state` | `queued` → `fetching` → `verifying` → `accepted` or `refused` |
| `error_code`, `error_detail` | For `refused` |
| `entry_uid` | For `accepted` |
| `lease_until` | A crashed worker's submission becomes `refused` with `interrupted` |

Template secrets are kept under the submission's namespace, moved to the entry on acceptance, and deleted on refusal or expiry.

## `plugin_hub_key` (C; public fields copied to S)

| Field | Notes |
|---|---|
| `uid`, `account_uid` | |
| `key_id`, `fingerprint` | Each unique within the account |
| `public_key` | Armored |
| `state` | `active`, `retired`, `revoked` |
| `has_private_key`, `is_signing` | At most one signing key, which must be active and have a private key |
| `created_at`, `retired_at`, `revoked_at` | Reminder shown 12 months after `created_at` |

| State | Verifies installed plugins | Accepted on new submissions | Signs |
|---|---|---|---|
| `active` | Yes | Yes | Only if `is_signing` |
| `retired` | Yes | No | No |
| `revoked` | No | No | No; private part deleted |

Allowed transitions: `active → retired → revoked`, and `active → revoked`.

## `plugin_hub_source` (C; copied to S)

A permitted artifact host. **Unique**: (`account_uid`, `host`, `port`).

| Field | Notes |
|---|---|
| `uid`, `kind` | `host` or `store`; at most one `store` |
| `host`, `port` | Normalized, no wildcard, default port 443 |
| `auth_type` | `none`, `basic` or `bearer` |
| `managed_by` | `config` rows come from `plugin_hub.allowed_hosts` and are read-only in the API |

## `plugin_hub_internal_plugin` (C)

`account_uid`, `plugin_id`, `added_by_uid`, `added_at`. **Unique**: (`account_uid`, `plugin_id`). It permits unsigned *submission* only and is never read during loading.

## `plugin_hub_stack` (C and S)

| Field | Notes |
|---|---|
| `uid`, `account_uid`, `name` | |
| `app_url` | Entered by the account admin, not reported by the member |
| `token_hash` | SHA-256 of a random 256-bit credential, shown once |
| `state` | `active` or `disabled` |
| `last_seen_at` | |
| `auto_provision`, `auto_provision_org_id`, `auto_provision_since`, `auto_provision_by_uid` | Set by the stack itself; default off |

`auto_provision_since` limits rollout to entries approved after opt-in.

## `plugin_hub_installation` (S; status copied to C)

Desired state of one plugin on one stack. **Unique**: (`stack_uid`, `plugin_id`).

| Field | Notes |
|---|---|
| `stack_uid`, `plugin_id`, `source` | `source` never changes. Changing it requires removal and a new install |
| `desired_entry_uid`, `previous_entry_uid` | |
| `generation` | Compare-and-set counter |
| `pinned`, `pinned_by_uid` | |
| `state` | See below |
| `error_code`, `error_detail` | |
| `failed_entry_uid`, `retry_after`, `attempts` | Backoff after a failed update |
| `template_org_id`, `template_ds_uid`, `template_applied_at` | Prevents a second creation |
| `cause`, `requested_by_uid` | User, or the approval or setting that caused an automatic change |
| `removed_at` | Prevents auto-provisioning from reinstalling a plugin an admin removed |

**States**

| State | Meaning |
|---|---|
| `pending` | Waiting for a replica |
| `installing` | Fetching, verifying or activating |
| `running` | All live replicas run the desired version |
| `degraded` | The previous version runs because the new one failed |
| `failed` | Not running, and there is no previous version |
| `blocked` | Needs a person: manual copy, missing dependency, uncovered address, or incompatibility |
| `stopped` | Stopped by revocation or loss of trust; overrides a pin |
| `removed` | Removed by an admin |

## `plugin_hub_replica_state` (S)

`replica_id` (new at every process start), `plugin_id`, `generation`, `running_version`, `state`, `error_code`, `heartbeat_at`. **Unique**: (`replica_id`, `plugin_id`). Rows without a heartbeat for 5 minutes are ignored and deleted. An old version directory is removed only when no live replica reports it.

## `plugin_hub_fetch_slot` (C)

`account_uid`, `slot`, `holder`, `expires_at`. **Unique**: (`account_uid`, `slot`).

## `plugin_hub_audit` (C and S)

Append-only: `account_uid`, `time`, `actor_type` (`user`, `system`, `stack`), `actor_uid`, `actor_login`, `action`, `plugin_id`, `version`, `stack_uid`, `target_uid`, `outcome` (`success`, `refused`, `failed`), `reason_code`, `cause`. There is no free-form payload field, so secrets and URLs have nowhere to go.

## Secrets

Stored in `SecretsKVStore` with organization 0:

| Namespace | Type | Deleted when |
|---|---|---|
| `plugin-hub/<account>/entry/<uid>` | `plugin-hub-template` | Entry is rejected or revoked |
| `plugin-hub/<account>/submission/<uid>` | `plugin-hub-template` | Submission finishes or expires |
| `plugin-hub/<account>/key/<uid>` | `plugin-hub-signing-key` | Key is revoked |
| `plugin-hub/<account>/source/<uid>` | `plugin-hub-source` | Source is removed |

Go structs holding decrypted values implement `String`, `GoString` and `MarshalJSON` as redacted, so accidental logging does not reveal them.
