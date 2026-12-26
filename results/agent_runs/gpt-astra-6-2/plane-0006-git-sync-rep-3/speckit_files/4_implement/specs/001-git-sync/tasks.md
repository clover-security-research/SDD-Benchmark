---
description: "Implementation tasks for Git Sync for GitHub and GitLab"
---

# Tasks: Git Sync for GitHub and GitLab

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/git-sync.md) and [validation guide](quickstart.md).

Paths are repository-relative. New Python and TypeScript files require the COPYRIGHT.txt header. Register each view, job and component at its normal entry point. Write the listed tests before implementing each story. Use the contract for route names, response shapes and error statuses.

## Phase 1: Setup

Prepare reusable fixtures and typed clients for the session and versioned APIs.

- [X] T001 [P] Build deterministic two-workspace provider, clock, membership and delivery fixtures in `apps/api/plane/tests/git_sync/conftest.py`, including fork PRs, private provider bases and shared installations. Expose the fixtures to unit and contract suites.
- [X] T002 [P] Define the contract payloads in `packages/types/src/git-sync.ts`, export them through the package entry point and add a typed session client in `apps/web/services/integrations/git-sync.service.ts`.

## Phase 2: Foundation

Install the additive schema before enabling tenants. The field citations below use the record and field names in the model table. All story work depends on this phase.

