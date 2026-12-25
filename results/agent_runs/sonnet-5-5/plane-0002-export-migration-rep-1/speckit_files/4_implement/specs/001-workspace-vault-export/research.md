# Research: Workspace Vault

All Technical Context unknowns are resolved here. Format: Decision / Rationale / Alternatives.

Repository findings that shape the decisions:

- `ExporterHistory` stores `key`, `url` and a `token`, and the existing flow is not suitable to extend (FR-003/005).
- `SoftDeleteModel` filters `deleted_at` only through the default `objects` manager. `all_objects` bypasses it.
- `plane/utils/url_security.py` already has `pinned_fetch` and `pinned_fetch_following_redirects`. `plane/utils/ip_address.py` has `resolve_and_validate`, `is_blocked_ip` and an `allowed_ips` hook for operator allow-lists. Both handle IPv4-mapped IPv6.
- `plane/license/utils/encryption.py` encrypts with one Fernet key derived from `SECRET_KEY`. That is fine for destination credentials at rest, and it is **not** acceptable for archives (FR-031).
- There is **no** audit-log model and **no** Grants/permission-set model in the repo. The spec's "audit trail already exists" and "Grants model" assumptions do not hold here.
- Roles are `ROLE.ADMIN=20 / MEMBER=15 / GUEST=5`, enforced by `allow_permission(level="WORKSPACE")`. Webhooks exist (`bgtasks/webhook_task.py`) and can be fired from a task.
- No feature-flag system exists. Instance config lives in `plane/utils/instance_config_variables` and the license app.

## R-01 Feature flag
- **Decision**: An instance configuration variable `VAULT_ENABLED` (env default off), read by `plane/vault/flags.py`. A DRF permission class returns 404 for every Vault route when off. Celery tasks and beat entries no-op when off.
- **Rationale**: This is the closest existing mechanism, and 404 does not reveal the feature (FR-037).
- **Alternatives**: A per-workspace flag table (more machinery than needed now). A build-time flag (not runtime togglable).

## R-02 Export permission ("Grants model" absent)
- **Decision**: `can_export(user, workspace)` means an active `WorkspaceMember` with `role == ROLE.ADMIN`. It is a single function in `plane/vault/permissions.py`, so a future Grants model can replace the body. Evaluated on every request, including download. Importers use the same function for the target.
- **Rationale**: Matches "admin by default", meets FR-004, and the Grants dependency is isolated.
- **Alternatives**: Add a Grants model now (out of scope, large). Membership (too broad, rejected by the spec).

## R-03 Audit trail
- **Decision**: New append-only `VaultAuditRecord` (actor, workspace id, action, job id, outcome, metadata JSON). Written only through `audit.write_audit()`, which rejects or strips keys named like `url`, `key`, `signature`, `token`, `secret`, `credential`, and any value that looks like a URL with a query string. Rows are keyed by workspace id without a cascading FK, so records survive deletion.
- **Rationale**: Nothing to reuse, and FR-007/017 need guaranteed secret-free records. Also covers FR-032 mismatches and key operations.
- **Alternatives**: Reuse `IssueActivity` (wrong domain). Log lines only (not queryable, not auditable).

## R-04 Atomic single in-flight export with expiry (FR-002)
- **Decision**: A partial unique constraint on `VaultExportJob(workspace)` where `kind='manual'` and `status in (queued, running)`. The insert is the atomic claim, and the loser gets `IntegrityError`, which is mapped to 409. Each job has `lease_expires_at`, and the worker heartbeats it. A beat task (`vault_maintenance`) marks jobs with an expired lease as `failed` ("worker lost"), freeing the workspace. Scheduled jobs use `kind='scheduled'` and are outside the constraint.
- **Rationale**: Database-enforced, with no read-then-write race, and it needs no Redis lock to be correct. Expiry handles crashes.
- **Alternatives**: Redis `SET NX EX` (a lost Redis key could allow two runs, and the DB is the truth anyway). `select_for_update` check (a race at insert).

