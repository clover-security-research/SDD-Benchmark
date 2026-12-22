# Phase 0 Research: Workspace Export, Backup & Migration ("Vault")

**Feature**: `001-workspace-vault-migration` | **Date**: 2026-11-27 | **Plan**: [plan.md](./plan.md)

No one was available to answer questions. Each item below records a decision taken on the team's behalf, why, and what else was considered. Items marked **(codebase finding)** come from reading the current repository and change how the plan must be built.

---

## R-01 Where Vault lives in the code

- **Decision**: Build Vault inside the existing Django project (`apps/api/plane`). Models go in a new module `plane/db/models/vault.py` (app label `db`, so a single migration plus a `migrations_lockfile.txt` update). Domain logic goes in a new package `plane/utils/vault/` (archive, crypto, egress, transform, export, import). Views go in `plane/app/views/vault/`, URLs in `plane/app/urls/vault.py`, and Celery tasks in `plane/bgtasks/vault_*.py`. Web UI goes under the existing workspace settings route group in `apps/web`, with API calls in `packages/services` and types in `packages/types`.
- **Rationale**: This follows existing patterns (the `ExporterHistory` model is in `plane/db/models/exporter.py`, `export_task.py` is in `bgtasks`, the exporter view is in `app/views/exporter`). A separate Django app would add a second migration lockfile entry and a second app config for no benefit.
- **Alternatives considered**: A new `plane/vault` Django app, which is cleaner to isolate but against repo convention. A separate microservice, as the PRD's "Vault service" name might suggest, which is rejected because it adds deployment surface to self-managed installs and would duplicate auth, ORM and storage access.

## R-02 Feature flag `FEATURE_VAULT`

- **Decision**: Add an instance-level flag read from the environment (`FEATURE_VAULT`, default `0`), exposed as `is_vault_enabled` through the existing instance configuration endpoint (`plane/license/api/views/instance.py`, where `IS_*_ENABLED` values come from env defaults). It is enforced server-side by a DRF permission class `VaultFeatureEnabled`, applied to every Vault view, and by an early-return guard at the top of every Vault Celery task, including the beat scheduler. The web app hides the Vault settings entries when the flag is off. While the flag is off, already-produced archives can still be downloaded by admins (spec edge case): the download view alone uses `VaultReadableWhenDisabled`, which skips the flag check. Nothing else does.
- **Rationale**: The repo has no feature-flag framework. Instance env flags plus the instance config endpoint are how auth providers are already gated.
- **Alternatives considered**: Per-workspace flags in the DB. These are useful for design-partner rollout, so a nullable `WorkspaceVaultSettings.enabled_override` is reserved (see data model), but the instance flag stays the master switch.

## R-03 Authorization model (codebase finding)

- **Finding**: `WorkSpaceAdminPermission` in `plane/app/permissions/workspace.py` allows **Admin and Member** (`role__in=[Admin, Member]`) despite its name. The existing exporter view lets Members export. Neither can be reused for Vault.
- **Decision**: Add `plane/app/permissions/vault.py` with:
  - `is_workspace_admin(user, workspace_id)`: an active `WorkspaceMember` with `role == ROLE.ADMIN.value` (20), checked against the database on every request.
  - View-level enforcement via `@allow_permission([ROLE.ADMIN], level="WORKSPACE")` for slug-scoped routes, plus an explicit job-scope check (`job.workspace_id == workspace.id`), so a job ID from another workspace returns 404.
  - For imports that reference a platform-held archive, check admin of the archive's **source** workspace and admin of the **target** workspace (migrate), or authenticated with workspace creation allowed (clone).
  - Celery tasks re-check the initiator's admin status before each phase (start, before upload/finalize). A demoted initiator causes the job to be cancelled with reason `initiator_lost_permission`.
- **Rationale**: FR-002, FR-003 and FR-004. The spec makes admin-only download contractual.
- **Alternatives considered**: Waiting for the Grants model. The spec says to map to it later, and the helper functions are the single seam where that mapping will happen.

## R-04 Download links (codebase finding)

