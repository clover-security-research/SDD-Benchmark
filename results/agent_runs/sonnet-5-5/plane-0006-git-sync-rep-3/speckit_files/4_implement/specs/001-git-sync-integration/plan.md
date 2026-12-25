# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync-integration` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync-integration/spec.md`

## Summary

Add a provider-agnostic "Git Sync" module to Plane: workspace/personal **connections** (GitHub App, GHES, GitLab cloud/self-managed), shared **repositories** linked to projects through **repository links**, inbound **webhook ingestion** (signature-checked, acked fast, processed by Celery, idempotent per delivery id), a **reference extractor** that maps work-item identifiers in branch/PR/commit text to items, **state automation** per link, a single in-place **PR summary comment**, **branch/draft-PR creation** from a work item, a redacted 30-day **sync log with replay**, and a one-shot **legacy GitHub migration**.

Technical approach (details in [research.md](./research.md)): a new Django app module inside `apps/api/plane` (models under `plane/db/models/git_sync/`, views under `plane/app/views/git_sync/`, provider adapters under `plane/git_sync/`, Celery tasks under `plane/bgtasks/git_sync_*`). All outbound provider traffic goes through the existing SSRF-safe `pinned_fetch*` helpers in `plane/utils/url_security.py`, extended with a deployment-mode destination policy (strict on Cloud, private networks allowed on self-managed) and per-connection CA bundles. Secrets use the existing Fernet helpers (`plane/license/utils/encryption.py`) in write-only fields. UI lives in `apps/web` (workspace settings page, project settings page, profile connections, work-item Development panel), with shared types in `packages/types`, endpoints in `packages/constants`, strings in `packages/i18n`.

## Technical Context

**Language/Version**: Python 3.12 (Django, DRF 3.18, Celery 5.5) for `apps/api`; TypeScript (strict) / React (react-router app, MobX) for `apps/web`

**Primary Dependencies**: Existing only — `requests` (via `pinned_fetch`), `cryptography` (Fernet, plus RS256 signing for GitHub App JWTs), `PyJWT`, `django-celery-beat`, `celery`. No new third-party packages planned (provider REST APIs are called directly; avoids PyGithub/python-gitlab bypassing SSRF pinning). Frontend: existing MobX stores, `@plane/propel`, `@plane/blocks`, `@plane/i18n`.

**Storage**: PostgreSQL (new tables, soft-delete `BaseModel` conventions); Redis for batching/debounce (PR-comment 5 s window), rate-limit tokens (50 calls/s/connection) and webhook-delivery dedupe fast path; no new object storage (CA bundles stored as encrypted text).

**Testing**: pytest (`unit`, `contract`, `smoke` markers) in Docker via `docker-compose-test.yml`; provider HTTP mocked with fixtures of real webhook payloads; frontend type/lint via `pnpm check`. Tests are written alongside each story (AGENTS.md: all features require unit tests).

**Target Platform**: Plane Cloud and self-managed (Docker/K8s) Linux deployments; browsers for UI.

**Project Type**: Web application (monorepo: Django API + React web apps + shared packages)

**Performance Goals**: Webhook ack < 1 s; event→panel p50 < 5 s, p95 < 30 s; PR comment edit ≤ 5 s after last change; branch/draft PR ≤ 10 s; 50 outbound calls/s/connection cap.

**Constraints**: No credential/secret in any response, log, activity or sync log (SC-006); Cloud blocks loopback/link-local/metadata/internal destinations on every redirect hop and re-resolution (FR-003); idempotent on redelivery/replay; legacy data untouched by migration; 5,000-item repo list cap; 30-day log retention, 90-day orphan commit retention.

**Scale/Scope**: ~214 legacy workspaces to migrate; monorepos linked to many projects; many deliveries/day per workspace (high-volume tables partitioned by retention cleanup, indexed on `(connection, delivery_id)`).

All former unknowns are resolved in [research.md](./research.md); none remain marked NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles), so it imposes no gates. In its place the plan is checked against the binding repo rules in `AGENTS.md`:

| Gate (source) | Status | Notes |
|---|---|---|
| Use existing languages/frameworks/structure | PASS | Django app code in `apps/api/plane`, web in `apps/web`, shared packages reused |
| Migrations via `makemigrations`, lockfile committed | PASS | Planned: `makemigrations db -n git_sync_*`; lockfile regenerated, never hand-edited |
| Dependencies managed by uv; no unnecessary deps | PASS | No new dependencies |
| All features have unit tests | PASS | Test plan per area in quickstart/tasks |
| Strings in `packages/i18n`, all locales same keys | PASS | `en` source + sync check; use `translate` skill |
| New `.py/.ts/.tsx` carry COPYRIGHT header | PASS | Called out as a task requirement |
| State in MobX `store/`; primitives from propel/blocks | PASS | New `apps/web/store/git-sync` |
| Security: secrets never exposed; SSRF safe | PASS | Reuses `url_security`/Fernet; see research R2, R3 |

**Post-design re-check (after Phase 1)**: PASS. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync-integration/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── rest-api.md          # Internal app API + public API
│   ├── webhooks.md          # Inbound webhook endpoints
│   └── provider-adapter.md  # Provider adapter interface
└── tasks.md             # Phase 2 output (/speckit-tasks - NOT created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/git_sync/              # connection, repository, repository_link, branch,
│   │                                # pull_request, commit, reference, pr_comment,
│   │                                # event_delivery, sync_log (+ __init__ exports)
│   └── (registered in db/models/__init__.py)
├── db/migrations/                   # git_sync schema + legacy-data migration support
├── git_sync/                        # domain layer (no Django views)
│   ├── providers/                   # base.py, github.py, ghes.py, gitlab.py (adapter interface)
│   ├── http.py                      # destination policy + pinned client + CA bundle + redaction + sync-log hook
│   ├── references.py                # identifier extraction + closing keywords
│   ├── automation.py                # state mapping, Completed-group guard, idempotency
│   ├── attribution.py               # personal connection / verified email / bot
│   ├── comments.py                  # PR summary rendering + privacy filtering
│   ├── redaction.py                 # secret scrubbing for logs/headers/bodies
│   ├── bot.py                       # per-workspace Git Sync bot
│   └── legacy_migration.py          # idempotent legacy GitHub import
├── app/views/git_sync/              # connections, repositories, links, development panel,
│   │                                # actions, sync log, settings, oauth callbacks
├── app/serializers/git_sync.py
├── app/urls/git_sync.py             # registered in app/urls/__init__.py
├── api/views/git_sync.py            # public API (read-only dev data, link list/create)
├── api/serializers/git_sync.py
├── api/urls/git_sync.py
├── space/ ... (no change)
├── bgtasks/
│   ├── git_sync_webhook_task.py     # process delivery, fan out to links
│   ├── git_sync_comment_task.py     # debounced PR comment upsert
│   ├── git_sync_cleanup_task.py     # 30-day log / 90-day commit retention (beat)
│   └── git_sync_metrics_task.py     # FR-035 metrics
├── utils/url_security.py            # extended: destination policy + CA bundle (backward compatible)
└── tests/{unit,contract}/git_sync/

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/   # connections, sync log, defaults
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/  # links + mappings
├── app/.../profile connections page                                      # personal OAuth
├── components/git-sync/             # connection form/test results, repo picker, mappings,
│                                    # development panel, create-branch modal, log viewer, banner
├── services/git-sync.service.ts
└── store/git-sync/

packages/types/src/git-sync.ts       # shared TS types
packages/constants/src/endpoints.ts  # (or git-sync.ts) endpoint constants
packages/i18n/src/locales/<lang>/git-sync.json   # new namespace, every locale
```

**Structure Decision**: Web-application layout within the existing monorepo. Backend logic is split into a pure domain package (`plane/git_sync/`) and thin DRF views/Celery tasks following existing `app`/`api`/`bgtasks` conventions; models are added to the `db` app (single migration graph, as all Plane models). Frontend follows the existing settings-page + MobX store + service pattern.

## Complexity Tracking

No constitution violations; nothing to justify.
