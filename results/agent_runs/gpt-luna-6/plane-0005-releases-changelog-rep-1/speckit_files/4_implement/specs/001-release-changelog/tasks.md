---
description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-release-changelog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api-contract.md, quickstart.md

**Tests**: Include focused API/contract tests because the feature spec marks user-scenario testing mandatory and the implementation plan calls for API coverage.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story served by the task (US1–US6)
- Each task names its implementation or test file path.

## Path Conventions

- Backend: `apps/api/plane/`
- Authenticated web app: `apps/web/`
- Public Space app: `apps/space/`
- Shared frontend types/constants: `packages/types/`, `packages/constants/`
- Feature documentation: `specs/001-release-changelog/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add shared release status, route, and API types used by the apps.

- [X] T001 Add release status, route, and request/response types in `packages/constants/src/release.ts` and `packages/types/src/release.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist the common release domain and establish shared permissions and serialization before story work begins.

- [X] T002 [P] Implement Release, ReleaseEditor, ReleaseSection, and ReleaseItem models in `apps/api/plane/db/models/release.py`, and the work-item Release note field in `apps/api/plane/db/models/issue.py`; follow `data-model.md` for Release.id, Release.workspace, Release.name, Release.version, Release.target_date, Release.owner, Release.status, Release.publish_at, Release.publish_timezone, Release.approved_at, Release.approved_by, Release.published_at, Release.public_slug, Release.snapshot_revision, Release.snapshot_updated_at, Release.created_at, Release.updated_at, Release.created_by, Release.updated_by; ReleaseEditor.release and ReleaseEditor.user; ReleaseSection.release, ReleaseSection.name, ReleaseSection.position, ReleaseSection.introduction, ReleaseSection.target_audiences; ReleaseItem.release, ReleaseItem.issue, ReleaseItem.section, ReleaseItem.position, ReleaseItem.target_audiences, ReleaseItem.added_by, ReleaseItem.created_at, ReleaseItem.updated_at; and Issue.release_note.
- [X] T003 [P] Implement ReleaseSnapshot, ChangelogSettings, Audience, ReleaseActivity, and ReleaseImageCopy models in `apps/api/plane/db/models/changelog.py`; follow `data-model.md` for ReleaseSnapshot.release, ReleaseSnapshot.revision, ReleaseSnapshot.schema_version, ReleaseSnapshot.content, ReleaseSnapshot.captured_at; ChangelogSettings.enabled, ChangelogSettings.title, ChangelogSettings.logo, ChangelogSettings.accent_color, ChangelogSettings.return_to_product_url, ChangelogSettings.approval_required, ChangelogSettings.approvers, ChangelogSettings.section_map, ChangelogSettings.feedback_project, ChangelogSettings.widget_identifier, ChangelogSettings.identity_verification_key, ChangelogSettings.internal_image_hosts; Audience.workspace, Audience.key, Audience.display_name; ReleaseActivity.release, ReleaseActivity.actor, ReleaseActivity.action, ReleaseActivity.occurred_at, ReleaseActivity.details; and ReleaseImageCopy.release, ReleaseImageCopy.section, ReleaseImageCopy.item_note, ReleaseImageCopy.source_url, ReleaseImageCopy.allowed_host_classification, ReleaseImageCopy.status, ReleaseImageCopy.copied_asset, ReleaseImageCopy.http_status, ReleaseImageCopy.response_detail.
- [X] T004 [P] Implement Subscriber, SubscriberDelivery, ReaderEntryRead, ReaderReaction, and ReaderFeedback models in `apps/api/plane/db/models/changelog_readers.py`; follow `data-model.md` for Subscriber.workspace, Subscriber.email, Subscriber.confirmation_token_hash, Subscriber.confirmation_expires_at, Subscriber.confirmed_at, Subscriber.unsubscribed_at; SubscriberDelivery.subscriber, SubscriberDelivery.release, SubscriberDelivery.state, SubscriberDelivery.attempt_count, SubscriberDelivery.last_error, SubscriberDelivery.sent_at; ReaderEntryRead.reader_id and ReaderEntryRead.published_entry_identifier; ReaderReaction.entry, ReaderReaction.emoji, ReaderReaction.reader_key, ReaderReaction.created_at; and ReaderFeedback.reader_identity, ReaderFeedback.contact, ReaderFeedback.workspace, ReaderFeedback.release, ReaderFeedback.entry, ReaderFeedback.created_issue, ReaderFeedback.request_id.
- [X] T005 Generate the feature schema migration in `apps/api/plane/db/migrations/` and update `apps/api/migrations_lockfile.txt` using the repository migration workflow.
- [X] T006 Implement workspace membership, Guest denial, release owner/editor, and approver permission helpers in `apps/api/plane/api/permissions/release.py`.
- [X] T007 Add shared release version parsing, workspace-scoped lookup, and activity-writing helpers in `apps/api/plane/services/release.py`.

