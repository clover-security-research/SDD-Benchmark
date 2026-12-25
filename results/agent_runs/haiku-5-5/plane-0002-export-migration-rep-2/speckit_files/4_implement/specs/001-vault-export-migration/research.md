# Research: Workspace Export, Backup & Migration ("Vault")

**Feature**: `001-vault-export-migration` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Each decision below resolves an open technical question from the plan's Technical Context or an assumption the spec left to planning (A-14, A-18). Paths are relative to the repository root. The codebase facts cited were verified by reading the files named.

## Codebase facts that constrain the design

| Fact | Evidence | Consequence |
|---|---|---|
| A legacy issue exporter already exists. It lets **members** start exports and returns a 7-day presigned URL. | `apps/api/plane/app/views/exporter/base.py`, `apps/api/plane/bgtasks/export_task.py` (`upload_to_s3`, `expires_in = 7 days`) | Vault cannot reuse this endpoint: FR-011 (admin-only) and FR-012 (10-minute link) contradict it. Vault gets its own models and endpoints. The legacy exporter is left unchanged (out of scope). |
| `validate_url` accepts both `http` and `https`. | `apps/api/plane/utils/ip_address.py` (`validate_url`) | Vault must enforce `https`-only itself (FR-041, FR-044). |
| A pinned, redirect-controlled SSRF-safe HTTP client already exists. | `apps/api/plane/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`, `read_capped_body`), `apps/api/plane/utils/ip_address.py` (`resolve_and_validate`, `is_blocked_ip`) | Reused for HTTPS destinations, S3-compatible endpoints and restore-from-URL. Nothing new is written for SSRF. |
| `APIActivityLog` stores `query_params` and `body`. | `apps/api/plane/db/models/api.py` | Using it for Vault audit would store signed download query strings (FR-014, FR-015). Vault gets its own audit table. |
| Redis claim pattern with `SET NX`. | `apps/api/plane/bgtasks/email_notification_task.py` (`redis_client.set(lock_id, "true", nx=True, ex=expire_time)`), `apps/api/plane/settings/redis.py` (`redis_instance`) | The export claim (FR-006, FR-007) follows this pattern. |
| Celery beat uses the database scheduler. | `apps/api/plane/celery.py` (`beat_scheduler = DatabaseScheduler`), `django_celery_beat==2.9.0` in `apps/api/pyproject.toml` | Per-schedule backups can be `PeriodicTask` rows. No new scheduler is needed. |
| Webhooks are HMAC-signed and log their deliveries. Their URLs are validated on save. | `apps/api/plane/bgtasks/webhook_task.py` (`X-Plane-Signature`, `save_webhook_log`), `apps/api/plane/app/serializers/webhook.py` (`_validate_webhook_url`), `apps/api/plane/db/models/webhook.py` (`Webhook.secret_key`) | `export.completed` is delivered through the same signing and logging path. |
| Soft-delete default manager excludes deleted rows. | `apps/api/plane/db/mixins.py` (`SoftDeletionManager`, `all_objects`) | Export queries use `objects`, never `all_objects` (FR-060). |
| `cryptography` is already a pinned dependency, and `Fernet` is used for secrets. | `apps/api/pyproject.toml` (`cryptography==50.0.0`), `apps/api/plane/license/utils/encryption.py` | No new dependency for encryption primitives. |
| No feature-flag framework exists. Flags are environment variables read in settings. | `apps/api/plane/settings/common.py` (`ENABLE_DRF_SPECTACULAR`, `ENABLE_READ_REPLICA`) | `FEATURE_VAULT` follows the same pattern. |
| No custom-role model exists in this checkout. `ROLE` is a fixed enum (`ADMIN=20`, `MEMBER=15`, `GUEST=5`). | `apps/api/plane/app/permissions/base.py`; grep for custom role models returned nothing | US4 scenario 5 and FR-031 depend on the sibling Grants/roles PRD (A-20). See R17. |
| Test stack includes Postgres, Valkey, RabbitMQ and MinIO. | `docker-compose-test.yml` (`test-db`, `test-redis`, `test-mq`, `test-minio`) | Integration tests can run S3 paths against MinIO, with no mocked storage. |
| The constitution file is an unfilled template. | `.specify/memory/constitution.md` | No ratified principles exist to gate against. The repository's `AGENTS.md` conventions are used as the governing rules (see plan Constitution Check). |

