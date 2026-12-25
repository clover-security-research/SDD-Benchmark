# Implementation Plan: Workspace Export, Backup & Migration ("Vault")

**Branch**: `001-vault-export-migration` (name from `setup-plan.sh`; no git branch was created, and the checkout is on `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-vault-export-migration/spec.md`

**Companion artifacts**: [research.md](research.md) · [data-model.md](data-model.md) · [contracts/vault-api.yaml](contracts/vault-api.yaml) · [quickstart.md](quickstart.md)

## Summary

Vault adds five capabilities to the Plane API: admin-only full workspace export into one encrypted archive with a 10-minute download link, scheduled backups with retention to platform or customer-owned destinations, clone of a template into a new workspace, migrate into an existing workspace (keeping members and identifiers), and restore from a URL including cross-instance archives.

The technical approach reuses what the repository already has:

- **Jobs** run on the existing Celery worker, with `django_celery_beat` `PeriodicTask` rows for schedules.
- **Concurrency** is an atomic Redis `SET NX` claim with a TTL, the same pattern used in `email_notification_task.py`.
- **Outbound HTTP** goes through the existing pinned, SSRF-safe client in `plane/utils/url_security.py`, plus `plane/utils/ip_address.py`. The Vault code adds only the HTTPS-only check that `validate_url` lacks.
- **Webhooks** for `export.completed` reuse the existing HMAC signing and logging path.
- **Encryption** uses AES-256-GCM from the already-pinned `cryptography` package, with envelope keys: a per-workspace data key wrapped under two separate keys (master and recovery).
- **Import transforms** run through a closed, declarative interpreter with no `eval`. This is new code, and it is the one place where the plan writes its own parser.

The legacy issue exporter (`/export-issues/`, member-accessible, 7-day presigned URL) is not changed. It conflicts with FR-011 and FR-012, so Vault gets its own endpoints and models.

**Phasing** follows the spec's Appendix D phases and ships behind `FEATURE_VAULT` (default off): P1 export and access control, P2 scheduled backups, P3 clone, P4 migrate, P5 restore from URL. Each phase is independently testable, and each phase can be merged separately.

## Technical Context

**Language/Version**: Python 3.12 (`requires-python = ">=3.12,<3.13"`), Django 5.2.17, DRF 3.18.3

**Primary Dependencies**: Existing only. `cryptography==50.0.0` (AES-GCM, HKDF), `boto3==1.34.96` (presigned URLs, S3 and S3-compatible PUT), `requests==2.33.0` (pinned fetch), `redis==5.0.4` and `django-redis==7.0.0` (claim, rate limit), `celery==5.5.3` and `django_celery_beat==2.9.0` (jobs and schedules), `drf-spectacular==0.29.0` (API schema). No new packages, so `uv.lock` is not expected to change (R21).

**Storage**: PostgreSQL through the Django ORM, for the new `vault` tables. Object storage (S3 or MinIO, via `AWS_STORAGE_BUCKET_NAME`) for archives under `vault/{workspace_id}/`. Redis (Valkey in tests) for claims and rate limits.

**Testing**: pytest with the `unit`, `contract` and `smoke` markers defined in `apps/api/pytest.ini`. Run inside `docker-compose-test.yml`, which provides Postgres, Valkey, RabbitMQ and MinIO. Contract tests use the existing `session_client` fixture from `plane/tests/conftest.py`.

**Target Platform**: Linux containers (API, Celery worker, beat), as in the existing Docker images.

**Project Type**: Web service. This is backend work in the Django API under `apps/api`. The admin UI for Vault is out of scope for this plan.

**Performance Goals**: SC-001: a 100,000-issue workspace exports and is downloadable within 20 minutes. Export work runs in 500-record chunks with bounded memory (FR-005). The claim TTL is 2 hours, and it is refreshed on every chunk.

**Constraints**:

- Memory: no step holds a whole workspace or a whole archive in memory (FR-005, R4). Restore streams to a temp file (R11).
- Security: admin-only export, download and import authority (FR-011, FR-026). All outbound destinations pass the SSRF guard, with HTTPS only (FR-040 to FR-044). No `eval` of archive content (FR-035). Credentials and keys never leave the server (FR-024, FR-052).
- Consistency: nothing is written before every validation passes (research R13, data-model "Ordering invariant"). An export is never marked completed before its manifest is authenticated (FR-004).
- Single PUT uploads to S3-compatible and HTTPS destinations are capped at 5 GiB in v1 (R10). This is an open item.
- Feature flag: `FEATURE_VAULT=0` by default. When off, no Vault route or beat entry is registered (R19).

**Scale/Scope**: 6 entity types (issues, pages, comments, attachments, members, roles), up to 100,000 issues per workspace in the SC-001 target. Five user stories, 17 entities, 6 destination-related validation rules, about 40 functional requirements. Roughly 10 new modules and one migration. Platform-level concurrency: one manual export per workspace, one restore per target, and at most 5 restore starts per workspace per hour (A-14).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Finding**: `.specify/memory/constitution.md` is still the unfilled template. It has placeholder principles (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules, so no constitutional gate can be evaluated. Per the skill's rules, this is recorded here and not treated as a failure. The governing rules for this plan are the repository's `AGENTS.md` conventions and the spec's own requirements.

Gate evaluation against the repository's conventions:

| Gate (source) | Status | Notes |
|---|---|---|
| Use `workspace:*` / `catalog:` for deps (AGENTS.md) | Pass | No frontend change. No new package. |
| Backend deps via `uv`, lock committed (AGENTS.md) | Pass | No dependency change, so `uv.lock` is untouched. |
| Migrations via `makemigrations`, lockfile not hand-edited (AGENTS.md) | Pass | Planned as one command-generated migration (R21). |
| Tests for every feature, existing framework (AGENTS.md) | Pass | pytest `unit` and `contract`, plus integration on MinIO (R20). |
| Copyright header on new `.py` files (AGENTS.md, COPYRIGHT_CHECK.md) | Pass | Required on every new file; see Structure Decision. |
| Error handling with proper types, logged appropriately (AGENTS.md) | Pass | Typed `VaultError` subclasses per category; redaction per FR-024. |
| Business logic outside views (repo pattern) | Pass | Logic in `plane/utils/vault/`; views and tasks are thin. |
| Spec FR-040 to FR-044, FR-033, FR-035 (spec) | Pass | Each maps to a named module and a test in R10, R6, R12. |
| Spec open items resolved or flagged | Pass with 3 open items | See Open Items below. None blocks Phase 0 or Phase 1. |

**Result**: No gate fails. Nothing is an ERROR, and no unresolved clarification blocks design. Three items are carried to tasks (R7, R16, R17), plus the 5 GiB cap (R10).

## Project Structure

### Documentation (this feature)

```text
specs/001-vault-export-migration/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R1 to R21
├── data-model.md        # Phase 1 output: entities, states, validation
├── quickstart.md        # Phase 1 output: runnable validation scenarios
├── contracts/
│   └── vault-api.yaml   # Phase 1 output: OpenAPI 3.1 for the app API
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks). NOT created by this step.
```

### Source Code (repository root)

Real paths, based on the existing layout of `apps/api`. Paths marked **new** do not exist yet. Paths without the marker are existing files that are extended.

```text
apps/api/
├── plane/
│   ├── settings/
│   │   └── common.py                         # extend: FEATURE_VAULT, VAULT_MASTER_KEY, VAULT_RECOVERY_KEY, VAULT_MAX_ARCHIVE_BYTES
│   ├── celery.py                             # extend: retention beat entry (04:15 UTC), gated by FEATURE_VAULT
│   ├── db/
│   │   ├── models/
│   │   │   ├── __init__.py                   # extend: export the Vault models
│   │   │   └── vault.py                      # new: 8 models in data-model.md
│   │   └── migrations/
│   │       └── 0126_vault_*.py               # new, generated by makemigrations
│   ├── utils/
│   │   ├── vault/                            # new package: pure logic, no request or task code
│   │   │   ├── __init__.py                   # new
│   │   │   ├── errors.py                     # new: VaultError and typed subclasses (categories used by outcomes)
│   │   │   ├── crypto.py                     # new: AES-256-GCM, envelope wrap and unwrap, HKDF, chunk AAD (R5, R6)
│   │   │   ├── keys.py                       # new: load and validate VAULT_MASTER_KEY, VAULT_RECOVERY_KEY at startup (R5)
│   │   │   ├── archive.py                    # new: zip container, manifest, NDJSON chunking, hash verification (R4, R6)
│   │   │   ├── transforms.py                 # new: DSL parser, validator, depth and recursion checks, evaluator (R12)
│   │   │   ├── fidelity.py                   # new: soft-delete-aware serializers per entity (FR-060, FR-062)
│   │   │   ├── destinations.py               # new: platform, S3, GCS, S3-compatible and HTTPS adapters (R10)
│   │   │   ├── outbound.py                   # new: https-only wrapper over url_security and ip_address (FR-040, FR-041)
│   │   │   ├── claims.py                     # new: Redis SET NX claim, Lua compare-and-delete, rate limit (R3, R11)
│   │   │   ├── audit.py                      # new: VaultAuditEvent writer with path and secret checks (R15)
│   │   │   └── retention.py                  # new: expiry selection and deletion (R18)
│   │   └── ip_address.py, url_security.py    # existing, reused unchanged
│   ├── bgtasks/
│   │   ├── vault_export_task.py              # new: export_workspace (chunked, claimed, manifest, completion)
│   │   ├── vault_backup_task.py              # new: run_schedule, dispatched by beat
│   │   ├── vault_import_task.py              # new: validate_then_import (clone and migrate)
│   │   ├── vault_retention_task.py           # new: purge_expired_archives
│   │   └── vault_webhook_task.py             # new: deliver export.completed via existing signing (R16)
│   ├── app/
│   │   ├── views/vault/                      # new package
│   │   │   ├── __init__.py                   # new
│   │   │   ├── exports.py                    # new: start, list, status, download
│   │   │   ├── destinations.py               # new: list, create, update, delete (credentials masked)
│   │   │   ├── schedules.py                  # new: list, create, update, delete, runs
│   │   │   ├── imports.py                    # new: start (upload or URL), status
│   │   │   └── keys.py                       # new: one-time DEK reveal (R7)
│   │   ├── serializers/vault.py              # new: one serializer per contract schema; no secret fields
│   │   └── urls/vault.py                     # new: registered only when FEATURE_VAULT is on
│   └── management/commands/
│       └── vault_recover.py                  # new: recovery-key decryption, group-gated, audited (R5)
└── tests/                                    # see the test tree below
```

Test tree (existing layout from `apps/api/plane/tests/`):

```text
apps/api/plane/tests/
├── unit/
│   ├── vault/                                # new
│   │   ├── test_crypto.py                    # AAD binding, nonce uniqueness, wrap round-trip, tamper
│   │   ├── test_archive_integrity.py         # HMAC and hash mismatch rejection before any write (SC-006)
│   │   ├── test_transforms.py                # unknown and malformed ops, depth 8, recursion, set_order whitelist, lookup allowlist
│   │   ├── test_outbound_guard.py            # private, loopback, link-local, metadata, redirect, http (SC-003)
│   │   ├── test_claims.py                    # acquire, release only by owner, TTL expiry, rate limit
│   │   └── test_fidelity.py                  # soft-deleted rows excluded for every entity (SC-005)
│   └── bg_tasks/
│       └── test_vault_export_task.py         # chunking, completion gating, interrupted export is failed
├── contract/app/
│   ├── test_vault_exports.py                 # admin-only, 403 with no location, link reuse (US1)
│   ├── test_vault_destinations.py            # masked credentials, validation refusals (US2)
│   ├── test_vault_schedules.py               # cron and retention validation, PeriodicTask sync (US2)
│   └── test_vault_imports.py                 # authority before open, rate limit, key errors (US3 to US5)
└── smoke/
    └── test_vault_roundtrip.py               # export then clone against MinIO; tampered archive rejected
```

Frontend, shared state and i18n: not changed. The `apps/web` UI for Vault is a separate, later feature.

**Structure Decision**: Plane's existing split is followed. Pure logic is in `plane/utils/vault/` so it can be unit-tested without a database. Models are in `plane/db/models/vault.py`, the same as `exporter.py` and `importer.py`. Tasks are in `plane/bgtasks/vault_*.py` and are discovered by `app.autodiscover_tasks()`. Views are a package under `plane/app/views/vault/`, the same as `views/exporter/`. The new `vault` URLs are included only when `FEATURE_VAULT` is set. Every new `.py` file gets the three-line copyright header from `COPYRIGHT.txt`.

## Complexity Tracking

> Filled because the Constitution Check could not use a ratified constitution. These are the deliberate complexity points, checked against the spec's requirements.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Custom encrypted zip container with per-chunk AES-GCM, instead of reusing the legacy zip in `export_task.py` | FR-003 (single encrypted archive), FR-033 (manifest authenticated), FR-050 to FR-053 (envelope keys), SC-006 (rejection before any write) | The legacy zip is unencrypted, and its exporter has no manifest, no hash and no key handling. Wrapping it in a separate encryption layer would still need per-chunk AAD to stop reordering. |
| New Redis-based claim with TTL, instead of a DB row lock or unique index | FR-006 (atomic check and claim), FR-007 (automatic release after a bounded timeout when the worker dies) | A DB row alone has no timeout, so a crashed worker would block the workspace until a reaper job runs. The DB row is kept as a second guard (`data-model.md`). |
| Hand-written, closed transform interpreter, instead of Jinja2 or a sandboxed Python evaluator | FR-035 (no code, expression or script from an archive), FR-032 (fixed operation set), FR-038 (helpers see only their record) | Any general template or expression engine expands the attack surface beyond the closed set the spec requires, and a sandbox is harder to verify than a small interpreter. |
| Separate `VaultAuditEvent` table, instead of the existing `APIActivityLog` | FR-014 (no signature or query string in any log or activity record), FR-015 (path and non-secret parameters only) | `APIActivityLog` stores `query_params` and `body`, so download links would be persisted in it. |
| Presigned PUT sent through the pinned client for S3-compatible and HTTPS destinations, instead of boto3's own networking | FR-043 (connect only to the validated address) | boto3 resolves DNS itself, which reopens the rebinding window. The cost is the 5 GiB single-PUT cap in v1. |

## Phase Plan

Phases match the spec's Appendix D. Each ends in a runnable state behind `FEATURE_VAULT`.

| Phase | Scope | Exit criteria (from spec) |
|---|---|---|
| 0 | Keys, crypto, archive container, manifest, models, migration | Unit tests for crypto, integrity and fidelity pass. No endpoints yet. |
| 1 (P1) | Export engine, claim, download link, audit, webhook | US1 scenarios 1 to 6; SC-001 (timing measured on the MinIO stack), SC-002, SC-005. |
| 2 (P2) | Destinations, schedules, runs, retention | US2 scenarios 1 to 6; SC-003 (for destinations), SC-008. |
| 3 (P3) | Clone import with validation and transforms | US3 scenarios 1 to 4; SC-004, SC-006, SC-009 (clone part). |
| 4 (P4) | Migrate import, members, invitations, attachments | US4 scenarios 1 to 4 and 6; SC-009. Scenario 5 waits on the Grants dependency (R17). |
| 5 (P5) | Restore from URL, cross-instance key, recovery command | US5 scenarios 1 to 4; SC-003 (for URL sources), SC-010. |

## Open Items

These are not blocking for the plan. Each is carried into tasks and needs a named decision by its owner.

1. **One-time DEK reveal (R7)**: Cross-instance import (US5 scenario 4) needs the source data key, and the spec does not say how the customer obtains it. The plan adds a one-time reveal. The product owner must accept it, or give an alternative.
2. **Webhook routing (R16)**: `export.completed` goes to all active webhooks of the workspace, because the `Webhook` model has no `vault` event flag. Accept this, or add a flag in the same migration.
3. **Custom roles (R17)**: US4 scenario 5 and FR-031 depend on the sibling Grants/roles PRD (A-20), which is not in this checkout. Until it lands, custom roles are reported as skipped with a warning.
4. **Single-PUT size cap (R10)**: S3-compatible and HTTPS destinations accept archives up to 5 GiB in v1. Larger archives need multipart support in the pinned client, which is out of scope here.
5. **Legacy exporter conflict**: The existing `/export-issues/` endpoint lets members download a 7-day link. Vault does not change it. The spec's access rule (FR-011) and the legacy behaviour disagree, and the product owner should decide whether to restrict the legacy endpoint too.

## Re-check after Phase 1 design

Constitution Check, re-run after the design artifacts:

- Still no ratified constitution to check against. The repository conventions still pass.
- The design adds no new packages, no new services, and no new frontend code.
- The FR-040 to FR-044 outbound checks are satisfied by the pinned client (R10), not by new networking code.
- FR-033 is satisfied by an HMAC keyed from the DEK (R6), with the verifier and the data in the same archive. This is the only design choice a reviewer should check closely.

**Result**: Pass. Proceed to `/speckit-tasks`.
