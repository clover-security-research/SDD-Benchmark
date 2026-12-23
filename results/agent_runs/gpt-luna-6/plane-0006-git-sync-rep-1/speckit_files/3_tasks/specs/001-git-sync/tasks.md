---
description: "Task list for Git Sync"
---

# Tasks: Git Sync

**Input**: Design documents from `/specs/001-git-sync/`

**Prerequisites**: `plan.md`, `spec.md`; supporting decisions and requirements are in `research.md`, `data-model.md`, `contracts/git-sync-api.md`, and `quickstart.md`.

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request test tasks. Each story below has an independent acceptance criterion derived from its specification scenario.

**Organization**: Tasks are grouped by user story to allow incremental delivery. Shared schema and provider infrastructure are in the Setup and Foundational phases.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the feature module entry points used by the backend and web client.

- [ ] T001 Create the Git Sync backend service package entry point in `apps/api/plane/services/git_sync/__init__.py`.
- [ ] T002 Create the Git Sync web service module in `apps/web/services/integrations/git-sync.service.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define the shared persistence model and provider boundary required by every story.

- [ ] T003 Define `GitSyncSettings` and `GitConnection` models in `apps/api/plane/db/models/integration/git_sync.py`; follow `data-model.md` for `GitSyncSettings.workspace` (one per workspace), `GitSyncSettings.enabled` (instance/release gated), `GitSyncSettings.summaries_enabled` (default true), `GitSyncSettings.default_state_groups` (event-to-state-group mapping), `GitSyncSettings.git_sync_actor` (workspace actor), `GitConnection.owner` (active workspace member or null for workspace scope), `GitConnection.provider` (github or gitlab), `GitConnection.provider_kind` (supported provider-kind enum), `GitConnection.base_url` (normalized HTTPS origin/API base with prohibited URL components rejected), `GitConnection.provider_account_id` and `GitConnection.account_name` (provider-scoped account identity), `GitConnection.credential_ciphertext` (encrypted and never serialized), `GitConnection.status` (supported connection-status enum), and `GitConnection.last_error_code` (secret-free error code).
- [ ] T004 Define `GitRepository`, `GitRepositoryGrant`, and `ProjectRepositoryLink` models in `apps/api/plane/db/models/integration/git_sync.py`; follow `data-model.md` for `GitRepository.provider`, `GitRepository.provider_instance`, and `GitRepository.provider_repository_id` (canonical unique remote identity), `GitRepository.web_url` and `GitRepository.api_url` (same configured provider instance), `GitRepository.default_branch` (nullable when unavailable), `GitRepositoryGrant.connection` and `GitRepositoryGrant.repository` (unique grant pair), `GitRepositoryGrant.permission_summary` (non-secret capability summary), `ProjectRepositoryLink.project` (same workspace as connection), `ProjectRepositoryLink.connection` (requires a current repository grant), `ProjectRepositoryLink.state_mappings` (non-deleted states belonging to the linked project), and active uniqueness of `ProjectRepositoryLink.project` plus `ProjectRepositoryLink.repository`.
- [ ] T005 Define `GitActivity` and `WorkItemGitReference` models in `apps/api/plane/db/models/integration/git_sync.py`; follow `data-model.md` for `GitActivity.kind` (branch, pull_request, or commit), `GitActivity.provider_activity_id` (unique with repository and kind), `GitActivity.is_draft` (draft requests are withheld from Development reads), `WorkItemGitReference.issue` (same workspace as the repository link used for association), `WorkItemGitReference.source_field` (supported source-field enum), `WorkItemGitReference.matched_identifier` (case-preserving matched provider text), and unique `WorkItemGitReference.activity` plus `WorkItemGitReference.issue`.
- [ ] T006 Define `GitSummaryComment`, `GitSyncDelivery`, and `GitSyncProviderCall` models in `apps/api/plane/db/models/integration/git_sync.py`; follow `data-model.md` for `GitSummaryComment.activity` (one summary per pull/merge request), `GitSummaryComment.connection` (must hold the repository grant), unique `GitSummaryComment.provider_comment_id` per provider instance, `GitSyncDelivery.provider`, `GitSyncDelivery.provider_instance`, and `GitSyncDelivery.delivery_key` (unique delivery identity), `GitSyncDelivery.encrypted_payload` (encrypted original body), `GitSyncDelivery.sanitized_payload` (redacted diagnostic view), `GitSyncDelivery.status` (supported delivery-status enum), `GitSyncDelivery.result_summary` and `GitSyncDelivery.error_code` (secret-free), and `GitSyncProviderCall.address` (no credential/query secrets), `GitSyncProviderCall.request_headers` and `GitSyncProviderCall.response_headers` (allowlisted and redacted), `GitSyncProviderCall.response_excerpt` (at most 2 KB after redaction), and `GitSyncProviderCall.created_at` (30-day diagnostics retention).
- [ ] T007 Export Git Sync models and generate the Django migration for `apps/api/plane/db/models/integration/git_sync.py`, updating `apps/api/plane/db/models/integration/__init__.py`, `apps/api/plane/db/models/__init__.py`, and the generated migration under `apps/api/plane/db/migrations/`.
- [ ] T008 Define the common provider adapter interface and secure outbound HTTP client in `apps/api/plane/services/git_sync/providers/base.py` and `apps/api/plane/services/git_sync/http.py`; enforce the self-managed URL, DNS pinning, redirect revalidation, bounded response, timeout, and per-connection CA verification rules described in `research.md` and `GitConnection.base_url` in `data-model.md`.

**Checkpoint**: Shared Git Sync records and provider boundaries are ready for story work.

---

## Phase 3: User Story 1 - Connect a Git provider and link a repository (Priority: P1)

**Goal**: Workspace and personal connections can be validated, saved, browsed, and used to link one repository to multiple projects.

**Independent Test**: Connect and verify a GitHub or GitLab account, browse its repositories, link one repository to two projects, and select an authorized member's personal connection. For a self-managed provider, repeat with a private host and custom CA bundle.

### Implementation for User Story 1

- [ ] T009 [P] [US1] Implement the common provider interface for GitHub.com and GitHub Enterprise identity checks, repository listing, and credential handling in `apps/api/plane/services/git_sync/providers/github.py`.
- [ ] T010 [P] [US1] Implement the common provider interface for GitLab.com and self-managed GitLab identity checks, repository listing, and access-token handling in `apps/api/plane/services/git_sync/providers/gitlab.py`.
- [ ] T011 [US1] Implement connection test, save, revoke, personal-connection ownership, secret encryption, and fail-closed credential handling in `apps/api/plane/services/git_sync/connections.py`; follow `data-model.md` for `GitConnection.owner`, `GitConnection.provider_kind`, `GitConnection.base_url`, `GitConnection.credential_ciphertext`, and `GitConnection.status`.
- [ ] T012 [US1] Add workspace and personal connection serializers and routes for test, prepare, create, list, detail, and revoke in `apps/api/plane/app/serializers/git_sync.py`, `apps/api/plane/app/views/git_sync/connections.py`, and `apps/api/plane/app/urls/git_sync.py`; exclude credentials and return per-check status, duration, safe error code, and redacted excerpt capped at 2048 bytes.
- [ ] T013 [US1] Build workspace connection management and member personal-connection flows in `apps/web/components/integration/git-sync/connections.tsx` and connect them to `apps/web/services/integrations/git-sync.service.ts`.
- [ ] T014 [US1] Implement repository discovery, canonical repository refresh, connection grants, and project link create/list/update/unlink services in `apps/api/plane/services/git_sync/repositories.py`; follow `data-model.md` for `GitRepository.provider_repository_id`, `GitRepositoryGrant.connection` and `GitRepositoryGrant.repository`, `ProjectRepositoryLink.project`, `ProjectRepositoryLink.connection`, `ProjectRepositoryLink.state_mappings`, and active `(project, repository)` uniqueness.
- [ ] T015 [US1] Add repository browse and project-link serializers and UI-facing routes in `apps/api/plane/app/serializers/git_sync.py`, `apps/api/plane/app/views/git_sync/repositories.py`, and `apps/api/plane/app/urls/git_sync.py`; require project-admin access for link mutations and resolve workspace default state groups to the project's available states when creating a link.
- [ ] T016 [US1] Build the project repository picker and linked-repository management UI in `apps/web/components/integration/git-sync/repositories.tsx` and connect it to `apps/web/services/integrations/git-sync.service.ts`; expose eligible workspace and personal connections and support the same repository being linked to multiple projects.
- [ ] T017 [US1] Add API v1 repository-link read, create, update, and unlink routes and serializers in `apps/api/plane/api/views/work_item.py`, `apps/api/plane/api/serializers/work_item.py`, and `apps/api/plane/api/urls/work_item.py`; apply project-member read and project-admin mutation permissions and omit secret fields.

**Checkpoint**: Admins can connect providers and project admins can link repositories through both supported API surfaces.

---

## Phase 4: User Story 2 - Find Git activity on a work item (Priority: P1)

**Goal**: Authenticated provider events create normalized activity and same-workspace work-item references, visible through permission-checked Development panels.

**Independent Test**: Deliver provider events containing valid identifiers in branch names, request titles/descriptions, and commit messages. Confirm cross-project same-workspace matches appear with provider links, draft requests stay hidden, no more than 20 commits are returned, and users without issue access cannot read the activity.

### Implementation for User Story 2

- [ ] T018 [US2] Add GitHub and GitLab webhook ingress routes with provider signature/secret verification against the raw request body in `apps/api/plane/app/views/git_sync/webhooks.py` and `apps/api/plane/app/urls/git_sync.py`; reject unauthenticated deliveries before persistence and persist accepted deliveries before enqueuing their IDs.
- [ ] T019 [US2] Implement asynchronous delivery dispatch and retry processing in `apps/api/plane/bgtasks/git_sync_task.py`; follow `data-model.md` for `GitSyncDelivery.delivery_key`, `GitSyncDelivery.encrypted_payload`, `GitSyncDelivery.sanitized_payload`, and `GitSyncDelivery.status`, ensuring duplicate deliveries are idempotent.
- [ ] T020 [US2] Normalize branch, pull/merge-request, and commit provider events and upsert activity/reference records in `apps/api/plane/services/git_sync/events.py` and `apps/api/plane/services/git_sync/references.py`; follow `data-model.md` for `GitActivity.kind`, `GitActivity.provider_activity_id`, `GitActivity.is_draft`, `WorkItemGitReference.source_field`, `WorkItemGitReference.issue`, and `WorkItemGitReference.matched_identifier`, matching identifiers case-insensitively across the workspace while preserving matched provider text and associating only through active project links.
- [ ] T021 [US2] Add the UI-facing Development-panel query and endpoint in `apps/api/plane/app/serializers/git_sync.py`, `apps/api/plane/app/views/git_sync/development.py`, and `apps/api/plane/app/urls/git_sync.py`; scope the issue through the existing visibility queryset before loading references, exclude draft requests, and return at most 20 recent commits.
- [ ] T022 [US2] Add the equivalent Development representation to the supported API v1 work-item response in `apps/api/plane/api/serializers/work_item.py` and `apps/api/plane/api/views/work_item.py`, registering it in `apps/api/plane/api/urls/work_item.py` and preserving issue visibility and the same normalized activity fields as the UI-facing route.
- [ ] T023 [US2] Build the Development panel for branches, non-draft pull/merge requests, and recent commits in `apps/web/components/issues/issue-detail-widgets/development/` and register it through `apps/web/components/issues/issue-detail-widgets/root.tsx`; use `apps/web/services/integrations/git-sync.service.ts` for the permission-checked response.

**Checkpoint**: Provider activity is associated asynchronously and visible only to users who can view the referenced work item.

---

## Phase 5: User Story 3 - Automate work-item state changes (Priority: P1)

**Goal**: Project event mappings and closing references drive idempotent, correctly attributed work-item transitions.

**Independent Test**: Configure event-to-state mappings and deliver opened, ready, merged, closed-without-merge, and default-branch commit events, including closing keywords. Confirm transitions, actor attribution, completed-item protection, and duplicate-event behavior.

**Dependencies**: Requires User Story 2 event normalization and reference processing.

### Implementation for User Story 3

- [ ] T024 [US3] Add project event-to-state mapping read/update behavior to `apps/api/plane/services/git_sync/repositories.py` and `apps/api/plane/app/views/git_sync/repositories.py`; follow `data-model.md` for `ProjectRepositoryLink.state_mappings` and reject state IDs outside the linked project or states that are deleted.
- [ ] T025 [US3] Implement supported event mapping, closing-keyword parsing, default-branch commit handling, and completed-state protection in `apps/api/plane/services/git_sync/automation.py`; follow `data-model.md` for `WorkItemGitReference.is_closing_reference` and `ProjectRepositoryLink.state_mappings`, and leave unmapped events and closed-without-merge events unchanged unless explicitly mapped.
- [ ] T026 [US3] Resolve the acting Plane user and apply idempotent issue state/activity updates in `apps/api/plane/services/git_sync/actors.py` and `apps/api/plane/services/git_sync/automation.py`; use matching personal connection first, then an unambiguous matching provider or commit-author email, then the workspace Git Sync actor, following `GitSyncSettings.git_sync_actor` in `data-model.md`.
- [ ] T027 [US3] Add project state-mapping controls to `apps/web/components/integration/git-sync/state-mappings.tsx` and wire them into `apps/web/components/integration/git-sync/repositories.tsx` through `apps/web/services/integrations/git-sync.service.ts`.

**Checkpoint**: Configured events transition eligible work items once and retain the responsible actor in Plane activity.

---

## Phase 6: User Story 4 - Give reviewers work-item context on the pull/merge request (Priority: P2)

**Goal**: Each referenced pull/merge request has one provider-side summary that stays current while summaries are enabled.

**Independent Test**: Enable summaries, deliver a request referencing multiple work items, then change a reference and an item state. Confirm one summary is created and updated with current item details, including a collapsible list above 10 items; disable summaries and confirm updates stop.

**Dependencies**: Requires User Story 2 request references and User Story 1 provider connections.

### Implementation for User Story 4

- [ ] T028 [US4] Render the Plane work-item summary and create/update the tracked provider comment through the repository link's connection in `apps/api/plane/services/git_sync/summaries.py`; follow `data-model.md` for `GitSummaryComment.activity`, `GitSummaryComment.connection`, and `GitSummaryComment.provider_comment_id`, maintaining one comment per request and a collapsible section when there are more than 10 references.
- [ ] T029 [US4] Trigger summary refresh after request reference changes and referenced-item state changes in `apps/api/plane/services/git_sync/summaries.py` and `apps/api/plane/bgtasks/git_sync_task.py`; follow `GitSyncSettings.summaries_enabled` in `data-model.md` and skip provider writes when summaries are disabled.
- [ ] T030 [US4] Add the workspace summary enable/disable control to `apps/web/components/integration/git-sync/settings.tsx` and wire it to `apps/web/services/integrations/git-sync.service.ts`; preserve the `GitSyncSettings.summaries_enabled` default of true from `data-model.md`.

**Checkpoint**: Reviewers see a single current summary on each qualifying request.

---

## Phase 7: User Story 5 - Start code work from Plane (Priority: P2)

**Goal**: Members who can edit a work item can create a branch and draft pull/merge request through a linked repository.

**Independent Test**: From an editable work item, create a branch and a draft pull/merge request using a linked repository. Confirm the branch starts at the provider default branch, its name and request title include the work-item identifier, and unauthorized actions are rejected without revealing credentials.

**Dependencies**: Requires User Story 1 repository links and provider connections.

### Implementation for User Story 5

- [ ] T031 [US5] Implement branch creation through the repository link's selected provider connection in `apps/api/plane/services/git_sync/actions.py`; generate the fixed `<identifier>-<slugified-title>` name from `GitRepository.default_branch` and do not expose provider credentials in errors.
- [ ] T032 [US5] Implement draft pull/merge-request creation through the selected provider connection in `apps/api/plane/services/git_sync/actions.py`; include the work-item identifier in the title and require the supplied branch to belong to the linked repository.
- [ ] T033 [US5] Add UI-facing work-item branch and draft pull/merge-request action endpoints in `apps/api/plane/app/serializers/git_sync.py`, `apps/api/plane/app/views/git_sync/development.py`, and `apps/api/plane/app/urls/git_sync.py`; require existing work-item edit permission and use only the selected link's connection.
- [ ] T034 [US5] Add Create branch and Open draft pull/merge request actions to `apps/web/components/issues/issue-detail-widgets/development/actions.tsx` and register them in `apps/web/components/issues/issue-detail-widgets/root.tsx`; display safe provider errors and refresh Development activity after success.

**Checkpoint**: An authorized member can start code work from the work item using a linked repository.

---

## Phase 8: User Story 6 - Diagnose and maintain Git Sync (Priority: P3)

**Goal**: Admins can inspect scoped diagnostics, replay deliveries, migrate existing GitHub data, and control the workspace rollout.

**Independent Test**: Inspect workspace and project logs, verify project scoping and redaction, replay a delivery without duplicate effects, confirm migrated repository links/history remain usable, inspect the legacy replacement notice, and disable/re-enable Git Sync for one workspace.

**Dependencies**: Uses the connection, delivery, repository-link, and event-processing records from User Stories 1 and 2.

### Implementation for User Story 6

- [ ] T035 [US6] Record outbound provider-call method, normalized address, redacted headers, response status, duration, result code, and bounded response excerpt in `apps/api/plane/services/git_sync/diagnostics.py`; follow `data-model.md` for `GitSyncProviderCall.address`, `GitSyncProviderCall.request_headers`, `GitSyncProviderCall.response_headers`, and `GitSyncProviderCall.response_excerpt`, redacting secrets before persistence.
- [ ] T036 [US6] Add workspace-admin and project-admin sync-log list/detail routes with strict project-link filtering in `apps/api/plane/app/serializers/git_sync.py`, `apps/api/plane/app/views/git_sync/logs.py`, and `apps/api/plane/app/urls/git_sync.py`; follow `GitSyncProviderCall.created_at` and delivery diagnostics retention in `data-model.md` to return only the previous 30 days and cap excerpts at 2 KB.
- [ ] T037 [US6] Add authorized inbound-delivery replay in `apps/api/plane/app/views/git_sync/replay.py`, `apps/api/plane/app/urls/git_sync.py`, and `apps/api/plane/bgtasks/git_sync_task.py`; follow `GitSyncDelivery.delivery_key`, `GitSyncDelivery.encrypted_payload`, and replay lifecycle fields in `data-model.md`, reusing the normal processing path without creating a second delivery or duplicate effects.
- [ ] T038 [US6] Implement the data migration from legacy GitHub connections, repository links, and recorded activity into Git Sync in a generated migration under `apps/api/plane/db/migrations/`; preserve legacy identifiers and history where available, keep unlinked history readable, and mark records requiring reconnection when legacy credentials cannot be reused.
- [ ] T039 [US6] Update the legacy GitHub settings page to identify Git Sync as its replacement in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` and provide a route to the new settings.
- [ ] T040 [US6] Implement per-workspace enablement, workspace default event-to-state-group mappings, and settings access gating in `apps/api/plane/services/git_sync/settings.py`, `apps/api/plane/app/views/git_sync/settings.py`, and `apps/api/plane/app/urls/git_sync.py`; follow `GitSyncSettings.enabled` and `GitSyncSettings.default_state_groups` in `data-model.md` and apply the self-managed default and instance/release eligibility from the specification.
- [ ] T041 [US6] Add workspace Git Sync settings UI for enablement and default state-group mappings in `apps/web/components/integration/git-sync/settings.tsx` and connect it to `apps/web/services/integrations/git-sync.service.ts`; disable Git Sync actions and settings when the workspace feature switch is off.
- [ ] T042 [US6] Add scheduled cleanup for expired delivery/provider-call diagnostics and commit-only activity after 90 days with no active repository links in `apps/api/plane/bgtasks/git_sync_task.py`; preserve existing work-item references and activity history required by `data-model.md` lifecycle rules.
- [ ] T043 [US6] Build workspace and project sync-log screens with workspace-admin and project-admin views in `apps/web/components/integration/git-sync/sync-log.tsx`, connect them to `apps/web/services/integrations/git-sync.service.ts`, and link them from `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx` and `apps/web/components/project/integration-card.tsx`.

