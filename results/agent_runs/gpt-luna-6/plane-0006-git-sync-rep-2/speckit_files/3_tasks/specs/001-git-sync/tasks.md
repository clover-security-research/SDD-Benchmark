---

description: "Task list for Git Sync implementation"
---

# Tasks: Git Sync

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Backend unit and contract test tasks are included because repository guidance requires unit tests for features and the quickstart defines API contract validation.

**Organization**: Tasks are grouped by user story so each increment can be implemented and reviewed against its independent test criteria.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it edits a distinct file and has no incomplete task dependency
- **[Story]**: User story served by the task (US1–US6)
- Every task names the implementation or test file it changes

## Path Conventions

- Backend: `apps/api/plane/`
- Frontend: `apps/web/`
- Shared client types: `packages/types/src/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the planned provider adapter and shared client type entry points in the existing projects.

- [ ] T001 [P] Create the Git Sync provider adapter package in `apps/api/plane/utils/integrations/git_sync/__init__.py` with the repository copyright header.
- [ ] T002 [P] Add shared Git Sync provider, connection, repository, activity, and delivery response types in `packages/types/src/integration.ts` with the repository copyright header.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence, migrations, provider safety primitives, and route registration required before story implementation.

**⚠️ CRITICAL**: Complete this phase before starting any user story.

- [ ] T003 Implement `ProviderConnection` in `apps/api/plane/db/models/integration/git_sync.py` using every field definition in `data-model.md` for `ProviderConnection.id`, `ProviderConnection.workspace`, `ProviderConnection.provider`, `ProviderConnection.scope`, `ProviderConnection.owner`, `ProviderConnection.created_by`, `ProviderConnection.account_id`, `ProviderConnection.account_login`, `ProviderConnection.account_name`, `ProviderConnection.base_url`, `ProviderConnection.credential_ciphertext`, `ProviderConnection.certificate_bundle`, `ProviderConnection.status`, `ProviderConnection.last_verified_at`, `ProviderConnection.webhook_secret_ciphertext`, and `ProviderConnection.webhook_secret_created_at`, including the active-connection uniqueness rule.
- [ ] T004 Implement `GitRepository` and `ProjectRepositoryLink` in `apps/api/plane/db/models/integration/git_sync.py` using every field definition in `data-model.md` for `GitRepository.id`, `GitRepository.workspace`, `GitRepository.provider`, `GitRepository.host`, `GitRepository.provider_repository_id`, `GitRepository.owner_path`, `GitRepository.repository_path`, `GitRepository.name`, `GitRepository.web_url`, `GitRepository.default_branch`, `GitRepository.visibility`, `GitRepository.last_synced_at`, `ProjectRepositoryLink.id`, `ProjectRepositoryLink.project`, `ProjectRepositoryLink.repository`, `ProjectRepositoryLink.connection`, `ProjectRepositoryLink.linked_by`, `ProjectRepositoryLink.linked_at`, `ProjectRepositoryLink.unlinked_at`, `ProjectRepositoryLink.event_state_mappings`, and `ProjectRepositoryLink.closing_keywords`, including repository identity and active-link uniqueness rules.
- [ ] T005 Implement `DevelopmentRecord` and `WorkItemReference` in `apps/api/plane/db/models/integration/git_sync.py` using every field definition in `data-model.md` for `DevelopmentRecord.id`, `DevelopmentRecord.repository`, `DevelopmentRecord.kind`, `DevelopmentRecord.provider_object_id`, `DevelopmentRecord.head_ref`, `DevelopmentRecord.base_ref`, `DevelopmentRecord.title`, `DevelopmentRecord.description`, `DevelopmentRecord.message`, `DevelopmentRecord.url`, `DevelopmentRecord.author_provider_id`, `DevelopmentRecord.author_login`, `DevelopmentRecord.author_email`, `DevelopmentRecord.state`, `DevelopmentRecord.is_draft`, `DevelopmentRecord.ci_status`, `DevelopmentRecord.provider_updated_at`, `DevelopmentRecord.observed_at`, `DevelopmentRecord.summary_comment_id`, `DevelopmentRecord.summary_comment_connection_id`, `DevelopmentRecord.unlinked_cleanup_at`, `WorkItemReference.id`, `WorkItemReference.development_record`, `WorkItemReference.issue`, `WorkItemReference.source_text`, `WorkItemReference.source_field`, `WorkItemReference.closing_intent`, `WorkItemReference.first_seen_at`, and `WorkItemReference.last_seen_at`, including unique record/reference rules, draft filtering, and the 20-commit response cap.
- [ ] T006 Implement `SyncDelivery`, `SyncAttempt`, `WorkspaceGitSyncSettings`, and `GitSyncBot` in `apps/api/plane/db/models/integration/git_sync.py` using `data-model.md` definitions for `SyncDelivery.workspace`, `SyncDelivery.connection`, `SyncDelivery.provider`, `SyncDelivery.host`, `SyncDelivery.provider_delivery_id`, `SyncDelivery.event_type`, `SyncDelivery.received_at`, `SyncDelivery.payload`, `SyncDelivery.status`, `SyncDelivery.replay_count`, `SyncDelivery.processed_at`, `SyncDelivery.error_category`, `SyncAttempt.attempt_number`, `SyncAttempt.started_at`, `SyncAttempt.finished_at`, `SyncAttempt.outcome`, `SyncAttempt.provider_http_status`, `SyncAttempt.safe_error_code`, `SyncAttempt.safe_error_message`, `SyncAttempt.diagnostic_excerpt`, `SyncAttempt.replay_actor`, `SyncAttempt.request_correlation_id`, `WorkspaceGitSyncSettings.workspace`, and `WorkspaceGitSyncSettings.summary_comments_enabled`, including delivery uniqueness, the 2 KB excerpt limit, 30-day retention, and the new-workspace default.
- [ ] T007 Register Git Sync models in `apps/api/plane/db/models/integration/__init__.py` and generate `apps/api/plane/db/migrations/0126_git_sync_models.py` with the project migration command; commit the generated `apps/api/migrations_lockfile.txt` update.
- [ ] T008 [P] Implement validated HTTPS host handling, per-connection CA configuration, secret encryption access, same-host redirect checks, and redacted 2 KB diagnostics in `apps/api/plane/utils/integrations/git_sync/security.py`.
- [ ] T009 Register authenticated Git Sync API routes in `apps/api/plane/app/urls/git_sync.py` and include them from `apps/api/plane/app/urls/api.py`; register the provider ingress route in `apps/api/plane/app/urls/webhook.py`.

**Checkpoint**: Shared schema and route foundations are ready; stories can begin.

---

## Phase 3: User Story 1 - Connect a Git provider and link repositories (Priority: P1) 🎯 MVP

**Goal**: Workspace admins can connect supported providers and project admins can link a provider repository to one or more projects.

**Independent Test**: Create and test a GitHub or GitLab connection, browse its accessible repositories, link one repository to two projects, then unlink one project and confirm the other link remains active.

### Tests for User Story 1

- [ ] T010 [P] [US1] Add unit coverage for provider connection validation, secret redaction, and provider test diagnostics in `apps/api/plane/tests/unit/utils/test_git_sync_connections.py`.
- [ ] T011 [P] [US1] Add API contract coverage for connection authorization, repository access validation, multi-project links, and unlink history retention in `apps/api/plane/tests/contract/api/test_git_sync_repositories.py`.

### Implementation for User Story 1

- [ ] T012 [US1] Implement redacted connection serializers and workspace-admin connection list, create, test, and webhook-secret rotation endpoints, including self-managed HTTPS address and optional CA bundle handling, in `apps/api/plane/app/serializers/git_sync.py` and `apps/api/plane/app/views/integration/git_sync_connections.py`.
- [ ] T013 [US1] Implement provider repository browsing and project link, list, update, and soft-unlink endpoints with project-admin authorization and authorized automation-token scopes in `apps/api/plane/app/views/integration/git_sync_repositories.py`.
- [ ] T014 [P] [US1] Add typed connection, provider-test, repository-browse, and project-link requests to `apps/web/services/integrations/git-sync.service.ts`.
- [ ] T015 [P] [US1] Build workspace provider connection management and safe connection diagnostics in `apps/web/components/integration/git-sync/connections.tsx`.
- [ ] T016 [US1] Build project repository browsing, link selection, link status, and unlink controls in `apps/web/components/integration/git-sync/repositories.tsx`.

**Checkpoint**: An admin can connect a provider and link a shared repository to multiple projects without changing Plane host configuration.

---

## Phase 4: User Story 2 - See code activity on a work item (Priority: P1)

**Goal**: Provider events create deduplicated branch, PR/MR, and commit activity that resolves case-insensitive work-item references across the workspace and obeys item visibility.

**Independent Test**: Deliver branch, PR/MR, and commit events containing valid identifiers to a linked repository; confirm activity appears on the correct items within 30 seconds, duplicate delivery has no duplicate effect, and a restricted guest cannot fetch hidden item activity.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add webhook contract cases for valid/invalid signatures, duplicate delivery IDs, event normalization, and prompt enqueue responses in `apps/api/plane/tests/contract/api/test_git_sync_webhooks.py`.
- [ ] T018 [P] [US2] Add unit coverage for case-insensitive, cross-project identifier resolution and duplicate reference handling in `apps/api/plane/tests/unit/utils/test_git_sync_references.py`.
- [ ] T019 [P] [US2] Add Development API contract coverage for visibility, draft filtering, provider links, and the recent-commit limit in `apps/api/plane/tests/contract/api/test_git_sync_development.py`.

### Implementation for User Story 2

- [ ] T020 [US2] Implement provider-specific webhook signature verification, bounded request validation, durable receipt creation, and Celery enqueueing in `apps/api/plane/app/views/webhook/git_sync.py` and `apps/api/plane/utils/integrations/git_sync/webhooks.py`.
- [ ] T021 [P] [US2] Normalize GitHub and GitLab branch, PR/MR, push, commit, and CI events behind provider adapters in `apps/api/plane/utils/integrations/git_sync/providers.py`.
- [ ] T022 [US2] Implement idempotent delivery processing, development record upserts, and workspace-wide reference resolution in `apps/api/plane/bgtasks/git_sync_task.py` and `apps/api/plane/utils/integrations/git_sync/references.py`.
- [ ] T023 [US2] Implement item-authorized Development panel serialization for branches, non-draft PRs/MRs, CI state, and up to 20 recent commits in `apps/api/plane/app/views/integration/git_sync_development.py`.
- [ ] T024 [US2] Add typed Development panel requests and responses in `apps/web/services/integrations/git-sync.service.ts`.
- [ ] T025 [US2] Build the work-item Development panel with provider links, PR/MR details, CI state, recent commits, and an include-drafts option in `apps/web/components/issues/issue-detail/development-panel.tsx`.

**Checkpoint**: Linked provider events appear once on visible matching work items, with server-side access enforcement.

---

## Phase 5: User Story 3 - Move work items with development progress (Priority: P1)

**Goal**: Project event mappings and closing keywords update work-item state safely and attribute transitions to a matched member or the workspace Git Sync bot.

**Independent Test**: Configure event mappings, deliver mapped and unmapped events plus merged/default-branch closing references, and verify attribution, duplicate handling, out-of-order handling, and no backward movement from completed states.

### Tests for User Story 3

- [ ] T026 [P] [US3] Add unit cases for mapping lookup, closing keywords, member/email attribution, duplicate transitions, and completed-state protection in `apps/api/plane/tests/unit/bg_tasks/test_git_sync_automation.py`.
- [ ] T027 [P] [US3] Add API contract coverage for project-owned state mapping validation in `apps/api/plane/tests/contract/api/test_git_sync_mappings.py`.

### Implementation for User Story 3

- [ ] T028 [US3] Implement event-to-project-state mapping validation and update handling for linked repositories in `apps/api/plane/app/views/integration/git_sync_repositories.py`.
- [ ] T029 [US3] Implement event automation, closing-keyword transitions, personal-identity/email attribution, completed-state protection, and activity-task integration in `apps/api/plane/bgtasks/git_sync_task.py`.
- [ ] T030 [US3] Add project repository event mapping and closing-keyword controls to `apps/web/components/integration/git-sync/repositories.tsx`.

**Checkpoint**: Configured Git events create one correctly attributed activity transition and never move completed work backwards.

---

## Phase 6: User Story 4 - Give reviewers work-item context on a PR/MR (Priority: P2)

**Goal**: Each referenced PR/MR has one current summary comment containing the linked work items' required Plane context.

**Independent Test**: Enable comments, process a PR/MR referencing work items, change a reference or item state, and confirm the same provider comment updates in place; disable comments and confirm no further comment writes occur.

### Tests for User Story 4

- [ ] T031 [P] [US4] Add unit and provider contract coverage for summary formatting, one-comment updates, disabled comments, and more-than-10-item collapsible output in `apps/api/plane/tests/contract/api/test_git_sync_summary_comments.py`.

### Implementation for User Story 4

- [ ] T032 [US4] Implement summary payload rendering and idempotent create/update using the project link's selected provider connection in `apps/api/plane/bgtasks/git_sync_comments_task.py`.
- [ ] T033 [US4] Trigger summary refresh when PR/MR references or referenced item state change in `apps/api/plane/bgtasks/git_sync_task.py`.
- [ ] T034 [US4] Implement workspace-admin summary-comment preference read/update using `WorkspaceGitSyncSettings` in `apps/api/plane/app/views/integration/git_sync_settings.py`.
- [ ] T035 [US4] Add the summary-comment preference control and explanatory state to `apps/web/components/integration/git-sync/settings.tsx`.

**Checkpoint**: Reviewers see a current, single summary comment, and workspace admins can disable its maintenance.

---

## Phase 7: User Story 5 - Start development from a work item (Priority: P2)

**Goal**: Members who can edit an item can create a default-branch-based feature branch and open a draft PR/MR through the connection selected by the repository link.

**Independent Test**: Create a branch and draft PR/MR from an editable item and verify branch naming, default-branch base, title identifier, selected connection, and denial for a member without edit permission.

### Tests for User Story 5

- [ ] T036 [P] [US5] Add API contract cases for item edit authorization, selected-connection use, idempotency, and provider permission errors in `apps/api/plane/tests/contract/api/test_git_sync_actions.py`.

### Implementation for User Story 5

- [ ] T037 [US5] Implement branch creation from the repository default branch using the item identifier and title slug in `apps/api/plane/app/views/integration/git_sync_actions.py` and `apps/api/plane/utils/integrations/git_sync/actions.py`.
- [ ] T038 [US5] Implement draft PR/MR creation from an existing item branch with the identifier in its title in `apps/api/plane/app/views/integration/git_sync_actions.py`.
- [ ] T039 [US5] Add create-branch and open-draft-PR/MR actions with provider error display to `apps/web/components/issues/issue-detail/development-panel.tsx`.

**Checkpoint**: Authorized members can start work from the item while provider permission failures remain clear and safe.

---

## Phase 8: User Story 6 - Manage personal access, diagnose sync, and preserve existing setup (Priority: P2)

**Goal**: Members can connect personal provider accounts, authorized admins can inspect and replay sync attempts, and legacy GitHub links migrate safely on first settings access.

**Independent Test**: Connect a personal account and verify secret-free connection responses; inspect and replay a delivery with role-scoped logs; open legacy settings twice and confirm links migrate once and remain available.

### Tests for User Story 6

- [ ] T040 [P] [US6] Add personal OAuth state, callback, ownership, and credential-redaction contract cases in `apps/api/plane/tests/contract/api/test_git_sync_oauth.py`.
- [ ] T041 [P] [US6] Add sync log authorization, redaction, 30-day retention, and replay contract cases in `apps/api/plane/tests/contract/api/test_git_sync_deliveries.py`.
- [ ] T042 [P] [US6] Add repeat-safe legacy GitHub repository/link migration coverage in `apps/api/plane/tests/unit/db/test_git_sync_legacy_migration.py`.

### Implementation for User Story 6

- [ ] T043 [US6] Implement personal GitHub/GitLab OAuth authorization state, callback, connection ownership, expiry status, and revoke handling in `apps/api/plane/app/views/integration/git_sync_oauth.py`.
- [ ] T044 [US6] Implement workspace- and project-scoped logs for inbound deliveries and outbound provider operations, safe diagnostics, authorized replay, and actor-attributed attempts in `apps/api/plane/app/views/integration/git_sync_deliveries.py` and `apps/api/plane/bgtasks/git_sync_task.py`.
- [ ] T045 [US6] Implement scheduled deletion of expired delivery and attempt diagnostics after 30 days in `apps/api/plane/bgtasks/git_sync_cleanup_task.py`.
- [ ] T046 [US6] Implement transactional, workspace-scoped, idempotent legacy repository/link migration on the first authorized settings request, preserving history and marking links with unrecoverable connections as needing attention, in `apps/api/plane/utils/integrations/git_sync/legacy_migration.py` and `apps/api/plane/app/views/integration/git_sync_settings.py`.
- [ ] T047 [US6] Expose personal connections in the repository connection selector and build the personal connection management flow in `apps/web/components/integration/git-sync/connections.tsx`.
- [ ] T048 [US6] Build role-scoped delivery diagnostics, replay controls, migration status, and read-only legacy integration messaging in `apps/web/components/integration/git-sync/diagnostics.tsx`.

**Checkpoint**: Personal access, safe admin diagnostics, replay, and legacy migration work without disclosing saved secrets or losing existing history.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete API discoverability and validate the designed end-to-end scenarios across stories.

- [ ] T049 Add Git Sync request, response, authorization, and redaction schema annotations in `apps/api/plane/app/serializers/git_sync.py` for the existing drf-spectacular generation path.
- [ ] T050 Run the Git Sync scenarios in `specs/001-git-sync/quickstart.md` and resolve any migration, permissions, provider adapter, or client type gaps found in the implementation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on Setup. T003–T006 build the shared model module in order; T007 depends on those models. T008 can proceed independently after setup. T009 follows the route layout and may proceed alongside the models.
- **User Stories (Phase 3+)**: Start after Phase 2. Implement in priority order where dependencies apply.
- **Polish (Phase 9)**: Depends on completion of all selected stories.

### User Story Dependencies

- **US1 (P1)**: Starts after the foundation; establishes connections and project links.
- **US2 (P1)**: Needs US1 links to receive project activity; provides the development records used by later stories.
- **US3 (P1)**: Uses US1 project links and US2 normalized event processing.
- **US4 (P2)**: Uses US2 PR/MR records and references, plus US3's workspace settings endpoint for the comment preference.
- **US5 (P2)**: Uses US1 repository links and provider connections; can proceed independently of US2 and US3 once US1 is complete.
- **US6 (P2)**: Uses the shared connection, delivery, and settings foundations; repository selection integration depends on US1, while delivery diagnostics and legacy migration can proceed after Phase 2.

### Within Each User Story

- Add the story's contract/unit coverage before implementing the behavior it verifies.
- Complete persistence and provider operations before endpoints; complete endpoints before the corresponding UI.
- Keep item visibility, workspace/project authorization, secret redaction, and idempotency enforced by server-side code.

### Parallel Opportunities

- T001 and T002 are independent setup tasks.
- T008 can be implemented independently from model creation once the adapter package exists; T009 route registration can be prepared alongside the model tasks.
- Within US1, T010 and T011 can be written in parallel; after backend contracts are settled, T014 and T015 can proceed independently.
- Within US2, T017–T019 target separate test files; T021's provider normalization can proceed in parallel with T023's read endpoint after the shared records are available.
- Within US3, T026 and T027 are independent test files; the API mapping controls and automation processor touch separate files.
- US5 can proceed alongside US4 after US1 and US2 dependencies are met. US6 migration and diagnostics work can proceed alongside US5 after the foundation.

---

## Parallel Example: User Story 1

```bash
# Write independent API test suites together:
Task: "Connection validation and diagnostics tests in apps/api/plane/tests/unit/utils/test_git_sync_connections.py"
Task: "Repository link API contract tests in apps/api/plane/tests/contract/api/test_git_sync_repositories.py"

