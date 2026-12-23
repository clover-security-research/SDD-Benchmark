---

description: "Task list for Git Sync implementation"
---

# Tasks: Git Sync

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/git-sync-api.md`, `quickstart.md`

**Tests**: No separate automated test tasks are included. The specification defines independent acceptance checks, but does not request a test-first workflow. Use the independent test criteria and `quickstart.md` when validating implementation.

**Organization**: Tasks are grouped by the five user stories in `spec.md`; shared setup and gating prerequisites precede them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits distinct files and has no dependency on an incomplete task
- **[Story]**: User story label for story-phase tasks
- Every task names its implementation file path(s)

## Path Conventions

- Backend: `apps/api/plane/`
- Web: `apps/web/`
- Shared types/constants: `packages/types/src/`, `packages/constants/src/`
- Generated Django migrations live in `apps/api/plane/db/migrations/`; migration generation also updates `apps/api/migrations_lockfile.txt`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the planned backend and shared TypeScript entry points used by all stories.

- [x] T001 [P] Create the Git Sync backend integration package entry in `apps/api/plane/integrations/git_sync/__init__.py`.
- [x] T002 [P] Create the shared Git Sync API type module in `packages/types/src/git-sync/index.ts`.
- [x] T003 [P] Define Git Sync API route and feature-flag constants in `packages/constants/src/git-sync.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish workspace availability gating and shared authorization before story endpoints and screens are implemented.

- [x] T004 Add `WorkspaceGitSyncSettings` persistence and workspace availability evaluation for Cloud beta starting 2027-03-15, Cloud GA on 2027-05-03, and self-managed 1.16 default enablement in `apps/api/plane/db/models/integration/git_sync.py` and `apps/api/plane/integrations/git_sync/availability.py`; generate its migration in `apps/api/plane/db/migrations/` and update `apps/api/migrations_lockfile.txt`.
- [x] T005 Implement shared workspace, project, connection-owner, and feature-availability permission helpers in `apps/api/plane/app/permissions/git_sync.py`.
- [x] T006 Implement the typed Git Sync API client base, common URL construction, and response typing in `apps/web/services/git-sync.service.ts` using `packages/types/src/git-sync/index.ts` and `packages/constants/src/git-sync.ts`.

**Checkpoint**: Shared settings, permission checks, and typed API entry points are ready before user-story implementation.

---

## Phase 3: User Story 1 - Connect a code host and link a repository (Priority: P1) 🎯 MVP

**Goal**: Workspace admins can establish and diagnose GitHub/GitLab connections, and project admins can link shared repositories while preserving prior history and legacy data.

**Independent Test**: Connect GitHub.com or GitLab, then connect a self-managed host using its entered base address and optional CA bundle. Test each connection, confirm safe diagnostics and non-returnable credentials, link one repository to two projects, unlink it from one project, and confirm history remains. Inspect logs and replay an inbound event as a workspace admin; verify project admins are scoped to their linked repositories. Confirm legacy records remain reconciled and the old settings page is read-only.

### Implementation for User Story 1

