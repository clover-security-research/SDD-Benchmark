# Implementation Plan: Workspace Export, Backup & Migration Service ("Vault")

**Branch**: `001-workspace-vault-migration` | **Date**: 2026-11-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workspace-vault-migration/spec.md`

## Summary

Vault adds full-fidelity, encrypted, signed workspace archives to Plane. It covers manual export with an
authorized, short-lived download, scheduled backups with retention and customer-owned destinations, and clone/migrate
import with a safe declarative transform DSL. It is built as a new Django app `plane.vault` in `apps/api`, with Celery
tasks on a dedicated `vault` queue, the existing S3 storage for archives, and UI in the existing workspace settings
"Exports" area (`apps/web`) and god mode (`apps/admin`).

The technical approach follows the spec's security decisions D1–D20:

- admin-only endpoints using the existing `allow_permission` decorator;
- a fresh 10-minute presigned link per download request, never stored;
- an atomic Redis `SET NX EX` start marker backed by a partial unique DB constraint;
- a REPEATABLE READ snapshot streamed chunk by chunk through a registry that enforces soft-delete rules for each entity;
- AES-256-GCM STREAM encryption, with a per-archive key wrapped by a per-workspace key and no platform recovery key;
- Ed25519 signatures checked before decryption;
- hardened streaming extraction;
- every outbound connection (including boto3 storage SDK calls) routed through the existing pinned-IP fetcher
  `plane.utils.url_security`;
- id-collision preflight and all-or-nothing import;
- archived members turned into invitations, with roles capped at the importer's role.

Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2.17, DRF 3.18.3) for `apps/api`. TypeScript (strict), React with React
Router and MobX, for `apps/web` and `apps/admin`.

**Primary Dependencies**: Django, DRF, Celery 5.5 + django-celery-beat (`DatabaseScheduler`), boto3 1.34 (S3, S3-compatible,
GCS via the XML/HMAC interop API), `cryptography` 50.0.0 (AES-GCM, Ed25519, X25519, Scrypt, HKDF), `requests` 2.33
through `plane.utils.url_security` (pinned egress), Redis via `plane.settings.redis.redis_instance`, `zxcvbn`
(passphrase strength). Frontend: `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/types`,
`@plane/services`/app services. **No new Python or npm dependencies.**

**Storage**: PostgreSQL (new `vault_*` tables plus one `webhooks.vault_export` column), S3-compatible object storage
(internal bucket, prefix `vault/{workspace_id}/` for archives and `vault-imports/` for staged uploads), Redis (in-flight
markers, rate limits, single-read passphrase hand-off), worker-local scratch disk `VAULT_WORK_DIR`.

**Testing**: pytest + pytest-django (markers `unit`, `contract`, `slow`), factory-boy, freezegun, run in
`docker-compose-test.yml` (Postgres, Valkey, RabbitMQ, MinIO-compatible storage). The frontend uses each package's existing
test setup. Lint: ruff (`apps/api/ruff.toml`), OxLint, oxfmt, `pnpm check:types`.

**Target Platform**: Linux containers (API, Celery worker and beat), self-managed and Cloud deployments.

**Project Type**: Web application (Django REST backend plus React SPAs in a pnpm/turbo monorepo).

**Performance Goals**: Export of 100k work items in under 20 minutes (SC-001). Memory stays flat with workspace size
(FR-017). The download endpoint responds in under 300 ms p95 because it only presigns.

**Constraints**: Download links live for 10 minutes or less. In-flight markers have a 6 h TTL refreshed by heartbeat.
Restore-from-URL is capped at 50 GB and 2 h, and at 5 per workspace per hour. Extraction is capped at min(10× archive,
200 GB), 5M entries and a 100:1 ratio. DSL caps: 20 helpers, depth 3, 10 KB output. Exports are single-tenant
(one workspace). No secrets may appear in logs, webhooks, job status or Celery arguments.

**Scale/Scope**: Workspaces up to and beyond 100k work items plus related rows and assets (archives up to tens of GB).
About 10 new models, about 20 endpoints, 6 Celery tasks plus 3 beat entries, 3 web settings views and 1 admin view.

All Technical Context items are resolved. Nothing is marked NEEDS CLARIFICATION. Decisions are in research.md R1–R22.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template** (only placeholder principles). Because no one was
available to ratify one, this plan uses the repository's binding rules in `AGENTS.md` as the gates. That decision is
recorded here and should be revisited by `/speckit-constitution`.

| # | Gate (source: AGENTS.md) | Pre-design | Post-design |
|---|---|---|---|
| G1 | TypeScript strict, all files typed | ✅ plan adds typed `@plane/types` for Vault | ✅ |
| G2 | MobX stores in the app's `store/` folder; shared ones in `packages/shared-state` | ✅ `apps/web/store/workspace/vault.store.ts` (web-only) | ✅ |
| G3 | Primitives from `@makeplane/propel`, composites from `@plane/blocks` subpath imports | ✅ | ✅ |
| G4 | Internal deps `workspace:*`, external `catalog:` | ✅ no new external deps | ✅ |
| G5 | **All features require unit tests**, using the package's existing framework | ✅ pytest unit and contract suites per FR (quickstart "Automated suites") | ✅ SC-001…SC-008 mapped to tests |
| G6 | Backend deps via uv; commit `pyproject.toml` + `uv.lock` | ✅ no dependency changes | ✅ |
| G7 | Migrations via `makemigrations <app> -n <name>`; commit `migrations_lockfile.txt`, never hand-edit | ✅ new `vault` app chain plus one `db` migration | ✅ |
| G8 | Translations: `en` source of truth, all locales same keys, `translate` skill, `sync:check` | ✅ new `vault` namespace | ✅ |
| G9 | COPYRIGHT header on new `.py/.ts/.tsx` | ✅ | ✅ |
| G10 | Error handling: try/except with proper types, log appropriately | ✅ with the added rule that logs never include URLs with query strings, credentials or keys (FR-014/FR-098). `log_exception` gets only sanitized exceptions | ✅ |
| G11 | PRs against `preview` | ✅ noted for implementation | ✅ |

**Result**: PASS. No violations, so Complexity Tracking only records design choices that add moving parts.

## Project Structure

### Documentation (this feature)

```text
specs/001-workspace-vault-migration/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R22
├── data-model.md        # Phase 1: models, states, archive layout, DSL
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md                 # HTTP endpoints, authz, response shapes
│   ├── webhook-export-completed.md # export.completed payload
│   └── archive-format.md           # .plvault v1 format (inter-instance contract)
├── checklists/requirements.md      # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── vault/                          # NEW Django app (added to INSTALLED_APPS in settings/common.py)
│   │   ├── apps.py
│   │   ├── models/                     # settings, keys, export_job, backup, import_job, pending_grant, audit
│   │   ├── migrations/                 # vault chain (recorded in migrations_lockfile.txt)
│   │   ├── flags.py                    # vault_enabled(workspace): instance ENABLE_VAULT + workspace flag (R4)
│   │   ├── audit.py                    # record_event(): per-action metadata allow-list (R16)
│   │   ├── logging.py                  # RedactPresignedFilter (R5)
│   │   ├── locks.py                    # Redis SET NX EX markers + compare-and-delete (R6)
│   │   ├── egress.py                   # validate_destination, https push, restore fetch, PinnedBotocoreSender (R12)
│   │   ├── crypto/
│   │   │   ├── keys.py                 # workspace KEK, signing keys, key protection (R9, R10)
│   │   │   ├── stream.py               # AES-256-GCM STREAM encrypt/decrypt (R9)
│   │   │   └── signing.py              # Ed25519 sign/verify, trusted-key lookup (R10)
│   │   ├── archive/
│   │   │   ├── writer.py               # streaming tar.gz → encryptor → temp file → multipart upload (R7)
│   │   │   └── reader.py               # outer verify, safe inner extraction with limits (R11)
│   │   ├── entities.py                 # entity registry: fields, parent_chain, id/user refs (R8, R20)
│   │   ├── exporter.py                 # snapshot export driver
│   │   ├── importer/
│   │   │   ├── validate.py             # schema, references, collisions preflight (R18)
│   │   │   ├── idmap.py                # clone id remap incl. rich-text UUID refs
│   │   │   ├── writer.py               # atomic DB write + asset upload with compensation
│   │   │   └── members.py              # invitations, role caps, VaultPendingGrant (R19)
│   │   ├── transforms/                 # DSL schema, validator, interpreter, helpers (R17)
│   │   ├── destinations.py             # S3/GCS/S3-compatible/HTTPS delivery (R12, R13)
│   │   ├── tasks.py                    # vault_export_task, vault_import_task, vault_deliver_task,
│   │   │                               # vault_dispatch_backups, vault_prune_backups, vault_reap_stale_jobs
│   │   ├── serializers.py              # explicit field lists; write-only credentials/passphrase
│   │   ├── views/                      # settings, exports, backups, imports, audit, instance (god mode)
│   │   ├── urls.py                     # included from plane/app/urls (+ plane/license/urls for instance)
│   │   └── management/commands/        # vault_decrypt, vault_seed_demo (dev only)
│   ├── celery.py                       # + 3 beat entries, `vault` queue routing
│   ├── settings/common.py              # + VAULT_* settings, INSTALLED_APPS, log filter
│   ├── db/models/webhook.py            # + Webhook.vault_export (db migration)
│   ├── app/views/workspace/invite.py   # + apply VaultPendingGrant on invitation accept
│   ├── utils/instance_config_variables/core.py  # + ENABLE_VAULT
│   └── tests/
│       ├── unit/vault/                 # egress, crypto, archive reader (+ fixtures/), DSL, registry soft-delete,
│       │                               # locks, audit allow-list, idmap, members
│       └── contract/app/vault/         # authz matrix, shapes/no-leak, export/import/backup flows, webhooks
└── migrations_lockfile.txt             # + vault: <latest>, db: <new>

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/   # + workspace backup section (admin)
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/imports/   # NEW migrate/import page (admin)
├── components/vault/                   # export list, download button, schedule form, destination form,
│                                       # import wizard, untrusted-confirm modal, audit list
├── services/vault.service.ts           # REST client for contracts/rest-api.md
└── store/workspace/vault.store.ts      # MobX store (never holds download URLs or secrets)

