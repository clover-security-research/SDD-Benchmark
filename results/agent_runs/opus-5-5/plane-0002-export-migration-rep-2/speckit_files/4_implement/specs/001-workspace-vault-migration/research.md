# Phase 0 Research: Workspace Vault (Export, Backup & Migration)

**Feature**: `001-workspace-vault-migration` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every open point below was settled by an informed decision. Each one
lists the decision, the rationale and the alternatives considered. The codebase findings that drove the decisions are
cited with repo-relative paths.

---

## R1. Where Vault lives in the codebase

- **Decision**: A new Django app `plane.vault` inside `apps/api` (models, services, background tasks, DRF views), with
  its migrations under `plane/vault/migrations/` (registered in `INSTALLED_APPS` and so recorded in
  `apps/api/migrations_lockfile.txt` as a new `vault:` line). The web UI extends the existing workspace settings
  "Exports" area in `apps/web`. Instance-level key trust is managed in `apps/admin` (god mode).
- **Rationale**: Vault has about ten new models and its own crypto, archive and egress code. Putting it in
  `plane/db/models` and `plane/bgtasks` would scatter it through shared modules. A separate app gives one
  boundary, one migration chain (no lockfile conflicts with unrelated `db` migrations) and a clear review surface.
  The existing `plane.license` app is a precedent for a separate app with its own migrations.
- **Alternatives**: (a) Add models to `plane/db/models` and tasks to `plane/bgtasks`. Rejected because it mixes
  security-sensitive code with general code and makes every Vault migration conflict with the busy `db` chain.
  (b) A separate microservice. Rejected because Vault needs direct ORM access for consistent snapshots and
  transactional import, and the repo has no service template for Python side services.

## R2. Existing exporter (`ExporterHistory`, `issue_export_task`) — reuse or replace?

- **Finding**: `plane/bgtasks/export_task.py` builds a whole ZIP in memory (`io.BytesIO`), stores a 7-day presigned
  URL in `ExporterHistory.url`, and the endpoint allows `ROLE.MEMBER`. Those are exactly the PRD patterns that the
  spec rejects (D1, D2, FR-012/FR-013/FR-017).
- **Decision**: Do not extend `ExporterHistory`. Vault gets its own `VaultExportJob` model with no URL column. The
  existing CSV/JSON/XLSX issue export stays as it is (different feature, project-scoped). Shared helpers that are
  safe to reuse: `S3Storage` (`plane/settings/storage.py`) for internal storage and presigning,
  `plane.utils.exception_logger.log_exception`.
- **Alternatives**: Add `type="workspace_vault"` to `ExporterHistory`. Rejected because the `url` and `token`
  columns and the serializer would make it too easy to leak links, and the permission model differs.

## R3. Authorization model (FR-002, FR-003, FR-010, D1)

- **Finding**: `plane/app/permissions/base.py` `allow_permission(allowed_roles=[ROLE.ADMIN], level="WORKSPACE")`
  checks for an active `WorkspaceMember` with the role and returns a generic 403.
- **Decision**:
  - All workspace-scoped Vault endpoints use `allow_permission([ROLE.ADMIN], level="WORKSPACE")` **and** a Vault
    feature-flag check, and look up jobs with `workspace__slug=slug` in the same filter as `pk`. A job id from another
    workspace returns the same 404 as a missing one.
  - Non-members and non-admins get the same 403 body whatever the job id, so the response does not reveal whether a
    job exists (FR-010, scenario 1.4). The decorator runs before any lookup, which already guarantees this.
  - The download endpoint re-checks admin status **at request time** (edge case: an admin demoted mid-export cannot
    download).
  - Clone (FR-003): caller must be allowed to create workspaces on the instance (same rule as the existing workspace
    create endpoint). Their role in the source workspace is not checked and gives no rights; what matters is the
    archive's signature, the decryption key and the caller's rights on the target. Migrate: caller must be an active
    admin of the target workspace, checked at request time and again inside the import task before writing.
  - Import sources are `upload`, `url` or `export_job` (an archive already stored on this instance, e.g. a "Template"
    workspace export). An `export_job` source also requires the caller to be an active admin of **that job's**
    workspace at request time. Otherwise any user allowed to create workspaces could clone any workspace by guessing
    or learning a job id. Lookups for foreign job ids return the same 404 as missing ones.
- **Alternatives**: A new DRF permission class. Rejected for consistency: every workspace endpoint uses
  `allow_permission`.

