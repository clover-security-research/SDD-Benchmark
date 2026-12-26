# Contract: Operator configuration

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `IS_VAULT_ENABLED` | `0` | Initial value of the switch; changed later in instance admin |
| `VAULT_KEY_PROVIDER` | `local` | `local` or `aws_kms` |
| `VAULT_MASTER_KEY` | none | 32 bytes, base64; for `local` |
| `VAULT_MASTER_KEY_PREVIOUS` | none | Accepted for decryption during rotation |
| `VAULT_KMS_KEY_ID` | none | For `aws_kms` |
| `VAULT_RECOVERY_PUBLIC_KEYS_A`, `_B` | none | Comma-separated public keys, at least one in each |
| `VAULT_S3_BUCKET_NAME` | main bucket | Separate bucket. With the bundled proxy, that bucket must be routed as well |
| `VAULT_ALLOWED_INTERNAL_HOSTS`, `VAULT_ALLOWED_INTERNAL_IPS` | none | Self-managed only |
| `VAULT_MAX_ARCHIVE_BYTES` | 50 GB | |
| `VAULT_MAX_EXPANDED_BYTES` | 200 GB | |
| `VAULT_AUDIT_RETENTION_DAYS` | 400 | Values under 365 are raised to 365 |

Private recovery keys must never be placed in the environment of a running service.

## Worker

A separate process runs `./bin/docker-entrypoint-vault-worker.sh`, consuming only the `vault` queue. It is added to `docker-compose.yml`, `docker-compose-local.yml`, `deployments/cli/community/docker-compose.yml` and the all-in-one `supervisor.conf`. Operators with their own manifests must add it; otherwise jobs fail with `no_worker`.

It needs little disk space (under 1 GB per running job) because archives are streamed.

## Commands

| Command | Where | Purpose |
|---|---|---|
| `vault_generate_master_key` | Anywhere | Prints a new key |
| `vault_generate_recovery_key` | **Offline machine** | Prints one key pair |
| `vault_check` | Service | Checks keys, recovery groups, worker, storage and that anonymous reads fail |
| `vault_rewrap_keys` | Service | Rewraps stored keys and credentials after a master key change |
| `vault_rotate_workspace_key --workspace <slug>` | Service | New workspace key version |
| `vault_add_recovery_slots` | Service | Seals unexpired archives to newly configured recovery keys |
| `vault_open_recovery_share` | **Offline machine** | Re-seals one custodian's share. Needs no database |

Turning the switch on fails with a list of what is missing unless keys and recovery groups are configured.

Losing the master key makes stored archives unreadable except through recovery or an issued transfer key. Back it up separately from the database.