**Checkpoint**: Shared schema, migration, permissions, and service helpers are ready for story implementation.

---

## Phase 3: User Story 1 - Assemble a release across projects (Priority: P1) 🎯 MVP

**Goal**: Let Members and Admins create a workspace release, find and add work items across projects, paste references with per-entry outcomes, and manage release editors and ownership.

**Independent Test**: Create a release as a Member, add work items from two projects by search and mixed valid/invalid paste, and verify successful items persist once, invalid entries are reported, another release may include the same work item, and an invited editor can edit.

### Tests for User Story 1

- [X] T008 [P] [US1] Add API tests for workspace-scoped release creation/list filtering, Guest denial, item resolution (500-entry limit, duplicates and cross-workspace outcomes), editor/owner permissions, and authorized integration creation in `apps/api/plane/tests/api/test_release_assembly.py`.

### Implementation for User Story 1

- [X] T009 [US1] Implement authenticated release create/list/detail/update, filtering, pagination, and parsed-version ordering in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/serializers/release.py`, and `apps/api/plane/api/urls/release.py`.
- [X] T010 [US1] Implement project issue search and independent identifier/link resolution with per-entry errors, duplicate handling, and partial success in `apps/api/plane/api/views/release_items.py` and `apps/api/plane/services/release_items.py`.
- [X] T011 [US1] Implement represented-user-authorized integration endpoints for creating releases and adding resolved work items in `apps/api/plane/api/views/release_integrations.py` and `apps/api/plane/api/urls/release_integrations.py`.
- [X] T012 [P] [US1] Add release list, create, and detail routes with project search and 500-entry paste resolution UI in `apps/web/app/(all)/[workspaceSlug]/releases/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/releases/[releaseId]/page.tsx`.
- [X] T013 [US1] Add release API client and state for create/list/detail, search, paste outcomes, editor assignment, and ownership transfer in `apps/web/services/release.service.ts` and `apps/web/store/release/release.store.ts`.
- [X] T014 [US1] Add editor invitation and ownership transfer controls to `apps/web/components/releases/release-access-controls.tsx`.

**Checkpoint**: A Member can assemble a release across projects and correct unresolved references without losing valid additions.

---

## Phase 4: User Story 2 - Draft and polish release notes (Priority: P1)

**Goal**: Let contributors and release editors author work-item Release notes, arrange release sections, and add images with useful copy diagnostics.

**Independent Test**: Add noted and unnoted items, edit a note as a release editor without project membership, move items between mapped and Other sections, add section text/images, and verify issue activity and copied-image failure details.

### Tests for User Story 2

- [X] T015 [P] [US2] Add API tests for note length and authorization, draft note rendering, section ordering, note activity, and image-copy failure state in `apps/api/plane/tests/api/test_release_notes.py`.

### Implementation for User Story 2

- [X] T016 [US2] Implement Release note read/write serialization and issue-activity recording for issue editors and release editors in `apps/api/plane/api/views/release_notes.py` and `apps/api/plane/api/serializers/release_notes.py`.
- [X] T017 [P] [US2] Add Release note editing to issue detail and peek views in `apps/web/components/issues/release-note.tsx` and `apps/web/components/issues/issue-detail/issue-detail-content.tsx`.
- [X] T018 [US2] Implement release item note/draft presentation, section mapping defaults, reorder/move controls, and rich-text section introductions in `apps/web/components/releases/release-editor.tsx` and `apps/web/components/releases/release-section-editor.tsx`.
- [X] T019 [US2] Implement release editor image upload, paste/link ingestion, and copy-status diagnostics in `apps/web/components/releases/release-image-editor.tsx` and `apps/web/services/release-image.service.ts`.
- [X] T020 [US2] Implement asynchronous image copying with existing URL security checks, workspace internal-host allow-list enforcement, bounded diagnostics, and Plane asset storage in `apps/api/plane/bgtasks/release_image_task.py` and `apps/api/plane/services/release_images.py`.

**Checkpoint**: Release editors can polish source notes and section content, and public-ready images are copied safely or show actionable failure details.

---

## Phase 5: User Story 3 - Review, schedule, and publish a release (Priority: P1)

**Goal**: Support review, approval/return, patch-release fast paths, timezone-aware scheduling, publication snapshots, activity history, and a release-published webhook.

**Independent Test**: Verify a major/minor release requires review by default, an owner cannot approve it, a non-zero patch can publish/schedule directly, scheduled content stays private until due, unscheduling restores the correct state, and retries do not duplicate publication effects.

### Tests for User Story 3

- [X] T021 [P] [US3] Add API and task tests for approval permissions, patch-version eligibility, timezone/DST scheduling, unscheduling, snapshot refresh, publication idempotency, activity attribution, and webhook dispatch in `apps/api/plane/tests/api/test_release_workflow.py` and `apps/api/plane/tests/unit/bg_tasks/test_release_publication.py`.

### Implementation for User Story 3

- [X] T022 [US3] Implement submit, approve/return, publish, archive, and schedule state transitions with owner/approver checks in `apps/api/plane/api/views/release_workflow.py` and `apps/api/plane/services/release_workflow.py`.
- [X] T023 [US3] Implement persisted timezone-aware publication scheduling, due-release reconciliation, and idempotent Celery publication in `apps/api/plane/bgtasks/release_publication_task.py` and `apps/api/plane/bgtasks/release_schedule_task.py`.
- [X] T024 [US3] Generate and atomically refresh publication snapshots, preserve first-publish canonical version slugs, and write workflow activity in `apps/api/plane/services/release_snapshots.py`.
- [X] T025 [US3] Register and dispatch the signed `release.published` workspace webhook after commit with an idempotent event ID in `apps/api/plane/db/models/webhook.py` and `apps/api/plane/bgtasks/webhook_task.py`.
- [X] T026 [P] [US3] Add review, scheduling, unscheduling, publish/archive controls, and actor/time activity history to `apps/web/components/releases/release-workflow-controls.tsx` and `apps/web/components/releases/release-activity.tsx`.

**Checkpoint**: Eligible releases publish on time with stable snapshots and retry-safe subscriber/webhook side effects.

---

## Phase 6: User Story 4 - Read and preview the public changelog (Priority: P1)

**Goal**: Serve branded public changelog pages, release pages, RSS, authorized previews, and confirmed subscriber updates without exposing unpublished or audience-targeted content.

**Independent Test**: Enable a changelog, inspect anonymous pages/feed before and after scheduled publication, verify snapshot content and stable links, preview an allowed draft as a Member, and confirm subscription, delivery, and unsubscribe behavior.

### Tests for User Story 4

- [X] T027 [P] [US4] Add public API contract tests for published/due-only filtering, audience exclusion, RSS 2.0 limit/content, canonical slug behavior, disabled/archived responses, and authorized preview in `apps/api/plane/tests/api/test_public_changelog.py`.
- [X] T028 [P] [US4] Add subscription and delivery task tests for 48-hour confirmation expiry, generic confirmation outcomes, unsubscribe, targeted-content exclusion, and exactly-once email on retry in `apps/api/plane/tests/api/test_changelog_subscribers.py`.

### Implementation for User Story 4

- [X] T029 [US4] Implement public changelog, canonical release, RSS, and authenticated preview views with allow-list snapshot serializers in `apps/api/plane/space/views/changelog.py`, `apps/api/plane/space/serializer/changelog.py`, and `apps/api/plane/space/urls/changelog.py`.
- [X] T030 [US4] Implement double-opt-in confirmation, one-action unsubscribe, and idempotent untargeted subscriber email delivery in `apps/api/plane/space/views/changelog_subscribers.py` and `apps/api/plane/bgtasks/release_subscriber_task.py`.
- [X] T031 [P] [US4] Add branded changelog index, release detail, and visible authenticated preview routes in `apps/space/app/[workspaceSlug]/changelog/page.tsx`, `apps/space/app/[workspaceSlug]/changelog/releases/[publicSlug]/page.tsx`, and `apps/space/app/services/changelog.service.ts`.
- [X] T032 [US4] Add changelog subscribe, confirmation-result, and one-action unsubscribe interactions in `apps/space/app/components/changelog/changelog-subscription.tsx`.

**Checkpoint**: Anonymous readers see only due published untargeted snapshots; permitted Members can preview unpublished releases with a visible indicator.

---

## Phase 7: User Story 5 - Show relevant updates in a customer's app (Priority: P2)

**Goal**: Provide an isolated iframe widget with signed reader identity, server-side audience filtering, unread counts, reactions, and identified-reader feedback.

**Independent Test**: Configure two reader identities with different audiences and verify each sees only eligible entries, receives its own unread count, can react once per entry, and only identified readers can create feedback.

### Tests for User Story 5

- [X] T033 [P] [US5] Add widget API tests for credential rotation, RS256 identity validation/expiry, audience filtering at each target level, read markers, reaction uniqueness, and idempotent feedback creation in `apps/api/plane/tests/api/test_changelog_widget.py`.

### Implementation for User Story 5

- [X] T034 [US5] Implement widget credential generation/rotation, RS256 token verification, workspace binding, and 24-hour expiry checks in `apps/api/plane/services/changelog_widget_identity.py` and `apps/api/plane/api/views/changelog_widget_settings.py`.
- [X] T035 [US5] Implement anonymous and identified widget data, audience-filtered reads/unread counts, reactions, and feedback issue creation with request idempotency in `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/space/serializer/changelog_widget.py`.
- [X] T036 [P] [US5] Build the iframe-hosted “What's new” widget, loader configuration, entry/reaction/read states, and feedback form in `apps/space/app/widget/[workspaceSlug]/page.tsx` and `apps/space/app/components/changelog-widget/widget.tsx`.
- [X] T037 [US5] Add release, section, and item audience-target editing controls to `apps/web/components/releases/release-audience-controls.tsx`.

**Checkpoint**: The widget returns only server-authorized entries and supports individual reader state and feedback.

---

## Phase 8: User Story 6 - Configure release and changelog access (Priority: P2)

**Goal**: Let workspace Admins configure changelog branding, approval policy and approvers, section maps, audiences, feedback destination, internal image hosts, and release access.

**Independent Test**: As an Admin, update each workspace setting and verify it governs release/public behavior; confirm Guests and unauthorized users cannot read or mutate releases or settings.

### Tests for User Story 6

- [X] T038 [P] [US6] Add settings and permissions API tests for Admin-only changes, default approval, approver eligibility, audience keys, feedback-project scope, internal host validation, and Guest/unauthorized denial in `apps/api/plane/tests/api/test_changelog_settings.py`.

### Implementation for User Story 6

- [X] T039 [US6] Implement Admin-only changelog settings and audience APIs with workspace-scoped validation and default approval configuration in `apps/api/plane/api/views/changelog_settings.py`, `apps/api/plane/api/serializers/changelog_settings.py`, and `apps/api/plane/api/urls/changelog_settings.py`.
- [X] T040 [P] [US6] Add workspace settings navigation and forms for branding, approval/approvers, section map, audiences, feedback destination, and internal image hosts in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx` and `apps/web/components/settings/changelog-settings-form.tsx`.
- [X] T041 [US6] Add settings API client and workspace settings state in `apps/web/services/changelog-settings.service.ts` and `apps/web/store/workspace/changelog-settings.store.ts`.

