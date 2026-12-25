# Tasks: Git Sync for GitHub and GitLab

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [HTTP](contracts/api.md) and [provider](contracts/providers.md) contracts, [validation](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within a ready batch. Story numbers retain specification order even when priorities differ. Field citations use the prose labels after each bold entity in data-model.md, including grouped fields. Apply the opening ownership, timestamp, locking and uniqueness rules to every model. Include COPYRIGHT.txt headers, unit coverage and English plus synchronized translations with each increment. Register new modules, routes, stores and periodic jobs with their existing entry points in the same task.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Prepare isolated dependencies and disposable provider, role and two-workspace fixtures per specs/001-git-sync/quickstart.md using apps/api/pyproject.toml pinned uv and docker-compose-test.yml
- [ ] T002 [P] Build reusable signed event, provider response and clock fixtures in apps/api/plane/tests/git_sync_fixtures.py for the quickstart matrix
- [ ] T003 [P] Define shared typed resource, pagination and safe error contracts in packages/types/src/git-sync.ts and export from packages/types/src/index.ts

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T004 [P] Implement workspace rollout, migration readiness, active role, restricted guest and resource checks for browser, API key and worker callers in apps/api/plane/git_sync/policy.py following apps/api/plane/app/views/issue/base.py
- [ ] T005 [P] Implement fail-closed Fernet storage and allowlisted redaction before truncation in apps/api/plane/git_sync/privacy.py including callback, proxy and error-reporting suppression in apps/api/plane/settings/common.py and deployment logging configuration
- [ ] T006 Implement scoped requests transport in apps/api/plane/git_sync/transport.py per research.md and contracts/providers.md including normalized bases, pinned DNS per hop, TLS/CA, redirects, rolling Redis budget, timeouts, retry delays and sanitized exchange capture
- [ ] T007 Configure isolated provider egress for web and worker traffic in docker-compose-local.yml and document equivalent deployment routing and forbidden destinations in specs/001-git-sync/quickstart.md
- [ ] T008 Implement and register grant models in apps/api/plane/db/models/integration/access.py per data-model.md `Settings.workspace`, data-model.md `Settings.summaries`, data-model.md `Settings.mapping defaults`, data-model.md `Settings.migration status`, data-model.md `Settings.bot user`, data-model.md `Connection.workspace`, data-model.md `Connection.scope`, data-model.md `Connection.personal owner`, data-model.md `Connection.creator`, data-model.md `Connection.provider`, data-model.md `Connection.normalized base`, data-model.md `Connection.account ID/display`, data-model.md `Connection.installation or group ID`, data-model.md `Connection.authorization material`, data-model.md `Connection.hook secret`, data-model.md `Connection.CA`, data-model.md `Connection.last sync`, data-model.md `Connection.status`, data-model.md `Repository.provider`, data-model.md `Repository.base`, data-model.md `Repository.external ID`, data-model.md `Repository.path`, data-model.md `Repository.visibility`, data-model.md `Repository.URL`, data-model.md `Repository.default branch ProjectLink`
- [ ] T009 Implement inbox, replay, lease, tombstone and exchange storage in apps/api/plane/db/models/integration/inbox.py and attach transport recording per data-model.md `Delivery.connection`, data-model.md `Delivery.provider delivery ID`, data-model.md `Delivery.event`, data-model.md `Delivery.repository`, data-model.md `Delivery.received/provider times`, data-model.md `Delivery.sanitized replay data`, data-model.md `Delivery.status LinkResult`, data-model.md `Exchange.workspace`, data-model.md `Exchange.connection`, data-model.md `Exchange.link`, data-model.md `Exchange.delivery`, data-model.md `Exchange.method`, data-model.md `Exchange.URL`, data-model.md `Exchange.headers`, data-model.md `Exchange.status`, data-model.md `Exchange.duration`, data-model.md `Exchange.excerpt`, data-model.md `Exchange.expiry`
- [ ] T010 Generate additive access and inbox migrations with pinned uv in apps/api/plane/db/migrations/ and verify generated apps/api/migrations_lockfile.txt

**Checkpoint** Verify gated access, isolated requests and schema installation before stories.

## Phase 3: User Story 1 - Connect a code host and link a repository (P1, MVP)

**Goal** Share verified grants and manage independent project links.
**Independent test** Connect private GitLab with CA, test twice, authorize a personal repository and link two projects. Reject unauthorized edits and duplicate v1 creation. Unlink one and verify only its seeded history stops changing.

### Tests

- [ ] T011 [P] [US1] Cover settings, OAuth, tests, repository search, app and v1 link permissions and errors in apps/api/plane/tests/contract/test_git_access.py
- [ ] T012 [P] [US1] Cover four host adapters, credential secrecy, hook verification, invalid envelopes, duplicate and failed persistence responses in apps/api/plane/tests/unit/test_git_providers.py
- [ ] T013 [P] [US1] Cover picker pagination, consent and safe configuration requests in packages/services/src/git-access.test.ts

### Implementation

- [ ] T014 [P] [US1] Add encrypted hosted app and personal OAuth instance configuration to apps/api/plane/license/api/git_sync.py and wire instance admin forms and store in apps/admin/components/git-sync.tsx and apps/admin/store/git-sync.ts
- [ ] T015 [P] [US1] Implement hosted and enterprise installation exchange, coverage verification, version/access probes and scoped repository pagination in apps/api/plane/git_sync/github.py
- [ ] T016 [P] [US1] Implement group and personal token probes, pagination and automatic group hook registration with manual fallback in apps/api/plane/git_sync/gitlab.py
- [ ] T017 [US1] Implement consent-bound single-use OAuth state, callback, stable account capture and personal hook coverage in apps/api/plane/git_sync/oauth.py
- [ ] T018 [US1] Implement ownership, verification, replacement on base change, one-time secret handoff, revoke/pause, explicit repair and bot creation in apps/api/plane/git_sync/connections.py
- [ ] T019 [US1] Implement grant-scoped search, access recheck, duplicate conflict, copied defaults, bot membership and generation-safe unlink/relink in apps/api/plane/git_sync/links.py
- [ ] T020 [US1] Bind settings, connections, OAuth callback, tests, repositories and link CRUD in apps/api/plane/app/views/git_sync.py and apps/api/plane/app/urls/git_sync.py with CSRF and safe errors per contracts/api.md. Block legacy edits pending US6
- [ ] T021 [US1] Expose only link list/create at this stage in apps/api/plane/api/views/git_sync.py and apps/api/plane/api/urls/git_sync.py using shared policies
- [ ] T022 [US1] Implement shared and dedicated hook routes in apps/api/plane/app/views/git_hooks.py and apps/api/plane/app/urls/git_sync.py with constant-time verification, installation routing, atomic deduplication and durable acknowledgment per contracts/providers.md. Hold queued work until US2
- [ ] T023 [US1] Implement typed access client in packages/services/src/git-access.ts and observable settings, picker and owner actions in apps/web/store/git-access.ts
- [ ] T024 [P] [US1] Mount workspace management, separate probe results, HTTP warnings, manual instructions and repair guidance in apps/web/components/git-sync/settings.tsx
- [ ] T025 [P] [US1] Mount Profile sharing consent and personal grant management in apps/web/components/git-sync/profile.tsx
- [ ] T026 [P] [US1] Mount project multi-link search, connection metadata and unlink controls in apps/web/components/git-sync/links.tsx

## Phase 4: User Story 2 - Follow work across projects (P1)

**Goal** Show current authorized development history across projects.
**Independent test** Run quickstart case 2 with WEB linked and API unlinked. Check guest visibility, CI changes, newest 20, cross-host isolation and frozen history after unlink.

### Tests

- [ ] T027 [P] [US2] Exercise both hook families, receipt timing, app/v1 visibility and frozen projections in apps/api/plane/tests/contract/test_git_history.py
- [ ] T028 [P] [US2] Cover identifier boundaries, edited evidence, stale lifecycle, CI head mismatch and fan-out in apps/api/plane/tests/unit/test_git_history.py

### Implementation

- [ ] T029 [US2] Register history models and generate migration in apps/api/plane/db/models/integration/history.py per data-model.md `apps/api/plane/rtifact.repository`, data-model.md `apps/api/plane/rtifact.kind`, data-model.md `apps/api/plane/rtifact.key`, data-model.md `Revision.artifact`, data-model.md `Revision.version`, data-model.md `Revision.content digest`, data-model.md `Revision.provider time`, data-model.md `Revision.URL`, data-model.md `Revision.author`, data-model.md `Revision.title`, data-model.md `Revision.lifecycle`, data-model.md `Revision.head SHA`, data-model.md `Revision.CI`, data-model.md `Revision.commit time`, data-model.md `Revision.CI version`, data-model.md `Observation.workspace`, data-model.md `Observation.connection`, data-model.md `Observation.artifact`, data-model.md `Observation.latest accepted revision`, data-model.md `Observation.ordering cursor`, data-model.md `Reference.workspace`, data-model.md `Reference.item`, data-model.md `Reference.artifact`, data-model.md `Reference.visible revision`, data-model.md `Reference.contributing observation`, data-model.md `Reference.indexed commit time`, data-model.md `Reference.frozen flag`, data-model.md `Reference.source`, data-model.md `Reference.closing intent`
- [ ] T030 [P] [US2] Normalize both providers’ lifecycle, branch, push and CI envelopes and resolve ambiguous ordering with authoritative reads in apps/api/plane/git_sync/events.py
- [ ] T031 [P] [US2] Batch workspace key resolution and atomically replace source evidence preserving independent matches and keyword intent in apps/api/plane/git_sync/references.py
- [ ] T032 [US2] Implement scoped fan-out, revision ordering, head-specific CI, discovery exclusions and freeze/resume pointers in apps/api/plane/git_sync/history.py and apps/api/plane/git_sync/links.py
- [ ] T033 [US2] Connect post-commit dispatch, expiring leases, generation and grant rechecks, partial outcomes and stalled work sweeps in apps/api/plane/bgtasks/git_delivery.py and apps/api/plane/app/views/git_hooks.py
- [ ] T034 [US2] Build indexed item projection with stable commit ordering, URLs, draft and unavailable CI, Redis invalidation and conditional responses in apps/api/plane/git_sync/development.py and bind GET in apps/api/plane/app/views/git_sync.py and apps/api/plane/api/views/git_sync.py with corresponding URL registrations
- [ ] T035 [US2] Add typed client, visibility-aware two-second polling and MobX refresh in packages/services/src/development.ts and apps/web/store/development.ts and mount apps/web/components/git-sync/development.tsx on item detail

## Phase 5: User Story 3 - Keep work states and credit accurate (P1)

**Goal** Apply mapped transitions once with correct actor and provenance.
**Independent test** Merge a fork PR across differently mapped projects, resend and delay opening. Push an unmatched keyword commit twice to default. Verify maintainer and bot credit, single notifications and no Completed regression.

### Tests

- [ ] T036 [P] [US3] Cover default resolution, mapping permissions, deleted states and link overrides in apps/api/plane/tests/contract/test_git_rules.py
- [ ] T037 [P] [US3] Cover all event and keyword variants, role-specific identity fallback, concurrency, replay and activity parity in apps/api/plane/tests/unit/test_git_effects.py

### Implementation

- [ ] T038 [US3] Register effect and durable outbox models and generate migration in apps/api/plane/db/models/integration/effects.py per data-model.md `Effect.workspace`, data-model.md `Effect.item`, data-model.md `Effect.repository`, data-model.md `Effect.artifact`, data-model.md `Effect.event occurrence`, data-model.md `Effect.semantic action`, data-model.md `Effect.actor`, data-model.md `Effect.source URL`, data-model.md `Effect.prior/next state`, data-model.md `Effect.outcome`, data-model.md `Effect.channel`, data-model.md `Effect.recipient`
- [ ] T039 [P] [US3] Implement unique local default resolution, five independent mappings and validation in apps/api/plane/git_sync/mappings.py and connect settings and link serializers in apps/api/plane/app/views/git_sync.py and apps/api/plane/api/views/git_sync.py
- [ ] T040 [P] [US3] Resolve event performers by host account, appropriate unique member email then bot in apps/api/plane/git_sync/actors.py
- [ ] T041 [US3] Apply eligible mapped events and default-branch keyword rules with stale, unset, unchanged and Completed guards in apps/api/plane/git_sync/effects.py. Lock issue and commit snapshots, effect and outbox atomically from apps/api/plane/bgtasks/git_delivery.py
- [ ] T042 [US3] Deliver idempotent issue_activity and model_activity from apps/api/plane/bgtasks/git_outbox.py and propagate Git actor and URL through apps/api/plane/bgtasks/issue_activities_task.py to notifications and cycle reporting without replacing Plane origin
- [ ] T043 [US3] Wire defaults and per-link state selectors into both settings surfaces via apps/web/components/git-sync/mappings.tsx and apps/web/store/git-access.ts

## Phase 6: User Story 6 - Preserve existing work and recover failures (P1)

**Goal** Reconcile legacy history and recover partial failures safely.
**Independent test** Load legacy settings concurrently and twice, repair missing access and compare source IDs. Replay a two-link failure twice and check only missing effects run, scoped logs and expiry.

### Tests

- [ ] T044 [P] [US6] Cover workspace/project logs, replay authorization, expired IDs and repeated settings loads in apps/api/plane/tests/contract/test_git_recovery.py
- [ ] T045 [P] [US6] Cover legacy conflicts, original preservation, interrupted copy, partial retry and durable dedupe after purge in apps/api/plane/tests/unit/test_git_migration.py

### Implementation

- [ ] T046 [US6] Register reconciliation and legacy history models and generate migration in apps/api/plane/db/models/integration/legacy.py per data-model.md `Migration ledger.workspace`, data-model.md `Migration ledger.source table`, data-model.md `Migration ledger.source UUID`, data-model.md `Migration ledger.target IDs`, data-model.md `Migration ledger.checkpoint`, data-model.md `Migration ledger.safe discrepancy`, data-model.md `Migration ledger.actor`, data-model.md `Migration ledger.label`, data-model.md `Migration ledger.both external issue IDs`, data-model.md `Migration ledger.URL`, data-model.md `Migration ledger.Plane issue and comment associations`, data-model.md `Migration ledger.provider comment ID`
- [ ] T047 [US6] Trigger locked resumable dependency-order copy on first authorized settings read in apps/api/plane/git_sync/migration.py and apps/api/plane/app/views/git_sync.py. Distinguish Plane tokens from provider access, reconcile both directions and gate edits until unique and complete
- [ ] T048 [US6] Fence legacy writers at cutover in apps/api/plane/git_sync/policy.py and legacy integration handlers, preserving one-time import. Mount read-only banner in apps/web/components/git-sync/legacy.tsx and document pause, pending work preservation and reconciled rollback in specs/001-git-sync/quickstart.md
- [ ] T049 [P] [US6] Implement scoped log projection and workspace-only retained replay through existing worker with current eligibility in apps/api/plane/git_sync/logs.py and apps/api/plane/app/views/git_sync.py and apps/api/plane/app/urls/git_sync.py
- [ ] T050 [P] [US6] Schedule 30-day diagnostic and attempt cleanup preserving tombstones, effects and history in apps/api/plane/bgtasks/git_retention.py
- [ ] T051 [US6] Wire scoped log filters, safe details, migration repair status and replay controls in packages/services/src/git-log.ts and apps/web/components/git-sync/log.tsx

## Phase 7: User Story 4 - Review work item context in place (P2)

**Goal** Maintain one current workspace comment on each base PR.
**Independent test** On both hosts edit two references down to one, change state, clear the last and disable. Verify the same comment, neutral clearing and no disabled writes while tracking continues.

### Tests

- [ ] T052 [P] [US4] Verify provider create/edit, fork routing, uncertain writes and switch authorization in apps/api/plane/tests/contract/test_git_comments.py
- [ ] T053 [P] [US4] Verify debounce, concurrent edits, escaped markup, collapse and removal in apps/api/plane/tests/unit/test_git_summary.py

### Implementation

- [ ] T054 [US4] Register serialized comment job model and generate migration in apps/api/plane/db/models/integration/summary.py per data-model.md `Summary.workspace`, data-model.md `Summary.base PR`, data-model.md `Summary.originating link`, data-model.md `Summary.connection`, data-model.md `Summary.remote comment ID`, data-model.md `Summary.marker`, data-model.md `Summary.published content/hash`, data-model.md `Summary.desired generation`, data-model.md `Summary.due time`, data-model.md `Summary.status`
- [ ] T055 [US4] Subscribe to committed state changes across all issue writers and PR opens, edits and reference removals in apps/api/plane/git_sync/summary.py. Coalesce from first dirty event and retain deterministic eligible ownership
- [ ] T056 [US4] Render current deduplicated fields per contracts/providers.md in apps/api/plane/git_sync/comments.py and implement both provider writers with marker lookup and pause on ambiguous ownership or outcome
- [ ] T057 [US4] Schedule serialized generation-aware retries in apps/api/plane/bgtasks/git_summary.py with switch and grant rechecks independent of successful transitions
- [ ] T058 [US4] Connect admin switch and public reviewer disclosure in apps/web/components/git-sync/settings.tsx and apps/web/store/git-access.ts

## Phase 8: User Story 5 - Start coding from an item (P2)

**Goal** Let editors create a branch and draft through the selected grant.
**Independent test** On each host create web-123-fix-login-redirect at default tip, push changes and open a draft in one click per action. Check title, target, URL and guest/read-only denial.

### Tests

- [ ] T059 [P] [US5] Verify action routes, permissions, conflicts and both provider request shapes in apps/api/plane/tests/contract/test_git_actions.py
- [ ] T060 [P] [US5] Verify slug fallback, ambiguous sources, no changes, revoked grant and timeout reconciliation in apps/api/plane/tests/unit/test_git_actions.py

### Implementation

- [ ] T061 [US5] Implement eligible source projection and edit, item, branch and selected link validation in apps/api/plane/git_sync/development.py and apps/api/plane/git_sync/actions.py
- [ ] T062 [US5] Implement non-overwriting default-tip ref creation and provider-specific draft creation with exact timeout reconciliation in apps/api/plane/git_sync/writes.py
- [ ] T063 [US5] Bind internal branch and draft POST routes and safe remediation in apps/api/plane/app/views/git_sync.py and apps/api/plane/app/urls/git_sync.py
- [ ] T064 [US5] Add typed actions, immediate refresh, single-source submission, multi-source selection and provider links in packages/services/src/development.ts, apps/web/store/development.ts and apps/web/components/git-sync/actions.tsx mounted in the panel

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T065 [P] Implement FR-027 counters and first-visible revision timing with coverage and clock anomalies per plan in apps/api/plane/git_sync/metrics.py and apps/web/store/development.ts excluding sensitive data
- [ ] T066 [P] Audit strings in packages/i18n/src/locales/en/git-sync.json and synchronize all locales using the translate skill and pnpm --filter=@plane/i18n sync:check
- [ ] T067 Run frozen install, formatting, pnpm checks, services Vitest, migration verification and Docker pytest per specs/001-git-sync/quickstart.md and resolve failures
- [ ] T068 Record sanitized evidence for quickstart cases 1–6 and SC-001 through SC-007 in specs/001-git-sync/quickstart.md including receipt latency, beta percentiles, leak checks and all 214 authorized inventories. Mark unavailable evidence pending
- [ ] T069 Encode selected Cloud beta from 2027-03-15, GA target 2027-05-03 and self-managed 1.16 default in apps/api/plane/git_sync/policy.py gating expansion on validation. Document 1.17-only page and storage retirement after verified reconciliation in specs/001-git-sync/quickstart.md

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US6 → release checks. US4 and US5 each require US2 and can proceed independently with seeded state changes or eligible branches. Finish both before final validation. US6 migration can start after US1, but full replay acceptance requires US3. Keep legacy workspaces gated until US6.

Within each phase write the listed tests first, then implement in order except adjacent [P] batches. Generate every schema increment with pinned `uv run python manage.py makemigrations db -n <name>`, register models and include generated apps/api/migrations_lockfile.txt. Serialize migrations and shared route edits.

## Parallel examples by user story

- US1 can run T011 and T012 together before implementation.
- US2 can run T027 and T028 together before implementation.
- US3 can run T036 and T037 together before implementation.
- US6 can run T044 and T045 together before implementation.
- US4 can run T052 and T053 together before implementation.
- US5 can run T059 and T060 together before implementation.

## Implementation Strategy

Deliver US1 first in an empty gated workspace with verified receipt and seeded unlink checks. Validate live history in US2, enable rules in US3 and prove recovery in US6 before expanding access. Stage each P2 capability separately. Run each independent test before advancing. Defer irreversible legacy removal to the reconciled 1.17 release.
