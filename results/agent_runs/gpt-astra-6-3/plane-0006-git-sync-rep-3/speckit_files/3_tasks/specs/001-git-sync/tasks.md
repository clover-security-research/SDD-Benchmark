# Tasks: Git Sync for GitHub and GitLab

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

**Format and paths** IDs are sequential. [P] marks independent files within a ready batch. Paths start at repository root. Use the exact routes, roles, response shapes and errors in interfaces.md. Include COPYRIGHT.txt headers on new Python and TypeScript files. For each schema batch register models via apps/api/plane/db/models/integration/__init__.py, run `uv run python manage.py makemigrations db -n <batch>` from apps/api and include generated apps/api/plane/db/migrations/ files and apps/api/migrations_lockfile.txt together. Serialize migration generation.

**Model references** The model describes fields in prose. Dotted references use its record labels with spaces retained and field phrases from the corresponding paragraph. Apply each cited definition including its composite keys and lifecycle rules.

## Phase 1: Setup

**Goal** Prepare existing apps and test inputs.

**Independent check** Confirm local configuration loads and fixtures contain no live credentials.

- [ ] T001 Prepare the disposable stack with pinned uv, Node, setup.sh and frozen pnpm install as described in `specs/001-git-sync/quickstart.md`.
- [ ] T002 [P] Build reusable two-workspace role, WEB/SDK/OPS, fork, legacy association and four-host fixtures in `apps/api/plane/tests/git_sync_fixtures.py`.
- [ ] T003 [P] Initialize the shared Django domain package and document its session, v1 and worker entry points in `apps/api/plane/git_sync//__init__.py`.
## Phase 2: Foundational prerequisites

**Goal** Block all stories until shared boundaries and durable processing are ready.

**Independent check** Verify tenant denial, flag pause and recovery of a committed job after broker failure.

- [ ] T004 [P] Centralize workspace-first relationship checks, item visibility, project roles, session/token parity and rollout gates for reads, writes and workers in `apps/api/plane/git_sync//policy.py`.
- [ ] T005 [P] Implement requests transport per research.md with private bases, CA isolation, egress checks, bounded same-base redirects and pagination, Redis rolling 50/s per connection including retries, Retry-After and jittered backoff in `apps/api/plane/git_sync//transport.py`.
- [ ] T006 [P] Implement fail-closed Fernet storage and allowlisted redaction before 2 KB truncation for probes, logs and exports. Restrict monitoring to category and opaque connection ID in `apps/api/plane/git_sync//privacy.py`.
- [ ] T007 Create shared UUID, audit and tenant records with database uniqueness and indexes. Generate git_sync schema batch in `apps/api/plane/db/models/integration/git_sync.py`. See [data-model.md](data-model.md) for `Workspace policy.workspace`, `Workspace policy.rollout status`, `Workspace policy.summaries enabled`, `Workspace policy.default selectors`, `Workspace policy.Git Sync bot User`. See [data-model.md](data-model.md) for `Connection.workspace`, `Connection.provider`, `Connection.normalized installation base`, `Connection.kind`, `Connection.creator`, `Connection.personal owner`, `Connection.external account ID`, `Connection.display name`, `Connection.group or installation ID`, `Connection.opaque hook ID`, `Connection.encrypted credential bundle`, `Connection.hook secret`, `Connection.CA`, `Connection.expiry`, `Connection.health`, `Connection.last sync`. See [data-model.md](data-model.md) for `Repository.provider`, `Repository.canonical host`, `Repository.stable external ID`, `Repository.path`, `Repository.URL`, `Repository.visibility`, `Repository.default branch`. See [data-model.md](data-model.md) for `Project link.workspace`, `Project link.project`, `Project link.repository`, `Project link.selected connection`, `Project link.activation generation`, `Project link.linked timestamp`, `Project link.disabled timestamp`. See [data-model.md](data-model.md) for `Project policy.project`, `Project policy.initialized flag`, `Project policy.branch creation`, `Project policy.open`, `Project policy.ready`, `Project policy.merge`, `Project policy.unmerged close`.
- [ ] T008 Persist inbox, per-link attempts, receipts, outgoing work and scoped logs. Generate git_processing batch in `apps/api/plane/db/models/integration/git_processing.py`. See [data-model.md](data-model.md) for `Delivery.provider`, `Delivery.sender scope`, `Delivery.delivery ID`, `Delivery.replay input`, `Delivery.type`, `Delivery.repository ID`, `Delivery.occurrence`, `Delivery.receipt times`, `Delivery.workspace/link attempts`, `Delivery.generation`, `Delivery.lease`, `Delivery.retry time`, `Delivery.outcome`, `Delivery.safe error`. See [data-model.md](data-model.md) for `Effect.workspace`, `Effect.repository`, `Effect.logical occurrence`, `Effect.issue`, `Effect.effect kind`. See [data-model.md](data-model.md) for `Outgoing operation.effect or caller action ID`, `Outgoing operation.workspace`, `Outgoing operation.request fingerprint`, `Outgoing operation.selected link generation`, `Outgoing operation.provider target`, `Outgoing operation.claim expiry`, `Outgoing operation.attempts`, `Outgoing operation.result URL`, `Outgoing operation.status`. See [data-model.md](data-model.md) for `Sync log.workspace`, `Sync log.eligible link IDs`, `Sync log.delivery or operation ID`, `Sync log.direction`, `Sync log.timestamps`, `Sync log.safe fields`.
- [ ] T009 Schedule ID-only jobs on commit, recover expired leases via beat, defer throttled work, preserve paused jobs and require reconciliation before uncertain retries in `apps/api/plane/bgtasks/git_sync.py` and `apps/api/plane/celery.py`.
- [ ] T010 Mount session and token namespaces, implement shared scoped error responses, CSRF and remedy keys, and reserve explicit public route allowlist in `apps/api/plane/urls.py` and `apps/api/plane/app/views/git_sync.py`.
- [ ] T011 Export strict interface DTOs and a shared authenticated client with cursor and localized error handling through package entry points in `packages/types/src/git-sync.ts` and `packages/services/src/git-sync.ts`.
- [ ] T012 Exercise flag isolation, redaction, crypto failures, concurrent request limits, 429/503 delays, lost publication and lease recovery in `apps/api/plane/tests/unit/test_git_sync_foundation.py`.
## Phase 3: User Story 1 - Connect a code host — MVP (P1)