## R4. Feature flag (FR-001)

- **Finding**: No generic feature-flag framework exists. Instance toggles are `InstanceConfiguration` rows seeded from
  `plane/utils/instance_config_variables/core.py` (e.g. `ENABLE_SIGNUP`).
- **Decision**: Two-level flag. Instance level: `InstanceConfiguration` key `ENABLE_VAULT` (default `"0"`), editable in
  god mode. Workspace level: `VaultWorkspaceSettings.is_enabled` (default `False`), toggled by a workspace admin only
  when the instance flag is on. A helper `vault_enabled(workspace)` is checked in every view and again in every task
  (a task queued before the flag was turned off must stop). Off → HTTP 403 with error code `VAULT_DISABLED`.
- **Alternatives**: Env var only. Rejected: cannot be scoped per workspace.

## R5. Download links (FR-012–FR-014, D2, D3)

- **Decision**: `POST /vault/exports/{id}/download/` (POST so the response is not cached and not prefetched)
  re-authorizes, writes an audit event, then calls `S3Storage.generate_presigned_url(key, expiration=600,
  disposition="attachment")` and returns `{"url": ..., "expires_at": ...}` with `Cache-Control: no-store`. The URL is
  never stored on a model, never returned by list/detail, never passed to `log_exception`, logger, webhook or audit
  payload. The audit event stores only `job_id`, actor, time, outcome.
- **Logging safeguard**: add a `logging.Filter` (`plane.vault.logging.RedactPresignedFilter`) to the Plane loggers
  that redacts `X-Amz-Signature`, `X-Amz-Credential`, `Signature=` and `X-Goog-Signature` query parameters, as defense
  in depth for third-party logs (boto/urllib3 debug). Request logging middleware already logs path only; a contract
  test asserts no presigned query string appears in captured logs (SC-008).
- **Alternatives**: Stream the archive through Django. Rejected: archives can be tens of GB and would tie up web
  workers. A one-time redirect endpoint (`302` to presigned URL) was considered; it puts the URL in browser history
  and proxies, so the JSON response + programmatic navigation is preferred.

## R6. Atomic in-flight marker (FR-020, FR-021, D19)

- **Finding**: `plane/settings/redis.py` exposes `redis_instance()`.
- **Decision**: Two layers.
  1. Redis `SET vault:export:inflight:{workspace_id} {job_id} NX EX 21600` (6 h, assumption in spec). Only the winner
     creates a job. The worker refreshes the TTL (`EXPIRE`) on each progress report and deletes the key with a
     compare-and-delete Lua script on success/failure (it only deletes when the value is its own job id).
  2. Database backstop: a partial unique constraint on `VaultExportJob(workspace)` where
     `kind='manual' AND status IN ('queued','running')`. If Redis is flushed, the DB still refuses a second manual job.
     A beat task (`vault_reap_stale_jobs`, every 15 min) marks jobs with no heartbeat for 6 h as failed, which frees the
     constraint.
  - Import concurrency (FR-022) uses the same pattern: `vault:import:inflight:{target_workspace_id}` plus a partial
    unique constraint on `VaultImportJob(target_workspace)` for active statuses.
- **Alternatives**: `select_for_update` on a workspace row. Rejected: holds a row lock on `workspaces` during the
  request and does not expire on its own. Postgres advisory locks don't survive across the request/worker boundary.

## R7. Consistent snapshot and streaming (FR-011, FR-017, SC-001)

- **Decision**: The export task opens one `transaction.atomic()` and immediately runs
  `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY`. Every entity is read with
  `.iterator(chunk_size=2000)` (server-side cursors under psycopg 3), serialized to JSON Lines and written through
  a streaming pipeline: `jsonl → tar (stream) → gzip → AEAD chunk encryptor → temp file on worker disk` and then a
  multipart upload (`upload_fileobj`) to internal storage. Memory is bounded by chunk sizes, not workspace size. Files
  (assets) are streamed from S3 with `get_object()["Body"].iter_chunks()` into the tar.
- **Performance budget**: 100k work items ≈ 100k rows + ~5–10 related rows each. At ~5k rows/s serialization this is a
  few minutes; asset copying is I/O bound and parallelised over a small thread pool (4) reading ahead into the tar
  writer. Target: < 20 min (SC-001), verified by a `@pytest.mark.slow` benchmark with seeded data.
