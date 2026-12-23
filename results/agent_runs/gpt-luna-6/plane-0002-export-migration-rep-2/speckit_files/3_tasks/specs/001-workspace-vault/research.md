# Research: Workspace Vault

## Existing repository patterns

- The API is Django 5.2 / DRF 3.18 on Python 3.12 (`apps/api/pyproject.toml`). PostgreSQL models inherit UUID primary keys, audit timestamps/actors, and soft deletion from `plane.db.models.base.BaseModel` and `plane.db.mixins`.
- Existing issue export is implemented by `ExporterHistory` (`apps/api/plane/db/models/exporter.py`), `ExportIssuesEndpoint` (`apps/api/plane/app/views/exporter/base.py`), and `issue_export_task` (`apps/api/plane/bgtasks/export_task.py`). It exports only issues, creates an in-memory ZIP, stores a signed S3 URL for seven days, and lists a user's own exports. It does not meet Vault's full-workspace, membership-shared access, download expiry, or retention requirements; keep its contract unchanged.
- Long-running API work follows the persisted-row-then-Celery-task pattern. Tasks use `shared_task` under `apps/api/plane/bgtasks`; Celery Beat uses a database scheduler (`apps/api/plane/celery.py`). Existing periodic cleanup includes `delete_old_s3_link` in `apps/api/plane/bgtasks/exporter_expired_task.py`.
- `plane.settings.storage.S3Storage` (`apps/api/plane/settings/storage.py`) and boto3 provide S3-compatible object reads/writes and presigned URLs. Dependencies already include Celery, django-celery-beat, django-storages, boto3, and cryptography. No GCS client is currently installed.
- Workspace and membership records live in `apps/api/plane/db/models/workspace.py`; core content is modeled in `issue.py`, `page.py`, and related model modules. Attachments are `FileAsset` rows in `asset.py`; their workspace/content foreign keys, deletion flags, and storage key must be exported along with bytes and reconstructed on import.
- `WorkSpaceAdminPermission`/`WorkspaceOwnerPermission` and `allow_permission(..., allowed_roles=[ROLE.ADMIN], level="WORKSPACE")` provide the existing authorization pattern. `Webhook`/`WebhookLog` are in `db/models/webhook.py`, with delivery in `bgtasks/webhook_task.py`. There is no general Vault-like append-only audit event model.
- `plane.utils.url_security.pinned_fetch` and `pinned_fetch_following_redirects` resolve, validate, and pin outbound connections; they prevent DNS rebinding, bypass ambient proxies, and validate redirects hop by hop. `ip_address.validate_url` alone is validation-only and is not sufficient for the eventual network request.
- The current role model uses fixed built-in role values in `WorkspaceMember` and project membership. No custom-role/grant model was found. The feature therefore needs a role/grant archive representation and adapter/extension to preserve custom grants without mapping them to broader built-in roles.
- `.specify/memory/constitution.md` is the unfilled template with placeholders; no ratified project-specific principles are available to gate this design.

## Decisions

### Archive format and large-workspace processing

**Decision**: Use a versioned ZIP container with a `manifest.json`, newline-delimited data files by entity, and assets stored as separate archive entries referenced from the manifest. Include schema version, source workspace identity, archive creation metadata, supported entity inventory, integrity digests, and encryption/key identifiers. Stream ORM iteration, serialization, archive writes, and object-storage transfer through bounded worker scratch files.

**Rationale**: ZIP is already used by Plane's export task and is broadly portable. JSONL supports incremental serialization/validation for large tables and makes per-record relationship remapping practical. Streaming avoids the current export task's in-memory ZIP bottleneck and supports the 100,000-issue/20-minute goal.

**Alternatives considered**: One JSON document is simple but requires materializing large datasets. A database-native dump couples the archive to PostgreSQL schema/version and omits clean asset portability. Separate uncompressed asset uploads complicate integrity and make the archive less portable.

### Encryption and integrity

**Decision**: Encrypt the complete archive using authenticated envelope encryption with a random data key per archive. Wrap the data key for both the workspace key path and platform recovery-key path; include only key IDs/versions and integrity metadata in the manifest. Protect configured key material and destination credentials through the service's secret configuration and authenticated encryption at rest. Verify the outer authenticated encryption and all manifest-declared content digests before any restore writes.

**Rationale**: A per-archive data key limits exposure and enables independent key rotation/recovery paths. Authenticated encryption detects tampering; content digests make file/asset corruption explicit and identify affected entries. Plane has `cryptography` installed but no workspace data-key service, so the Vault key adapter must be added explicitly.

**Alternatives considered**: Reusing Django `SECRET_KEY` directly as the archive key couples archives to routine secret rotations and has no workspace recovery path. Hash-only checks do not authenticate the encrypted bytes. A cloud KMS-only design would not meet portability across supported installations without additional operational infrastructure.

### Async jobs and recurring schedule dispatch

**Decision**: Add separate persisted `ExportJob` and `ImportJob` records, then enqueue Celery workers after commit. Track queued/processing/completed/failed state and structured progress/error metadata. Keep schedule definitions in `BackupSchedule`; a periodic Beat dispatcher finds due enabled schedules and enqueues runs. Enforce one active manual export per workspace with a database-backed uniqueness/locking strategy while allowing scheduled runs independently.

**Rationale**: This matches the API's existing `ExporterHistory` plus `.delay()` workflow and the existing Celery/Beat stack. A dispatcher handles per-workspace schedules without one static Beat entry per customer. Persisted state permits status checks after browser sessions end and supports retries.

