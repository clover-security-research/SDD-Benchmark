# Phase 0 Research: Workspace Vault (Export, Backup & Migration)

**Feature**: `001-workspace-vault-export` | **Date**: 2026-11-22 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every open point below was decided here from the spec, the PRD intent it records, and what the repository already contains. Each entry gives the decision, why, and what else was considered. Entries marked **(gap)** are places where the spec assumes a facility that this repository does not have yet.

## Repository survey (what already exists)

| Need from spec | What the repo has | File(s) |
|---|---|---|
| Egress guard (FR-030–FR-033) | `pinned_fetch` / `pinned_fetch_following_redirects`: resolve once, validate, connect to the IP literal, SNI/cert on real host, no ambient proxies, manual redirect re-validation, `allowed_hosts` / `allowed_ips` operator allow-lists; `read_capped_body` | `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py` (blocks private, loopback, reserved, link-local, multicast, unspecified, CGNAT, IPv4-mapped/NAT64/6to4/Teredo embeddings) |
| Background jobs | Celery 5.5 `@shared_task`, beat via `django_celery_beat.schedulers.DatabaseScheduler`, static `beat_schedule`, `CELERY_IMPORTS` | `apps/api/plane/celery.py`, `apps/api/plane/settings/common.py` |
| Object storage | `S3Storage` (boto3, MinIO/S3): `generate_presigned_url` (forces `attachment` unless safe MIME), `generate_presigned_post`, `upload_file`, `copy_object`, `delete_files` | `apps/api/plane/settings/storage.py` |
| Existing export | `ExporterHistory` + `issue_export_task` (CSV/XLSX/JSON of issues; stores a 7-day presigned `url` on the row — exactly the pattern the spec forbids) | `apps/api/plane/db/models/exporter.py`, `apps/api/plane/bgtasks/export_task.py` |
| Soft delete | `SoftDeleteModel` with `objects` (excludes `deleted_at`) and `all_objects`; cascade via `soft_delete_related_objects` | `apps/api/plane/db/mixins.py` |
| Roles | Integer roles Admin=20, Member=15, Guest=5 on `WorkspaceMember` / `ProjectMember`; `allow_permission` decorator; `WorkspaceOwnerPermission` | `apps/api/plane/app/permissions/`, `apps/api/plane/utils/permissions/` |
| Invitations | `WorkspaceMemberInvite(email, role, token, accepted)`, `ProjectMemberInvite` | `apps/api/plane/db/models/workspace.py`, `project.py` |
| Webhooks | `Webhook` with per-event boolean opt-ins (`project`, `issue`, …), `webhook_send_task` (already uses the pinned client) | `apps/api/plane/db/models/webhook.py`, `apps/api/plane/bgtasks/webhook_task.py` |
| Instance settings | `InstanceConfiguration(key, value, is_encrypted)` + `get_configuration_value` | `apps/api/plane/license/models/instance.py`, `apps/api/plane/license/utils/instance_value.py` |
| Crypto | `cryptography==50.0.0` (AES-GCM, Ed25519, HKDF, Argon2id all available); Fernet helper keyed from `SECRET_KEY` | `apps/api/plane/license/utils/encryption.py` |
| Rate limiting | DRF `SimpleRateThrottle` subclasses with scopes in `DEFAULT_THROTTLE_RATES` | `apps/api/plane/throttles/asset.py` |
| Request logging | `RequestLoggerMiddleware` logs `get_full_path()`; `APITokenLogMiddleware` persists request **and response bodies** for API-key requests | `apps/api/plane/middleware/logger.py` |
| Frontend | Workspace settings route `settings/exports`, `apps/web/components/exporter/*`, routes in `apps/web/app/routes/core.ts`, MobX stores in `apps/web/store`, types in `packages/types`, i18n in `packages/i18n` | — |

Not present: a Grants/custom-role model, a feature-flag system, a workspace audit-log model, a key-management service, `croniter`, `jsonschema`, a GCS SDK.

---

## R1. Where the code lives

