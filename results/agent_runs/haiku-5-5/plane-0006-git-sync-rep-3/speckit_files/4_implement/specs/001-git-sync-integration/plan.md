# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync-integration` (spec directory name; the `/speckit-plan` run did not create a git branch) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-git-sync-integration/spec.md`

**Note**: This plan was produced by `/speckit-plan` in an unattended run. Every decision that a reviewer would normally make is recorded in [research.md](research.md) (section "Decisions taken without a reviewer"). Decisions marked **REVIEW** need human confirmation before implementation.

## Summary

Add a Git Sync capability to Plane that connects workspaces and members to GitHub (github.com and Enterprise Server) and
GitLab (gitlab.com and self-managed). Repositories are linked to projects. Branch names, pull/merge request titles and
descriptions, and commit messages that reference work items (`WEB-123`) populate a per-item Development panel. Pull and merge
request events drive state automation with attribution to the matched Plane member, or to a *Git Sync* bot. Each linked pull request
carries one summary comment that Plane edits in place. Users can create a branch and open a draft PR from a work item. Admins get an
inbound and outbound sync log with a 30-day retention, and legacy GitHub integration mappings migrate on first visit.

Technical approach (from research):
- Backend in the existing Django/DRF API (`apps/api`), with models under `plane.db`, app endpoints under `plane.app`, and a new
  `plane.git_sync` service package behind a provider adapter (GitHub, GitLab) (R1).
- Inbound provider webhooks are verified (HMAC or token), stored once per delivery id, and processed asynchronously on a dedicated Celery
  queue `git_sync` (R4, R5).
- Outbound provider calls go through one SSRF-aware HTTP client that pins resolved addresses, retries with backoff, rate-limits per
  connection, and writes every attempt to the sync log with secrets redacted (R3, R5, R12).
- Credentials use Fernet via a strict wrapper around the existing encryption key (R2).
- Frontend in `apps/web` (React Router, MobX, `@makeplane/propel`): workspace settings, project settings, profile connections, the
  Development panel in the work item detail, and the sync log (R9).

## Technical Context

**Language/Version**: Python >=3.12,<3.13 (API, Celery workers); TypeScript with React (web). Per `apps/api/pyproject.toml` and `apps/web/package.json`.

**Primary Dependencies**: Backend: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3 with `django_celery_beat`, requests 2.33.0 (SSRF
pinning via `plane.utils.url_security`), cryptography 50.0.0 (Fernet), redis 5.0.4 / django-redis 7.0.0. One addition: **PyJWT 2.15.1**
(already in `apps/api/uv.lock` transitively; declared directly for GitHub App JWTs, so no new supply-chain package enters the lock). Web: React, React Router, MobX, `@makeplane/propel`,
`@plane/types`, `@plane/i18n`.

**Storage**: PostgreSQL (new `git_sync_*` tables, one migration, see data-model.md). Redis for per-connection rate limiting and the 5-second
summary-comment debounce lock (R5).

**Testing**: pytest in `apps/api/plane/tests` with the `unit` and contract layouts, run via `docker-compose-test.yml`
(`apps/api/plane/tests/TESTING_GUIDE.md`). Provider HTTP is faked with recorded fixtures under `apps/api/plane/tests/unit/git_sync/fixtures/`;
no test calls a real provider. Web: `pnpm check` (lint, types, format) and the component tests the web package supports (no test script is declared
in `apps/web/package.json`, so this is confirmed during tasks).

**Target Platform**: Linux containers (API via gunicorn/uvicorn, Celery worker and beat, web via the existing build). Self-managed deployments.

**Project Type**: Web application: Django API with Celery workers and a React Router web client.

**Performance Goals**: References visible within 30 s of the provider event at p95 and 5 s median (SC-003, FR-019). Outbound calls at most 50 per second
per connection (FR-040). Summary comment updates batched to at most one per 5 s per pull request (FR-041). Development panel response under 500 ms for
work items with up to 50 references (planning target, verified in quickstart).

