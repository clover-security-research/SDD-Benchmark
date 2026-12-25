# Implementation Plan: Workspace Vault — Export, Backup & Migration

**Branch**: `001-workspace-vault-export` (Spec Kit name; no git branch is checked out in this worktree) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault-export/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 output: [research.md](./research.md). Phase 1 output: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Summary

Vault is a workspace-scoped data service in the Plane API (`apps/api`, Django 5.2 + DRF + Celery) with five capabilities: (1) full-workspace export into a single encrypted, checksummed archive; (2) scheduled backups with retention and optional push to a customer-owned destination; (3) clone of an archive into a new workspace; (4) migrate of an archive into an existing, empty-for-its-entity-types target; (5) restore from an HTTPS URL, including cross-instance archives supplied with a per-import key.

Technical approach, grounded in the existing repository:

- **Export and archive**: a Celery task runs each export inside one `REPEATABLE READ`, read-only database transaction so the job sees a single point in time (FR-003). It streams entity records out in fixed-size chunks, encrypts each chunk with AES-256-GCM (chunk index bound as associated data), and writes the chunks as parts of one S3 multipart upload to platform-managed storage. Completion is gated on the multipart completion, a size check, and a full re-read hash verification (FR-005, FR-008). Per-workspace data keys are generated with `cryptography`, stored only wrapped under a platform KEK, and also wrapped under a platform recovery key (FR-006, FR-007).
- **Download and status**: status is a read-only view with no link (FR-011). Download is an admin-only endpoint that re-checks authorization on each call and returns a presigned GET valid for at most 600 seconds, generated per request and never stored (FR-009, FR-010). Every download attempt is written to the Vault audit trail without credentials (FR-012, SC-009).
- **Concurrency**: a partial unique index over `(workspace, trigger='manual')` where status is `running` makes "check and start" atomic at the database level (FR-004, SC-005). Scheduled runs are excluded from that index.
- **Backups and destinations**: a Celery beat dispatcher (every 5 minutes) starts due runs, with a bounded retry policy (FR-018). Destinations are validated at save time and again at each run. Destination URLs go through the existing SSRF guard (`plane/utils/ip_address.py` plus `plane/utils/url_security.py`, pinned to validated IPs), with HTTPS-only enforcement (FR-021 to FR-025). Retention is enforced by a daily sweep that deletes platform objects and destination objects it controls and records each deletion (FR-019).
- **Import**: one import pipeline serves clone, migrate and restore-from-URL. The pipeline is: fetch (URL mode, pinned, size-capped) → verify archive checksum and AEAD tags → validate manifest, directives, helpers and asset paths → write everything inside one transaction, with asset copies registered for compensation (FR-027, FR-037, FR-039, FR-041). Authorization is checked against the target (FR-034).
- **Feature flag**: all Vault endpoints, tasks and beat entries are gated by a `VAULT_ENABLED` instance setting read through the existing `get_configuration_value` helper (FR-044), following the `IS_GITHUB_ENABLED` pattern.

Deliberate departures from existing code (not reused, with reasons in [research.md](./research.md)): the existing `ExporterHistory` / `issue_export_task` path stores a 7-day presigned URL on the job row and uses a non-atomic status flow; Vault must not inherit either behaviour (spec Assumptions, FR-004, FR-011). The existing `Fernet`-from-`SECRET_KEY` helper in `plane/license/utils/encryption.py` is not used for archive keys because it has no per-workspace keys and no recovery wrap.

## Technical Context

**Language/Version**: Python 3.12 (`requires-python = ">=3.12,<3.13"` in `apps/api/pyproject.toml`)

**Primary Dependencies**: Django 5.2.17, Django REST Framework (existing `BaseAPIView` and `allow_permission` decorator), Celery 5.5.3 with `django_celery_beat` 2.9.0, `cryptography` 50.0.0 (AES-GCM and AES key wrap), `boto3` 1.34.96 and `django-storages` (S3 access), `requests` (pinned fetch via `plane/utils/url_security.py`), `jsonschema` 4.26.0 for manifest validation (already locked transitively in `apps/api/uv.lock`; declared directly, see research R-09)

