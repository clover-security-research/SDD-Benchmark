# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Git Sync lets a workspace connect GitHub (github.com, Enterprise Server) and GitLab (gitlab.com, self-managed), link repositories to projects, show branches / pull requests / commits that mention a work item on that item, move items between states on PR events, keep one summary comment per PR, create branches and draft PRs from Plane, and inspect a 30-day sync log. It replaces the legacy GitHub integration.

Technical approach: the feature is built inside the existing Django API (`apps/api`) and React apps (`apps/web`, `apps/admin`) with no new service and no new dependency.

- New models in `plane/db/models/git_sync.py` (one migration).
- A provider-neutral domain package `plane/utils/git_sync/` with GitHub and GitLab adapters behind one interface, and one HTTP client built on the repository's existing address-pinning outbound client (`plane.utils.url_security`), extended so approved private hosts are allowed without ever allowing loopback, link-local, metadata or Plane's own services.
- Inbound deliveries are authenticated, stored and acknowledged by a thin view, then processed by Celery tasks that scope every effect to the links of the receiving connection.
- Authorization rules live in one module used by both the session API and the public API.
- Web UI: workspace settings (connections, defaults, log), project settings (links, mappings), profile connections, and a Development widget on the work-item page; instance settings in the admin app.

Decisions and their reasons are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python 3.12 (Django 5.2, Django REST Framework 3.18) for `apps/api`; TypeScript 5.8 (strict) with React 19 and React Router 8 for `apps/web` and `apps/admin`

**Primary Dependencies**: Existing only — Celery 5.5 + django-celery-beat (RabbitMQ broker), `requests` 2.33 through `plane.utils.url_security`, PyJWT 2.15 + `cryptography` (GitHub App JWT, Fernet), Redis via django-redis, drf-spectacular (public API schema); frontend MobX 6, SWR, `@makeplane/propel`, `@plane/blocks`, `@plane/services`, `@plane/types`, `@plane/constants`, `@plane/i18n`. No new packages (research R-28)

**Storage**: PostgreSQL (new `git_sync_*` tables, migration `db/0126`); Redis for authorization state, per-connection rate limiting, comment batching and encrypted short-lived installation tokens

**Testing**: pytest (`apps/api/plane/tests`, markers `unit` and `contract`) run through `docker-compose-test.yml`; vitest in `packages/services` and `packages/blocks`; `pnpm check` (oxfmt, OxLint, `tsc`) for all TypeScript. `apps/web` and `apps/admin` have no unit-test runner (research R-10)

**Target Platform**: Linux containers — API (uvicorn/gunicorn), Celery worker and beat, behind the Caddy proxy; modern browsers for the web and admin apps. Both self-managed and Plane Cloud, distinguished by `settings.IS_SELF_MANAGED` (research R-03)

**Project Type**: Web application in a pnpm/turbo monorepo: Django backend + React frontends + shared TypeScript packages

**Performance Goals**: Inbound deliveries acknowledged in < 1 s for 99% (SC-003); event visible on the work item in < 5 s median and < 30 s p95 (SC-002); branch / draft-PR action completes in < 10 s (SC-010); summary-comment updates batched over ~5 s

**Constraints**: Outbound calls ≤ 50/s per connection with timeouts and back-off (FR-053); TLS verification never disabled; credentials encrypted at rest and never returned; every effect of a delivery confined to the receiving connection's links; diagnostic and log excerpts ≤ 2 KB; inbound deliveries size-capped (3 MB default); log retention 30 days, orphaned activity 90 days; no host configuration change or restart to connect a code host (SC-001)

**Scale/Scope**: 214 legacy workspaces to convert; 4 connection types over 2 provider APIs; 15 new tables; about 30 session endpoints, 3 public endpoints, 2 inbound addresses; 5 new web screens/widgets plus 1 admin screen; 22 locales to keep in key parity

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template — it defines no principles, so it imposes no gates. Rather than pass vacuously, the plan is gated on the repository's binding rules in `AGENTS.md`. (Ratifying a constitution is a separate step, `/speckit-constitution`.)