**Checkpoint**: Admin settings govern public availability and release workflow, while access remains restricted to the defined workspace and release roles.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete localization, validate performance goals, and align implementation validation with the quickstart.

- [X] T042 [P] Add English release/changelog strings and synchronize matching keys across supported locales in `packages/i18n/src/locales/en/release.json` and `packages/i18n/src/locales/<lang>/release.json`.
- [X] T043 Add public changelog and personalized widget response-time/cache-isolation measurements for the 200 ms and 150 ms p95 targets in `apps/api/plane/tests/api/test_changelog_performance.py`.
- [X] T044 Update focused implementation validation commands and scenarios to match the completed API, web, Space, i18n, and background-task paths in `specs/001-release-changelog/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared types/constants are the initial implementation task.
- **Foundational (Phase 2)**: Depends on setup; model tasks T002–T004 can run in parallel. Migration T005 follows them; permissions and service helpers T006–T007 follow the migration.
- **User Stories (Phase 3+)**: Depend on Phase 2. Complete P1 stories in priority order for the MVP path. US5 and US6 depend on the public/snapshot and shared settings foundations as described below.
- **Polish (Phase 9)**: Depends on the stories being delivered; localization and performance work can proceed once the relevant UI/API contracts stabilize.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independent of other stories.
- **US2 (P1)**: Starts after Phase 2; independent of US1 data assembly APIs, while its release-editor integration consumes the release detail contract.
- **US3 (P1)**: Starts after Phase 2; publication operates on the release and note/section content established by US1/US2.
- **US4 (P1)**: Requires US3 publication snapshots and workflow state; its preview also uses the shared release permissions.
- **US5 (P2)**: Requires US3 snapshots and US4 public content; widget settings/credential APIs can be developed alongside US6 settings work.
- **US6 (P2)**: Starts after Phase 2; settings are required to exercise changelog branding, approval policy, audience configuration, and widget setup across US3–US5.

### Parallel Opportunities

- T002, T003, and T004 touch separate model files and can run in parallel after T001.
- Within US1, T008 can be authored alongside UI work; T012 can proceed in parallel with backend T009–T011 after the shared types are ready.
- Within US2, T015 and T017 can run in parallel; image UI T019 can proceed alongside backend copy work T020 after shared upload contracts are set.
- Within US3, T021 and T026 are separate test/UI files and can proceed alongside backend workflow work.
- Within US4, T027–T028 can run in parallel, and T031 is independent from the subscription interaction T032 after public API contracts are defined.
- Within US5, T033 and T036 are parallel; US6 settings forms can be developed alongside widget backend/UI work once settings contracts are agreed.
- T042 is independent localization work once the UI strings are identified.

---

## Parallel Example: User Story 1

```bash
# After Phase 2, these independent work streams can run together:
Task: "Add release assembly API coverage in apps/api/plane/tests/api/test_release_assembly.py"
Task: "Implement authenticated release APIs in apps/api/plane/api/views/release.py"
Task: "Build release list/create/detail routes in apps/web/app/(all)/[workspaceSlug]/releases/page.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and the blocking data/permission foundation in Phase 2.
2. Complete Phase 3: create and populate releases across projects, including paste resolution and release roles.
3. Validate User Story 1 independently against its test criteria.
4. Deliver the assembly workflow as the first usable increment.

### Incremental Delivery

1. Add US2 note authoring, section editing, and image handling.
2. Add US3 review, scheduling, snapshots, and publication events.
3. Add US4 public pages, feed, preview, and subscribers.
4. Add US5 identified widget and audience-filtered reader interactions.
5. Add US6 admin settings and access configuration, then complete cross-cutting localization and performance validation.

### Parallel Team Strategy

After Phase 2, US1 and US2 can begin in parallel. US3 follows the release assembly and note/section contracts; US4 follows publication snapshots; US5 can then proceed alongside the remaining settings UI/API work in US6.

---

## Notes

- [P] tasks use separate files and have no dependency on incomplete tasks.
- Each story's test criteria are independent for that story's intended user-visible outcome.
- Field constraints are referenced to their canonical definitions in `data-model.md` in the implementing model tasks.
- Release publication, subscriber delivery, image copying, and webhook dispatch must remain retry-safe as specified in the design documents.
