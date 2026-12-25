# Tasks: Git Sync for GitHub and GitLab

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [persistence](data-model.md), [interfaces](contracts/git-sync.md) and [acceptance runs](quickstart.md).

## Format and path conventions

Paths start at the repository root. Proposed modules include their imports and registration in existing entry points. [P] denotes independent work within the indicated wave. Use COPYRIGHT.txt on new Python and TypeScript files. Include adjacent Vitest coverage for UI logic and localize each screen through the translate workflow in packages/i18n/src/locales/en/integration.json and all corresponding locales.

Field citations use the record column of data-model.md with spaces removed and descriptive fields in snake_case. ProjectPolicyAndLink, DeliveryAndAttempt and LegacyMapping correspond to the combined rows. Apply the opening UUID, timestamp, workspace index and historical FK rules to every model. Generate each schema change with the pinned uv run python manage.py makemigrations db -n command and a distinct descriptive name from apps/api. Include generated files in apps/api/plane/db/migrations/ and apps/api/migrations_lockfile.txt together.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Verify pinned uv and existing requests, PyJWT and cryptography in apps/api/pyproject.toml and initialize apps/api/plane/git_sync/__init__.py with provider and error interfaces
- [X] T002 [P] Define strict shared session and v1 DTOs from contracts/git-sync.md in packages/types/src/git-sync.ts and expose them through packages/types/package.json

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T003 Define core tenancy, live uniqueness, protected relations and lifecycle constraints in apps/api/plane/db/models/integration/git_sync.py per data-model.md — `WorkspacePolicy.workspace`, `WorkspacePolicy.beta_flag`, `WorkspacePolicy.comments_enabled`, `WorkspacePolicy.state_selectors`, `WorkspacePolicy.bot_user`, `Connection.workspace`, `Connection.creator`, `Connection.owner`, `Connection.provider`, `Connection.canonical_base_url`, `Connection.account_id`, `Connection.account_name`, `Connection.installation_or_group_id`, `Connection.auth_kind`, `Connection.encrypted_credentials`, `Connection.ca`, `Connection.hook_secret`, `Connection.key_version`, `Connection.opaque_hook_id`, `Connection.last_sync`, `Connection.status`, `Repository.provider`, `Repository.normalized_host_base_path`, `Repository.external_id`, `Repository.path`, `Repository.visibility`, `Repository.url`, `Repository.default_branch`, `ProjectPolicyAndLink.project`, `ProjectPolicyAndLink.repository`, `ProjectPolicyAndLink.workspace`, `ProjectPolicyAndLink.connection`, `ProjectPolicyAndLink.creator`, `ProjectPolicyAndLink.generation`, `ProjectPolicyAndLink.linked_at`, `ProjectPolicyAndLink.unlinked_at`, `ProjectPolicyAndLink.state_fks`
- [X] T004 Add durable inbox, scoped attempts and recoverable effect ledger with composite constraints and indexes in apps/api/plane/db/models/integration/git_sync.py, export through apps/api/plane/db/models/integration/__init__.py and generate the core migration per data-model.md — `DeliveryAndAttempt.receiver`, `DeliveryAndAttempt.provider_delivery_id`, `DeliveryAndAttempt.workspace`, `DeliveryAndAttempt.repository`, `DeliveryAndAttempt.event`, `DeliveryAndAttempt.received_time`, `DeliveryAndAttempt.encrypted_replay_body`, `DeliveryAndAttempt.sanitized_projection`, `DeliveryAndAttempt.status`, `DeliveryAndAttempt.expiry`, `DeliveryAndAttempt.link_ids`, `DeliveryAndAttempt.timings`, `DeliveryAndAttempt.safe_http_fields`, `DeliveryAndAttempt.errors`, `Effect.semantic_event`, `Effect.workspace`, `Effect.target`, `Effect.operation`, `Effect.link_generation`, `Effect.item`, `Effect.provider_revision`, `Effect.notification_recipient`, `Effect.status`
- [X] T005 [P] Implement fail-closed versioned Fernet encryption, rotation and connection-bound decryption in apps/api/plane/git_sync/secrets.py
- [X] T006 [P] Implement shared tenant and relationship validation, role checks, item visibility reuse from apps/api/plane/app/views/issue/base.py and edit checks in apps/api/plane/git_sync/access.py
- [X] T007 [P] Implement UTC Cloud beta opt-in from 2027-03-15, GA from 2027-05-03, self-managed 1.16 defaults and rollback switches in apps/api/plane/git_sync/availability.py allowing beta enrollment before feature access
- [X] T008 [P] Build recursive sanitization for credentials, echoes, headers and URLs before excerpt truncation in apps/api/plane/git_sync/redaction.py and suppress payload tracing and breadcrumbs in provider and hook paths
- [X] T009 Implement scoped requests transport in apps/api/plane/git_sync/transport.py with research.md redirect and private egress rules, per-connection CA/cache, Redis rolling 50 calls/s including retries, 5000-result cap, 15/30s timeouts, deferred hinted or jittered bounded retries for 429/5xx and sanitized attempt persistence
- [X] T010 Implement atomic claim, stale recovery, generation and permission rechecks, terminal outcomes and durable deduplication beyond retention in apps/api/plane/git_sync/effects.py