**Storage**: PostgreSQL (new Vault tables, migration `0126`) and S3-compatible object storage (platform-managed archive bucket with a `vault/` prefix; customer destinations as configured). No Redis state; advisory locks are not used.

**Testing**: pytest 9 + pytest-django + pytest-mock, markers `unit` and `contract` (`apps/api/pytest.ini`), run via Docker (`docker-compose-test.yml`). Test layout per `apps/api/plane/tests/TESTING_GUIDE.md`.

**Target Platform**: Linux server containers (`apps/api/Dockerfile.api`, Celery workers and the web API process), self-managed and Cloud instances

**Project Type**: web-service (Django API) with background workers. No frontend work is in scope for this plan; the web UI for Vault is a separate follow-up.

**Performance Goals**: 100,000-issue export completes in under 20 minutes (SC-001); status polling responds without waiting on the job (FR-005); download link issuance is a single authorized DB read plus one presign call with no network I/O.

**Constraints**: all outbound destination and restore URLs pass the SSRF guard and are HTTPS-only (FR-021 to FR-025, SC-007); no credential, signature or link in logs, webhook payloads, or status responses (SC-009); imports are all-or-nothing (FR-037); archive decryption key material for cross-instance import is never stored (FR-043); single-object archive upload capped at 5 GiB per S3 limits for destination PUTs (see research R-06).

**Scale/Scope**: workspaces up to about 100,000 issues plus their pages, comments, attachments and members; backups for every workspace with a schedule, nightly by default; restore-from-URL limited to 5 per workspace per rolling 24 hours (FR-042).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (`[PRINCIPLE_1_NAME]`, `[SECTION_2_CONTENT]`, and so on). It ratifies no principles, so no constitutional gate can fail. Per the rule that gates must be determined from the constitution, this plan instead evaluates the repository's own binding rules, `AGENTS.md`:

| Rule (AGENTS.md) | Status | How the plan satisfies it |
|------------------|--------|---------------------------|
| Strict typing for new Python code | PASS (plan) | Type hints on all new service and task signatures (see Project Structure) |
| Features require unit tests; use the package's existing test framework | PASS (plan) | Unit tests under `apps/api/plane/tests/unit/vault/` and contract tests under `apps/api/plane/tests/contract/app/`; pytest markers `unit` / `contract` |
| Migrations generated with `makemigrations -n`; commit `migrations_lockfile.txt`; never hand-edit it | PASS (plan) | Single migration `0126_vault_models` for `db`; the lockfile is regenerated by the command |
| New `.py` files carry the `COPYRIGHT.txt` header | PASS (plan) | Every new Python file uses the Plane copyright and SPDX header |
| Backend dependencies managed with uv (`apps/api/pyproject.toml` + `uv.lock`, pinned `uv` version) | PASS with note | No new package is planned. `jsonschema` 4.26.0 is already locked transitively; it is declared directly with `uv add jsonschema==4.26.0` and `uv.lock` is committed (research R-09) |
| Error handling with try/except, typed errors, logged appropriately | PASS (plan) | Typed `VaultError` hierarchy; `log_exception` at task boundaries |
| Open PRs against `preview` | Out of scope for this step | Noted for the implementation phase |

Gate result: **PASS** (no unjustified violations). The only open item is the constitution itself, which is recorded in Complexity Tracking as a process gap rather than a design violation.

