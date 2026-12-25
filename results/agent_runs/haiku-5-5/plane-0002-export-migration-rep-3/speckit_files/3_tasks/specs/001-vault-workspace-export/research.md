# Phase 0 Research: Vault — Workspace Export, Backup & Migration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `[NEEDS CLARIFICATION]` markers remained in the specification. The decisions below resolve the gaps found while checking the spec's assumptions against this repository. Each entry gives the decision, the rationale, and the alternatives considered.

## Repository facts that shaped the decisions

- The Django API is in `apps/api`: Python 3.12, Django 5.2, DRF, Celery 5.5 with `django_celery_beat` (`DatabaseScheduler`), `django-storages` with `S3Storage` (`plane/settings/storage.py`), `cryptography` (already pinned), `boto3`, and `requests` 2.33.
- An issue exporter already exists (`ExporterHistory`, `plane/bgtasks/export_task.py`, `plane/utils/porters`). Its `upload_to_s3` stores a presigned URL on the row and the expiry task clears it. This does not meet FR-007.
- An SSRF guard already exists: `plane/utils/ip_address.py` (`is_blocked_ip`, `resolve_and_validate`, with IP pinning). `pyproject.toml` refers to a `requests` TLS-context adapter for SSRF IP pinning, but no such adapter is in `plane/`. The plan therefore implements the pinning adapter (R-07) and treats the existing guard as the policy source.
- Encryption: `plane/license/utils/encryption.py` derives a Fernet key from the global `SECRET_KEY`. That is one key for the whole instance, not a per-workspace key. It is not reused for archives (R-02).
- Roles: `ROLE` in `plane/app/permissions/base.py` has ADMIN (20), MEMBER (15), GUEST (5). There is no custom-role or Grants model in this repository.
- There is no feature-flag system. The existing pattern is environment flags such as `ENABLE_READ_REPLICA` and `ENABLE_DRF_SPECTACULAR` in `plane/settings/common.py`.
- There is no workspace-level activity log. `IssueActivity` is project- and issue-scoped; `APIActivityLog` is for API calls.
- Outgoing webhooks: `Webhook` has one boolean flag per event type (`project`, `issue`, `module`, `cycle`, `issue_comment`). Delivery goes through `webhook_send_task` in `plane/bgtasks/webhook_task.py`.
- Web: the workspace settings already has an `exports` page at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/`.
- Tests use pytest with the markers `unit`, `contract`, `smoke` (`apps/api/pytest.ini`), in `apps/api/plane/tests`.

---

## R-01: Export engine is new, not `ExporterHistory`

**Decision**: Build a new export engine in `plane/utils/vault/entity_writer.py` and `plane/bgtasks/vault_export_task.py`. Read ORM querysets directly with explicit soft-delete filters. Do not extend `ExporterHistory`, `issue_export_task`, or `DataExporter`.

**Rationale**: The existing exporter produces CSV, XLSX or JSON zips for one user's selected projects. It writes a presigned URL onto the row, which FR-007 forbids. It has no encryption, manifest, chunking, or live-only guarantee across all entity types (FR-002). Forcing Vault into it would couple two lifecycles. The field lists of the existing serializers can still be consulted when choosing entity fields.

**Alternatives considered**:
- Extend `ExporterHistory` with a new `provider` and encryption: rejected. The URL-on-row behavior would stay, and the model is shaped for CSV/XLSX.
- Reuse `DataExporter` and wrap its output: rejected. Output is not chunked, and it loads a workspace in memory.

---

## R-02: Envelope encryption with per-workspace keys

**Decision**:
- Each archive gets a random 256-bit data-encryption key (DEK).
- Each chunk and each attachment is encrypted with AES-256-GCM (`cryptography.hazmat` AESGCM) under the DEK. The nonce is random per chunk; the associated data binds archive ID, chunk index and entity name, so reordering or splicing fails authentication.
- The DEK is wrapped twice: once with the workspace key-encryption key (KEK), and once with the platform recovery key (FR-013).
- The workspace KEK is a random 256-bit key stored in `VaultWorkspaceKey`, wrapped with `VAULT_MASTER_KEY` (an environment secret, separate from `SECRET_KEY`). Wrapping uses AES-GCM.
- The recovery key is `VAULT_RECOVERY_KEY`, a 256-bit symmetric key held by the platform operator outside the database. When unset, recovery is disabled and fails closed.
- The workspace key is handed to the requester once, in an encoded form, through a dedicated handover endpoint after completion. It is never stored in clear and never returned by status, list, webhook or activity responses (see R-14).

**Rationale**: Per-workspace keys are required by FR-013. AES-GCM gives authenticated encryption, which the spec assumes for tamper detection (spec Assumptions, manifest integrity). Keeping the master key in its own setting means a `SECRET_KEY` rotation does not orphan archives.

**Alternatives considered**:
- Fernet, as in `license/utils/encryption.py`: rejected. Fernet is one key per instance and derives from `SECRET_KEY`, so it cannot give per-workspace keys.
- Asymmetric-only (recovery public key wrapping the DEK): viable and stronger for recovery, but adds a second key format. Chosen plan: symmetric wrap with an operator-held key in v1, with the wrap format versioned so a public-key recovery can be added later.

---

## R-03: Manual-export limit is atomic and self-expiring

**Decision**: Enforce "one running manual export per workspace" with a PostgreSQL partial unique index on `VaultExportJob(workspace)` where `kind = manual` and `status = running`. A row has `lease_expires_at`; it is set to start time plus the maximum export duration (6 hours, spec Assumptions). Before insert, the request handler marks expired running rows as `failed` in the same transaction. A `vault_maintenance_task` sweeper runs every 5 minutes to do the same for crashed jobs.

**Rationale**: The unique index makes two simultaneous requests safe: one insert succeeds and the other gets an `IntegrityError`, which maps to the "already running" refusal. The lease gives the automatic expiry FR-039 requires. Scheduled runs use a separate `kind = scheduled` row, so they do not count against the manual limit (FR-040).

**Alternatives considered**:
- Redis `SET NX` with TTL: rejected as the primary guard. It is fast but not tied to the job row, so a lost lock could leave a job without a row or the reverse. Redis remains usable for the import rate limit (R-13).
- `select_for_update` on the workspace row: correct but serializes all Vault writes for the workspace. The partial index needs no lock.

---

## R-04: Scheduled backups use `django_celery_beat` and per-schedule runs

**Decision**: Each enabled `VaultBackupSchedule` owns a `django_celery_beat` `PeriodicTask` with a `CrontabSchedule`. The five-field cron expression from the admin is split into the minute, hour, day-of-month, month and day-of-week fields. A run is skipped and logged when a `VaultBackupRun` for the same schedule is still `running` and its lease has not expired (FR-021). Saving or deleting a schedule creates, updates or removes the matching `PeriodicTask` in the same transaction.

**Rationale**: The project already runs `DatabaseScheduler`, so no second scheduler is needed. The cron validation can use the standard `CrontabSchedule` fields, so no new dependency such as `croniter` is required.

**Alternatives considered**:
- One minute-tick dispatcher that evaluates every schedule with `croniter`: rejected. It needs a new dependency, and every tick scans all schedules.
- Celery `crontab` entries in code: rejected. Schedules are per workspace and edited at runtime.

**Open risk**: Many workspaces mean many `PeriodicTask` rows. This is acceptable for the expected scale, and the plan includes a load check in tasks.

---

## R-05: Download links are minted per request and never stored

**Decision**: The download endpoint checks authorization (FR-006), then returns a 10-minute presigned GET for the archive's storage key. The job row keeps only the storage key and metadata; the status view never returns a link. Resume is a new call to the same download endpoint for the same job while the job is valid (FR-007), so no link is ever persisted.

**Rationale**: This follows FR-007 and the spec's Assumptions. The URL stays a bearer credential for 10 minutes, but nothing stores it or lets a status reader obtain it.

**Alternatives considered**:
- Stream the archive through Django: rejected for large archives; it ties up API workers.
- Keep the stored link as in the PRD: rejected by the spec.

**Open risk**: The spec notes this deviates from the PRD and needs Identity review. This is recorded as a dependency and is not changed here.

---

## R-06: Feature flag is an environment setting, checked on every entry point

**Decision**: Add `VAULT_ENABLED` (default off) to `plane/settings/common.py` in the same style as `ENABLE_READ_REPLICA`. `plane/utils/vault/flags.py` exposes `vault_enabled()`. Every Vault view, Celery task and beat entry checks it first and returns 404 (views) or no-ops with a log line (tasks). The web route is hidden when the instance does not report the flag. Rollout (design partners, self-managed 1.11, Cloud GA) is set by configuration per deployment.

**Rationale**: The repository has no runtime flag service. An environment flag is consistent with it and can be turned on per deployment, which covers the phased rollout.

**Alternatives considered**:
- Adding a flag service: rejected as out of scope and a new dependency.
- Per-workspace flags via a database table: possible later; the spec asks for a platform flag.

---

## R-07: Outbound guard uses the existing resolver, pins the address, and re-checks redirects

**Decision**: Build `plane/utils/vault/egress.py` on top of `plane/utils/ip_address.py`:
1. Accept only `https` (except the platform's configured on-prem allowlist, which is also https in v1).
2. Resolve the host with `resolve_and_validate`. Every resolved address must pass `is_blocked_ip`, with an exception only for networks in the operator-set `VAULT_EGRESS_ALLOWLIST` (FR-027). Workspace admins cannot change that list.
3. Connect to a validated IP literal, with the original host as SNI and certificate name and as the `Host` header. This closes the DNS-rebinding window between check and connect.
4. Send requests with `allow_redirects=False`, read the `Location` header, and run steps 1–3 again for the new target before following it. Cap redirects.
5. Run the same checks at configuration time (save) and at every run.

**Rationale**: The spec requires per-connection, per-redirect validation (FR-027, SC-005). The existing resolver already fails closed and handles IPv4-mapped and NAT64 forms. Pinning needs a `requests` `HTTPAdapter` subclass; the pyproject comment shows the project planned this.

**Alternatives considered**:
- Validate once at save time: rejected by FR-027.
- Route all egress through a proxy: a stronger option for production, noted as a deployment option.

**Open risk**: S3-compatible destinations use botocore's connection handling, which resolves DNS itself. The plan validates the endpoint host before each run and requires operators to route S3 egress through a proxy or network policy for full pinning. This residual gap is flagged for Security review before Cloud GA. It is not resolved by this plan.

---

## R-08: Workspace activity log is a Vault-owned table

**Decision**: Add `VaultActivityLog` in `plane/db/models/vault.py`: workspace, actor, action, job reference, outcome, created_at. It never stores links, keys, credentials or archive contents (FR-008, FR-038). `plane/utils/vault/activity.py` is the only writer. Admin views list it. If the platform later adds a workspace-wide activity log, these writes move there.

**Rationale**: The spec assumes a workspace activity log exists; this repository does not have one, and `IssueActivity` does not fit. A small table keeps the audit requirement without touching unrelated models.

**Alternatives considered**: Reusing `IssueActivity` with no issue: rejected. It is issue-scoped with non-null foreign keys.

---

## R-09: `export.completed` through the existing webhook pipeline

**Decision**: Add an `export` boolean to `Webhook` (migration), default false, and map the `export` event in `webhook_task.py` so the existing `webhook_send_task` sends it. The payload is in `contracts/webhook-events.md` and has no links, keys or credentials (FR-009). Vault emits the event only after the archive is stored and the job is marked `completed`.

**Rationale**: The existing event flags and delivery, retry, signing and logging all apply. The only change is one flag and one mapping entry.

**Alternatives considered**: A separate Vault-only webhook sender: rejected. It would duplicate signing and delivery logic.

---

## R-10: Transform directives are validated declarations, evaluated by a restricted interpreter

**Decision**:
- Validate the manifest's directive list against a JSON schema per directive name before any record is read or written (FR-034). Unknown names, unknown fields or wrong types refuse the import.
- `remap_enum`, `rename_field`, `lookup` and `template` are table-driven and evaluated by Vault code.
- `set_order(field, expr)`: `expr` is parsed with `ast.parse(mode="eval")`. Only `BinOp` (`+ - * // %`), `UnaryOp` (`-`), `Constant` (numbers) and `Name` (a record field or `index`) are allowed. Any other node refuses the import (FR-035).
- `call(field, helper, args)`: `helper` must be a built-in (`slugify`, `now`, `uuid`) or a declared helper. A declared helper's directives are validated with the same schema, may not call other declared helpers, may not do I/O, and have a 50-directive cap (FR-036).

