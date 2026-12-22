---
description: "Implementation checklist for Git Sync"
---

# Tasks: Git Sync

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — Sequential task IDs, optional `[P]` for parallel work, and `[USn]` for story tasks. Paths are relative to the repository root. New Python and TypeScript files use the repository copyright header. Unit and contract coverage follows the repository guide and the design’s testing requirements.

## Phase 1 — Setup

Prepare the existing monorepo tooling and test environments.

- [ ] T001 Prepare local and Docker test stacks and stage the disposable provider and tenant fixtures described by the quickstart in `setup.sh`, `docker-compose-test.yml`, `specs/001-add-git-sync/quickstart.md`.

## Phase 2 — Foundational

Establish shared identities, provider transport and rollout gates before story implementation.

- [ ] T002 [P] Cover destination and transport policy, CA isolation, redirects, pagination, rate limits, credentials and diagnostic redaction in `apps/api/plane/tests/unit/test_git_sync_transport.py`.
- [ ] T003 [P] Define common adapter types for authorization, discovery, normalization, CI, branch and draft actions, and comment operations in `apps/api/plane/utils/git_sync/provider.py`.
- [ ] T004 Define encrypted connection storage and ownership lifecycle using [data-model.md](data-model.md) for `Connection.Workspace`, `Connection.provider`, `Connection.ownership type`, `Connection.personal owner`, `Connection.connected-by user`, `Connection.provider account ID/login`, `Connection.installation or group ID`, `Connection.canonical base URL`, `Connection.CA bundle`, `Connection.encrypted credential material and key version`, `Connection.webhook key reference`, `Connection.health and last check` in `apps/api/plane/db/models/integration/git_sync_connection.py`.
- [ ] T005 Define tenant-safe repository identity and soft-disabled project links using [data-model.md](data-model.md) for `Repository.Provider`, `Repository.canonical host`, `Repository.immutable provider repo ID`, `Repository.display path`, `Repository.default branch`, `Repository.URL`, `Repository.visibility and access metadata` in `apps/api/plane/db/models/integration/git_sync_repository.py`.
- [ ] T006 Define project link ownership, overrides and unlink suppression using [data-model.md](data-model.md) for `Project repository link.Project/workspace`, `Project repository link.repository`, `Project repository link.selected connection`, `Project repository link.linked-by`, `Project repository link.status`, `Project repository link.project automation override`, `Project repository link.timestamps` in `apps/api/plane/db/models/integration/git_sync_link.py`.
- [ ] T007 Persist shared operation intents and diagnostic projections using [data-model.md](data-model.md) for `Operation and diagnostic.Actor`, `Operation and diagnostic.selected link`, `Operation and diagnostic.typed request fingerprint/idempotency key`, `Operation and diagnostic.provider result ID`, `Operation and diagnostic.outcome`, `Operation and diagnostic.timing`, `Operation and diagnostic.allowlisted diagnostic fields` in `apps/api/plane/db/models/integration/git_sync_operation.py`.
- [ ] T008 Register shared models and generate the Django migration and migration lockfile in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/`, `apps/api/migrations_lockfile.txt`.
- [ ] T009 Implement verified HTTPS with per-connection trust, deployment destination enforcement at connection time and across redirects and pagination, bounded responses, Redis rate limiting, provider retry guidance and sanitized diagnostics in `apps/api/plane/utils/git_sync/transport.py`.
- [ ] T010 [P] Define shared GitHub App, personal OAuth and deployment eligibility settings, with Cloud workspace beta starting 2027-03-15, GA targeted for 2027-05-03 and self-managed 1.16 enabled by default in `apps/api/plane/utils/instance_config_variables/extended.py`, `apps/api/plane/utils/git_sync/availability.py`.

## Phase 3 — US1 · Connect a code host and link repositories (P1, MVP)

**Goal** — Connect workspace and personal accounts and manage project links.

**Independent test** — Test and save private GitLab with a custom CA, link one repository to two projects, revoke a personal authorization, then unlink one project and verify its history and the other project’s eligibility.

- [ ] T011 [P] [US1] Cover GitHub App and GitLab token behavior, OAuth callback binding, discovery limits and link activation rules in `apps/api/plane/tests/unit/test_git_sync_connections.py`.
- [ ] T012 [P] [US1] Cover connection CRUD, tests, secret rotation, discovery, profile OAuth and repository link contracts with role and tenant checks in `apps/api/plane/tests/contract/test_git_sync_connections.py`.
- [ ] T013 [P] [US1] Implement GitHub.com and GHES App authentication, version and installation checks, and paginated discovery in `apps/api/plane/utils/git_sync/github.py`.
- [ ] T014 [P] [US1] Implement GitLab group or personal token authentication, version and group checks, discovery and automatic group webhook registration with manual fallback in `apps/api/plane/utils/git_sync/gitlab.py`.
- [ ] T015 [US1] Implement personal OAuth start and callbacks bound to session, workspace, provider and owner in `apps/api/plane/authentication/provider/oauth/git_sync.py`, `apps/api/plane/app/views/git_sync/oauth.py`.
- [ ] T016 [US1] Implement connection ownership, test and repair, safe metadata and write-only credentials, shared or GUID-scoped webhook instructions, and one-time secret creation and rotation in `apps/api/plane/utils/git_sync/connections.py`, `apps/api/plane/app/views/git_sync/connections.py`, `apps/api/plane/app/serializers/git_sync.py`.
- [ ] T017 [US1] Implement project-scoped repository discovery with pagination, search and refinement at 5,000 retrieved entries, and idempotent linking, relinking and unlink suppression in `apps/api/plane/utils/git_sync/links.py`, `apps/api/plane/app/views/git_sync/links.py`.
- [ ] T018 [US1] Mount connection, OAuth and project repository endpoints in `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/app/urls/__init__.py`.
- [ ] T019 [US1] Define typed connection and repository contracts, API clients and MobX state in `packages/types/src/git-sync.ts`, `apps/web/services/git-sync.service.ts`, `apps/web/store/git-sync.store.ts`.
- [ ] T020 [US1] Expose workspace connection management, diagnostics, webhook instructions and profile authorization, revocation and repair in `apps/web/components/git-sync/connections.tsx`, `apps/web/components/git-sync/profile-connections.tsx`, `apps/web/app/routes.ts`.
- [ ] T021 [US1] Expose project discovery and link management with ownership, health and refinement indicators in `apps/web/components/git-sync/repository-links.tsx`, `apps/web/app/routes.ts`.
- [ ] T022 [US1] Expose shared GitHub App and personal OAuth instance settings to instance admins in `apps/admin/components/authentication/git-sync-config.tsx`, `apps/admin/app/(all)/(dashboard)/authentication/github/form.tsx`.

## Phase 4 — US2 · See development and automate work item states (P1)

**Goal** — Project authenticated activity onto visible work items and apply configured transitions.

**Independent test** — Send branch, draft, ready, CI and merge events referencing two projects, including a fork closure and mixed-case references. Verify guest visibility, isolation, transition attribution and duplicate or late-event handling.

- [ ] T023 [P] [US2] Cover parsing, closure keywords, ordering, CI head association, cross-project policy, attribution and transition deduplication in `apps/api/plane/tests/unit/test_git_sync_processing.py`.
- [ ] T024 [P] [US2] Cover webhook admission, failure and duplicate responses, app settings permissions, and issue Development visibility including entitled guests in `apps/api/plane/tests/contract/test_git_sync_development.py`.
- [ ] T025 [US2] Persist durable admission and reclaimable scoped processing using [data-model.md](data-model.md) for `Receipt and processing scope.Provider delivery key`, `Receipt and processing scope.ingress scope`, `Receipt and processing scope.event type`, `Receipt and processing scope.repo`, `Receipt and processing scope.encrypted replay input`, `Receipt and processing scope.received time`, `Receipt and processing scope.workspace/project-link scope`, `Receipt and processing scope.outcome` in `apps/api/plane/db/models/integration/git_sync_receipt.py`.
- [ ] T026 [US2] Persist versioned repository activity and CI projections using [data-model.md](data-model.md) for `Development snapshot.Repository`, `Development snapshot.kind`, `Development snapshot.provider resource ID`, `Development snapshot.branch/head SHA`, `Development snapshot.title`, `Development snapshot.URLs`, `Development snapshot.author`, `Development snapshot.review/merge and CI state`, `Development snapshot.provider revision/event time` in `apps/api/plane/db/models/integration/git_sync_development.py`.
- [ ] T027 [US2] Persist active associations and retained issue history using [data-model.md](data-model.md) for `Work item reference.Workspace`, `Work item reference.issue`, `Work item reference.Development snapshot`, `Work item reference.source field`, `Work item reference.closure flag`, `Work item reference.timestamps`, `Work item reference.last eligible association` in `apps/api/plane/db/models/integration/git_sync_reference.py`.
- [ ] T028 [US2] Persist and validate workspace defaults and project state mappings using [data-model.md](data-model.md) for `Workflow policy.Workspace defaults`, `Workflow policy.per-project overrides for branch, open, ready, merge and close` in `apps/api/plane/db/models/integration/git_sync_workflow.py`.
- [ ] T029 [US2] Persist canonical event effects and durable local side effects using [data-model.md](data-model.md) for `Effect.Canonical provider event key`, `Effect.target issue/workspace`, `Effect.outcome`, `Effect.mutation and activity references`, `Effect.notification intent` in `apps/api/plane/db/models/integration/git_sync_effect.py`.
- [ ] T030 [US2] Persist one scoped automation identity per workspace using [data-model.md](data-model.md) for `Bot and migration ledger.Workspace bot identity` in `apps/api/plane/db/models/integration/git_sync_bot.py`.
- [ ] T031 [US2] Register event, history and automation models and generate the Django migration and lockfile update in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/`, `apps/api/migrations_lockfile.txt`.
- [ ] T032 [US2] Mount shared GitHub and connection-scoped GHES and GitLab ingress, authenticate the raw delivery, verify local provider/repository context, durably deduplicate, acknowledge within one second, and enqueue after commit in `apps/api/plane/app/views/git_sync/webhooks.py`, `apps/api/plane/app/urls/git_sync.py`.
- [ ] T033 [US2] Normalize both providers’ branch, push, review and CI events with authoritative refresh for ambiguous ordering in `apps/api/plane/utils/git_sync/github_events.py`, `apps/api/plane/utils/git_sync/gitlab_events.py`.
- [ ] T034 [US2] Process receipts with scoped renewable leases, queue recovery and skipped outcomes, and attach CI to the relevant head while preserving terminal review state in `apps/api/plane/bgtasks/git_sync_events.py`, `apps/api/plane/celery.py`, `apps/api/plane/utils/git_sync/snapshots.py`.
- [ ] T035 [US2] Resolve case-insensitive references and merge/default-branch closure within each eligible workspace, including never-linked projects and explicit unlink suppression, and record active and historical associations in `apps/api/plane/utils/git_sync/references.py`.
- [ ] T036 [US2] Resolve target project policies, credit matched account or trusted unambiguous email before the scoped bot, and serialize completed-state guards and effects through Plane’s state, activity, notification and cycle-reporting lifecycle in `apps/api/plane/utils/git_sync/transitions.py`.
- [ ] T037 [US2] Serve ordered Development history through existing issue visibility and expose workflow defaults and overrides to scoped admins in `apps/api/plane/app/views/git_sync/development.py`, `apps/api/plane/app/views/git_sync/settings.py`, `apps/api/plane/app/urls/git_sync.py`.
- [ ] T038 [US2] Mount workflow settings and the issue Development panel with provider links, drafts, CI, authors and latest 20 commits in `apps/web/components/git-sync/workflow-settings.tsx`, `apps/web/components/git-sync/development-panel.tsx`, `apps/web/services/git-sync.service.ts`, `apps/web/app/routes.ts`.