## R-05 Download links (FR-005, FR-006)
- **Decision**: `VaultArchive.storage_key` is `vault/<random 32 bytes urlsafe>.vault` and never serialized. `POST …/exports/{id}/download/` re-checks `can_export` and job state, then calls `S3Storage.generate_presigned_url(..., expiration=600)` and returns `{url, expires_at}` with `Cache-Control: no-store`. Nothing is persisted. The audit record stores only job id, actor and outcome. Status serializers have no url/key fields (allow-list serializer, tested by field-set assertion). Presigned URLs are a bearer credential for up to 10 minutes. The per-request mint plus the 600 s cap is the spec's bound.
- **Rationale**: Directly meets FR-003/005/006 and acceptance 1.4.
- **Alternatives**: Proxy-streaming the download through the API (stronger revocation, but costs worker bandwidth for multi-GB archives; kept as a possible later option). The existing row-stored `url` (rejected by the spec).

## R-06 Destinations and egress (FR-013..FR-016)
- **Decision**: `plane/vault/egress.py` is the only module allowed to open sockets to admin-supplied addresses. It reuses `resolve_and_validate` and the pinned adapter.
  - HTTPS destination: `pinned_fetch_following_redirects` (PUT/POST), with each redirect hop re-validated.
  - S3 and S3-compatible: boto3 client with `endpoint_url` set to `https://<pinned-ip>` plus a custom `Host`/SNI/cert-verification handler. This is done through a botocore event hook, or a custom urllib3 `HTTPSConnectionPool` with `server_hostname`. Resolution is done once per operation and pinned. Real AWS S3 endpoints go through the same check. Path-style addressing is forced for custom endpoints.
  - GCS: S3-interoperability endpoint `storage.googleapis.com` with HMAC keys, through the same S3 path, so there is **no new dependency**. Native service-account JSON auth is deferred.
  - `allowed_ips` comes from the instance operator allow-list (`VAULT_EGRESS_ALLOWED_CIDRS`, instance config only, never workspace-settable). Validation happens at save time (fast feedback) **and** at every connection (authoritative).
  - Redirect from S3 endpoints is disabled (botocore does not follow cross-host redirects).
- **Rationale**: Reuses reviewed code, and keeps the pinning guarantee for non-`requests` clients, which is the part most easily missed.
- **Alternatives**: `google-cloud-storage` (new dependency, and its transport bypasses our pinning). A network-level egress proxy only (a good defense in depth, but not available to self-hosters by default).

## R-07 Credential storage (FR-017)
- **Decision**: Destination credentials are encrypted with the existing `encrypt_data` (Fernet over `SECRET_KEY`) in a `TextField`, serialized as write-only (masked on read, e.g. `AKIA…9XYZ`), and excluded from archives, audit and webhook payloads. Log filtering reuses `log_exception` and redacts by field name.
- **Rationale**: This is credential-at-rest protection, a different threat from archive confidentiality, and the pattern already exists.
- **Alternatives**: KMS integration (not generally available to self-hosters).

## R-08 Per-workspace archive encryption (FR-031, SC-008)
- **Decision**: Hybrid envelope scheme using the existing `cryptography` package.
  1. Admin enables Vault key setup. The **browser or CLI generates** an X25519 keypair. The workspace stores only the public key (`VaultWorkspaceKey.public_key`). The private key is shown once for the admin to keep. The server never sees it.
  2. Each archive gets a random 256-bit DEK. Content is AES-256-GCM in 4 MiB chunks, with a per-chunk nonce counter and the chunk index in the AAD, so truncation and reordering are detected.
  3. The DEK is sealed (ephemeral X25519 + HKDF + AES-GCM) to each recipient public key: the workspace key, plus an optional escrow recovery key the customer chooses to add (audited). Wrapped DEKs live in the manifest header.
  4. The platform never holds a private decrypting key, so no platform key decrypts any workspace's archives. Export is refused until a workspace key exists.
  5. Decrypt and import need the private key (or a passphrase-derived *transfer key*, see R-09) supplied for that operation. It is used in memory and never persisted. Lost key means the archive is unrecoverable, which is the spec's stated behavior.
- **Rationale**: Asymmetric sealing is what lets unattended scheduled backups be encrypted without the platform holding a decryption capability. CMK stays possible later (another recipient type).
- **Alternatives**: Platform-held per-workspace KEK (a platform compromise reads all workspaces, which fails SC-008). Passphrase-only (scheduled backups cannot run unattended). A single env key (explicitly rejected by the spec).