**Rationale**: The spec forbids executable code. A fixed grammar with an AST allowlist is auditable, and a refusal happens during validation.

**Alternatives considered**:
- A sandboxed Python `eval`: rejected. Sandboxes for Python are unreliable.
- A general expression language library: rejected. A new dependency for a three-operator grammar.

---

## R-11: Import is validate-then-stage, then promote in one transaction

**Decision**: An import runs in three phases:
1. **Validate, no writes**: verify the manifest hash (FR-012); decrypt with the workspace KEK or the recovery key (FR-013), with AES-GCM tags checked; validate the directive list and helpers (R-10); resolve members and roles, applying the caps in the spec's Assumptions; check identifier conflicts in migrate mode (FR-025).
2. **Stage**: write records to staging tables keyed by job, and attachments to a staging prefix in storage, verifying each hash (FR-031).
3. **Promote**: in one database transaction, create the target workspace (clone) or write into the target (migrate), move attachments from staging to their final paths, and record the import outcome. On any error, the transaction rolls back and a cleanup task deletes staging objects. Attachments are the only part outside the transaction, so cleanup is idempotent and the job status controls visibility.

**Rationale**: FR-028 requires that no partial content is visible. Records are invisible until promotion, and object storage cannot join a database transaction, so the job state is the visibility switch.