- [X] T003 Implement encrypted instance configuration and presence-only public access in `apps/api/plane/db/models/integration/git_config.py` following [data-model.md](data-model.md) fields `Instance applications.Provider`, `Instance applications.intended instance root`, `Instance applications.hosted app ID`, `Instance applications.private key`, `Instance applications.webhook secret`, `Instance applications.OAuth client credentials`.
- [X] T004 Implement workspace settings and bot identity with concurrent creation protection in `apps/api/plane/db/models/integration/git_config.py` following [data-model.md](data-model.md) fields `Workspace policy.workspace`, `Workspace policy.entitlement override`, `Workspace policy.summaries enabled`, `Workspace policy.state-group defaults`, `Workspace policy.migration status`, `Workspace policy.workspace bot relation`.
- [X] T005 Implement grant identity, lifecycle and soft removal in `apps/api/plane/db/models/integration/git_config.py` following [data-model.md](data-model.md) fields `Connection.Workspace`, `Connection.provider`, `Connection.canonical instance identity`, `Connection.entered base URL`, `Connection.account/organization`, `Connection.external account or installation ID`, `Connection.owner`, `Connection.creator`, `Connection.auth kind`, `Connection.encrypted credentials`, `Connection.CA`, `Connection.hook registration status`, `Connection.last sync`, `Connection.status`.
- [X] T006 Implement repository identity and rename-safe metadata in `apps/api/plane/db/models/integration/git_repository.py` following [data-model.md](data-model.md) fields `Repository.provider`, `Repository.instance identity`, `Repository.provider repository ID`, `Repository.full path`, `Repository.visibility`, `Repository.web URL`, `Repository.default branch`.
- [X] T007 Implement link identity, generation fencing and scoped hook registrations in `apps/api/plane/db/models/integration/git_repository.py` following [data-model.md](data-model.md) fields `Project repository link.project`, `Project repository link.repository`, `Project repository link.workspace`, `Project repository link.authorizing connection`, `Project repository link.creator`, `Project repository link.activation generation`, `Project repository link.active interval`, `Project repository link.explicit unlink time`.
- [X] T008 Implement project and link mapping constraints in `apps/api/plane/db/models/integration/git_repository.py` following [data-model.md](data-model.md) fields `State mapping.scope`, `State mapping.event`, `State mapping.State FK`.
- [X] T009 Implement workspace activity identity and independent revisions in `apps/api/plane/db/models/integration/git_activity.py` following [data-model.md](data-model.md) fields `Workspace activity.Workspace`, `Workspace activity.repository`, `Workspace activity.kind`, `Workspace activity.external key`, `Workspace activity.provider URL`, `Workspace activity.author identity`, `Workspace activity.source timestamp/revision`, `Workspace activity.title/message`, `Workspace activity.branch base/head`, `Workspace activity.default-branch context`, `Workspace activity.draft`, `Workspace activity.lifecycle`, `Workspace activity.CI`.
- [X] T010 Implement source membership, indexed item history and frozen snapshots in `apps/api/plane/db/models/integration/git_activity.py` following [data-model.md](data-model.md) fields `Item reference.item`, `Item reference.workspace activity`, `Item reference.matched sources`, `Item reference.closing intent`, `Item reference.current PR references`, `Item reference.item-facing snapshot`.
- [X] T011 Implement durable claims, effect uniqueness and ordering in `apps/api/plane/db/models/integration/git_delivery.py` following [data-model.md](data-model.md) fields `Delivery and effect.origin`, `Delivery and effect.provider delivery ID`, `Delivery and effect.verified received time`, `Delivery and effect.sanitized replay envelope`, `Delivery and effect.normalized event time`, `Delivery and effect.scoped repository`, `Delivery and effect.status`, `Delivery and effect.attempts`, `Delivery and effect.lease`, `Delivery and effect.error`, `Delivery and effect.workspace/project recipients`, `Delivery and effect.semantic effect key`, `Delivery and effect.transition watermark`, `Delivery and effect.last applied event time`.
- [X] T012 Implement serialized summary generations in `apps/api/plane/db/models/integration/git_summary.py` following [data-model.md](data-model.md) fields `Summary.workspace`, `Summary.repository`, `Summary.PR`, `Summary.writer link/connection`, `Summary.provider comment ID`, `Summary.opaque stable marker`, `Summary.desired generation`, `Summary.last published digest`, `Summary.next flush time`, `Summary.lease`.
- [X] T013 Implement scoped inbound and outbound diagnostics in `apps/api/plane/db/models/integration/git_delivery.py` following [data-model.md](data-model.md) fields `Diagnostic attempt.Direction`, `Diagnostic attempt.connection`, `Diagnostic attempt.delivery/effect`, `Diagnostic attempt.project visibility`, `Diagnostic attempt.time`, `Diagnostic attempt.result/error`, `Diagnostic attempt.method`, `Diagnostic attempt.URL`, `Diagnostic attempt.headers`, `Diagnostic attempt.status`, `Diagnostic attempt.latency`, `Diagnostic attempt.response excerpt`.
- [X] T014 Implement typed legacy crosswalk and archive provenance in `apps/api/plane/db/models/integration/git_migration.py` following [data-model.md](data-model.md) fields `Migration inventory.workspace`, `Migration inventory.source table`, `Migration inventory.source PK`, `Migration inventory.destination identity`, `Migration inventory.reconciliation status`, `Migration inventory.reason`, `Migration inventory.Plane issue`, `Migration inventory.both legacy provider IDs`, `Migration inventory.URL`, `Migration inventory.repository sync identity`.
- [X] T015 Register models in `apps/api/plane/db/models/integration/__init__.py` and the db model exports. From apps/api run `uv run python manage.py makemigrations db -n git_sync`, review the generated additive migration and commit its generated `apps/api/migrations_lockfile.txt`.
- [X] T016 [P] Implement shared feature gating and active membership, workspace admin, project admin, grant owner and item viewer/editor checks in `apps/api/plane/git_sync/access.py`. Apply rollout dates, workspace allowlist and self-managed release policy at session, key API, ingress and worker boundaries.
- [X] T017 [P] Implement shared provider transport in `apps/api/plane/git_sync/transport.py` using plan timeout, retry, TLS, redirect/base and distributed rate-limit rules. Reconcile ambiguous writes before retry. Record sanitized attempts and ID-only breadcrumbs, removing nested sensitive fields and known secret values before truncation.

## Phase 3: User Story 1 — Connect a code host (Priority: P1)

**Independent checkpoint** — Time setup on each host against the ten-minute target. Test private GitLab with a CA and inspect both probe results. A lead can browse a contractor grant and only its owner can manage it.

