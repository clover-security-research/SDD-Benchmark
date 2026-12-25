# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync-integration` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync-integration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync replaces the legacy GitHub integration (`GithubRepository`, `GithubRepositorySync`, `GithubIssueSync`, `GithubCommentSync`) with a provider-neutral model covering github.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab. The primary requirements (spec FR-001–FR-050) are:

1. **Connections** — workspace and personal connections, with credentials encrypted and never returned, optional CA bundles, and a per-connection webhook endpoint for self-managed hosts.
2. **Repository links** — one repository row per host, linkable to any number of projects, managed by project admins.
3. **Inbound events** — verified, stored, de-duplicated, then processed asynchronously. Work-item identifiers in branch names, PR/MR titles and descriptions, and commit messages are resolved across the whole workspace and written to a Development panel.
4. **State automation** — per-project mapping of PR/MR events to states, closing keywords, attribution to a Plane member or the Git Sync bot, idempotency, and no backwards moves out of Completed-group states.
5. **Summary comment** — one comment per referencing PR/MR, edited in place and batched.
6. **Actions from Plane** — create a branch and open a draft PR from a work item.
7. **Sync log, replay, legacy migration, and a read-only public API surface.**

**Technical approach (from research.md)**: Extend the existing Django/DRF backend in `apps/api` with a new `git_sync` service package, new models under `plane/db/models/git_sync.py`, Celery tasks in `plane/bgtasks/`, and REST endpoints under `plane/app/`. Provider access goes through a thin `GitProvider` adapter (GitHub REST/App, GitLab REST) built on `requests`. Credentials are encrypted with the existing `plane.license.utils.encryption` helpers. Rate limiting uses the existing Redis client. The web UI goes into `apps/web` (settings page, project Git Sync tab, Development panel, profile "Connections" tab) using MobX stores in `apps/web/store` and services in `apps/web/services`.

## Technical Context

**Language/Version**: Python 3.x (Django 5 / DRF, `apps/api`, managed by uv; version per `apps/api/pyproject.toml`); TypeScript 5 (strict) with React/Next.js for `apps/web`

**Primary Dependencies**: Backend: Django, Django REST Framework, Celery (RabbitMQ broker), `requests`, `cryptography` (Fernet, via existing helper), Redis client. Frontend: MobX stores, `@plane/propel` primitives, `@plane/blocks` for composites, `@plane/i18n` for strings, `@plane/types`, `@plane/constants`

**Storage**: PostgreSQL (new tables; legacy GitHub tables retained until the 1.17 retirement); Redis (rate-limit buckets, short-lived batching keys for summary comments); S3-compatible object storage is not used for this feature

**Testing**: Backend: pytest via `docker-compose-test.yml` (`pytest -m unit` / `-m contract`), with fixtures from `apps/api/plane/tests/factories.py`; provider HTTP mocked with `responses`-style fixtures or `unittest.mock`. Frontend: vitest is used in `packages/*` but `apps/web` has no test script today, so the web test setup is added as part of this feature (see Decision D9)

**Target Platform**: Linux containers (API, Celery workers, web SSR) for Plane Cloud and self-managed deployments; providers reached over HTTP(S) from the Plane API container, including private-network hosts

**Project Type**: Web application (Django API + Next.js frontend monorepo), an existing multi-app product

**Performance Goals**: 95% of referencing events visible in the Development panel within 30 s (median < 5 s) (SC-002); inbound webhook acknowledgment at p95 < 500 ms (verify → store → enqueue only); summary comment ≤ 1 edit per PR per 5 s (FR-030); outbound provider calls ≤ 50/s per connection (FR-039)

**Constraints**: No host configuration change for self-managed hosts (FR-002); credentials write-only and masked in logs (FR-010, FR-043); redirects followed (FR-041); list results paginated to 5,000 items (FR-040); workspace-scoped permissions identical to the application's (FR-049); deliveries rejected unless signature verifies (FR-006); the existing AGPL-3.0 header on each new `.py`, `.ts` and `.tsx` file (`COPYRIGHT.txt` check)