- [x] T007 [US1] Define provider connection, canonical repository, repository-project link, inbound delivery, and sync-log models in `apps/api/plane/db/models/integration/git_sync.py`. Follow `data-model.md` fields and constraints for `ProviderConnection.id`, `ProviderConnection.workspace`, `ProviderConnection.owner_type`, `ProviderConnection.owner_member`, `ProviderConnection.provider`, `ProviderConnection.host_url`, `ProviderConnection.account_id`, `ProviderConnection.account_name`, `ProviderConnection.auth_mode`, `ProviderConnection.credentials_ciphertext`, `ProviderConnection.ca_bundle_ciphertext`, `ProviderConnection.webhook_secret_ciphertext`, `ProviderConnection.webhook_route_key`, `ProviderConnection.status`, `ProviderConnection.capabilities`, `ProviderConnection.last_tested_at`, `ProviderConnection.last_success_at`, `ProviderConnection.created_by`, `ProviderConnection.updated_by`; `CodeRepository.id`, `CodeRepository.workspace`, `CodeRepository.provider`, `CodeRepository.host_url`, `CodeRepository.provider_repository_id`, `CodeRepository.namespace`, `CodeRepository.name`, `CodeRepository.default_branch`, `CodeRepository.visibility`, `CodeRepository.web_url`, `CodeRepository.last_seen_at`; `RepositoryProjectLink.id`, `RepositoryProjectLink.workspace`, `RepositoryProjectLink.project`, `RepositoryProjectLink.repository`, `RepositoryProjectLink.connection`, `RepositoryProjectLink.event_state_map`, `RepositoryProjectLink.linked_by`, `RepositoryProjectLink.linked_at`, `RepositoryProjectLink.unlinked_at`; and `SyncDelivery.id`, `SyncDelivery.workspace`, `SyncDelivery.connection`, `SyncDelivery.repository`, `SyncDelivery.direction`, `SyncDelivery.delivery_id`, `SyncDelivery.event_type`, `SyncDelivery.request_method`, `SyncDelivery.request_url`, `SyncDelivery.request_headers_redacted`, `SyncDelivery.response_headers_redacted`, `SyncDelivery.payload`, `SyncDelivery.response_status`, `SyncDelivery.response_excerpt`, `SyncDelivery.result`, `SyncDelivery.error_code`, `SyncDelivery.error_message`, `SyncDelivery.duration_ms`, `SyncDelivery.created_at`, `SyncDelivery.expires_at` in `data-model.md`.
- [x] T008 [US1] Generate the Git Sync connection, repository, link, and delivery/log schema migration from the models in `apps/api/plane/db/migrations/` and commit the generated update to `apps/api/migrations_lockfile.txt`.
- [x] T009 [P] [US1] Implement encrypted credential access, CA-bundle handling, safe metadata serialization, and secret/header/body redaction in `apps/api/plane/integrations/git_sync/credentials.py` and `apps/api/plane/app/serializers/integration/git_sync.py`.
- [x] T010 [P] [US1] Implement the normalized GitHub and GitLab adapters for account validation, repository discovery, capability checks, provider API calls, TLS configuration, and same-origin redirect rejection in `apps/api/plane/integrations/git_sync/adapters/base.py`, `apps/api/plane/integrations/git_sync/adapters/github.py`, and `apps/api/plane/integrations/git_sync/adapters/gitlab.py`.
- [x] T011 [US1] Implement workspace connection create/list/detail/update/revoke for GitHub.com App installations, customer-registered GitHub Enterprise Server Apps, and GitLab group/personal access tokens; include authorization completion, manual webhook setup fallback, and per-request connection diagnostics in `apps/api/plane/app/views/integration/git_sync_connections.py`; return no saved credentials and cap diagnostic response excerpts at 2 KB.
- [x] T012 [US1] Implement repository discovery, project-link create/list/unlink, and workspace/project/connection consistency checks in `apps/api/plane/app/views/integration/git_sync_repositories.py`; unlink links softly so existing activity history is retained.
- [x] T013 [US1] Implement provider webhook provisioning and signed/token-authenticated ingress that validates raw request bodies, persists/deduplicates deliveries, and enqueues processing after commit in `apps/api/plane/integrations/git_sync/webhooks.py`, `apps/api/plane/app/views/webhook/git_sync.py`, and `apps/api/plane/bgtasks/git_sync_task.py`.
- [x] T014 [US1] Implement 30-day inbound/outbound sync-log list/detail queries, role and repository scoping, redacted request/response diagnostics with bounded response excerpts, and workspace-admin inbound replay in `apps/api/plane/app/views/integration/git_sync_logs.py`.
- [x] T015 [US1] Register the connection, repository, and sync-log API routes from `contracts/git-sync-api.md` in `apps/api/plane/app/urls/git_sync.py` and include them in `apps/api/plane/app/urls/__init__.py`.
- [x] T016 [P] [US1] Build workspace connection setup/list/detail, self-managed host and CA inputs, connection test diagnostics, and sync-log screens in `apps/web/components/git-sync/workspace-connections.tsx`, `apps/web/components/git-sync/connection-diagnostics.tsx`, and `apps/web/components/git-sync/sync-log.tsx`; mount them under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`.
- [x] T017 [P] [US1] Build the project repository picker and linked-repository management screen in `apps/web/components/git-sync/repository-picker.tsx` and mount it under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx`.
- [x] T018 [US1] Implement an additive, restartable legacy GitHub repository and synchronization data migration, preserving source rows and marking credentials that require reauthorization, in the Django migration directory `apps/api/plane/db/migrations/`; update `apps/api/migrations_lockfile.txt` and record reconciliation results in the migration output.
- [x] T019 [US1] Make the legacy GitHub integration settings page read-only and direct administrators to Git Sync in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`.

**Checkpoint**: A workspace admin can connect and diagnose providers, link repositories, inspect/replay allowed logs, and reconcile legacy data without losing history.

---

## Phase 4: User Story 2 - See code activity and automate work-item states (Priority: P1)

**Goal**: Provider activity references work items across the workspace, appears in Development, and triggers safe, idempotent state automation with the correct actor.

**Independent Test**: Deliver branch, pull/merge request, and commit events referencing items in multiple projects, including case-varied identifiers and closing keywords. Confirm linked activity and the latest 20 commits appear with provider links and PR/MR author, state, and CI status. Verify mappings run only through the referenced item's active project link, attribution selects personal identity then matching workspace member then Git Sync bot, Completed items never move out of that group, and duplicate delivery/replay has no duplicate effect.

### Implementation for User Story 2

- [x] T020 [US2] Add normalized development-activity and work-item-reference models in `apps/api/plane/db/models/integration/git_sync.py`. Follow `data-model.md` fields and constraints for `DevelopmentActivity.id`, `DevelopmentActivity.workspace`, `DevelopmentActivity.repository`, `DevelopmentActivity.object_type`, `DevelopmentActivity.provider_object_id`, `DevelopmentActivity.head_ref`, `DevelopmentActivity.base_ref`, `DevelopmentActivity.title`, `DevelopmentActivity.description`, `DevelopmentActivity.web_url`, `DevelopmentActivity.author_provider_id`, `DevelopmentActivity.author_name`, `DevelopmentActivity.author_email`, `DevelopmentActivity.author_member`, `DevelopmentActivity.state`, `DevelopmentActivity.ci_status`, `DevelopmentActivity.occurred_at`, `DevelopmentActivity.updated_at`, `DevelopmentActivity.unlinked_expire_at`; and `WorkItemReference.id`, `WorkItemReference.workspace`, `WorkItemReference.issue`, `WorkItemReference.activity`, `WorkItemReference.source_field`, `WorkItemReference.matched_identifier`, `WorkItemReference.is_closing_reference`, `WorkItemReference.created_at` in `data-model.md`.
- [x] T021 [US2] Generate the DevelopmentActivity and WorkItemReference schema migration in `apps/api/plane/db/migrations/` and commit the generated `apps/api/migrations_lockfile.txt` update.
- [x] T022 [US2] Normalize provider branch, pull/merge request, commit, author, and CI payloads, and parse case-insensitive workspace item identifiers and supported closing keywords with token boundaries in `apps/api/plane/integrations/git_sync/activity.py` and `apps/api/plane/integrations/git_sync/references.py`.
- [x] T023 [US2] Process persisted deliveries idempotently, upsert normalized activity and references, create/reuse the workspace Git Sync bot and match actors by personal connection then workspace-member email then bot, apply only the referenced item's project's active repository mapping, protect Completed-group items, and record issue activity in `apps/api/plane/bgtasks/git_sync_task.py` and `apps/api/plane/integrations/git_sync/automation.py`.
- [x] T024 [P] [US2] Implement project-admin API operations to read and update each independent branch/PR/MR event-to-state mapping in `apps/api/plane/app/views/integration/git_sync_state_mappings.py` and register the route in `apps/api/plane/app/urls/git_sync.py`.
- [x] T025 [P] [US2] Implement the Development endpoint with issue visibility and restricted-guest checks, linked branches and PR/MRs, and at most 20 most-recent commits in `apps/api/plane/app/views/integration/git_sync_development.py`.
- [x] T026 [P] [US2] Build the Development panel for branches, PR/MRs, commits, author/state/CI details, and code-host links in `apps/web/components/git-sync/development-panel.tsx`; mount it in `apps/web/app/(all)/[workspaceSlug]/(projects)/projects/(detail)/[projectId]/issues/(detail)/[issueId]/` and add response types in `packages/types/src/git-sync/index.ts`.
- [x] T027 [P] [US2] Build project event-to-state mapping controls in `apps/web/components/git-sync/state-mappings.tsx` and add them to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/git-sync/page.tsx`.

