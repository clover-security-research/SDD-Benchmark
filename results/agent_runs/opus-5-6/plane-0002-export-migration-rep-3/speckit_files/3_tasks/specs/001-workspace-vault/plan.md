# Implementation Plan: Workspace Export, Backup & Migration ("Vault")

**Branch**: `001-workspace-vault` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

## Summary

Vault adds encrypted full-workspace export, scheduled backup with optional delivery to customer storage, and import as a new workspace (Clone) or into an existing one (Migrate).

The approach, with reasons in [research.md](./research.md):

- **Backend** in the existing Django API: a service package `plane/vault`, models in `plane/db`, thin views, and Celery tasks on a separate `vault` queue with its own worker.
- **One entity registry** defines what is exported and how it is validated on import. A test fails if any model or field is unaccounted for.
- **Archives** are streamed, encrypted with a key of their own and signed as a whole. Recovery keys are held offline by two custodian groups.
- **Imports** validate everything first, wait for confirmation, then write in a single database transaction.
- **Every outbound connection** to a user-supplied address goes through one module built on the existing IP-pinning client.
- **Frontend**: one admin-only settings page and an entry on the create-workspace page.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript in strict mode (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 with RabbitMQ, boto3 1.34, `cryptography` 50, requests 2.33, nh3, lxml; React, React Router, MobX, `@makeplane/propel`, `@plane/blocks`. **No new dependencies.**

**Storage**: PostgreSQL 15 for state; the existing S3 or MinIO storage for archives, under a private prefix or separate bucket. Redis is not used for locks

**Testing**: pytest with pytest-django in `docker-compose-test.yml` (Postgres and MinIO included). `apps/web` has no unit-test runner (research D16)

**Target Platform**: Linux containers; Cloud and self-managed (Docker Compose, all-in-one image, own manifests)

**Project Type**: Web application in a monorepo (API, web app, instance admin)

**Performance Goals**: 100,000 work items exported in under 20 minutes; 99% of scheduled backups complete within 2 hours; job creation responds in under 1 second

**Constraints**: Archives to 50 GB handled in constant memory (under 512 MB per job) and under 1 GB of temporary disk; links valid for 10 minutes; uploads limited per request by the proxy's `FILE_SIZE_LIMIT`; no secrets in broker messages or logs

**Scale/Scope**: 68 functional requirements, 18 new tables, about 45 archived models, 4 interface tabs, 22 locales

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| Existing structure and naming; stores in `apps/web/store` | Pass | Pass. `plane/vault` is a plain package, not a new Django app |
| `workspace:*` and `catalog:` imports; primitives from propel, composites from `@plane/blocks` | Pass | Pass |
| Strict TypeScript, OxLint, oxfmt, ruff | Pass | Pass |
| Every feature has unit tests in the existing framework of its package | Pass | **Partial**: API fully covered; `apps/web` has no framework. See Complexity Tracking |
| Migrations through `makemigrations`, lockfile committed | Pass | Pass. Additive only |
| Dependencies through uv | Pass | Pass. None added |
| All locales complete, using the `translate` skill | Pass | Pass. Planned with each interface step |
| Copyright header on new files | Pass | Pass |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── spec.md
├── plan.md                          # This file
├── research.md                      # Findings and decisions D1–D17
├── data-model.md                    # Tables, states, archive content, validation order
├── quickstart.md                    # Checks and scenarios
├── contracts/
│   ├── api.md                       # HTTP endpoints
│   ├── archive-format.md            # .plane file, keys, adjustments
│   ├── webhook-events.md
│   └── operator-configuration.md    # Settings, worker, commands
└── tasks.md                         # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── bin/docker-entrypoint-vault-worker.sh       # new
├── templates/emails/notifications/             # new: vault failure, destination changed, recovery
└── plane/
    ├── vault/                                  # new: services, no views or models
    │   ├── registry.py                         # entity definitions
    │   ├── access.py  audit.py  config.py      # rights, history, switch and settings
    │   ├── crypto/                             # providers, keys, slots, container, transfer key text
    │   ├── storage.py                          # ledger, multipart write, ranged read, links
    │   ├── outbound.py                         # the only user of external addresses
    │   ├── jobs.py                             # claim, progress, state changes
    │   ├── export/                             # snapshot, payload writer, verification
    │   ├── imports/                            # reader, adjustments, validate, plan, write, people
    │   ├── destinations/                       # s3, gcs, s3_compatible, https
    │   ├── schedules.py  notifications.py  events.py  purge.py  recovery.py
    ├── bgtasks/
    │   ├── vault_export_task.py  vault_import_task.py  vault_delivery_task.py
    │   └── vault_maintenance_task.py           # dispatcher, reaper, sweep, purge, identity linking
    ├── db/
    │   ├── models/vault.py                     # new
    │   ├── models/{webhook,workspace,user}.py  # changed
    │   ├── migrations/                         # generated
    │   └── management/commands/                # vault_* new; update_bucket changed
    ├── app/{views,serializers,urls}/vault*     # session API
    ├── api/{views,serializers,urls}/vault*     # token API, exports only
    ├── license/api/views/                      # recovery endpoints, switch
    ├── app/views/{workspace,notification,webhook}/    # invitations, deletion hook, list filters
    ├── api/serializers/invite.py               # hide tokens of flagged invitations
    ├── authentication/utils/workspace_project_join.py # verified email for flagged invitations
    ├── middleware/logger.py                    # redaction hook
    ├── utils/{url_security,ip_address}.py      # streaming body, HTTPS-only, more ranges
    ├── utils/instance_config_variables/core.py # IS_VAULT_ENABLED
    ├── celery.py  settings/common.py           # schedule, queue routing, settings
    └── tests/{unit,contract/app,contract/api}/vault/

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/   # new page
├── app/(all)/create-workspace/page.tsx         # "Create from archive"
├── app/routes/core.ts
├── components/vault/                           # exports, backups, destinations, imports, history
├── components/workspace-notifications/         # card for Vault notifications
├── components/web-hooks/form/                  # vault_export option
├── components/settings/workspace/sidebar/item-icon.tsx
├── services/vault.service.ts
└── store/workspace/vault.store.ts

apps/admin/app/(all)/(dashboard)/workspace/page.tsx   # switch and recovery requests

packages/
├── types/src/{vault,settings,webhook}.ts, instance/
├── constants/src/settings/workspace.ts
└── i18n/src/locales/*/                         # all 22 locales

docker-compose.yml, docker-compose-local.yml,
deployments/{cli,aio}/community/                # vault worker and settings
```

**Structure Decision**: Follow the existing split of models, views, serializers and tasks. The domain logic is large and shared by two APIs, several tasks and offline commands, so it gets its own package, `plane/vault`, which is not a Django app and therefore needs no new migration history.

## Delivery Order

Each step is usable and safe on its own while the switch is off. Safeguards ship with the capability they protect.

| Step | Content | Stories | Depends on |
|---|---|---|---|
| 1. Foundation | Switch, settings, models, key providers, container, ledger, job handling, access base, audit, log redaction, worker, `update_bucket` fix, sweep and purge | parts of 6 | — |
| 2. Export | Registry, snapshot, payload, verification, downloads, transfer keys for archives, webhook event, Exports and History tabs, token API | 1 | 1 |
| 3. Backups | Outbound module, destinations, schedules, deliveries, notifications, schedule transfer keys, Backups tab | 2 | 2 |
| 4. Clone | Uploads, reader, adjustments, validation, preview, writer, placeholders, invitations, identity linking, Imports tab | 3 | 2 |
| 5. Migrate | Identifier checks, conflicts, since-deleted, replacement | 4 | 4 |
| 6. Moves | Import from address, version window, cross-instance tests | 5 | 3, 4 |
| 7. Recovery and release | Recovery flow and commands, operator guide, scale test, security review, full translation check | 6 | 2 |

Recovery **slots** are written from step 2 on. Otherwise archives made before step 7 could never be recovered.

Vault is switched on for customers only after step 7.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 – 007 Access | `vault/access.py`, `vault/config.py`; research D13, D14 |
| FR-008 – 012 Content | `vault/registry.py`, `vault/export/`; D6; [archive content](./data-model.md#archive-content) |
| FR-013 – 016 Jobs | `vault/jobs.py`, partial unique constraints, reaper; D4, D5 |
| FR-017 – 020 Downloads | `vault/storage.py`, download view, ledger; D5, D13 |
| FR-021 – 026 Schedules, retention | `vault/schedules.py`, `vault/purge.py`, `vault/notifications.py`; D11, D12 |
| FR-027 – 033 Destinations | `vault/outbound.py`, `vault/destinations/`; D9, D11 |
| FR-034 – 038 Keys, recovery | `vault/crypto/`, `vault/recovery.py`; D1–D3 |
| FR-039 – 053 Import | `vault/imports/`; D7, D8 |
| FR-054 – 058 People | `vault/imports/people.py`, invitation changes; D10. FR-057 is deferred with Grants, as the spec states; until then archives containing custom roles are refused |
| FR-059 – 064 Adjustments, versions | `vault/imports/adjustments.py`; D17; [archive format](./contracts/archive-format.md#adjustments) |
| FR-065 – 066 Audit, events | `vault/audit.py`, `vault/events.py`; D13; [webhook events](./contracts/webhook-events.md) |
| FR-067 – 068 Interface | `components/vault/`; D16. Existing exporter unchanged, and its tests must pass unmodified |

## Main Risks

| Risk | Handling |
|---|---|
| A forged but correctly signed archive | Content is untrusted whatever its signature; hostile-archive test set; stored queries and binary documents never accepted |
| Leak through an existing path (bucket policy, request logs, invitation lists, asset routes) | Each is changed or tested explicitly, not assumed safe |
| Long read snapshot delays database cleanup | Covers records only, not attachments; duration logged; measured in the scale test |
| Large import transaction | Bulk writes, limits on records, dedicated worker, temporary slug. Measured in the scale test |
| Changes to shared code (outbound client, invitations, request logging) | Defaults keep current behaviour, except the added blocked ranges; existing security tests must pass |
| Operators do not add the new worker | `vault_check` reports it, and jobs fail with a clear reason instead of waiting |
| Lost master key | Documented backup; recovery slots and transfer keys still open archives |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| No unit tests for `apps/web` code | The app has no test runner, and choosing one affects the whole team | Logic is kept in the tested API; the interface is covered by types, lint, `react-doctor` and quickstart scenarios |
| Additional worker process | Jobs lasting many minutes would block notifications and webhooks on the shared worker | A higher priority or concurrency on the shared worker still lets a few exports occupy it |
| Own archive container | Needs streaming encryption, whole-file signature and several key slots | Existing libraries in the project offer none that combine these; ZIP or a manifest hash fails FR-036 |
| Two recovery key groups | FR-037 requires approval by two people, and recovery must be impossible for running services | One key, even offline, lets one person open any archive |
