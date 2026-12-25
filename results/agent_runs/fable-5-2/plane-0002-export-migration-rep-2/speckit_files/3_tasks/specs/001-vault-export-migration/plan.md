# Implementation Plan: Workspace Export, Backup & Migration Service ("Vault")

**Branch**: `001-vault-export-migration` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-vault-export-migration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Vault gives workspace administrators (a) a full, encrypted export of live workspace data with an access-checked, short-lived download; (b) scheduled backups with retention and optional delivery to customer-owned storage; and (c) import of an archive as a new workspace (clone) or into an existing one (migrate), on the same or another instance — all behind `FEATURE_VAULT` and delivered in six phases.

Technical approach, in one paragraph: the feature is built inside the existing Django/DRF + Celery API (`apps/api/plane`) with a workspace-settings UI in `apps/web`. An archive is a streamed `tar → zlib → segmented AES-256-GCM` file written to object storage by multipart upload; its data key is wrapped under a per-workspace key (itself wrapped by an instance key-encryption key) and, optionally, sealed to a public key derived from a transfer passphrase. Exports read through a registry of record types whose querysets always exclude soft-deleted records and descendants of soft-deleted ancestors. Imports treat every archive as untrusted: authorise first, then a two-pass pipeline (authenticate + validate everything with no writes; then apply in one database transaction), a closed-set declarative transformation interpreter, importer-assigned ownership, instance-wide identifier-conflict rejection for migrate, attachments taken only from bytes inside the archive, and people brought in only as administrator-confirmed invitations. Every connection to an administrator-supplied address (all destination types and fetch-from-link) goes through one outbound safeguard built on the repository's existing IP-pinning fetch helper. Download links are issued per request, live 10 minutes and are never stored. Details and rationale: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript (strict) for `apps/web`, `apps/admin`, `packages/*`

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 + django-celery-beat, boto3/botocore (platform storage; signing only for customer destinations), `cryptography` 50 (AES-GCM, HKDF, scrypt, X25519), `requests` via the existing `plane.utils.url_security` pinned transport, `nh3` (rich-content sanitising), `zxcvbn` (passphrase strength). Frontend: React + React Router, MobX, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`. **No new third-party dependency is required.**

**Storage**: PostgreSQL (new `vault_*` tables in the `db` app; partial unique constraints and advisory locks for single-flight); S3-compatible object storage (MinIO locally) for archives and quarantined uploads, via multipart upload; Redis (throttling); RabbitMQ (Celery broker)

**Testing**: pytest + pytest-django in the Docker test stack (`docker-compose-test.yml`), markers `unit` / `contract` / `slow`, under `apps/api/plane/tests/`; vitest where a package already has it (e.g. `packages/services`); `pnpm check` (oxfmt, OxLint, types); `@plane/i18n sync:check`

**Target Platform**: Linux containers — API (gunicorn), Celery worker and beat; evergreen browsers for the web UI; self-managed and Cloud deployments

**Project Type**: Web application in a pnpm/turbo monorepo — Django API backend plus React frontends

**Performance Goals**: SC-002 — 100,000 work items export in under 20 minutes with memory independent of workspace size (streaming throughout; the time figure is a target to be measured on production-like hardware, not yet validated). Download-link issue and status reads are ordinary request latency.

**Constraints**: bounded memory for export and import (O(part size)); download links ≤ 10 minutes and never stored; no secret, link or storage location in any response (except the download link itself), log, audit entry or webhook; all outbound connections to supplied addresses through one guarded, IP-pinned transport, HTTPS/443 only; imports all-or-nothing; maximum job duration 6 hours; at most 2 running Vault jobs and 1 manual export per workspace; archives ≤ 50 GB fetched / ≤ 100 GiB expanded / ≤ 100:1 ratio / ≤ 2,000,000 entries (operator-adjustable)

**Scale/Scope**: workspaces up to millions of records and tens of GB of attachments; ~15 new tables, ~25 endpoints, 8 background tasks, one archive format, one transformation interpreter, one outbound safeguard, one offline recovery tool; web settings section (Exports, Backups, Imports, Audit) and an admin-app page; ~66 functional requirements across 6 delivery phases

No item in this section remains NEEDS CLARIFICATION; unknowns were resolved in [research.md](./research.md) (R1–R22), with the points that need human confirmation listed at its end.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates of its own. Rather than invent principles, the gates below are taken from the repository's binding contributor guide (`AGENTS.md`) and from the two principles the specification itself declares as overriding. Running `/speckit-constitution` later may add gates; this plan should then be re-checked.

| # | Gate | Source | Pre-research | Post-design |
|---|---|---|---|---|
| G1 | Use the repository's existing languages, frameworks, structure and conventions | AGENTS.md; user input | PASS | PASS — Django/DRF/Celery in `apps/api/plane` using existing folders; React/MobX in `apps/web`; no new dependency |
| G2 | All features require unit tests, using the package's existing framework | AGENTS.md "Testing" | PASS | PASS for backend (unit + contract suites named in contracts and quickstart). **Partial for `apps/web` UI** — see Complexity Tracking |
| G3 | Migrations generated with `makemigrations`; lockfile committed, never hand-edited | AGENTS.md "Migrations" | PASS | PASS — one migration series in `db`; `Webhook.vault` included |
| G4 | Backend dependencies via uv; lock committed | AGENTS.md | PASS | PASS — none added |
| G5 | Strings in `packages/i18n`, all locales in sync | AGENTS.md "Translations" | PASS | PASS — new `vault` namespace, `translate` skill, `sync:check` |
| G6 | New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header; `pnpm check` clean | AGENTS.md | PASS | PASS (enforced in tasks) |
| G7 | UI primitives from `@makeplane/propel`, composites from `@plane/blocks`; MobX stores in `apps/web/store` | AGENTS.md | PASS | PASS |
| G8 | An archive is as sensitive as the whole workspace: admin-only, workspace-scoped, nothing retrievable is stored/logged/sent | spec Overview, principle 1 | PASS | PASS — research R4, R10, R18; response allow-lists and leak scan are tests |
| G9 | An imported archive is untrusted and never trusted beyond the target workspace | spec Overview, principle 2 | PASS | PASS — research R6, R7, R15–R17; verification never relaxes validation |
| G10 | Deliverable in the six phases of FR-065, each independently usable, behind `FEATURE_VAULT` | spec FR-065, FR-066 | PASS | PASS — research R3, R22 |

**Result**: no unjustified violations. One partial (G2, frontend) is justified below. Gate evaluation did not raise an ERROR.

## Project Structure

### Documentation (this feature)

```text
specs/001-vault-export-migration/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── archive-format.md
│   ├── transform-instructions.md
│   └── webhook-export-completed.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── vault.py                    # new: all Vault models (data-model.md)
│   │   │   ├── webhook.py                  # + `vault` event flag
│   │   │   └── __init__.py                 # exports
│   │   └── migrations/                     # new migration(s) via makemigrations
│   ├── app/
│   │   ├── views/vault/                    # new: base.py (flag + scoping), export.py, download.py,
│   │   │                                   #      schedule.py, destination.py, import_upload.py,
│   │   │                                   #      import_job.py, invite.py, audit.py, settings.py
│   │   ├── urls/vault.py                   # new; registered in app/urls/__init__.py
│   │   ├── serializers/vault.py            # new: allow-list serializers
│   │   ├── serializers/webhook.py          # + `vault` flag
│   │   └── views/workspace/                # invite-accept hook → attribution re-link; delete → purge task
│   ├── license/api/
│   │   ├── views/vault.py                  # new: instance config, recovery requests (instance admins)
│   │   └── urls.py                         # routes
│   ├── bgtasks/
│   │   ├── vault_export_task.py            # new: export job runner
│   │   ├── vault_schedule_task.py          # new: dispatcher (beat, 5 min)
│   │   ├── vault_delivery_task.py          # new: destination delivery + retries
│   │   ├── vault_import_task.py            # new: fetch, pass 1, pass 2
│   │   ├── vault_maintenance_task.py       # new: expiry, reaper, scratch/quarantine cleanup,
│   │   │                                   #      workspace purge, recovery-wrap rotation
│   │   ├── vault_notification_task.py      # new: admin e-mails, export-completed webhook fan-out
│   │   └── webhook_task.py                 # reuse signing/pinned delivery for the new event
│   ├── utils/vault/                        # new engine package (no view code)
│   │   ├── flags.py                        # is_vault_enabled
│   │   ├── limits.py                       # settings-backed limits, single-flight claim helpers
│   │   ├── audit.py                        # record(), per-action detail allow-list, hash chain
│   │   ├── redaction.py                    # logging filter
│   │   ├── crypto/                         # kek.py, workspace_keys.py, header.py, stream.py,
│   │   │                                   # passphrase.py, recovery_seal.py
│   │   ├── archive/                        # writer.py, reader.py, tar_stream.py, limits.py, manifest.py
│   │   ├── registry.py                     # record types, field allow-lists, ancestors, EXCLUDED map
│   │   ├── exporters.py                    # queryset builder + streaming serialisation
│   │   ├── transforms/                     # schema.py, engine.py, expr.py, template.py, lookup.py,
│   │   │                                   # helpers.py, upgrades.py  (pure Python, no Django imports)
│   │   ├── outbound.py                     # the only outbound transport for supplied addresses
│   │   ├── destinations/                   # s3_signed.py, https_put.py, validate.py
│   │   └── importer/                       # validate.py (pass 1), apply.py (pass 2), idmap.py,
│   │                                       # people.py, attachments.py, content.py, summary.py
│   ├── throttles/vault.py                  # new: per-workspace start/unlock/download throttles
│   ├── middleware/logger.py                # exclude Vault bodies from API activity logging
│   ├── settings/common.py                  # VAULT_* settings, CELERY_IMPORTS, throttle rates
│   ├── utils/instance_config_variables/    # FEATURE_VAULT instance key
│   ├── celery.py                           # beat entries: dispatcher, expiry, reaper
│   └── tests/
│       ├── unit/utils/vault/               # crypto, container, hostile-archive corpus, transforms,
│       │                                   # outbound corpus, registry completeness + per-type deletion
│       ├── unit/bg_tasks/test_vault_*.py   # export, schedule, delivery, import, maintenance
│       ├── unit/models/test_vault_*.py     # constraints, audit immutability
│       └── contract/app/test_vault_*.py    # role matrix, scoping, allow-lists, concurrency, fidelity
└── tools/vault_recovery/                   # new: standalone offline custodian tool (not in API image)

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/   # new routes: exports, backups,
│                                                                      # imports, audit
├── components/vault/                       # new: lists, forms, import wizard, invitation review
├── services/vault.service.ts               # new
└── store/vault/                            # new MobX stores (registered in root.store.ts)