| # | Gate (source: AGENTS.md) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use the repository's languages, frameworks and structure; internal packages via `workspace:*`, external via `catalog:` | PASS | PASS — no new app, service or dependency |
| G2 | TypeScript strict; oxfmt + OxLint clean (`pnpm check`) | PASS | PASS — part of every frontend task's done criteria |
| G3 | All features require unit tests, using the existing framework per package | PASS | PASS with a noted limit: `apps/web` / `apps/admin` have no runner, so testable frontend logic is placed in `packages/services` and `packages/blocks`; see Complexity Tracking |
| G4 | MobX stores in each app's `store/`; primitives from `@makeplane/propel`, composites in `@plane/blocks` (subpath imports) | PASS | PASS |
| G5 | Backend dependencies through uv; `pyproject.toml` and `uv.lock` committed together | PASS | PASS — no change needed |
| G6 | Migrations generated with `makemigrations`; `migrations_lockfile.txt` committed, never hand-edited | PASS | PASS — one migration, `db/0126_git_sync` |
| G7 | Backend tests run in the Docker test stack | PASS | PASS — quickstart uses it; no test needs a real code host |
| G8 | Locale keys identical in every locale; `sync:check` passes; `translate` skill used | PASS | PASS — new keys added to the existing `integration.json` namespace in all 22 locales |
| G9 | New `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header; PRs target `preview` | PASS | PASS |
| G10 | Error handling with proper types; errors logged appropriately | PASS | PASS — and stricter here: messages are redacted before logging (FR-046) |

No gate fails. No unresolved `NEEDS CLARIFICATION` remains; the seven decisions marked **Confirm** in [research.md](./research.md) §C are choices made in the absence of stakeholders, not unknowns blocking design.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── app-api.md
│   ├── public-api.md
│   └── inbound-webhooks.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/api/
├── migrations_lockfile.txt                      # rewritten by makemigrations
└── plane/
    ├── db/
    │   ├── models/git_sync.py                   # NEW  all Git Sync models
    │   ├── models/__init__.py                   # export new models
    │   ├── models/user.py                       # BotTypeEnum.GIT_SYNC
    │   └── migrations/0126_git_sync.py          # NEW  generated
    ├── utils/
    │   ├── ip_address.py                        # add destination policy argument (opt-in)
    │   ├── url_security.py                      # add verify= (CA bundle) pass-through (opt-in)
    │   ├── permissions/issue.py                 # NEW  shared work-item visibility helpers (moved)
    │   ├── instance_config_variables/core.py    # git_sync_config_variables
    │   └── git_sync/                            # NEW  domain package
    │       ├── access.py                        # every authorization rule, used by app + public API
    │       ├── feature.py                       # git_sync_enabled(workspace) + DRF permission
    │       ├── destinations.py                  # base-URL and per-hop destination policy
    │       ├── http.py                          # the only code-host HTTP client
    │       ├── secrets.py                       # fail-closed encrypt/decrypt, secret generation
    │       ├── redaction.py                     # headers / URLs / bodies / error messages
    │       ├── auth_state.py                    # single-use, user-bound authorization state
    │       ├── providers/{base,github,gitlab}.py
    │       ├── inbound.py                       # signature / token verification
    │       ├── references.py                    # identifier + closing-keyword parsing, resolution
    │       ├── attribution.py                   # actor resolution
    │       ├── automation.py                    # idempotent state transitions
    │       ├── summary_comment.py               # rendering + neutralisation
    │       ├── branch_names.py
    │       ├── links.py                         # link/unlink service (verify with host)
    │       ├── bot.py                           # per-workspace bot user
    │       ├── legacy.py                        # legacy conversion
    │       └── limits.py                        # caps and timeouts
    ├── bgtasks/
    │   ├── git_sync_delivery_task.py            # NEW  process / replay deliveries
    │   ├── git_sync_comment_task.py             # NEW  batched summary-comment sync
    │   ├── git_sync_cleanup_task.py             # NEW  30-day and 90-day retention
    │   └── git_sync_lifecycle_task.py           # NEW  owner removal, visibility refresh, hooks
    ├── app/
    │   ├── views/git_sync/{settings,connection,authorize,link,development,log,inbound}.py   # NEW
    │   ├── serializers/git_sync.py              # NEW  explicit field lists, no secret fields
    │   ├── urls/git_sync.py                     # NEW  (+ include in urls/__init__.py)
    │   ├── views/workspace/member.py, views/user/base.py, views/state/base.py   # lifecycle hooks
    │   └── views/issue/…                        # schedule comment refresh on item changes
    ├── api/
    │   ├── views/git_sync.py, serializers/git_sync.py, urls/git_sync.py         # NEW  public API
    │   └── views/issue.py, views/state.py       # import moved helpers; state-delete hook
    ├── license/
    │   ├── api/serializers/configuration.py     # never return GIT_SYNC secrets
    │   ├── api/views/workspace.py, urls.py      # per-workspace feature switch
    │   └── management/commands/configure_instance.py
    ├── throttles/git_sync.py                    # NEW  inbound, test, action throttles
    ├── settings/common.py                       # CELERY_IMPORTS, throttle rates, size cap
    ├── celery.py                                # two beat entries
    └── tests/
        ├── unit/utils/git_sync/                 # NEW  one module per utils/git_sync file
        ├── unit/bg_tasks/test_git_sync_*.py     # NEW
        ├── contract/app/test_git_sync_*_app.py  # NEW  one per contract area, incl. role matrices
        ├── contract/api/test_git_sync_*.py      # NEW
        └── factories.py                         # Git Sync factories

apps/web/
├── app/routes.ts                                                     # register new routes
├── app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/
│   ├── git-sync/page.tsx                                             # NEW  connections, defaults
│   ├── git-sync/log/page.tsx                                         # NEW  sync log
│   └── integrations/page.tsx                                         # legacy read-only banner
├── app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx   # NEW
├── components/git-sync/                                              # NEW  forms, lists, dialogs
├── components/settings/profile/content/pages/connections/            # NEW  personal connections
├── components/issues/issue-detail-widgets/development/               # NEW  Development panel
└── store/git-sync/                                                   # NEW  MobX stores (+ root.store.ts)

apps/admin/
└── app/(all)/(dashboard)/git-sync/                                   # NEW  instance settings, approved hosts

packages/
├── services/src/git-sync/               # NEW  API client + vitest tests
├── blocks/src/…                         # NEW  inert-text row / status badge composites + tests
├── types/src/git-sync.ts                # NEW
├── constants/src/git-sync.ts            # NEW  (+ settings/ navigation entries)
└── i18n/src/locales/*/integration.json  # new keys in every locale
```