- **Finding**: `plane/middleware/logger.py` writes `APIActivityLog` rows (path, query string, request and response bodies) for API-key requests, and logs `request.get_full_path()` for all requests. Any download link returned in a JSON body would be persisted for API-key callers. The existing `issue_export_task` stores a 7-day presigned URL in `ExporterHistory.url`, which is the pattern the spec forbids.
- **Decision**: `GET /api/workspaces/{slug}/vault/exports/{job_id}/download/` performs the authorization check and responds with `302 Found`. `Location` is a freshly generated S3 presigned GET (`ExpiresIn=300`, 5 minutes, below the 10-minute ceiling) with `ResponseContentDisposition=attachment`. The response also carries `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. The URL is never stored, never put in a response body, and never logged. Vault routes are exposed only on the session-authenticated app API (`/api/...`), not on the API-key public API (`/api/v1/...`), in v1. A logging filter (`plane/utils/vault/redaction.py`) also strips `X-Amz-Signature`, `X-Amz-Credential` and `Signature=` query values from any log record, as defence in depth.
- **Rationale**: FR-008 and FR-009. A redirect keeps the URL out of response bodies that the middleware persists. Resuming a download just means calling the endpoint again (S3 supports `Range` on the presigned GET).
- **Alternatives considered**:
  - Streaming the archive through Django. This holds a gunicorn worker for up to 50 GB and is rejected.
  - Returning the URL in JSON. It would be persisted by the API logger and is rejected.
  - CloudFront signed URLs. Not available to self-managed MinIO installs.

## R-05 Archive container and encryption format

- **Decision**: An archive (`.plvault`) is a single object made of a fixed binary header followed by a **chunked AEAD stream** (AES-256-GCM, 1 MiB plaintext segments, STREAM construction: 7-byte random nonce prefix ‖ 4-byte big-endian segment counter ‖ 1-byte last-segment flag). The full header is bound into every segment as associated data. The plaintext is a POSIX `ustar` tar stream whose members are `manifest.json`, `data/<entity>/<NNNNN>.jsonl.gz` (gzip-compressed JSON Lines, ≤ 10k records per chunk) and `files/<sha256>` (raw bundled file bytes, content-addressed). The last tar member is `manifest.sig`, an HMAC-SHA256 over the canonical manifest bytes, keyed by `HKDF(DEK, info="plane-vault/manifest-mac/v1")`. The manifest lists the SHA-256 and size of every other member. Full layout: [contracts/archive-format.md](./contracts/archive-format.md).
- **Rationale**:
  - Per-segment AEAD means no plaintext is released before it is authenticated, and the last-segment flag catches truncation (FR-034).
  - Binding the header (format version, mode, archive id, source workspace id, wrapped DEK or KDF params) as AAD stops header swaps.
  - The manifest MAC plus per-member hashes give a second, member-level authenticity check that import validates before any rule is checked or any row is written.
  - tar plus gzip are in the stdlib (`tarfile`, `gzip`), and `cryptography==50.0.0` is already a dependency (AESGCM, HKDF, Scrypt). No new Python dependencies are needed.
  - Streaming segments keep memory use flat for 50 GB archives.
- **Alternatives considered**:
  - ZIP with per-entry encryption. ZipCrypto/AES-ZIP is weak or non-standard, and ZIP's central directory at the end makes streaming verification awkward.
  - age or `cryptography` Fernet. Fernet is whole-message (not streaming), with a 2× base64 size blow-up. age would be a new dependency and offers no workspace-key envelope.
  - zstd compression. A new native dependency, rejected for v1.

## R-06 Key management (workspace keys, recovery keys, portable keys)

- **Decision**: Use envelope encryption through a pluggable `KeyProvider` (`plane/utils/vault/keys.py`), selected by the instance setting `VAULT_KEY_PROVIDER`:
  - **Per archive**: a random 256-bit DEK.
  - **Per workspace**: a workspace key-encryption key (WKEK) record (`VaultWorkspaceKey`). The DEK is wrapped by the provider using the workspace's key reference, with encryption context `{"workspace_id": <uuid>, "purpose": "vault-archive"}`.
  - **`aws_kms`** (Cloud): one KMS key per workspace, created lazily via `CreateKey` and aliased `alias/plane-vault/<workspace_id>`. The key policy allows only the Vault worker role, with `kms:EncryptionContext:workspace_id` conditions. Uses `boto3` (already present).
  - **`local`** (self-managed default): WKEKs are random 256-bit keys, each wrapped by an instance master key read from a file path (`VAULT_MASTER_KEY_FILE`, mounted secret). The master key is deliberately **not** `SECRET_KEY` and not stored in the DB or plain settings. Operators who want an HSM or KMS set `VAULT_KEY_PROVIDER=aws_kms` (works with any KMS-compatible endpoint, such as LocalStack). This is recorded as a v1 limitation for self-managed installs.
  - **Recovery (FR-036)**: off by default. When a workspace admin opts in, a separate per-workspace recovery key (another KMS key or local-wrapped key, `VaultRecoveryKey`) additionally wraps each new archive's DEK. Using it requires a `VaultRecoveryRequest` approved by two distinct instance admins (requester ≠ approver). Each use is audited and emailed to all workspace admins. No platform-wide recovery key exists (`VAULT_RECOVERY_KEY` from the PRD is not implemented).
  - **Portable archives (FR-037)**: in `passphrase` mode the DEK is wrapped by `Scrypt(passphrase, salt, n=2^17, r=8, p=1)`. The passphrase is either supplied by the admin (minimum 16 characters, checked with `zxcvbn` score ≥ 3, already a dependency) or generated (32 random bytes, base32-encoded and shown once in the create response). The platform never stores it. Views that accept it are wrapped in `sensitive_post_parameters`/`sensitive_variables` so Django error reports cannot capture it.
  - **Customer destinations (FR-038)**: in `recipient` mode the workspace admin registers an **export public key** (X25519, generated offline with the shipped `vault_keygen` script, or in the browser with WebCrypto). The platform stores only the public key. Each pushed backup's DEK is wrapped twice: once by the WKEK, so the platform-held copy can still be restored, and once to the customer's public key (ephemeral X25519 ECDH → HKDF-SHA256 → AES-256-GCM key wrap). The customer decrypts with their private key using the standalone `vault_decrypt` script, without contacting support. The platform never holds anything that would let it act as the customer. If no export public key is registered, pushes to customer destinations are refused (`destination_requires_export_key`).
  - Archive authenticity is checked against keys the importer supplies or the platform holds: the WKEK-unwrapped DEK, the passphrase, or the recipient private key. Archives that fail authenticity are rejected. An archive that authenticates under an attacker's own passphrase is still treated as untrusted input, and every import-safety rule (R-12, R-13, R-15, R-16) applies to it regardless.
- **Rationale**: FR-035 to FR-038. The AWS KMS per-workspace key means no single key decrypts all workspaces. The local provider is the best that can be done without an external KMS, and it keeps archive decryption impossible from a DB dump alone. Recipient-mode wrapping meets FR-038 without the platform keeping any customer passphrase.
- **Alternatives considered**:
  - One KMS key with per-workspace encryption context. Cheaper, but the spec explicitly asks for a key specific to the workspace, so it is rejected.
  - Fernet keyed by `SECRET_KEY`, which is how `plane/license/utils/encryption.py` encrypts instance config today. This is a single platform-wide key in plain settings, so it is rejected for archives and also for destination credentials (R-10).
  - Storing a destination passphrase so scheduled pushes can use passphrase mode. This contradicts "the platform MUST NOT keep the passphrase", so it is rejected in favour of recipient public keys.

## R-07 Single manual export per workspace (atomic claim with expiry)

- **Decision**:
  - A PostgreSQL **partial unique constraint** on `VaultExportJob(workspace)` `WHERE trigger='manual' AND status IN ('queued','running') AND deleted_at IS NULL`. Job creation is `INSERT` inside `transaction.atomic()`; an `IntegrityError` maps to `409 export_in_progress`.
  - Workers update `heartbeat_at` at least every 60 s. The beat task `vault_reap_stale_jobs` (every 5 minutes) marks running or queued jobs whose heartbeat (or, for queued jobs, `created_at`) is older than 15 minutes as `failed` with reason `worker_lost`, which releases the constraint.
  - Success, failure and cancel all move the status out of the constrained set in the same `UPDATE`.
- **Rationale**: FR-011 and the edge case "two exports at once". The database does the check-and-claim in one statement, so it is race-free across API pods. The heartbeat makes the claim expire if a worker dies. Scheduled exports are not covered by the constraint, so manual and scheduled runs never block each other (US3-AS5).
- **Alternatives considered**: Redis `SET NX EX`. Atomic, but it adds a second source of truth that can drift from the job row, and Redis eviction can drop the lock. The PRD's get-then-set approach is racy and rejected.

## R-08 Chunked export and soft-delete coverage (codebase finding)

- **Finding**:
  - `SoftDeleteModel.objects` filters `deleted_at IS NULL`, but `all_objects` and raw or `values()` queries built from related managers can bypass it.
  - `FileAsset` has its **own** `is_deleted` boolean in addition to `deleted_at`.
  - `Issue.objects` additionally excludes triage and archived items, while `Issue.issue_objects` and `Issue.all_objects` differ.
  - Children such as `IssueComment`, `IssueReaction`, `CommentReaction`, `IssueLink`, `IssueAttachment`, `IssueActivity`, `IssueSubscriber`, `IssueAssignee`, `IssueLabel`, `CycleIssue`, `ModuleIssue`, `PageLog` and `ProjectPage` are separate rows that can be live while their parent is soft-deleted.
- **Decision**:
  - A declarative **entity registry** (`plane/utils/vault/registry.py`) lists every exported model with its parent chain, for example `IssueComment → issue → project` and `CommentReaction → comment → issue → project`.
  - Every export queryset is built by one function, `live_queryset(entity, workspace_id)`. It starts from `Model.all_objects` (never `objects`, which differs per model), always scopes `workspace_id=…`, and applies `deleted_at__isnull=True` to the record **and to every ancestor in its chain** (for example `issue__deleted_at__isnull=True, issue__project__deleted_at__isnull=True`). For `FileAsset` it also applies `is_deleted=False`.
  - Archived items (`archived_at`) and triage issues **are** exported, because they are live data. Only soft-deleted data is excluded.
  - Chunking iterates by primary key in ordered pages (`id > last_id`, 10k rows per chunk), so memory stays flat. Each chunk is written straight into the encrypting tar stream, which goes to S3 multipart upload (`upload_part`, 64 MiB parts).
  - The job is marked `succeeded` (and becomes downloadable) only after `CompleteMultipartUpload` succeeds. On any failure the multipart upload is aborted, so no partial object exists (FR-012).
  - A parametrized test runs over every registry entry: soft-delete the record, soft-delete only the parent, mark the `FileAsset` `is_deleted`, then assert absence (FR-006, SC-007). A registry-completeness test fails CI if any model in `plane.db.models` that has a `workspace` FK is neither registered nor explicitly listed in `EXCLUDED_MODELS` with a reason (for example `APIToken`, `Webhook`, `WebhookLog`, `Session`, `ExporterHistory`, the Vault models themselves).
- **Rationale**: FR-005, FR-006, FR-012, SC-001 and SC-007. One query builder means one place to get deletion right.
- **Alternatives considered**: Reusing the per-project `porters` serializers. They are issue-only and build their own optimized querysets (the risk PRD §6.7 flags), so they are rejected for Vault.

## R-09 SSRF-guarded egress (codebase finding)

- **Finding**: `plane/utils/url_security.py` already resolves names, pins the connection to the validated IP, disables proxies (`trust_env=False`) and handles redirects manually, and `plane/utils/ip_address.is_blocked_ip` already covers private, loopback, reserved, link-local, multicast, unspecified, CGNAT, NAT64, 6to4, Teredo, IPv4-mapped and site-local ranges. However:
  - (a) `_split_target` accepts `http` and passes embedded `user:pass@` credentials through as Basic auth.
  - (b) `allowed_hosts` skips the block check entirely, and the webhook allow-lists (`WEBHOOK_ALLOWED_IPS/HOSTS`) are shared.
  - (c) `read_capped_body` buffers in memory.
  - (d) `boto3` S3 clients perform their own DNS resolution and are not pinned.
- **Decision**: Add a Vault egress module, `plane/utils/vault/egress.py`, that wraps the existing pinned client:
  1. `validate_vault_url(url)`: requires `https`, no userinfo, no fragment, and a port in `{443}` or the operator allow-list. Hostnames must be IDNA-encodable, and IP literals are allowed only if not blocked.
  2. It uses its **own** allow-list settings, `VAULT_EGRESS_ALLOWED_CIDRS` and `VAULT_EGRESS_ALLOWED_HOSTS` (env only, empty by default, never editable through any workspace API; FR-019). Allowed hosts are still resolved and pinned.
  3. `vault_fetch(method, url, *, stream, follow_redirects=False, max_redirects=3)` calls `pinned_fetch` or `pinned_fetch_following_redirects` after step 1, and re-runs step 1 on every redirect hop. Destinations never follow redirects; a 3xx response is a failure (`destination_redirect_refused`). Restore-from-URL follows up to 3 hops with full re-validation.
  4. `stream_to_file_capped(response, path, max_bytes, deadline)` streams to a temp file and aborts when the size or the wall-clock limit is exceeded. A Celery `time_limit` provides the hard stop.
  5. **S3/GCS/S3-compatible destinations do not use boto3's HTTP stack.** Requests are signed with `botocore.auth.S3SigV4Auth` on a `botocore.awsrequest.AWSRequest` (signing only, no network), then sent through `vault_fetch` (pinned). This covers `PUT Object` for objects up to 5 GiB and `CreateMultipartUpload`/`UploadPart`/`CompleteMultipartUpload`/`AbortMultipartUpload` for larger ones. GCS is supported through its S3-interoperable XML API (`storage.googleapis.com`) using HMAC keys, so all bucket types share one signed, pinned code path. AWS S3 endpoints are also pinned, with no special-casing of `amazonaws.com`.
  6. Validation runs when a destination is saved (`POST`/`PATCH`, which resolves and checks only and never connects) and again at the start of every push (FR-018). The push connects to the IP that was just validated (pinning, FR-017d).
  7. Platform-internal storage (`AWS_S3_ENDPOINT_URL`, MinIO) is operator configuration, not user input. It keeps using the existing `S3Storage` boto3 client and is out of scope for the egress guard.
- **Rationale**: FR-017 to FR-019, US3-AS3/AS4, US6-AS2 and SC-005. This reuses the existing rebinding-resistant client, as the spec requires, rather than building a second one.
- **Alternatives considered**:
  - A custom `botocore` endpoint resolver with a socket-level hook. This is fragile across botocore versions and boto3 still owns DNS, so it is rejected.
  - An egress proxy, such as smokescreen. It is a good defence in depth for Cloud, but self-managed installs cannot be required to run one. It is noted as an optional deployment hardening.

## R-10 Destination credentials (write-only)

- **Decision**: `VaultBackupDestination.credentials_ciphertext` (binary) holds a JSON credential blob wrapped through the KeyProvider with context `purpose=vault-destination-credentials, workspace_id=…`. Serializers declare credential fields as `write_only=True`, and reads return only `has_credentials: true` and `credentials_updated_at`. The model's `__repr__`/`__str__` exclude it. Audit entries record `credentials_changed: true` and never the values. Exports of the workspace (the registry) exclude Vault models entirely, so credentials never leave inside an archive.
- **Rationale**: FR-016 and US3-AS2.
- **Alternatives considered**: `plane/license/utils/encryption.encrypt_data` (Fernet with a key derived from `SECRET_KEY`). See R-06; rejected.

## R-11 Archive upload for import

- **Decision**: Three archive sources:
  - **`upload`**: S3 multipart upload directly from the browser via presigned part URLs. The server creates the upload under a server-generated key `vault/imports/<import_job_id>/archive.plvault`, issues per-part presigned PUT URLs (15-minute expiry, only in that one response, never stored), and completes the upload on request. The size cap (50 GB) is enforced from the parts list and object `HEAD`.
  - **`platform_archive`**: an existing `VaultArchive` ID. Requires admin of the source workspace (FR-003).
  - **`url`**: restore from URL (US6). Fetched through `vault_fetch` into worker scratch, then uploaded to the import key. Rate-limited per R-14.
- **Rationale**: Existing `S3Storage.generate_presigned_post` is limited to 5 GB per POST. Multipart reaches 50 GB. Part URLs are short-lived write URLs for a key that only this import job uses, and they cannot read anything.
- **Alternatives considered**: Streaming the upload through Django. Rejected for the same reason as the download.

## R-12 Hostile archive defences

- **Decision**: Import runs in **two passes** on worker scratch storage (`VAULT_SCRATCH_DIR`, default a tempdir, size-checked against the archive size × 1.1 before starting):
  - **Pass 1 (verify)**:
    - Parse the header and refuse unknown versions.
    - Unwrap the DEK: through the KeyProvider for platform archives, or with the supplied passphrase for portable ones. A wrong key means the AEAD fails and the import is refused (US4-AS4).
    - Stream-decrypt every segment; a tag failure aborts. The decrypted tar goes to scratch.
    - Iterate the tar headers with `tarfile.open(mode="r|")` and validate every member: regular files only (reject `SYMTYPE`, `LNKTYPE`, `CHRTYPE`, `BLKTYPE`, `FIFOTYPE` and GNU or PAX sparse files); the name must match `^(manifest\.json|manifest\.sig|data/[a-z_]+/\d{5}\.jsonl\.gz|files/[0-9a-f]{64})$`, which by construction rules out absolute paths, `..`, backslashes and NUL; no duplicates; member count ≤ `VAULT_MAX_ARCHIVE_ENTRIES` (default 2,000,000).
    - Verify `manifest.sig`, then verify every member's SHA-256 and size against the manifest. Check each gzip member's decompressed size, which must be ≤ the manifest-declared size, overall ≤ 100× the compressed size, and ≤ 50 GB in total. Each `files/<sha>` must hash to its name.
    - Validate the manifest schema version and entity types against the registry, and validate all transform rules and helpers (R-13).
    - Nothing is extracted by name to the filesystem. Members are read through `extractfile()` into bounded readers. `extractall` is never used.
  - **Pass 2 (apply)** only runs if pass 1 fully succeeded (FR-028, FR-034).
- **Rationale**: US5-AS4, the "hostile archive shape" edge case and SC-006.
- **Alternatives considered**: Python 3.12 `tarfile` `data_filter`. It is helpful, but the name allow-list is stricter and also catches duplicates and counts.

## R-13 Transform rule engine

- **Decision**: A purpose-built, data-only engine in `plane/utils/vault/transform/`:
  - Rules and helpers are JSON validated against strict schemas (`additionalProperties: false`, closed `op` enum: `remap`, `rename`, `order`, `template`, `lookup`, `helper`). The schemas are validated with a small hand-written validator, to avoid adding `jsonschema`. See [contracts/transform-dsl.md](./contracts/transform-dsl.md).
  - **Field paths**: dot-separated segments matching `^[a-z][a-z0-9_]{0,63}$`. No leading underscore is allowed (the regex enforces it), and there are no numeric indices or brackets. Paths resolve **only** against the record's exported JSON dict, with nested dicts allowed and lists not traversable. Paths must be in the entity's exported-field allow-list from the registry, which rejects unknown fields (FR-030).
  - **template**: parsed with a custom tokenizer that accepts only literal text, `{{`/`}}` escapes and `{N}` (N ≤ 9). Anything else inside braces (`.`, `[`, `!`, `:`, names) is rejected at validation. Arguments are field paths whose values must be `str|int|float|bool|None`, converted with `str()`. The output is truncated-checked against the target field's `max_length`: it is rejected if exceeded rather than silently truncated (FR-031). `str.format` is never called.
  - **order**: a recursive-descent parser over the tokens `i`, decimal numbers (≤ 15 digits), `+ - * /`, `(` `)` and unary minus. The expression is at most 128 characters and 32 tokens deep, with results bounded to ±1e12 and division by zero treated as an error. The parser builds a tiny AST once per rule, and evaluation walks it. No `eval`, `ast.literal_eval`, `compile` or `simpleeval` (FR-032).
  - **lookup**: reads a field path from the record's own exported data, including nested exported objects such as `state` → `{"name": …}`. It never touches the ORM.
  - **helper**: built-ins `slugify` (Django `slugify`), `now` (UTC ISO timestamp) and `uuid` (uuid4). Custom helpers are lists of the same ops, **excluding** `helper`, so they cannot call other helpers or themselves (FR-033).
  - **Limits** (instance-adjustable): ≤ 200 rules, ≤ 50 helpers, ≤ 20 steps per helper, ≤ 1,000 evaluated steps per record, template output ≤ the target field length, and rule JSON ≤ 256 KiB.
  - Validation of **all** rules happens in pass 1, before any is applied. The error names the rule index and `id`.
- **Rationale**: FR-029 to FR-033 and US5. Closed grammars stop attribute or format-string traversal and code execution.
- **Alternatives considered**:
  - Jinja2 `SandboxedEnvironment`. Too powerful, with a history of sandbox escapes.
  - `simpleeval`. A new dependency, and still more power than needed.
  - `jsonschema`. A new dependency, rejected for a dozen fixed shapes.

## R-14 Rate limiting and quotas

- **Decision**: DRF `SimpleRateThrottle` subclasses in `plane/throttles/vault.py`, following the existing `plane/throttles/asset.py` pattern:
  - `VaultImportUserThrottle`: scope `vault_import_user`, default rate `10/hour`.
  - `VaultImportWorkspaceThrottle`: scope `vault_import_workspace`, default `20/day`, keyed by the target workspace or, for clone, the user.
  - `VaultRestoreUrlUserThrottle`: `5/hour`.
  - `VaultRestoreUrlWorkspaceThrottle`: `10/day`.
  - Rates live in `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`, overridable by env.
  - **Workspace creation limit (codebase finding)**: no per-user workspace creation limit exists in `WorkSpaceViewSet.create`. Clone reuses the same validation (name ≤ 80, slug ≤ 48, `RESTRICTED_WORKSPACE_SLUGS`, `contains_url`) through a shared helper extracted from that view, and is additionally bounded by `VAULT_CLONE_MAX_PER_USER_PER_DAY` (default 5). If a creation limit is added later, it lands in the shared helper and clone inherits it.
- **Rationale**: FR-039 and US6-AS4.
- **Alternatives considered**: Redis counters written by hand. DRF throttles already use the Django cache, which is Redis in this project.

## R-15 Import transactionality and identifier handling

- **Decision**:
  - Pass 2 writes all DB rows inside one `transaction.atomic()` block, with `bulk_create` per entity in dependency order taken from the registry, batch size 1,000.
  - Files are uploaded first to `"<target_workspace_id>/<uuid4>-<sanitized_name>"`, the same layout `FileAsset.get_upload_path` produces, and every key is recorded in `VaultImportJob.staged_object_keys`. If the transaction rolls back, a `finally` block deletes them (`S3Storage.delete_files`). For clone, the new `Workspace` row is created inside the same transaction, so a rollback removes it (FR-027).
  - **ID mapping**: clone remaps every primary key to a fresh `uuid4`. Migrate first queries every archived ID per model with `Model.all_objects.filter(id__in=batch)`, including soft-deleted rows. Any ID that exists at all, whether outside the target or inside it, is a conflict. Under `conflict_policy=remap` (default), it gets a new ID and all foreign keys referencing it are rewritten from the mapping. Under `conflict_policy=fail`, the import stops in pass 1 with a report listing the conflicts. Existing rows are **never** updated, so overwriting is impossible both inside and outside the target (FR-021). The workspace FK of every row is forced to the target, and project FKs are forced to projects created by this import (FR-022).
  - Unique per-workspace values (project `identifier`, workspace `slug`, label names) are de-duplicated with a numeric suffix and reported.
  - Records with a non-null `deleted_at` in the archive are skipped and counted in the report (FR-026).
- **Rationale**: FR-020 to FR-022 and FR-026 to FR-027. A single transaction is the simplest correct "recoverable unit". PostgreSQL handles a 100k-issue transaction fine at this volume, and import of very large archives is expected to be rare (P3).
- **Alternatives considered**:
  - Staging schema with swap. Much more complex.
  - Updating existing rows in the target in place. Ambiguous semantics, and partial overwrite risk.

## R-16 Members, users and roles on import

- **Finding (codebase)**: Plane has fixed roles (Admin 20, Member 15, Guest 5) at workspace and project level, plus `Workspace.owner`. There are no custom roles today. `Account.provider` covers the google, github and gitlab OAuth providers, which are configured per instance. `User.is_email_verified` exists.
- **Decision**:
  - Every archived member becomes a `WorkspaceMemberInvite` (with `token` from the existing invitation flow and the email sent by `workspace_invitation` task) with `role = min(archived_role, importer_role)`. The cap is 20 for an admin importer, and ownership is never transferred.
  - The importer's own email is skipped, since the importer is already an admin.
  - Duplicates within the archive are collapsed (case-insensitive email). Existing active members of the target are skipped for migrate.
  - Matching by SSO subject is used only to find an existing user's verified email for de-duplication. It is used only when `Account.provider` equals the archived provider **and** that provider is enabled on this instance, and the user's `is_email_verified` is true. It never adds anyone directly (FR-024).
  - Project memberships and roles are recorded in the report only. Invitees are added to projects when they accept, via a `pending_project_roles` JSON on a new `VaultImportInviteGrant` row consumed by the existing join flow, capped at the importer's role.
  - Any archived role value that is not in {5, 15, 20}, or that references another workspace, the instance, or ownership, is lowered or dropped and reported (FR-025). The fields custom roles would need are reserved in the report schema for the future Grants model.
  - **User references inside records** (assignees, subscribers, `created_by`, mentions): these resolve to existing **active members of the target workspace** with matching verified emails (migrate only). Otherwise the link is dropped and the original display name is preserved in a `vault_original_actor` field of the record's `external_source` and `external_id` (`external_source="plane_vault"`), where the model has them, and listed in the report. `created_by` falls back to the importer.
- **Rationale**: FR-024, FR-025, US2-AS3 and the "member matching" and "elevated roles" edge cases.

## R-17 Webhooks and notifications

- **Decision**:
  - Add a boolean `vault` column on `Webhook` (like `project`, `issue`, …).
  - New events: `vault_export` (verbs `completed`, `failed`), `vault_backup` (verbs `completed`, `failed`, `push_failed`) and `vault_import` (verbs `completed`, `failed`). These are sent through the existing `webhook_send_task`, which signs with `secret_key`, uses the SSRF-pinned delivery and logs to `WebhookLog`.
  - Payloads are built by a dedicated serializer with an explicit field allow-list, so no storage key, URL, or key material can ever appear. See [contracts/webhook-events.md](./contracts/webhook-events.md).
  - Backup push failures and repeated destination failures also send an email to workspace admins through the existing email task pattern. After 3 consecutive failed pushes the schedule is set to `paused_by_system` with a reason, so failures do not silently pile up.
- **Rationale**: FR-010, US1-AS5, US3-AS6 and the "destination credentials stop working" edge case.

## R-18 Audit log

- **Finding (codebase)**: No general audit-log model exists (`APIActivityLog` is an API-key request log that captures bodies).
- **Decision**:
  - A new append-only `VaultAuditEntry` model holds actor, workspace, action (enum), target type and ID, IP (`get_client_ip`), user agent, a `metadata` JSONB built from an explicit allow-list per action, and a timestamp.
  - A `record_vault_audit()` helper is the only writer. It runs `assert_no_secrets(metadata)`, which rejects keys or values matching `url|signature|credential|secret|key|token|passphrase` and any `X-Amz-` patterns.
  - Admins read it at `GET …/vault/audit/`.
- **Rationale**: FR-009 and US1-AS6.

## R-19 Scheduling and retention

- **Decision**:
  - A single beat task, `vault_dispatch_scheduled_backups`, runs every 5 minutes (added to `plane/celery.py` `beat_schedule`). It selects `VaultBackupSchedule` rows that are enabled with `next_run_at <= now()`, using `select_for_update(skip_locked=True)`, enqueues `vault_run_backup`, and advances `next_run_at`.
  - Recurrence is stored as a constrained, 5-field cron expression limited to the presets `hourly`, `daily@HH:MM`, `weekly@DOW HH:MM` and `monthly@DD HH:MM`, plus a timezone (validated against `pytz`). It is computed with `celery.schedules.crontab`, which is already a dependency.
  - Retention: the beat task `vault_enforce_retention` (daily) deletes `VaultArchive` objects with `kind=backup` and `created_at < now - retention_days`, deleting both the storage object and the row.
  - On workspace deletion, a `post_delete` and soft-delete hook schedules `vault_purge_workspace`. It immediately disables the schedule, and deletes the archives when the workspace is hard-deleted or at the end of retention, whichever comes first.
  - Platform-held backups count toward the workspace storage quota: archive size is reported through the existing storage metadata path.
- **Rationale**: FR-013, FR-014 and the "workspace deleted" and "feature flag off" edge cases.
- **Alternatives considered**: `django_celery_beat` `PeriodicTask` rows per workspace. Thousands of rows that the beat scheduler reloads constantly, so they are rejected in favour of one dispatcher.

## R-20 Performance target (SC-001: 100k issues in < 20 min)

- **Decision**:
  - Keyset pagination, 10k rows per chunk, with `.values()` projections from the registry (no model instantiation) and `orjson`-free stdlib `json` with `separators=(",", ":")`.
  - gzip level 6, streamed into the AEAD stream and then into S3 multipart parts of 64 MiB.
  - Files are copied by streaming `get_object` bodies (`S3Storage`) through the tar writer, with concurrency 4 using a thread pool to prefetch objects.
  - Exports run on a dedicated Celery queue `vault`, so they do not starve existing queues, with `soft_time_limit=6h`.
  - Estimate: about 100k issues plus about 1M child rows is roughly 5M JSON rows at ≥ 20k rows/s, so about 4 minutes of DB time. Typical attachments are about 20 GB at ≥ 50 MB/s, so about 7 minutes. That fits under 20 minutes.
  - A `slow`-marked benchmark test seeds 100k issues and records throughput.
- **Rationale**: SC-001.

## R-21 Frontend

- **Decision**:
  - A new settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/` with tabs for Exports, Backups, Import and Audit. It is registered in `packages/constants/src/settings/workspace.ts` with `access: [EUserWorkspaceRoles.ADMIN]` and hidden unless `instance.config.is_vault_enabled`.
  - A MobX store `apps/web/store/vault.store.ts`, and services `packages/services/src/workspace/vault.service.ts`. Types go in `packages/types/src/vault.ts`, and strings in `packages/i18n/src/locales/*/workspace-settings.json` under `workspace_settings.settings.vault.*` (`en` first, then synced to all locales per the `translate` skill).
  - Primitives come from `@makeplane/propel`, and toasts from `@plane/blocks/toast`.
  - Download is a plain `<a href=…/download/>` navigation, so the redirect is handled by the browser and the URL never enters JS state.
  - The portable passphrase, when generated, is shown once in a modal with a copy button and is not stored in the store.
- **Rationale**: Repo conventions in AGENTS.md. The existing `exports` page is left unchanged (spec assumption).

## R-22 Testing approach

- **Decision**:
  - **Backend**: pytest with `pytest-django`, `factory-boy` and `freezegun`, using the existing markers.
    - `unit`: crypto round trips and tamper detection, tar validator, transform parser fuzz cases, egress validator, including IPv6 and mapped forms with `socket.getaddrinfo` mocked, and DNS rebinding simulated by a resolver that returns different answers per call.
    - `contract`: one file per endpoint under `plane/tests/contract/app/test_vault_*.py`, covering every role (admin, member, guest, other workspace, anonymous), job-ID cross-workspace access, and the "no URL in body/log" assertions with captured logs (`caplog`) and `APIActivityLog` rows.
    - `slow`: the 100k benchmark.
    - Celery tasks run eagerly in tests (`CELERY_TASK_ALWAYS_EAGER`), and S3 is stubbed with an in-memory fake implementing the subset used.
  - **Frontend**: vitest unit tests for the store and service, where packages already use vitest.
- **Rationale**: AGENTS.md says "All features require unit tests, use existing test framework per package". Security acceptance tests (SC-004 to SC-007) map one-to-one to contract and unit suites.
