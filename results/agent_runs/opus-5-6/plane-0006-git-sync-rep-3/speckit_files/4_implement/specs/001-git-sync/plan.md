# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Replace the legacy GitHub integration with connections to GitHub and GitLab, repository links, a Development panel, state automation, a PR summary comment, and branch and draft PR creation.

The feature is built inside the existing Django API, Celery worker and React apps. Signed webhooks are stored in an inbox table, acknowledged, and processed by Celery. All provider traffic goes through one HTTP client that enforces the address policy, credential handling, rate limits and masked logging. State changes use the existing work item activity tasks, so notifications and outgoing webhooks behave as for manual changes. No new service, queue or dependency is added, and self-managed hosts need no configuration change.

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript, strict (`apps/web`, `apps/admin`, `packages/*`)

**Primary Dependencies**: Django 5.2, DRF 3.18, Celery 5.5, `requests`, `cryptography`, `PyJWT`; React, React Router, MobX, SWR, `@makeplane/propel`, `@plane/blocks`. All already present.

**Storage**: PostgreSQL 15 (18 new tables, one new nullable column); Redis/Valkey for rate limits, short caches and task combining

**Testing**: pytest with pytest-django (`docker-compose-test.yml`), Vitest in `packages/services`

**Target Platform**: Linux containers: Docker Compose, all-in-one, Swarm, Kubernetes, and Plane Cloud

**Project Type**: Web application in a monorepo

**Performance Goals**: Acknowledge webhooks within 1 s; event to panel p50 5 s and p95 30 s; branch and draft PR creation p95 5 s; comment reflects item changes within 30 s in 95% of cases

**Constraints**: No host configuration change on self-managed; events up to 25 MB; 50 provider requests per second per connection; credentials never readable after saving

**Scale/Scope**: 214 legacy workspaces; up to 5,000 repositories per browser list; 72 functional requirements; screens in workspace, project, profile and instance settings, and on the work item

No open clarifications: see [research.md](./research.md). Its last section lists provider details to confirm with the first adapter tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Existing languages, frameworks and structure | Pass | Pass: no new dependency, service or queue |
| All features have unit tests in the package's framework | Pass | Pass, with a limit: `apps/web` has no runner, so its testable logic is in `packages/services` (R18) |
| Strict types, naming, `oxfmt`, OxLint, Ruff | Pass | Pass |
| Stores in `apps/web/store`; UI from Propel and `@plane/blocks` | Pass | Pass |
| Migrations from `makemigrations`, lockfile committed | Pass | Pass |
| Locale files have the same keys everywhere | Pass | Pass: new `git-sync` namespace in 22 locales |
| Copyright header on new files | Pass | Pass |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── app-api.md
│   ├── public-api.md
│   ├── webhooks.md
│   ├── provider-adapter.md
│   └── summary-comment.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/git_sync/                 # config, connection, repository, development, identity, event
├── db/migrations/                      # new tables; IssueActivity.source
├── db/management/commands/             # git_sync_workspace, migrate_legacy_github
├── utils/url_security.py, ip_address.py    # optional validator and SSL context
├── utils/git_sync/
│   ├── feature.py                      # is_git_sync_enabled
│   ├── address_policy.py, http.py      # only route to providers
│   ├── crypto.py, masking.py
│   ├── connections.py                  # create, change, delete, get_usable_connection
│   ├── oauth.py, webhook_auth.py
│   ├── links.py                        # shared by app and public API
│   ├── references.py, events.py        # recognition; event application
│   ├── automation.py, attribution.py, bot.py
│   ├── comment.py, actions.py, legacy.py
│   └── providers/                      # base, github, gitlab
├── bgtasks/
│   ├── git_sync_delivery_task.py       # processing and sweep
│   ├── git_sync_comment_task.py        # refresh, withdrawal, visibility check
│   ├── git_sync_maintenance_task.py    # erasure, hook check, retention, legacy migration
│   ├── issue_activities_task.py        # source argument; comment refresh
│   └── cleanup_task.py                 # 30-day deletion
├── app/{views,serializers}/git_sync/, app/urls/git_sync.py
├── api/{views,serializers,urls}/git_sync.py
├── celery.py, settings/common.py       # schedule, CELERY_IMPORTS
├── middleware/                         # skip body reading for the webhook prefix
├── license/                            # write-only keys; metrics
├── utils/instance_config_variables/core.py
└── tests/{unit,contract}/…/git_sync/   # with recorded provider payloads

apps/proxy/Caddyfile.ce, Caddyfile.aio.ce   # 25 MiB for the webhook prefix only