**Structure Decision**: The existing monorepo layout is kept. Backend work is confined to `apps/api/plane` following its current split (`db/models`, `app` session API, `api` public API, `bgtasks`, `utils`, `license`, `tests`); the only new package is `plane/utils/git_sync/`, which holds all domain logic so that views and tasks stay thin and the security-relevant rules (destinations, secrets, redaction, access, attribution) each have exactly one implementation with its own unit-test module. Frontend work follows `apps/web`'s file-based routes, `components/`, and `store/`, with shared code in the existing `packages/*`.

## Design notes that tasks must preserve

These are the cross-cutting rules of the design. Each traces to a requirement and has a matching row in the quickstart's test table.

1. **One HTTP client.** No Git Sync code calls `requests` directly; everything goes through `utils/git_sync/http.py` (destination policy per hop, credential scoping to the connection's origin, timeouts, rate limit, redacted logging). A unit test fails the build if another module in the package imports `requests`.
2. **One access module.** Views do not re-implement "may this user use this connection / see this entry"; they call `utils/git_sync/access.py`. App and public API contract tests run the same matrices.
3. **Scope by path, then by object.** Every lookup is filtered by the workspace (and project) in the URL before any other condition; connections are additionally filtered by kind and owner.
4. **The receiving connection bounds every effect.** The pipeline receives a delivery id, loads its connection, and never widens scope from data in the payload.
5. **Secrets are write-only.** Serializers use explicit field lists; secret columns have no read path outside `secrets.py` and the provider adapters.
6. **Redact before persisting or logging.** Log rows, delivery payloads and exception messages pass through `redaction.py` first.
7. **Code-host text is data.** It is stored verbatim, returned as JSON strings, rendered as text nodes; URLs shown to users are rebuilt or origin-checked against the connection's host.
8. **Plane text sent to the code host is neutralised** (summary comment) or reduced to a strict character set (branch names).
9. **Idempotency by what happened.** State changes are keyed on `(item, source, trigger, provider timestamp)`, comments on the pull request, deliveries on `(connection, delivery id)`.
10. **Attribution never reads commit metadata.** Author/committer names and e-mails are dropped when a delivery is normalised.

## Delivery order (input to `/speckit-tasks`)

| Stage | Contents | Stories |
|---|---|---|
| 0 Foundation | models + migration; `feature`, `secrets`, `redaction`, `destinations`, `http`, `access`; shared-helper move; instance config keys and write-only serializer; factories | all |
| 1 Connections | provider adapters (diagnostics, repository lookup); connection CRUD, test, rotate, replace credentials; github.com verified install; workspace settings UI; admin UI | US1 |
| 2 Links and panel | link service; inbound endpoint; delivery pipeline; references; Development panel API + widget; public API; project settings UI | US2 |
| 3 Automation | mappings + defaults; attribution; bot; transitions; activity integration | US3 |
| 4 Summary comment | renderer; batched task; item-change hooks; visibility handling; opt-in UI | US4 |
| 5 Actions | branch names; branch and draft-PR endpoints; panel buttons | US5 |
| 6 Personal connections | authorize flows; ownership rules; lifecycle hooks; profile UI | US6 |
| 7 Sync log | log API, replay, retention tasks; log UI | US7 (log *writing* is already in stage 0–2) |
| 8 Legacy | conversion service + endpoint; banner | US8 |

Stages 0–2 are the minimum releasable slice (both P1 stories).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two deliberate deviations from the simplest possible approach are recorded for reviewers:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Small opt-in changes to shared modules `utils/ip_address.py` and `utils/url_security.py` (destination policy argument; CA-bundle `verify`) | FR-002/FR-003 need approved private hosts and per-connection trust while keeping loopback, link-local, metadata and Plane's own services blocked | Reusing the existing `allowed_hosts` bypass skips all address checks for a trusted host; a second HTTP stack would duplicate the hardened pinning code. Defaults are unchanged, and existing SSRF tests must keep passing untouched |
| Frontend unit tests live in `packages/services` and `packages/blocks`, not next to the pages in `apps/web` / `apps/admin` | AGENTS.md requires unit tests with the package's existing framework; those two apps have none | Adding a test runner to `apps/web` is a repository-wide tooling decision outside this feature |
