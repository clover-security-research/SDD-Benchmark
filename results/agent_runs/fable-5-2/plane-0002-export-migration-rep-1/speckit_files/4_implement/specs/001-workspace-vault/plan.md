# Implementation Plan: Workspace Export, Backup & Migration Service ("Vault")

**Branch**: `001-workspace-vault` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Vault lets a workspace admin export the whole workspace as one encrypted, tamper-evident archive,
schedule backups with retention and delivery to a customer-owned bucket or HTTPS endpoint, and import
an archive as a clone (new workspace, new identifiers) or a migrate (existing workspace, preserved
identifiers), including across instances.

Technical approach, in the repository's existing stack:

- **Backend (Django/DRF/Celery, `apps/api`)**: new models in `plane/db/models/vault.py`; admin-only,
  session-authenticated endpoints under `/api/workspaces/<slug>/vault/…` and `/api/vault/…`; Celery
  tasks on a `vault` queue; an engine library in `plane/utils/vault/` (archive container, streaming
  AES-256-GCM encryption, entity registry, importer, transform interpreter, guarded outbound client).
- **Archive**: `.pvault` = cleartext header + chunked AEAD stream over a ZIP64 container of JSON Lines
  and attachment files, streamed straight to object storage with multipart upload.
- **Safety properties are structural**: one queryset builder that excludes deleted rows and children
  of deleted parents; one outbound client (built on the existing `pinned_fetch`) for every
  admin-supplied address, including S3-compatible endpoints; attachments restored only from bytes
  inside the archive; identifiers resolved only through an in-archive map; a closed six-operation
  transform interpreter; a partial unique constraint for one-export-at-a-time; the recovery private
  key never present on the application.
- **Frontend (`apps/web`)**: an admin-only "Backups & migration" workspace settings page.