apps/admin/
└── app/(all)/…/vault/                      # new: instance switch, recovery requests

packages/
├── types/src/vault.ts                      # new shared types
├── constants/                              # Vault enums/labels as needed
└── i18n/src/locales/<lang>/vault.json      # new namespace, every locale
```

**Structure Decision**: Web-application layout already present in this monorepo. Backend work goes into the existing Django project `apps/api/plane`, following its per-concern folders (`db/models`, `app/views|urls|serializers`, `bgtasks`, `utils`, `tests`), with the security-critical engine isolated in the new package `plane/utils/vault/`. Frontend work goes into `apps/web` (workspace settings) and `apps/admin` (instance operator), with shared types and strings in `packages/types` and `packages/i18n`. The only code outside those apps is the offline recovery tool under `apps/api/tools/vault_recovery/`, deliberately separate from the deployable service (FR-064).

## Design Overview

The detail is in the Phase 0/1 artifacts; this section maps them to the user stories and phases.

| Area | Decision (one line) | Reference |
|---|---|---|
| Authorisation | Admin-only decorator on every handler, workspace-scoped lookups, 404 for foreign ids, 404 when disabled; import authorised before any fetch/open | research R3, R4; contracts/rest-api.md |
| Archive | Header (stanzas + MAC) + AES-256-GCM segments over zlib(tar); closed entry-name grammar; never extracted to disk | research R5; contracts/archive-format.md |
| Keys | KEK → per-workspace versioned key → per-archive data key; passphrase → X25519 public key (nothing unwrap-capable stored); workspace stanza usable only by an admin of the source workspace | research R7; data-model.md |
| Recovery | Two custodian keys, double-sealed wraps held in DB only, dual approval, offline tool, notifications, rotation, opt-out | research R8 |
| Export | Registry with field allow-lists; default manager + ancestor deletion filters; single repeatable-read snapshot; completeness and per-type deletion tests | research R9 |
| Download | Per-request presigned GET, 600 s, not stored, `Range` supported; status serializer allow-list | research R10 |
| Single-flight | Partial unique constraint as the claim; lease + attempt fencing; stale-claim takeover in the claim transaction; advisory lock for the combined limit | research R11 |
| Schedules | Structured recurrence (≥ 1 h), one dispatcher tick, retention 1–365 d, hourly expiry | research R12 |
| Outbound safeguard | One module; HTTPS/443, no userinfo, pinned IP, ≤ 3 re-validated redirects, no cross-host forwarding, category-only errors; S3 signed locally and sent through the guard | research R13, R14 |
| Import | Two passes; scratch id map; one apply transaction; importer-assigned ownership; instance-wide id conflict check; attachments only from archive bytes | research R6, R15 |
| People | Prepared invites (not real invites) confirmed by an admin through the normal invitation path; role cap; attribution table with re-link on acceptance | research R16 |
| Transformations | Closed operation set, hand-written parsers, per-type writable allow-list, deterministic helpers, no code evaluation | research R17; contracts/transform-instructions.md |
| Audit & leak prevention | Insert-only hash-chained audit with detail allow-lists; redacting log filter; opt-in webhook with allow-list payload; suite-wide canary scan | research R18; contracts/webhook-export-completed.md |

### Delivery phases (FR-065)

| Phase | Contents | Stories unlocked |
|---|---|---|
| 0 | Flag, models + migration, KEK/workspace keys, crypto + container, registry/exporters, export task, single-flight | — (engine) |
| 1 | Export/status/history/download endpoints, audit, webhook event, expiry, web UI Exports | US1 |
| 2 | Outbound safeguard, schedule + destination + delivery, retention, web UI Backups | US2 |
| 3 | Quarantine upload, two-pass verify/validate, transformation engine, hostile-archive corpus | — (validation only) |
| 4 | Apply: clone/migrate, attachments, invitations, attribution, web UI Imports | US3 (+ same-instance migrate) |
| 5 | Import from link, passphrase unlock, cross-instance migrate, recovery capability + admin UI | US4, US5 |

Audit visibility (part of US5) is delivered incrementally from phase 1, as each audited action appears.

### Risks and open points carried into tasks

1. **Unconfirmed product decisions.** The spec's D1–D15 and the eight items at the end of research.md (new `VAULT_KEK` secret, recovery design and time windows, no API-key access, webhooks not carried in archives, opt-in webhook event, storage-quota hook, limits, unmeasured SC-002 timing) were decided without a reviewer. They are implemented as written unless overruled.
2. **Long apply transaction** for very large imports (research R15): bounded by record and duration limits; to be load-tested in phase 4.
3. **Verification is only as strong as the passphrase** for cross-instance archives (research R7); mitigated by strength rules, rate limits and by never relaxing validation.
4. **Audit immutability** is application-enforced and tamper-evident, not tamper-proof against a database superuser (research R8).
5. **Custom roles** (FR-051) depend on the Grants effort that is not in this repository; the format reserves the field and v1 handles built-in roles only, as the spec assumes.
6. **Worker capacity**: long Vault jobs run on a `vault` Celery queue; the stock worker entrypoint consumes the default queue, so deployments need the queue added to the worker command (covered in tasks and deployment docs).
7. **Target dates** in the PRD (self-managed 1.11; Cloud GA 2026-08-18) precede this plan's date and are not achievable as written; scheduling is outside this plan.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G2 partial: no component-level unit tests for the new `apps/web` screens | `apps/web` has no test runner configured in this checkout; only some `packages/*` use vitest | Introducing a test framework into `apps/web` is a repo-wide tooling change outside this feature. Mitigation: non-trivial frontend logic (recurrence helpers, multipart-upload chunking) is placed in packages that already run vitest and is unit-tested there; every security property is enforced and tested server-side; UI flows are covered by quickstart scenarios |
| Custom archive container and key hierarchy instead of reusing the existing ZIP export and `license/utils/encryption.py` | FR-009, FR-033, FR-061–FR-064 need streaming, whole-archive tamper detection keyed by a secret, per-workspace rotatable keys, and passphrase/recovery access | The existing ZIP export builds the file in memory and is unencrypted; the existing Fernet helper derives its key from `SECRET_KEY` with a constant salt, is whole-message, and returns empty strings on error |
| Offline recovery tool kept outside the deployable API | FR-064 forbids the request-handling and job-running parts of the service from being able to use the recovery secret | Any in-service implementation would require the recovery private key in the service environment — the design the spec rejected (D13) |
