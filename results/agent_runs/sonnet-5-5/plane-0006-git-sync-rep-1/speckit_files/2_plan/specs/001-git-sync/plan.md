# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Replace the legacy GitHub integration (`plane/db/models/integration/github.py`) with a provider-agnostic Git Sync
feature: workspace and personal **connections** (GitHub App on github.com, customer-registered GitHub App on GHES,
GitLab group/personal tokens), **repository links** per project with state-automation mappings, signed webhook
intake that stores deliveries and processes them in Celery, a reference matcher that attaches branches/PRs/commits
to work items, a state-automation engine with attribution and idempotency, a single in-place PR summary comment,
create-branch / draft-PR actions, a 30-day sync log with replay, a one-time legacy migration, a read-only public API
and a web UI (workspace settings, project settings, profile, work-item Development panel).

Technical approach (details in [research.md](./research.md)): a new Django model package `plane/db/models/git_sync/`
plus a framework-free service package `plane/git_sync/` (providers, matcher, automation, summary, outbound client),
thin DRF views in `plane/app/views/git_sync/` and `plane/api/views/git_sync.py`, Celery tasks in
`plane/bgtasks/git_sync_*.py`, reuse of `pinned_fetch*` (SSRF-safe, DNS-pinned) and `plane.license.utils.encryption`
(Fernet), and a React/MobX UI in `apps/web` with typed services in `packages/services` and strings in `packages/i18n`.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, uv-managed); TypeScript (strict) for `apps/web`, `packages/*`

**Primary Dependencies**: Django + Django REST Framework 3.18, Celery 5.5 (+ beat, Redis broker), `requests` 2.33
(through `plane.utils.url_security`), `cryptography` (Fernet, already present), PyJWT 2.15 (already a direct dependency) for RS256 GitHub
App JWTs (no new backend dependency), React Router + MobX + SWR in
`apps/web`, `@makeplane/propel` primitives and `@plane/blocks` composites

**Storage**: PostgreSQL (new tables, one Django migration set in the `db` app, lockfile updated by `makemigrations`);
Redis for rate limiting, per-PR comment-refresh debounce and delivery locks; no new object storage

**Testing**: pytest + pytest-django in Docker (`docker-compose-test.yml`) with markers `unit`, `contract`, `smoke`;
provider HTTP faked at the `requests` layer; frontend: existing per-package unit-test framework (vitest where present),
`pnpm check` (format, OxLint, types)

**Target Platform**: Linux server (Plane API, Celery workers) and browser SPA; both Plane Cloud and self-managed

**Project Type**: Web application — monorepo (`apps/api` Django backend, `apps/web` frontend, shared `packages/*`)

**Performance Goals**: webhook ack < 1 s (verify + persist + enqueue only); event→panel median < 5 s, p95 < 30 s;
PR comment refresh batched within 5 s; 50 provider calls/s/connection cap

**Constraints**: credentials never leave the server (not in responses, logs, sync log, Sentry); outbound calls only via
the SSRF-safe client with redirect re-validation and no cross-host credential forwarding; per-workspace data isolation;
idempotent processing; no change to host config for self-managed Git; 30-day log retention

**Scale/Scope**: 214 legacy workspaces to migrate; ≤ 5,000 repositories listed per connection; ≤ 20 commits shown per item;
9 user stories, 45 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no
constitution gates to evaluate. In its place the binding rules are the repository's `AGENTS.md`, which this plan is
checked against:

