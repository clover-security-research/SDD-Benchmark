# Research: Workspace Vault — Export, Backup & Migration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves every technical choice the plan depends on. No `NEEDS CLARIFICATION` markers existed in the Technical Context. Each decision below records what was chosen, why, and what was rejected. Decisions were made without a stakeholder answer, as the spec's Assumptions section allows; items that owners must still confirm are marked **Owner confirm**.

Repository facts that drove the decisions were checked directly in this worktree:

- `apps/api/plane/bgtasks/export_task.py` and `apps/api/plane/db/models/exporter.py`: the existing exporter stores a 7-day presigned URL on the `ExporterHistory` row (`url`), and its status update is not atomic.
- `apps/api/plane/bgtasks/exporter_expired_task.py`: nightly deletion of S3 objects after 8 days, keyed by that row.
- `apps/api/plane/utils/url_security.py`: `pinned_fetch` and `pinned_fetch_following_redirects` connect to a validated IP literal, keep the original hostname for SNI and `Host`, never follow redirects automatically, and re-validate each hop.
- `apps/api/plane/utils/ip_address.py`: `is_blocked_ip`, `resolve_and_validate(hostname, allowed_ips, require_safe)`, `validate_url(url, allowed_ips, allowed_hosts)`.
- `apps/api/plane/bgtasks/webhook_task.py`: HMAC-SHA256 signing with `X-Plane-Signature`; `Webhook` model with `secret_key`, `is_active`, and `workspace`.
- `apps/api/plane/celery.py`: beat schedule (crontab entries; a `DatabaseScheduler` is configured).
- `apps/api/plane/license/utils/instance_value.py`: `get_configuration_value` reads instance configuration or environment variables.
- `apps/api/plane/app/views/workspace/base.py`: `DISABLE_WORKSPACE_CREATION` gate.
- `apps/api/plane/db/mixins.py`: `SoftDeleteModel` exposes `objects` (filters deleted) and `all_objects`; `Issue` uses `issue_objects` (`IssueManager`), so soft-delete filtering differs by entity (relevant to FR-002).
- `apps/api/plane/app/permissions/base.py`: `ROLE` enum (ADMIN 20, MEMBER 15, GUEST 5) and `allow_permission(allowed_roles, level="WORKSPACE")`.
- `apps/api/pyproject.toml`: Python 3.12, Django 5.2.17, Celery 5.5.3, `cryptography` 50.0.0, `boto3` 1.34.96, `requests` 2.33 (per `url_security.py` comment), pytest 9.0.3.
- No feature-flag framework, no audit-log model, no custom-roles model, and no `jsonschema` direct dependency exist in the repository (`jsonschema` 4.26.0 is locked transitively).

---

## R-01 — Export job model and the atomic "one manual export" check

**Decision**: Model each run as a `VaultExportJob` row. Enforce FR-004 with a PostgreSQL partial unique index on `(workspace_id)` where `trigger = 'manual' AND status IN ('queued', 'running')`. The start path inserts the row in the request transaction; a second concurrent insert violates the index, and the endpoint maps `IntegrityError` to HTTP 409 with the message "an export is already in progress". Scheduled runs use `trigger = 'scheduled'` and are outside the index (spec Other defaults).

**Rationale**: "check then start" is only atomic if the database enforces it. A unique partial index makes the outcome deterministic under any number of concurrent requests (SC-005), without advisory locks or `select_for_update` on the workspace row, and without holding a lock across the Celery enqueue.

**Alternatives considered**:
- `SELECT ... FOR UPDATE` on the workspace row followed by a check: correct, but it serializes all workspace writes that also lock the row and is easy to break in later edits.
- Redis lock: adds a second source of truth and fails open on Redis loss; rejected.
- Reusing `ExporterHistory`: its `status` values lack `queued` semantics for a unique constraint and it stores the link on the row (see R-05); rejected.

---

## R-02 — Point-in-time consistency across chunks