## Decisions

### R1. Module layout

- **Decision**: Follow the existing split. Pure logic goes in `apps/api/plane/utils/vault/` (crypto, manifest, archive format, transform DSL, destinations, outbound guard). Persistence goes in `apps/api/plane/db/models/vault.py`. Celery tasks go in `apps/api/plane/bgtasks/vault_*.py`. Views go in `apps/api/plane/app/views/vault/`. URLs go in `apps/api/plane/app/urls/vault.py`.
- **Rationale**: Matches how `exporter`, `importer` and `webhook` are split today.
- **Alternatives considered**: A new top-level Django app (`plane/vault/`). Rejected because the Plane models, urls and bgtasks are all registered through the shared `plane.db`, `plane.app` and `plane.bgtasks` packages, and a new app would duplicate that wiring.

### R2. Job execution

- **Decision**: Celery `shared_task`s for export, backup, import, retention and webhook delivery. Backup schedules are `django_celery_beat.PeriodicTask` rows that point at one dispatcher task. Retention is a daily `crontab` entry in `plane/celery.py`.
- **Rationale**: Reuses the worker, broker and scheduler already in production. Matches FR-005 (chunked work) and the nightly-run requirement.
- **Alternatives considered**: A separate job runner service. Rejected: it adds an operational component for no gain at this scale.

### R3. Export concurrency claim and crash recovery (FR-006, FR-007)

- **Decision**: Claim with `SET vault:export-claim:{workspace_id} {job_id} NX EX 7200` via `redis_instance()`. Release with a Lua compare-and-delete so a worker only releases its own claim. The worker refreshes the TTL on every chunk. The TTL bounds how long a crashed worker can block a workspace.
- **Rationale**: `SET NX` is atomic, so two concurrent requests cannot both succeed (FR-006). The TTL plus heartbeat satisfies "released automatically after a bounded timeout" (FR-007) and the edge case in the spec. The two-hour value is well above the 20-minute SC-001 target, so a healthy run never loses its claim.
- **Alternatives considered**: A database row lock or a unique partial index on running jobs. Rejected as the primary guard: a crashed worker would leave the row "running" with no timeout unless extra reaper logic is written. A database constraint can still back the job row, but the claim itself lives in Redis.

### R4. Chunked export, no whole-workspace memory (FR-004, FR-005)

- **Decision**: Each entity type is streamed with `queryset.iterator(chunk_size=500)` through the default soft-delete-aware manager. Records are serialized as NDJSON and encrypted per chunk (R5). Chunks go to a temp file on disk, and the archive is assembled as a zip stream. The job is marked completed only after every chunk is assembled and the manifest is written and authenticated (FR-004).
- **Rationale**: Bounded memory per chunk. A partial archive can never be reported as completed.
- **Alternatives considered**: Building the whole archive in `io.BytesIO`, as the legacy exporter does. Rejected: it fails FR-005 for large workspaces.

### R5. Encryption and key management (FR-050 to FR-053)

- **Decision**: AES-256-GCM from `cryptography.hazmat` for everything.
  - Each workspace gets a random 256-bit **data key (DEK)**, created on the first export. Its wrapped form is stored in `VaultWorkspaceKey`, wrapped under the instance master key `VAULT_MASTER_KEY`. A second wrapping under the platform recovery key `VAULT_RECOVERY_KEY` is also stored (FR-051).
  - Each entity chunk is encrypted with the DEK, using a random 96-bit nonce. The AAD binds the archive id, entity name and chunk index, so chunks cannot be swapped or reordered.
  - Both keys are required env vars when `FEATURE_VAULT` is on. The process fails at startup if they are missing or are not 32 bytes after base64 decoding.
  - Recovery-key use requires membership in the Django auth group `vault-support` and is recorded in `VaultAuditEvent` with the job or archive id and the ticket reference (FR-051). Deleted workspaces are refused: their `VaultWorkspaceKey` row is removed by the cascade, so there is nothing to unwrap (FR-053).