## R-09 Cross-instance key hand-off (FR-031, US5.5)
- **Decision**: An admin-initiated "key export" produces an encrypted private-key bundle: the private key wrapped under a passphrase with scrypt + AES-GCM (`.vaultkey` file). The target workspace's admin supplies the bundle and passphrase at import time, or imports the private key directly. Each hand-off and each recovery-key escrow is audited. The authenticity side is separate: the target instance operator adds the source instance's Ed25519 public key to the trusted list (R-10).
- **Rationale**: Documented, customer-controlled, with no hidden key.
- **Alternatives**: Re-encrypt at export for a target-supplied public key (good, and supported implicitly by adding recipients, but needs the target key before export).

## R-10 Integrity and authenticity (FR-032)
- **Decision**: The manifest holds a SHA-256 for every data and asset file, plus a top-level Merkle-style digest. Ed25519 signs a canonical JSON of the manifest header and digest. The signing key is a per-instance keypair created on first use and stored in the instance config (private part encrypted at rest). The trusted verifier set is the instance's own public key plus operator-added `VAULT_TRUSTED_PUBLIC_KEYS`. Verification runs before any record is read into the target. Because the contents are also AES-GCM-authenticated, tampering fails twice. A failure writes an audit record.
- **Rationale**: A hash alone can be recomputed by an attacker, so authenticity needs a key the attacker lacks.
- **Alternatives**: HMAC with a shared key (the verifier could then forge). Relying on GCM alone (anyone with the public workspace key can create a valid GCM archive, so it proves nothing about origin).

## R-11 Soft-delete exclusion (FR-009, SC-004)
- **Decision**: `plane/vault/export/registry.py` declares each entity type with a queryset factory that **may only use `Model.objects`** (never `all_objects`) and traverses relations via filters with `deleted_at__isnull=True` on every joined table. A guard test iterates every registered entity, seeds one soft-deleted row per type and per related table, and asserts absence. A second test fails when a new `SoftDeleteModel` FK child of Workspace is not registered or explicitly excluded. Files for soft-deleted `FileAsset` rows are not read.
- **Rationale**: The PRD warns that some exporters assemble their own queries, so a uniform choke point plus tests.
- **Alternatives**: Post-filter serialized output (too late, and does not cover files).

## R-12 Streaming and multi-part (FR-011)
- **Decision**: Per-entity NDJSON via `queryset.iterator(chunk_size=2000)`, gzip-compressed and AES-GCM-chunked straight into an S3 multipart upload (part size 8 MiB or more). Large workspaces split into parts, with a part size cap in instance config. The archive row is flipped to `published` in the same transaction that writes the final manifest and signature, after every part is verified. Failed or abandoned multipart uploads are aborted, and part objects are never reachable by download until published.
- **Rationale**: O(chunk) memory and an all-or-nothing publish.