**Checkpoint**: Valid provider activity is visible and state automation is correctly scoped, attributed, protected, and idempotent.

---

## Phase 5: User Story 3 - Give reviewers Plane context on the pull/merge request (Priority: P2)

**Goal**: Maintain one current Plane-authored summary comment for each eligible pull/merge request.

**Independent Test**: With summaries enabled, process a request referencing multiple items and verify one comment includes identifier, title, state, priority, assignees, and Plane link. Change references and item state and confirm Plane edits the existing comment. Confirm lists over ten items are collapsible and disabling the workspace setting prevents create/update operations.

### Implementation for User Story 3

- [x] T028 [US3] Add the single-comment tracking model and the default-enabled workspace summary setting in `apps/api/plane/db/models/integration/git_sync.py`. Follow `data-model.md` fields and constraints for `SummaryComment.repository`, `SummaryComment.pull_request_activity`, `SummaryComment.provider_comment_id`, `SummaryComment.last_rendered_hash`, and `SummaryComment.last_synced_at` in `data-model.md`.
- [x] T029 [US3] Generate the SummaryComment and workspace summary-setting schema migration in `apps/api/plane/db/migrations/` and update `apps/api/migrations_lockfile.txt`.
- [x] T030 [P] [US3] Render the required Plane work-item context, collapse lists longer than ten items, and create-or-edit the single provider comment by stable provider comment ID in `apps/api/plane/integrations/git_sync/summaries.py` and `apps/api/plane/bgtasks/git_sync_summary_task.py`.
- [x] T031 [US3] Enqueue summary refreshes when request references or referenced issue state/context changes, and skip all writes when workspace summaries are disabled in `apps/api/plane/integrations/git_sync/summaries.py` and `apps/api/plane/bgtasks/git_sync_summary_task.py`.
- [x] T032 [P] [US3] Add workspace-admin summary enable/disable API behavior and the summary setting control in `apps/api/plane/app/views/integration/git_sync_settings.py` and `apps/web/components/git-sync/summary-settings.tsx`; mount the control in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`.

**Checkpoint**: Summary updates remain single-comment, current, collapsible when needed, and controlled by workspace admins.

---

## Phase 6: User Story 4 - Start code work from a Plane item (Priority: P2)

**Goal**: Members who can edit an item can create a repository branch and draft pull/merge request through the selected repository link.

**Independent Test**: From an editable item with a linked repository, create a branch from the repository default branch and verify its `<identifier>-<slugified-title>` name. Open a draft PR/MR from that branch with the identifier in its title and verify provider confirmation and Development-panel visibility. Confirm an item viewer without edit rights cannot invoke either action and selected-link credentials are used.

### Implementation for User Story 4

- [x] T033 [US4] Implement provider-neutral branch creation and draft pull/merge request operations using the repository link's connection, default branch, and generated item identifier/title in `apps/api/plane/integrations/git_sync/actions.py`.
- [x] T034 [US4] Implement branch and draft PR/MR action endpoints with server-side issue edit permission checks, selected-link validation, safe provider errors, and outbound sync-log recording in `apps/api/plane/app/views/integration/git_sync_actions.py`; register both routes in `apps/api/plane/app/urls/git_sync.py`.
- [x] T035 [P] [US4] Add typed branch/PR action methods to `apps/web/services/git-sync.service.ts` and editable-item actions with repository selection in `apps/web/components/git-sync/development-panel.tsx`.

**Checkpoint**: Authorized members can start work from an item, and unauthorized users cannot perform provider writes.

---

## Phase 7: User Story 5 - Connect a personal code-host account for attribution (Priority: P2)

**Goal**: Members can connect and manage their own GitHub/GitLab accounts, make accessible repositories selectable, and receive activity attribution through their provider identity.

**Independent Test**: Connect a personal GitHub or GitLab account from profile settings, link one of its repositories to a project, and generate activity from that provider identity. Confirm repository selection and member attribution. Verify another member cannot view, edit, or remove the personal connection.

### Implementation for User Story 5

- [x] T036 [US5] Implement personal GitHub/GitLab OAuth authorization, one-time state bound to user/workspace/provider, callback completion, safe connection listing, and owner-only revoke in `apps/api/plane/app/views/user/git_sync_connections.py` and `apps/api/plane/integrations/git_sync/oauth.py`; register callback and `/api/users/me/git-sync/connections/` routes in `apps/api/plane/app/urls/git_sync.py`.
- [x] T037 [US5] Build profile settings to authorize, list, and disconnect the current member's personal code-host connections in `apps/web/components/git-sync/personal-connections.tsx` and mount it under `apps/web/app/(all)/settings/profile/[profileTabId]/`.
- [x] T038 [US5] Include repositories discoverable through authorized personal connections in the project repository picker while enforcing owner visibility and project-admin linking permissions in `apps/api/plane/app/views/integration/git_sync_repositories.py` and `apps/web/components/git-sync/repository-picker.tsx`.

**Checkpoint**: Personal credentials remain owner-managed, while eligible projects can use their repositories and provider events attribute to the connected member.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete retention, safe diagnostics, translations, and end-to-end acceptance coverage across the delivered stories.

- [x] T039 Implement batched deletion of sync logs after 30 days and orphaned activity after 90 days, then register the periodic cleanup task in `apps/api/plane/bgtasks/git_sync_cleanup.py` and `apps/api/plane/bgtasks/apps.py`.
- [x] T040 Add user-facing Git Sync strings for all supported locales, using `packages/i18n/src/locales/en/integration.json` as the source and the matching `integration.json` namespace files under each supported locale in `packages/i18n/src/locales/`, then run `pnpm --filter=@plane/i18n sync:check`.
- [x] T041 Validate the implemented connection, activity, summary, action, personal-connection, log/replay, migration, and rollout flows against `specs/001-git-sync/quickstart.md`; record any gaps in `specs/001-git-sync/tasks.md` before closing implementation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the three entry-point files can be created in parallel.
- **Foundational (Phase 2)**: Depends on setup; workspace availability and authorization block all Git Sync API and UI workflows.
- **User Stories (Phase 3+)**: Depend on the foundational phase. Complete the P1 connection/repository story before activity processing; activity processing provides the references and Development surface used by later stories.
- **Polish (Phase 8)**: Depends on the stories selected for delivery; complete retention and locale work before the final quickstart pass.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. No dependency on another feature story; it is the MVP.
- **User Story 2 (P1)**: Starts after User Story 1 because event processing depends on persisted connections, repositories, links, and webhook deliveries.
- **User Story 3 (P2)**: Starts after User Story 2 because summary comments depend on normalized pull/merge request activity and work-item references.
- **User Story 4 (P2)**: Starts after User Story 2 because the independent acceptance flow confirms provider-created activity in the Development panel.
- **User Story 5 (P2)**: Starts after User Story 1 for repository discovery/linking and User Story 2 for personal-identity attribution. Its OAuth/profile work can be developed in parallel with other P2 stories once those shared contracts are stable.

### Within Each User Story

- Complete model changes before generating their schema migrations.
- Implement credential/adapters before provider connection and action endpoints.
- Persist and verify inbound deliveries before asynchronous processing; persist normalized activity before exposing the Development endpoint.
- Implement server-side access checks before exposing UI actions or data.
- Summary refresh must use the normalized references and activity from User Story 2.

### Parallel Opportunities

- Setup tasks T001-T003 edit distinct files and can run in parallel.
- In User Story 1, adapter/credential implementation can proceed independently of the web connection and repository screens once the API contract and typed client are stable; connection and repository UI tasks edit separate components/routes.
- In User Story 2, the Development panel and state-mapping UI can proceed in parallel with their respective backend endpoints after the response shape is agreed.
- In User Story 3, summary rendering and workspace setting UI can proceed in parallel after the tracking model and API shape are defined.
- In User Story 4, frontend actions can proceed in parallel with the provider action/API work after the typed request contract is agreed.
- Personal profile UI can proceed in parallel with the personal OAuth backend after the authorization response contract is defined.

---

## Parallel Example: User Story 1

```text
Task: T009 encrypted credential service and safe serializers
Task: T010 GitHub/GitLab adapter boundary
Task: T016 workspace connection and diagnostics screens
Task: T017 project repository picker screen
```

## Parallel Example: User Story 2

```text
Task: T024 project state-mapping API
Task: T025 Development read API
Task: T026 Development panel UI
Task: T027 project state-mapping UI
```

## Parallel Example: User Story 3

```text
Task: T030 summary rendering and provider comment upsert
Task: T032 workspace summary setting API and UI
```

## Parallel Example: User Story 4

```text
Task: T033 provider branch and draft PR/MR actions
Task: T035 typed client methods and work-item actions UI
```

## Parallel Example: User Story 5

```text
Task: T036 personal OAuth and owner-scoped API
Task: T037 personal connection profile UI
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete User Story 1: connect/test providers, link repositories, inspect/replay allowed logs, and migrate legacy data additively.
3. Validate the independent test criteria for User Story 1 and the corresponding `quickstart.md` scenarios.
4. Deliver the connection and repository-link MVP before proceeding to event-driven development activity.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Add User Story 1 and deliver connection/repository management.
3. Add User Story 2 and deliver activity display and state automation.
4. Add User Stories 3, 4, and 5 in priority order, preserving their documented dependencies.
5. Finish retention, translations, and full quickstart validation.

