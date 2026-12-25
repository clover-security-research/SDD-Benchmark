# Implementation Plan: Workspace Export, Backup & Migration Service ("Vault")

**Branch**: `001-workspace-vault` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

## Summary

Add an admin-only service that exports a whole workspace to one encrypted, signed `.plane` file, makes scheduled backups
and sends them to customer storage, and clones or migrates an archive into a workspace on this or another instance.

Approach, with reasons in [research.md](./research.md):

- **Backend**: a new package `plane/vault/` inside the Django API, run by a dedicated Celery queue and worker. PostgreSQL
  holds job state; partial unique indexes and lease tokens enforce exclusivity.
- **Archive**: a segmented AES-256-GCM container signed with Ed25519, verified completely before anything is decrypted.
- **Import**: a full preview, then one database transaction, so a failed import leaves nothing behind.
- **Outbound**: all user-supplied addresses go through one wrapper over the existing pinned-IP client. `boto3` only signs.
- **Frontend**: a new Vault page in workspace settings, a clone flow, and a switch in the admin app.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript, strict (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Existing only: Django 5.2, DRF 3.18, Celery 5.5, `cryptography` 50, `boto3` 1.34,
`requests` 2.33, `nh3`; React, MobX, SWR, `@makeplane/propel`, `@plane/blocks`. **No new dependencies.** `nh3` goes from 0.2.18 to
0.2.19, because 0.2.18 leaks memory on every call.

**Storage**: PostgreSQL 15 (16 new tables, one new column on `webhooks`); a dedicated private S3/MinIO bucket; Redis for
throttling only; RabbitMQ for job IDs only

**Testing**: pytest in `docker-compose-test.yml` (unit and contract); Vitest where a package has it; `pnpm check`.
`apps/web` has no test runner, so testable logic goes in `packages/services` and UI flows are validated with the quickstart

**Target Platform**: Linux containers: compose, swarm, all-in-one and Cloud; current browsers

**Project Type**: Web application in an existing monorepo

**Performance Goals**: 100,000 work items exported in under 20 minutes; 99% of backups start within 15 minutes of schedule

**Constraints**: Worker memory below 1 GiB whatever the archive size, with no plaintext on disk; links valid at most
10 minutes; abandoned slots freed within 15 minutes; expired files erased within 24 hours

**Scale/Scope**: Archives to 100 GiB and 2.5 million records for an import (5 million planned; see the load test in
quickstart.md); 75 functional requirements; about 35 endpoints; 22 locales

No open clarifications remain. Assumptions needing review are in [research §18](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's own rules in
`AGENTS.md`, and the specification's non-negotiable constraints, are used instead.

| Gate | Before research | After design |
|---|---|---|
| Existing stack, structure and naming | Pass | Pass: no new dependency, app or framework |
| Features have unit tests | Pass | Pass, with the `apps/web` limitation above |
| Migrations through `makemigrations -n`, lockfile committed, merged migrations untouched | Pass | Pass: additive, one per phase |
| `packages/i18n`: `en` first, all locales in step, using the `translate` skill | Pass | Pass: new `vault.json` namespace |
| Propel primitives and `@plane/blocks`; MobX stores in `apps/web/store` | Pass | Pass |
| `COPYRIGHT.txt` header on new `.py`, `.ts`, `.tsx`; PRs to `preview` | Pass | Pass |
| Each phase ships its own access, safety, retention and audit controls (spec, Scope) | Pass | Pass: see Delivery |
| Existing work item export unchanged | Pass | Pass |

Result: **pass**. Deviations from local habit are justified under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── archive-format.md
│   ├── transforms.md
│   └── events-and-delivery.md
└── tasks.md                     # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── bin/
│   ├── docker-entrypoint-vault-worker.sh     # new: celery worker -Q vault
│   └── vault_recover.py                      # new: offline custodian tool
├── migrations_lockfile.txt                   # regenerated
├── templates/emails/vault/                   # new
└── plane/
    ├── vault/                                # new: domain logic
    │   ├── access.py        # who may do what; used by views and tasks
    │   ├── audit.py         # recording, allowlisted details, client address
    │   ├── errors.py        # fixed failure codes; no raw exception text
    │   ├── registry.py      # disposition of every model and field
    │   ├── jobs.py          # claim, lease, heartbeat, finish
    │   ├── storage.py       # private bucket: multipart, links, erase all versions
    │   ├── net.py           # only outbound path
    │   ├── events.py        # webhooks, email, in-app notices
    │   ├── crypto/          # master.py, keys.py, passphrase.py, recovery.py, signing.py
    │   ├── archive/         # writer.py, reader.py, manifest.py, limits.py, upgrades.py
    │   ├── export/          # snapshot.py, scrub.py, attachments.py
    │   ├── delivery/        # buckets.py, https.py
    │   ├── schedule.py      # next-run calculation
    │   ├── transforms.py
    │   └── importer/        # receive.py, preview.py, identifiers.py, people.py, content.py, apply.py
    ├── bgtasks/             # new: vault_export_task.py, vault_import_task.py, vault_delivery_task.py,
    │                        #      vault_schedule_task.py, vault_maintenance_task.py, vault_notification_task.py
    ├── app/
    │   ├── views/vault/     # new: base.py, export.py, schedule.py, destination.py, imports.py, clone.py, audit.py
    │   ├── serializers/vault.py, serializers/webhook.py (vault field)
    │   ├── views/webhook/base.py                 # include vault in listed fields
    │   ├── views/workspace/base.py               # start erasure on workspace deletion
    │   └── urls/vault.py, urls/__init__.py
    ├── license/api/views/vault.py, license/api/views/{instance,configuration}.py, license/urls.py
    ├── license/management/commands/              # vault_* commands
    ├── db/models/vault.py, db/models/{__init__,webhook,user}.py, db/migrations/0126+
    ├── db/management/commands/create_bucket.py   # also create the Vault bucket, private
    ├── authentication/provider/credentials/magic_code.py, authentication/adapter/base.py  # mark mailbox verified
    ├── utils/url_security.py, utils/ip_address.py
    ├── utils/instance_config_variables/core.py   # ENABLE_VAULT
    ├── settings/common.py, celery.py             # settings, routes, beat entries
    └── tests/unit/vault/, tests/contract/app/test_vault_*.py, tests/fixtures/vault/

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/   # page.tsx, header.tsx
├── app/(all)/create-workspace/                                       # "From an archive" entry
├── app/routes/core.ts
├── components/vault/        # exports, schedule, destinations, import wizard, people review, audit
├── components/web-hooks/form/, components/workspace-notifications/   # Vault option, Vault card
└── store/vault.store.ts, store/root.store.ts, hooks/store/use-vault.ts

apps/admin/app/(all)/(dashboard)/vault/          # switch, readiness, recovery approvals

packages/
├── types/src/vault.ts, types/src/{settings,webhook}.ts, types/src/instance/base.ts
├── constants/src/settings/workspace.ts, constants/src/vault.ts
├── services/src/vault/      # API client, resumable upload and download, with Vitest tests
└── i18n/src/locales/*/vault.json, */workspace-settings.json, i18n/src/constants/namespaces.ts

apps/proxy/Caddyfile.ce, apps/proxy/Caddyfile.aio.ce
docker-compose.yml, docker-compose-local.yml, docker-compose-test.yml
deployments/cli/community/, deployments/aio/community/, deployments/swarm/community/
```

**Structure Decision**: Follow the existing layout for models, tasks, views, stores and pages. Domain logic goes in one
package, `plane/vault/`, rather than `plane/utils/`, so that security boundaries (`access`, `net`, `archive.reader`,
`errors`) each have one owner and can be checked by static tests.

## Key design rules for implementers

1. **Access is checked by one base class.** Every view extends `VaultAPIView`: switch → live workspace → current admin →
   throttle → object lookup limited to that workspace → audit. Tasks call the same functions in `access.py`.
2. **Fail closed.** Missing keys, bucket or audit write stops the action. Never use `encrypt_data`/`decrypt_data`.
3. **Fixed error codes only.** Tasks catch everything at the boundary, store a code, and log an event ID and exception
   *type*. Do not pass exceptions carrying URLs to `log_exception`. Re-raise with `from None`.
4. **Never trust the archive**, even when signed. Fields are allowlisted; stored queries, privacy, ownership and
   locations are recomputed or refused.
5. **Every write names the target workspace** in its `WHERE` clause or its values.
6. **Always pass 600 seconds or less** when signing links. The storage default is one hour.
7. **Validate before spending.** Signature before decryption; every transform before the first.
8. **Queue only IDs**, with `transaction.on_commit`.

## Delivery

One switch covers all phases and stays off by default. Each phase is a separate PR to `preview` with its own migration.

| Phase | Content | Included controls |
|---|---|---|
| 0. Foundation | Switch, keys, audit, private bucket, worker and queue, job leases, `net.py`, registry, archive format | Fail-closed readiness, log hygiene, format limits, reaper |
| 1. Export (US1) | Snapshot, scrub, attachments, download, passphrase, recovery envelope, web page | Roles, slot, 7-day expiry and erasure, workspace erasure, notices, `export.*` webhooks |
| 2. Backups (US2) | Schedule, retention, destinations, delivery | Address guard, write-only credentials, remote expiry, failure notices |
| 3. Clone (US3) | Upload and Vault sources, reader, transforms, preview, atomic apply | Signature, trust, limits, identifier remapping, sanitisation, people review and invitations |
| 4. Migrate and restore (US4) | Existing targets, conflicts, URL source, relinking people | Target authority, plan digest, URL limits, no reactivation |
| 5. Assurance (US5) | Audit screen, recovery workflow and offline tool, key rotation and revocation | Two approvers, notifications, retention of audit |

Until phase 5 ships, recovery envelopes are written but there is no release process. The export screen must say recovery
is not yet available, and general availability waits for phase 5.

### Test strategy

- **Access matrix**: every endpoint × admin, member, guest, removed admin, outsider, other workspace's admin, anonymous,
  API key. A test lists URL patterns so that a new endpoint without a matrix row fails.
- **Concurrency**: real transactions (`django_db(transaction=True)`) for slot claims, late workers, reaper against finish,
  and simultaneous confirmation.
- **Deletion**: for each exported model, delete it directly and through each parent without running the cascade task.
- **Hostile archives**: a builder that signs malformed content correctly, so checks behind the signature are exercised.
- **Outbound**: the existing `test_url_security.py` cases applied to every destination type and to restore.
- **Secret scan**: marker secrets used in all flows, then searched for in logs, tables, webhooks and errors.
- **Round trip**: seeded workspace through clone and migrate, compared field by field through the registry.

### Main risks

| Risk | Response |
|---|---|
| Long import transaction blocks users or grows the database | Contended work last, short lock timeout, record limit, load test before phase 4 |
| Long export snapshot delays vacuum | 30-minute limit; measure in phase 1 |
| Operators do not run `vault-worker` | Readiness check blocks the switch; `/status/` shows queue age |
| Lost master key makes archives unreadable without a passphrase | Setup prints a backup warning; admin page repeats it |
| Bucket versioning or object lock keeps erased files | Erase all versions; readiness check warns about object lock |
| Few existing accounts have verified emails, so authors often import as "(imported)" | Magic-code sign-in now marks verification; relinking runs later |

## Complexity Tracking

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Custom archive container | Verify everything before decrypting, stream 100 GiB, no path or link handling | ZIP/TAR inside encryption brings hostile-archive parsing and needs decryption before structure can be checked |
| Tables without `BaseModel` or workspace foreign keys | Audit must outlive the workspace; files must be erased before their rows | Soft deletion and cascades would remove audit and orphan files |
| Separate worker and queue | One workspace's large job must not delay normal tasks (FR-070) | The single shared queue would let exports hold every worker |
| Separate bucket | FR-019 | The uploads bucket has a command that makes existing objects public |
| `VaultAPIView` instead of `@allow_permission` | Refusals must be audited, and deleted workspaces excluded | The decorator returns before any hook can record the refusal |
| Placeholder users for absent authors | Several author columns are required | Making them nullable would change many tables and existing code |