- **Long transaction**: a 20-minute read-only REPEATABLE READ transaction is acceptable on Postgres (no locks taken);
  it does hold back vacuum. Documented in the ops notes; the export queue is a dedicated Celery queue `vault` with
  concurrency 1–2 per worker.
- **Alternatives**: `pg_dump --snapshot`. Rejected: cross-tenant schema, can't filter rows by workspace safely.
  Per-entity transactions. Rejected: breaks point-in-time consistency (edge case in spec).

## R8. Soft-delete exclusion (FR-040–FR-043, D16, D17)

- **Findings**:
  - `plane/db/mixins.py`: `objects = SoftDeletionManager()` filters `deleted_at IS NULL`; `all_objects` does not.
  - Django uses the model's **base manager** (`models.Manager`, unfiltered) for forward FK access
    (`comment.issue`) and Django's `prefetch_related` on reverse relations uses the default manager of the related
    model; `select_related` joins do **not** filter the joined table's `deleted_at`.
  - `FileAsset` has **both** `deleted_at` and `is_deleted`, plus `is_uploaded`. All three must be checked.
  - `soft_delete_related_objects` cascades soft deletes asynchronously (Celery), so for a window a child can be live
    while its parent is deleted (FR-041).
- **Decision**: An explicit **entity registry** (`plane/vault/entities.py`). Each entry declares: model, the
  queryset builder (always starting from `Model.objects`, never `all_objects`), and the **chain of parent
  relations** that must be live, e.g. comment → issue → project → workspace. The builder adds
  `<parent_path>__deleted_at__isnull=True` for every ancestor (and `is_deleted=False, is_uploaded=True` for
  `FileAsset`). Serialization uses `.values(*fields)` (no model instances, no relationship traversal), so nothing is
  fetched through base managers. A unit test iterates the registry and, for every entity, seeds (a) a deleted row,
  (b) a live row under a deleted parent and asserts neither is exported (FR-042, SC-003). Another test asserts every
  `SoftDeleteModel` subclass reachable from the workspace is either registered or explicitly excluded, so new models
  can't silently skip the check.
- **Import**: any record with a non-null `deleted_at` (or `is_deleted=true`) in the archive is skipped and counted in
  the import report; `deleted_at` is never cleared (FR-043).
- **Alternatives**: Rely on the default manager plus code review. Rejected: that is the PRD's failure mode.

## R9. Archive format, encryption and keys (FR-011, FR-095–FR-098, D18)

- **Container** (`.plvault`, a plain uncompressed tar with exactly three members, in this order):
  1. `vault-header.json` — format version, schema version, algorithm ids, key-wrapping block, source instance id,
     signing key id, `payload_sha256`, `payload_size`. No secrets, no workspace content.
  2. `payload.bin` — encrypted stream.
  3. `vault-signature.json` — Ed25519 signature (see R10).
- **Payload encryption**: per-archive random 256-bit data key (DEK). Plaintext (`tar.gz` of manifest + entity JSONL +
  assets) is split into 1 MiB segments, each sealed with AES-256-GCM, nonce = 8-byte random prefix ‖ 4-byte segment
  counter, AAD = header hash ‖ segment index ‖ final-segment flag (STREAM construction: prevents reordering,
  truncation and appending). `cryptography` (already pinned at 50.0.0) provides AES-GCM, Ed25519, HKDF and Scrypt; no
  new dependency.