**Goal** Connect workspace and personal accounts and discover repositories.

**Independent check** Compare private CA success and expired token probes, then browse a member’s shared repositories as project lead.

### Tests

- [ ] T013 [P] [US1] Test private paths, ports, CA, redirect boundaries, 5,000 results, token renewal and one-use consent state in `apps/api/plane/tests/unit/test_git_sync_us1.py`.
- [ ] T014 [P] [US1] Verify instance settings, connection CRUD, separate probes, callback, discovery and authenticated hook status codes including malformed, duplicate and persistence failure cases in `apps/api/plane/tests/contract/test_git_sync_us1.py`.
- [ ] T015 [P] [US1] Cover this story’s client requests, typed results and error handling with Vitest in `packages/services/src/git-sync-us1.test.ts`.

### Implementation

- [ ] T016 [P] [US1] Expose instance-admin-only write-only shared App and both OAuth client settings through /api/instances/ and admin forms in `apps/api/plane/license/git_sync.py` and `apps/admin/app/routes.ts` and `apps/admin/components/git-sync.tsx`.
- [ ] T017 [P] [US1] Implement shared installation and enterprise App setup, token issuance, installation/version probes, permission checks, discovery and dedicated manual hook setup in `apps/api/plane/git_sync//github.py`.
- [ ] T018 [P] [US1] Implement group and personal token access, version/group probes, discovery, permission checks and automatic group hooks with manual fallback in `apps/api/plane/git_sync//gitlab.py`.
- [ ] T019 [US1] Manage encrypted replacement, one-time generated secrets, health and renewal, first-connection bot creation, revocation erasure, suspended links on lost membership and reconnect owner in `apps/api/plane/git_sync//connections.py` and `apps/api/plane/bgtasks/git_sync.py`.
- [ ] T020 [US1] Wire both consent starts and callbacks with session, user, workspace and provider binding, stable identity exchange and profile redirect in `apps/api/plane/authentication/git_sync.py` and `apps/api/plane/urls.py`.
- [ ] T021 [US1] Expose member-safe listings, admin workspace and owner-only personal mutations, saved or setup probes with distinct failure categories and project-authorized searchable discovery in `apps/api/plane/app/views/git_sync.py`.
- [ ] T022 [US1] Verify raw GitHub signatures and installation scope or dedicated hook identity and constant-time provider verification. Validate events and atomically deduplicate encrypted deliveries before 202 within one second in `apps/api/plane/app/views/git_hooks.py` and `apps/api/plane/urls.py`.
- [ ] T023 [US1] Wire settings, Profile consent disclosure and lead picker to client methods. Show account metadata, HTTP warning, probe results, setup instructions, one-time secret and reconnect controls in `packages/services/src/git-sync.ts` and `apps/web/app/routes.ts` and `apps/web/components/integration/git-sync/connections.tsx`.

