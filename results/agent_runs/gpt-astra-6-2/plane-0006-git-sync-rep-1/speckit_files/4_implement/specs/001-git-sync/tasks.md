---
description: "Implementation tasks for Git Sync for GitHub and GitLab"
---

# Tasks: Git Sync for GitHub and GitLab

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/git-sync.md) and [quickstart](quickstart.md). Paths are repository-relative. New Python and TypeScript files require the repository copyright header. Write each story’s regression tests first and verify they fail on the missing behavior.

## Phase 1 — Setup

Prepare shared test inputs and wire types for both providers.

- [X] T001 [P] Provide reusable synthetic two-workspace, role, same-key project, provider-installation and legacy fixtures in `apps/api/plane/tests/git_sync_fixtures.py` per the quickstart.
- [X] T002 [P] Define typed connection, link, mapping, development, action and log responses from the HTTP contract in `packages/types/src/git-sync.ts` and export from the package entry point.

## Phase 2 — Foundation

Complete these shared controls before exposing any story surface.

- [X] T003 Implement effective GIT_SYNC in `apps/api/plane/git_sync/capability.py` and expose through existing workspace capability serialization. Support the Cloud allow-list from March 15 2027 and self-managed 1.16 default. Provide a common guard for ingress, workers, writes, publication and UI. Disable effects while retaining history.
- [ ] T004 Implement connection-bound transport in `apps/api/plane/git_sync/transport.py` using tenant-isolated private egress and existing URL-security primitives. Pin and validate each redirect/page destination, origin and prefix, protect platform services, retain per-connection CA verification and apply FR-025 timeouts, shared Redis budget and bounded jittered retries.
- [ ] T005 Implement structured credential scrubbing, escaped bounded previews, payload-free breadcrumbs and connection-tagged failures in `apps/api/plane/git_sync/diagnostics.py` for every adapter call and inbound record.

## Phase 3 — US1 Connect a code host and link repositories (P1, MVP)

**Independent test.** Configure each supported host in under ten minutes. On private GitLab use its internal CA and expired token to distinguish test results. Link a personal repository as project lead, share it across projects, then unlink one and verify its generation closes.

- [ ] T006 [P] [US1] Cover token rotation, OAuth state expiry/reuse, CA, redirects, pagination, per-connection throttling and independent failed/successful probes in `apps/api/plane/tests/unit/test_git_sync_connections.py`.
- [ ] T007 [P] [US1] Exercise instance, workspace, personal-owner, guest and project rights including browser/v1 link identity and conflicts in `apps/api/plane/tests/contract/test_git_sync_connections.py` against the response, status and authority matrix in [the HTTP contracts](contracts/git-sync.md).
- [ ] T008 [US1] Persist instance-admin provider registration in `apps/api/plane/db/models/integration/connection.py`. Implement `Instance provider configuration.Hosted app identifier`, `Instance provider configuration.private key`, `Instance provider configuration.installation webhook secret`, `Instance provider configuration.OAuth client registrations by canonical provider instance` as defined in [data-model.md](data-model.md).
- [ ] T009 [US1] Persist workspace settings and implement concurrency-safe bot creation and project membership in `apps/api/plane/db/models/integration/connection.py`. Implement `Workspace settings / bot.workspace`, `Workspace settings / bot.summary publication`, `Workspace settings / bot.default event mappings`, `Workspace settings / bot.bot User FK`, `Workspace settings / bot.migration checkpoint`, `Workspace settings / bot.ProjectMember admin role` as defined in [data-model.md](data-model.md).
- [ ] T010 [US1] Persist scoped credentials and provenance, retire grants and disable their subscriptions atomically in `apps/api/plane/db/models/integration/connection.py`. Implement `Connection.Workspace`, `Connection.provider`, `Connection.canonical base URL`, `Connection.scope`, `Connection.owner`, `Connection.connected-by`, `Connection.provider account/organization ID and label`, `Connection.installation or group ID`, `Connection.encrypted credential material`, `Connection.webhook secret`, `Connection.CA bundle`, `Connection.status`, `Connection.last successful sync` as defined in [data-model.md](data-model.md).
- [ ] T011 [US1] Implement repository and link identities, transactional link conflict handling, unlink and relink generations in `apps/api/plane/db/models/integration/repository.py`. Implement `Repository / project link.provider`, `Repository / project link.canonical instance`, `Repository / project link.external repository ID`, `Repository / project link.Path`, `Repository / project link.web URL`, `Repository / project link.visibility`, `Repository / project link.default branch`, `Repository / project link.project/repository link`, `Repository / project link.selected connection`, `Repository / project link.activation generation`, `Repository / project link.effective dates`, `Repository / project link.tombstone` as defined in [data-model.md](data-model.md).
- [ ] T012 [US1] Export new models via `apps/api/plane/db/models/__init__.py` and run pinned uv makemigrations db -n git_sync_connections from apps/api. Review the generated migration and `apps/api/migrations_lockfile.txt` together.
- [ ] T013 [P] [US1] Implement GitHub App installation token mint/refresh, hosted and GHES probes, repository search and hook setup in `apps/api/plane/git_sync/providers/github.py`.
- [ ] T014 [P] [US1] Implement GitLab token probes, paged search and automatic group hook registration with manual fallback in `apps/api/plane/git_sync/providers/gitlab.py`.
- [ ] T015 [US1] Implement credential encryption with empty-result rejection, one-time webhook setup secret, write-only replacement, expiring single-use workspace/member/instance OAuth state and refresh/reconnect/revoke in `apps/api/plane/git_sync/connections.py`. Verify delivery identity and subscription coverage before activating personal links.
- [ ] T016 [US1] Wire instance provider registration and browser connection CRUD/test, personal callbacks, picker and link routes in `apps/api/plane/urls.py` and `apps/api/plane/app/views/git_sync_connections.py`. Enforce scoped roles, idempotent creates, sanitized status and 5,000-result traversal. Share link services with v1 GET/POST in `apps/api/plane/api/urls/project.py` and document serializers in the generated schema.
- [ ] T017 [US1] Add typed session client methods and Vitest coverage for connection operations, cursor search, provider errors and link conflicts in `packages/services/src/workspace/git-sync.service.ts` and `packages/services/src/workspace/git-sync.service.test.ts`.
- [ ] T018 [US1] Register instance app forms in `apps/admin/app/routes.ts` and workspace, Profile → Connections and project picker surfaces in `apps/web/app/routes.ts`. Use the typed client and Propel controls, display contract metadata, independent probe results and manual setup details. Allow member metadata access and owner controls, hide guest settings.

