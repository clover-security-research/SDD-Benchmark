# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync-integration` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync-integration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync connects Plane workspaces (and individual members) to GitHub.com, GitHub Enterprise Server, GitLab.com and self-managed GitLab; links repositories to projects; ingests signed provider webhooks asynchronously; resolves work-item identifiers in branches, PRs/MRs and commits into a per-item Development panel; applies per-link state automation with trustworthy actor attribution; maintains one PR summary comment per workspace; offers Create branch / Open draft PR; keeps a redacted 30-day sync log; and migrates the legacy GitHub integration.

Technical approach: new Django models in the existing `db` app plus a `plane/git_sync/` domain package (provider clients, reference parser, ingestion, automation, summary comment, redaction, destination policy) used by app-API views, public-API views, unauthenticated webhook receivers and Celery tasks. All provider HTTP goes through one client built on the repo's existing IP-pinned SSRF-safe fetcher (`plane/utils/url_security.py`), extended for per-connection CA bundles, same-host-only redirects and an always-blocked list of Plane-internal addresses; private networks are allowed only through new god-mode instance settings. Secrets use the existing Fernet helper and are write-only. The web app gets new workspace/project/profile settings pages, a Development panel and activity rendering via MobX stores and `@plane/services`; the admin app gets a Git Sync configuration page. Details and rationale: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, DRF 3.18) for `apps/api`; TypeScript (strict) + React (React Router, MobX) for `apps/web`, `apps/admin` and `packages/*`