### Parallel Team Strategy

1. Complete shared setup and foundational work together.
2. Once User Story 1's API contract is stable, split connection/adapter backend work from connection and repository UI work.
3. After User Story 2 data/API shapes stabilize, split Development and state-mapping UI work from the processing implementation.
4. Begin summary, work-item action, and personal-connection work in parallel where the dependencies above are met.

---

## Notes

- `[P]` tasks edit distinct files and have no dependency on incomplete tasks.
- User story labels map directly to the priorities and story order in `spec.md`.
- Model implementation tasks cite their canonical field definitions in `data-model.md`; task-specific additions must preserve those definitions.
- Generated migrations must be created with Django and committed with `apps/api/migrations_lockfile.txt`.
- New `.py`, `.ts`, and `.tsx` files must include the repository-required copyright header.
- All secrets remain write-only after persistence, provider events are verified and idempotent, and existing work-item visibility rules apply.


## Implementation Validation Notes

T041 was reviewed against `quickstart.md` after implementing the connection, repository, activity, summary, action, personal-connection, log/replay, migration, and rollout paths. No additional code gaps were found. Static/API validation and production web builds passed. Live provider installation/OAuth, webhook delivery, database migration execution, and cleanup retention scenarios could not be run in this workspace because no PostgreSQL service or provider credentials/instances are available. The web toolchain also reports that the installed Node 22.20.0 is below the repository's declared 22.22.0 minimum; the dependency-aware type check and build nevertheless completed successfully.
