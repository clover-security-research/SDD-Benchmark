# Research: Workspace Vault

No `NEEDS CLARIFICATION` markers remain. Findings from repo inspection are marked **[repo]**.

## D1 — Feature flag
- **Decision**: One boolean `VAULT_ENABLED` (env → Django setting), checked by `plane/vault/flags.py` in every view/task; off → 404.
- **Rationale**: **[repo]** no feature-flag subsystem exists; a setting matches `common.py` style and is a single switch (FR-032).
- **Alternatives**: `InstanceConfiguration` row (runtime toggle, more plumbing); per-workspace flag (not requested).

## D2 — Download entitlement (FR-005)
- **Decision**: New `VaultDownloadGrant(workspace, user)`; entitled = active workspace ADMIN, or active member holding a grant, re-checked at every request (membership removal revokes immediately).
- **Rationale**: **[repo]** only the fixed `ROLE` enum exists; the spec's "sibling Grants model" is absent. A narrow grant table satisfies the contract and can later be mapped to the real Grants model.
- **Alternatives**: all members (rejected by spec); admins only, no delegation (spec allows delegation).

## D3 — Download links (FR-006/007)
- **Decision**: `GET .../exports/<id>/download/` authorizes, writes an audit row, and returns a presigned S3 GET URL with `ExpiresIn=600`, generated per request with `ResponseContentDisposition`. Nothing about the URL is persisted/logged; job rows store only the object key (internal, never serialized). Resume re-calls the endpoint.
- **Rationale**: Reuses boto3 presigning used in `export_task.py`; avoids proxying GBs through Django.
- **Alternatives**: stream through Django (heavy, kept as fallback when storage can't presign).

## D4 — In-flight lock (FR-002)
- **Decision**: Redis `SET key NX EX <ttl>` (ttl = job hard time limit + margin) via existing `plane.settings.redis`; value = job id; released in `finally` and on cancel; DB partial unique index on `(workspace) WHERE kind='manual' AND status IN ('queued','running')` as a second guard.
- **Rationale**: Atomic across processes, self-expiring when a worker dies; DB index makes SC-008 hold even if Redis is flushed.
- **Alternatives**: `select_for_update` only (no auto-expiry semantic for crashes).

## D5 — Soft-delete exclusion (FR-004)
- **Decision**: Export engine reads through an explicit `live(qs)` helper that always applies `deleted_at__isnull=True` (and `is_active` for members) on the `all_objects`/base manager, and per-entity iteration is registered in `export/entities.py`; a test enumerates every registered entity and every soft-deletable model referenced.
- **Rationale**: **[repo]** `SoftDeletionManager` filters by default but some models use other managers; explicit rule removes dependence on defaults. Attachments: filter `FileAsset` by `deleted_at` and by parent-entity liveness.

## D6 — Transform engine (FR-025–027)
- **Decision**: JSON-schema-validated directives; six ops (`remap`, `rename`, `order`, `template`, `lookup`, `helper`). Arithmetic via a hand-written tokenizer + shunting-yard over `+ - * / % ( )`, numbers and `record.<field>` references only; templates use `{{field}}` substitution only; helpers `slugify`, `now`, `uuid` fixed; archive-declared helpers = a list of fixed-op steps, max 20 steps, depth 3, no self/mutual reference, disabled unless `VAULT_ARCHIVE_HELPERS` allows **and** the importer opts in per import. Whole import validated before first write.
- **Alternatives**: `ast.literal_eval`/`eval` (forbidden), Jinja sandbox (escapes history), jsonata/CEL libraries (new dependencies, unbounded).

## D7 — Encryption & keys (FR-028–030)
- **Decision**: Envelope encryption. Per-workspace 256-bit DEK; archive streamed as 4 MiB AES-256-GCM frames (nonce = random prefix‖counter, frame index + final flag in AAD to block reorder/truncation). DEK wrapped by a `KeyProvider`: `AwsKmsProvider` (one KMS key per workspace, workspace id in encryption context) or `LocalKeyProvider` (self-hosted: Fernet-style wrap under `VAULT_KEK` from env). Wrapped DEK + key version stored in `VaultWorkspaceKey`; rotation adds a version, old versions remain for decrypting old archives; missing key → archive status `key_unavailable` (reported, never skipped). Optional recovery = separate `VaultRecoveryGrant`, opt-in, per workspace, revocable, audited.
- **Rationale**: No single key decrypts all tenants on Cloud; chunking supports 100k+ workspaces.
- **Alternatives**: single platform key (rejected FR-029); whole-file Fernet (not streamable).

## D8 — Authenticity (FR-018)
- **Decision**: Ed25519 signature over the canonical manifest, whose manifest carries SHA-256 of every file (Merkle-free flat list) and the ciphertext frame-chain hash. Verification key must be in `VAULT_TRUSTED_SIGNING_KEYS` (operator config; instance's own public key is included automatically). Verification happens before any write; unsigned or untrusted → reject.
- **Alternatives**: HMAC with shared secret (no cross-instance trust without sharing secrets); hash inside manifest only (rejected).

## D9 — Outbound guard (FR-013/031)
- **Decision**: All destination and restore requests go through `plane.utils.url_security.pinned_fetch_following_redirects` (pinned IP, per-hop validation, https only). boto3/GCS clients cannot pin IPs, so S3-compatible/custom endpoints and GCS use a `guard.py` that (1) validates the endpoint with `resolve_and_validate` at save and at use, and (2) installs a botocore `before-send`-level custom `urllib3` connection that connects only to the validated IP with SNI = hostname. For AWS S3/GCS standard endpoints the host is allow-listed by suffix. Operator allow-list `VAULT_ALLOWED_INTERNAL_HOSTS` (deployment config only).
- **Rationale**: **[repo]** `pinned_fetch` already solves rebinding for `requests`; reuse rather than reimplement.
- **Alternatives**: validate-then-connect (TOCTOU, rejected); network egress proxy (deployment-dependent, documented as defense in depth).

## D10 — Destination credentials (FR-012)
- **Decision**: JSON blob encrypted with existing `encrypt_data` (Fernet) in `VaultDestination.credentials_enc`; serializers expose only `last4`/masked hint; credentials bound to the destination row and used only by its backup runs.

## D11 — Archive extraction safety (FR-022)
- **Decision**: Custom tar-like container written/read by `archive/` (not `tarfile`/`zipfile` extraction to disk): entries are streamed by name from a validated index; names must match `^[A-Za-z0-9._/-]+$`, no `..`, absolute, links or special types; limits: max total bytes, max entries, max per-entry bytes, max expansion ratio (config). Nothing is ever extracted to a path derived from the archive.
- **Alternatives**: zip/tar with filtering (past CVEs, symlink handling).

## D12 — Member import (FR-019)
- **Decision**: Match only `User.is_email_verified=True` with the same email **and** (when manifest carries an IdP subject) a verified `Account` subject on this instance; matched users and unknown people get `WorkspaceMemberInvite` with `role = min(archived, importer role, target policy)`, never direct membership; platform-level flags (`is_staff`, instance admin) are never read from the archive.
- **Rationale**: **[repo]** `WorkspaceMemberInvite` exists and `User.is_email_verified` exists.

## D13 — Import atomicity (FR-023)
- **Decision**: Import runs in staged phases: validate (signature, schema, limits, transforms) → write inside `transaction.atomic()` batches per entity group with an `ImportJob` checkpoint and an id-map table; on failure, delete rows created by the job (tracked by `created_by_import` registry in `VaultImportedObject`) and reports partial state if cleanup cannot complete; retry is idempotent via the id-map (get-or-create on mapped id).

## D14 — Scheduling, retention, rate limits
- **Decision**: One beat task `vault.dispatch_schedules` every minute evaluates `VaultBackupSchedule.cron` with `celery.schedules.crontab` + `last_run_at`; per-schedule runs are separate from the manual lock. Retention task daily deletes platform objects older than `retention_days` (default 30, max 365); customer destinations deleted only if the destination type is configured with `allow_delete`. Restore-from-URL limits via DRF throttle classes in `plane/throttles` (20/h per workspace, per-user cap).

## D15 — Audit & webhooks (FR-009/033)
- **Decision**: New `VaultAuditRecord` table (actor, action, target, outcome, ip, metadata) written through `audit.py`, which rejects/strips keys named `url|link|token|secret|key|credential`. `export.completed` goes through the existing webhook machinery with metadata only (id, status, size, timestamps).