**Checkpoint** Run quickstart scenario 1 on all four hosts in under ten minutes each. Keep legacy tenants gated.

## Phase 4: User Story 2 - Follow work across projects (P1)

**Goal** Link repositories and show current item-scoped activity.

**Independent check** Link WEB and SDK, mention OPS too, verify guest visibility and newest 20 of 21 commits, then freeze SDK on unlink.

### Tests

- [ ] T024 [P] [US2] Test bounded identifiers, changed sources, fork routing, stale revisions, head checks and relink generations in `apps/api/plane/tests/unit/test_git_sync_us2.py`.
- [ ] T025 [P] [US2] Exercise session and v1 link and Development permissions, duplicates, pagination, hidden items, forbidden public writes and shared-host isolation in `apps/api/plane/tests/contract/test_git_sync_us2.py`.
- [ ] T026 [P] [US2] Cover this story’s client requests, typed results and error handling with Vitest in `packages/services/src/git-sync-us2.test.ts`.

### Implementation

- [ ] T027 [US2] Create workspace snapshots and indexed reference history with git_development batch in `apps/api/plane/db/models/integration/git_development.py`. See [data-model.md](data-model.md) for `Branch.workspace`, `Branch.repository`, `Branch.full ref`, `Branch.creation generation`, `Branch.head SHA`, `Branch.URL`, `Branch.deletion marker`. See [data-model.md](data-model.md) for `PR.workspace`, `PR.target repository`, `PR.provider ID`, `PR.number`, `PR.URL`, `PR.title`, `PR.author`, `PR.source repository`, `PR.source ref`, `PR.target ref`, `PR.head SHA`, `PR.draft flag`, `PR.lifecycle`, `PR.provider revision`, `PR.event time`. See [data-model.md](data-model.md) for `Check.head SHA`, `Check.check ID`, `Check.aggregate`. See [data-model.md](data-model.md) for `Commit.workspace`, `Commit.repository`, `Commit.SHA`, `Commit.message`, `Commit.author`, `Commit.URL`, `Commit.committed time`. See [data-model.md](data-model.md) for `Reference.artifact`, `Reference.issue`, `Reference.source field`, `Reference.closing intent`, `Reference.generation`, `Reference.active interval`.
- [ ] T028 [P] [US2] Validate repository scope and hook coverage on activation and explicit replacement, maintain bot grants, freeze snapshots on suspension or unlink and reject pre-activation replay in `apps/api/plane/git_sync//links.py`.
- [ ] T029 [P] [US2] Normalize both providers’ branch, push, PR/MR edits and lifecycle and CI events, hydrate incomplete or tied revisions and verify default-branch arrival in `apps/api/plane/git_sync//events.py`.
- [ ] T030 [P] [US2] Parse each contracted source and keyword independently across workspace identifiers, ignoring unknowns and collapsing repeated items in `apps/api/plane/git_sync//references.py`.
- [ ] T031 [US2] Dispatch inbox by eligible workspace and link, route forks by target, lock artifacts, reject stale revisions, reconcile changed sources and current-head checks, include never-linked projects and retain historical commits in `apps/api/plane/git_sync//projection.py` and `apps/api/plane/bgtasks/git_sync.py`.
- [ ] T032 [US2] Wire session link CRUD and public list/create plus both item Development reads with scoped serializers, stable newest-first distinct commit limit and conditional responses in `apps/api/plane/app/views/git_sync.py` and `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/urls.py`.
- [ ] T033 [US2] Connect project settings to searchable repository selection, explicit replacement, unlink and status using typed service methods in `packages/services/src/git-sync.ts` and `apps/web/components/integration/git-sync/links.tsx` and `apps/web/app/routes.ts`.
- [ ] T034 [US2] Mount Development in item details with provider links, author, draft, lifecycle and distinct CI states. Hide guest controls, poll visible panels conditionally every two seconds and invalidate on actions in `apps/web/components/issues/development.tsx` and `apps/web/store/git-sync.ts` and `packages/services/src/git-sync.ts`.