## Phase 5 — US3 · Read work item context in a code review (P2)

**Goal** — Maintain one comment per eligible review with current, shareable item details.

**Independent test** — Edit review references, change a referenced item’s state, and remove the last shareable reference. Verify the same comment updates, bursts coalesce and restricted details stay private.

- [ ] T039 [P] [US3] Cover audience checks, rendering, ownership reconciliation, coalescing, disabled summaries and withdrawal in `apps/api/plane/tests/unit/test_git_sync_summaries.py`.
- [ ] T040 [P] [US3] Cover the workspace summary toggle defaults and admin access through the settings contract in `apps/api/plane/tests/contract/test_git_sync_summary_settings.py`.
- [ ] T041 [US3] Persist one publisher record and recovery metadata per review using [data-model.md](data-model.md) for `Summary.Repository and review ID`, `Summary.selected workspace/link/connection`, `Summary.provider comment ID`, `Summary.ownership marker`, `Summary.last rendered hash`, `Summary.refresh deadline` in `apps/api/plane/db/models/integration/git_sync_summary.py`.
- [ ] T042 [US3] Register the summary model and generate its Django migration and lockfile update in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/`, `apps/api/migrations_lockfile.txt`.
- [ ] T043 [P] [US3] Implement provider comment create/update and ownership-marker reconciliation after uncertain responses in `apps/api/plane/utils/git_sync/provider_comments.py`.
- [ ] T044 [P] [US3] Resolve a single publishing context and recheck current audience entitlement on every write, including explicit public/fork approval and ambiguity handling. Render identifier, title, state, priority, assignees and link, with host-supported collapse above ten items in `apps/api/plane/utils/git_sync/summary_content.py`.
- [ ] T045 [US3] Schedule refresh from review reference edits, item state and sharing changes, and workspace toggle changes. Coalesce within five seconds, serialize publishing, withdraw stale details and log failures in `apps/api/plane/bgtasks/git_sync_summaries.py`, `apps/api/plane/utils/git_sync/references.py`, `apps/api/plane/app/views/git_sync/settings.py`.
- [ ] T046 [US3] Expose the default-enabled workspace summary setting in Git Sync settings in `apps/web/components/git-sync/summary-settings.tsx`, `apps/web/services/git-sync.service.ts`.

## Phase 6 — US4 · Start work from Plane (P2)

**Goal** — Let item editors create provider branches and draft reviews, and expose the specified public API.

**Independent test** — Select a repository, create a branch, push a change and open a draft. Retry both actions and verify default branch, identifier, collision handling and public API permissions.

- [ ] T047 [P] [US4] Cover branch naming, eligibility, collisions, concurrent idempotency and uncertain-result reconciliation in `apps/api/plane/tests/unit/test_git_sync_editor_actions.py`.
- [ ] T048 [P] [US4] Cover the branch and draft app contracts and both public v1 contracts, including editor access, token scope and tenant isolation in `apps/api/plane/tests/contract/test_git_sync_editor_api.py`.
- [ ] T049 [P] [US4] Implement provider branch and draft operations from the verified default branch using the selected link, with provider conflict and repair outcomes in `apps/api/plane/utils/git_sync/provider_actions.py`.
- [ ] T050 [US4] Validate editor permissions and selected link, derive branch and draft title, and reconcile typed idempotent intents before writes or retries in `apps/api/plane/utils/git_sync/editor_actions.py`, `apps/api/plane/app/views/git_sync/editor_actions.py`, `apps/api/plane/app/urls/git_sync.py`.
- [ ] T051 [P] [US4] Mount public v1 Development reads and repository-link list/create using shared scoped queries and token permissions in `apps/api/plane/api/views/git_sync.py`, `apps/api/plane/api/serializers/git_sync.py`, `apps/api/plane/api/urls/git_sync.py`, `apps/api/plane/api/urls/__init__.py`.
- [ ] T052 [US4] Add repository selection and one-submit branch and draft actions with pending, success, conflict and repair states in `apps/web/components/git-sync/editor-actions.tsx`, `apps/web/components/git-sync/development-panel.tsx`, `apps/web/services/git-sync.service.ts`.

## Phase 7 — US5 · Diagnose synchronization and preserve legacy history (P2)

**Goal** — Recover scoped failures and preserve legacy GitHub associations through rollout.

**Independent test** — Open settings twice for a legacy workspace and compare counts and associations. Fix a provider permission failure and replay from the scoped project log, then verify the outcome and retention rules.

- [ ] T053 [P] [US5] Cover transactional first-open import, provenance, preservation, replay scope and retention in `apps/api/plane/tests/unit/test_git_sync_operations.py`.
- [ ] T054 [P] [US5] Cover scoped log and replay contracts, authorized settings initialization, rollout gating and legacy write rejection in `apps/api/plane/tests/contract/test_git_sync_operations.py`.
- [ ] T055 [US5] Persist per-workspace migration status and unique legacy provenance using [data-model.md](data-model.md) for `Bot and migration ledger.migration version`, `Bot and migration ledger.status`, `Bot and migration ledger.legacy-to-new entity mappings` in `apps/api/plane/db/models/integration/git_sync_migration.py`.
- [ ] T056 [US5] Register migration provenance and generate the Django migration and lockfile update in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/`, `apps/api/migrations_lockfile.txt`.
- [ ] T057 [US5] Import legacy settings, links and issue/comment associations transactionally on first authorized workspace settings open, with per-workspace locking, unique mappings, repair flags and historical Development entries in `apps/api/plane/utils/git_sync/legacy_import.py`, `apps/api/plane/app/views/git_sync/settings.py`, `apps/api/plane/app/views/git_sync/development.py`.
- [ ] T058 [US5] Expose sanitized inbound and outbound diagnostics by workspace or persisted project-link scope and replay retained inputs under current authorization with original event identity and outcome tracking in `apps/api/plane/utils/git_sync/replay.py`, `apps/api/plane/app/views/git_sync/logs.py`, `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/bgtasks/git_sync_events.py`.
- [ ] T059 [US5] Schedule 30-day diagnostic and replay-input expiry while preserving deduplication identity, and 90-day cleanup only for unreferenced commits in fully unlinked repositories in `apps/api/plane/bgtasks/git_sync_retention.py`, `apps/api/plane/celery.py`.
- [ ] T060 [US5] Expose workspace and project diagnostic and replay views and make legacy GitHub settings read-only through 1.16, with storage retirement scheduled for 1.17 in `apps/web/components/git-sync/sync-log.tsx`, `apps/web/services/git-sync.service.ts`, `apps/web/components/integration/github/select-repository.tsx`, `apps/api/plane/app/urls/git_sync.py`.
- [ ] T061 [US5] Record aggregate connections, linked repositories, referenced-review percentage, weekly transitions, event-to-panel latency and successful summary edits per review from persisted outcomes in `apps/api/plane/utils/git_sync/metrics.py`, `apps/api/plane/bgtasks/git_sync_events.py`, `apps/api/plane/bgtasks/git_sync_summaries.py`.

