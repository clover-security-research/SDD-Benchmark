# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync connects a Plane workspace to GitHub (github.com, Enterprise Server) and GitLab (gitlab.com, self-managed) so that branches, pull requests and commits that mention a work item appear on it, move it through its states, and get a single Plane summary comment on the PR. It adds personal connections for attribution, *Create branch* / *Open draft PR* actions, a sync log with replay, and a one-time migration of the legacy GitHub integration.

Technical approach, in the repository's existing shape:

- **Backend** — Django/DRF in `apps/api`: new models in `plane/db/models/git_sync.py`; a domain package `plane/utils/git_sync/` (outbound client, provider adapters, reference parser, automation, comment renderer, redaction, services shared by both API surfaces); session-authenticated views under `plane/app/views/git_sync/`, API-key views under `plane/api/views/git_sync.py`; Celery tasks in `plane/bgtasks/git_sync_task.py`.
- **Inbound events** are authenticated in the request, stored, acknowledged with `202`, and processed by Celery. An event can only reach repositories that belong to the connection that authenticated it — repositories are rows *of a connection*, never shared across workspaces.
- **Outbound calls** all go through one client that enforces the instance's destination policy on the connected address, pins the socket, binds credentials to their origin, rate-limits, and writes a redacted log entry.
- **Frontend** — React Router + MobX in `apps/web` (settings pages, profile tab, Development panel on the work item) and an instance-admin page in `apps/admin`; shared types and constants in `packages/types` / `packages/constants`; strings in `packages/i18n`.