**Checkpoint**: Admins can operate and recover Git Sync while preserving legacy history and enforcing workspace/project scope.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete the planned end-to-end delivery and operational integration.

- [ ] T044 Register Git Sync routes and scheduled cleanup/background tasks with the existing API and Celery application in `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/api/urls/work_item.py`, and `apps/api/plane/celery.py`.
- [ ] T045 Update the feature quickstart with the implemented Git Sync route names and operational configuration in `specs/001-git-sync/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; creates the feature package entry points.
- **Foundational (Phase 2)**: Depends on Setup; shared models and secure provider infrastructure block all stories.
- **User Stories (Phases 3–8)**: Begin after the foundation. US2 builds on the repository-link lifecycle from US1. US3 depends on US2 event/reference processing. US4 depends on US1 provider operations and US2 references. US5 depends on US1 links. US6 depends on US1 connection/link data and US2 delivery processing.
- **Polish (Phase 9)**: Depends on routes and background work from the stories being integrated.

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2; no other story dependency.
- **US2 (P1)**: Depends on US1 active repository links to accept and associate repository activity.
- **US3 (P1)**: Depends on US2 normalized events and references.
- **US4 (P2)**: Depends on US1 provider connections and US2 pull/merge-request references.
- **US5 (P2)**: Depends on US1 linked repositories and provider connections.
- **US6 (P3)**: Depends on the records and event pipeline from US1 and US2.

### Parallel Opportunities

- T009 and T010 can be implemented in parallel because they use separate provider adapter files.
- Within US1, connection UI (T013) and provider adapter work (T009–T010) can proceed in parallel after the shared interface exists; repository-link backend work follows grant/repository persistence.
- Within US2, webhook ingress (T018) and Development query/API work (T021–T022) touch separate paths and can proceed in parallel once shared models exist.
- US4 and US5 can proceed in parallel after US1 and US2 reach their required checkpoints.
- In US6, legacy UI notice (T039) can proceed in parallel with backend diagnostics and migration work (T035–T038).

## Parallel Example: User Story 1

```text
Task: T009 Implement GitHub.com and GitHub Enterprise provider operations in apps/api/plane/services/git_sync/providers/github.py
Task: T010 Implement GitLab.com and self-managed GitLab provider operations in apps/api/plane/services/git_sync/providers/gitlab.py
Task: T013 Build workspace and personal connection flows in apps/web/components/integration/git-sync/connections.tsx
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 so admins can connect a provider and link repositories.
3. Validate US1 using its independent acceptance criterion before expanding the MVP.

### Incremental Delivery

1. Add US2 for inbound activity and the Development panel.
2. Add US3 for configured state automation.
3. Add US4 summaries and US5 outbound actions as separate increments after their stated dependencies.
4. Add US6 diagnostics, replay, migration, and workspace rollout controls.

### Parallel Team Strategy

After the foundation, provider adapters and connection UI can proceed in parallel; after US1 and US2, separate contributors can implement summaries, outbound actions, and diagnostics according to the dependency graph above.

## Notes

- Every task uses the required checkbox, sequential ID, optional `[P]` marker, user-story label where applicable, and a concrete repository path.
- Data-model citations are included in implementing tasks for constrained fields; `data-model.md` remains the canonical source of constraints.
- No test tasks were generated because the feature specification does not explicitly request test implementation tasks.