**Decision**: The export worker runs the whole snapshot read inside one transaction at `ISOLATION LEVEL REPEATABLE READ, READ ONLY`, opened before the first query and committed after the last chunk is written. Entity reads use server-side cursors (`.iterator(chunk_size=…)`) keyed by `id` for stable ordering. The job's `snapshot_at` is recorded as `transaction_timestamp()` at transaction start for reporting.

**Rationale**: FR-003 requires one consistent point in time captured at job start. REPEATABLE READ gives exactly that for all reads in the transaction, across every entity type, without per-entity timestamp logic. Plane runs PostgreSQL, so the isolation level is available.

**Trade-off accepted**: A 100,000-issue export holds one read-only transaction for up to the job duration (target under 20 minutes, SC-001). A long REPEATABLE READ snapshot does not block application reads or writes, but it prevents PostgreSQL from vacuuming row versions it may still need, so table bloat and replica lag can grow during the export. Mitigation: exports run on a dedicated Celery queue (`vault`) with bounded concurrency (one export worker per instance by default), and the quickstart includes a check on dead-tuple growth and replica lag during a large export.

**Alternatives considered**:
- Per-chunk reads filtered by `updated_at <= snapshot_at`: not a consistent view. A row changed after the snapshot loses its earlier state, and rows deleted or created during the export change the set. Rejected.
- Exported snapshot (`pg_export_snapshot` and `SET TRANSACTION SNAPSHOT` on worker connections): consistent across connections, but requires separate connections per reader and is not used elsewhere in Plane; rejected for complexity.

---

## R-03 — Chunking and archive assembly (FR-005)