apps/admin/app/(all)/(dashboard)/vault/ # NEW instance flag + signing key + trusted keys
packages/types/src/vault.ts             # shared TS types for the contracts
packages/i18n/src/locales/<lang>/vault.json   # NEW namespace, all locales
packages/constants/                     # + settings nav entry / docs URL if applicable
```

**Structure Decision**: Plane's existing web-application monorepo layout. Backend code goes in a new, self-contained
Django app `apps/api/plane/vault`, plus minimal hooks into `celery.py`, `settings/common.py`, `Webhook`, the
invitation accept view and instance config. The web UI extends the existing workspace settings exports area. Instance
trust lives in `apps/admin`. Tests follow `plane/tests/{unit,contract}` conventions.

## Delivery phases (aligned with PRD Appendix D; each phase ships with its own security requirements)

1. **Foundation + Export (US1, P1)**: flags, audit, locks, crypto (KEK, STREAM, signing), registry and soft-delete
   tests, exporter, download, webhook, UI export list. Requirements: FR-001/002/010–017/020/021/040–042/050/095–098.
2. **Backups (US2, P2)**: schedule, dispatcher, prune, egress module (+ boto pinning), destinations, credential
   encryption, delivery-failure notification. Requirements: FR-025–028, FR-030–034.
3. **Import: clone (US3, P3)**: archive reader with safe extraction, signature verification and untrusted flow,
   idmap, atomic writer, asset restore, invitations and grants, god-mode trusted keys. Requirements:
   FR-003/022/043/051–056/070/076/077/080/081/085–089.
4. **Import: migrate + restore-from-URL (US4, P4)**: collision preflight, preserved ids, URL fetch with limits, portable
   passphrase. Requirements: FR-035/071/075/097.
5. **Transform DSL (US5, P5)**: validator, interpreter, helpers. Requirements: FR-060–066.

## Risks & mitigations

| Risk | Mitigation |
|---|---|
| A long REPEATABLE READ transaction holds back vacuum | Dedicated `vault` queue with low concurrency; ops note; snapshot only for the DB phase, assets read after the row scan |
| boto3 pinning hook breaks on SDK upgrade | Contract test runs real S3 calls against MinIO through the hook; boto3 is pinned |
| The server can unwrap KEKs, so a full DB + env compromise exposes archives | Documented residual risk (R9). There is no key embedded in archives, workspace deletion crypto-shreds its archives, and the model has a `provider` field ready for CMK |
| New soft-delete models added later are missed by the registry | A registry-completeness test fails when a workspace-reachable `SoftDeleteModel` is neither registered nor explicitly excluded |
| Import of large archives in one transaction | Batched bulk writes inside one transaction. Preflight validation runs before the transaction opens. Celery time limit set |

## Complexity Tracking

No constitution or AGENTS.md violations. The following choices add moving parts and are recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New Django app `plane.vault` | Isolates security-critical code and keeps a separate migration chain | Putting it in `plane/db` mixes it with general code and causes lockfile conflicts on the busy `db` chain |
| Redis marker **and** DB partial unique constraint | Redis gives atomic start plus TTL expiry (FR-020/021). The DB constraint survives a Redis flush | Either one alone leaves either a race or a stuck job |
| botocore `before-send` pinning hook | The SDK resolves DNS itself, so validate-then-connect is open to rebinding (D5/D6) | Global DNS monkeypatch is unsafe across Celery pools; skipping the guard for SDK destinations violates FR-030 |
| Custom STREAM AEAD framing | Streaming encryption of archives of tens of GB with truncation and reorder protection | Fernet / whole-file GCM need the whole file in memory; `age` adds a native dependency |
| Own audit model | The codebase has no workspace audit trail | `IssueActivity` is project-scoped and mutable |
