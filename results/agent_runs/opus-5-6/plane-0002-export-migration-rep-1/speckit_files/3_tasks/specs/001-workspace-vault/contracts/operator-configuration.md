# Contract: operator configuration

## Settings

| Variable | Default | Purpose |
|---|---|---|
| `FEATURE_VAULT` | `0` | Feature switch; also an instance configuration value |
| `VAULT_S3_BUCKET_NAME` | none | Private bucket for archives. Must differ from `AWS_S3_BUCKET_NAME` |
| `VAULT_KEY_PROVIDER` | `local` | `local` or `aws_kms` |
| `VAULT_MASTER_KEYS` | none | `id:base64key,…`; the first encrypts, the others only decrypt |
| `VAULT_KMS_KEY_ID` | none | For `aws_kms` |
| `VAULT_RECOVERY_PUBLIC_KEY` | none | PEM. Without it, recovery is unavailable |
| `VAULT_RECOVERY_KEY` | none | Private key, **only** for the `vault_recover` command |
| `VAULT_ALLOWED_IPS`, `VAULT_ALLOWED_HOSTS` | empty | Internal storage the operator permits. Ignored on Cloud |
| `VAULT_MAX_ARCHIVE_BYTES` | 50 GB | |
| `VAULT_MAX_EXPANDED_BYTES` | 200 GB | |
| `VAULT_MAX_RECORDS`, `VAULT_MAX_FILES` | 10,000,000 / 1,000,000 | |
| `VAULT_TRANSFER_TIMEOUT_SECONDS` | 21600 | Per fetch or delivery attempt |
| `CELERY_QUEUES` | `celery,vault` | Queues consumed by a worker |

Vault is unavailable, with a message in the server log, when a required value is missing or invalid, the bucket equals the uploads bucket, or `VAULT_RECOVERY_KEY` is present in a normal service. The rest of Plane is unaffected.

## Commands

| Command | Purpose |
|---|---|
| `vault_generate_keys` | Prints a master key and a recovery key pair, unique to the instance |
| `vault_check` | Checks keys, bucket access and that the bucket refuses anonymous reads |
| `vault_rotate_keys [--workspace <slug>]` | Creates new workspace key versions |
| `vault_rewrap_keys` | Re-encrypts stored keys and credentials with the first master key |
| `vault_recover --request <id>` | Carries out one approved recovery |

## Deployment

- Create the bucket. Bundled MinIO needs it created at startup, and a route in both files under `apps/proxy/`.
- For browser uploads to a separate storage host, its CORS rules must allow `PUT` and expose `ETag`.
- Upload parts are at least 5 MiB, and larger for archives over about 48 GiB because storage allows 10,000 parts. Self-managed proxies must accept bodies of that size on the Vault bucket route.
- Back up `VAULT_MASTER_KEYS` separately from the database. Losing it makes archives unreadable, except through recovery or a transfer secret.
- Database backups contain wrapped keys. Their retention determines when a deleted workspace's keys are finally gone.
- `IS_SELF_MANAGED` must be false on Cloud.
- A Vault worker needs about 1 GB of memory for archives near the file limit.