- [X] T018 [P] [US1] Cover hosted and private provider auth, independent probes, hook fallback, grant repair, pagination, redirect boundaries and shared throttling in `apps/api/plane/tests/unit/test_git_sync_connections.py`.
- [X] T019 [P] [US1] Exercise application, settings, connection CRUD/test, probe, setup-secret, OAuth and picker contracts for each role in `apps/api/plane/tests/contract/test_git_sync_connections.py`. Assert saved secrets never appear.
- [X] T020 [P] [US1] Test probe status, pagination and role-specific controls in `apps/web/components/git-sync/connections.test.tsx`.
- [X] T021 [US1] Implement hosted App and GHES installation auth, refresh, probes, installation coverage and repository search in `apps/api/plane/git_sync/github.py`.
- [X] T022 [US1] Implement hosted/private GitLab token and OAuth access, probes, group/project hook fallback and repository search in `apps/api/plane/git_sync/gitlab.py`.
- [X] T023 [US1] Implement connection lifecycle, encrypted rotation, one-time setup secret, owner-bound OAuth state/callback, bot creation, and grant-scoped search capped at 5,000 in `apps/api/plane/git_sync/connections.py`. Distinguish authorization expiry and transient failure.
- [X] T024 [US1] Expose the US1 session routes and workspace metadata from the contract in `apps/api/plane/app/views/git_sync_connections.py` and instance-admin application configuration in `apps/api/plane/license/views/git_sync.py`. Mount callbacks and routes via `apps/api/plane/urls.py` and exclude secrets from generic configuration reads.
- [X] T025 [US1] Wire instance application settings into `apps/admin/app/routes.ts` and workspace connections, profile authorization and an authorized project repository browser into `apps/web/app/routes.ts`. Show picker attribution, separate timed/redacted probes, installation coverage and automatic/manual hook instructions.

## Phase 4: User Story 2 — Find development work across projects (Priority: P1)

**Independent checkpoint** — Link WEB, ingest a branch, mixed-case cross-project PR and 21 commits. Eligible guests see one PR with matching CI and 20 newest commits. Other workspace items remain untouched and unlink freezes only the affected project.

- [X] T026 [P] [US2] Test verified hook receipt, retention failures, duplicate IDs, link CRUD conflicts and session/key read and write parity with restricted guests in `apps/api/plane/tests/contract/test_git_sync_development.py`.
- [X] T027 [P] [US2] Test boundaries, changed sources, fork targets, CI revisions, truncated pushes, crash recovery and unlink/relink fencing in `apps/api/plane/tests/unit/test_git_sync_ingestion.py`.
- [X] T028 [P] [US2] Test draft filtering, permission changes and scoped cache invalidation in `apps/web/components/git-sync/development.test.tsx`.
- [X] T029 [US2] Implement project links in `apps/api/plane/git_sync/links.py`: verify grant and membership, snapshot defaults by group/sequence/UUID, maintain bot membership, register/clean shared hooks, freeze history on unlink and fence queued work on relink.
- [X] T030 [US2] Authenticate hosted and connection hooks before persistence in `apps/api/plane/app/views/git_sync_hooks.py`, route by verified origin and enqueue after commit. Register both contract paths in `apps/api/plane/urls.py`.
- [X] T031 [US2] Implement leased processing and periodic recovery in `apps/api/plane/bgtasks/git_sync_delivery.py` and schedule in `apps/api/plane/celery.py`. Recheck recipient eligibility, grants and generations at effect time, recover pending effects and acknowledge durable receipts within one second.
- [X] T032 [US2] Normalize GitHub and GitLab events, retrieve truncated commit ranges, reconcile ambiguous revisions and associate CI by head in `apps/api/plane/git_sync/events.py`. Resolve exact workspace identifiers and per-source closing intent, atomically refresh PR references and deduplicate item activity in `apps/api/plane/git_sync/references.py`.
- [X] T033 [US2] Implement ordered item projections, draft filter, historical snapshots and legacy associations in `apps/api/plane/git_sync/development.py`. Mount session link CRUD and panel reads in `apps/api/plane/app/views/git_sync_development.py`, and publish scoped API-key link list/create and item reads with DRF schema in `apps/api/plane/api/views/git_sync.py`.
- [X] T034 [US2] Expose link management and mount the Development panel from item details in `apps/web/components/git-sync/development.tsx` with role-aware provider links, CI, commit limit and draft toggle. Refresh visible panels within latency targets via `apps/web/store/issue/issue-details/git-sync.ts`.

## Phase 5: User Story 3 — Move work forward on Git events (Priority: P1)

**Independent checkpoint** — Open, mark ready and merge a fork PR containing “Closes SDK-88”. Verify actor, state, activity, notification and cycle reporting. Replay the merge and an older open without new effects.