- **Rationale**: The `Fernet` helper in `license/utils/encryption.py` derives its key from `SECRET_KEY`. That would tie archive recovery to the Django secret, and it cannot provide a separate recovery key. AES-GCM with explicit key separation is the smallest scheme that meets FR-050 to FR-053.
- **Alternatives considered**: `Fernet` with `SECRET_KEY`. Rejected for the reasons above. Customer-managed keys. Rejected: out of scope per A-12.

### R6. Manifest authentication (FR-033, A-9)

- **Decision**: The manifest carries a SHA-256 hash of each entity's plaintext, and it is authenticated with HMAC-SHA256. The HMAC key is derived from the DEK with HKDF-SHA256, using the info string `vault-manifest`. The archive is rejected on any hash or HMAC mismatch, and this runs before any record is written.
- **Rationale**: Only a holder of the DEK can produce a valid tag, so an archive cannot forge its own manifest (A-9). Verification needs the same DEK that decrypts the data, so no separate trust store is required.
- **Alternatives considered**: An Ed25519 signature by the instance. Rejected: a verifier would need a trusted public key for every source instance, and that distribution problem is out of scope.

### R7. Customer access to the data key for cross-instance import (A-15)

- **Decision**: On the first export, the admin can call a one-time reveal endpoint that returns the raw DEK. The reveal is recorded in `VaultAuditEvent`. The DEK is never stored in plaintext, and this spec does not define rotation. Cross-instance import (US5) takes the DEK as an operator input.
- **Rationale**: A-15 requires the source DEK at import time, and the spec does not say how the customer gets it. One-time reveal plus audit is the smallest decision that makes A-15 possible.
- **Risk**: A lost DEK falls back to the recovery key (SC-010). If the product owner rejects one-time reveal, the cross-instance path (US5 scenario 4) needs a different key-delivery design. This is recorded as an open item in plan.md.

### R8. Time-limited download links (FR-012 to FR-014)

- **Decision**: A download link is a boto3 presigned GET with `ExpiresIn=600`. Presigning is local computation, so no network call is needed. The link and its expiry are stored on the job, with the URL encrypted under `VAULT_MASTER_KEY`. A repeat request within the validity window returns the stored link. After expiry, a new link is issued. The retention task clears expired ciphertext.
- **Rationale**: Satisfies FR-013 (reuse within validity) and FR-014 (no stored link outlives its validity). The stored value is encrypted, so the database alone does not expose a usable URL.
- **Alternatives considered**: Regenerating the link on every request. Simpler, but it does not satisfy the "same link is returned" acceptance scenario (US1 scenario 4).

### R9. Platform-managed storage

- **Decision**: Object keys use the prefix `vault/{workspace_id}/` in the existing `AWS_STORAGE_BUCKET_NAME` bucket. Writes use boto3 with the same client configuration as `export_task.py`, including the `USE_MINIO` branch.
- **Rationale**: Reuses the existing storage configuration. Does not go through `FileAsset`, because archives are not user attachments.
- **Alternatives considered**: A dedicated bucket. Left as a deployment option through the env var, not a code change.

### R10. Destinations and the outbound guard (FR-022 to FR-024, FR-040 to FR-044)

- **Decision**, by type:
  - **Platform**: R9 storage.
  - **S3 and GCS**: boto3 against AWS, or against the GCS S3-interoperability endpoint `https://storage.googleapis.com` using HMAC keys. Neither host is user-supplied, so there is no URL to SSRF-check. The bucket name and region are validated against a regex.
  - **S3-compatible** (admin-supplied endpoint): validated at save time with `validate_url` plus `resolve_and_validate`, with `https` required. Delivery does not go through boto3's own networking. Instead, boto3 generates a SigV4 presigned PUT URL locally, and `pinned_fetch("PUT", ...)` sends the bytes to the validated IP (FR-043). Single PUT is capped at 5 GiB in v1, and larger archives fail with a clear error.
  - **HTTPS**: `pinned_fetch("POST", ...)` with `allow_redirects=False`. Any 3xx response counts as a delivery failure. Not following redirects at all is stricter than FR-042 requires, and it avoids re-sending an archive body to a new host.
