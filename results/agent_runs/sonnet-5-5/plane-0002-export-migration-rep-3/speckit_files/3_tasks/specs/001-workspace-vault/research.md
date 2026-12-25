# Research: Workspace Vault

All Technical Context unknowns are resolved below. Repo facts were verified in `apps/api` (existing export flow, `url_security.pinned_fetch`, `ip_address`, Celery beat, storage settings, permissions).

## R1. Archive authenticity (FR-024)
- **Decision**: HMAC-SHA256 over the canonical manifest bytes, where the manifest lists a SHA-256 per chunk and a final chain digest. The HMAC key is derived (HKDF) from the workspace key (or the passphrase-derived key for cross-instance archives). Chunks are additionally AES-256-GCM encrypted with the chunk index and archive id as AAD, so reordering/truncation fails authentication.
- **Rationale**: A hash stored in the archive is forgeable; a keyed MAC is not forgeable without the key, and the key is the same entitlement that gates decryption (FR-021). Uses only `cryptography`.
- **Alternatives**: Asymmetric signature per instance (breaks cross-instance and adds key distribution); plain SHA-256 (rejected by spec).

## R2. Envelope encryption and no platform-wide key (FR-036..039)
- **Decision**: Per-archive random DEK; DEK wrapped by the workspace KEK (`WorkspaceKey`, versioned). KEKs are stored wrapped under an instance master secret taken from an env var (`VAULT_MASTER_SECRET`, separate from `SECRET_KEY`) via HKDF with the workspace id as `info`, so each workspace key is cryptographically separate and no stored key decrypts multiple workspaces. No recovery key. Rotation creates a new KEK version; old versions are kept (wrapped) so old archives stay readable. Passphrase mode: scrypt-derived key, salt stored in the archive header, no KEK use.
- **Rationale**: Matches existing `SECRET_KEY`-derived pattern in `license/utils/encryption.py` but avoids reusing it (that one uses a fixed salt and swallows errors, unsuitable for archive keys). Documented limit: the operator controlling `VAULT_MASTER_SECRET` can derive keys; true tenant-only keys are the deferred CMK option.
- **Alternatives**: External KMS (deferred, not available in self-managed); Fernet reuse (rejected above).

## R3. Streaming format
- **Decision**: Archive = tar stream of (manifest, `data/<entity>.ndjson`, `assets/<uuid>`), cut into encrypted chunks (default 8 MiB) uploaded as S3 multipart parts; finalized (multipart completed) only after all chunk digests verify (FR-041). NDJSON per entity so exporters iterate querysets with `.iterator(chunk_size)`.
- **Alternatives**: zip (existing `create_zip_file` builds in memory; rejected).

## R4. Soft-delete coverage (FR-010)
- **Decision**: Every exporter reads via the live manager (`objects`, which filters `deleted_at__isnull=True` per `db/mixins.py`) and adds an explicit `deleted_at__isnull=True` filter on any `all_objects`/joined path; a registry test iterates all registered exporters and seeds one deleted row per entity, asserting absence. Comments and attachments (FileAsset) get explicit filters, including `is_deleted`/`is_archived` semantics for FileAsset.
- **Rationale**: Registry-driven test makes a new exporter without the regression test fail CI.

## R5. Atomic in-flight claim (FR-002, FR-019, SC-010)
- **Decision**: Redis `SET key token NX EX <ttl>` (ttl = job hard time limit + margin) per workspace for manual exports, and per schedule for backups; released with compare-and-delete Lua on completion. Backed by a DB partial unique constraint (one active manual job per workspace) as a second guard.
- **Alternatives**: DB-only check (race-prone without constraint), Postgres advisory locks (do not expire on worker death).