- [X] T035 [P] [US3] Test all five mappings, closing variants, branch qualification, attribution precedence, stale ordering, Completed guard and replay after partial processing in `apps/api/plane/tests/unit/test_git_sync_transitions.py`.
- [X] T036 [P] [US3] Test workspace defaults and project/link mapping APIs, including null and foreign-project targets, in `apps/api/plane/tests/contract/test_git_sync_mappings.py`.
- [X] T037 [US3] Implement defaults, link overrides and discovered-project mapping resolution plus settings and mapping route integration in `apps/api/plane/git_sync/mappings.py` and `apps/api/plane/app/views/git_sync_mappings.py`.
- [X] T038 [US3] Resolve event-specific actors by instance/account then unique active member email or bot in `apps/api/plane/git_sync/actors.py`. Apply lifecycle and closing intent once under item lock with cross-source ordering in `apps/api/plane/git_sync/transitions.py`.
- [X] T039 [US3] Integrate transitions into `apps/api/plane/bgtasks/git_sync_delivery.py` and activity/notification consumers. Commit state, source URL, actor, effect identity and per-recipient intents atomically and feed cycle reporting from that same activity.
- [X] T040 [US3] Wire workspace default and project/link state selectors into settings using `apps/web/components/git-sync/state-mappings.tsx`. Show resolved choices, disabled events and only eligible target states.

## Phase 6: User Story 6 — Migrate and diagnose a connection (Priority: P1)

**Independent checkpoint** — Open legacy settings concurrently, interrupt migration, then revisit. Verify every source PK and no duplicate links. Replay an interrupted delivery as workspace admin and check scoped project logs.

- [X] T041 [P] [US6] Cover legacy source inventories, restart, archive and reconciliation in `apps/api/plane/tests/unit/test_git_sync_migration.py` using shared repositories, dependent comments and dangling rows.
- [X] T042 [P] [US6] Test scoped log list/detail, replay permissions, redaction, expiry and same-identity recovery in `apps/api/plane/tests/contract/test_git_sync_diagnostics.py`.
- [X] T043 [US6] Implement serialized first-authorized-visit migration in `apps/api/plane/git_sync/migration.py` and invoke from workspace settings. Copy credentials encrypted, preserve historical IDs, URLs and link authority, reconcile each source PK before switching reads/writes and keep issue import operational.
- [X] T044 [US6] Implement workspace and project diagnostic routes and same-delivery replay in `apps/api/plane/app/views/git_sync_diagnostics.py`. Filter shared payloads to project-safe projections. Schedule diagnostic/replay expiry at 30 days and eligible unreferenced commit cleanup after 90 days in `apps/api/plane/bgtasks/git_sync_cleanup.py`.
- [X] T045 [US6] Wire scoped log views, replay and migration progress into settings using `apps/web/components/git-sync/diagnostics.tsx`. Keep the legacy integration page read-only with a migration banner through retirement.
- [X] T046 [US6] Add resumable fleet reconciliation and archive/restore verification in `apps/api/plane/db/management/commands/reconcile_git_sync.py`, including workspaces with no settings visits. Report per-source discrepancies and block retirement on unexplained rows.

## Phase 7: User Story 4 — Read item context during review (Priority: P2)

**Independent checkpoint** — Reference eleven items, edit references, change state, remove all references and restore one. Verify expandable rows and stable comment identity. Disable comments and confirm writes stop.

- [X] T047 [P] [US4] Test generation coalescing, per-workspace writer selection, uncertain creates, disabled settings and replays in `apps/api/plane/tests/unit/test_git_sync_summary.py`.
- [X] T048 [P] [US4] Test both providers’ create/find/edit exchanges and escaped expandable output in `apps/api/plane/tests/contract/test_git_sync_summary.py`.
- [X] T049 [US4] Implement rendering and generation scheduling on PR reference and item state changes in `apps/api/plane/git_sync/summary.py`. Include every contracted field and the empty state, retain the oldest eligible writer and flush within five seconds of first dirty event.
- [X] T050 [US4] Add leased provider publication and recovery in `apps/api/plane/bgtasks/git_sync_summary.py`. Confirm generation/digest, recover by stable marker after uncertain creates, surface uneditable comment errors and cancel disabled writes while retaining identity.
- [X] T051 [US4] Expose the workspace admin comment switch in `apps/web/components/git-sync/summary-settings.tsx` and persist through the workspace settings route.