Decisions and their alternatives are in [research.md](./research.md); entities in
[data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in
[quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.12 (API, `requires-python >=3.12,<3.13`); TypeScript in strict mode (web, packages)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 + django-celery-beat, boto3/botocore (S3 and SigV4 signing), `cryptography` 50 (AES-GCM, HKDF, X25519), `requests` 2.33 via the existing `plane.utils.url_security.pinned_fetch`, `nh3` (HTML sanitising); React + React Router + MobX, `@makeplane/propel`, `@plane/services`, `@plane/types`, `@plane/i18n`. **No new dependencies.**

**Storage**: PostgreSQL (8 new tables, 1 new column on `webhooks`, one migration in app `db`); S3-compatible object storage (existing bucket, new `vault/` prefix); Redis (rate-limit counter, short-lived task secrets)

**Testing**: pytest + pytest-django (`unit` and `contract` markers) in `apps/api/plane/tests/`, run through `docker-compose-test.yml`; Vitest in `packages/services`; `pnpm check` (oxfmt, OxLint, types); `@plane/i18n sync:check`

**Target Platform**: Linux containers (API, Celery worker, Celery beat), Plane Cloud and self-managed; modern browsers for the web app

**Project Type**: Web application — Django API + background workers + React web app in a pnpm/turbo monorepo

**Performance Goals**: 100 000 work items exported in < 20 minutes (SC-001); 99 % of scheduled backups start within 15 minutes (SC-008, 5-minute dispatcher); expired backups removed within 24 hours (hourly purge); exactly one export under 1 000 simultaneous start requests (SC-009)

**Constraints**: Constant-memory streaming for export and import; long work off the default Celery queue; HTTPS-only, IP-pinned outbound connections with bounded time and size; 10-minute download links never stored; archive ceilings (20 GiB encrypted, 40 GiB unpacked, 500 000 entries by default); whole import in one database transaction; whole feature behind `ENABLE_VAULT`

**Scale/Scope**: 57 functional requirements across 4 user stories; ~30 archived entity types; 8 new tables; ~20 endpoints; 6 Celery task modules; 3 management commands; 1 settings page with export, schedule/destination, import/clone and audit sections; strings for 22 locales

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles,
so it imposes no gates. Nobody was available to ratify one and this step does not author it. The
repository's binding rules in `AGENTS.md` are used as the gates instead.

| Gate (source: `AGENTS.md`) | Plan compliance | Status |
|---|---|---|
| Use the repository's languages, frameworks and structure | Django/DRF/Celery in `apps/api/plane/{db,app,bgtasks,utils}`; React/MobX in `apps/web`; shared types/services/i18n in `packages/*` | PASS |
| Dependencies via uv, pinned, both files committed | No new Python or npm dependencies | PASS |
| Migrations generated with `makemigrations db -n <name>`; lockfile committed, never hand-edited | One generated migration (`vault`), lockfile rewritten by the command | PASS |
| All features require unit tests in the package's framework | pytest unit + contract suites listed in [quickstart.md](./quickstart.md); Vitest for the service in `packages/services`. `apps/web` has no unit-test runner, so UI logic is kept thin and covered by `pnpm check` plus the manual scenarios | PASS (noted) |
| Error handling with proper types, errors logged appropriately | Closed failure-code enums; `log_exception`; no secrets, links or remote content in logs | PASS |
| Strict TypeScript; oxfmt/OxLint; naming conventions | Types in `@plane/types`; `pnpm check` in the validation steps | PASS |
| Primitives from `@makeplane/propel`, composites from `@plane/blocks` | Settings page built from existing primitives and settings wrappers | PASS |
| MobX stores in the app's `store/` folder | `apps/web/store/vault.store.ts` | PASS |
| Translations: `en` is the source, all locales share keys, `translate` skill, `sync:check` | New keys in `workspace-settings.json` for every locale | PASS |
| New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header | Required for every new file | PASS |
| PRs target `preview` | Delivery slices below are each a PR against `preview` | PASS |

**Initial gate result**: PASS — no violations to justify.

**Post-design re-check (after Phase 1)**: PASS. The design added no dependency, no new project or
package, and no pattern foreign to the repository. Two small, backward-compatible edits to shared
code are required and recorded under Complexity Tracking for visibility (they are not violations).

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── archive-format.md
│   ├── transform-directives.md
│   ├── webhook-events.md
│   └── operator-cli.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── db/
│   │   ├── models/
│   │   │   ├── vault.py                      # NEW: 8 models (data-model.md § A)
│   │   │   ├── webhook.py                    # EDIT: Webhook.vault flag
│   │   │   └── __init__.py                   # EDIT: export new models
│   │   ├── migrations/0126_vault.py          # NEW (generated)
│   │   └── management/commands/
│   │       ├── vault_generate_recovery_key.py   # NEW
│   │       ├── vault_recover_archive.py         # NEW
│   │       └── vault_rotate_recovery_key.py     # NEW
│   ├── app/
│   │   ├── views/vault/                      # NEW
│   │   │   ├── __init__.py
│   │   │   ├── base.py                       # VaultBaseAPIView: feature switch, admin check, no-store, scoped lookups
│   │   │   ├── export.py                     # start, list, status, download-link, transfer-secret
│   │   │   ├── schedule.py                   # schedule + destination + test
│   │   │   ├── upload.py                     # presigned staging uploads
│   │   │   ├── importer.py                   # migrate + clone + status
│   │   │   └── audit.py
│   │   ├── serializers/vault.py              # NEW: explicit field lists, write-only secrets
│   │   ├── permissions/vault.py              # NEW: VaultEnabled
│   │   ├── urls/vault.py                     # NEW; registered in urls/__init__.py
│   │   ├── views/__init__.py                 # EDIT: exports
│   │   └── views/webhook/, serializers/…     # EDIT: accept `vault` flag
│   ├── bgtasks/
│   │   ├── vault_export_task.py              # NEW
│   │   ├── vault_delivery_task.py            # NEW
│   │   ├── vault_import_task.py              # NEW
│   │   ├── vault_schedule_task.py            # NEW (beat: dispatch)
│   │   ├── vault_maintenance_task.py         # NEW (beat: stalled jobs, purge)
│   │   └── vault_notification_task.py        # NEW (webhook fan-out, admin emails, destination test)
│   ├── utils/
│   │   ├── vault/                            # NEW: engine, no HTTP/DRF imports
│   │   │   ├── config.py                     # switch, limits, master/recovery key loading (fail closed)
│   │   │   ├── crypto.py                     # key wrap, HKDF, chunked AEAD reader/writer, recovery seal
│   │   │   ├── keys.py                       # workspace key lifecycle, transfer secret
│   │   │   ├── container.py                  # streaming ZIP writer, safe bounded reader
│   │   │   ├── manifest.py                   # manifest schema + validation
│   │   │   ├── entities.py                   # entity registry, field allow-lists, live querysets
│   │   │   ├── exporter.py                   # snapshot → container → encrypt → multipart upload
│   │   │   ├── storage.py                    # platform-bucket helpers (multipart, stream get, delete)
│   │   │   ├── outbound.py                   # the only client for admin-supplied addresses
│   │   │   ├── destinations.py               # S3 (SigV4 over outbound) and HTTPS delivery
│   │   │   ├── importer/
│   │   │   │   ├── pipeline.py               # verify → validate → preflight → write
│   │   │   │   ├── idmap.py                  # in-archive id resolution (clone/migrate)
│   │   │   │   ├── members.py                # identity matching, role ceiling, invitations, seats
│   │   │   │   ├── roles.py                  # RoleBackend + built-in backend, permission registry
│   │   │   │   └── attachments.py            # archive bytes → generated keys in target workspace
│   │   │   ├── transforms/
│   │   │   │   ├── schema.py                 # directive/helper validation
│   │   │   │   ├── expr.py                   # arithmetic parser for `order`
│   │   │   │   ├── template.py               # `{name}` scanner for `format`
│   │   │   │   ├── helpers.py                # built-ins, custom helper graph checks
│   │   │   │   └── engine.py                 # application with budgets
│   │   │   ├── audit.py                      # allow-listed audit writer
│   │   │   ├── locks.py                      # stale-job detection, heartbeat
│   │   │   └── ratelimit.py                  # atomic per-workspace counter
│   │   ├── url_security.py                   # EDIT: optional `allowed_schemes`
│   │   └── instance_config_variables/core.py # EDIT: ENABLE_VAULT
│   ├── license/api/views/instance.py         # EDIT: expose is_vault_enabled
│   ├── settings/common.py                    # EDIT: VAULT_* settings, CELERY_IMPORTS, task routes
│   ├── celery.py                             # EDIT: three beat entries
│   └── tests/
│       ├── unit/vault/                       # NEW: crypto, container, hostile archives, transforms,
│       │                                     #      outbound policy, soft-delete exclusion, members,
│       │                                     #      idmap/collisions, secrets-not-exported, locks
│       ├── contract/app/test_vault_*_app.py  # NEW: access, concurrency, schedule, destination,
│       │                                     #      import, roundtrip, audit, feature switch
│       └── factories.py                      # EDIT: Vault factories, seeded-workspace helper
├── templates/emails/vault/                   # NEW: delivery-failed, export-failed, destination-suspended
├── bin/docker-entrypoint-worker.sh           # EDIT: consume `celery,vault` queues
└── .env.example                              # EDIT: VAULT_* entries

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/
│   ├── page.tsx                              # NEW: admin-only page
│   └── header.tsx                            # NEW
├── components/vault/                         # NEW: export list/row, download + transfer-secret dialogs,
│                                             #      schedule form, destination form, import/clone wizard,
│                                             #      restore-warning + recovery disclosure, audit table
├── store/vault.store.ts                      # NEW; registered in store/root.store.ts
├── hooks/store/use-vault.ts                  # NEW
└── components/…/webhooks form                # EDIT: `vault` event toggle

packages/
├── types/src/vault.ts                        # NEW; instance config type gains is_vault_enabled
├── services/src/vault/                       # NEW: vault.service.ts + vault.service.test.ts (Vitest)
├── constants/src/settings/workspace.ts       # EDIT: settings entry (admin access)
├── constants/src/vault.ts                    # NEW: status and failure-code maps
└── i18n/src/locales/*/workspace-settings.json  # EDIT: all locales

deployments/                                  # EDIT: document VAULT_* variables and the `vault` queue
```

**Structure Decision**: Web application layout as the repository already has it. Backend code goes
where its kind already lives in `apps/api/plane` (models in `db/models`, endpoints in
`app/views|serializers|urls`, Celery tasks in `bgtasks`, reusable logic in `utils`), with the engine
grouped in one package, `plane/utils/vault/`, that has no dependency on views so it can be unit-tested
directly. The UI is a new workspace settings route in `apps/web`, mirroring the existing `exports` and
`webhooks` settings pages; shared types, the HTTP service, constants and strings go in the matching
`packages/*`. The existing CSV/XLSX work-item exporter (`ExporterHistory`) is left as is.

## Design overview

### Flows

```text
Export   POST exports ─▶ insert job (partial unique constraint) ─▶ vault queue
         worker: re-check switch + initiator is admin ─▶ REPEATABLE READ snapshot, live rows only
                 ─▶ ZIP64 (jsonl + attachment streams + manifest) ─▶ AES-256-GCM chunks
                 ─▶ S3 multipart ─▶ complete + size check ─▶ [job completed, archive available] (one txn)
                 ─▶ audit, webhook (metadata only), delivery task if scheduled + destination
Download POST download-link ─▶ re-authorise ─▶ presigned GET (600 s) ─▶ audit (job id only)
Backup   beat (5 min) ─▶ claim due schedules (skip locked) ─▶ scheduled export job ─▶ as above
         delivery: stream stored object ─▶ outbound guard ─▶ S3 SigV4 multipart | HTTPS POST (≤ 3 tries)
         beat (hourly) ─▶ purge expired archives/uploads, deleted workspaces' objects and keys
Import   POST imports|clones ─▶ authorise target + source ─▶ job ─▶ vault queue
         worker: re-authorise ─▶ (fetch via outbound guard) ─▶ choose key (workspace record | transfer secret)
                 ─▶ authenticate whole stream to temp file ─▶ bounded ZIP checks ─▶ manifest + hashes
                 ─▶ validate transforms ─▶ validate rows, build id map, skip deleted ─▶ members/roles checks
                 ─▶ collision pre-flight (migrate) ─▶ upload attachments to generated keys
                 ─▶ single transaction: (create workspace) + bulk INSERTs ─▶ commit
                 ─▶ invitations, description regeneration, audit, summary
                 on any failure: roll back, delete uploaded files, status rejected|failed
```

### Requirement coverage

| Requirements | Where it is designed |
|---|---|
| FR-001, FR-002, FR-007 | `exporter.py`, `container.py`, `vault_export_task.py`; research § 2, § 6 |
| FR-003, FR-036 | `entities.py` single live-queryset builder; importer skip rule; research § 5 |
| FR-004 | Field allow-lists + secret-pattern test; data-model § B2 |
| FR-005 | Partial unique constraint + heartbeat + reaper; research § 7 |
| FR-006 | `VaultArchive.state`, same-transaction completion; data-model § A3 |
| FR-008 – FR-012 | `views/vault/base.py`, `export.py`; contracts/rest-api § 1; research § 8 |
| FR-013 | `VaultAuditLog`, `audit.py`; research § 17 |
| FR-014 | contracts/webhook-events § 1 |
| FR-015 – FR-017 | `VaultBackupSchedule`, dispatcher, purge; research § 16 |
| FR-018 – FR-020 | `VaultBackupDestination`, `destinations.py`, `vault_delivery_task.py` |
| FR-021 – FR-027 | `outbound.py` (single client), `ratelimit.py`; research § 9 |
| FR-028 – FR-031 | `views/vault/importer.py`, `vault_import_task.py`; research § 15 |
| FR-032 – FR-035 | `importer/idmap.py`, `pipeline.py`; research § 12 |
| FR-037 – FR-041 | `importer/members.py`, `roles.py`; research § 14 |
| FR-042, FR-043 | `importer/attachments.py`; contracts/archive-format § 7; research § 13 |
| FR-044, FR-045 | `container.py`, `crypto.py`; research § 4, § 10 |
| FR-046 – FR-051 | `transforms/*`; contracts/transform-directives |
| FR-052 | `manifest.py`; contracts/archive-format § 6 |
| FR-053 – FR-056 | `crypto.py`, `keys.py`, management commands; research § 3; contracts/operator-cli |
| FR-057 | `permissions/vault.py`, task guards, dispatcher guard; research § 18 |

### Delivery slices (each independently shippable behind the switch, PRs against `preview`)

1. **Foundations**: settings, switch, models + migration, crypto, container, entity registry, audit
   writer, outbound client, their unit tests.
2. **US1 — Export & download**: export task, export endpoints, download link, transfer secret,
   webhook event, stalled-job reaper, manual-export purge, settings page (export section).
3. **US2 — Scheduled backups**: schedule/destination endpoints, dispatcher, delivery, retention purge,
   admin emails, settings page (schedule section, recovery disclosure).
4. **US3 — Clone**: import pipeline (verify, unpack, validate, id map, members, attachments), clone
   endpoint, uploads, settings page (clone wizard, restore warning).
5. **US4 — Migrate & cross-instance**: migrate endpoint, collision pre-flight, transfer-secret import,
   transforms, restore-from-URL with rate limit, operator commands.

## Known gaps and decisions to confirm

These do not block planning but must be visible to the PRD owner and security reviewers (details in
[research.md § 22](./research.md)):

1. **Custom roles are validated but cannot be recreated**: this repository has three fixed roles and
   no Grants/custom-role storage. An archive containing a custom role is rejected
   (`custom_roles_unsupported`) rather than imported with altered access. FR-040's "recreate" clause
   and User Story 4 scenario 5 are therefore only met for built-in roles until the Grants model lands;
   the importer's `RoleBackend` interface is the extension point.
2. **`VAULT_MASTER_KEY` is a new mandatory secret** for instances that enable Vault.
3. **Recovery private key is held off-instance**; instances without a configured recovery public key
   have no recovery capability, and the UI states which applies.
4. **"Export completed" webhooks are opt-in** per webhook (`vault` flag).
5. **People who cannot be matched to a verified account** lose authorship/assignment links on import.
6. **Scope exclusions** of the archive (activity history, version history, notifications, per-user
   data) are listed in [data-model.md § B2](./data-model.md).
7. **Storage allowance** is recorded, not enforced (no quota mechanism in this edition).
8. **A download link stays valid for the rest of its 10 minutes** if the admin is demoted after issue.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. The entries below are recorded only because they touch shared code or add an
operational requirement.

| Item | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `allowed_schemes` parameter on `pinned_fetch*` (shared with webhooks) | HTTPS-only must hold on every redirect hop (FR-024) | Checking the scheme only before the first request misses an `https → http` redirect; a private copy of the client would fork security-critical code |
| S3 destinations signed with botocore but sent through the guarded client, not a boto3 client | FR-021 – FR-023: boto3 resolves, redirects and proxies on its own, bypassing IP pinning | Validate-then-boto3 is exactly the check-once pattern the spec rules out |
| Dedicated `vault` Celery queue | FR-007: multi-minute jobs must not delay notifications/webhooks | Running on the default queue is simpler but degrades interactive features during large exports; the default worker entrypoint consumes both queues so single-worker installs keep working |
| Custom transform interpreter (expression parser, template scanner) | FR-046 – FR-051: nothing from an archive may execute | `str.format`, `eval`, Jinja or an expression library each expose far more than the six operations |
| Separate master key instead of the existing `encrypt_data` helper | Archive keys must survive restarts and not hinge on `SECRET_KEY` with a constant salt | Reusing the helper would tie every archive to a key that is randomised when unset |