**Post-design re-check (after Phase 1)**: PASS. The data model, contracts and quickstart keep credentials out of persisted logs and responses, keep every external URL behind the SSRF guard, and keep the feature behind one flag. No new violation was introduced by Phase 1.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault-export/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R-01 … R-12
├── data-model.md            # Phase 1 output: entities, fields, constraints, state machines
├── quickstart.md            # Phase 1 output: run and validation guide
├── contracts/
│   ├── vault-api.md         # HTTP endpoints for export, status, download, backups, destinations, imports
│   ├── archive-format.md    # Archive container, encryption envelope, manifest, directives, helpers
│   └── webhook-export-completed.md  # export.completed webhook payload and headers
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks — NOT created by /speckit-plan
```

### Source Code (repository root)

Vault is added to the existing `apps/api` Django project, following the layout already used by the export, webhook and file-asset features. Nothing is added to `apps/web`, `apps/space` or `apps/admin` in this plan.

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   └── vault.py                    # NEW: Vault models (see data-model.md), exported from models/__init__.py
│   │   └── migrations/
│   │       └── 0126_vault_models.py        # NEW: generated by `makemigrations db -n vault_models`
│   ├── utils/
│   │   └── vault/                          # NEW domain package (no Django views here)
│   │       ├── __init__.py
│   │       ├── flags.py                    # VAULT_ENABLED gate via get_configuration_value
│   │       ├── errors.py                   # VaultError hierarchy (typed reasons surfaced to clients)
│   │       ├── crypto.py                   # Per-workspace data keys, AES-256-GCM chunk envelope, AES key wrap for workspace and recovery keys
│   │       ├── archive.py                  # Archive writer (chunked, multipart) and reader (verify-then-read)
│   │       ├── manifest.py                 # Manifest model, JSON Schema validation, checksum rules
│   │       ├── directives.py               # Declarative directive set: remap_enum, rename_field, set_order, template, lookup, call
│   │       ├── helpers.py                  # Built-ins (slugify, now, uuid) and custom-helper validation (depth ≤ 3, no cycles, no reserved names, limits)
│   │       ├── destinations.py             # Destination validation (HTTPS-only, SSRF guard, credential write-only handling)
│   │       ├── outbound.py                 # Single outbound entry point: presigned PUT/GET via pinned fetch; allowlist from instance config only
│   │       ├── grants.py                   # Grant checks and cap for FR-031/FR-034 (adapter over WorkspaceMember; see research R-10)
│   │       ├── audit.py                    # VaultAuditEntry writer; redaction guard that rejects credential-looking values
│   │       ├── webhook.py                  # export.completed dispatch reusing HMAC signing from bgtasks/webhook_task.py
│   │       ├── snapshot.py                 # Entity readers in REPEATABLE READ, including soft-delete-safe querysets (FR-002)
│   │       └── importer.py                 # Import pipeline: fetch → verify → validate → transactional write → report
│   ├── bgtasks/
│   │   ├── vault_export_task.py            # NEW: @shared_task run_vault_export(job_id)
│   │   ├── vault_backup_task.py            # NEW: dispatch_due_backup_runs() (beat), run_backup(run_id) with retries
│   │   ├── vault_import_task.py            # NEW: run_vault_import(job_id)
│   │   └── vault_retention_task.py         # NEW: sweep_expired_backups() (beat)
│   ├── app/
│   │   ├── serializers/vault.py            # NEW: request/response serializers (no link fields in status serializers)
│   │   ├── views/vault/
│   │   │   ├── __init__.py                 # NEW
│   │   │   ├── export.py                   # NEW: start, list, status, download
│   │   │   ├── backup.py                   # NEW: schedule, destinations, runs, on-demand delete
│   │   │   └── import_.py                  # NEW: clone, migrate, restore-from-URL, import status
│   │   └── urls/vault.py                   # NEW: route table under /api/workspaces/<slug>/vault/ and /api/vault/
│   ├── celery.py                           # EDIT: add beat entries (dispatch every 5 min; sweep daily)
│   ├── settings/common.py                  # EDIT: VAULT_* defaults (archive chunk size, retention bounds, restore limit, allowlist hosts from env only)
│   └── tests/
│       ├── unit/vault/
│       │   ├── test_crypto.py              # AEAD tamper, wrong key, AAD binding, key wrap round-trip, recovery wrap
│       │   ├── test_archive_roundtrip.py   # Export → verify → read; bit-flip rejection (SC-006)
│       │   ├── test_manifest_validation.py # Path traversal, unknown directive, helper cycles, reserved names, depth, limits
│       │   ├── test_directives.py          # Each operation; invalid parameter types; set_order arithmetic limits; lookup dotted-path limits
│       │   ├── test_destinations_ssrf.py   # Private/loopback/link-local/metadata; IPv6 mapped; redirect hops; DNS rebinding pin
│       │   ├── test_snapshot_soft_delete.py# Soft-deleted issues/comments/attachments/pages excluded (SC-003)
│       │   ├── test_retention.py           # Expiry removes platform and destination objects; deletion audited
│       │   ├── test_audit_redaction.py     # No token, signature or link in audit rows or webhook payloads (SC-009)
│       │   ├── test_importer_rollback.py   # All-or-nothing (FR-037)
│       │   └── test_grants_cap.py          # Archived grants capped at importer's grants (FR-031)
│       └── contract/app/
│           ├── test_vault_export_api.py    # Admin-only start, 409 on second manual start, status shape, download 404 for non-members/unknown job (FR-009)
│           ├── test_vault_export_concurrency.py  # Two concurrent starts → one job (FR-004, SC-005)
│           ├── test_vault_backup_api.py    # Schedule, destination validation rejects private hosts (FR-017, SC-007)
│           ├── test_vault_import_api.py    # Clone authorization (FR-034), migrate refusal on non-empty target (FR-036), restore URL rate limit (FR-042)
│           └── test_vault_flag_off.py      # All endpoints and beat tasks inactive when VAULT_ENABLED is off (FR-044)
```

