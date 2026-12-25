# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Replace the legacy GitHub integration with a Git Sync feature: workspace and personal connections to GitHub (github.com, GHES) and GitLab (gitlab.com, self-managed), per-project repository links, webhook ingestion that links branches/PRs/commits to work items by identifier, a Development panel, per-link state automation, a single PR summary comment, create-branch / draft-PR actions, a masked 30-day sync log, and an idempotent migration of legacy data.

Technical approach: a new Django app-level module set inside the existing `plane` backend (models in `plane/db/models/git_sync/`, views in `plane/app/views/git_sync/` and `plane/api/views/git_sync.py`, provider adapters and services in `plane/git_sync/`, Celery tasks in `plane/bgtasks/git_sync_*.py`), reusing Plane's Fernet encryption, SSRF-safe pinned fetch, issue-activity pipeline, permission classes and Celery/beat. The frontend adds a workspace settings page, project settings section, profile Connections page and a Development panel in the work-item sidebar, using MobX stores and `packages/services`. Details and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (Django 4.2-series + DRF 3.18, Celery 5.5) for the API; TypeScript (strict) + React/React Router + MobX for the web app.

**Primary Dependencies**: existing only — `requests` (via `plane.utils.url_security` pinned fetch), `cryptography` (Fernet via `plane.license.utils.encryption`), `django_celery_beat`, `djangorestframework`. GitHub App JWT signing uses `cryptography` (RS256) with no new package. Frontend: `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`, `@plane/services`, `@plane/types`. No new dependencies expected; any addition goes through `uv add` / `catalog:`.

**Storage**: PostgreSQL (new tables, soft-delete `BaseModel` conventions); Redis (rate-limit counters, 5-second write-back debounce, dedupe fast path); no new object storage.

**Testing**: pytest (`unit`, `contract` markers) in `apps/api/plane/tests/`, run via `docker-compose-test.yml`; provider HTTP is mocked. Frontend: existing per-package vitest setup where present, plus `pnpm check:types`/`check:lint`.

**Target Platform**: Linux server (Docker), Plane Cloud (multi-tenant) and self-managed.

**Project Type**: web application (Django API + React web monorepo).

**Performance Goals**: acknowledge verified webhooks in <1 s (verify + persist + enqueue only); event-to-panel p95 <30 s, median <5 s; ≤1 PR write-back per 5 s; ≤50 provider calls/s per connection.

**Constraints**: credentials write-only and never logged; every outbound call to admin-entered hosts goes through a hardened pinned-fetch wrapper; tenant isolation derived from the delivering connection; idempotent under replay/race; sync-log masking before storage; 30-day log retention, 90-day orphan commit retention.

**Scale/Scope**: 214 legacy workspaces to migrate; up to 5,000 repository listing results; commits panel capped at 20; PR summary collapsible past 10 items.

Items that were open in the spec are resolved in research.md (no NEEDS CLARIFICATION remain).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no project-specific gates to violate. In its place the plan is checked against the binding rules in `AGENTS.md`:

| Rule | Status |
|------|--------|
| Use existing languages/frameworks/structure | Pass — Django app code + Celery + MobX/React in current locations |
| uv-managed deps, no unneeded additions | Pass — no new dependency planned |
| Migrations via `makemigrations`, lockfile committed | Pass — noted in Project Structure |
| Tests for all features | Pass — unit + contract tests per area (see quickstart) |
| i18n: `en` source, all locales same keys; `translate` skill | Pass — planned task |
| COPYRIGHT header on new `.py/.ts/.tsx` | Pass — planned |
| Primitives from `@makeplane/propel`, composites in `@plane/blocks` | Pass |

**Post-design re-check (after Phase 1)**: Pass. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── app-api.md       # Authenticated app endpoints
│   ├── public-api.md    # API-key endpoints
│   └── webhooks.md      # Inbound webhook endpoints + internal provider-adapter contract
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/git_sync/                 # new: connection, repository, link, branch, pull_request,
│   ├── __init__.py                     #      commit, reference, summary_comment, event_delivery,
│   └── *.py                            #      sync_log_entry, workspace settings
├── db/models/__init__.py               # export new models
├── db/migrations/0126_git_sync_*.py    # generated by makemigrations (+ migrations_lockfile.txt)
├── git_sync/                           # new: domain layer (no HTTP views)
│   ├── providers/{base,github,gitlab}.py   # provider adapters (REST, webhook verify, normalisation)
│   ├── http.py                         # hardened outbound client (SSRF policy, CA bundle, log, rate cap)
│   ├── masking.py                      # secret masking for sync log
│   ├── references.py                   # identifier + closing-keyword parsing/resolution
│   ├── attribution.py                  # personal conn → verified email → bot
│   ├── automation.py                   # state mapping, Completed-group rule, activity
│   ├── summary.py                      # PR comment rendering + fingerprint
│   ├── bot.py                          # per-workspace Git Sync bot
│   ├── legacy_migration.py             # idempotent legacy → new records
│   └── flags.py                        # workspace flag + instance settings helpers
├── app/views/git_sync/                 # connections, repositories browser, links, development,
│                                       # actions, sync log, personal connections, OAuth callbacks
├── app/urls/git_sync.py
├── app/serializers/git_sync.py
├── api/views/git_sync.py               # public API (links, development data)
├── api/urls/git_sync.py
├── app/views/git_sync/webhooks.py      # inbound webhook endpoints (unauthenticated, signature-verified)
├── bgtasks/git_sync_ingest.py          # process delivery → upsert → references → automation
├── bgtasks/git_sync_writeback.py       # debounced PR comment updates
├── bgtasks/git_sync_maintenance.py     # log purge (30d), orphan commits (90d), health checks
├── utils/instance_config_variables/    # github.com app / GitHub OAuth / GitLab OAuth settings
└── tests/{unit,contract}/git_sync/

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/   # connections, sync log, comment toggle
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/  # links + automation
├── app/(all)/[workspaceSlug]/(settings)/settings/(account)/connections/  # personal connections
├── app/routes/core.ts                  # route registration
├── components/git-sync/                # connection form, test results, repo browser, mapping form,
│                                       # development panel, sync-log table, legacy banner
├── components/issues/issue-detail/     # mount Development panel + create-branch/draft-PR actions
└── store/git-sync.store.ts             # MobX store (registered in root store)

apps/admin/                             # instance settings form for GitHub app / OAuth / GitLab OAuth
packages/services/src/git-sync/         # API service classes
packages/types/src/git-sync.ts          # shared types
packages/i18n/src/locales/*/git-sync.json  # new namespace, all locales (translate skill)
```

**Structure Decision**: Web-application layout already present in the monorepo. Backend logic goes in a new `plane/git_sync/` domain package so views and Celery tasks stay thin; models follow the existing `plane/db/models/<domain>/` pattern; frontend follows existing settings-page and store conventions. The legacy `plane/db/models/integration/github.py` and its views are left untouched (read-only UI) until the later removal release.

## Complexity Tracking

No constitution violations to justify.