**Primary Dependencies**: Django, Django REST Framework, Celery 5.5 + django-celery-beat (RabbitMQ broker, Redis), `requests`/`urllib3` via `plane.utils.url_security`, `cryptography` (Fernet, X.509 PEM parsing, RS256), `PyJWT` (GitHub App JWT), drf-spectacular (public API docs); frontend: MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/services`, `@plane/types`, `@plane/constants`, `@plane/i18n`. **No new third-party dependencies** (research R5).

**Storage**: PostgreSQL (14 new tables in the `db` app + 2 nullable columns on `issue_activities`, see [data-model.md](./data-model.md)); Redis (rate-limit buckets, installation-token cache, summary-comment debounce, migration lock); `InstanceConfiguration` rows for god-mode settings.

**Testing**: pytest (`apps/api/plane/tests/unit/git_sync/`, `tests/contract/app/test_git_sync_*.py`, `tests/contract/api/test_git_sync_*.py`) run with `docker-compose-test.yml`; vitest in `packages/services`; `pnpm check` (oxfmt, OxLint, tsc); `pnpm --filter=@plane/i18n sync:check`.

**Target Platform**: Linux containers (Docker Compose / Kubernetes) for self-managed Plane 1.16 and Plane Cloud; modern browsers.

**Project Type**: Web application — Django REST backend + React web/admin frontends in a pnpm/turbo monorepo.

**Performance Goals**: Webhook acknowledgement < 1 s (FR-018); Development panel visible p50 ≤ 5 s / p95 ≤ 30 s after provider event (SC-002); summary comment batched within 5 s (FR-035); ≤ 50 provider calls/s per connection (FR-049).

**Constraints**: Credentials never readable after save (FR-004, SC-005); outbound requests only to permitted destinations, checked at connect time, same-host redirects only (FR-006, SC-006); strict per-workspace scoping of deliveries (FR-017); idempotent processing (FR-033, SC-003); no host environment/deployment change needed to connect (SC-001); payload limit 5 MB; reference cap 50 identifiers/object; log retention 30 days; unreferenced commit purge after 90 days.

**Scale/Scope**: ≤ 5,000 repositories browsable per connection; 214 legacy workspaces to migrate; bursts ≈ 200 deliveries/s instance-wide; 9 user stories, 51 functional requirements; ~8 new web screens/panels and 1 admin page.

No `NEEDS CLARIFICATION` items remain; every open question was decided and recorded in [research.md](./research.md) (R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). Decision: in its absence, the binding project rules in `AGENTS.md` are used as the gates. Running `/speckit-constitution` is a separate step and was not done here.

| Gate (source: AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Use existing stack/structure; MobX stores in `apps/web/store`, shared logic in packages | PASS | PASS | Structure below; stores in `apps/web/store/git-sync/`, services/types in `packages/services`, `packages/types` |
| Internal deps `workspace:*`, external `catalog:`; backend deps via uv | PASS | PASS | No new dependencies (R5) |
| TypeScript strict, typed files; oxfmt/OxLint | PASS | PASS | `pnpm check` in quickstart |
| Components: primitives from `@makeplane/propel`, composites from `@plane/blocks` | PASS | PASS | [contracts/ui.md](./contracts/ui.md) |
| All features require unit tests with the existing framework per package | PASS | PASS | pytest + vitest plan (R18), security checklist in quickstart §4 |
| Error handling: try/except with proper types, logged; no secrets in logs | PASS | PASS | Typed exceptions (`DestinationNotAllowed`, `ProviderError`, `CredentialError`), redaction (R13), FR-044 |
| Migrations via `makemigrations` with lockfile committed, never hand-edited | PASS | PASS | data-model §15 |
| Translations: `en` source of truth, all locales same keys, `sync:check` | PASS | PASS | contracts/ui.md, quickstart §1 |
| New `.py/.ts/.tsx` files carry the `COPYRIGHT.txt` header | PASS | PASS | Noted for implementation |
| PRs target `preview` | N/A (planning) | N/A | — |

Result: no violations; Complexity Tracking left empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync-integration/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md
│   ├── webhooks.md
│   ├── public-api.md
│   ├── outbound-provider-calls.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                         # regenerated by makemigrations
└── plane/
    ├── urls.py                                     # + path("api/git-sync/", include("plane.git_sync.urls"))
    ├── celery.py                                   # + beat: purge_git_sync_logs, purge_unlinked_git_commits
    ├── db/
    │   ├── models/git_sync.py                      # all entities in data-model.md
    │   ├── models/__init__.py                      # exports
    │   ├── models/issue.py                         # IssueActivity.origin / origin_metadata
    │   └── migrations/0126_git_sync_models.py      # generated
    ├── git_sync/                                   # domain package (no views of its own except webhooks/oauth/setup)
    │   ├── flags.py                                # is_git_sync_enabled (R15)
    │   ├── secrets.py                              # encrypt/decrypt wrappers, secret generation (R4)
    │   ├── destination_policy.py                   # FR-006 policy inputs (R2)
    │   ├── http.py                                 # GitProviderHttpClient: pinning, CA, redirects, rate limit, retry, logging
    │   ├── redaction.py                            # FR-042 (R13)
    │   ├── sync_log.py                             # record() — only writer of GitSyncLogEntry
    │   ├── providers/{base,github,gitlab}.py       # API adapters (test, repos, hooks, comments, branches, PRs, identity)
    │   ├── references.py                           # identifier & closing-keyword parsing, resolution (R8)
    │   ├── ingestion.py                            # receiver resolution, signature verification, scoping (R6)
    │   ├── events/{github,gitlab}.py               # payload → normalized events
    │   ├── processing.py                           # upsert objects & references
    │   ├── attribution.py                          # FR-031/032 (R10)
    │   ├── automation.py                           # FR-027–FR-033
    │   ├── bot.py                                  # Git Sync bot lifecycle (FR-034)
    │   ├── summary_comment.py                      # render + upsert (FR-035–FR-037)
    │   ├── actions.py                              # create branch / draft PR, slugify (FR-038–FR-040)
    │   ├── oauth.py                                # personal connections state/exchange/revoke (R14)
    │   ├── permissions.py                          # can_view_work_item, can_use_connection, project-admin checks
    │   ├── legacy_migration.py                     # FR-048 (R16)
    │   ├── signals.py                              # member leave / user deactivate → disable personal connections
    │   ├── webhooks/views.py                       # github / github-enterprise / gitlab receivers
    │   └── urls.py                                 # webhooks, oauth callback, github setup
    ├── app/
    │   ├── views/git_sync/{settings,connection,link,development,log}.py
    │   ├── serializers/git_sync.py                 # write-only credential fields, has_* flags
    │   └── urls/git_sync.py                        # registered in app/urls/__init__.py
    ├── api/
    │   ├── views/git_sync.py                       # public development view + repository links
    │   ├── serializers/git_sync.py
    │   └── urls/git_sync.py
    ├── bgtasks/
    │   ├── git_sync_delivery_task.py               # process_git_delivery, replay
    │   ├── git_sync_comment_task.py                # render_pr_summary_comment (debounced)
    │   ├── git_sync_connection_task.py             # register webhook, token revoke, legacy migration
    │   └── git_sync_cleanup_task.py                # 30-day log / delivery purge, 90-day commit purge
    ├── bgtasks/issue_activities_task.py            # pass origin/origin_metadata onto IssueActivity rows
    ├── utils/url_security.py                       # + verify, same_host_only, blocked_ips params
    ├── utils/instance_config_variables/core.py     # + GIT_SYNC_* keys
    ├── license/api/views/configuration.py          # validation for private networks/hosts
    └── tests/
        ├── unit/git_sync/                          # parser, redaction, policy, http client, signatures, attribution, automation, slug, render, migration
        ├── contract/app/test_git_sync_*.py         # endpoints, permissions matrix, write-only secrets, visibility, replay
        └── contract/api/test_git_sync_*.py         # public API

packages/
├── types/src/git-sync/                             # TGitConnection, TRepositoryLink, TDevelopmentPanel, enums
├── constants/src/git-sync.ts                       # providers, statuses, automation events, error codes
├── services/src/git-sync/                          # GitSyncService (+ vitest specs)
└── i18n/src/locales/<lang>/                        # git_sync keys in every locale

apps/web/
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/   # connections, log
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/      # links & automation
├── app/(all)/settings/profile/[profileTabId]/      # + "connections" tab
├── components/git-sync/                            # connection form, test results, secret modal, repo browser, mapping editor, log table
├── components/issues/issue-detail/development/     # Development panel + actions
├── components/integration/github/                  # legacy page → read-only + banner
├── store/git-sync/                                 # MobX stores, registered in store/root.store.ts
└── components/issues/issue-detail/issue-activity/  # Git Sync origin rendering

apps/admin/
├── app/(all)/(dashboard)/git-sync/                 # god-mode settings page
└── components/git-sync/
```