**Structure Decision**: Vault is a domain package under `apps/api/plane/utils/vault/` with its persistence in `plane/db/models/vault.py`, its background work in `plane/bgtasks/vault_*.py` and its HTTP surface in `plane/app/views/vault/`. This mirrors how the existing features are split (`utils/porters`, `bgtasks/export_task.py`, `app/views/exporter/`). It is not a new Django app, which avoids a new `INSTALLED_APPS` entry and keeps one migration graph for `db`. Reuse of existing code: `plane/utils/url_security.py` and `plane/utils/ip_address.py` (SSRF), `plane/bgtasks/webhook_task.py` signing logic (HMAC), `plane/app/permissions` `allow_permission` / `ROLE` (authorization), `plane/license/utils/instance_value.py` (flag and allowlist settings), `plane/bgtasks/copy_s3_object.py` (file-asset copy for attachments), and `plane/db/mixins.py` `SoftDeleteModel` managers.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitutional violation exists, because the constitution is unfilled. The items below are the deliberate complexity this plan takes on, each justified against the simpler alternative.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|------------|------------|-------------------------------------|
| Single `REPEATABLE READ` transaction held for the export duration (R-02) | FR-003 requires one consistent point in time across all entity types | Per-chunk queries with `updated_at <= snapshot` filters do not give a consistent view: a row updated later loses its earlier state, and a row deleted later changes membership between chunks. Exported snapshot IDs across connections would work but add a second connection-management path that Plane does not use. |
| Envelope encryption with two key wraps (workspace key and platform recovery key) (R-04) | FR-006 and FR-007 require both wraps and a recovery path that is audited | Reusing the `SECRET_KEY`-derived Fernet helper gives no per-workspace key and no recovery wrap, so it fails FR-006 and FR-007. |
| Pinned S3 presigned PUT for destination uploads (R-06) | FR-021 to FR-023 require connecting to the validated address, and boto3 would re-resolve DNS | Calling boto3 directly with a hostname lets DNS rebinding reach internal addresses. The alternative is to patch botocore connection internals, which is brittle across versions. |
| Pre-computed manifest checksum over entity data, plus AEAD per chunk (R-03, R-04) | FR-008 requires an integrity checksum verified before processing, and FR-006 requires authenticated encryption; both are cheap and complementary | One or the other alone does not meet both requirements: a hash without AEAD is not tamper-evident for platform-written files; AEAD alone does not verify the logical manifest before processing. |
| Dependency on the sibling Grants model (R-10) | FR-031, FR-033 and FR-034 need grant checks and custom-role storage that this repository does not contain | Inventing a local grants model would duplicate the sibling PRD. A narrow adapter with an explicit blocker is kept instead. |