**Checkpoint** Run quickstart scenario 2 including duplicate identifiers in another workspace.

## Phase 5: User Story 3 - Keep states and credit accurate (P1)

**Goal** Apply project mappings once with consistent actor credit.

**Independent check** Replay fork open and merge and verify bot then maintainer, no Completed regression and default-only commit closure.

### Tests

- [ ] T035 [P] [US3] Cover all keyword forms, mapping initialization, draft readiness, stale close, ambiguous identity and concurrent receipt races in `apps/api/plane/tests/unit/test_git_sync_us3.py`.
- [ ] T036 [P] [US3] Verify workspace settings and project rules authority, foreign state rejection and identical activity, notification and cycle credit in `apps/api/plane/tests/contract/test_git_sync_us3.py`.
- [ ] T037 [P] [US3] Cover this story’s client requests, typed results and error handling with Vitest in `packages/services/src/git-sync-us3.test.ts`.

### Implementation

- [ ] T038 [P] [US3] Resolve defaults by local group and name once, preserve prior choices, clear deleted targets and evaluate all five triggers including current merge intent and verified default pushes in `apps/api/plane/git_sync//rules.py`.
- [ ] T039 [P] [US3] Resolve author, merger or pusher by host account then eligible email then bot, keeping execution rights separate in `apps/api/plane/git_sync//actors.py`.
- [ ] T040 [US3] Initialize policy on first link and expose admin defaults and local nullable rules with visible unresolved selectors in `apps/api/plane/git_sync//links.py` and `apps/api/plane/app/views/git_sync.py`.
- [ ] T041 [US3] Lock issue, recheck current scope and mapping including never-linked rules, skip unchanged or Completed sources, coalesce merge triggers and commit transition receipt, state and activity outbox atomically in `apps/api/plane/git_sync//transitions.py` and `apps/api/plane/git_sync//projection.py`.
- [ ] T042 [US3] Propagate actor, origin, transition ID and source URL through activity, notification and cycle consumers with durable deduplication in `apps/api/plane/bgtasks/issue_activities_task.py` and `apps/api/plane/bgtasks/git_sync.py`.
- [ ] T043 [US3] Wire workspace defaults and project mapping controls and render credited actor, Git Sync origin and source in activity in `packages/services/src/git-sync.ts` and `apps/web/components/integration/git-sync/rules.tsx` and `apps/web/components/issues/git-sync-activity.tsx`.

**Checkpoint** Run quickstart scenario 3 with concurrent retries and stale events.

## Phase 6: User Story 6 - Upgrade and recover sync (P1)

**Goal** Preserve legacy associations and make recovery observable before rollout.

**Independent check** Interrupt first visit, reopen twice, restore access and replay a failed delivery. Compare association sets and scoped logs.

### Tests

- [ ] T044 [P] [US6] Cover concurrent imports, ledger resume, disabled links, retention boundaries and metric denominators in `apps/api/plane/tests/unit/test_git_sync_us6.py`.
- [ ] T045 [P] [US6] Verify import status and start, scoped logs and exports, replay 202/410, workspace isolation and only missing effects in `apps/api/plane/tests/contract/test_git_sync_us6.py`.
- [ ] T046 [P] [US6] Cover this story’s client requests, typed results and error handling with Vitest in `packages/services/src/git-sync-us6.test.ts`.

### Implementation