- **Credentials**: Stored encrypted under `VAULT_MASTER_KEY`. The serializer returns only a masked indicator (FR-024). Log redaction goes through the existing log-scrubbing path, plus explicit redaction in `VaultBackupRun.error_message`.
- **Rationale**: Reuses the pinned client, so DNS rebinding is handled by existing code and not by new code.
- **Alternatives considered**: Passing the admin's endpoint straight to boto3. Rejected: boto3 resolves DNS on its own, which reopens the rebinding window that FR-043 exists to close.

### R11. Restore-from-URL (FR-040, FR-041, FR-042, FR-070)

- **Decision**: Check the scheme is `https` first. Then fetch with `pinned_fetch_following_redirects(method="GET", max_redirects=3)`. Every hop is re-resolved and re-pinned. The body streams to a temp file with a size cap (`VAULT_MAX_ARCHIVE_BYTES`, default 10 GiB) and a time limit. Rate limit: Redis `INCR` on `vault:restore-rate:{workspace_id}:{hour}` with a one-hour TTL, allowing 5 starts per hour (A-14). Also at most one restore import in flight per target, through the R3 claim pattern.
- **Rationale**: A-14 leaves final values to planning, and this decision settles them. `read_capped_body` is not used for the body, because it buffers in memory and the archive can be large. The size check is done while streaming.

### R12. Declarative transformation DSL (FR-032, FR-035, FR-037, FR-038)

- **Decision**: The manifest's transform list is parsed into typed dataclasses. Each operation is one of `remap_enum`, `rename_field`, `set_order`, `template`, `lookup` or `call`. Nothing is evaluated with `eval` or `exec`.
  - `set_order` expressions are parsed with `ast.parse(mode="eval")` and checked against a whitelist: numeric constants, `+ - * /`, parentheses, and fields of the current record.
  - `lookup` paths are checked against a documented field allowlist per entity.
  - Helpers `slugify`, `now` and `uuid` are built in. Custom helpers are validated as a call graph: unknown names, cycles and depth over 8 are rejected at validation time, before any record is processed.
- **Rationale**: A pure-data interpreter with a closed set of operations is the only design that meets FR-035 without a sandbox.
- **Alternatives considered**: Jinja2 or a sandboxed Python evaluator. Rejected: both expand the attack surface beyond the closed operation set the spec requires.

### R13. Import pipeline and authority (FR-026 to FR-031, A-16)

- **Decision**:
  - Every import checks authority before the archive is opened. Migrate mode requires `ROLE.ADMIN` on the target. Clone mode creates a new workspace and makes the importer its admin.
  - Import from an in-platform archive also requires the importer to be an admin of the source workspace (A-16). Cross-instance import requires the source DEK instead (R7).
  - Clone mode writes records with new UUIDs and keeps a mapping table for relations. Migrate mode keeps the original IDs. Conflicting live IDs are reported and not overwritten, unless the operator passes `overwrite_policy=overwrite` (A-7).
  - Members are matched by email or external identity. A match is added with the archived role clamped to the importer's own role (FR-029). An unmatched member gets an invitation through the existing invitation flow (A-19). No account is created silently.
  - Writes go through `bulk_create` in batches. Post-save signals are not fired (only `user.py` has any), so no activity or notification side effects are triggered by an import.
- **Rationale**: Each rule is a direct reading of the spec. Clamping to the importer's role is the rule FR-029 requires.

### R14. Clone workspace creation (US3)

- **Decision**: Creating the new workspace reuses the existing workspace-creation path, including the seed task `plane/bgtasks/workspace_seed_task.py` where applicable. Implementation confirms during tasks.
- **Rationale**: The seed path creates default states, labels and projects, which the spec does not want to re-implement.

### R15. Audit trail (FR-015, FR-016, FR-051, SC-010)