**Scale/Scope**: 214 workspaces with legacy data to migrate (SC-008); workspace-wide identifier resolution; 30-day log retention; 90-day retention for unreferenced commits (Assumption Q4); four provider host types (github.com, GHES, gitlab.com, self-managed GitLab); v1 excludes Bitbucket, Azure DevOps, Gitea, two-way issue sync and code browsing

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders `[PRINCIPLE_1_NAME]` … `[GOVERNANCE_RULES]`); it contains no ratified principles. No constitutional gate can therefore fail. In its place the plan applies the repository's `AGENTS.md` conventions as the operative gates:

| Convention (AGENTS.md) | How this plan complies |
|---|---|
| Internal deps via `workspace:*`, external via `catalog:` | Web additions use existing catalog entries; any new npm dep is added to the catalog first |
| TypeScript strict, all files typed | All new `.ts`/`.tsx` typed; no `any` in new service contracts |
| MobX stores in each app's `store/` | Git Sync store in `apps/web/store/git-sync/`; nothing cross-app, so nothing in `packages/shared-state` |
| Primitives from `@makeplane/propel`; composites in `@plane/blocks` | Settings tables, dialogs and pickers reuse propel; only reusable Plane-specific composites (Development panel, connection card) go to `@plane/blocks` subpaths if shared across web/space; otherwise they stay in `apps/web/components/git-sync/` |
| All features require unit tests | Every service, provider adapter, webhook verifier, attribution rule and endpoint has tests (see Testing) |
| Backend uv-managed; commit `pyproject.toml` and `uv.lock` together | Any new Python dependency is added via `uv add` and committed with the lockfile. The plan adds none by default (`requests` and `cryptography` are already present) |
| Migrations via `makemigrations`; never edit the lockfile by hand | All schema changes generated with `makemigrations`; `migrations_lockfile.txt` regenerated by the command |
| Copyright header on new `.py`/`.ts`/`.tsx` | Required on every new source file |
| Translations: `en` is source; keys mirrored across locales | All new UI strings go to `packages/i18n/src/locales/en/*.json` and every locale is kept in sync (`pnpm --filter=@plane/i18n sync:check`) |
| PRs target `preview` | Stated for the implementation phase |

**Gate result**: PASS (no unjustified violations). The only gap is that the constitution itself is unfilled; this is recorded as a process note, not a violation.

## Decisions Made Without a Human Reviewer

Nobody was available to answer questions during this run, so the following choices were made and are recorded here so they can be revisited:

- **D1 — Module location.** Backend service code lives in a new package `apps/api/plane/git_sync/` (provider adapters, verification, attribution, reference parsing, summary rendering). Models stay in `apps/api/plane/db/models/git_sync.py` to follow the existing model-package convention. Views go to `apps/api/plane/app/views/git_sync/` and URLs to `apps/api/plane/app/urls/git_sync.py`. Celery tasks go to `apps/api/plane/bgtasks/git_sync_*.py`.
- **D2 — Legacy coexistence.** Legacy tables and endpoints are not dropped. A data migration copies legacy rows into the new tables and records each source row in a `GitSyncLegacyMapping` table, which makes the migration idempotent and resumable (FR-047). Deletion of legacy tables waits for the 1.17 release (Assumption "Legacy retirement").
- **D3 — Credential encryption.** Reuse `plane.license.utils.encryption.encrypt_data` / `decrypt_data` (Fernet, key derived from `SECRET_KEY`). Consequence to document: rotating `SECRET_KEY` invalidates stored credentials, so admins must re-enter them. A dedicated KMS-style key is out of scope for v1.
- **D4 — Feature flag.** No feature-flag system exists in the codebase today. Git Sync is gated by a `GitSyncWorkspaceSettings` row per workspace with `enabled` (default false on Cloud beta, true on self-managed via an instance configuration variable, FR-046) and `summary_comment_enabled` (default true, FR-032).
- **D5 — Inbound endpoints.** Provider deliveries use `csrf_exempt`, `AllowAny` DRF views with mandatory signature verification (HMAC-SHA256 for GitHub `X-Hub-Signature-256`; constant-time token compare for GitLab `X-Gitlab-Token` against the stored secret). Shared GitHub App delivery address for github.com (FR-006); per-connection address for self-managed hosts (FR-005).
- **D6 — Async processing and ordering.** Verified deliveries are stored in `GitSyncDelivery` first, then `transaction.on_commit` enqueues `git_sync_process_delivery`. De-duplication uses a unique constraint on `(host, delivery_id)`; processing is idempotent by `(work_item, source_key)` unique constraints.
- **D7 — Rate limiting.** Redis token bucket keyed by connection id, 50 calls/s (FR-039). Retry policy: exponential backoff for 5xx and network errors, honor `Retry-After` / `RateLimit-Reset` for 429 and secondary limits, capped attempts.
- **D8 — Summary comment batching.** A per-PR debounce key in Redis with a 5 s window; a Celery task with `countdown` flushes the latest content fingerprint (FR-030, SC-006).
- **D9 — Web test tooling.** `apps/web` has no unit-test runner configured. The implementation adds a `vitest` configuration to `apps/web` using the catalog version already used by `packages/*`. Pure UI logic (branch-name preview, grouping) is covered there; service contracts are covered by the Python tests.
- **D10 — Public API scope.** Read-only development-information endpoint plus list/create repository links, added under the existing public API router (`plane/api/`), reusing `APIToken` auth and existing project permissions (FR-049, FR-050).
- **D11 — Identifier resolution.** Identifier = `Project.identifier` (uppercase, max 12 chars) + `-` + `Issue.sequence_id`, resolved workspace-wide and excluding soft-deleted and archived items (spec Edge Case "deleted or archived"). Regex is case-insensitive and only matches plain text outside fenced code blocks (spec Assumptions, Reference rules).
- **D12 — Git Sync bot.** Created as a `User` with `is_bot=True` per workspace on first connection and referenced from `GitSyncWorkspaceSettings.bot_user`. It is added as a project admin on every project with a linked repository (FR-024), following the pattern of `WorkspaceIntegration.actor`.
- **D13 — Personal connections.** Modelled as `GitConnection` with `scope=personal` (see data-model.md), not as a separate table. The "personal connection" wording in the spec and this plan refers to that scope.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync-integration/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── inbound-provider-webhooks.md
│   ├── internal-app-api.md
│   └── public-api.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── plane/
│   ├── git_sync/                              # NEW: provider-neutral service package
│   │   ├── __init__.py
│   │   ├── providers/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                        # GitProvider protocol, error categories
│   │   │   ├── github.py                      # github.com + GHES (REST, GitHub App auth)
│   │   │   └── gitlab.py                      # gitlab.com + self-managed (REST, tokens)
│   │   ├── http.py                            # requests session: CA bundle, timeouts, redirects, pagination (≤5000), retries
│   │   ├── ratelimit.py                       # Redis token bucket, 50 calls/s per connection
│   │   ├── verification.py                    # HMAC / token verification of inbound deliveries
│   │   ├── references.py                      # identifier extraction, code-block stripping, closing keywords
│   │   ├── resolution.py                      # workspace-wide identifier → Issue resolution
│   │   ├── attribution.py                     # FR-023 order: personal connection → email match → bot
│   │   ├── automation.py                      # state mapping, completed-group guard, idempotency
│   │   ├── summary.py                         # summary comment rendering and fingerprinting
│   │   ├── redaction.py                       # header/secret masking for the sync log
│   │   ├── legacy_migration.py                # legacy GitHub → Git Sync copy, idempotent
│   │   └── exceptions.py
│   ├── db/models/git_sync.py                  # NEW: models (see data-model.md)
│   ├── db/migrations/0126_git_sync_*.py       # NEW: generated by makemigrations (not hand-written)
│   ├── app/views/git_sync/                    # NEW: internal REST endpoints (workspace + project + profile)
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── personal_connection.py
│   │   ├── repository.py
│   │   ├── link.py
│   │   ├── automation.py
│   │   ├── development.py                     # Development panel reads (work item scope)
│   │   ├── actions.py                         # create branch, open draft PR
│   │   ├── log.py                             # sync log + replay
│   │   └── webhook.py                         # inbound: shared GitHub App + per-connection
│   ├── app/urls/git_sync.py                   # NEW: routes, included from plane/app/urls
│   ├── api/views/git_sync.py                  # NEW: public API read-only + link CRUD
│   ├── api/urls/git_sync.py                   # NEW: routes for public API
│   ├── bgtasks/git_sync_process_delivery.py   # NEW: process a stored delivery
│   ├── bgtasks/git_sync_summary_comment.py    # NEW: debounced summary comment update
│   ├── bgtasks/git_sync_actions.py            # NEW: create branch / draft PR
│   ├── bgtasks/git_sync_retention.py          # NEW: 30-day log, 90-day unreferenced commit cleanup
│   ├── bgtasks/git_sync_webhook_registration.py  # NEW: auto-register webhooks where token permits
│   ├── bgtasks/git_sync_legacy_migration.py   # NEW: triggered from settings page
│   ├── settings/common.py                     # EDIT: CELERY beat schedule entries, Git Sync flags
│   └── tests/
│       ├── unit/git_sync/                     # NEW: unit tests (pytest -m unit)
│       │   ├── test_references.py
│       │   ├── test_resolution.py
│       │   ├── test_verification.py
│       │   ├── test_attribution.py
│       │   ├── test_automation.py
│       │   ├── test_summary.py
│       │   ├── test_redaction.py
│       │   ├── test_ratelimit.py
│       │   ├── test_legacy_migration.py
│       │   └── test_providers_github.py / test_providers_gitlab.py
│       ├── contract/app/test_git_sync_*.py    # NEW: endpoint contract tests (pytest -m contract)
│       └── contract/api/test_git_sync_*.py    # NEW: public API contract tests

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx   # NEW: workspace connections, sync log, migration banner
├── app/(all)/[workspaceSlug]/(projects)/[projectId]/settings/git-sync/page.tsx   # NEW: project links and automation mapping
├── app/(all)/[workspaceSlug]/(settings)/settings/profile/...connections/           # NEW: personal connections tab
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/          # EDIT: legacy page read-only + banner
├── components/git-sync/                       # NEW: feature components (connection form, test-connection panel, repo picker, link table, mapping form, sync log table, development panel, action buttons)
├── services/git-sync/                         # NEW: typed API service classes (extends APIService)
├── store/git-sync/                            # NEW: MobX stores (connections, links, development, log), registered in root.store.ts
├── vitest.config.ts                           # NEW: unit test config (D9)
└── tests/git-sync/                            # NEW: unit tests for pure UI logic