## Phase 3: User Story 1 - Connect a code host and link projects (P1)

**Goal** — Establish workspace and personal access with verified repository selection.

**Independent test** — Run quickstart.md §1 and link a private repository to two projects. Verify wrong-token diagnostics, one-time handoff and owner-only replacement.

### Tests

- [X] T011 [P] [US1] Cover instance, OAuth, session and v1 link contracts, role matrix, rollout dates and duplicate/conflict responses in apps/api/plane/tests/contract/test_git_sync_settings.py
- [X] T012 [P] [US1] Exercise both provider fixtures, CA isolation, redirects, sentinel secrets, probe failures, rate windows, paging and retry exhaustion in apps/api/plane/tests/unit/test_git_sync_providers.py

### Implementation

- [X] T013 [P] [US1] Add encrypted shared App and OAuth settings with configured flags only in apps/api/plane/license/git_sync.py and wire instance forms in apps/admin/components/git-sync/settings.tsx
- [X] T014 [P] [US1] Implement github.com installation tokens, enterprise app credentials, metadata and installation probes, repository discovery and personal hook coverage in apps/api/plane/git_sync/github.py
- [X] T015 [P] [US1] Implement hosted and private GitLab group/personal tokens, version and group probes, repository search and group then project hook registration in apps/api/plane/git_sync/gitlab.py
- [X] T016 [US1] Implement connection lifecycle, HTTP warning acknowledgment, independent timed probes, verified activation, manual fallback, enterprise secret precedence, expiry with recovery owner, removal and first-connection bot creation in apps/api/plane/git_sync/connections.py
- [X] T017 [US1] Implement provider OAuth start and callback with single-use expiring member/workspace/host state, identity and listing checks and owner-bound access in apps/api/plane/git_sync/oauth.py
- [X] T018 [US1] Implement verified multi-link creation, bot membership, generation changes, unlink freeze callback and safe conflict handling in apps/api/plane/git_sync/links.py
- [X] T019 [US1] Expose session connection CRUD, tests, OAuth, repository search, beta policy and link mutations in apps/api/plane/app/views/git_sync.py and apps/api/plane/app/urls/git_sync.py with safe errors and no-store one-time handoff
- [X] T020 [US1] Share link list/create serializers in apps/api/plane/git_sync/serializers.py and mount documented session and token routes with schema in apps/api/plane/api/views/git_sync.py and apps/api/plane/api/urls/git_sync.py
- [X] T021 [US1] Build typed settings client and MobX actions in apps/web/services/git-sync.service.ts and apps/web/store/git-sync.store.ts
- [X] T022 [P] [US1] Mount workspace integration settings with beta, member list, admin setup, check excerpts, manual instructions and recovery controls in apps/web/components/git-sync/connections.tsx
- [X] T023 [P] [US1] Mount sharing disclosure, authorization and owner controls under Profile Connections in apps/web/components/git-sync/personal.tsx
- [X] T024 [P] [US1] Mount project connection picker, repository search, multiple links and unlink confirmation in apps/web/components/git-sync/links.tsx

## Phase 4: User Story 2 - Follow development across projects (P1)

**Goal** — Deliver authenticated events to live, visibility-scoped panels.

**Independent test** — Run quickstart.md §§2–3 with mappings off. Check two projects, fork CI, newest 20 of 21 commits, guest parity and frozen history.

### Tests

- [X] T025 [P] [US2] Cover both receiver contracts, invalid authentication, persistence failure, duplicate races and session/v1 visibility in apps/api/plane/tests/contract/test_git_sync_events.py
- [X] T026 [P] [US2] Cover complete keys, edit removal, repeated closing intent, workspace isolation, truncated pushes, stale CI and unlink/relink races in apps/api/plane/tests/unit/test_git_sync_discovery.py