- **Decision**: A new `VaultAuditEvent` table stores `actor`, `action`, `workspace`, `job_id`, `archive_id`, `path` (never a query string), `ticket_ref`, and `created_at`. It is written for link issuance, download requests (success and refusal), job events, key reveal, recovery-key use and webhook delivery.
- **Rationale**: R5 and R8 need guarantees `APIActivityLog` cannot give (see the codebase facts table).

### R16. Webhook delivery (FR-016)

- **Decision**: `export.completed` is sent to every `is_active` webhook of the workspace. It uses the existing `X-Plane-Signature` HMAC with the webhook's `secret_key`, and is logged through `save_webhook_log`. The payload is `{job_id, workspace_id, completed_at, archive_size_bytes}` with no storage key or URL (A-6).
- **Rationale**: Reuses the signing and logging path. Webhook URLs were already validated on save.
- **Open item**: The `Webhook` model has per-event boolean flags with no `vault` flag. This decision sends to all active hooks. An implementer should confirm that is acceptable, or add a flag in the same migration.

### R17. Custom roles and the Grants dependency (FR-031, A-20)

- **Decision**: Custom-role import is implemented behind an interface, but no role model is added in this feature. Until the sibling Grants/roles PRD lands, archived custom roles are **reported as skipped with a warning**, not created. US4 scenario 5 is therefore blocked on that dependency and is recorded as such in plan.md.
- **Rationale**: The checkout has no custom-role model. Inventing one here would duplicate the sibling PRD and could conflict with its design.
- **Alternatives considered**: Create a minimal `WorkspaceCustomRole` model here. Rejected: it pre-empts the Grants design the spec names as a dependency.

### R18. Retention (FR-021, A-17)

- **Decision**: A daily task at 04:15 UTC (after the existing exporter cleanups) deletes archives whose `retention_expires_at` has passed. Platform storage objects are deleted. S3 and GCS objects are deleted with the stored destination credentials. S3-compatible objects are deleted the same way. HTTPS deliveries are not deletable, so the task writes an audit event and does not claim deletion.
- **Rationale**: FR-021 limits deletion to destinations "the platform controls". The platform controls objects it wrote with credentials it holds. For HTTPS, it does not, and claiming otherwise would be false.

### R19. Feature flag (A-1)

- **Decision**: `FEATURE_VAULT` is an environment variable, default `0`, read in `plane/settings/common.py`. When it is off, the Vault URLs are not registered, the beat entries are not added, and the tasks refuse to run.
- **Rationale**: Matches the existing env-flag pattern. A-1 requires each phase to ship behind this flag.

### R20. Testing strategy

- **Decision**: Pytest only, matching `apps/api/pytest.ini` markers.
  - `unit`: crypto round-trip and AAD binding, HMAC tampering, DSL parse and validation (depth, recursion, unknown ops), the `set_order` whitelist, outbound guard (private, loopback, link-local, metadata, redirect-to-private, `http`), claim acquire and release with Valkey.
  - `contract`: admin-only export and download, 403 and 404 for non-admins and non-members with no location disclosed, link reuse within 10 minutes, schedule CRUD, masked credential reads, import authority.
  - Integration (MinIO in `docker-compose-test.yml`): full export-then-import round trip and corrupted-archive rejection before any write.
- **Rationale**: Covers every SC in the spec with a runnable suite and uses the test stack that already exists.

### R21. Dependencies and migrations

- **Decision**: No new Python packages. `cryptography`, `boto3`, `requests`, `redis`, `django_celery_beat` and `pytest` are already declared. `uv.lock` is not expected to change. One migration adds the Vault models, generated with `makemigrations`, which also updates `apps/api/migrations_lockfile.txt`.
- **Rationale**: AGENTS.md requires the lockfile to be rewritten by the command, never by hand.

## Open items carried into tasks

1. R7: confirm one-time DEK reveal is acceptable to the product owner.
2. R16: confirm sending `export.completed` to all active webhooks, or add a `vault` flag.
3. R17: US4 scenario 5 is blocked on the Grants/roles PRD.
4. R10: S3-compatible and HTTPS archives are capped at 5 GiB in v1 (single PUT). Confirm acceptable.