- **Decision**: Models in `apps/api/plane/db/models/vault.py` (one `db` migration, `0126_vault_*`). Domain logic in a new plain package `apps/api/plane/vault/` (not a Django app, so no extra migrations app). Celery tasks in `apps/api/plane/bgtasks/vault_*.py`, added to `CELERY_IMPORTS` where beat-scheduled. Session API views under `apps/api/plane/app/views/vault/` with URLs in `apps/api/plane/app/urls/vault.py`. Instance-admin endpoints under `apps/api/plane/license/api/views/vault.py`.
- **Rationale**: Every model in the repo lives in `plane.db`; `bgtasks` is where every task lives; `plane.app` serves the session-authenticated web API. A domain package keeps the crypto/archive/transform/egress code testable in isolation.
- **Alternatives**: a new `plane.vault` Django app with its own migrations (rejected: breaks the single-lockfile-entry convention for `db` and adds cross-app FKs); stuffing everything into `utils/exporters` (rejected: those are flat CSV/JSON formatters, a different concern).

## R2. Export permission and "Grants" dependency (gap)

- **Decision**: Add `VaultExportGrant(workspace, member, granted_by)` and a single policy function `plane.vault.policy.can_manage_exports(user, workspace) -> bool` = active workspace Admin (role 20) **or** active member with a live `VaultExportGrant`. All Vault views and tasks call only this function. When the sibling Grants model lands, the function body switches to it; callers don't change.
- **Rationale**: The spec requires "admin or explicit export permission" (FR-001, FR-010) and depends on a Grants model that does not exist here. A narrow grant table delivers the requirement now without inventing a general RBAC system. Grants can be given only by Admins, and only to active Members (not Guests).
- **Alternatives**: Admin-only until Grants ships (rejected: drops FR-001's explicit permission); reuse `role >= 15` (rejected: that is "plain membership", forbidden by FR-010).

## R3. Custom roles in archives (gap)

- **Decision**: The archive schema has a `roles` section with `workspace_roles` (the integer member roles) and `custom_roles` (list; always empty when exported from this codebase, validated and capped on import for forward compatibility), plus `export_grants`. On import, any role/permission is capped at the importer's own role in the target (FR-046/FR-047); Owner-equivalent is never granted; `VaultExportGrant` entries are **not** recreated automatically (they are listed in the report as "permissions reduced"), because a grant is itself a privilege above plain membership.
- **Rationale**: The repo has no custom-role model, so there is nothing else to export; defining the slot now keeps schema version 1 stable when Grants arrives.

## R4. Feature flag (gap)

- **Decision**: Instance configuration keys read via `get_configuration_value` (env fallback): `VAULT_ENABLED` (`"0"`/`"1"`, default `"0"`) and `VAULT_WORKSPACE_ALLOWLIST` (comma-separated workspace slugs; empty = all workspaces when enabled). One helper `plane.vault.flags.is_vault_enabled(workspace)`. Every Vault view returns **404** when disabled; every Vault task re-checks at start and exits as `paused`/no-op; the schedule dispatcher skips (does not delete) schedules. Web reads `GET …/vault/status/` to hide the settings page.
- **Rationale**: FR-082 plus the rollout (design partners → self-managed 1.11 → Cloud GA) need a per-workspace allow-list. Instance configuration is the repo's existing operator-controlled settings store, and the admin app already edits it.
- **Alternatives**: a generic feature-flag service/model (rejected: out of scope, nothing else uses it); env var only (rejected: can't target design partners without a redeploy).

## R5. Audit log (gap)

- **Decision**: New append-only `VaultAuditEvent(workspace, actor, action, target_type, target_id, outcome, ip, metadata, created_at)`. Written only through `plane.vault.audit.record(...)`, which passes `metadata` through `plane.vault.redaction.scrub()` (drops keys matching credential/URL/key names; replaces any URL query string with `[REDACTED]`; rejects values that look like storage keys under the Vault prefix). Admins (or export-grant holders) can list events via `GET …/vault/audit-events/`. The same events are emitted to the `plane.vault` Python logger as structured JSON with the same scrubber.
- **Rationale**: FR-013/FR-081 need a workspace audit trail and the repo has none. Scoping it to Vault avoids designing a platform audit system in this feature; the action vocabulary is a closed enum so a later platform audit log can ingest it.
- **Alternatives**: `IssueActivity`/`APIActivityLog` (rejected: wrong shapes; `APIActivityLog` stores bodies, which would hold links).

## R6. Download links (FR-010–FR-013)

- **Decision**: `POST /api/workspaces/{slug}/vault/exports/{job_id}/download-link/` re-checks policy, returns `{url, expires_at}` where `url` is a fresh S3 presigned GET (`ResponseContentDisposition=attachment`, `ExpiresIn=600`), with `Cache-Control: no-store`. Nothing is persisted; the serializer for jobs has no URL field at all. Resume = client re-POSTs for a new link and sends an HTTP `Range` header to the new URL (S3 supports ranges on presigned GETs). Link creation and denials are audited without the URL. "Single-user" is enforced by the link being returned only to the authenticated caller, never stored or listed, and short-lived; a presigned URL is a bearer token by nature, which is accepted because its lifetime is ≤10 min (spec edge case "Admin demoted during a download").
- **Endpoints are session-only** (in `plane.app`, not the API-key `plane.api`), so `APITokenLogMiddleware` never stores the response body containing the URL. As defence in depth, `APITokenLogMiddleware` skips bodies for any path containing `/vault/`.
- **Alternatives**: proxying bytes through Django (rejected: 50 GB through web workers); a Plane-signed redirect URL `…/download/?sig=` (rejected: puts a signature in our own request logs, which FR-013 forbids).

## R7. Archive format, encryption and signing (FR-004, FR-050–FR-054, FR-070–FR-073)

- **Decision**: Custom container `.plvault`, defined in [contracts/archive-format.md](./contracts/archive-format.md):
  - Outer: a fixed header (`magic`, format version, `envelope` JSON length) + envelope JSON + ciphertext body.
  - Envelope: format version, `archive_id`, `source_instance_id`, `signer_key_id` (SHA-256 fingerprint of the Ed25519 public key) + public key, `key_wraps` (`workspace` wrap and optional `transfer` wrap), ciphertext SHA-256, ciphertext length, Ed25519 signature over the canonical-JSON envelope (signature field excluded) — so the signature covers the ciphertext hash and the wrap metadata.
  - Body: the plaintext inner archive (uncompressed POSIX `tar` of `manifest.json`, `data/<entity>/<n>.jsonl.gz`, `assets/<asset_id>`) encrypted with AES-256-GCM in 1 MiB segments (STREAM construction: nonce = 8-byte random prefix ‖ 4-byte segment counter, last-segment flag in AAD) so 50 GB archives stream in constant memory and truncation is detected.
  - `manifest.json` lists every inner entry with SHA-256 and size, the transform directives and helper definitions; its SHA-256 is also put in the envelope, so it is covered by the signature.
  - Data key: random 256-bit per archive. `workspace` wrap = data key wrapped by the workspace key (R8). `transfer` wrap = data key wrapped with AES-GCM under a key from **Argon2id** (cryptography's `Argon2id`, m=64 MiB, t=3, p=4, 16-byte salt) of the transfer secret.
  - Verification order on import: parse header → size/limits → check `signer_key_id` is this instance or a trusted source (or the import is authorized by transfer secret) → verify Ed25519 signature over the envelope → unwrap data key (policy check, R9) → stream-decrypt while hashing; ciphertext hash must equal the signed one → safe-extract the tar (R12) → every entry must match the manifest exactly (no missing, extra or duplicate) → manifest hash must equal the signed one. No DB write happens before all of that passes.
- **Instance signing key**: one Ed25519 key pair per instance, created lazily, private key stored wrapped by the key provider (R8) in `VaultSigningKey`; rotation keeps old public keys for verification.
- **Rationale**: Signing replaces the PRD's self-contained `content_hash` (spec table). Segmenting gives streaming and truncation safety. Everything uses `cryptography`, already pinned, so no new dependency.
- **Alternatives**: `age`/`gpg` (new native deps; rejected), ZIP with AES (no authenticated streaming, ZIP-slip history; rejected), encrypt-then-sign with no plaintext manifest hash (doesn't bind manifest semantics; rejected).

## R8. Key management (gap) and FR-071

- **Decision**: A `KeyProvider` interface in `plane.vault.keys` with two implementations selected by `VAULT_KEY_PROVIDER`:
  - `aws_kms` (**required for Cloud**): one KMS `GenerateDataKey`/`Decrypt` call per archive with `EncryptionContext={"plane_workspace_id": <id>, "purpose": "vault"}`; the KMS key policy allows `Decrypt` only to the worker role and only with that context, and every use is in CloudTrail. No Plane-side secret can decrypt archives, and support staff can't do it without the IAM role (audited break-glass).
  - `local` (self-managed default): a per-workspace 256-bit key (`VaultWorkspaceKey`) wrapped with AES-GCM under a key-encryption key from `VAULT_KEK` (separate env var, **not** `SECRET_KEY`), AAD = workspace id.
  - The KMS client talks only to the AWS-regional endpoint configured by the operator and is not routed through the customer-egress guard (it is platform infrastructure, not a customer destination).
- **Honest limit**: with `local`, whoever holds `VAULT_KEK` plus the database can unwrap every workspace key on that instance. On a self-managed instance the operator is the customer, so this is the customer's own key, but it does not meet FR-071's "operators … MUST NOT be able to decrypt on their own" in a multi-tenant deployment. Therefore: Cloud MUST run `aws_kms` (a startup check refuses `local` when `settings.IS_SELF_MANAGED` is `False`), and this is listed in plan.md Complexity Tracking. There is no platform recovery key in either mode.
- **Workspace deletion**: deleting the workspace key (crypto-shredding) makes its stored archives unreadable, matching "stored archives follow the workspace's deletion rules".
- **Transfer/recovery secret (FR-072/073)**: set at export or schedule time; never stored — only the Argon2id-derived wrap goes into the envelope, and the schedule stores the *derived wrapping key*, encrypted by the workspace key, so scheduled runs can add the wrap without the plaintext secret. Min length 16 chars; UI states that losing both keys makes the archive unrecoverable.
- **Offline readability**: a customer holding the transfer secret can decrypt offline with `python manage.py vault_decrypt --secret-file …` (runs without DB access) or any implementation of the published format. Without a transfer secret the download is importable only on the same instance. The UI says so.

## R9. Same-instance cross-workspace decryption (FR-042)

- **Decision**: Unwrapping the `workspace` wrap is done by the import task only after `can_manage_exports(initiator, source_workspace)` passes, where `source_workspace` is taken from the **signed** envelope (not the request). Otherwise the request must include the transfer secret. The check is in `plane.vault.importer.unlock_archive()`, the only place that calls `KeyProvider.unwrap`.

## R10. One-export-at-a-time (FR-005/FR-006, FR-035, FR-049)

- **Decision**: Postgres partial unique indexes, not a Redis marker:
  - `VaultExportJob`: unique `(workspace, trigger)` where `status IN ('queued','running','assembling')` → one manual and one scheduled job per workspace, independently (FR-035).
  - `VaultImportJob`: unique `(target_workspace)` where status is active; clone mode uses a unique `(clone_slug)` while active.
  - Each active job has `lock_expires_at = created_at + VAULT_MAX_JOB_SECONDS` (default 21600). Creation runs in a transaction that first marks expired active jobs for that workspace as `failed` (`reason="timed_out"`) and then inserts; an `IntegrityError` becomes **409** `export_in_progress`. A beat task `vault_reap_stale_jobs` (every 5 min) also fails expired jobs and cleans their chunks. Celery `time_limit` = `VAULT_MAX_JOB_SECONDS`.
- **Rationale**: The database insert is atomic under any number of concurrent requests (SC-009 test: 50 threads → 1 row) and can't be lost on Redis eviction; expiry is self-healing.
- **Alternatives**: Redis `SET NX EX` (rejected as primary: two sources of truth; Redis eviction can drop the lock); `select_for_update` on the workspace row (rejected: holds a lock for the request and still needs expiry).

## R11. Chunked export, deletion fidelity and performance (FR-003, FR-007, FR-020–FR-023, SC-001)

- **Decision**: One exporter class per entity type in `plane.vault.export.entities`, each declaring `model`, `fields`, `parent_filters` and `queryset(workspace)`. A registry test asserts that every model in `plane.db` with a workspace FK is either registered or explicitly listed as out of scope (so new models can't silently escape the deletion filter). Each exporter:
  - starts from `Model.objects` (the soft-delete-filtering manager — `all_objects` is banned in `plane/vault/export/` by a lint test that greps the package);
  - adds explicit parent liveness filters, e.g. comments: `issue__deleted_at__isnull=True, project__deleted_at__isnull=True, project__archived_at__isnull=True`; attachments of pages: `page__deleted_at__isnull=True`; member-owned data per product rules (FR-021/FR-022);
  - streams with `.values(*fields).order_by("id").iterator(chunk_size=2000)` keyset-paginated in 5,000-row chunks written as gzipped JSONL to `vault/{workspace_id}/{job_id}/chunks/{entity}/{seq}.jsonl.gz` (SHA-256 recorded in `VaultExportChunk`).
  - Assets: copied from the existing `FileAsset` storage keys **of live assets in this workspace** into the archive stream (S3 `get_object` streaming); asset entries are `assets/{asset_id}`.
- **Finalize**: `vault_export_finalize` verifies every expected chunk exists with matching hash, then streams header + encrypted tar to `vault/{workspace_id}/{job_id}/{random_128bit}.plvault` via S3 multipart upload (64 MiB parts). Chunks are deleted after success or failure. Retries resume from the last completed chunk (checkpoint on the job).
- **Performance**: 100k issues ≈ 20 chunks for issues plus children; measured via a `slow`-marked benchmark seeding 100k issues, target < 20 min (SC-001). Chunk queries use the replica if `db_routing` routes reads there.
- **Deletion fidelity test (FR-023/SC-003)**: a parametrized contract test seeds, for every registered entity, one live and one soft-deleted row plus a live child under a deleted parent, runs the export synchronously, decrypts, and asserts no deleted id appears anywhere (including inside JSON fields).

## R12. Safe extraction (FR-053)

- **Decision**: Read the inner tar with `tarfile` in stream mode (`r|`) — never `extractall`. Per member: reject non-regular files (symlink, hardlink, device, FIFO, dir entries allowed only as no-ops), absolute paths, `..` components, backslashes, NUL, names not matching `^(manifest\.json|data/[a-z_]+/\d{1,6}\.jsonl\.gz|assets/[0-9a-f-]{36})$`, duplicates; limits `VAULT_MAX_ARCHIVE_BYTES` (default 50 GiB), `VAULT_MAX_ENTRIES` (default 2,000,000), per-entry gzip ratio ≤ 100 and total decompressed ≤ 4× archive limit (counted while decompressing). Entries are written to a per-import temp dir under `VAULT_WORK_DIR` with generated filenames (never the member name).

## R13. Egress for buckets: making boto3 use the pinned client (FR-030–FR-032)

- **Decision**: All customer-destination traffic goes through `plane.vault.egress`:
  - **HTTPS destination & restore-from-URL**: `pinned_fetch` (no redirect following → redirects fail, spec US2-AS4), `stream=True`, `read`/write with byte caps and wall-clock deadline, `https` only (the existing `_split_target` allows `http`, so `plane.vault.egress` rejects non-HTTPS before calling it).
  - **S3 / S3-compatible / GCS**: boto3 client with a custom `botocore` **`before-send`** event handler that converts the `AWSPreparedRequest` into a `pinned_fetch` call and returns a `botocore.awsrequest.AWSResponse` built from the result. botocore uses the handler's response and never opens its own socket, so every S3 call (including multipart parts and redirects, which S3 signals as 301/307 that the handler does not follow) is resolved, validated, IP-pinned and TLS-verified against the real hostname. `endpoint_url` must be `https://`. Virtual-host addressing is used for AWS; path-style for custom endpoints.
  - **GCS**: through its S3-interoperable XML API (`https://storage.googleapis.com`) with HMAC keys, so no Google SDK dependency.
  - **Allow-list (FR-033)**: `VAULT_EGRESS_ALLOWED_HOSTS` instance configuration (admin app / env only), passed as `allowed_hosts`; pinning still applies. Workspace admins cannot read or change it.
  - Validation runs on save (connectivity test = `HeadBucket` or `OPTIONS`/`HEAD` for HTTPS) and on every use (FR-032). Refusals raise `EgressRefused(reason_code)` → audited `egress_refused`, user-facing reason without echoing credentials.
- **Rationale**: Reuses the repo's audited pinned client rather than writing a second guard; the `before-send` hook is a documented botocore extension point.
- **Alternatives**: resolving then passing an IP-literal `endpoint_url` to boto3 (rejected: breaks SigV4 host signing and TLS hostname checks); a forward proxy with egress ACLs (rejected: infra dependency for self-managed).

## R14. Backup schedules (FR-025–FR-027, FR-034, SC-011)

- **Decision**: Store a standard 5-field cron string + IANA timezone. Parse with `celery.schedules.crontab` (already a dependency; exposes expanded `minute`/`hour`/… sets). Validation: every field parses; the expanded minute set has **exactly one** value (so at most one run per hour, FR-026); timezone in `zoneinfo.available_timezones()`. Store `next_run_at` (UTC) computed by iterating the crontab sets in the schedule's zone. A single beat task `vault_dispatch_due_backups` runs every minute, claims due schedules with `select_for_update(skip_locked=True)`, enqueues a scheduled export job, and advances `next_run_at`. If the feature flag is off or the schedule paused, it only advances `next_run_at` (no catch-up storm when re-enabled).
- **Retention**: `retention_days` 1–365 (default 30) copied onto each job as `expires_at`; `vault_expire_archives` (hourly) deletes expired archive objects, sets job `status=expired`, audits `archive_expired`.
- **Delivery**: `vault_deliver_backup` runs after finalize; on failure (after 3 retries with backoff) sets run `delivery_status=failed`, keeps the archive, notifies admins (email via the existing email task pattern + in-app notification), and audits. Credentials never appear in error text (errors are mapped to reason codes).
- **Alternatives**: one `django_celery_beat.PeriodicTask` per schedule (rejected: harder min-interval validation, flag pausing and transactional updates); adding `croniter` (rejected: not needed).

## R15. Import pipeline (FR-040–FR-049, FR-083)

- **Decision**: Stages, each recorded on `VaultImportJob.stage`: `fetching` (upload or URL) → `verifying` (R7, R12) → `validating` (schema version, entity schemas, transforms R16, reference closure, migrate ID conflicts) → `writing` → `completed` / `failed`.
- **Upload**: client gets a presigned POST to a **system-chosen** key `vault/imports/{import_job_id}/source.plvault` (size cap enforced by the POST policy `content-length-range`).
- **Reference closure (FR-043/FR-048)**: every FK value in archived data must point to an id present in the same archive inventory (or be null); anything else is a validation error. Workspace/project FKs are **set by the writer** from the target, never read from the archive. This alone prevents writes to, or links into, other tenants.
- **Migrate ID conflicts**: one query per entity type over `all_objects` (includes soft-deleted) for archive ids; **any** existing row (outside or inside the target) is a conflict → stop and list (≤ 1,000 shown, total count). v1 migrate therefore only creates; it never overwrites. Clone generates new UUIDs via an id map.
- **Writing**: a single `transaction.atomic()` on the primary DB with `SET LOCAL statement_timeout` raised for the import; `bulk_create` per entity in dependency order (topological over the registry). Assets are uploaded first to `{target_workspace_id}/{new_asset_id}` keys chosen by the system and recorded; on rollback, a compensating task deletes them. Clone creates the `Workspace` and the importer's Admin `WorkspaceMember` inside the same transaction, so a failed clone leaves nothing (FR-049). Each written row gets `external_source="plane_vault"` / `external_id=<archived id>` where the model has those columns.
- **User references** (assignees, creators, mentions): mapped to an existing user only if matched by verified email **and** already an active member of the target; otherwise creators fall back to the importer and assignees/subscribers are dropped and counted in the report.
- **Members (FR-044–FR-046)**: each archived member → `WorkspaceMemberInvite` (role = `min(archived, importer_role)`, never above Admin, Owner never granted) sent through the existing `workspace_invitation` email task; existing pending invites are not downgraded/upgraded. Archived project memberships are kept in `VaultMemberIntent` and applied, capped again, when that invite is accepted (hook in the existing invite-accept view). Matching: `User.email` case-insensitive **and** `is_email_verified=True`; SSO subjects are stored only as hints in the report. Deactivated user ⇒ still invite only.
- **Report**: `VaultImportJob.report` JSON (see data-model) produced in every terminal state.

## R16. Transform language (FR-060–FR-067)

- **Decision**: Pure-Python interpreter in `plane.vault.transforms`, schema in [contracts/transform-dsl.md](./contracts/transform-dsl.md). Validation is a hand-written strict validator (closed key sets, typed args) because `jsonschema` is not a dependency and the rules (recursion, grammar) aren't expressible in JSON Schema anyway.
  - `set_order`: either `{"multiply": n, "add": m}` or the string grammar `position [* NUM] [(+|-) NUM]` matched by a full-string regex; `|n|,|m| ≤ 1e9`, result clamped to the float range the `sort_order` columns use. No evaluator.
  - `template`: own parser; only `{0}`…`{9}` and `{{`/`}}` escapes; args are field names on the same record whose values must be `str`/`None`; output capped at 10,000 chars. `str.format`/`%`/f-strings are never used.
  - `lookup`: path segments match `^[a-z_][a-z0-9_]{0,63}$`, depth ≤ 4, resolved against plain dicts built from the archive (the record and archived records it references by id); no attribute access on Python objects, no dunder, no model instances.
  - `call`: built-ins `slugify`, `now`, `uuid`; custom helpers are lists of the six operations; validator builds the call graph and rejects any cycle (DFS), > 32 helpers, depth > 4, > 4 KiB per definition.
  - Budget: ≤ 64 operations and ≤ 50 ms CPU per record (checked with `time.thread_time()` counters), ≤ 30 min per import; exceeding fails the import.
  - Protected targets (FR-067): directives may not target `id`, `workspace`, `workspace_id`, `project_id`, `created_by*`, `role`, membership/permission entities, or any FK field in migrate mode; rejected at validation.
- **Alternatives**: `simpleeval`/`asteval` (rejected: still expression evaluators — the thing the spec forbids); `string.Template` (rejected: allows `$identifier` attribute-free but no positional, and we need a stricter grammar anyway).

## R17. Restore from URL (FR-080, US5)

- **Decision**: `plane.vault.egress.fetch_archive(url)` → `https` only, `pinned_fetch(stream=True)`, no redirects, connect/read timeouts 10 s/60 s, total deadline 2 h, byte cap `VAULT_MAX_ARCHIVE_BYTES` (also rejects a larger `Content-Length` up front), streamed to the import's storage key. Rate limit: `VaultRestoreUrlThrottle(SimpleRateThrottle)` keyed on workspace id (migrate) or user id (clone), scope `vault_restore_url` = `5/hour`. Refusals are audited.

## R18. Webhook `export.completed` (FR-014)

- **Decision**: Add `Webhook.vault_export` boolean (default `False`, opt-in like every other event flag; exposed in the webhook form). On export completion call a new `vault_webhook_event` task that builds the payload from a fixed allow-listed serializer (job id, workspace id/slug, initiator id, trigger, started_at, finished_at, size_bytes, status) and reuses `webhook_send_task` delivery (already pinned and signed). A unit test asserts the payload's key set exactly.

## R19. Frontend

- **Decision**: Extend the existing workspace settings with a "Backup & migration" route (`settings/backups`) next to `settings/exports` (which keeps the legacy issue CSV export). New: `packages/types/src/vault.ts`, `apps/web/services/vault.service.ts`, `apps/web/store/workspace/vault.store.ts` (MobX), components in `apps/web/components/vault/` (export panel with job list and download button, schedule form, destination form with masked hints, import wizard for migrate, audit list), clone entry in the same page ("Clone into new workspace"), i18n keys in `packages/i18n/src/locales/*/workspace-settings.json`. Instance allow-list, trusted instances and flags in the admin app (`apps/admin`). Primitives from `@makeplane/propel`, composites from `@plane/blocks`. Downloads: the button calls the download-link endpoint and immediately navigates to the URL; the URL is never put in MobX state.

## R20. Testing approach

- **Decision**: pytest in the existing Docker test stack. Unit (`-m unit`): egress guard (every blocked range, IPv4-mapped/NAT64, decimal/octal/hex IP notations, rebinding via mocked resolver, redirect refusal, botocore hook), archive format (tamper each region, truncation, wrong signer, wrong secret), safe extraction (zip-slip, links, devices, dupes, bombs), transform validator/interpreter (malicious corpus for SC-007), cron validation, redaction. Contract (`-m contract`): authorization matrix for every endpoint (admin, grant holder, member, guest, other-workspace admin, anon), 404 for cross-workspace ids, no URL/key in status/list/audit/webhook (SC-004), concurrency (50 threads → 1 job, SC-009), deletion fidelity (SC-003), round-trip export→clone diff (SC-002), migrate conflicts, member invitations & role caps (SC-008). Frontend: existing per-package test setup for store/service units.