- [ ] T047 [US6] Create independent association and checkpoint tables with git_import batch in `apps/api/plane/db/models/integration/git_import.py`. See [data-model.md](data-model.md) for `Import ledger.workspace`, `Import ledger.legacy table`, `Import ledger.old ID`, `Import ledger.target ID`, `Import ledger.outcome`, `Import ledger.checkpoint`, `Import ledger.external issue IDs`, `Import ledger.URLs`, `Import ledger.Plane issue IDs`, `Import ledger.comment mappings`.
- [ ] T048 [P] [US6] Lock workspace and upsert WorkspaceIntegration and GithubRepositorySync credentials, GithubRepository identities and links then GithubIssueSync and GithubCommentSync associations. Preserve unresolved rows for repair and stop competing legacy processing at cutover in `apps/api/plane/git_sync//legacy.py`.
- [ ] T049 [P] [US6] Capture contracted inbound and outbound fields, restrict queries and exports by eligible links, expire logs and replay bodies after 30 days and retain compact receipts in `apps/api/plane/git_sync//diagnostics.py` and `apps/api/plane/git_sync//transport.py` and `apps/api/plane/bgtasks/git_sync.py`.
- [ ] T050 [US6] Wire idempotent import and progress, filtered cursor logs and workspace-admin replay as a fresh scoped attempt after current access and generation checks in `apps/api/plane/app/views/git_sync.py`.
- [ ] T051 [US6] Start import on first settings entry, show progress, repair, scoped diagnostics and replay outcomes. Keep legacy page read-only with banner through 1.16 and block legacy mutation routes in apps/api/plane/urls.py in `packages/services/src/git-sync.ts` and `apps/web/components/integration/git-sync/operations.tsx` and `apps/web/components/integration/github/select-repository.tsx`.
- [ ] T052 [US6] Reuse importer for unvisited tenants and block 1.17 retirement on any missing, duplicate or unresolved identity or count across all 214 workspaces in `apps/api/plane/db/management/commands/reconcile_git_sync.py`.
- [ ] T053 [US6] Collect first visible render by opaque event ID and report latency percentiles and missing coverage, workspace connection counts, distinct active repositories, ever-referencing PR share, weekly transitions and successful edits per PR in `apps/api/plane/git_sync//metrics.py` and `apps/web/components/issues/development.tsx` and `apps/api/plane/app/views/git_sync.py`.

**Checkpoint** Run quickstart scenarios 6 and 7 against sanitized fixtures. Verify summary counters again after US4.

## Phase 7: User Story 4 - Review with context (P2)

**Goal** Maintain one current workspace comment per PR.

**Independent check** Edit references and state together, remove and restore all references, then disable summaries and verify panel-only updates.

### Tests

- [ ] T054 [P] [US4] Test five-second coalescing, dirty writes, content hashes, escaping, collapse at eleven and marker recovery in `apps/api/plane/tests/unit/test_git_sync_us4.py`.
- [ ] T055 [P] [US4] Check admin switch permissions, both provider comment contracts, per-workspace isolation and suppression of queued writes in `apps/api/plane/tests/contract/test_git_sync_us4.py`.
- [ ] T056 [P] [US4] Cover this story’s client requests, typed results and error handling with Vitest in `packages/services/src/git-sync-us4.test.ts`.

### Implementation

- [ ] T057 [US4] Persist comment ownership and scheduling with git_summary batch in `apps/api/plane/db/models/integration/git_summary.py`. See [data-model.md](data-model.md) for `Summary.workspace`, `Summary.PR`, `Summary.selected link`, `Summary.remote comment ID`, `Summary.stable opaque marker`, `Summary.last content hash`, `Summary.dirty revision`, `Summary.due time`.
- [ ] T058 [P] [US4] Lock and batch by first change, render distinct escaped identifiers, titles, states, priority, assignees and URLs with expandable count. Clear and reuse comments, preserving concurrent changes in `apps/api/plane/git_sync//summaries.py`.
- [ ] T059 [P] [US4] Wire default-on workspace switch and disclosure warning for outside repository readers in `apps/api/plane/app/views/git_sync.py` and `packages/services/src/git-sync.ts` and `apps/web/components/integration/git-sync/connections.tsx`.
- [ ] T060 [US4] Schedule on reference reconciliation and all state changes including manual ones. Recheck switch, hash and earliest active link at dispatch and reselect only on explicit unlink in `apps/api/plane/git_sync//projection.py` and `apps/api/plane/bgtasks/issue_activities_task.py` and `apps/api/plane/bgtasks/git_sync.py`.
- [ ] T061 [US4] Create or edit by saved ID through durable operations, recover uncertain creation by marker, surface reconnect or uneditable originals without duplication and count successful edits in `apps/api/plane/git_sync//github.py` and `apps/api/plane/git_sync//gitlab.py` and `apps/api/plane/git_sync//metrics.py`.

**Checkpoint** Run quickstart scenario 4 on both providers.

## Phase 8: User Story 5 - Start development from Plane (P2)

**Goal** Let item editors create branches and drafts.

**Independent check** Create web-123-fix-login-redirect, push changes and open a draft in one click each. Verify viewer denial.

### Tests