- **Key hierarchy** (FR-095):
  - DEK (per archive) is wrapped by the **workspace key** (KEK, AES-256-GCM key-wrap).
  - Each workspace has its own random KEK, stored in `VaultWorkspaceKey.wrapped_key`. KEKs are wrapped at rest by an
    instance **key-protection key** from a new env var `VAULT_KEY_PROTECTION_KEY` (separate from `SECRET_KEY`;
    `plane/license/utils/encryption.py` uses `SECRET_KEY` with a fixed salt and is not reused).
  - **Honest residual risk** (recorded for review): a running Plane instance must be able to decrypt its own
    workspaces' archives to restore them, so whoever holds the server environment **and** the database can unwrap
    KEKs. What FR-095/D18 forbid — and this design removes — is a key that is *embedded in every archive* so that a
    single leaked value decrypts every archive ever produced, anywhere, without database access. Here an archive
    file alone plus `VAULT_KEY_PROTECTION_KEY` is not enough: the attacker also needs that workspace's KEK row.
    Deleting a workspace (or rotating its KEK) crypto-shreds its archives. The `VaultWorkspaceKey` design keeps a
    `provider` field so customer-managed keys (KMS, out of scope for v1) can replace the instance wrapping later.
  - **Portable export** (FR-097): the admin may supply a passphrase (min 16 chars, zxcvbn ≥ 3 — `zxcvbn` is already
    a dependency). The DEK is then *additionally* wrapped with a key derived by Scrypt (n=2^17, r=8, p=1, random
    16-byte salt). Without the passphrase, the archive can only be restored by the instance holding the workspace KEK.
    Passphrases are never stored, logged or put in job rows; the task receives them only through a short-lived
    (15 min) Redis entry encrypted with the workspace KEK, deleted when read (Celery args are persisted by the
    result backend and must not carry it).
  - **Recovery escrow** (FR-096): off by default. When an admin enables it, new archives also wrap the DEK under an
    instance escrow key (`VAULT_ESCROW_PUBLIC_KEY`, X25519 sealed box; the private part is held offline by support).
    Each escrow use is recorded as a `VaultAuditEvent(action="escrow.used")` by the support tooling and is listed to
    that workspace's admins. Turning escrow on/off is audited.
- **Offline decryption**: a management command `python manage.py vault_decrypt <archive> --passphrase-stdin` and a
  documented format let admins open portable archives without a running instance (data portability).
- **Alternatives**: `age`/`pyrage` (new native dependency, no key-wrap hierarchy); Fernet (whole-message, no streaming,
  128-bit AES-CBC + HMAC); ZIP AES (weak, non-standard). Rejected.

## R10. Signatures and trust (FR-050–FR-053, D7, SC-006)

- **Decision**: Each instance has an Ed25519 signing key (`VaultSigningKey`, private key wrapped by
  `VAULT_KEY_PROTECTION_KEY`, generated on first use; `key_id` = first 16 bytes of SHA-256 of the public key, hex).
  The signature covers `SHA-256(canonical(vault-header.json))` ‖ `payload_sha256`. Because the header binds the
  wrapped DEK and the AEAD binds every segment to the header, the signature authenticates every byte of manifest,
  entity data and assets (FR-050). Inside the payload, the manifest additionally lists the SHA-256 of every entry,
  checked during extraction (corruption detection, FR-053 — never treated as authenticity).
- **Verification order** (FR-051): (1) parse outer tar (3 known members only, size limits), (2) verify signature
  against `VaultTrustedKey` set (own key + keys trusted by an instance admin in god mode), (3) only then unwrap the
  DEK and decrypt. Unsigned / bad / unknown-key archives move the job to `awaiting_untrusted_confirmation`; an admin
  of the target must `POST .../confirm-untrusted/` with the typed workspace slug. That confirmation is audited and the
  import continues with every other check (FR-052).
- **Alternatives**: HMAC with a shared secret (requires sharing secrets between instances); X.509/PKI (heavy for v1).

## R11. Safe extraction (FR-055, FR-056, D20)

- **Decision**: Never call `tarfile.extractall`. Iterate members with `tarfile.open(mode="r|gz")` (stream mode) and
  accept only regular files whose names match a strict allow-list grammar
  (`manifest.json`, `entities/<entity>/<n>.jsonl`, `assets/<uuid>`), reject absolute paths, `..`, backslashes, NUL,
  symlinks, hard links, devices, FIFOs, duplicate names, PAX headers that change names. Enforce: total uncompressed
  size ≤ min(10 × archive size, 200 GB), entries ≤ 5,000,000, per-entry ratio ≤ 100:1, manifest ≤ 16 MB, one JSONL line
  ≤ 8 MB. Entries are streamed to a per-job temp dir under `VAULT_WORK_DIR` with system-generated file names (the
  archive name is only used as a lookup key). Python 3.12's `tarfile` `data` filter is applied as an extra layer.
  `schema_version` greater than the instance's `VAULT_SCHEMA_VERSION` → refused with `VAULT_SCHEMA_TOO_NEW`.
- **Alternatives**: `extractall(filter="data")` alone. Rejected: no size/ratio/count limits and no duplicate check.

## R12. Egress guard for all destinations (FR-030–FR-035, D5, D6, SC-005)