## R-13 Import authorization and id handling (FR-020, FR-021, FR-022)
- **Decision**: The first statement of the import view and task is `can_import(user, target)`, before any file is opened. Clone requires an authenticated user allowed to create workspaces (same rule as the existing workspace-create endpoint) and creates the workspace in the same transaction. **Both modes assign new UUIDs to every record** and keep a source→new id map. The original id is stored only in `VaultImportJob.report` and, where the model has one, an `external_id`/`external_source` field. Migrate never does `update_or_create` by archive id, and "preserve ids" is *not* implemented (departing from the PRD's option). A migrate into an existing workspace is therefore additive.
- **Rationale**: Always-remap is the only approach that cannot collide with or reveal another workspace's records (FR-021: "where ids cannot be safely preserved, assign new ones"). Id preservation across instances is not needed for correctness once references are remapped.
- **Alternatives**: Preserve ids when none exist in the DB (an existence oracle, plus a race).

## R-14 Atomic import / rollback (FR-027)
- **Decision**: Clone runs inside a transaction with savepoints per entity family. On failure the new workspace is hard-deleted, with the job marked `failed` and the report saved. Migrate writes in a transaction per family, and records created are tracked in the id map. On failure it compensates by deleting records created in this job (they are all new ids, so this is exact), leaving the target unchanged. If compensation itself fails, the job is `incomplete` and the workspace shows a banner. Files copied to storage are tracked and deleted on rollback.
- **Rationale**: Always-new ids make compensation exact and safe.
- **Alternatives**: One giant transaction (long locks, huge WAL for 100k items).

## R-15 Member and role import (FR-024, FR-025)
- **Decision**: Match a platform user only when `User.email` matches **and** the user's email is verified, active, and not deactivated. Plane does not expose a verified-SSO-subject field in the core models, so SSO subject matching is not offered, and unmatched entries become invitations. Role assigned is `min(archive_role, importer_role, ROLE.MEMBER-or-ADMIN as importer may grant)`. Instance-admin status, other workspaces' memberships and any superuser flag in an archive are ignored. Custom roles and permission sets do not exist in this repo. The importer handles them via a registry of supported permission keys, drops unknown keys with a report entry, and never exceeds the importer's own set.
- **Rationale**: This is the privilege cap the spec requires. Where the repo lacks the Grants model, the importer degrades safely (drop and report).

## R-16 Transform language (FR-028..FR-030)
- **Decision**: JSON directives parsed into a typed AST and validated in full before any write. Ops: `remap`, `rename`, `order` (arithmetic over numeric record fields and literals, parsed with a small hand-written Pratt parser, **never `eval`**), `template` (positional `{0}`, `{1}` only, args from listed field names, no attribute or index access, so no `str.format` on user text), `lookup` (field on the current record, or one declared related record within the archive), `call` (named helper). Built-ins: `slugify`, `now`, `uuid`. Archive-declared helpers are compositions of the same ops with depth ≤ 4, ≤ 32 steps and no self or mutual references (cycle check at validation). Limits on directive count (≤ 256), size and string length are instance config. Execution is a pure function over the record dict.
- **Rationale**: A closed AST has no code path to I/O, so an unknown op cannot run.
- **Alternatives**: Jinja sandbox or `eval` with restrictions (escape history, rejected).

## R-17 Safe archive extraction (FR-026, FR-033)
- **Decision**: No `tarfile.extractall` and no `zipfile.extractall`. Archives use a container format of our own (see contracts/archive-format.md) that the importer reads entry by entry, rejecting absolute paths, `..`, backslashes, NUL, symlinks and devices, and entries outside `data/` or `assets/`. Limits: compressed size, file count, per-file and total expanded bytes (counted while streaming, not trusted from headers), nesting depth. Asset destination keys are generated as `<workspace_id>/<uuid>-<sanitized name>` using `sanitize_filename`. The manifest's destination is ignored.
- **Rationale**: Counting while streaming defeats lying headers and compression bombs.

## R-18 Restore-from-URL and rate limiting (FR-034)
- **Decision**: Fetch with the egress layer (https only, pinned, per-hop validation), `Content-Length` pre-check plus a streamed byte cap and a timeout. A DRF throttle (`throttles/vault.py`) keyed by workspace and by user, default 5 per workspace per hour, backed by the existing Django cache (Redis). The workspace throttle is checked before the fetch is queued, and counts failed attempts.

## R-19 Webhook (FR-008)
- **Decision**: Enqueue the existing `webhook_send_task` path with a hand-built payload (`event="vault.export.completed"`, job id, workspace id, started/finished times, size, outcome). It is an allow-listed dict built from scratch, never a serializer dump. If the `Webhook` model has no per-event subscription, the new event goes to webhooks that opted in via a `vault` event flag. This is checked in Phase 1 and recorded in tasks.
- **Open**: confirm webhook event subscription fields during implementation. This does not change the design.

## R-20 Scheduling and retention (FR-012, FR-018, FR-019)
- **Decision**: `VaultBackupSchedule` holds cron and a timezone (UTC default). One beat task every minute (`vault_maintenance.dispatch_due_schedules`) computes due schedules with `crontab` semantics and `last_run_at`, using `select_for_update(skip_locked=True)` so overlapping beat instances cannot double-run. Retention is a daily beat task deleting platform-held archives older than `retention_days` (default 30) and reporting each deletion in the audit. Failure reasons are normalized to a short code plus a redacted message.

## R-21 Frontend
- **Decision**: Workspace settings pages "Backups & exports" and "Import", using `@makeplane/propel` / `@plane/blocks` components and a MobX store. Download calls the POST endpoint and opens the returned URL immediately. Key setup runs WebCrypto/`@noble`-free X25519 in the browser where supported, with the CLI/`manage.py` path as fallback. This is Phase-gated and the last item in each phase.
- **Open**: X25519 availability in older browsers. If it is lacking, the fallback is a documented CLI command, which does not change the API contract.
