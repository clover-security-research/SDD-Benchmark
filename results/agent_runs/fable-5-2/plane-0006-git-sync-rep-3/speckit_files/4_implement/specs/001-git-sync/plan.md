# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync connects a Plane workspace to GitHub (github.com, GitHub Enterprise Server) and GitLab (gitlab.com, self-managed) so that branches, PRs and commits mentioning a work item show up on it, drive state automation, get a single summary comment, and can be started from the work item.

Technical approach (details in [research.md](./research.md)):

- **Backend** — new models in the existing `db` Django app, a `plane/utils/git_sync/` service package (provider clients, destination policy, redaction, reference parsing, attribution, comment rendering), session-authenticated endpoints under `/api/workspaces/<slug>/git-sync/…`, unauthenticated signature-verified webhook endpoints under `/api/git-sync/webhooks/…`, read/link endpoints in the public `/api/v1/` API, instance-admin endpoints under `/api/instances/git-sync/…`, and Celery tasks for event processing, summary comments and retention.
- **Outbound calls** — one client for every provider request, built on the repository's existing SSRF-pinned fetch (`plane/utils/url_security.py`), extended with per-connection CA bundles, an instance-admin-managed approved-destination list stored in the database, same-origin-only redirects/pagination, a per-connection rate limit, and masking before anything is logged.
- **Tenant isolation** — repositories, code activity, deliveries and de-duplication are all keyed by the *connection* that authenticated them; references resolve only into projects linked to that repository through that connection.
- **Frontend** — workspace/project/profile settings pages, a Development section and two actions on the work-item detail in `apps/web`; a Git Sync configuration page in `apps/admin`; types, constants, services and i18n strings in the shared packages.
- **No new runtime dependencies** — `requests`, `PyJWT`, `cryptography`, Celery, Redis and OpenTelemetry are already pinned in `apps/api/pyproject.toml`.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript, strict mode (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2 + Django REST Framework 3.18, Celery 5.5 (RabbitMQ broker), `requests` 2.33 (pinned-IP adapter), `PyJWT` 2.15 + `cryptography` 50 (GitHub App JWTs, Fernet), `django-redis`; React + React Router (framework mode) + MobX + SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`

**Storage**: PostgreSQL (new tables via migrations in `apps/api/plane/db/migrations` and `apps/api/plane/license/migrations`, plus `migrations_lockfile.txt`); Redis for rate limits, OAuth state, comment debouncing and installation-token caching

**Testing**: pytest (`unit` and `contract` markers) in the `docker-compose-test.yml` stack for `apps/api`; vitest for `packages/services`; `pnpm check` (oxfmt, OxLint, `tsc`) for all TypeScript; `pnpm --filter=@plane/i18n sync:check` for locale files

**Target Platform**: Linux containers — Plane Cloud (multi-tenant, `IS_SELF_MANAGED = False`) and self-managed Plane (`IS_SELF_MANAGED = True`)

**Project Type**: Web application in a pnpm/turbo monorepo (Django API + Celery workers, React web and admin apps, shared TypeScript packages)

**Performance Goals**: webhook acknowledgement < 1 s (FR-023); event → Development panel p50 < 5 s, p95 < 30 s (SC-002); summary comment current within 1 min, batched per PR within 5 s (SC-007, FR-054); branch / draft-PR action < 5 s (SC-008)

**Constraints**: outbound ≤ 50 calls/s per connection, time-bounded, retried with provider back-off hints (FR-054); inbound body ≤ 5 MB with per-connection and per-IP rate limits (FR-022); credentials and webhook secrets encrypted and write-only (FR-006); no request to an unapproved internal destination, including redirects and pagination (FR-003, FR-004); certificate verification cannot be disabled (FR-002); sync log kept 30 days with secrets masked (FR-046, FR-047); repository listings stop at 5,000 items; ≤ 50 references per PR/branch/commit

**Scale/Scope**: 214 legacy workspaces to migrate; 4 provider variants behind 2 provider clients; 14 new tables, 1 altered; ~35 endpoints across 4 API surfaces; 6 web settings/detail surfaces and 1 admin page; 55 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only, no ratified principles), so it defines no gates. Nobody is available to ratify one, so the gates below are taken from the binding project rules in `AGENTS.md` and from the spec's own non-negotiable requirements. This choice is recorded in [research.md](./research.md) (R-0).

| # | Gate | Source | Pre-research | Post-design |
|---|------|--------|--------------|-------------|
| G1 | Use the repository's existing languages, frameworks, structure and conventions; no new stack | AGENTS.md, user input | PASS | PASS — Django/DRF/Celery, React/MobX, existing packages; zero new dependencies |
| G2 | Every feature has unit tests in the package's existing framework | AGENTS.md | PASS (planned) | PASS — pytest unit + contract suites listed in Project Structure; vitest for `packages/services`; `apps/web`/`apps/admin` have no test runner today, so their logic is kept in tested packages and server-side |
| G3 | Migrations generated with `makemigrations`, lockfile committed, never hand-edited | AGENTS.md | PASS | PASS — one `db` migration, one `license` migration |
| G4 | New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header; PR targets `preview` | AGENTS.md | PASS | PASS |
| G5 | Locale strings: `en` is source of truth, all locales have the same keys | AGENTS.md | PASS | PASS — new `git-sync.json` namespace added to every locale via the `translate` skill |
| G6 | Components from `@makeplane/propel` / `@plane/blocks`; MobX stores in the app's `store/` | AGENTS.md | PASS | PASS |
| G7 | Secrets are write-only on every surface | spec FR-006, FR-053, SC-004 | PASS | PASS — see research R-3; the existing instance-configuration serializer, which returns decrypted values, is changed to withhold the new Git Sync keys |
| G8 | Tenant and project isolation hold for events, links, references and logs | spec FR-018–FR-027, SC-005 | PASS | PASS — connection-scoped data model (data-model.md) |
| G9 | No outbound request to an unapproved internal destination | spec FR-003, FR-004, SC-006 | PASS | PASS — single client, research R-2 |

No gate is violated; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md           # Session-authenticated web-app API
│   ├── webhooks.md          # Inbound provider webhook endpoints
│   ├── public-api.md        # API-key (/api/v1) endpoints
│   ├── instance-admin-api.md# Instance-admin endpoints
│   └── provider-calls.md    # Outbound calls Plane makes to GitHub / GitLab
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                      # rewritten by makemigrations
└── plane/
    ├── db/
    │   ├── models/
    │   │   ├── git_sync.py                      # NEW: all Git Sync models
    │   │   ├── __init__.py                      # export new models
    │   │   ├── user.py                          # BotTypeEnum.GIT_SYNC
    │   │   └── issue.py                         # IssueActivity.source / source_data
    │   └── migrations/0126_git_sync.py          # NEW (generated)
    ├── license/
    │   ├── models/instance.py                   # NEW model InstanceAllowedDestination
    │   ├── migrations/0007_*.py                 # NEW (generated)
    │   ├── api/views/git_sync.py                # NEW: destinations, workspace switch
    │   ├── api/serializers/configuration.py     # withhold write-only keys
    │   └── urls.py
    ├── utils/
    │   ├── url_security.py                      # add `verify`/CA-bundle support to pinned fetch
    │   ├── instance_config_variables/core.py    # GIT_SYNC_* keys
    │   └── git_sync/                            # NEW service package
    │       ├── crypto.py                        # fail-closed encrypt/decrypt of secrets
    │       ├── destinations.py                  # destination policy (FR-003)
    │       ├── http.py                          # the only outbound client (FR-004, FR-054)
    │       ├── redaction.py                     # masking (FR-047)
    │       ├── providers/{base,github,gitlab}.py# provider clients + webhook normalisation
    │       ├── references.py                    # identifier + closing-keyword parsing
    │       ├── access.py                        # who may use a connection / see dev info / log
    │       ├── attribution.py                   # FR-035, FR-036
    │       ├── automation.py                    # state transitions (FR-031–FR-034)
    │       ├── bot.py                           # Git Sync bot lifecycle (FR-038)
    │       ├── comment.py                       # summary-comment rendering (FR-039–FR-042)
    │       ├── branch_name.py                   # FR-043
    │       ├── feature.py                       # per-workspace switch (FR-052)
    │       ├── legacy.py                        # legacy migration (FR-055)
    │       └── metrics.py                       # FR-050
    ├── bgtasks/
    │   ├── git_sync_event_task.py               # NEW: process delivery, sweep, replay
    │   ├── git_sync_comment_task.py             # NEW: debounced summary comment
    │   ├── git_sync_connection_task.py          # NEW: webhook (de)registration, health
    │   ├── cleanup_task.py                      # sync-log / delivery / orphan-activity retention
    │   └── issue_activities_task.py             # `source` stamping + comment-refresh hook
    ├── app/
    │   ├── serializers/git_sync.py              # NEW
    │   ├── views/git_sync/                      # NEW: connection, personal, repository, link,
    │   │                                        #      development, action, log, webhook, legacy
    │   ├── views/workspace/member.py            # disable personal connections on removal
    │   ├── views/user/base.py                   # … and on deactivation
    │   └── urls/git_sync.py                     # NEW
    ├── api/
    │   ├── views/git_sync.py                    # NEW: public API
    │   ├── serializers/git_sync.py              # NEW
    │   └── urls/git_sync.py                     # NEW
    ├── settings/common.py                       # CELERY_IMPORTS, retention + limits settings
    ├── celery.py                                # beat entries
    └── tests/
        ├── unit/utils/test_git_sync_*.py        # destinations, http, redaction, references,
        │                                        # comment, branch_name, attribution, crypto
        ├── unit/bg_tasks/test_git_sync_*.py     # event processing, automation, comment, cleanup
        ├── contract/app/test_git_sync_*_app.py  # one file per contract area + abuse cases
        └── contract/api/test_git_sync_*.py      # public API parity

apps/web/
├── app/routes/core.ts                           # new routes
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/
│   ├── page.tsx                                 # legacy read-only banner
│   └── git-sync/{page.tsx,log/page.tsx}         # NEW
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx  # NEW
├── app/(all)/settings/profile/[profileTabId]/page.tsx   # "connections" tab
├── components/git-sync/                         # NEW: connections, links, log, development, actions
├── components/issues/issue-detail-widgets/      # Development collapsible + action buttons
├── components/issues/issue-detail/issue-activity/       # "via Git Sync" marker
└── store/git-sync/                              # NEW MobX stores, registered in root.store.ts

apps/admin/
└── app/(all)/(dashboard)/git-sync/{page.tsx,form.tsx,destinations.tsx}   # NEW

packages/
├── types/src/git-sync.ts                        # NEW
├── constants/src/git-sync.ts, settings/*.ts     # NEW constants, settings nav entries
├── services/src/git-sync/                       # NEW service classes + vitest tests
└── i18n/src/locales/<lang>/git-sync.json        # NEW namespace, every locale
```

**Structure Decision**: Extend the existing monorepo in place. Backend code follows the current split — models in `plane/db/models`, request handling in `plane/app` (web), `plane/api` (public) and `plane/license` (instance), background work in `plane/bgtasks`, reusable logic in `plane/utils` — with the Git Sync domain logic gathered in one `plane/utils/git_sync/` package so that the app API, public API and Celery tasks share the same permission, verification and isolation code (FR-051). Frontend code follows `apps/web` conventions (file-based routes registered in `app/routes/core.ts`, `components/<area>`, `store/<area>`), with shared types/constants/services/i18n in `packages/*`. Instance-level data (approved destinations) lives in the `license` app, where the other instance models are.

## Design overview

The numbered research decisions (R-n) are in [research.md](./research.md); entities are in [data-model.md](./data-model.md); interfaces are in [contracts/](./contracts/).

### Request and event flow

1. **Connect** (US1, US6) — a workspace admin (or member, for a personal connection) creates a `GitConnection`. Credentials are encrypted before the row is written; the generated webhook secret is returned once. Every probe and every later call goes through `git_sync/http.py`.
2. **Link** (US2) — a project admin picks a connection they may use and a repository from its browser. The server re-fetches the repository from the provider through that connection, checks rights, stores `GitRepository` (per connection) and `GitRepositoryLink`, registers a webhook where needed and adds the Git Sync bot to the project.
3. **Receive** — the webhook view verifies the signature over the raw body with the addressed connection's secret (or the GitHub App secret), stores a `GitEventDelivery` (unique per connection + delivery id), enqueues `process_delivery` and answers `202`. Everything that fails authentication gets one identical response.
4. **Process** — the task normalises the event, confirms the repository belongs to the receiving connection and has an active link, refreshes PR data from the provider, upserts `GitBranch` / `GitPullRequest` / `GitCommit`, resolves references only into projects linked through this connection, applies automation through an idempotency ledger, and schedules the summary comment.
5. **Show** — the Development endpoint returns a work item's references only after the same visibility checks as the work item itself.
6. **Act** (US5) — *Create branch* / *Open draft PR* call the provider through the link's connection, then record activity for the triggering user.

### Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001, FR-002, FR-005–FR-010 | `GitConnection`, `app/views/git_sync/connection.py`, `git_sync/crypto.py`, [app-api.md](./contracts/app-api.md) §1 |
| FR-003, FR-004, FR-054 | `git_sync/destinations.py`, `git_sync/http.py`, `InstanceAllowedDestination`, R-2 |
| FR-011–FR-014 | `app/views/git_sync/personal.py`, `git_sync/access.py`, R-6 |
| FR-015–FR-020 | `GitRepository`, `GitRepositoryLink`, `app/views/git_sync/{repository,link}.py`, R-4, R-7 |
| FR-021–FR-025 | `app/views/git_sync/webhook.py`, `GitEventDelivery`, `git_sync_event_task.py`, [webhooks.md](./contracts/webhooks.md), R-5 |
| FR-026–FR-030 | `git_sync/references.py`, `GitWorkItemReference`, `app/views/git_sync/development.py`, R-8 |
| FR-031–FR-038 | `git_sync/automation.py`, `git_sync/attribution.py`, `git_sync/bot.py`, `GitAutomationRun`, R-9, R-10 |
| FR-039–FR-042 | `git_sync/comment.py`, `git_sync_comment_task.py`, `GitPullRequestComment`, R-11 |
| FR-043–FR-045 | `app/views/git_sync/action.py`, `git_sync/branch_name.py`, R-12 |
| FR-046–FR-050 | `GitSyncLog`, `git_sync/redaction.py`, `app/views/git_sync/log.py`, `git_sync/metrics.py`, R-13, R-14 |
| FR-051 | `api/views/git_sync.py`, [public-api.md](./contracts/public-api.md) |
| FR-052 | `GitSyncWorkspaceSetting`, `git_sync/feature.py`, R-15 |
| FR-053 | `instance_config_variables/core.py`, `license/api/views/git_sync.py`, [instance-admin-api.md](./contracts/instance-admin-api.md), R-3 |
| FR-055 | `git_sync/legacy.py`, `app/views/git_sync/legacy.py`, R-16 |

### Delivery order

Follows the spec's priorities so each increment is independently testable: (1) foundations — models, crypto, destination policy, outbound client, redaction, feature switch, instance settings; (2) US1 connections; (3) US2 links, intake, references, Development panel; (4) US3 automation and attribution; (5) US4 summary comment; (6) US5 actions; (7) US6 personal connections; (8) US7 sync-log UI and replay; (9) US8 legacy migration; (10) public API, metrics, retention.

## Decisions made without a human available

Recorded here and, in full, in [research.md](./research.md). Each should be confirmed at the design-partner review (2027-01-19).

1. **Constitution** — none is ratified; gates were taken from `AGENTS.md` and the spec (R-0).
2. **Repository records are per connection, not shared** — the spec left this to planning (R-4).
3. **PR events are re-read from the provider before they have any effect**; a webhook payload is treated as a notification, not as the source of truth (R-5).
4. **github.com installations are bound to a workspace only after the connecting admin's own GitHub authorization confirms they can access that installation** — the installation id in a callback is not trusted (R-6).
5. **Host approvals cover private ranges only**; loopback, link-local and cloud-metadata addresses need an explicit network approval (R-2).
6. **Cross-host redirects and "next page" links are never followed** (the spec permits following them without credentials; no provider API needs that, so the plan takes the stricter reading) (R-2).
7. **Feature switch** — the repository has no feature-flag service; a per-workspace setting with an instance default is introduced (R-15).
8. **FR-053 reading** — "write-only" is applied to secret instance values; approved destinations are readable by instance administrators only, since they must be reviewable to be managed (R-3).
9. **The existing instance-configuration endpoint returns decrypted secrets to instance admins.** This plan stops it doing so for the new Git Sync keys only; changing it for existing keys (SMTP password, OAuth client secrets, LLM key) is outside this feature and is flagged for follow-up (R-3).
10. **Verified-email attribution on self-managed providers** follows the spec as written; the residual risk is described in R-10 for review.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