## Phase 4 — US2 See development work on an item (P1)

**Independent test.** Deliver a fork request naming WEB-123 and API-41, CI and 21 commits. Inspect both items, then repeat as a guest and with a scoped API key. Verify draft filtering, newest 20, tenant isolation and frozen history after unlink.

- [ ] T019 [P] [US2] Cover raw webhook authentication, retries, overlapping generations, worker recovery, whole-token parsing, stale CI and frozen history in `apps/api/plane/tests/unit/test_git_sync_projection.py`.
- [ ] T020 [P] [US2] Exercise session and v1 item reads, draft filtering, guest visibility and cross-workspace denial in `apps/api/plane/tests/contract/test_git_sync_development.py` against the response, status and authority matrix in [the HTTP contracts](contracts/git-sync.md).
- [ ] T021 [US2] Persist inbox and receipt identities with recoverable worker leases in `apps/api/plane/db/models/integration/delivery.py`. Implement `Delivery / link receipt.authenticated source`, `Delivery / link receipt.stable provider delivery ID`, `Delivery / link receipt.verified target repository`, `Delivery / link receipt.encrypted replay envelope`, `Delivery / link receipt.timestamps`, `Delivery / link receipt.normalized event`, `Delivery / link receipt.status`, `Delivery / link receipt.retry count`, `Delivery / link receipt.delivery/link/generation receipt`, `Delivery / link receipt.workspace fan-out checkpoint` as defined in [data-model.md](data-model.md).
- [ ] T022 [US2] Persist live projections and historical snapshots in `apps/api/plane/db/models/integration/development.py`. Implement `Development artifact.workspace`, `Development artifact.repository`, `Development artifact.ref`, `Development artifact.target repo`, `Development artifact.provider request number`, `Development artifact.SHA`, `Development artifact.branch head`, `Development artifact.request title`, `Development artifact.source branch/repo`, `Development artifact.author`, `Development artifact.draft/lifecycle`, `Development artifact.CI`, `Development artifact.commit subject/author/time`, `Development artifact.safe web URLs`, `Development artifact.provider revision`, `Development artifact.observed time`, `Development artifact.historical per-project snapshots` as defined in [data-model.md](data-model.md).
- [ ] T023 [US2] Persist indexed reference occurrences and retention state in `apps/api/plane/db/models/integration/development.py`. Implement `Item reference.workspace/item/artifact`, `Item reference.source occurrences`, `Item reference.field`, `Item reference.closing flag`, `Item reference.link provenance`, `Item reference.active or frozen`, `Item reference.commit time`, `Item reference.SHA` as defined in [data-model.md](data-model.md).
- [ ] T024 [US2] Export new models via `apps/api/plane/db/models/__init__.py` and run pinned uv makemigrations db -n git_sync_development from apps/api. Review the generated migration and `apps/api/migrations_lockfile.txt` together.
- [ ] T025 [US2] Mount shared GitHub and opaque GHES/GitLab POST handlers in `apps/api/plane/urls.py` via `apps/api/plane/git_sync/ingress.py`. Verify raw signature or constant-time token and bind installation/group and target repo before inserting eligible receipts atomically. Follow contract 401/202/503 behavior, ACK within one second and dispatch on commit.
- [ ] T026 [US2] Normalize both providers’ branch, push, request lifecycle/edit and status/pipeline payloads in `apps/api/plane/git_sync/events.py`. In `apps/api/plane/bgtasks/git_sync_projection.py` schedule pending/expired lease recovery and process original active generations exactly once. Resolve workspace references across projects, diff edits, respect tombstones and freeze snapshots. Bind fork/CI to target and current head. Schedule conditional 90-day commit cleanup.
- [ ] T027 [US2] Implement scoped panel query and serializers in `apps/api/plane/git_sync/development.py` and mount browser and v1 reads in `apps/api/plane/app/urls/project.py` and `apps/api/plane/api/urls/project.py` with contract pagination, safe links, draft toggle and v1 schema examples.
- [ ] T028 [US2] Connect typed development reads and item-scoped MobX state in `apps/web/store/issue/issue-details/development.ts` to `apps/web/components/git-sync/development-panel.tsx` in full and peek views. Render linked branches, request details and CI, Show drafts and ordered commits.

