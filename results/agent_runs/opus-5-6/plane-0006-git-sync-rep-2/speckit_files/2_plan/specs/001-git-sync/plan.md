# Implementation Plan: Git Sync — GitHub & GitLab Development Integration

**Branch**: `001-git-sync` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-git-sync/spec.md`

## Summary

Workspaces connect GitHub or GitLab, projects link repositories, and branches, PRs and commits then appear on the work items they mention. PR events can move items, a comment on the PR shows ticket context, and members can start branches and draft PRs from an item.

**Approach**: extend the existing Django API and Celery workers, with no new service and no new dependency. Webhooks are authenticated, stored and acknowledged, then processed in the background. All provider traffic goes through one HTTP client that enforces the network, origin, rate and redaction rules. State changes are made at most once by a unique database row written in the same transaction. The UI is added to existing settings areas and the work-item page in `apps/web`, plus one page in `apps/admin`.

Reasons and rejected options are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (`apps/api`); TypeScript in strict mode, React with React Router (`apps/web`, `apps/admin`)

**Primary Dependencies**: Existing only. Django 5.2, Django REST Framework 3.18, Celery 5.5, `requests` 2.33, `cryptography`, `PyJWT`, `redis`; MobX, SWR, `@makeplane/propel`, `@plane/blocks`

**Storage**: PostgreSQL (18 new tables, 2 nullable columns on `issue_activities`); Redis for locks, rate limits, short-lived encrypted tokens and pending authorizations

**Testing**: pytest unit and contract tests in `docker-compose-test.yml`; Vitest in `packages/services`; `pnpm check`

**Target Platform**: Linux containers: Plane Cloud and self-managed (Compose, Swarm, Kubernetes, all-in-one)

**Project Type**: Web application in a pnpm/Turborepo monorepo with a Django API

**Performance Goals**: Webhooks acknowledged within 1 s; event visible in the panel within 5 s (median) and 30 s (95%); item change to comment update about 5 s

**Constraints**: No host change for self-managed private networks, so no new queue, container or required variable; outbound 50 calls/s per connection with 15 s/30 s timeouts; deliveries up to 5 MB; log kept 30 days; existing webhook SSRF protection unchanged

**Scale/Scope**: 214 legacy workspaces to migrate; up to 5,000 repositories per listing and 50 references per PR; 67 functional requirements, 9 user stories, about 9 screens, 22 locales

No open clarifications. Four provider details to confirm against live servers are listed in [research R24](./research.md#r24-to-verify-during-implementation); none affects the design.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules in `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Internal packages via `workspace:*`, external via `catalog:`; Python dependencies through `uv` | Pass | Pass: none added |
| Strict TypeScript; `oxfmt`, OxLint and Ruff clean | Pass | Pass: in quickstart |
| MobX stores in the app's `store/` folder | Pass | Pass: `apps/web/store/git-sync/` |
| Components from `@makeplane/propel` and `@plane/blocks` | Pass | Pass |
| All features have unit tests in the package's framework | Pass | Pass, with a limit: `apps/web` has no runner, so testable logic goes in `packages/services` |
| Migrations generated with `makemigrations`; lockfile committed, not hand-edited | Pass | Pass: `0126_git_sync` |
| Same translation keys in every locale | Pass | Pass: new `git-sync.json` namespace |
| Copyright header on new `.py`, `.ts`, `.tsx` files; PRs target `preview` | Pass | Pass |

**Result**: no violations.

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
│   ├── provider-interface.md
│   ├── outbound-http.md
│   └── ui.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

`+` new, `~` changed.