Decisions and their alternatives are in [research.md](./research.md); tables in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript in strict mode (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2, Django REST Framework 3.18, Celery 5.5 (+ django-celery-beat), `requests` 2.33 through the existing pinned-IP transport, `cryptography` (Fernet, X.509 parsing), `PyJWT` (GitHub App JWTs), `django-redis`; React Router, MobX, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/i18n`. **No new third-party dependency** on either side — provider APIs are called over the existing HTTP stack rather than through SDKs, so every request passes the outbound policy.

**Storage**: PostgreSQL (one new migration in the `db` app, plus two nullable columns on `issue_activities`); Redis for OAuth state, installation-token cache, rate-limit counters, comment batching and permission-check cache; RabbitMQ as the Celery broker

**Testing**: pytest (`unit` and `contract` markers) in the Docker stack of `docker-compose-test.yml`; `ruff`; `pnpm check` (oxfmt, OxLint, `tsc`); `pnpm --filter=@plane/i18n sync:check`; vitest only in packages that already have it

**Target Platform**: Linux containers — API (gunicorn/uvicorn), Celery worker and beat, behind the Caddy proxy in `apps/proxy`; browsers for web/admin. Self-managed and Plane Cloud, distinguished by `settings.IS_SELF_MANAGED`

**Project Type**: Web application in a pnpm/turbo monorepo — Django API + React front ends

**Performance Goals**: webhook acknowledgement < 1 s (FR-026); event → Development panel p50 ≤ 5 s, p95 ≤ 30 s (SC-002); summary comment reflects changes within 1 min, batched per PR over 5 s (SC-004, FR-043)

**Constraints**: ≤ 50 outbound requests/s per connection with back-off (FR-057); inbound payload ≤ 5 MB and per-connection rate limits (FR-027); test-connection and log excerpts ≤ 2 KB; ≤ 50 work items per PR/commit (FR-030); 30-day log retention (FR-050); secrets write-only and encrypted at rest (FR-009); tenant isolation is structural, not filter-based (FR-024/025)

**Scale/Scope**: 214 workspaces to migrate from the legacy integration; design target of thousands of workspaces on Cloud, tens of connections and hundreds of linked repositories per workspace, bursts of hundreds of events per minute per connection. Scope: 12 new tables, ~30 API routes, 2 inbound webhook routes, 6 Celery tasks, 7 UI screens across 2 apps, 23 locales

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so there are no constitutional gates to evaluate and none are violated. In its absence the repository's own rules (`AGENTS.md`) are treated as the gates for this plan:

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | How the design complies |
|---|---|---|---|
| Use existing languages, frameworks, structure | PASS | PASS | Django app layout, DRF views, Celery tasks, MobX stores, React Router routes — all in their existing folders; no new app, service or package |
| Dependencies via uv / `catalog:`; none added casually | PASS | PASS | No new dependency |
| Migrations generated with `makemigrations`, lockfile committed, never hand-edited | PASS | PASS | One `db` migration; `migrations_lockfile.txt` regenerated by the command |
| All features require unit tests, using the package's test framework | PASS | PASS | Test matrix in [quickstart.md](./quickstart.md); pure logic isolated so it is unit-testable |
| Strict TypeScript; oxfmt / OxLint clean | PASS | PASS | Types in `packages/types`; `pnpm check` in the validation steps |
| Stores in each app's `store/`; primitives from `@makeplane/propel`; composites via `@plane/blocks` subpaths | PASS | PASS | See [contracts/ui.md](./contracts/ui.md) |
| Every locale has the same keys; `translate` skill; `sync:check` | PASS | PASS | New keys under `integration.json` for all 23 locales |
| New `.py` / `.ts` / `.tsx` files carry the `COPYRIGHT.txt` header | PASS | PASS | Stated as a requirement for every new file |
| PRs target `preview` | PASS | PASS | Delivery note below |

Result: **no violations**; Complexity Tracking is empty. Recommendation: run `/speckit-constitution` so later features have explicit gates.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md          # app, public and instance-admin HTTP API
│   ├── webhook-intake.md    # inbound provider events
│   ├── provider-outbound.md # calls to code hosts, provider adapter interface, comment format
│   └── ui.md                # screens, visibility, UI guarantees, frontend layout
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                      # rewritten by makemigrations
└── plane/
    ├── db/
    │   ├── models/
    │   │   ├── git_sync.py                      # NEW  all Git Sync models
    │   │   ├── __init__.py                      # export new models
    │   │   ├── issue.py                         # IssueActivity: + source, source_data
    │   │   └── user.py                          # BotTypeEnum.GIT_SYNC
    │   └── migrations/0126_git_sync.py          # NEW  generated
    ├── utils/
    │   ├── url_security.py                      # PinnedIPAdapter: optional ssl_context (additive)
    │   ├── instance_config_variables/core.py    # + GIT_SYNC keys
    │   └── git_sync/                            # NEW  domain package (no HTTP views here)
    │       ├── outbound.py                      # destination policy, pinned transport, origin binding,
    │       │                                    #   rate limit, retries, redacted call logging
    │       ├── redaction.py                     # header allow-list, URL / body scrubbing
    │       ├── secrets.py                       # fail-closed encrypt / decrypt wrapper
    │       ├── flags.py                         # is_git_sync_enabled(workspace)
    │       ├── oauth_state.py                   # session-bound single-use state + PKCE
    │       ├── references.py                    # identifier + closing-keyword parser, resolver
    │       ├── branch_name.py                   # <identifier>-<slug> generator
    │       ├── summary_comment.py               # renderer (escape, visibility tiers, collapse)
    │       ├── automation.py                    # triggers, write-access gate, actor resolution, ledger
    │       ├── bot.py                           # per-workspace bot + project membership
    │       ├── legacy.py                        # one-time migration of legacy GitHub data
    │       ├── providers/
    │       │   ├── base.py                      # Provider protocol, normalised events
    │       │   ├── github.py                    # github.com + Enterprise Server
    │       │   └── gitlab.py                    # gitlab.com + self-managed
    │       └── services/                        # rules shared by app API and public API
    │           ├── connections.py               # create/test/update/disconnect, can_use()
    │           ├── links.py                     # link/unlink/mappings with server-side verification
    │           ├── development.py               # panel query, create branch, open draft PR
    │           └── sync_log.py                  # listing by role, replay
    ├── app/
    │   ├── permissions/git_sync.py              # NEW  GitSyncEnabledPermission
    │   ├── serializers/git_sync.py              # NEW  explicit field allow-lists, no secret fields
    │   ├── views/git_sync/                      # NEW
    │   │   ├── connection.py  personal.py  oauth.py  settings.py
    │   │   ├── link.py  development.py  log.py  webhook.py
    │   │   └── __init__.py
    │   ├── views/__init__.py                    # export
    │   ├── urls/git_sync.py                     # NEW
    │   ├── urls/__init__.py                     # include
    │   ├── views/workspace/member.py            # call revoke_personal_connections on remove / leave
    │   ├── views/user/base.py                   # … on deactivation
    │   └── serializers/workspace.py             # + git_sync_enabled (read-only)
    ├── api/
    │   ├── views/git_sync.py                    # NEW  public API: development (read), links (list/create)
    │   ├── serializers/git_sync.py              # NEW
    │   ├── urls/git_sync.py                     # NEW
    │   └── views/member.py                      # call revoke_personal_connections
    ├── bgtasks/
    │   ├── git_sync_task.py                     # NEW  process_delivery, refresh_summary_comment,
    │   │                                        #   register_webhook, remove_webhook, refresh_repository
    │   ├── issue_activities_task.py             # issue_activity(source=…); schedule comment refresh on state change
    │   └── cleanup_task.py                      # delete_git_sync_logs (30 d), delete_orphan_git_activity (90 d)
    ├── license/
    │   ├── api/views/configuration.py           # mask encrypted GIT_SYNC values; validate trusted hosts
    │   ├── api/views/workspace.py               # per-workspace git-sync switch
    │   ├── urls.py
    │   └── bgtasks/telemetry_metrics.py         # aggregate Git Sync metrics
    ├── settings/common.py                       # CELERY_IMPORTS, throttle rates, GIT_SYNC_MAX_WEBHOOK_BYTES
    ├── celery.py                                # beat entries for the two cleanup tasks
    └── tests/
        ├── unit/git_sync/                       # NEW  pure-logic tests
        ├── unit/bg_tasks/test_git_sync_*.py     # NEW
        ├── contract/app/test_git_sync_*_app.py  # NEW
        ├── contract/api/test_git_sync_api.py    # NEW  (+ extend test_api_permission_parity.py)
        └── factories.py                         # + Git Sync factories, payload fixtures

apps/web/
├── app/routes/core.ts                           # new routes
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/
│   ├── page.tsx                                 # legacy page: read-only banner
│   └── git-sync/{page.tsx, log/page.tsx}        # NEW
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx   # NEW
├── components/
│   ├── git-sync/{connections,links,development,log,profile}/   # NEW
│   ├── issues/issue-detail-widgets/             # Development collapsible + action buttons
│   ├── issues/issue-detail/issue-activity/      # "via Git Sync" on state activity
│   └── settings/profile/content/                # Connections tab
├── services/git-sync.service.ts                 # NEW
├── store/git-sync/                              # NEW  connection, link, development, log stores
├── store/root.store.ts                          # register
└── hooks/store/use-git-sync.ts                  # NEW

apps/admin/
└── app/(all)/(dashboard)/git-sync/              # NEW  apps, trusted hosts, per-workspace switch

packages/
├── types/src/git-sync.ts                        # NEW  (+ index.ts, activity + workspace types)
├── constants/src/git-sync.ts                    # NEW  (+ settings/{workspace,project,profile}.ts)
└── i18n/src/locales/*/integration.json          # git_sync keys, all locales
```

`apps/space` and `apps/live` are deliberately untouched: Development data must not reach published views (FR-032).

**Structure Decision**: The existing monorepo layout is kept as-is — backend work in `apps/api/plane` following its current split (`db/models`, `app` for the session API, `api` for the public v1 API, `bgtasks`, `utils`, `license` for instance settings, `tests/{unit,contract}`), frontend work in `apps/web` and `apps/admin` with shared code in `packages/{types,constants,i18n}`. The one new grouping is `plane/utils/git_sync/`, which holds every rule so that the two API surfaces, the Celery tasks and the tests call the same functions; views are thin.

## Design constraints carried into implementation

These follow from the spec's requirements and from how this codebase behaves; each has a test in [quickstart.md](./quickstart.md).

1. **One outbound door.** Only `plane/utils/git_sync/outbound.py` opens sockets. It enforces the three-tier destination policy on the resolved address (the existing `allowed_hosts` shortcut in `pinned_fetch` is not used because it skips the loopback/metadata checks), keeps TLS verification on, binds credentials to `credential_origin`, follows redirects and next-page links only on the same origin, and logs after redaction. ([research R1–R5](./research.md))
2. **Events are confined to their connection.** Authentication happens before anything is stored; the repository is resolved by `(connection_id, external_id)` only; de-duplication is per connection. ([contracts/webhook-intake.md](./contracts/webhook-intake.md))
3. **Server-side verification on every route into a link.** Same service function for UI, app API and public API: workspace match, `can_use`, and live proof that the connection can reach the repository; repository attributes come from the provider, not from the request. ([contracts/rest-api.md](./contracts/rest-api.md))
4. **Secrets are write-only.** Encrypted columns, absent from serializers by construction (explicit field lists), never passed to tasks or logs; the webhook secret appears in exactly one response. Unshared personal connections store no token at all. ([research R4, R7](./research.md))
5. **Identity is established, never asserted.** github.com installations need proof from GitHub; OAuth flows are session-bound, single-use and redirect only to fixed paths; automation credits a person only via a personal connection or a host-attested e-mail, and only if that person could make the change. ([research R6, R7, R13](./research.md))
6. **References are opt-in per project.** Identifiers resolve only in projects linked to the repository; nothing about other items is revealed in Plane, in responses, or on the code host. ([research R17](./research.md))
7. **Idempotency by ledger.** Natural-key upserts plus `GitAutomationEvent` make redelivery and replay no-ops. ([data-model.md](./data-model.md))
8. **Existing visibility rules, reused not re-implemented.** `allow_permission`, the project permission classes and `issue_hidden_from_guest` gate Development data exactly like other work-item sub-resources.
9. **Flag enforced on the server** in a permission class, the webhook view and each task. ([research R8](./research.md))
10. **Code-host text is untrusted** in Plane's UI, and Plane text is untrusted in the code host's comment. ([research R14, R18](./research.md))

## Decisions made without a reviewer

Nobody was available during planning. The following were decided here and are recorded in [research.md](./research.md); the first three change behaviour someone reading only the spec might not expect and should be confirmed before implementation.

| # | Decision | Where |
|---|---|---|
| 1 ⚑ | Every migrated legacy connection starts in "needs re-authorization"; legacy tokens are not copied. All repository/project associations are kept. | R15 |
| 2 ⚑ | Personal connections request identity-only scope and store no token; sharing is a second authorization with wider scope. | R7 |
| 3 ⚑ | The repository has no feature-flag system (the spec assumed one). A per-workspace switch is built as part of this feature and toggled by instance admins. | R8 |
| 4 | Plane's generated webhook secret is authoritative for Enterprise Server too (resolves FR-001 vs FR-007). | R6 |
| 5 | Host-attested e-mail = the account's public e-mail on the code host; coverage without a personal connection will be below the PRD's expectation. | R13 |
| 6 | *PR merged* moves items referenced with a closing keyword; moving on any reference is a per-link option. | R13 |
| 7 | Trusted hosts are instance configuration read from the database at call time; exact host names and bounded CIDRs only. | R2 |
| 8 | Activity origin is stored in two new nullable `IssueActivity` columns. | R12 |
| 9 | Inbound payload limit 5 MB; larger deliveries are rejected with `413`. | R10 |
| 10 | Workspace default mappings are expressed as state groups, since a workspace default cannot name a project's state. | data-model |

The spec's own departures from the PRD (D1–D10) are implemented as written.

## Delivery notes

- Suggested slicing for `/speckit-tasks`, each independently testable: **foundation** (models, flag, secrets, outbound client, instance settings) → **US1** connections → **US2** links → **US3** intake + references + panel → **US4** automation + bot → **US5** summary comment → **US6** actions → **US7** personal connections → **US8** log UI + replay → **US9** legacy migration.
- Rollout follows the spec: flag off by default on Cloud until beta (`GIT_SYNC_DEFAULT_ENABLED=0` there), on by default for self-managed 1.16; legacy models are removed in 1.17, not here.
- PRs go to `preview`. The working tree is currently on a detached `HEAD`; create the feature branch with the `branch-name` skill's format before the first commit.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — nothing to justify.