## Phase 5 — US3 Credit the work and advance the item (P1)

**Independent test.** Open as an unmatched contributor and merge as a matched maintainer. Replay and deliver a stale open. Verify one credited effect per move and correct source, notification and analytics. Compare closing commits on feature and default branches.

- [ ] T029 [P] [US3] Cover all five mappings, six closing keywords, deleted states, completed protection, ambiguous identity, concurrent replay and genuine repeated lifecycle events in `apps/api/plane/tests/unit/test_git_sync_automation.py`.
- [ ] T030 [P] [US3] Exercise workspace defaults and project mapping endpoints with admin scope, explicit null and foreign-state rejection in `apps/api/plane/tests/contract/test_git_sync_automation.py` against the response, status and authority matrix in [the HTTP contracts](contracts/git-sync.md).
- [ ] T031 [US3] Implement project policy with defaults resolution and invalid-target reporting in `apps/api/plane/db/models/integration/automation.py`. Implement `Project automation.project`, `Project automation.event kind`, `Project automation.target State FK`, `Project automation.override/disabled flag` as defined in [data-model.md](data-model.md).
- [ ] T032 [US3] Implement effect identity and transactional outbox in `apps/api/plane/db/models/integration/automation.py`. Implement `Effect / outbox.workspace/item/provider occurrence/action`, `Effect / outbox.provider change identity or reconciled lifecycle revision`, `Effect / outbox.actor`, `Effect / outbox.source URL`, `Effect / outbox.origin`, `Effect / outbox.activity ID`, `Effect / outbox.pending downstream effects` as defined in [data-model.md](data-model.md).
- [ ] T033 [US3] Export new models via `apps/api/plane/db/models/__init__.py` and run pinned uv makemigrations db -n git_sync_automation from apps/api. Review the generated migration and `apps/api/migrations_lockfile.txt` together.
- [ ] T034 [US3] Implement actor resolution and project-local policy evaluation in `apps/api/plane/git_sync/automation.py`. Use immutable personal identity, unique event-specific member email then bot. Check execution authority separately, collapse keyword/merge effects, reject stale or backward moves under item lock and commit effect with state.
- [ ] T035 [US3] Consume normalized occurrences and drain outbox via `apps/api/plane/bgtasks/git_sync_automation.py` into existing activity, notification and cycle analytics paths with shared effect identity, Git Sync origin and source URL. Recover interrupted consumers.
- [ ] T036 [US3] Wire defaults and automation GET/PATCH in `apps/api/plane/app/views/git_sync_automation.py` and project/workspace settings controls in `apps/web/components/git-sync/automation-settings.tsx`. Initialize mappings on link creation and preserve explicit overrides.

