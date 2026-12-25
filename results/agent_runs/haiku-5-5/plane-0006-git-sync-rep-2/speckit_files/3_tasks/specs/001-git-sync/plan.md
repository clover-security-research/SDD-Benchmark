# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` (directory name only; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync connects GitHub.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab to a Plane workspace. It links repositories to projects, recognizes work item identifiers (`<PROJECT IDENTIFIER>-<number>`) in branch names, PR/MR titles and descriptions, and commit messages, and shows the linked branches, PRs/MRs and commits in a Development panel on each work item. Merged/opened/closed PR events move referenced work items through project-mapped states, credited to a matched Plane user or to a per-workspace bot user. Plane also maintains one summary comment per referencing PR, lets members create branches and draft PRs from work items, and keeps a 30-day sync log with replay.

Technical approach (from [research.md](./research.md)):

- A new Django app package `plane.git_sync` inside `apps/api` (models, services, provider adapters, webhook views, Celery tasks), following the existing `plane/db/models/*`, `plane/app/views/*`, `plane/bgtasks/*` split by reusing those locations for thin glue and keeping provider logic in one package.
- Inbound webhooks are verified against the per-connection secret (or the GitHub App secret), persisted as `GitInboundDelivery` rows de-duplicated by provider delivery ID, answered with HTTP 202, and processed asynchronously on Celery.
- Outbound provider calls go through one HTTP client wrapper with per-connection rate limiting (Redis token bucket, 50 calls/s), retry on 429/5xx honouring `Retry-After`, pagination, redirect following, per-call sync-log capture with credential redaction, and a per-connection CA bundle.
- Credentials and webhook secrets are encrypted with the existing Fernet helper in `plane/license/utils/encryption.py`, reused through a thin field wrapper, and are never serialized back.
- Automation is idempotent: every automated change is keyed by `(provider, delivery or event key, work item, target state)` and skipped when already applied; Completed-group states are never moved backwards.
- Frontend work lives in `apps/web` (workspace settings under the existing `integrations` route, project settings, the work item Development panel, profile connections), using the existing `apps/web/services` and MobX store conventions.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`, `requires-python >=3.12,<3.13`); TypeScript (strict) with React 18 in `apps/web`

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3 with django_celery_beat, django-redis 7.0.0, requests 2.33.0 (already used for webhook delivery with an SSRF-aware TLS adapter), cryptography 50.0.0 (Fernet, via `plane/license/utils/encryption.py`), drf-spectacular 0.29.0 for OpenAPI. Frontend: existing MobX stores and `apps/web/services` API client conventions; UI from `@makeplane/propel` and composite components from `@plane/blocks`. No new third-party provider SDK is planned; GitHub and GitLab are called over REST with `requests`.

**Storage**: PostgreSQL (new tables, see [data-model.md](./data-model.md)); Redis for the outbound rate limiter, Celery broker and short-lived de-duplication locks. Sync log and unlinked-repository commit records are purged by a periodic Celery beat task.

**Testing**: pytest with markers `unit`, `contract`, `smoke` (`apps/api/plane/tests`, see `apps/api/plane/tests/TESTING_GUIDE.md`), run via `docker-compose-test.yml`. Provider HTTP is faked at the adapter boundary (recorded fixtures for GitHub and GitLab payloads). Frontend tests follow the existing per-package framework in `apps/web`.

**Target Platform**: Linux containers (Plane Cloud and self-managed Docker/Kubernetes); browsers supported by the current web app.

**Project Type**: Web application (Django API + Celery workers + React Router web app in a pnpm/turbo monorepo).

**Performance Goals**: Event-to-visible latency p95 ≤ 30 s, median < 5 s (FR-022, SC-002); webhook acknowledgment before processing (FR-044); outbound calls ≤ 50/s per connection (FR-045); at most one summary-comment edit per PR per 5 s; repository picker returns at most 5,000 entries (edge cases); Development panel loads its latest 20 commits in one query.

**Constraints**: No change to Plane's infrastructure for private-network hosts (FR-002) — the admin-entered base address is used exactly as entered; credentials never returned after save (FR-007, SC-003); event verification before any write (FR-041); no state change without a Plane actor (FR-027, FR-032); sync-log retention 30 days (FR-051); no payloads in error reports (FR-049); feature gated by a workspace-level flag that defaults to off on Cloud beta and on for self-managed 1.16 (FR-059).

**Scale/Scope**: Up to 214 legacy GitHub integration workspaces to migrate (SC-008); unbounded repositories per workspace, bounded by provider pagination at 5,000 items per list; 63 functional requirements (FR-001 to FR-063) across 8 user stories.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles, governance rules or section content. No constitution gate can therefore be evaluated, and none is treated as violated. The gate result is recorded as **PASS (no ratified principles)**, with these repository-level rules applied instead, taken from `AGENTS.md`:

- Backend dependencies are managed with uv: any new package is added with `uv add <pkg>==<version>` and both `pyproject.toml` and `uv.lock` are committed. The plan introduces no new runtime dependency; `requests`, `cryptography`, `redis` and `celery` are already declared.
- Migrations are generated with `makemigrations` and commit `apps/api/migrations_lockfile.txt` with them; the lockfile is never edited by hand.
- Tests are required for every feature: `unit` for models, services, the provider adapters and the rate limiter; `contract` for every endpoint in [contracts/](./contracts/); `smoke` for the webhook-to-Development-panel path.
- New `.py`, `.ts` and `.tsx` files carry the `COPYRIGHT.txt` header.
- Workspace imports use `workspace:*`; primitives come from `@makeplane/propel`; composite components live in `@plane/blocks`.
- All user-visible strings are added to `packages/i18n/src/locales/en` and synced to other locales with the `translate` workflow.
- Pull requests target `preview`.

**Gate result (pre-research)**: PASS. No violations, so Complexity Tracking is needed only for the new app package (see below).

**Re-check (post-design)**: PASS. The data model, contracts and quickstart keep to the same rules: new tables are reached through migrations, every endpoint has a contract test, and credentials are write-only (data-model.md, contracts/app-api.md). The admin-entered private base address (research R4) is the one decision that needs a security review before release; it is a requirement of FR-002, not a violation.

**Open risks carried to tasks**: (1) SSRF policy for private base addresses (R4); (2) `SECRET_KEY`-derived encryption makes key rotation destructive (R5); (3) the Development panel's permission reuse must be confirmed in the code (research open items).

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── app-api.md       # Internal web-app REST API (workspace, project, profile, sync log)
│   ├── inbound-webhooks.md  # Provider → Plane webhook endpoints and verification
│   └── public-api.md    # Public API v1 (read-only Development info, repository links)
├── checklists/          # Created by /speckit-checklist
└── tasks.md             # Phase 2 output (/speckit-tasks command — NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/plane/
├── git_sync/                              # NEW Django app package (feature core)
│   ├── __init__.py
│   ├── apps.py
│   ├── constants.py                       # Event names, closing keywords, identifier regex
│   ├── crypto.py                          # EncryptedTextField wrapper over license/utils/encryption.py
│   ├── http/
│   │   ├── client.py                      # Outbound client: rate limit, retry, pagination, redirects, sync log
│   │   ├── ratelimit.py                   # Redis token bucket per connection (50 calls/s)
│   │   └── redaction.py                   # Credential-header and body redaction before logging
│   ├── providers/
│   │   ├── base.py                        # Provider protocol (verify, parse, list repos, comment, branch, PR)
│   │   ├── github.py                      # GitHub.com and GitHub Enterprise Server adapter
│   │   └── gitlab.py                      # gitlab.com and self-managed GitLab adapter
│   ├── services/
│   │   ├── connections.py                 # Create/test/update/remove connections; webhook registration
│   │   ├── identity.py                    # Actor resolution: personal connection → unique email → bot
│   │   ├── references.py                  # Identifier extraction and workspace-wide resolution
│   │   ├── development.py                 # Branch/PR/commit upserts and Development panel queries
│   │   ├── automation.py                  # Closing keywords, state mappings, Completed-group guard
│   │   ├── summary_comment.py             # PR summary comment render and debounced edit
│   │   ├── actions.py                     # Create branch / open draft PR from a work item
│   │   ├── migration.py                   # Legacy GitHub integration → Git Sync
│   │   └── sync_log.py                    # Inbound/outbound log writes, replay, retention
│   ├── tasks.py                           # Celery tasks: process_delivery, update_summary_comment, purge_logs, migrate_legacy_github
│   ├── webhooks.py                        # Inbound endpoints (verify, store, de-duplicate, 202)
│   └── migrations/                        # Generated with makemigrations; lockfile committed
├── db/models/git_sync.py                  # Models re-exported from plane.db.models (keeps the existing convention)
├── app/views/git_sync/                    # Workspace/project/profile REST endpoints (DRF)
│   ├── connection.py
│   ├── repository.py
│   ├── settings.py
│   ├── sync_log.py
│   └── development.py                     # Work item Development panel endpoint
├── app/urls/git_sync.py                   # Registered in plane/app/urls/__init__.py
├── api/views/git_sync.py                  # Public API v1 read-only Development + repository links
├── api/urls/git_sync.py                   # Registered in plane/api/urls/__init__.py
├── bgtasks/                               # Only if a shared helper is needed; Git Sync tasks live in plane/git_sync/tasks.py
└── tests/
    ├── unit/git_sync/                     # Models, identity, references, automation, rate limiter, redaction, crypto
    ├── contract/app/test_git_sync_*.py    # App endpoints
    ├── contract/api/test_git_sync_*.py    # Public API endpoints
    ├── smoke/test_git_sync_flow.py        # Webhook → Development panel → state change → summary comment
    └── fixtures/git_sync/                 # Recorded GitHub and GitLab payloads (secrets scrubbed)

apps/api/plane/db/models/integration/github.py   # Legacy models kept read-only until release 1.17 (FR-058)

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/   # Existing route: Git Sync tab/page and legacy read-only notice
├── app/(all)/[workspaceSlug]/(projects)/projects/(detail)/[projectId]/settings/  # Project Git Sync settings (repository links, state mappings)
├── components/git-sync/                   # Connection form, connection test, repository picker, sync log table
├── components/issues/…/development/       # Work item Development panel (location to confirm in tasks phase)
├── services/git-sync/                     # API clients (git-sync.service.ts) following services/integrations/*.service.ts
└── store/git-sync/                        # MobX store for connections, links and sync log, per store/ conventions
```