### Implementation

- [X] T027 [US2] Add indexed activity and reference models in apps/api/plane/db/models/integration/git_sync.py and generate the history migration per data-model.md — `DevelopmentActivity.workspace`, `DevelopmentActivity.repository`, `DevelopmentActivity.kind`, `DevelopmentActivity.external_key`, `DevelopmentActivity.url`, `DevelopmentActivity.author`, `DevelopmentActivity.title`, `DevelopmentActivity.draft`, `DevelopmentActivity.lifecycle`, `DevelopmentActivity.head_sha`, `DevelopmentActivity.ci_status`, `DevelopmentActivity.provider_revision`, `DevelopmentActivity.time`, `Reference.activity`, `Reference.issue`, `Reference.source_set`, `Reference.closing_sources`, `Reference.active`, `Reference.event_time`, `Reference.frozen_snapshot`, `Reference.generation`, `Reference.commit_time`, `Reference.sha`
- [X] T028 [P] [US2] Mount shared and dedicated receivers in apps/api/plane/app/urls/git_sync.py and apps/api/plane/git_sync/hooks.py with raw signature or constant-time token checks, installation and scope binding, stable delivery IDs or fingerprint, encrypted atomic acceptance and contract status codes within one second
- [X] T029 [P] [US2] Normalize both providers’ branch, push, fork target, PR lifecycle and head check events and reconcile incomplete data with original access in apps/api/plane/git_sync/events.py
- [X] T030 [P] [US2] Parse bounded case-insensitive pairs and all FR-013 keywords across sources, bulk resolve workspace items and union intent in apps/api/plane/git_sync/references.py
- [X] T031 [US2] Implement revision-aware activity upserts, source replacement, head CI updates and project-specific immutable unlink snapshots in apps/api/plane/git_sync/history.py and bind apps/api/plane/git_sync/links.py to freeze before unlink
- [X] T032 [US2] Dispatch after commit with beat sweep in apps/api/plane/bgtasks/git_sync.py and apps/api/plane/celery.py, fan out once per eligible generation, deduplicate workspace discovery, honor explicit unlink, record attempts and last sync and pause on rollback
- [X] T033 [US2] Expose identical authorized development reads, frozen projections and deterministic newest commits through apps/api/plane/app/views/git_sync.py and apps/api/plane/api/views/git_sync.py with routes, schema and conditional responses
- [X] T034 [US2] Mount linked branch, draft, lifecycle, author, build and commit details in apps/web/components/git-sync/development.tsx with visible-only two-second conditional refresh via apps/web/store/git-sync.store.ts

## Phase 5: User Story 3 - Keep states and attribution accurate (P1)

**Goal** — Apply project rules once with correct cycle credit.

**Independent test** — Run quickstart.md §4. Replay fork open and merge, compare outsider and merger credit, late events, notification counts and default versus feature pushes.

### Tests

- [X] T035 [P] [US3] Cover workspace, project and link mapping PATCH contracts, invalid states and default resolution in apps/api/plane/tests/contract/test_git_sync_policy.py
- [X] T036 [P] [US3] Exercise all five events, reopen cycles, keyword variants, attribution ambiguity, concurrent replay, Completed protection and cycle credit in apps/api/plane/tests/integration/test_git_sync_transitions.py

### Implementation

- [X] T037 [P] [US3] Resolve active host-account then normalized email matches by responsible event actor with bot fallback per data-model.md in apps/api/plane/git_sync/actors.py
- [X] T038 [P] [US3] Implement unset defaults, unique state group/name copying on link, independent overrides, deleted-state warnings and never-linked project fallback in apps/api/plane/git_sync/policy.py and mount policy routes in apps/api/plane/app/views/git_sync.py
- [X] T039 [US3] Wire five nullable event selectors and warnings into workspace and project settings and individual links in apps/web/components/git-sync/mappings.tsx
- [X] T040 [US3] Implement locked ordered transitions in apps/api/plane/git_sync/transitions.py and connect apps/api/plane/bgtasks/git_sync.py to handle draft open, ready, branch creation, unmerged close, ordinary and closing merges and keyword default pushes. Skip stale, equal, unmapped or Completed moves and atomically save Issue, IssueDetailSerializer snapshot and activity intent
- [X] T041 [US3] Propagate durable effect IDs, credited actor, Git Sync source URL and Plane navigation through issue_activity and model_activity via apps/api/plane/bgtasks/git_sync_activity.py and deduplicate recipient notifications while preserving cycle attribution