# Once connection API contracts are stable, build separate client surfaces:
Task: "Typed Git Sync requests in apps/web/services/integrations/git-sync.service.ts"
Task: "Workspace connection management in apps/web/components/integration/git-sync/connections.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete US1 connection testing, repository browsing, project linking, and unlinking.
3. Validate provider diagnostics, multi-project links, and secret redaction independently.
4. Use US1 as the first demonstrable increment; US2 is the next required increment for webhook-driven value.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Deliver US1, then US2 and US3 to make code activity visible and state automation useful.
3. Add US4 summary comments and US5 start-work actions after their stated dependencies.
4. Add US6 personal connections, diagnostics/replay, and migration, then run the quickstart scenarios.

### Parallel Team Strategy

1. Complete shared schema and route/security foundations together.
2. After US1 links and US2 event records are stable, assign US3 automation, US4 comments, and US5 actions to separate owners where dependency conditions are met.
3. Develop US6 diagnostics/migration alongside US5; keep shared `git_sync_task.py` edits coordinated between US2, US3, and US4.

---

## Notes

- [P] marks tasks that can usefully run at the same time without editing the same file or depending on unfinished work.
- Each data-model implementation task cites its constrained fields in `data-model.md`; that document remains the canonical definition of field constraints.
- New `.py`, `.ts`, and `.tsx` source files must carry the repository copyright header.
- Keep provider tokens, OAuth codes, webhook secrets/signatures, and credential-bearing headers out of API payloads and diagnostic records.