**Structure Decision**: Option 2 (web application) from the template, using the existing monorepo layout. Backend logic sits in one new Django app package, `plane.git_sync`, because it has its own models, background tasks, outbound HTTP client and provider adapters, and an app package keeps those boundaries testable. Thin endpoint modules follow the existing `plane/app/views/<area>/` and `plane/api/views/` split and are registered in the existing URL modules. Frontend code is added alongside the existing integration UI under `apps/web` and does not create a new app. The legacy GitHub models stay where they are and are read by the migration service.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following deliberate deviations from the simplest layout are recorded for review:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New Django app package `plane.git_sync` (not just models in `plane/db/models`) | Feature spans models, Celery tasks, provider adapters, an outbound HTTP client with rate limiting and log capture, and webhook handlers; these need separate unit-test boundaries | Putting it into `plane/db/models/integration` and `plane/app/views` would spread one feature over four packages and make the adapters hard to fake in tests |
| Custom Fernet-backed encrypted field | FR-007 requires encrypted credentials; the only existing encryption helper is for instance configuration values | Storing plaintext JSON (as the legacy `GithubRepositorySync.credentials` does) fails FR-007 and SC-003 |
| Separate `GitSyncInboundDelivery` and `GitSyncLogEntry` tables | Inbound deliveries must be replayable and de-duplicated by delivery ID; outbound calls need 30-day retention separate from the activity history | Reusing `IssueActivity` or the webhook log would mix retention and replay semantics |