## Phase 6: User Story 6 - Preserve and troubleshoot integrations (P1)

**Goal** — Recover legacy associations and replay scoped failures.

**Independent test** — Run quickstart.md §6 with interrupted import and two visits. Verify project isolation, retained replay without repeated effects and expiry at day 30.

### Tests

- [X] T042 [P] [US6] Cover list/detail redaction, project isolation, workspace-only replay, 202 and expired 410 in apps/api/plane/tests/contract/test_git_sync_logs.py
- [X] T043 [P] [US6] Exercise interrupted imports, repeated visits, association parity, rollback and credential provenance in apps/api/plane/tests/integration/test_git_sync_legacy.py

### Implementation

- [X] T044 [US6] Add source mapping and recovery constraints in apps/api/plane/db/models/integration/git_sync.py and generate the legacy migration per data-model.md — `LegacyMapping.workspace`, `LegacyMapping.source_model`, `LegacyMapping.source_id`, `LegacyMapping.target_id`, `LegacyMapping.checksum`, `LegacyMapping.outcome`, `LegacyMapping.reason`
- [X] T045 [P] [US6] Implement workspace-locked first-visit upserts for WorkspaceIntegration and GithubRepositorySync, verified provider fields only, recoverable failures and separate GithubIssueSync and GithubCommentSync preservation in apps/api/plane/git_sync/legacy.py
- [X] T046 [P] [US6] Implement scoped inbound and outbound log projections, original-link replay through current authorization and effect checks, and scheduled 30-day cleanup excluding effect keys in apps/api/plane/git_sync/logs.py and apps/api/plane/celery.py
- [X] T047 [US6] Wire first settings load, log list/detail and replay routes and legacy mutation denial in apps/api/plane/app/views/git_sync.py and apps/api/plane/app/urls/git_sync.py
- [X] T048 [US6] Mount filtered attempt details, recovery and replay outcomes in apps/web/components/git-sync/logs.tsx and wire read-only legacy banner through 1.17 cutover in apps/web/components/git-sync/connections.tsx
- [X] T049 [US6] Build restartable fleet reconciliation by source IDs, counts, checksums and relationships in apps/api/plane/db/management/commands/reconcile_git_sync.py with nonzero exit on missing or duplicate records and no destructive retirement

## Phase 7: User Story 4 - Review work in the code host (P2)

**Goal** — Maintain one current summary per workspace and PR.

**Independent test** — Run the summary portion of quickstart.md §5. Verify five-second coalescing, eleven-item expansion, removal and restoration under the same ID and disabled queued writes.

### Tests

- [X] T050 [P] [US4] Cover GitHub comments and GitLab notes contracts, uncertain creates, replay, concurrent edits and opt-out in apps/api/plane/tests/contract/test_git_sync_comments.py
- [X] T051 [P] [US4] Cover escaping, all displayed fields, collapse threshold, frozen exclusion and empty summaries in apps/api/plane/tests/unit/test_git_sync_summary.py

### Implementation

- [X] T052 [US4] Persist publication identity and scheduling state in apps/api/plane/db/models/integration/git_sync.py and generate the summary migration per data-model.md — `Summary.workspace`, `Summary.pr`, `Summary.originating_connection`, `Summary.remote_id`, `Summary.marker`, `Summary.content_digest`, `Summary.dirty_version`, `Summary.due_time`, `Summary.write_status`
- [X] T053 [P] [US4] Expose admin comment policy and outside-audience disclosure in apps/api/plane/app/views/git_sync.py and apps/web/components/git-sync/connections.tsx
- [X] T054 [P] [US4] Implement escaped current-item rendering, expandable lists and marker-only clearing in apps/api/plane/git_sync/render.py per contracts/git-sync.md
- [X] T055 [US4] Mark affected PRs dirty on reference edits, unlink and all manual, automated and bulk state writes in apps/api/plane/git_sync/summary.py and integrate with the corresponding Issue write paths using a fixed first-change window
- [X] T056 [US4] Schedule serialized flushes in apps/api/plane/bgtasks/git_sync.py and apps/api/plane/celery.py using apps/api/plane/git_sync/comments.py for originating-connection create/edit, policy recheck, digest skip, stable marker recovery, ambiguity hold and dirty-version rescheduling

## Phase 8: User Story 5 - Start work from Plane (P2)