```text
apps/api/plane/
├── git_sync/                              +
│   ├── http.py                              # the only outbound client
│   ├── policy.py                            # address, origin and permitted-host rules
│   ├── redaction.py
│   ├── secrets.py                           # connection secrets and token cache
│   ├── ratelimit.py                         # token bucket, semaphore, locks
│   ├── providers/{base,github,gitlab}.py
│   ├── oauth.py                             # state, PKCE, installation check
│   ├── connections.py                       # create, test, remove, is_usable
│   ├── links.py                             # availability and link rules
│   ├── references.py                        # identifier and keyword parsing
│   ├── ingest.py                            # events to snapshots and references
│   ├── automation.py
│   ├── attribution.py                       # actor resolution and bot
│   ├── comments.py                          # audience rules and rendering
│   ├── text.py                              # neutralize_markdown
│   ├── actions.py                           # branch and draft PR
│   ├── panel.py                             # shared by app and public API
│   └── legacy.py
├── db/models/git_sync/                    +
├── db/models/{issue,user,__init__}.py     ~ origin columns, bot type, exports
├── db/migrations/0126_git_sync.py         +
├── db/management/commands/                + migrate_legacy_git_sync, set_git_sync
├── bgtasks/git_sync_task.py               + process, sweep, comment, reconcile, expire, migrate
├── bgtasks/issue_activities_task.py       ~ mark comments dirty
├── bgtasks/cleanup_task.py                ~ 30-day deletion
├── app/{views/git/,urls/git.py,serializers/git.py}  +
├── app/views/{state,project}/base.py      ~ mark comments dirty on renames
├── api/{views,urls,serializers}/git.py    +
├── license/                               ~ strict encryption, write-only settings, switch, metrics
├── utils/{url_security,ip_address}.py     ~ optional validator and CA data
├── utils/instance_config_variables/       ~ GIT_SYNC_* keys
├── middleware/logger.py                   ~ no query string for the callback
├── settings/common.py, celery.py          ~ task imports, blocked hosts, schedule
└── tests/{unit/git_sync,contract/app,contract/api}/  + test_git_sync_*.py

apps/web/
├── app/routes/core.ts                     ~
├── app/(all)/[workspaceSlug]/(settings)/settings/
│   ├── (workspace)/git-sync/              +
│   ├── (workspace)/integrations/page.tsx  ~ read-only banner
│   └── projects/[projectId]/git-sync/     +
├── components/git-sync/                   +
├── components/issues/issue-detail-widgets/development/                +
├── components/issues/issue-detail/issue-activity/…/actions/state.tsx  ~
├── components/settings/profile/content/pages/git-accounts/            +
└── store/git-sync/                        +

apps/admin/app/(all)/(dashboard)/git-sync/ +

packages/
├── types/src/git-sync/                    +
├── services/src/git-sync/                 + API client, tested helpers
├── constants/src/settings/*.ts            ~ new tabs
└── i18n/src/locales/*/git-sync.json       +
```

**Structure Decision**: The existing monorepo layout. Business rules live in `plane/git_sync/`, so the app API, public API and tasks share one implementation of permissions, validation and redaction (FR-061, FR-062).

## Key Design Points

**Trust boundaries.** Each is enforced in one place and has dedicated tests.

| Boundary | Enforced in |
|---|---|
| Plane → any server | `http.py` with `policy.py`, on every request |
| Provider → Plane | Webhook views, before anything is stored |
| Workspace ↔ workspace | `workspace` filter and connection-owned repositories |
| Project ↔ repository | `links.is_operational`, checked at time of use |
| Plane → readers of a repository | `comments.py` audience table, using visibility fetched at posting time |
| Provider account → Plane member | `attribution.py`; commit authors are never consulted |
| Browser → GitHub installation | `oauth.py`; the server lists what the user administers |

**Event flow.**

```text
webhook → verify → store + 202 → process_git_delivery
            ├─ update PR/branch/commit snapshot (row lock, reject stale data)
            ├─ rebuild references
            ├─ automation: run row + state + activity in one transaction
            └─ after commit: notifications, outgoing webhooks, comment (5 s batch)
```

## Delivery Order

Each phase can be shipped behind the workspace switch.

| Phase | Content | Stories |
|---|---|---|
| 1. Foundations | Models, strict secrets, outbound client and policy, redaction, call recording, switch, provider interface | — |
| 2. Connect and see | GitLab, GHES and github.com connections, tests, links, webhooks, references, panel | 1, 2 |
| 3. Automate | Mappings, attribution, bot, account screen, activity text | 3 |
| 4. On the PR | Comment, visibility checks, outside contributors | 4, 5 |
| 5. From the item | Branch and draft PR | 6 |
| 6. Personal | Connect, share, revoke | 7 |
| 7. Operate | Log screens, replay, metrics | 8 |
| 8. Migrate | Legacy move, banner | 9 |

Outside-contributor detection and the rule that only *merged* acts for them (FR-040) ship in phase 3 with automation. Otherwise strangers could move items between the two phases. Phases 1–4 are the minimum for the Cloud beta (2027-03-15).

Dropping the legacy tables is a separate 1.17 change, and must keep the two tables shared with Slack.

## Risks

| Risk | Handling |
|---|---|
| A workspace admin on self-managed probes other private hosts | Accepted in the spec. Permitted-host list; tests limited to 10/minute; all calls logged |
| Plane and the Git server share an IP address, or the server is on `100.64.0.0/10` | Refused by design; clear diagnosis; documented |
| Group webhooks need GitLab Premium | Project webhooks, then manual instructions |
| GitLab visibility change noticed up to 15 minutes late | Visibility re-read before every post; documented |
| GitLab disables webhooks after repeated failures | Fast acknowledgement; `last_delivery_at` shown on the connection |
| Corporate networks that require an outbound proxy | Not supported, because it would bypass address checks; documented |
| Password-only members are not matched by email | Admin mapping screen |
| Shared Celery queue under heavy load | Per-connection concurrency limit; a dedicated queue can be added later |

**For product and engineering review**: the spec asks for its departures from the PRD (1–5 above all) to be reviewed before planning. That has not happened. This plan follows the spec as written. The most expensive to reverse later is departure 5, per-connection storage of activity, because it shapes the tables.

## Complexity Tracking

No violations to justify.