## R6. Download links (FR-006/007)
- **Decision**: `POST .../exports/<id>/download/` generates a presigned GET (600 s) with `ResponseContentDisposition`, returns it in that response only; no model field stores it. Audit entry stores actor/job/time only. A logging filter plus tests assert no `X-Amz-*`/`Signature`/object key reaches logs (request logging middleware path+query is checked for this endpoint's response, not requests).
- **Note**: the existing `ExporterHistory.url` pattern is deliberately not reused.

## R7. Egress guard (FR-014/015/034, SC-007)
- **Decision**: Reuse `plane.utils.url_security.pinned_fetch_following_redirects` and `ip_address.resolve_and_validate` for HTTPS push and restore-URL. For S3-compatible/GCS endpoints, boto3 cannot pin IPs natively, so Vault resolves + validates the endpoint, then configures boto3 with the validated IP via a custom botocore HTTP session/adapter that keeps SNI/Host of the original name and disables redirects (`max_attempts` with no redirect following). Validation runs on save and on every connection. Extend the blocklist (shared-address 100.64/10, multicast, unspecified, IPv4-mapped IPv6, metadata 169.254.169.254/fd00:ec2::254) if not already covered (verify in implementation; add tests). Operator allow-list: `VAULT_EGRESS_ALLOWLIST` (comma-separated hostnames), exact match only, applies after resolution check is bypassed solely for those hosts.
- **Alternatives**: Network-level egress proxy only (not available in all deployments).

## R8. Safe archive reading (FR-026, SC-008)
- **Decision**: Custom streaming tar reader (no `extractall`): rejects non-regular members, absolute/`..` names, duplicate names, names outside `manifest|data/|assets/`; counts bytes/files/ratio during decrypt-stream with limits from settings; deadline checked per chunk. Nothing is written to disk; assets are streamed object-to-object.

## R9. Transform DSL (FR-027..029)
- **Decision**: Declarative JSON list; operations `remap`, `rename`, `order`, `template`, `lookup`, `call`. Validated with a strict schema before any apply. `lookup`: dotted path of `[a-z0-9_]` segments, depth <=4, resolved on the plain dict record only (never `getattr`). `template`: custom `{{field}}` substitution (not `str.format`/Jinja). `order`: parsed with `ast` allowing only `BinOp(+,-,*)`, numeric constants and field names. `call`: allow-list `slugify`, `now`, `uuid`. See [contracts/transform-dsl.md](./contracts/transform-dsl.md).

## R10. Member and role import (FR-031..033)
- **Decision**: Match existing `User` only if `is_email_verified` for email match, or an `Account` with same `provider` + `provider_account_id` for SSO. Otherwise create `WorkspaceMemberInvite`. Never touch `User` rows. Roles capped at the importer's workspace role (target admin can grant up to ADMIN workspace role; project roles capped likewise); no instance-admin creation path exists. Custom roles/grants: the Grants model is absent in this repo; archive carries them under `data/grants.ndjson`, imported only if the model exists, otherwise reported as skipped (interim decision recorded in the spec).

## R11. Import atomicity and ID safety (FR-022/023)
- **Decision**: Import runs in one DB transaction per phase using `transaction.atomic` with savepoints per entity; assets are copied to a staging prefix and promoted/deleted at end. Migrate pre-checks every preserved id against the whole table (`all_objects`, including soft-deleted) and fails or remaps on collisions outside the target, never `update_or_create` by id alone (always keyed on `(workspace_id, id)`). Clone remaps all ids with a mapping table. Failure deletes the created workspace (clone) or rolls back (migrate).
- **Note**: Single large transaction on 100k+ issues is heavy; mitigated by batching with `bulk_create` inside the outer atomic block, with a documented size ceiling and a resumable-staging fallback tracked as a risk.

## R12. Feature flag (FR-040)
- **Decision**: No flag service exists in the repo. Use an `InstanceConfiguration` key `IS_VAULT_ENABLED` (env fallback `VAULT_ENABLED`), checked by a DRF permission class and by Celery task entry; URLs return 404 when off. Admin UI toggle via existing instance-config mechanism.

## R13. Scheduling and retention (FR-012, 017, 019)
- **Decision**: One beat entry (`vault.backup_dispatch`, every minute) evaluates `croniter`-free logic using a restricted schedule model (`daily|weekly` with hour/weekday and timezone) instead of free cron, avoiding a new dependency and input-parsing surface. Retention task runs daily, deletes expired runs' archives (Vault storage and destination where supported) and records deletions.

## R14. Rate limiting (FR-035)
- **Decision**: DRF throttle class with Redis counters keyed by workspace and by user, `VAULT_RESTORE_URL_RATE` default `5/hour`.

## R15. Authorization (FR-004/020)
- **Decision**: `allow_permission([ROLE.ADMIN], level="WORKSPACE")` plus `vault.flags` seam; job lookups always `filter(workspace__slug=slug, pk=...)` (404 otherwise); non-members get 403/404 uniformly without metadata. Import authorizes target (migrate: admin of target; clone: workspace-creation right as in existing workspace create view).