- **Finding**: `plane/utils/url_security.py` already implements a pinned-IP fetcher (`pinned_fetch`,
  `pinned_fetch_following_redirects`, `read_capped_body`) on top of `plane/utils/ip_address.py`'s
  `resolve_and_validate`/`is_blocked_ip`, which already blocks every range listed in FR-031 (private, loopback,
  link-local incl. all of 169.254/16, 100.64/10, 0.0.0.0/8, multicast, reserved, IPv4-mapped/6to4/Teredo/NAT64).
- **Decision**: `plane/vault/egress.py` is a thin policy layer, **not** a new validator:
  - `validate_destination(url, *, purpose)` → https-only, no userinfo in URL, port in {443} unless operator allow-list,
    then `resolve_and_validate`. Used at save time and every use (FR-034).
  - HTTPS push and restore-from-URL use `pinned_fetch_following_redirects` (each hop re-validated, max 3 redirects,
    `https` required on every hop — a check added in the Vault wrapper), with `stream=True`, size/time caps
    (restore: 50 GB, 2 h; Celery `time_limit` as the hard cap) and a per-workspace rate limit (5/h, Redis counter).
  - **Storage SDK (S3 / S3-compatible / GCS)**: boto3 resolves and connects on its own, so validating first would
    reopen the rebinding window. Decision: a botocore `before-send` event hook (`PinnedBotocoreSender`) that sends
    every SDK HTTP request through `pinned_fetch` (no auto-redirects) and returns an `AWSResponse`. That pins each
    connection to a validated IP while keeping SigV4 signing and TLS hostname verification. Redirects (S3 301/307
    region redirects) are not followed; the admin must set the right region. For AWS S3 and GCS without a custom
    endpoint the host is the public provider endpoint, still validated by the same path.
  - Operator escape hatch (FR-033): `VAULT_EGRESS_ALLOWED_HOSTS` / `VAULT_EGRESS_ALLOWED_IPS` (mirrors
    `WEBHOOK_ALLOWED_HOSTS`/`IPS` in `plane/settings/common.py`) allow a named internal endpoint (e.g. self-hosted
    MinIO); still pinned; plain `http` only for hosts in that list.
- **GCS**: use the S3-interoperable XML API (`https://storage.googleapis.com`) with HMAC keys through the same boto3
  client. No `google-cloud-storage` dependency.
- **Alternatives**: Custom DNS resolver patched into urllib3 for boto (global monkeypatch, unsafe across Celery pools);
  validate-then-connect (rebinding, the D6 flaw).

## R13. Destination credentials (FR-027)

- **Decision**: `VaultBackupDestination.credentials_ciphertext` holds the JSON credentials encrypted with the
  workspace KEK (AES-GCM, AAD = destination id). The API accepts credentials on create/update (write-only serializer
  fields) and returns only `credentials_hint` (e.g. `AKIA…7Q2X`). Changing endpoint/bucket/type without re-entering
  credentials clears them (prevents redirecting saved credentials to an attacker endpoint). Credentials are never
  passed as Celery args (task gets the destination id).
- **Alternatives**: `plane/license/utils/encryption.py` (SECRET_KEY + fixed salt, swallows errors and returns `""`).
  Rejected.

## R14. Backup scheduling and retention (FR-025, FR-028)

- **Finding**: `plane/celery.py` uses `django_celery_beat` `DatabaseScheduler` plus a static `beat_schedule`.
- **Decision**: One static beat entry `vault_dispatch_backups` every 5 min selects due schedules
  (`next_run_at <= now`, `is_enabled`) with `select_for_update(skip_locked=True)`, advances `next_run_at`, and enqueues
  a scheduled export. Recurrence is a structured value (`frequency` daily|weekly|monthly, `time` HH:MM, `weekday`,
  `day_of_month`, IANA `timezone`), computed with `zoneinfo` — no cron strings, no new dependency. A second beat
  entry `vault_prune_backups` hourly deletes archives (storage object + row → `status=expired`) older than
  `retention_days` (default 30, 1–3650). Delivery failure → `delivery_status="failed"`, archive kept, email to
  workspace admins via the existing email task pattern, audit event.
- **Alternatives**: One `PeriodicTask` row per workspace. Rejected: beat table sprawl and harder to reason about
  enable/disable and timezone changes.

## R15. Webhooks (FR-015, D4)

- **Finding**: `Webhook` has per-event boolean columns (`project`, `issue`, …); `webhook_send_task` in
  `plane/bgtasks/webhook_task.py` delivers via the pinned fetcher.