**Structure Decision**: Existing monorepo web-application layout. Backend models stay in the single `db` Django app (matching every other model and the migrations lockfile), domain logic is a new `plane/git_sync` package shared by the app API, public API, webhook receivers and Celery tasks; frontend follows the existing `apps/web` route/component/store split with typed services and types in shared packages, and the instance admin page lives in `apps/admin`.

## Implementation Phasing (for /speckit-tasks)

Ordered so each step is independently testable and maps to spec priorities:

1. **Foundation** — models + migration, `IssueActivity` columns, flags, secrets, destination policy + `url_security` extensions, `GitProviderHttpClient`, redaction + sync log, instance config keys + god-mode page. (Blocks everything.)
2. **US1 Connections (P1)** — provider adapters (test, account lookup, webhook registration), connection endpoints & UI, GitHub App install flow, bot creation.
3. **US2 Links (P1)** — repository browser, link CRUD with provider verification, mapping editor, bot project membership.
4. **US3 Ingestion + Development panel (P1)** — webhook receivers, delivery dedupe, scoping, parser/resolution, object & reference upserts, panel API + UI, public API development view.
5. **US4 Automation (P2)** — attribution, automation rules/guards, activity origin rendering.
6. **US5 Summary comment (P2)**, **US6 Actions (P2)**.
7. **US7 Personal connections (P3)**, **US8 Log UI + replay (P3)**, **US9 Legacy migration (P3)**, retention/purge jobs, public API links.

## Post-Design Constitution Re-check

Re-evaluated after writing [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md): all gates in the table above still PASS. The design adds no new dependency, no new Django app and no new service; security-sensitive behavior (SSRF, secrets, cross-tenant scoping, attribution) is concentrated in single modules with dedicated unit tests.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