**Decision**: The archive is written as one S3 multipart upload. Each encrypted chunk (target 8 MiB plaintext, which keeps every non-final part at or above S3's 5 MiB minimum after encryption overhead) is uploaded as one part as soon as it is produced. On completion, the worker calls `CompleteMultipartUpload`, then re-reads the completed object in full, recomputes the SHA-256 over the stored bytes and compares it to the value recorded in the manifest and the job row. The job is `completed` only after the comparison passes. Until then the job is `running` and the archive has no `VaultArchive` row exposed to download (FR-005; spec edge case "archive is not finalized").

On any failure the worker calls `AbortMultipartUpload` and marks the job `failed` with a reason. Retry means a new job, so a retry never exposes a partial archive (spec edge case).

**Rationale**: S3 multipart already provides the "chunks assembled" step atomically: the object does not exist until `CompleteMultipartUpload`. Verification after completion closes the gap between "assembled" and "verified". Holding no chunk files on local disk keeps worker memory and disk bounded.

**Alternatives considered**:
- Writing chunks as separate objects and concatenating them later: requires a second copy of all data and a second assembly step that can also fail; rejected.
- A local temp file for the whole archive, then one `upload_file`: bounded by worker disk and makes a 100,000-issue archive depend on local space; rejected as the default. (Used only for the restore path, see R-08.)

---

## R-04 — Encryption, per-workspace keys and the recovery key (FR-006, FR-007, FR-043)

**Decision**:
- Chunk encryption: AES-256-GCM from `cryptography` (`AESGCM`), 96-bit random nonce per chunk, associated data = `archive_id || chunk_index || is_last_flag`. Tampering with, reordering or truncating chunks fails authentication (SC-006).
- Per-workspace data key (DEK): 256-bit random key generated per workspace when first needed, stored only as `wrapped_dek` = AES Key Wrap (RFC 3394, `cryptography.hazmat.primitives.keywrap.aes_key_wrap`) under the platform KEK. The KEK is read from the instance secret store (environment variable `VAULT_KEK` of 32 bytes, base64; configuration key `VAULT_KEK` with `is_encrypted` through `get_configuration_value`). Plain DEKs are never persisted.
- Recovery wrap: each DEK is also wrapped under `VAULT_RECOVERY_KEK`, a separate 32-byte key held only by named platform operators. The row stores `recovery_wrapped_dek`. Use of the recovery key is restricted to the operator group and every use writes a `recovery_key_use` audit entry (FR-007, FR-045).
- Each archive records `data_key_ref` (the DEK row id plus key version), never the key itself.
- Cross-instance import (FR-043): the importing admin supplies the source instance's DEK as a base64 value for that request only. The request body is not logged; the value is held in memory for the import task's lifetime. Because Celery serializes task arguments, the key is passed through a short-lived Redis entry keyed by job id (TTL 15 minutes, deleted by the task on completion or failure) and never written to the database or logs. Redis is used only as a transport buffer; it is not a persistence layer.

**Rationale**: AEAD per chunk provides the tamper detection that FR-006 requires. Key wrapping with two KEKs satisfies FR-007 without storing plain keys. Using `cryptography` (already locked at 50.0.0) avoids new crypto dependencies.

**Alternatives considered**:
- Plane's existing `plane/license/utils/encryption.py` (Fernet from `SECRET_KEY` via PBKDF2 with a constant salt): a single global key, no per-workspace keys, no recovery wrap, and the salt is a constant; rejected.
- A KMS service: the repository has no KMS client; adopting one is a deployment decision outside this plan. Recorded as a follow-up in the quickstart "Production readiness" notes.
- Signing the archive instead of checksum-plus-AEAD: the spec's Assumptions already keep signatures as an open item. Checksum plus AEAD is the agreed scope.

**Owner confirm**: Enterprise/Compliance for the recovery KEK scope (spec Assumptions, FR-007); Daniel Kim for the cross-instance key handling (spec Assumptions, FR-043).

---

## R-05 — Download authorization, link lifetime and refused-request shape (FR-009 to FR-012)

**Decision**:
- Status endpoint: returns state, timestamps, `size_bytes`, `checksum_sha256` when complete. The serializer has no link or storage key field, and a contract test asserts the response keys.
- Download endpoint: the view checks, on every call, that the caller is an active `WorkspaceMember` with role ADMIN in the job's workspace. A non-member, a non-admin member, and an unknown job id all receive the same `404` response body `{"error": "Export not found"}`, so existence is not revealed (FR-009, spec acceptance 7). A non-admin *member* of the workspace also receives this 404; this is stricter than a 403 and is chosen so that member and non-member responses are identical. The refusal is audited as `download_refused` with no link.
- Success: a presigned GET is generated with `ExpiresIn = min(600, configured_max)` and returned in the response body with `expires_at`. No link is written to any table or log (FR-010, SC-009). Re-requesting a link is allowed, and each request re-authorizes.
- Every download attempt (success or refusal) writes a `VaultAuditEntry` containing actor, workspace, action, path template (`/api/workspaces/<slug>/vault/exports/<id>/download/`, not the presigned URL), and outcome (FR-012).

**Rationale**: Presigned links are bearer credentials. Generating them per request keeps the authorization check on the only path that can produce one. Using the same 404 for both refusal reasons is the simplest uniform response that meets the non-disclosure rule.

**Alternatives considered**: 403 for members, 404 for non-members: leaks that the job exists to any member; rejected. Storing the link on the job row (the PRD design): exposes the link to status readers; rejected by spec Assumptions.

---

## R-06 — Outbound destinations, SSRF guard and presigned uploads (FR-015 to FR-017, FR-021 to FR-025)

**Decision**:
- All destination URLs (HTTPS endpoint, S3-compatible endpoint, cloud bucket endpoint) and restore URLs go through one function, `plane/utils/vault/outbound.py::validate_destination_url(url, instance_allowlist)`. It requires `https` scheme (FR-024), resolves the host with `resolve_and_validate`, and rejects any private, loopback, link-local (including 169.254.169.254) or otherwise non-public address for IPv4 and IPv6 (FR-021, via the existing `is_blocked_ip`).
- The validator runs at save time (rejecting the save with a reason, FR-017) and again immediately before every run and every restore fetch.
- Connections are pinned: HTTPS endpoint POSTs and restore fetches use the existing `pinned_fetch` / `pinned_fetch_following_redirects` (`plane/utils/url_security.py`), which connect to the validated IP literal, keep the hostname for SNI and `Host`, and re-validate each redirect hop (FR-022, FR-023).
- S3-compatible and cloud-bucket destinations are uploaded with boto3 **presigned PUT** URLs generated locally (signing performs no network I/O), and the PUT itself is sent through `pinned_fetch`. This prevents boto3 from re-resolving DNS to a different address. Single-object uploads are used; the destination archive size is capped at 5 GiB (the S3 single-PUT limit). Larger archives are a documented limitation (Open Risk R-12-a).
- Operator allowlist (FR-025): private hosts are accepted only when listed in the instance-level setting `VAULT_PRIVATE_DESTINATION_ALLOWLIST` (environment or instance configuration, operator-only, not writable through any tenant API). The allowlist is passed as `allowed_hosts` to `pinned_fetch`, which already implements "operator-trusted host skips the private-address block but is still pinned". Cloud tenants cannot influence this setting.
- Credentials: stored with the workspace DEK via `crypto.py` (encrypted at rest, FR-016); responses return only `credential_hint` (last 4 characters of the access-key id). Credentials are replaced, never returned.

**Rationale**: Reusing the existing pinned fetcher means the DNS-rebinding and redirect rules the repository already enforces for webhooks and link previews apply here unchanged.

**Alternatives considered**:
- Plain `requests` or boto3 with a hostname: vulnerable to DNS rebinding (the existing `url_security` module documents this for the same reason); rejected.
- Patching botocore's connection pool to pin IPs: brittle across botocore versions; rejected.

---

## R-07 — Scheduling, retries, retention (FR-014, FR-018 to FR-020, FR-044)

**Decision**:
- A beat entry `plane.bgtasks.vault_backup_task.dispatch_due_backup_runs` runs every 5 minutes. It selects enabled schedules whose `next_run_at <= now` and creates a `VaultBackupRun` (`trigger='scheduled'`) per schedule, using `select_for_update(skip_locked=True)` so overlapping beat ticks cannot double-run a schedule. It then computes the next `next_run_at` from the cron-like recurrence (UTC).
- Each run is a Celery task with `autoretry_for=(TransientStorageError,)`, `max_retries=2` and exponential backoff (default three attempts in total, FR-018). After the last failure: an admin notification is created through the existing notification path, and the run is `failed` with a reason in backup history.
- Retention: beat `plane.bgtasks.vault_retention_task.sweep_expired_backups` runs daily at 04:00 UTC. For each archive with `retention_expires_at <= now`, it deletes the platform object (and the destination object when the platform controls it) and records a `VaultAuditEntry(action='backup_expired')`. Deletion is idempotent: S3 `DeleteObject` on a missing key succeeds.
- On-demand delete (FR-020) uses the same deletion routine, synchronously for the object and then in the database.
- Default retention 30 days; the admin may choose within an operator-configured `VAULT_RETENTION_DAYS_MIN`/`MAX` range (spec Other defaults).
- Feature flag: when `VAULT_ENABLED` is off, both beat entries return immediately (FR-044). Beat entries are still registered so enabling the flag needs no restart of beat.

**Rationale**: Matches existing Plane patterns (crontab entries in `celery.py`, `select_for_update` in bgtasks) and keeps every timing rule in one place.

---

## R-08 — Import pipeline, all-or-nothing writes and the restore file path (FR-027, FR-037, FR-039, FR-041)

**Decision**: One pipeline, `plane/utils/vault/importer.py`, for clone, migrate and restore:
1. Authorize (R-10 and FR-034) before reading any archive content into the target.
2. For restore-from-URL only: check the 5-per-24h limit (FR-042) and fetch through `pinned_fetch_following_redirects` with a size cap (`read_capped_body`-style streaming into a spooled temp file limited to `VAULT_RESTORE_MAX_BYTES`, default equals `FILE_SIZE_LIMIT`) (FR-041).
3. Verify: parse the envelope header, check the manifest checksum (FR-008), then AEAD-verify and decrypt each chunk. Any failure rejects the archive before any directive or write (SC-006).
4. Validate the manifest: JSON Schema (R-09), directive validation against each operation's schema, helper validation (FR-029, FR-030), asset path normalization (FR-039). Any invalid directive rejects the whole import and names the directive (FR-027).
5. Write inside one `transaction.atomic()` on the target, with every created row and every copied asset key recorded in an in-job compensation log. Asset copies use the existing `copy_s3_object` pattern into the target workspace prefix. If any step fails, the transaction rolls back and the compensation log deletes copied objects (FR-037).
6. Produce the import report (FR-040) as a JSON `report` field on the `VaultImportJob` row.

**Restore path storage**: the decrypted restore body stays in a spooled temp file (memory up to 16 MiB, then disk under a per-job temp directory) and is deleted in a `finally` block. Only the restore path uses the local-disk fallback, because the URL fetch must complete before verification.

**Rationale**: A single pipeline means clone, migrate and restore share one set of validation rules, which the spec requires ("the same outcome as a file-based import", US5 scenario 1). Verifying everything before the first write is what gives FR-027 and SC-006 their guarantee.

**Alternatives considered**: separate code paths per mode: duplicate validation and drift risk; rejected. Streaming writes with a best-effort undo log: harder to make all-or-nothing than one database transaction; rejected for the database part.

**Open risk**: a single database transaction over a large clone holds locks on new rows only (clone creates new identifiers, so no conflicts), but migrate into a target writes preserved ids; migrate is refused on any existing records of the entity types (FR-036), so no conflicting row lock is expected. Quickstart includes a 100,000-issue timing check.

---

## R-09 — Manifest schema and directive validation (FR-026 to FR-030)

**Decision**:
- The manifest is validated with `jsonschema` 4.26.0 (Draft 2020-12 validator), a JSON Schema in `apps/api/plane/utils/vault/schemas/manifest.v1.json`. `jsonschema` is already present in `uv.lock` (transitive); it is declared directly in `pyproject.toml` with `uv add jsonschema==4.26.0`. No other dependency is added.
- Directives are a closed set: `remap_enum`, `rename_field`, `set_order`, `template`, `lookup`, `call`. Each has a parameter schema. Unknown operation names reject the archive before any write (spec clone acceptance 3).
- `set_order` expressions are parsed by a small grammar that accepts only `+ - * //`, parentheses, the record position `pos`, and numeric literals. No `eval`, no attribute access (FR-028).
- `lookup` paths are dotted field paths over the record's own related fields in the same archive; each segment must be a known field of the related entity, and the path is checked against the workspace (FR-028).
- Custom helpers are defined only with the same declarative operations, have a `depth ≤ 3` limit, may not call themselves or each other in a cycle (checked by DFS over the call graph), may not use built-in names (`slugify`, `now`, `uuid`), and have per-helper time and output-size limits enforced by the evaluator (FR-029, FR-030). Helpers have no network or filesystem operations because none exist in the operation set.
- A `template` directive uses `string.Template`-style `$name` substitution with a fixed set of variables; no format-string attribute access.

**Rationale**: A closed operation set with a schema per operation keeps the archive a data format rather than code, which is the spec's central safety property (FR-026).

**Alternatives considered**: a general expression engine (Jinja, Python `eval` or `simpleeval`): explicitly forbidden by FR-026 and the spec's "no evaluated expression"; rejected.

---

## R-10 — Grants dependency (FR-031, FR-033, FR-034)

**Decision**: `plane/utils/vault/grants.py` defines an interface `GrantService` with `can_import_into(actor, target)`, `grants_of(member)`, `cap(requested, actor_grants)`, and `create_custom_role(...)`. Version 1 implements it over `WorkspaceMember.role` (ADMIN/MEMBER/GUEST) because that is the only grant model in the repository. Custom roles (FR-033) and custom grants cannot be stored today.

**Status**: **Blocked for custom roles.** The sibling Grants model PRD (spec Assumptions, "Dependency") is not in this repository. Until it lands, archives containing custom roles or custom grants are imported with those items listed as `skipped: grants_model_unavailable` in the report, and the import is otherwise complete. This is a deliberate, reported degradation, not a silent drop, and it is the one place the plan does not meet FR-033 in full. The implementation tasks must not claim FR-033 done until the Grants model exists.

**Rationale**: Inventing a local custom-role model would duplicate and conflict with the sibling PRD. A narrow adapter keeps FR-031 (grant cap) and FR-034 (authorization against target) implementable now.

**Owner confirm**: Grants PRD owner.

---

## R-11 — `export.completed` webhook (FR-013)

**Decision**: Reuse the `Webhook` model (all workspace webhooks where `is_active=True`), the `X-Plane-Signature` HMAC-SHA256 scheme, and the delivery helper pattern in `plane/bgtasks/webhook_task.py`. The payload is a Vault-specific object, not the model-serializer payload:

```json
{
  "event": "export.completed",
  "webhook_id": "<webhook id>",
  "workspace_id": "<uuid>",
  "data": {
    "job_id": "<uuid>",
    "workspace_id": "<uuid>",
    "completed_at": "<ISO-8601>",
    "size_bytes": 123,
    "checksum_sha256": "<hex>"
  }
}
```

It never includes `key`, bucket names, presigned URLs or any storage location (FR-013; spec Assumptions "Webhook payload excludes the storage object key"). Delivery goes through `pinned_fetch` so the destination webhook URL is pinned, reusing the existing webhook SSRF protections. Retries use the existing webhook retry behaviour.

**Rationale**: Receivers already verify `X-Plane-Signature`; no new signing scheme is needed. The existing `webhook_send_task` builds payloads from models and is not suitable for a non-model event.

---

## R-12 — Feature flag, audit trail and operational limits (FR-044, FR-045)

**Decision**:
- Feature flag: `VAULT_ENABLED` resolved via `get_configuration_value` with an environment default of `0`, the same shape as `IS_GITHUB_ENABLED` (`plane/authentication/provider/oauth/github.py`). Every Vault view class checks the flag in `initial()` and returns 404 when off; beat tasks return immediately when off.
- Audit trail: a new `VaultAuditEntry` table (`actor_id`, `workspace_id`, `action`, `outcome`, `path`, `details` JSON with redaction, `created_at`). `audit.py` rejects any `details` key matching credential-like names (`token`, `secret`, `signature`, `key`, `url` with a query string) and any value that is an `https://` URL with a query, which keeps SC-009 enforceable by construction. The existing `APIActivityLog` is not reused because it records API requests, not Vault actions, and is cleaned up nightly.
- Limits (defaults, all overridable by operator config): export chunk 8 MiB; restore max bytes = `FILE_SIZE_LIMIT`; restore rate 5 per 24 h per workspace (FR-042, counted from `VaultImportJob` rows with `mode='restore_url'`); retention bounds 1–365 days, default 30.

**Rationale**: Making redaction a write-path guard rather than a convention is the only way SC-009 holds for the lifetime of the feature.

---

## Open Risks and follow-ups

- **R-12-a — destination size limit**: single-PUT uploads cap a destination archive at 5 GiB. A 100,000-issue workspace with attachments may exceed this. Mitigation in the plan: record `size_bytes` per run and fail the run with a clear reason above the cap; multipart presigned upload is a follow-up.
- **R-02 — long read transaction**: monitor replication lag and vacuum on the primary during exports (quickstart step 6).
- **Recovery-key governance** (spec Assumptions): the single KEK pair is a platform trust anchor; the plan implements the spec's audit requirement but does not finalize governance.
- **Cross-instance key delivery** (R-04): Redis is used as a short-lived buffer for the supplied key; reviewers should confirm this is acceptable versus an operator-only interactive prompt.
- **Grants dependency** (R-10): FR-033 is not complete until the Grants model exists.
- **Cloud bucket providers**: the repository depends only on boto3 for object storage. A non-S3 cloud provider (for example GCS or Azure Blob) would require a new SDK and is out of scope for this plan; the "cloud object storage bucket" destination is implemented through the S3 API.
- **Release dates**: the spec notes the PRD target dates are past; the release plan must be re-confirmed by the PRD owner (spec Other defaults). No date is used in this plan.