| Gate (source: AGENTS.md) | Status | How the plan complies |
|---|---|---|
| Use existing languages/frameworks and structure | PASS | Django models/views/Celery in `apps/api`; React/MobX in `apps/web`; shared code in `packages/*` |
| Backend deps via uv; commit `pyproject.toml` + `uv.lock` | PASS | No new dependency expected (PyJWT, cryptography, requests present); if one is needed, `uv add` |
| Migrations via `makemigrations -n`, lockfile committed, never hand-edited | PASS | Planned in `db` app; data migration is a runtime service, not a schema migration |
| All features need unit tests; Docker test stack | PASS | Test layout in Project Structure; see quickstart |
| Strict TS, camelCase/PascalCase, oxfmt/OxLint | PASS | Applies to all new TS |
| MobX stores in app `store/`; shared stores in `packages/shared-state` | PASS | Git Sync store in `apps/web/store/git-sync` (web-only) |
| Primitives from `@makeplane/propel`, composites in `@plane/blocks` | PASS | No new primitives |
| Translations: `en` source of truth, same keys in every locale, `translate` skill, `sync:check` | PASS | New `git-sync` namespace; tasks include all locales |
| New `.py/.ts/.tsx` need `COPYRIGHT.txt` header | PASS | Task checklist item |
| Error handling: try/except with typed errors, logged | PASS | `GitSyncError` hierarchy + `log_exception` with no payloads (FR-039) |

Post-design re-check (after Phase 1): all gates still PASS; no Complexity Tracking entries required.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── rest-api.md      # Session-authenticated app API (/api/workspaces/...)
│   ├── public-api.md    # API-key read-only + links endpoints (/api/v1/...)
│   └── webhooks.md      # Inbound provider delivery contract
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/git_sync/            # new: connection, repository, link, branch, pull_request, commit,
│   │                              #      reference, summary_comment, delivery, sync_log, settings
│   └── __init__.py                # re-exported from plane/db/models/__init__.py
├── db/migrations/                 # generated: 0126_git_sync_* (+ migrations_lockfile.txt rewrite)
├── git_sync/                      # new framework-light domain package
│   ├── errors.py                  # GitSyncError hierarchy
│   ├── client.py                  # outbound client: destination policy, CA bundle, retries, rate limit, sync-log
│   ├── masking.py                 # secret masking for headers/URLs/bodies
│   ├── providers/{base,github,gitlab}.py   # normalise payloads, call provider APIs, verify signatures
│   ├── matcher.py                 # identifier extraction + resolution
│   ├── ingest.py                  # persist normalised branch/PR/commit + references
│   ├── automation.py              # mappings, closing keywords, ordering, no-backwards, attribution
│   ├── attribution.py             # personal connection → email → bot
│   ├── summary.py                 # PR comment render + fingerprint + disclosure rules
│   ├── actions.py                 # create branch / draft PR
│   ├── legacy_migration.py        # one-time idempotent migration of GithubRepository*/WorkspaceIntegration
│   └── flags.py                   # workspace flag check
├── app/views/git_sync/            # connections, repositories, links, development panel, actions, log, settings
├── app/urls/git_sync.py
├── api/views/git_sync.py          # public API (read-only development data, links list/create)
├── api/urls/git_sync.py
├── git_sync/webhooks.py           # unauthenticated intake views (verify → store → ack → enqueue)
├── bgtasks/git_sync_task.py       # process_delivery, refresh_summary_comment, cleanup (beat), connection health
├── license/ …                     # instance config variables for github.com app + personal OAuth apps
└── tests/{unit,contract}/git_sync/

apps/web/
├── app/routes/ (core.ts)          # workspace settings "Git Sync", project settings "Git Sync", profile "Connections"
├── components/git-sync/           # connections, link picker, automation form, sync log, development panel, actions
├── store/git-sync/                # MobX store
└── services → packages/services/src/git-sync/

packages/types/src/git-sync.ts     # shared DTO types
packages/i18n/src/locales/*/git-sync.json   # new namespace in every locale
```

**Structure Decision**: Extend the existing monorepo layout: backend domain logic isolated in `plane/git_sync/` so the
Celery tasks, DRF views and tests share one tested core; models under `plane/db/models/` like every other Plane model;
UI in `apps/web` (not `admin`/`space`) because settings, profile and work-item panel all live there. The instance-level
GitHub App / OAuth app settings are added to the existing instance configuration variables (surfaced in `apps/admin`
through the existing generic configuration UI — no new admin screens).

## Complexity Tracking

No constitution violations; no entries required.