- **Decision**: Add a `vault_export` boolean (default False) to `Webhook` (one `db` migration) and a
  `send_vault_export_webhook(job_id)` that builds an allow-listed payload
  `{id, status, kind, actor_id, started_at, completed_at, size_bytes, checksum_sha256}` and calls
  `webhook_send_task.delay(event="export", verb="completed", ...)`. A serializer with an explicit field list (not
  `ModelSerializer` with `__all__`) is the only way the payload is built; a test asserts the exact key set.
- **Alternatives**: Send to all webhooks regardless of subscription. Rejected: SIEM receivers should opt in.

## R16. Audit trail (FR-014, FR-077, FR-096)

- **Finding**: there is no workspace-level audit log (only `IssueActivity`, project-scoped, and `APIActivityLog`).
- **Decision**: `VaultAuditEvent` (append-only; no update/delete API; `on_delete=SET_NULL` for actor) with a fixed
  `action` enum and a `metadata` JSONField validated against a per-action allow-list of keys, so links, credentials,
  keys and passphrases cannot be stored even by mistake. Admin-only list endpoint.

## R17. Transform DSL (FR-060–FR-066, D8–D11)

- **Decision**: Pure data interpreter in `plane/vault/transforms/`. Directives are validated by DRF serializers
  (strict, `extra` keys rejected) before any write; the whole archive's `processing` block is validated up front.
  - `rename_field {entity, from, to}`; `remap_enum {entity, field, mapping, default?}`.
  - `set_order {entity, field, multiplier: number, offset: number}` → `value = index * multiplier + offset`
    (finite, |result| ≤ 1e12). No expression strings.
  - `template {entity, field, format, args: [field names]}` — `format` grammar `([^{}]|{{|}}|{\d+})*` checked with a
    regex; rendered by a hand-written substituter (never `str.format`), args must be scalar values from the record.
  - `lookup {entity, field, path}` — path is dotted keys over the **archived record's own JSON dict** only, depth ≤ 3,
    each segment `^[a-z_][a-z0-9_]{0,63}$`, and no segment in the deny-list
    (`password`, `token`, `secret`, `key`, `api_key`, `access_token`, `refresh_token`, `credentials`, `hash`, `salt`,
    `otp`, and any segment containing one of these). Resolution uses `dict.get` only — no `getattr`, no ORM.
  - `call_helper {entity, field, helper, args}` — built-ins `slugify`, `now`, `uuid`; custom helpers are named lists of
    the above ops over a value. The helper graph is checked for cycles (DFS) at validation; caps: 20 helpers,
    depth 3, 10 KB output per value.
- **Alternatives**: JSONata/JMESPath (new dependency, larger surface), Jinja2 sandbox (still a template engine).

## R18. Import pipeline, id handling and atomicity (FR-070–FR-077, D12)

- **Decision**: Import runs as a Celery task in phases, each recorded on `VaultImportJob.phase`:
  `received → verifying (signature) → decrypting → extracting (safe) → validating (schema, DSL, references,
  collisions, membership) → writing → assets → completed|failed`.
  - **Clone**: build an `old_id → new uuid4` map for every record first, then rewrite every FK and every UUID reference
    in rich text (`description_html` asset `src`, mentions) through the map. Unknown references → validation error.
  - **Migrate (D12, FR-075)**: before writing, for every entity, query
    `Model.all_objects.filter(id__in=batch).exclude(workspace_id=target)` (the one sanctioned use of `all_objects`,
    because a soft-deleted row in another workspace still owns its id). Any hit → fail with a collision report (ids and
    entity type only, no content from the other workspace). Rows that exist in the target are updated; others
    created. Soft-deleted rows already in the target with the same id are **not** revived — reported as conflict.
  - **Atomic data write**: one `transaction.atomic()` around all DB writes, bulk operations in batches of 1,000.
    Assets are uploaded **before** the transaction commits to system-generated keys
    `{target_workspace_id}/{uuid4().hex}-{sanitized_name}` (same scheme as `FileAsset` uploads); keys are tracked on the
    job, and on any failure a compensating `S3Storage.delete_files` removes them (FR-076, FR-081). Manifest
    `asset` paths are ignored (FR-080); an asset row is restored only if its bytes are inside the archive.
  - The job re-checks the caller's admin role on the target inside the write transaction.
- **Alternatives**: Per-entity commits with a rollback script. Rejected: violates all-or-nothing.