## Phase 8 — Polish and cross-cutting validation

Finish translated UI and verify all increments against the quickstart.

- [ ] T062 Add and sync locale keys for Git Sync UI using the repository translation workflow in `packages/i18n/src/locales/en/settings.json`, `packages/i18n/src/locales/`.
- [ ] T063 Run backend unit and contract tests, migration graph checks, web checks and locale sync in `specs/001-add-git-sync/quickstart.md`, `apps/api/migrations_lockfile.txt`, `docker-compose-test.yml`, `package.json`.
- [ ] T064 Execute quickstart acceptance, including provider setup timing, ingress latency and rate limits, event-to-panel percentiles, reporting counts and before/after validation for the 214-workspace rollout inventory in `specs/001-add-git-sync/quickstart.md`.

## Dependencies and execution order

- Setup → Foundation → US1 → US2.
- US3 depends on US2 reference projections and review events.
- US4 editor actions depend on US1 links. Its public Development read depends on US2. Validate US4 after both prerequisites.
- US5 depends on US1 settings and US2 receipts and history. Integrate summary metrics after US3. Run final validation after all stories.
- Start each story with its test tasks. Generate schema changes before dependent services, then wire API routes and UI entry points. Serialize migration generation and edits to shared settings, route and locale files.

## Parallel examples

| Story | Independent work |
|---|---|
| US1 | T011 and T012 cover separate suites. T013 and T014 implement separate provider adapters. |
| US2 | T023 and T024 cover the worker and API boundaries in separate test files. |
| US3 | T043 and T044 implement provider comment operations and audience-aware rendering after summary schema work. |
| US4 | T047 and T048 cover editor behavior and route permissions. T051 can follow those tests alongside app editor implementation once US1 and US2 queries exist. |
| US5 | T053 and T054 cover lifecycle rules and permission contracts in separate suites. |

## Implementation strategy

1. Complete setup, foundation and US1 for the first demo. Validate provider connection setup and project links with the US1 acceptance check.
2. Add US2 to deliver end-to-end event processing, visibility and workflow automation.
3. Validate US3 and US4 as separate increments once their prerequisites are available.
4. Complete recovery, migration and reporting in US5, then run the full quickstart before rollout.
