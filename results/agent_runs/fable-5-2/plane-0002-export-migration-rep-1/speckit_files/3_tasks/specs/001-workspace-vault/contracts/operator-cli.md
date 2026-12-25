# Contract: Operator interface (configuration and management commands)

Everything here is available to the instance operator only (shell or deployment configuration). None
of it is reachable from a workspace-facing API.

## 1. Configuration

| Name | Where | Meaning |
|---|---|---|
| `ENABLE_VAULT` | Instance configuration (`get_configuration_value`), env default `0` | Single feature switch (FR-057) |
| `VAULT_MASTER_KEY` | Environment | Base64 of 32 random bytes. Required when the switch is on; Vault operations fail closed without it |
| `VAULT_RECOVERY_PUBLIC_KEY` | Environment | Base64 X25519 public key. Unset = recovery capability disabled |
| `VAULT_RECOVERY_KEY_ID` | Environment | Label recorded with each recovery wrap |
| `VAULT_ALLOWED_DESTINATION_IPS` | Environment | Comma-separated CIDRs that backup destinations and restore URLs may reach although internal (FR-026). Default empty |
| `VAULT_ALLOWED_DESTINATION_HOSTS` | Environment | Comma-separated exact hostnames treated the same way. Default empty |
| `VAULT_BLOCKED_HOSTS` | Environment | Extra hostnames always refused, in addition to the platform's own services |
| Limits | Environment | See [research § 21](../research.md) |

The allow-lists are independent of `WEBHOOK_ALLOWED_IPS` / `WEBHOOK_ALLOWED_HOSTS`. HTTPS and
certificate verification still apply to allow-listed addresses.

## 2. `manage.py vault_generate_recovery_key`

Prints a new X25519 key pair once (private key to a file given by `--private-key-out`, created with
mode `0600`; public key and suggested key id to stdout). Stores nothing in the database.

## 3. `manage.py vault_recover_archive`

```text
--archive-id <uuid>            required
--private-key-file <path>      required; the recovery private key (never read from the environment)
--operator <name>              required; recorded in the audit trail
--reason <text>                required; recorded in the audit trail
--out <path>                   required; where the decrypted container is written (mode 0600)
```

Behaviour:

1. Writes a `recovery_key_used` audit record for the archive's workspace **before** decrypting
   (operator, reason, archive id, key id); aborts if the record cannot be written.
2. Unseals the archive's data key from `VaultArchive.recovery_wrap`, authenticates and decrypts the
   whole stream, writes the ZIP container to `--out`.
3. Exit codes: `0` success; `2` archive unknown, purged or without a recovery wrap; `3` wrong key;
   `4` integrity failure.

The audit record is visible to the workspace's admins at `GET …/vault/audit-logs/` (FR-055).

## 4. `manage.py vault_rotate_recovery_key`

```text
--new-public-key-file <path>   required
--new-key-id <label>           required
--operator <name>              required
```

Re-seals the data key of every archive in state `available` to the new public key (obtaining it
through the owning workspace's key), updates `recovery_wrap` / `recovery_key_id`, and writes one
`recovery_key_rotated` audit record per affected workspace. No stored object is rewritten and no
export is repeated. After it completes, the operator updates `VAULT_RECOVERY_PUBLIC_KEY` /
`VAULT_RECOVERY_KEY_ID` and retires the old private key. Idempotent; safe to re-run.

## 5. Celery

Vault tasks are routed to the `vault` queue. Deployments must run at least one worker consuming it
(the default worker command is updated to include it). Beat entries added to `plane/celery.py`:

| Entry | Schedule | Task |
|---|---|---|
| Dispatch due backups | every 5 minutes | `plane.bgtasks.vault_schedule_task.dispatch_due_backups` |
| Fail stalled jobs | every 5 minutes | `plane.bgtasks.vault_maintenance_task.fail_stalled_jobs` |
| Purge expired archives, uploads and deleted workspaces' data | hourly | `plane.bgtasks.vault_maintenance_task.purge_expired` |