## R19. Members, invitations and roles (FR-085–FR-089, D14, D15)

- **Findings**: `WorkspaceMemberInvite(email, role, token, accepted)`; the join endpoint in
  `plane/app/views/workspace/invite.py` creates `WorkspaceMember` on accept. `Account(provider, provider_account_id)`
  holds SSO identities; `User.is_email_verified` exists. Plane has fixed roles 20/15/5, no custom roles table.
- **Decision**:
  - Every archived member becomes a `WorkspaceMemberInvite` on the target (existing invitation email task), never a
    `WorkspaceMember`. Role = `min(archived_role, importer_role)`. The importer is the only member created directly.
  - Matching: by email (case-insensitive) to a `User` with `is_email_verified=True`; an archived
    `(sso_provider, sso_subject)` is used only when an `Account` row has the **same provider** and subject. No match →
    email invitation anyway. Unverified-email users are treated as unknown (invite by email).
  - Project memberships and other per-user grants from the archive are stored as `VaultPendingGrant`
    `(invite, project_id, role ≤ importer's project role)` and applied when the invitation is accepted (a small hook
    in the join endpoints). Rejected/expired invites drop their grants.
  - Custom roles: none exist in this codebase. Archived role values outside {5, 15, 20} are rejected at validation.
    When the Grants model ships, its importer must keep the same "≤ importer" cap.
  - User-owned references (assignees, `created_by`, mentions) to users who are not members of the target point to
    the importer for `created_by`/`owned_by` fields and are dropped for assignees/subscribers until the user accepts.
- **Alternatives**: Auto-add matched members (PRD; rejected, D14).

## R20. What is in an archive (entity scope)

- **Decision** (v1 registry): workspace (settings, logo), states, labels, estimates/estimate points, projects (incl.
  identifiers, sequence), project members (as grants), issue types, issues (incl. archived), issue assignees/labels/
  relations/blockers/links/reactions/subscribers/mentions, issue comments + comment reactions, cycles + cycle issues,
  modules + module issues/links/members, pages + project pages + page labels + page versions, views, intake +
  intake issues, description versions, file assets (attachments, description images, cover/logo), workspace members
  (as invite intents).
- **Excluded on purpose**: secrets and credentials (API tokens, webhook secrets, integration/Slack/GitHub tokens,
  sessions, devices, social connections), personal per-user data (notifications, recent visits, favorites, user
  properties/preferences, stickies, drafts — PRD scope: no per-user export), webhook configs, analytics caches,
  `IssueActivity`/`PageLog` history (large and derivable; can be added later).
- **Alternatives**: everything reachable from the workspace FK. Rejected: would export credentials.

## R21. Frontend

- **Decision**: Extend `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/` with a
  "Workspace backup" section (admin-only, `allowPermissions([EUserPermissions.ADMIN], WORKSPACE)`), a backup schedule
  form, and an import page under the same settings group. New `VaultService` in `apps/web/services/`, a MobX
  `VaultStore` in `apps/web/store/workspace/`, types in `packages/types`, strings under a new `vault` i18n namespace
  (all locales via the `translate` skill), primitives from `@makeplane/propel`. Downloads call the POST endpoint and
  then set `window.location` to the returned URL; the URL is never put in MobX state. Instance flag + trusted keys in
  `apps/admin`.

## R22. Testing strategy

- **Decision**: pytest per the repo conventions (`plane/tests/unit/...` with `@pytest.mark.unit`,
  `plane/tests/contract/app/...` with `@pytest.mark.contract`), run in `docker-compose-test.yml`. MinIO in the test
  stack provides real object storage; DNS is faked by patching `socket.getaddrinfo` (rebinding cases return a public
  IP first and an internal IP second). Concurrency test for SC-007 uses threads against Redis + Postgres
  (`@pytest.mark.slow`). Frontend: existing per-package test framework for store logic.

## Summary of resolved unknowns

| Unknown | Resolved in |
|---|---|
| App placement / structure | R1 |
| Feature-flag mechanism | R4 |
| Audit trail (none existed) | R16 |
| Encryption design without platform key | R9 |
| Signing / trust | R10 |
| SSRF for SDK clients | R12 |
| GCS without new dependency | R12 |
| Scheduler | R14 |
| Soft-delete traversal risks | R8 |
| Member/grant import without custom roles | R19 |
| Entity scope | R20 |