packages/i18n/src/locales/en/git-sync.json     # NEW: source strings
packages/i18n/src/locales/<lang>/git-sync.json # NEW: every locale mirrors en keys (translate skill)
packages/types/src/git-sync.ts                 # NEW: shared DTO types used by web and any shared consumer
```

**Structure Decision**: Web application (Option 2 in the template, adapted to the repo). Backend and frontend follow the existing Plane layout: Django app `plane` with `db`, `app` (internal API), `api` (public API), `bgtasks` (Celery), and a new `git_sync` service package; Next.js `apps/web` with `app/`, `components/`, `services/`, and `store/`. No new top-level app or package is created. The public API surface is kept separate from the internal `app` surface, as in the existing code.

## Phase 0 Output

See [research.md](./research.md). All NEEDS CLARIFICATION items from Technical Context are resolved there.

## Phase 1 Output

- [data-model.md](./data-model.md) — entities, fields, constraints, state transitions.
- [contracts/inbound-provider-webhooks.md](./contracts/inbound-provider-webhooks.md), [contracts/internal-app-api.md](./contracts/internal-app-api.md), [contracts/public-api.md](./contracts/public-api.md).
- [quickstart.md](./quickstart.md) — validation guide.

## Post-Design Constitution Re-check

Re-evaluated after Phase 1. The constitution remains unfilled, so there are still no principle gates. Against the AGENTS.md conventions table above, the design introduces no new top-level app, no new external dependency (provider calls use `requests`, which the repo already uses), no hand-edited migration lockfile, and keeps credentials write-only. **Gate result: PASS.**

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations to justify. The notable complexity is deliberate and traced to spec requirements rather than to design preference:

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Two coexisting schemas (legacy GitHub tables + Git Sync tables) for one release | FR-047 requires no data loss and resumable migration; SC-008 needs 214 workspaces migrated | Dropping legacy tables immediately would lose data and break 214 workspaces; retirement is in 1.17 per PRD |
| Separate inbound public endpoints (shared GitHub App + per-connection) | FR-005, FR-006 require a shared address for github.com and per-connection secrets for self-managed hosts | A single endpoint cannot carry per-host secrets without a routing key, and per-connection routing is what makes self-managed setup need no Plane host change |
| Redis token bucket for outbound calls | FR-039 mandates 50 calls/s per connection across Celery workers | An in-process limiter would not hold across multiple workers |