## Phase 8: User Story 5 — Start code changes from an item (Priority: P2)

**Independent checkpoint** — With no personal grant an editor creates web-123-fix-login-redirect at the default head and opens a draft after pushing a change. A viewer is denied and an empty diff shows an error.

- [X] T052 [P] [US5] Test request identity, branch normalization, default head, ambiguous writes and collisions in `apps/api/plane/tests/unit/test_git_sync_actions.py`.
- [X] T053 [P] [US5] Test branch and draft endpoints against both provider adapters for item role, selected link, missing branch, expired credentials and empty diff in `apps/api/plane/tests/contract/test_git_sync_actions.py`.
- [X] T054 [P] [US5] Test selection, one-invocation actions, confirmed results and error feedback in `apps/web/components/git-sync/actions.test.tsx`.
- [X] T055 [US5] Implement branch and draft creation with remote reconciliation in `apps/api/plane/git_sync/actions.py`. Verify current editor access and link grant, create from default head or target the default branch and return confirmed provider identity/URL via `apps/api/plane/app/views/git_sync_actions.py`.
- [X] T056 [US5] Mount repository selection and the two editor actions on the item panel in `apps/web/components/git-sync/actions.tsx`. Disable repeated pending submissions and show provider outcomes.

## Phase 9: Polish and cross-cutting concerns

Validate the integrated feature and keep release-specific operations behind their rollout gates.

- [X] T057 [P] Instrument the six FR-021 measures with distinct counts and safe labels in `apps/api/plane/git_sync/metrics.py`. Connect actual visible renders in `apps/web/components/git-sync/development.tsx` to provider and receipt timestamps and verify median/p95 separately.
- [X] T058 [P] Localize all new UI strings from `packages/i18n/src/locales/en/integration.json` across every supported locale per repository translation guidance. Verify locale parity.
- [ ] T059 Run the scenarios and commands in `specs/001-git-sync/quickstart.md`, including timed setup, outage/replay, permission isolation, secret omission, metrics, beta/GA and self-managed gates. Verify pausing and resuming pending work, and run client tests and pnpm checks.
- [ ] T060 At the 1.17 retirement gate only, run `apps/api/plane/db/management/commands/reconcile_git_sync.py` across all 214 workspaces and verify archive restore and zero unexplained source rows. Then retire legacy integration tables with a generated Django migration and generated `apps/api/migrations_lockfile.txt`, preserving issue import and archived associations.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2. US3, US6, US4 and US5 can then use fixture links and normalized events independently. US4 can test state refresh with a manual item transition. Deliver P1 US3 and US6 before the P2 stories. Integrate changes to shared route registries and worker dispatch sequentially. All stories feed Phase 9.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | Provider unit fixtures, route contracts and picker UI tests |
| US2 | Delivery/link contracts, parser and fencing tests, panel tests |
| US3 | Transition unit tests and mapping endpoint contracts |
| US6 | Migration restart tests and log/replay contracts |
| US4 | Summary scheduling tests and provider comment contracts |
| US5 | Action unit tests, endpoint contracts and editor UI tests |

## Implementation strategy

Validate US1 after setup and foundation as the connection MVP. Add shared repository discovery and the read-only panel with US2. Validate automation and migration/recovery independently before enabling existing tenants. Add summaries and editor writes incrementally. Use the quickstart and fleet reconciliation gates before expanding rollout or removing legacy storage.

## Implementation validation

Local validation passed 58 Git Sync backend tests, six frontend tests, the production build, repository checks and locale parity. The expanded interrupted-migration and archive restoration fixture also passed its targeted rerun.

The additive Django migration was applied from an empty database. A subsequent migration drift check reported no changes. The programmatic Git Sync endpoints appear in the generated OpenAPI schema.

T059 remains open for timed setup and end-to-end delivery on externally reachable GitHub, GHES, GitLab.com and private GitLab installations, including the internal CA and representative browser latency measurements. The local suite uses provider fixtures and an isolated PostgreSQL and Redis stack.

T060 remains open until the 1.17 retirement gate and reconciliation of all 214 source workspaces. The reconciliation command and archive restoration checks are available for that gate. The additive migration preserves the legacy tables.