**Goal** — Let editors create branches and drafts through the selected link.

**Independent test** — Run the action portion of quickstart.md §5. Verify web-123-fix-login-redirect from default tip, push a change, open a WEB-123 draft, retry branch creation and deny guests.

### Tests

- [X] T057 [P] [US5] Cover branch and draft session contracts, link isolation, denied edits, stale targets and conflict guidance in apps/api/plane/tests/contract/test_git_sync_actions.py
- [X] T058 [P] [US5] Test unique versus multiple targets, one-click behavior and error links in apps/web/components/git-sync/actions.test.tsx

### Implementation

- [X] T059 [US5] Implement provider branch and draft operations in apps/api/plane/git_sync/actions.py with selected credentials, active project link and edit rechecks, fixed slug, default tip/base, identifier title, no overwrite and safe uncertain retry handling
- [X] T060 [US5] Mount branch and draft POST routes in apps/api/plane/app/urls/git_sync.py and apps/api/plane/app/views/git_sync.py returning created URLs or actionable existing, missing-source, no-diff and permission outcomes
- [X] T061 [US5] Integrate editor-only one-click actions, ambiguous target selection and error guidance in apps/web/components/git-sync/actions.tsx and apps/web/components/git-sync/development.tsx via apps/web/store/git-sync.store.ts

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T062 [P] Instrument active connections, distinct repositories, referenced versus all observed PRs, weekly transitions and successful edits per PR in apps/api/plane/git_sync/metrics.py and verify fixture totals
- [X] T063 [P] Instrument first-visible panel probes in apps/web/components/git-sync/development.tsx and apps/api/plane/git_sync/latency.py with provider event and receipt timestamps, separate lag and per-provider median/p95 without sensitive data
- [ ] T064 Run specs/001-git-sync/quickstart.md acceptance and automated checks plus adjacent Vitest suites, verify SC-001–006 including sub-5s median, sub-30s p95 and zero leaks or duplicate effects, then tear down disposable stacks
- [ ] T065 Exercise rollback preserving originals, inbox and mappings and run apps/api/plane/db/management/commands/reconcile_git_sync.py against authorized fleet data. Require all 214 reports with zero loss before legacy retirement

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3. US2 also unlocks US6 and US4 independently. US5 needs US1 and the US2 panel. Complete P1 stories before delivering P2, then run Phase 9 after all six. US6 can validate replay with discovery alone. Repeat replay with transitions and comments during final acceptance.

Within each story, write the listed tests first, implement in ID order except for parallel waves, then run the independent test before moving on. Serialize generated migrations, shared route registration and locale merges. Wire availability and rollback checks into every new entry point and worker.

### Parallel opportunities

Run T001 with T002, then T005–T008 after T004. T062 and T063 can run together after US5.

## Parallel Example: User Story 1

Run T011 and T012 together, then T013–T015 together. Split T022–T024 after T021.

## Parallel Example: User Story 2

Pair T025 with T026. After T027 split receivers, normalization and parsing across T028–T030.

## Parallel Example: User Story 3

Pair T035 with T036, then T037 with T038.

## Parallel Example: User Story 6

Pair T042 with T043. After T044 run T045 and T046 together.

## Parallel Example: User Story 4

Pair T050 with T051. After T052 split policy and rendering across T053 and T054.

## Parallel Example: User Story 5

Run T057 and T058 together before T059.

## Implementation Strategy

Use T001–T024 as the connection and linking MVP in a disposable workspace. Add discovery before enabling automation. Verify recovery and migration before existing customer rollout. Then deliver summaries and editor actions separately. Use the parallel waves above for independent files and rerun earlier acceptance scenarios after each increment. Keep legacy originals until fleet reconciliation succeeds.

## Implementation validation

The deployment supplies versioned Fernet keys through GIT_SYNC_KEYS, a public ingress address through GIT_SYNC_PUBLIC_URL and an isolated proxy for private provider traffic through GIT_SYNC_EGRESS_PROXY. Hosted personal OAuth uses the shared provider registrations. Legacy records without verified access keep their source associations and require reauthorization.

- T064 remains open for live GitHub and GitLab acceptance and event-to-panel latency measurement. Local tests use provider fixtures. Production web and admin builds passed. The disposable PostgreSQL database applied all five Git Sync migrations, and Django reported no migration drift.
- T065 remains open for the authorized fleet. The reconciliation command returned a nonzero result for zero eligible workspaces on the disposable database. No legacy records were retired.