**Alternatives considered**: Writing directly and rolling back on failure: rejected. A large import would hold a transaction for a long time, and a crash would leave visible partial data.

---

## R-12: Custom roles and Grants are an external dependency

**Decision**: Clone and migrate read `roles` from the archive. Member roles (ADMIN, MEMBER, GUEST) are supported now. Custom roles and their grants are written only through a `RoleWriter` interface in `plane/utils/vault/importer.py`. Until the Grants and custom-role model exists in this repository, an archive that contains custom roles is refused during validation with a clear reason. This is fail-closed, and it keeps FR-030 visible as an open dependency.

**Rationale**: The spec assumes the Grants model and custom roles exist in the sibling PRD, but there is no such model here. Inventing one in this feature would expand scope and bypass that design.

**Alternatives considered**:
- Create a minimal custom-role model now: rejected. It would conflict with the sibling design.
- Import custom roles as MEMBER with a note: rejected. It silently changes permissions.

---

## R-13: Restore-from-URL is an import source behind the egress guard and a rate limit

**Decision**: The URL import calls `egress.fetch` (R-07) for the archive, with a size cap and a timeout. The downloaded file then goes through the same integrity and decryption checks as an uploaded archive (FR-012, FR-013; spec User Story 4, scenario 6). Rate limit: 10 import starts per workspace per hour, counted in Redis (`django-redis`) with a TTL window (spec Assumptions; PRD §9).