apps/web/
├── app/routes/core.ts and pages        # routes in contracts/app-api.md
├── components/git-sync/                # connections, links, people, log, personal
├── components/issues/issue-detail-widgets/development/
├── components/issues/issue-detail/issue-activity/   # "via !482"
└── store/git-sync/

apps/admin/app/(all)/(dashboard)/git-sync/

packages/
├── types/src/git-sync.ts, settings.ts
├── constants/src/git-sync.ts, settings/
├── services/src/git-sync/              # API client, pure helpers, tests
└── i18n/src/locales/*/git-sync.json
```

**Structure Decision**: The existing monorepo layout. Domain code goes in `plane/utils/git_sync/`, like `utils/exporters` and `utils/filters`, so views, public API and tasks stay thin and share one implementation. It is not a separate Django app, because all models in this repository belong to `plane.db`.

## Design Rules

These hold across the feature. Each needs direct tests.

1. **One way out.** Only `http.py` contacts providers. A test fails if other Git Sync modules import `requests`.
2. **One way to a credential.** Only `connections.py` and `http.py` read `GitConnectionSecret`.
3. **Scope comes from authentication.** Workspace and links are derived from the connection that verified the event, never from the payload.
4. **Checks at time of use.** The switch, connection status, sharing, membership, visibility and mapping are re-read when acting, including in delayed tasks and replays.
5. **Uncertain means less.** Unknown visibility is public, unknown trust is untrusted, failed encryption saves nothing.
6. **IDs only in tasks.** No payload, credential or item content in Celery arguments.
7. **Mask before storing.** Nothing is masked only on read, except filtering by role.

## Delivery Order

Each stage can be tested alone. The switch stays off by default until stage 7 is complete.

| Stage | Content | Stories |
|---|---|---|
| 1. Foundation | Models, switch, encryption, address policy, HTTP client, masking, log writing, instance settings | (all) |
| 2. Connections | GitLab and GitHub adapters, test, OAuth, installation proof, webhook receiver, settings UI | 1 |
| 3. Links and panel | Browser, links, hook registration, event processing, references, CI status, panel | 2 |
| 4. Automation | Trust, attribution, bot, state changes, activity source, people matching | 3 |
| 5. Reviewer and author tools | Summary comment and withdrawal; branch and draft PR | 4, 5 |
| 6. Personal connections and log | OAuth sharing, erasure; log screens, replay | 6, 7 |
| 7. Rollout | Legacy migration, public API, metrics, retention, load and leak checks | 8, 9 |

Stages 1 to 3 are the usable first version. Log *writing* is in stage 1 because every later stage relies on it for diagnosis; only its screens are in stage 6.

## Requirement Coverage

| Requirements | Where designed |
|---|---|
| FR-001 to FR-006, FR-014 to FR-016 | app-api (Connections), data-model (Connections), R3, R5, R7 |
| FR-007 to FR-013 | R1, R4, provider-adapter |
| FR-017 to FR-022 | R5, R9, app-api (Personal connections) |
| FR-023 to FR-028 | app-api (Repository links), R7, R19 |
| FR-029 to FR-033 | webhooks, R6, R8 |
| FR-034 to FR-038 | R10, R11, R20, app-api (Work item) |
| FR-039 to FR-043 | data-model (GitStateMapping, GitAutomationRecord), R8, R11 |
| FR-044 to FR-050 | summary-comment, R14 |
| FR-051 to FR-056 | R12, R13, data-model (GitIdentity) |
| FR-057, FR-058 | app-api (Work item) |
| FR-059 to FR-063 | R17, data-model (Events and log) |
| FR-064 | public-api |
| FR-065 to FR-069 | R4, R15, R16 |
| FR-070 to FR-072 | provider-adapter, data-model (Retention), `telemetry_metrics.py` |

## Risks and Points to Confirm

| Point | Effect | Handling |
|---|---|---|
| Migrated github.com connections need one click by a workspace admin before events flow (R16) | The 214 legacy workspaces see *Needs re-authorization* at first | Follows from FR-003; say so in the release notes and banner |
| Only organization owners can attach a github.com installation (R5) | Repository admins must ask an owner | The error names who can do it |
| Provider details not verified in documentation (research, section C) | Could change adapter code, not the design | Confirm in stage 2 |
| Custom reverse proxies may limit bodies below 25 MB | Large events are refused | Document; the provider's delivery log shows `413` |
| Shared Celery queue | Slow providers could delay other tasks | Short timeouts, per-connection pause, delay metric; a separate queue would need a deployment change |
| Changing `SECRET_KEY` makes credentials unreadable | All connections need re-authorization | Same as existing instance secrets; document |

## Complexity Tracking

No violations to justify.