## Phase 6 — US6 Diagnose sync and preserve legacy history (P1)

**Independent test.** Open settings concurrently against seeded legacy records, interrupt and resume import, compare IDs and counts, then replay a corrected failed delivery. Compare workspace and project log visibility and expire evidence at day 31.

- [ ] T037 [P] [US6] Cover legacy resume, comment lineage, missing associations, repeated imports, redaction and retention in `apps/api/plane/tests/unit/test_git_sync_migration.py`.
- [ ] T038 [P] [US6] Exercise delivery list/detail/replay, scoped project log, filters, cursor and replay expiry in `apps/api/plane/tests/contract/test_git_sync_diagnostics.py` against the response, status and authority matrix in [the HTTP contracts](contracts/git-sync.md).
- [ ] T039 [US6] Implement indexed diagnostic history and scoped attribution in `apps/api/plane/db/models/integration/diagnostic.py`. Implement `Sync log / link attribution.Direction`, `Sync log / link attribution.workspace`, `Sync log / link attribution.connection`, `Sync log / link attribution.link receipt IDs`, `Sync log / link attribution.repository`, `Sync log / link attribution.delivery ID`, `Sync log / link attribution.event`, `Sync log / link attribution.result/error`, `Sync log / link attribution.sanitized inbound payload`, `Sync log / link attribution.outbound HTTP metadata`, `Sync log / link attribution.bounded preview`, `Sync log / link attribution.workspace/time`, `Sync log / link attribution.link/time` as defined in [data-model.md](data-model.md).
- [ ] T040 [US6] Persist import checkpoints and source lineage in `apps/api/plane/db/models/integration/diagnostic.py`. Implement `Legacy mapping.source table/PK`, `Legacy mapping.workspace`, `Legacy mapping.connection`, `Legacy mapping.repository/link`, `Legacy mapping.historical issue association`, `Legacy mapping.provider issue IDs`, `Legacy mapping.URL`, `Legacy mapping.issue FK`, `Legacy mapping.legacy comment lineage` as defined in [data-model.md](data-model.md).
- [ ] T041 [US6] Export new models via `apps/api/plane/db/models/__init__.py` and run pinned uv makemigrations db -n git_sync_diagnostics from apps/api. Review the generated migration and `apps/api/migrations_lockfile.txt` together.
- [ ] T042 [US6] Trigger workspace-locked resumable import on authorized settings entry in `apps/api/plane/bgtasks/git_sync_import.py`. Traverse WorkspaceIntegration, GithubRepositorySync, GithubRepository and GithubIssueSync, preserve GithubCommentSync provenance, report unmappable rows and reconcile per-workspace counts before completion.
- [ ] T043 [US6] Capture contract inbound/outbound fields through ingress and transport in `apps/api/plane/git_sync/diagnostics.py`. Wire scoped log and admin replay routes in `apps/api/plane/app/views/git_sync_deliveries.py`, schedule 30-day log/envelope purge and reuse original eligible receipts and effect IDs.
- [ ] T044 [US6] Render migration status, filters, sanitized log detail and replay outcome in `apps/web/components/git-sync/sync-log.tsx` for permitted surfaces. Make legacy settings and mutations read-only with banner through 1.16 and gate retirement in 1.17 on reconciliation.

## Phase 7 — US4 Review work-item context in the code host (P2)

**Independent test.** Edit request references and change an item state in Plane. Inspect one coalesced comment. Test eleven items, zero references, disabled publication and separate workspaces on one request.

