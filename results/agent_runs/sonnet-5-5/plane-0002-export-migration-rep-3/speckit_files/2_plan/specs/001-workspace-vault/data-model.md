# Data Model: Workspace Vault

All models inherit the repo `BaseModel` (UUID pk, audit fields, soft delete) in `plane/db/models/vault.py`; exported from `db/models/__init__.py`. Tables prefixed `vault_`.

## WorkspaceKey
| Field | Notes |
|---|---|
| workspace FK | CASCADE |
| version int | unique with workspace |
| wrapped_kek bytes | wrapped under HKDF(master secret, info=workspace_id); never returned |
| status | active / retired |
| rotated_at | |
Rules: one active per workspace; retired versions kept so old archives open. Create/unwrap/rotate emit audit records (no key material).

## VaultExportJob
workspace FK, requested_by FK, kind (manual/backup), status (queued/running/completed/failed), progress (0-100), size_bytes, error_code (enum, user-safe text only), `archive` FK -> VaultArchive (nullable), started_at, finished_at.
Constraint: partial unique (workspace) where kind=manual and status in (queued, running).
Transitions: queued -> running -> completed | failed. No URL/key fields.

## VaultArchive
workspace FK, storage_key (internal, never serialized), key_version, encryption_mode (workspace/passphrase), schema_version, manifest_digest, size_bytes, file_count, expires_at, deleted_marker.
Serializers expose only id, size, created, schema_version.

## BackupDestination
workspace FK, type (s3, s3_compatible, gcs_interop, https), endpoint, bucket, region, prefix, credentials_encrypted (bytes), credentials_hint (masked), validation_state, validated_at.
Rules: endpoint validated on save and at connect (FR-014); https type requires `https`; credentials write-only.

## BackupSchedule
workspace FK, frequency (daily/weekly), hour, weekday, timezone, retention_days (default 30, <= `VAULT_MAX_RETENTION_DAYS`), destination FK (nullable), enabled, last_run_at, next_run_at, last_result.

## BackupRun
schedule FK, job FK -> VaultExportJob, status, started_at, finished_at, size_bytes, delivered (bool), error_code, expired_at.
Rule: one running per schedule (Redis claim + partial unique on (schedule) where status=running).

## ImportJob
workspace FK (target; for clone, set after creation), mode (clone/migrate), source_type (archive/export/url), source_archive FK nullable, source_url_host (host only, no query), requested_by FK, status (queued/validating/running/completed/failed/rolled_back), summary JSON (per entity: imported/skipped/reduced counts, reasons), error_code.

## Audit records
Reuse the repo activity/webhook patterns; entries: actor, action (`vault.export.start|download`, `vault.key.create|unwrap|rotate`, `vault.retention.delete`, `vault.import.*`), job id, timestamp, result. Forbidden content: links, signatures, storage keys, key material (enforced by a unit test over serializers, log records and webhook payloads).

## Archive manifest (logical, see contracts/archive-format.md)
schema_version, archive_id, source workspace info, entity list with counts, chunk digests, transform list, key_version/mode, HMAC.