- [ ] T062 [P] [US5] Cover safe slugging, existing branches, no changes, ambiguous targets and uncertain write recovery in `apps/api/plane/tests/unit/test_git_sync_us5.py`.
- [ ] T063 [P] [US5] Verify session-only branch, draft and operation polling contracts including action ID conflicts, lost rights and selected connection enforcement in `apps/api/plane/tests/contract/test_git_sync_us5.py`.
- [ ] T064 [P] [US5] Cover this story’s client requests, typed results and error handling with Vitest in `packages/services/src/git-sync-us5.test.ts`.

### Implementation

- [ ] T065 [P] [US5] Implement GitHub default-head lookup, existing branch reuse, creation and draft reconciliation with identifier title in `apps/api/plane/git_sync//github.py`.
- [ ] T066 [P] [US5] Implement equivalent GitLab branch and draft MR operations including no-change remedies and existing target lookup in `apps/api/plane/git_sync//gitlab.py`.
- [ ] T067 [US5] Resolve unique or explicit item targets, derive safe lowercase slug and draft into default. Reserve fingerprinted operations, recheck editor membership and selected generation before dispatch and reconcile retries without fallback in `apps/api/plane/git_sync//actions.py` and `apps/api/plane/bgtasks/git_sync.py`.
- [ ] T068 [US5] Expose scoped 202 action and operation polling routes and typed client methods with provider URLs and actionable failures in `apps/api/plane/app/views/git_sync.py` and `packages/services/src/git-sync.ts`.
- [ ] T069 [US5] Add editor-only one-click actions, ambiguous target picker, stable action IDs, pending polling, reconnect guidance and refresh on success in `apps/web/components/issues/development.tsx` and `apps/web/store/git-sync.ts`.

**Checkpoint** Run quickstart scenario 5 including revoked access and existing branches.

## Phase 9: Polish & Cross-Cutting Concerns

**Goal** Verify all acceptance gates before release.

**Independent check** Require SC-001 through SC-006 evidence and a successful pause and resume drill.

- [ ] T070 [P] Use the translate skill for all new UI and remedy keys across matching locale files and run pnpm --filter @plane/i18n sync:check in `packages/i18n/src/locales/en/integration.json`.
- [ ] T071 [P] Verify selected Cloud beta from 2027-03-15, GA target 2027-05-03 subject to acceptance, self-managed 1.16 default and rollback preserving queued work and history in `apps/api/plane/git_sync//policy.py`.
- [ ] T072 Execute documented Docker pytest, service Vitest, pnpm checks and all seven scenarios. Record timing, credential scans, reconciliation and metric comparisons, flag unavailable external evidence and tear down stacks as directed in `specs/001-git-sync/quickstart.md`.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US6 → US4 → US5 → Polish is the recommended delivery order. Finish each phase’s tests and checkpoint before promoting it.

- US2 needs US1 credentials and inbox. US3 needs US2 projections. US6 import and diagnostics can begin after US2, with transition replay verified after US3. Gate existing tenants until US6 cutover passes.
- US4 and US5 each need US2. US4 also verifies automated updates against US3. Neither P2 story requires the other. Serialize edits to shared adapters, services, views, workers and migrations.
- Within each story write the three test suites first, then persist required records, implement domain behavior, expose interfaces and integrate UI. Run the relevant suites at each checkpoint.

## Parallel examples by user story

- US1 — Prepare T013, T014, T015 concurrently, then parallelize T016 and T017 and T018 once preceding schema work is ready.
- US2 — Prepare T024, T025, T026 concurrently, then parallelize T028 and T029 and T030 once preceding schema work is ready.
- US3 — Prepare T035, T036, T037 concurrently, then parallelize T038 and T039 once preceding schema work is ready.
- US6 — Prepare T044, T045, T046 concurrently, then parallelize T048 and T049 once preceding schema work is ready.
- US4 — Prepare T054, T055, T056 concurrently, then parallelize T058 and T059 once preceding schema work is ready.
- US5 — Prepare T062, T063, T064 concurrently, then parallelize T065 and T066 once preceding schema work is ready.

## Implementation Strategy

Deliver US1 first in an isolated enabled workspace. Demonstrate both authorization modes and a verified durable hook before enabling projections. Add US2 and US3 incrementally, validate US6 recovery before beta, then enable review and editor actions after their individual checks. Keep retirement separate from additive migration and require full reconciliation before deletion.