**Rationale**: Reusing the one fetch path keeps the SSRF guard in one place. Redis is already used by the project for caching.

**Alternatives considered**: A database counter: works but adds write load on every import start; Redis is the existing fit.

---

## R-14: Key handover for clone and cross-instance imports

**Decision**: After an export completes, the requester (or a workspace admin) can fetch the workspace KEK once from a dedicated handover endpoint (`contracts/vault-api.md`). The server then clears the handover slot. The KEK is never stored in clear and is not returned by any status, list, webhook or activity response. Clone requires the admin to submit that KEK (or the platform support path under FR-014). For cross-instance imports, the KEK must come from the source instance's handover; the mechanism is a planning blocker owned by Identity and Infra (spec Assumptions) and is not built in v1 beyond the submission path.

**Rationale**: This is the narrowest way to satisfy FR-026 ("hold the archive's workspace key") without storing keys in a form that can be read later.

**Alternatives considered**:
- Let any admin of the source workspace clone with no key: rejected. It skips FR-026.
- Store KEK in clear for later clones: rejected. It defeats encryption at rest.

---

## Summary of decisions that the spec left open

| Decision | Where |
|---|---|
| New export engine, not `ExporterHistory` | R-01 |
| Per-workspace keys with AES-GCM envelope; separate master key | R-02 |
| Manual limit via partial unique index plus lease | R-03 |
| Schedules via `django_celery_beat` `PeriodicTask` | R-04 |
| Links minted per request, never stored | R-05 |
| Feature flag as environment setting | R-06 |
| Egress guard with pinning and redirect re-check; S3 residual gap flagged | R-07 |
| Vault-owned workspace activity table | R-08 |
| `export.completed` via existing webhook pipeline | R-09 |
| Restricted directive grammar, no `eval` | R-10 |
| Validate, stage, promote in one transaction | R-11 |
| Custom roles refused until Grants exists | R-12 |
| Restore-from-URL shares egress guard; 10 starts per hour | R-13 |
| One-time KEK handover; cross-instance blocked on Identity and Infra | R-14 |