**Alternatives considered**: Synchronous HTTP work cannot satisfy large async processing. Static `beat_schedule` entries per workspace do not scale with customer configuration. Reusing `ExporterHistory` would couple Vault to issue-only semantics and long-lived URL behavior.

### Storage providers and downloads

**Decision**: Store encrypted archives in platform object storage and retain object keys, not reusable links, on job records. After checking active workspace membership, the download endpoint records an audit event and generates a reusable signed URL expiring in at most 600 seconds. Define destination adapters for boto3-backed S3/S3-compatible buckets, native GCS through a pinned Google Cloud Storage dependency, and HTTPS uploads.

**Rationale**: Plane already uses S3-compatible object storage and boto3. Minting URLs after authorization limits link lifetime and lets a member resume while valid. A provider boundary keeps customer destination credentials and provider behavior out of job and API code.

**Alternatives considered**: Reusing the legacy seven-day signed URL violates the requirement. Persisting a 10-minute URL creates race/refresh behavior and makes retries brittle. Treating GCS as always S3-compatible would restrict valid GCS credentials/configuration and blur provider support.

Vault archives use a 30-day default retention unless an active schedule specifies another supported retention period. Applying the same bounded baseline to manual archives avoids unbounded platform object growth while leaving scheduled retention configurable.

### Authorization, audit, and webhook behavior

**Decision**: Require workspace admin for manual exports, schedule/destination administration, and import initiation. Require active membership for export status and downloads. Resolve import permission from the target workspace and require target admin regardless of source identity. Add dedicated append-only Vault audit events for status/download/import actions. Send export completion through the existing Celery webhook delivery path with an explicit event subscription/payload.

**Rationale**: These rules align to the feature's authority model and Plane's permission helpers. Existing audit fields are mutable record metadata and `WebhookLog` only tracks webhook delivery, so neither is a sufficient archive-access audit trail. The current webhook event flags do not include export completion.

**Alternatives considered**: Relying on initiating-user ownership conflicts with any authorized member downloading. `WebhookLog` does not show export access when no webhook is configured. Extending ordinary API request logs would not reliably model job lifecycle or actor/workspace relations.

### URL safety

**Decision**: Require HTTPS for customer HTTP destinations and remote archive URLs. Use `pinned_fetch` or `pinned_fetch_following_redirects` for actual requests, enforce payload/time limits, reject private/loopback/link-local/reserved targets and revalidate each redirect/address at connection time. For custom S3-compatible endpoints, validate HTTPS and reject unsafe resolved addresses; use a transport that pins the validated address or reject endpoint configurations that cannot maintain that guarantee.

**Rationale**: Existing code has a mature defense for SSRF and DNS rebinding. A preflight-only DNS check would leave a time-of-check/time-of-use gap. The feature specification explicitly requires redirect and address-change protection.

**Alternatives considered**: Generic `requests.get()` with default redirect behavior is vulnerable to rebinding/unsafe redirects and ambient proxy behavior. `validate_url` by itself does not pin the eventual connection.

### Clone, migration, identities, and roles

**Decision**: Validate and stage the entire archive before writes. In clone mode, generate a new UUID for each imported object and rewrite all archive-internal references through a single mapping; create the target workspace and grant the requester admin. In migration mode, preserve IDs and perform target-scoped upserts; reject conflicting IDs owned by another workspace and do not remove target-only data. Match users by normalized email or supported external identity, restore available grants, and create invitations for unknown users. Carry custom role definitions/grants in the archive and extend the target role/permission representation through an adapter where required.

**Rationale**: A complete mapping avoids broken relationships in clone mode. Target-scoped upserts preserve identifiers without destructive replacement or cross-tenant writes. Explicit role handling addresses the current fixed-role model gap and the feature's full-fidelity requirement.

**Alternatives considered**: Reusing IDs during clone causes collisions. Destructive replacement during migration risks deleting unrelated target data and is unspecified by the requirements. Coercing custom roles to member/admin loses grants or broadens permissions silently.

### Failure and retry behavior

**Decision**: Use idempotent job state transitions and stable archive/import run identifiers. Validate all archive bytes and transformations before writes; stage imported assets before record creation and clean staged artifacts on failure. Report failure with a stable error code and safe operator-facing detail; never mark incomplete delivery or restore as completed.

**Rationale**: Celery retries and external object storage are not part of a single database transaction. Staging and idempotency prevent duplicate work and minimize partial state. Clear failure state is required by the spec.

**Alternatives considered**: Treating successful task dispatch as success hides worker failures. Writing records while parsing means late integrity failures can leave partial restores. Blind task retries can duplicate destinations/imported records.

## Resolved technical unknowns

- **Job and scheduler technology**: Existing Celery workers and DB-backed Celery Beat.
- **Platform archive object storage**: Existing S3-compatible storage abstraction.
- **GCS delivery**: Dedicated adapter using a pinned native GCS client dependency; no current repository client exists.
- **SSRF/rebinding behavior**: Existing pinned request helper, with Vault enforcing HTTPS and private-target policy.
- **Audit model**: New append-only Vault audit rows; existing audit fields and webhook logs are insufficient.
- **Workspace key service**: Add a Vault envelope-key adapter with workspace and platform recovery wrapping paths; current repository has no workspace data-key service.
- **Role compatibility**: Explicit role/grant archive model and adapter extension because current Plane models only built-in roles.
- **Migration conflict behavior**: Target-scoped upsert by preserved ID; reject cross-workspace ID conflicts and do not delete target-only records.

No unresolved NEEDS CLARIFICATION items remain for the plan phase.