**Constraints**:
- No change to Plane host configuration for self-managed hosts (FR-003).
- Credentials, tokens and webhook secrets never returned or logged (FR-007, FR-046, SC-006).
- Inbound events verified before storage (FR-036).
- Sync log retention 30 days (FR-046); unlinked-repository commits 90 days (Open question 4).
- Workspace-level feature flag and staged rollout (FR-049).
- Migration from the legacy GitHub integration without losing a link (FR-047, SC-009), idempotent.
- Must not preclude Bitbucket, Azure DevOps and Gitea later (Assumptions): provider logic sits behind the adapter in R1.
- Repository rules: `AGENTS.md`, `COPYRIGHT.txt` header on new `.py`, `.ts`, `.tsx` files, uv-managed Python dependencies, migration lockfile.

**Scale/Scope**: 214 legacy GitHub workspaces to migrate (SC-009). Monorepos linking one repository to up to four projects (SC-010). Provider lists capped at
5,000 items. Per-workspace identifier resolution across all projects of the workspace.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status**: `.specify/memory/constitution.md` is the unfilled Spec Kit template (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]` and similar placeholders).
No constitution principles are defined, so no principle-based gate can be evaluated or failed. Recorded as a finding for the user to resolve. As the
governing conventions for this feature, the repository `AGENTS.md` and its linked rules are used instead.

| Gate (from AGENTS.md and repository rules) | Plan compliance | Status |
|--------------------------------------------|-----------------|--------|
| Use `workspace:*` for internal packages and `catalog:` for external web deps | New web code uses existing `@plane/*` workspace packages and catalogue versions only | PASS |
| Python deps declared in `apps/api/pyproject.toml`, pinned in `uv.lock`, both committed | Only addition is `pyjwt==2.15.1` (present in lock). `uv add pyjwt==2.15.1` then commit both | PASS (with the one addition) |
| uv `required-version` unchanged | No uv version change needed | PASS |
| TypeScript strict, all files typed | All new TS typed; API types in `@plane/types` | PASS |
| MobX stores in `apps/web/store/` | Git Sync stores in `apps/web/store/git-sync/` | PASS |
| Primitives from `@makeplane/propel`; Plane composites in `@plane/blocks` (subpath imports) | UI uses Propel primitives; reusable composites (repository picker, Development panel row) go to `@plane/blocks` only if shared by two apps, otherwise stay in `apps/web/components/git-sync/` | PASS |
| All features require unit tests | Test plan in the Project Structure section for backend and web | PASS |
| `COPYRIGHT.txt` header on new `.py`, `.ts`, `.tsx` | Every new source file gets the header | PASS (enforced in CI) |
| Translations: `en` source of truth; `sync:check` | New `git-sync.json` namespace with all locales from the translate skill | PASS (gate in CI) |
| Migrations: `makemigrations db -n <name>` and committed `migrations_lockfile.txt` | One migration generated with the command | PASS |
| Open PRs against `preview` | Out of scope for this plan | N/A |
| Repository rule "no new Markdown files" | Does not apply to Spec Kit documents under `specs/` (per the user's instructions) | N/A |
| Security: secrets never logged or returned; signature verification before accept | Designed in R2, R4, R12 and enforced by serializers and tests | PASS (by design) |
| Outbound SSRF protection | Designed in R3 with one deliberate relaxation for workspace connections, flagged **REVIEW** | PASS with REVIEW |

**Result**: No gate violated. One **REVIEW** item (R3) and one unfilled constitution.

## Phase 0: Research

Output: [research.md](research.md). All unknowns resolved; no `NEEDS CLARIFICATION` items remain. Thirteen decisions recorded (R1 to R13),
including the eight that were taken without a reviewer.

Research agents were not dispatched: the codebase questions (existing integration models, encryption helper, SSRF helpers, Celery setup,
permissions, web routes) were answered by direct reads of the repository, and the provider API facts are the documented public contracts
captured in [contracts/provider-calls.md](contracts/provider-calls.md). Provider API details to confirm during implementation are listed under
"Risks".

## Phase 1: Design & Contracts

Outputs:
- [data-model.md](data-model.md): 11 new entities (`GitSyncWorkspaceSettings`, `GitConnection`, `Repository`, `RepositoryLink`,
  `DevelopmentItem`, `WorkItemReference`, `GitSyncDelivery`, `GitSummaryComment`, `GitSyncLogEntry`, `AutomationTransition`,
  `GitSyncMigration`) and the state machines for connections, automation and deliveries. No changes to existing models; legacy `github_*`
  tables are read only.
- [contracts/app-api.md](contracts/app-api.md): application REST endpoints, permission matrix, error summary.
- [contracts/inbound-webhooks.md](contracts/inbound-webhooks.md): GitHub and GitLab webhook verification, event handling and the processing steps.
- [contracts/provider-calls.md](contracts/provider-calls.md): provider adapter operations, authentication, transport and retry rules, log redaction.
- [quickstart.md](quickstart.md): runnable validation of each user story and the security checks.

### Design summary

**Backend data and services**
- New models in `apps/api/plane/db/models/git_sync/`, exported from `plane/db/models/__init__.py` like the existing integration models.
- New package `apps/api/plane/git_sync/`:
  - `crypto.py`: strict Fernet wrapper (R2).
  - `http.py`: `GitSyncHttpClient` (pinning, redirects, timeouts, rate limit, log writes) (R3, R5, R12).
  - `providers/base.py`, `providers/github.py`, `providers/gitlab.py`: adapter protocol and implementations (R1).
  - `webhooks.py`: verification and normalisation of GitHub and GitLab events into a common `ProviderEvent` (R4).
  - `matching.py`: identifier regex per workspace, closing-keyword parsing (R6, R7).
  - `automation.py`: mapping, staleness, idempotency, actor resolution (R7).
  - `attribution.py`: personal connection, then email match, then bot (R7).
  - `summary.py`: summary comment rendering and debounce (R11).
  - `legacy.py`: idempotent migration of legacy GitHub rows (R10).
  - `retention.py`: 30-day log and 90-day unlinked-commit cleanup (R12, R13).
- Background work in `apps/api/plane/bgtasks/git_sync_task.py` (Celery tasks: `process_git_delivery`, `update_summary_comment`,
  `sweep_failed_deliveries`, `cleanup_git_sync_retention`). Registered in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Tasks use
  `queue="git_sync"`. The `worker` service in `docker-compose-local.yml` and `docker-compose.yml` must consume that queue.
- Periodic tasks (`sweep_failed_deliveries` every 5 minutes, `cleanup_git_sync_retention` daily) are registered as `django_celery_beat` periodic
  tasks by a management command run at deploy, because the beat scheduler is database-backed.
- Application layer:
  - `apps/api/plane/app/views/git_sync.py`: settings, connections, personal connections, OAuth callback, links, log, development panel, actions.
    The inbound webhook view is in the same module, with `authentication_classes=[]` and `permission_classes=[AllowAny]`, so DRF does not
    enforce session CSRF and the signature check is the only gate (contracts/inbound-webhooks.md).
  - `apps/api/plane/app/serializers/git_sync.py`: serializers with credential and secret fields write-only.
  - `apps/api/plane/app/permissions/git_sync.py`: workspace-admin, project-admin, owner and Development visibility checks reusing `ProjectAdminPermission`
    and the work-item visibility used by issue endpoints (R9).
  - `apps/api/plane/app/urls/git_sync.py`: routes, included from `apps/api/plane/app/urls/__init__.py`.
- Management commands in `apps/api/plane/db/management/commands/`: `git_sync_enable` (sets `enabled` per workspace, R8), and
  `git_sync_register_schedules` (creates the periodic tasks).
- Activity: automated transitions write `IssueActivity` rows (FR-027) through the existing activity path, so they appear in the work item activity
  feed with the matched actor.

**Frontend (apps/web)**
- Workspace settings page: `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx`. Lists connections, add or edit
  form (base URL, token or app credentials, CA bundle upload), connection test panel with per-check status, elapsed time and body excerpt, one-time
  webhook secret display, and the summary-comment toggle (admin only).
- Legacy GitHub integration page: read-only notice pointing to Git Sync (FR-048). Route: the existing workspace integrations page under
  `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/`.
- Project settings Git Sync tab: connection picker (workspace and personal, with "connected by"), repository browser with search
  (`apps/web/components/git-sync/repository-browser.tsx`, replacing the dead legacy picker usage), link list, and mapping selectors (project states only).
- Profile connections page: personal connection list, add through OAuth, edit and remove for the owner only.
- Work item Development panel: new widget in `apps/web/components/issues/issue-detail-widgets/`, showing branches, PRs (Draft badge), and the last
  20 commits, each linking out. Create branch and Open draft PR actions shown only to users who can edit the item (FR-033, FR-034).
- Sync log table: workspace log for admins and project log for project admins (`apps/web/components/git-sync/sync-log/`), with entry detail
  and replay action.
- Services: `apps/web/services/git-sync/git-sync.service.ts` extends `APIService`, same pattern as `github.service.ts`.
- Stores: `apps/web/store/git-sync/` (MobX) for settings, connections, links and the Development panel.
- Strings: new `packages/i18n/src/locales/<lang>/git-sync.json` namespace, `en` first, all locales synced with the translate skill.
- Shared types: `packages/types/src/git-sync.ts`, used by both the service and components.

**Feature flag and rollout (R8)**
- `GitSyncWorkspaceSettings.enabled` defaults to false. The `git_sync_enable` command sets it per workspace for beta and GA.
  Self-managed releases run it for all workspaces at release time (FR-049).
- All Git Sync endpoints and the webhook return 404 when disabled.

### Structure decision

The repository is a pnpm and turbo monorepo with a Django API in `apps/api` and a React Router web app in `apps/web`. The plan follows the
existing structure:
- Models in `plane.db.models` (one module per group, like `integration/`).
- Endpoints in `plane.app.views` / `serializers` / `permissions` / `urls`.
- Background work in `plane.bgtasks`.
- A new service package `plane.git_sync` for provider logic. It is a new top-level package in `plane/` (like `plane/authentication`
  and `plane/license`) because the provider adapter, HTTP client, matching and automation are cohesive and would otherwise spread across four
  packages.

Frontend follows the existing settings route groups, `components/`, `services/` and `store/` locations.

### Project structure (feature documentation)

```text
specs/001-git-sync-integration/
├── spec.md
├── plan.md                  # this file
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── app-api.md           # application REST contract
│   ├── inbound-webhooks.md  # provider webhook contract
│   └── provider-calls.md    # outbound provider contract
├── checklists/              # pre-existing
└── tasks.md                 # NOT created by this step (speckit-tasks)
```

### Source code (repository root)

```text
apps/api/
├── pyproject.toml           # + pyjwt==2.15.1 (uv add; uv.lock updated)
├── migrations_lockfile.txt  # updated by makemigrations
└── plane/
    ├── db/
    │   ├── models/git_sync/           # NEW: settings, connection, repository, development, summary, log, migration, transition
    │   ├── models/__init__.py         # export new models
    │   ├── migrations/0126_git_sync_models.py   # NEW (generated; numbering follows 0125)
    │   └── management/commands/
    │       ├── git_sync_enable.py     # NEW
    │       └── git_sync_register_schedules.py   # NEW
    ├── git_sync/                      # NEW service package
    │   ├── __init__.py
    │   ├── crypto.py
    │   ├── http.py
    │   ├── providers/{__init__,base,github,gitlab}.py
    │   ├── webhooks.py
    │   ├── matching.py
    │   ├── automation.py
    │   ├── attribution.py
    │   ├── summary.py
    │   ├── legacy.py
    │   └── retention.py
    ├── bgtasks/git_sync_task.py       # NEW Celery tasks (queue git_sync)
    ├── app/
    │   ├── views/git_sync.py          # NEW (+ export in views/__init__.py)
    │   ├── serializers/git_sync.py    # NEW
    │   ├── permissions/git_sync.py    # NEW
    │   └── urls/git_sync.py           # NEW (+ include in urls/__init__.py)
    ├── settings/common.py             # CELERY_IMPORTS += bgtasks.git_sync_task
    └── tests/
        ├── unit/git_sync/             # NEW: crypto, http pinning/redirects/retry, matching, closing keywords,
        │                              #      attribution, automation idempotency, summary rendering, webhook verification,
        │                              #      redaction, legacy migration, retention
        │   └── fixtures/              # recorded GitHub and GitLab payloads (secrets scrubbed)
        └── contract/app/test_git_sync_*_app.py   # NEW: permission matrix, 404 when disabled,
                                                  #      secret-never-returned, development visibility for guests,
                                                  #      webhook 401/202/404, replay idempotency

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/git-sync/page.tsx   # NEW
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/       # MODIFIED: legacy read-only notice
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/…                      # MODIFIED: project Git Sync tab
├── app/(all)/[workspaceSlug]/(settings)/settings/account/…                       # MODIFIED: profile Connections page
├── components/git-sync/                    # NEW: connection form, test panel, repository browser, link form, sync-log table
├── components/issues/issue-detail-widgets/ # MODIFIED: Development panel widget
├── services/git-sync/git-sync.service.ts   # NEW
├── store/git-sync/                         # NEW MobX stores
└── …

packages/
├── types/src/git-sync.ts                   # NEW shared types
└── i18n/src/locales/<lang>/git-sync.json   # NEW namespace, all locales
```

Exact project-settings and profile route paths are confirmed during tasks against the current route tree; the groups above are the existing
settings route groups.

### Test plan

| Layer | What | Where |
|-------|------|-------|
| Unit | Strict crypto wrapper raises on failure; never returns `""` (R2) | `tests/unit/git_sync/test_crypto.py` |
| Unit | Pinned connect, manual redirect re-validation, link-local blocked, private allowed for workspace kind only, 429 and 5xx retry with `Retry-After`, 50/s limiter (R3, R5) | `tests/unit/git_sync/test_http.py` |
| Unit | Identifier matching: case-insensitive, word-bounded, cross-project, non-existent ignored (R6) | `tests/unit/git_sync/test_matching.py` |
| Unit | Closing keywords in PR title, description and commit message (R7) | `tests/unit/git_sync/test_closing_keywords.py` |
| Unit | Attribution order: personal, email, bot (R7) | `tests/unit/git_sync/test_attribution.py` |
| Unit | Automation: completed-group guard, stale event guard, idempotency key, actor (R7) | `tests/unit/git_sync/test_automation.py` |
| Unit | Webhook verification: GitHub HMAC, GitLab token, missing headers, body hash fallback (R4) | `tests/unit/git_sync/test_webhooks.py` |
| Unit | Summary comment rendering, collapse above 10 items, debounce (R11) | `tests/unit/git_sync/test_summary.py` |
| Unit | Redaction of headers, URL query and userinfo, 2 KB excerpt cap (R12) | `tests/unit/git_sync/test_log_redaction.py` |
| Unit | Legacy migration idempotency and row counts (R10, SC-009) | `tests/unit/git_sync/test_legacy_migration.py` |
| Unit | Retention cleanup at 30 and 90 days (R12, R13) | `tests/unit/git_sync/test_retention.py` |
| Contract | Permission matrix from contracts/app-api.md; 404 when disabled; secrets absent from all responses | `tests/contract/app/test_git_sync_*_app.py` |
| Contract | Development panel visibility for guests and archived projects | `tests/contract/app/test_git_sync_development_app.py` |
| Integration (in Docker) | End-to-end delivery: webhook POST → stored → processed → Development panel and transition; duplicate delivery → no change | `tests/contract/app/test_git_sync_flow_app.py` |
| Web | Components and stores for test panel rendering, one-time secret display, Create branch visibility by permission | Per the web package's supported tooling |
| Manual | quickstart.md scenarios 1 to 9 | Staging with GitLab self-managed and GitHub |

## Migration and rollout

1. Deploy schema migration `0126` (creates tables; no data change).
2. Deploy code with Git Sync disabled for all workspaces (default).
3. Run `git_sync_register_schedules` to create periodic tasks.
4. Enable beta workspaces with `git_sync_enable`. Verify quickstart scenarios 1 to 5 on a staging instance.
5. Enable GA workspaces. Self-managed releases enable all workspaces (FR-049).
6. Legacy GitHub migration runs lazily per workspace on first settings visit (R10). No bulk job, so a
   provider outage cannot block deploy. A workspace-level report is kept in `GitSyncMigration.summary`.

Rollback: disable the flag per workspace. Tables and legacy rows are left in place (legacy rows are removed only in v1.17+).

## Risks and open items

| Risk | Mitigation | Owner |
|------|------------|-------|
| **REVIEW** Private-network targets allowed for workspace connections (R3). Admin role can reach internal services from the Plane host. | Admin-only creation; link-local always blocked; pinning; logs. Confirm with security before GA. | Security review. **Status: OPEN (T146).** Not decided by implementation; the relaxation stays in place until a human security review accepts or rejects it. |
| `SECRET_KEY` rotation makes stored credentials unreadable (R2). | Affected connections go to `needs_reauthorization` and admins re-enter. Documented in quickstart. | Ops |
| Provider API details (GitHub App token flow, GitLab `X-Gitlab-Event-UUID` availability on older self-managed versions) | Fallback delivery id by body hash (R4). Version pin per adapter (provider-calls.md). Verify against the target Enterprise Server and GitLab versions during the spike. | Backend |
| Summary comment written under a bot or app identity needs comment permission on every repository. | Skipped with log entry when not permitted (Edge Cases). | Backend |
| Legacy migration may hit credentials that cannot be decrypted (`SECRET_KEY` change). | Connection created in `needs_reauthorization`; no link dropped (SC-009). | Backend |
| Out-of-order and duplicate events. | Timestamp staleness plus unique idempotency keys (R7, R4). Covered by unit tests. | Backend |
| Scale of identifier matching in workspaces with many projects. | One compiled regex per workspace per delivery; resolution by indexed `(workspace, identifier)`. | Backend |
| Feature spans many screens. | Ship beta behind the flag; the Development panel and automation are independently shippable after the connection and link slice (User Stories 1 and 2). | Product |

## Complexity Tracking

> Filled because the Constitution Check could not be evaluated against principles and the design departs from simpler patterns in these places.

| Violation or deviation | Why needed | Simpler alternative rejected because |
|-----------------------|------------|--------------------------------------|
| New top-level package `plane/git_sync` | Provider adapters, HTTP client, matching and automation are cohesive and used from views, tasks and management commands | Spreading them across `db`, `app`, and `bgtasks` would duplicate provider logic and make the adapter boundary (R1) hard to keep |
| Provider adapter protocol for two providers | Spec requires GitHub and GitLab now and Bitbucket, Azure DevOps, Gitea later (Assumptions) | Inline provider branches in each service would need rewriting for each new provider |
| Dedicated Celery queue `git_sync` | Keeps Git Sync backlog and retries from delaying `default` work such as notifications | Sharing `default` risks a provider outage starving notifications |
| Strict Fernet wrapper alongside the existing helper | The existing helper returns `""` on failure, which would store empty credentials and report success | Using the existing helper unchanged violates FR-007 and Story 1 scenario 1 |
| Relaxed SSRF rule for workspace connections (R3) | FR-003 requires private-network self-managed hosts without host configuration changes | Keeping `require_safe=True` would make SC-001 impossible; flagged **REVIEW** |
| Summary comment identified by stored external id plus hidden marker fallback | Exactly-one-comment (FR-028) must survive a lost database row | Relying on the id alone risks duplicate comments after a restore |
| Per-workspace settings row as feature flag | No existing per-workspace flag mechanism in `apps/api` | An instance-wide env flag cannot stage rollout per workspace (FR-049) |

## Phase outputs and completion

- Branch: `001-git-sync-integration` (spec directory name; no git branch was created by this step, and the checkout is detached).
- Plan: `specs/001-git-sync-integration/plan.md`
- Generated artifacts: `research.md`, `data-model.md`, `quickstart.md`, `contracts/app-api.md`, `contracts/inbound-webhooks.md`,
  `contracts/provider-calls.md`.
- Not generated (by design of this step): `tasks.md` (`/speckit-tasks`), and no code.