- [ ] T045 [P] [US4] Cover dirty-version races, coalescing, binding failover and reconciliation after an ambiguous create in `apps/api/plane/tests/unit/test_git_sync_summary.py`.
- [ ] T046 [P] [US4] Exercise workspace summary toggle authorization and provider comment lookup/create/edit for GitHub and GitLab in `apps/api/plane/tests/contract/test_git_sync_summaries.py` against the response, status and authority matrix in [the HTTP contracts](contracts/git-sync.md).
- [ ] T047 [US4] Persist publication state and reverse lookup in `apps/api/plane/db/models/integration/summary.py`. Implement `Summary.workspace/repository/request`, `Summary.selected active writing link`, `Summary.remote comment ID`, `Summary.stable opaque marker`, `Summary.content hash`, `Summary.dirty version`, `Summary.due time`, `Summary.last published version`, `Summary.referenced issue IDs` as defined in [data-model.md](data-model.md).
- [ ] T048 [US4] Export new models via `apps/api/plane/db/models/__init__.py` and run pinned uv makemigrations db -n git_sync_summary from apps/api. Review the generated migration and `apps/api/migrations_lockfile.txt` together.
- [ ] T049 [US4] Dirty summaries on request edits and referenced item state commits across Plane entry points in `apps/api/plane/git_sync/summary.py`. Render distinct authorized workspace items with identifier, title, state, priority, assignees and link, escape Markdown, collapse above ten and clear obsolete details at zero.
- [ ] T050 [US4] Implement serialized five-second coalescing and provider comment lookup/create/edit in `apps/api/plane/bgtasks/git_sync_publish.py` and both provider adapters. Choose oldest eligible link with ID tie-break, retain binding, reconcile by marker after uncertain writes or failover, recheck capability, toggle and authorization at send.
- [ ] T051 [US4] Bind workspace settings GET/PATCH and default-on audience control to `apps/web/components/git-sync/summary-settings.tsx` and disclose publication to the repository audience.

## Phase 8 — US5 Start a change from Plane (P2)

**Independent test.** An editor without personal auth creates web-123-fix-login-redirect and opens a draft targeting the default branch. Check one-click behavior, branch collision, revoked credentials and guest denial.

- [ ] T052 [P] [US5] Cover slug naming, default head, branch collisions and uncertain branch/draft writes for both providers in `apps/api/plane/tests/unit/test_git_sync_creation.py`.
- [ ] T053 [P] [US5] Exercise branch and draft POST, sole/selected active link, item edit permissions, provider errors and confirmed artifact response in `apps/api/plane/tests/contract/test_git_sync_creation.py` against the response, status and authority matrix in [the HTTP contracts](contracts/git-sync.md).
- [ ] T054 [US5] Implement verified branch and draft operations in `apps/api/plane/git_sync/creation.py` and both provider adapters. Resolve default head, preserve existing refs, use item branch and identifier in draft title, reconcile unknown outcomes and return confirmed URLs.
- [ ] T055 [US5] Wire browser POST routes via `apps/api/plane/app/urls/project.py` using item edit policy and selected project link credentials. Add typed client and one-click or multi-link picker actions to `apps/web/components/git-sync/development-panel.tsx`, displaying provider confirmation or sanitized refusal.

## Phase 9 — Polish and cross-cutting validation

Validate release readiness across all six stories.

- [ ] T056 Instrument scoped adoption, distinct request reference share, weekly committed transitions, successful summary edits and event-to-panel median/p95 in `apps/api/plane/analytics/git_sync.py`. Count invalid timestamps separately, record ACK and queue lag, verify denominators with known fixtures and restrict workspace reporting.
- [ ] T057 Localize all added UI strings beginning in `packages/i18n/src/locales/en/integration.json`, apply the translate workflow across locales and run sync:check.
- [ ] T058 Execute [quickstart](quickstart.md) from `specs/001-git-sync/quickstart.md`, including Docker pytest, Vitest, pnpm check, migration dry run, permission parity, provider journeys and load/crash recovery. Verify beta latency and setup budgets, reconcile all 214 inventories for zero losses/duplicates, and assess acceptance before May 3 2027 GA.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3, US6, US4 and US5 consume the linked repository and delivery/projection interfaces. US4 can validate state refresh using an ordinary Plane edit. US6 can validate replay using a projection alone. Integrate schema migrations in phase order to keep a single migration head and generated lockfile. Serialize edits to shared URL registries and provider adapters. Finish with Phase 9.

Each pair below can run concurrently at the start of its story after its prerequisites land.

- **US1** — T006 and T007 cover domain behavior and interface contracts in separate files.
- **US2** — T019 and T020 cover domain behavior and interface contracts in separate files.
- **US3** — T029 and T030 cover domain behavior and interface contracts in separate files.
- **US6** — T037 and T038 cover domain behavior and interface contracts in separate files.
- **US4** — T045 and T046 cover domain behavior and interface contracts in separate files.
- **US5** — T052 and T053 cover domain behavior and interface contracts in separate files.

## Implementation strategy

Deliver phases 1–3 as the connection-and-linking MVP. Validate setup, test results, permissions and idempotent links before enabling event processing. Add US2 to demonstrate panel history surviving unlink, then validate automation and legacy continuity before rolling out the two P2 workflows. Use each independent test as its delivery checkpoint.
