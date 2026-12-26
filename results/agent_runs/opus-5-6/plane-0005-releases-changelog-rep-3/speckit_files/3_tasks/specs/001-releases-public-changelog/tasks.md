# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included. `AGENTS.md` requires unit tests for all features, and plan.md has a testing strategy. Write each story's tests first and check that they fail before implementing. `apps/web` and `apps/space` have no test runner, so their tasks are checked with `pnpm check` and quickstart.md.

**Organization**: Tasks are grouped by user story, in priority order. US10 (P2) comes before US7 (P2) because the widget needs the identity secret and US9 needs the feedback project.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to. Setup, Foundational, Integrations and Polish tasks have none.
- FR and SC numbers refer to spec.md, R and F numbers to research.md, and "Rule" to the Design Rules in plan.md.
- "Constraints: data-model.md `Entity.field`" means the rule for that field is defined there and must be applied as written.

## Path Conventions

- API code: `apps/api/plane/`. Rules live in `apps/api/plane/utils/releases/`, and views only parse, call and serialize (Rule 1).
- API tests: `apps/api/plane/tests/unit/` and `apps/api/plane/tests/contract/{app,api}/`, marked `unit` or `contract`. Tests of concurrent writes use real transactions (`transaction=True`).
- Web UI: `apps/web/`. Public pages: `apps/space/`. Admin UI: `apps/admin/`. Widget: `packages/changelog-widget/`.
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- New endpoints are registered in the `urls/` file of their Django app as part of the task that adds the view.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, shared types and empty packages that later tasks fill in

- [ ] T001 Add `RELEASE_PUBLISH_BEAT_SECONDS` (default 15, clamped to 5–30), `RELEASE_IMAGE_MAX_BYTES` (10485760) and `RELEASES_WORKSPACE_ALLOWLIST` to `apps/api/plane/settings/common.py`, and document them with `ENABLE_RELEASES` and `RELEASE_IMAGE_PERMITTED_INTERNAL_HOSTS` in `apps/api/.env.example`
- [ ] T002 Add the instance settings `ENABLE_RELEASES` (default `1`) and `RELEASE_IMAGE_PERMITTED_INTERNAL_HOSTS` (default empty) to `apps/api/plane/utils/instance_config_variables/core.py`
- [ ] T003 [P] Pass the new API variables through `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env` and `deployments/aio/community/variables.env`
- [ ] T004 [P] Create the rules package with an empty `apps/api/plane/utils/releases/__init__.py`
- [ ] T005 [P] Add release, item, section, image, activity, content, settings and public changelog types matching contracts/app-api.md and contracts/public-api.md in `packages/types/src/release.ts`, and export them from `packages/types/src/index.ts`
- [ ] T006 [P] Add statuses, error codes, limits and the six reaction emoji in `packages/constants/src/release.ts`, and export them from `packages/constants/src/index.ts`
- [ ] T007 [P] Register a `release` namespace in `packages/i18n/src/constants/namespaces.ts` and create `release.json` with the same initial keys in every folder of `packages/i18n/src/locales/`, using the `translate` skill

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, feature flag, access rules, safe content, and the two public-site changes that plan.md says to prove early

**⚠️ CRITICAL**: No user story work can begin until T012, T018, T019, T020, T021 and T022 are complete. The public-site tasks (T025, T026) block US4 only.

### Models

- [ ] T008 [P] Change existing models in `apps/api/plane/db/models/issue.py`, `project.py`, `webhook.py`, `asset.py` and `intake.py`. Constraints: data-model.md `Issue.release_note_html`, `Issue.release_note_stripped`, `Project.allow_in_releases`, `Webhook.release`, `FileAsset.EntityTypeContext`, `SourceType.CHANGELOG`
- [ ] T009 [P] Create `Release`, `ReleaseEditor`, `ReleaseContributor`, `ReleaseSection`, `ReleaseItem`, `ReleaseReview` and `ReleaseActivity` in `apps/api/plane/db/models/release.py`, with the indexes in data-model.md. Constraints:
  - data-model.md `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.audiences`, `Release.provisional_slug`, `Release.review_round`, `Release.review_requested`, `Release.entitlement`, `Release.approved_content`, `Release.approved_hash`, `Release.scheduled_at`, `Release.scheduled_timezone`, `Release.held_reason`, `Release.held_at`, `Release.first_published_at`, `Release.published_at`, `Release.current_publication`
  - data-model.md `ReleaseEditor.release`, `ReleaseEditor.user`, `ReleaseContributor.release`, `ReleaseContributor.round`, `ReleaseContributor.user`, `ReleaseContributor.reason`, `ReleaseSection.name`
  - data-model.md `ReleaseItem.release`, `ReleaseItem.section`, `ReleaseItem.issue`, `ReleaseItem.issue_project`, `ReleaseItem.issue_label`, `ReleaseItem.audiences`, `ReleaseItem.held_note_html`, `ReleaseItem.source_note_html`, `ReleaseItem.is_hidden`
  - data-model.md `ReleaseReview.action`, `ReleaseActivity.issue`, `ReleaseActivity.project`, `ReleaseActivity.data`
- [ ] T010 Add `ReleasePublication`, `ReleaseSlug`, `ReleaseImage`, `ReleaseDelivery`, `ReleasePreviewCode` and `ReleaseMetricDaily` to `apps/api/plane/db/models/release.py` (after T009). `ReleasePublication.save()` refuses updates. Constraints:
  - data-model.md `ReleasePublication.revision`, `ReleasePublication.reason`, `ReleasePublication.public_content`, `ReleasePublication.public_image_ids`, `ReleaseSlug.workspace`, `ReleaseSlug.slug`
  - data-model.md `ReleaseImage.release`, `ReleaseImage.issue`, `ReleaseImage.source`, `ReleaseImage.source_url`, `ReleaseImage.status`, `ReleaseImage.failure_reason`
  - data-model.md `ReleaseDelivery.release`, `ReleaseDelivery.kind`, `ReleaseDelivery.target_id`, `ReleaseDelivery.status`, `ReleasePreviewCode.code_hash`, `ReleasePreviewCode.expires_at`
  - data-model.md `ReleaseMetricDaily.workspace`, `ReleaseMetricDaily.release`, `ReleaseMetricDaily.date`, `ReleaseMetricDaily.metric`
- [ ] T011 [P] Create `ChangelogSettings`, `ChangelogApprover`, `ChangelogAudience`, `ChangelogSettingsActivity`, `ChangelogSubscriber`, `ChangelogReader` and `ReleaseReaction` in `apps/api/plane/db/models/changelog.py`. Constraints:
  - data-model.md `ChangelogSettings.is_enabled`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_url`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skips_approval`, `ChangelogSettings.section_map`, `ChangelogSettings.default_section`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.feedback_project`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.public_revision`
  - data-model.md `ChangelogApprover.workspace`, `ChangelogApprover.user`, `ChangelogAudience.workspace`, `ChangelogAudience.key`
  - data-model.md `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogReader.workspace`, `ChangelogReader.kind`, `ChangelogReader.external_id`, `ReleaseReaction.item`, `ReleaseReaction.reader`, `ReleaseReaction.emoji`
- [ ] T012 Export the new models from `apps/api/plane/db/models/__init__.py` and run `uv run python manage.py makemigrations db -n releases_and_changelog` to create `apps/api/plane/db/migrations/0126_releases_and_changelog.py` and update `apps/api/migrations_lockfile.txt` (after T008, T009, T010, T011)
- [ ] T013 [P] Add factories for releases, sections, items, settings, audiences and approvers to `apps/api/plane/tests/factories.py` (after T012)
- [ ] T014 [P] Unit tests for version parsing (including numbers too large for the column), append-only and immutable models, and uniqueness in `apps/api/plane/tests/unit/models/test_release_models.py`

### Shared rules

- [ ] T015 [P] Unit tests for the feature flag (self-managed, Cloud allow list), release roles after demotion or removal, and FR-015 visibility in `apps/api/plane/tests/unit/utils/test_release_permissions.py`
- [ ] T016 [P] Unit tests for audience clauses in `apps/api/plane/tests/unit/utils/test_release_audiences.py`: compare the "does this widen visibility" rule with brute force on small audience sets, and check that an unknown audience means nobody
- [ ] T017 [P] Unit tests for safe HTML, rendering, the hash and `public_content` in `apps/api/plane/tests/unit/utils/test_release_content.py`: script, style, event handler and URL scheme cases, hidden targeted headings, and null public content when no public entry remains
- [ ] T018 Implement `releases_enabled(workspace)` and the 404 guard used by all views in `apps/api/plane/utils/releases/feature.py` (R14)
- [ ] T019 Implement release roles, release team, item visibility per FR-015 and hidden counts in `apps/api/plane/utils/releases/permissions.py`. Always read the current workspace role.
- [ ] T020 Implement the release lock, release creation, activity recording and review-round contributor recording in `apps/api/plane/utils/releases/lifecycle.py` (Rule 3, R2). Every later write uses these helpers. Keys, codes and secrets never go into activity data.
- [ ] T021 Implement audience clauses, reader matching and the widening check in `apps/api/plane/utils/releases/audiences.py` (R6)
- [ ] T022 Implement the nh3 allow list, note title extraction, canonical content, hash and public view in `apps/api/plane/utils/releases/content.py` (R6, R10). Images without a ready copy render as their alternative text.

### Keeping the new work-item column private

- [ ] T023 [P] Regression tests in `apps/api/plane/tests/contract/app/test_release_note_board_exposure_app.py`: board responses never return or accept `release_note_html` or `release_note_stripped`, and existing work-item webhook payloads are unchanged
- [ ] T024 Exclude both note columns from the two `Issue` serializers that use `"__all__"` in `apps/api/plane/space/serializer/issue.py`, and from the work-item webhook payload built in `apps/api/plane/bgtasks/webhook_task.py` (F7, FR-018)

### Public site groundwork

- [ ] T025 [P] Move `InstanceProvider` out of `apps/space/app/providers.tsx` into a new pathless layout `apps/space/app/instance-layout.tsx` around the existing routes in `apps/space/app/routes.ts`. Then check that boards and sign-in still work (F1, R4).
- [ ] T026 [P] Add the runtime API address (`API_BASE_URL`, then `VITE_API_BASE_URL`, then `http://api:8000`) in `apps/space/lib/server/api.server.ts`. Set `API_BASE_URL` for the space service in `docker-compose.yml`, `deployments/cli/community/docker-compose.yml`, `deployments/aio/community/supervisor.conf` and `apps/space/.env.example` (F2, R4).

**Checkpoint**: Migration applies, the core rules pass their tests, and user stories can begin

---

## Phase 3: User Story 1 - Assemble a release from many projects (Priority: P1) 🎯 MVP

**Goal**: Members create releases, add items by search or paste from many projects, and invite editors, without learning anything about items they cannot access.

**Independent Test**: Create a release, add items by search and by paste from several projects, and check the rows, the unresolved list and what each kind of member sees (quickstart scenarios 2 and 3).

### Tests for User Story 1

- [ ] T027 [P] [US1] Unit tests for identifier and link parsing, FR-010 resolution and label-to-section mapping in `apps/api/plane/tests/unit/utils/test_release_items.py`. Missing, secret, archived, draft and other-workspace items must give identical results.
- [ ] T028 [P] [US1] Contract tests for release list, create, read, update, editors and transfer in `apps/api/plane/tests/contract/app/test_release_app.py`: Guests refused, `status` ignored in bodies, sorting per FR-006, and the same empty result for an inaccessible and an unknown project filter
- [ ] T029 [P] [US1] Contract tests for item search, resolve, add and remove in `apps/api/plane/tests/contract/app/test_release_items_app.py`: the 500-line limit, duplicates, a fixed number of queries, hidden items for non-team members, and **Allow in releases**

### Implementation for User Story 1

- [ ] T030 [US1] Implement parsing, bulk resolution, adding, removing and section placement in `apps/api/plane/utils/releases/items.py` (FR-009 to FR-012, FR-016, FR-022). Apply FR-010 again to each id when adding.
- [ ] T031 [US1] Implement the generated draft (title and first description paragraph) and the effective note in `apps/api/plane/utils/releases/notes.py` (FR-020)
- [ ] T032 [US1] Add release, section and item serializers in `apps/api/plane/app/serializers/release.py`, with only the item fields listed in contracts/app-api.md (FR-013)
- [ ] T033 [US1] Add list, create, detail, update, editors and transfer views in `apps/api/plane/app/views/release/base.py` and routes in `apps/api/plane/app/urls/release.py`, included from `apps/api/plane/app/urls/__init__.py`. An admin can assign a new owner when the old one has left.
- [ ] T034 [US1] Add `item-search`, `items/resolve`, `items` and item update and delete views in `apps/api/plane/app/views/release/item.py`. Return `flag` for deleted or archived work items, and accept `keep_without_source` (after T030, T031, T032)
- [ ] T035 [US1] Add the activity endpoint, filtered per FR-015, in `apps/api/plane/app/views/release/activity.py`
- [ ] T036 [P] [US1] Accept `allow_in_releases` only from project admins, not from workspace admins outside the project, in `apps/api/plane/app/views/project/base.py` and `apps/api/plane/app/serializers/project.py` (F9, FR-011)
- [ ] T037 [P] [US1] Return `is_releases_enabled` from `apps/api/plane/license/api/views/instance.py` and add it to `packages/types/src/instance/base.ts`
- [ ] T038 [US1] Add the API client in `apps/web/services/release.service.ts`, stores in `apps/web/store/release/`, registration in `apps/web/store/root.store.ts` and a hook in `apps/web/hooks/store/use-release.ts`
- [ ] T039 [US1] Add the Releases sidebar entry (hidden for Guests and when the feature is off) in `packages/constants/src/workspace.ts` and `apps/web/components/workspace/sidebar/`, and the routes `releases` and `releases/:releaseId` in `apps/web/app/routes/core.ts` with pages under `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/`
- [ ] T040 [P] [US1] Build the list, filters, version badge and create dialog in `apps/web/components/releases/list/` (after T038)
- [ ] T041 [P] [US1] Build the release editor with item rows, hidden-item count, flagged entries, search picker, editor management and ownership transfer in `apps/web/components/releases/editor/` (after T038)
- [ ] T042 [US1] Build the paste dialog in `apps/web/components/releases/editor/paste-items-modal.tsx`: resolved rows, one identical message for unresolved lines, counts, and the FR-014 notice for secret projects
- [ ] T043 [P] [US1] Build the activity feed in `apps/web/components/releases/activity/` (after T038)
- [ ] T044 [P] [US1] Add the **Allow in releases** switch, shown for secret projects with its explanation, in `apps/web/components/project/form.tsx`
- [ ] T045 [US1] Add the strings for this story to every `packages/i18n/src/locales/<lang>/release.json` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: A release can be assembled from many projects

---

## Phase 4: User Story 2 - Write and polish release notes (Priority: P1)

**Goal**: Notes are written on work items or in the release editor, arranged in sections, targeted, and illustrated with images copied safely into Plane.

**Independent Test**: Add items with and without notes, edit from both places, move items between sections, add images, and check both places (quickstart scenarios 4 and 5).

### Tests for User Story 2

- [ ] T046 [P] [US2] Unit tests for note saving, the visible-character limit, accepting drafts by hash, held text and accept or ignore in `apps/api/plane/tests/unit/utils/test_release_notes.py`
- [ ] T047 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_release_notes_app.py`: an editor outside the project changes only the note, appears in the work item's activity, is not subscribed to the work item and gains no access. Sections, drafts and audiences are covered too.
- [ ] T048 [P] [US2] Unit tests in `apps/api/plane/tests/unit/utils/test_release_images.py`: file detection with disguised files, address policy at every hop, rebinding, URLs with credentials, size, redirect and time limits, and the same reason for every unreachable address
- [ ] T049 [P] [US2] Contract tests for upload, publish log, retry and image access in `apps/api/plane/tests/contract/app/test_release_images_app.py`

### Implementation for User Story 2

- [ ] T050 [US2] Add one shared function for saving a work item's note, plus accept, ignore and accept-all, in `apps/api/plane/utils/releases/notes.py`. It locks the affected releases in id order, then the work item, and records a content contributor for each release still following the note (R2, FR-019 to FR-021).
- [ ] T051 [US2] Read and write `release_note_html` in work-item detail and `PATCH`, not in lists, through T050 in `apps/api/plane/app/serializers/issue.py` and `apps/api/plane/app/views/issue/base.py`
- [ ] T052 [US2] Track Release note changes, with the release when there is one, in `apps/api/plane/bgtasks/issue_activities_task.py`. Edits made from a release pass `notification=False` (F8).
- [ ] T053 [US2] Add the `note`, `accept-drafts` and `source-note` actions to `apps/api/plane/app/views/release/item.py`
- [ ] T054 [US2] Add section create, update, reorder and delete in `apps/api/plane/app/views/release/section.py`. A section that has items cannot be deleted.
- [ ] T055 [US2] Add audience management for admins and the read-only `changelog-audiences/` list for Members in `apps/api/plane/app/views/release/audience.py`. Refuse deletion of an audience in use. Constraints: data-model.md `ChangelogAudience.key`
- [ ] T056 [US2] Accept `audiences` on releases, sections and items, and return `visible_to`, in `apps/api/plane/app/serializers/release.py` (FR-083)
- [ ] T057 [US2] Add an optional policy callback, checked for every resolved address on every hop, to `apps/api/plane/utils/url_security.py` and `apps/api/plane/utils/ip_address.py`. Existing callers keep their behaviour.
- [ ] T058 [US2] Implement type detection, the R7 address policy, the shared 30 s deadline and storage of copies in `apps/api/plane/utils/releases/images.py`. Pass `extra_args={}` to storage uploads (F14). Read uploads back and check them the same way. Constraints: data-model.md `ReleaseImage.status`, `ReleaseImage.failure_reason`, `ReleaseImage.source_url`
- [ ] T059 [US2] Add the copy task with a hard time limit, queued on commit when a note or intro is saved, and the sweep that fails rows pending for over 2 minutes, in `apps/api/plane/bgtasks/release_image_task.py`. Register both in `apps/api/plane/settings/common.py` and `apps/api/plane/celery.py`.
- [ ] T060 [US2] Add upload, uploaded, retry, publish log and redirect views in `apps/api/plane/app/views/release/image.py`, and refuse `RELEASE_IMAGE` assets in the generic endpoints of `apps/api/plane/app/views/asset/v2.py`. Allow at most 100 images per release.
- [ ] T061 [US2] Add `releases/{id}/content/` (rendered content, audiences, hash, image problems) in `apps/api/plane/app/views/release/content.py`
- [ ] T062 [P] [US2] Add the Release note field under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`, and its activity entry in `apps/web/components/issues/issue-detail/issue-activity/activity/actions/`
- [ ] T063 [US2] Add note and intro editing, the *Draft from work item* mark, accept one or all, and new-text-available prompts in `apps/web/components/releases/editor/notes/`
- [ ] T064 [US2] Add section create, rename, reorder and remove, moving items, and audience pickers that show who will see each entry in `apps/web/components/releases/editor/sections/`
- [ ] T065 [US2] Show image status while pending, clear failure messages, retry and the publish log in `apps/web/components/releases/publish-log/`
- [ ] T066 [US2] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: Notes can be written, arranged and illustrated from both places

---

## Phase 5: User Story 3 - Review, schedule and publish under embargo (Priority: P1)

**Goal**: A release is submitted, approved by someone independent, scheduled, and published exactly once at the set time.

**Independent Test**: Take a release through every status with different people and check publication around the set time (quickstart scenarios 6 and 7). Checks on the page and feed need US4, and checks on the widget need US7.

### Tests for User Story 3

- [ ] T067 [P] [US3] Table-driven unit tests for every status, action and role, including demoted and removed users, in `apps/api/plane/tests/unit/utils/test_release_lifecycle.py`
- [ ] T068 [P] [US3] Unit tests for approver eligibility in `apps/api/plane/tests/unit/utils/test_release_approval.py`: ownership transfer, removed editor, send-back by a colleague, and work-item note edits
- [ ] T069 [P] [US3] Unit tests in `apps/api/plane/tests/unit/utils/test_release_publishing.py`: concurrent publish, unschedule and edit, retry, one second before the time, entitlement lost, feature or changelog turned off and on, and address collisions
- [ ] T070 [P] [US3] Contract tests for lifecycle endpoints in `apps/api/plane/tests/contract/app/test_release_lifecycle_app.py`: each error code in contracts/app-api.md, daylight-saving gap and repeated time, and a past time
- [ ] T071 [P] [US3] Contract tests for enabling the changelog, approval settings and approvers in `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`, including refusal for a listed approver who is not an admin

### Implementation for User Story 3

- [ ] T072 [US3] Add `changelog-settings/` for `is_enabled`, `require_approval` and `patch_skips_approval`, plus approvers and settings activity, in `apps/api/plane/app/views/release/settings.py` and `apps/api/plane/app/serializers/release.py`. The first enable creates the widget key. Constraints: data-model.md `ChangelogSettings.widget_key`
- [ ] T073 [US3] Implement submit, approve, send back, withdraw, schedule, unschedule, archive and restore, following the transition table in data-model.md, in `apps/api/plane/utils/releases/lifecycle.py`. Include hash checks, holding text, new rounds, and time zones per R17. Refuse to submit, schedule or publish while a flagged entry is neither removed nor kept (409 `items_flagged` with `item_ids`).
- [ ] T074 [US3] Apply FR-032 and FR-045 to item, audience, section and version changes in `apps/api/plane/utils/releases/items.py`, `apps/api/plane/utils/releases/audiences.py` and `apps/api/plane/utils/releases/lifecycle.py`: return `confirmation_required` with its consequences first, then return the release to `draft`
- [ ] T075 [US3] Implement `publish_release()` in `apps/api/plane/utils/releases/publishing.py`: database clock, locked row, entitlement check, publication, address per R15, `public_revision` increase and one activity row, with no network calls (R3)
- [ ] T076 [US3] Create `ReleaseDelivery` rows at first publication in `apps/api/plane/utils/releases/publishing.py`. Add the claim, the "still published and public" check, cancel, sweep and a sender lookup by kind in `apps/api/plane/bgtasks/release_delivery_task.py`. The senders are added in T135 and T154.
- [ ] T077 [US3] Move scheduled releases back and notify the owner when the changelog or the feature is turned off, in `apps/api/plane/utils/releases/feature.py`. The changelog switch calls it in the same transaction (R14).
- [ ] T078 [US3] Add `publish_due_releases`, which also repeats the hold as a safety net, in `apps/api/plane/bgtasks/release_publish_task.py`. Schedule it in `apps/api/plane/celery.py` and add this and the delivery task to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`.
- [ ] T079 [US3] Add the lifecycle actions, archive, restore and `changes/` in `apps/api/plane/app/views/release/lifecycle.py`, with error codes from contracts/app-api.md
- [ ] T080 [US3] Create in-app notifications for review requests, decisions, changes after approval, held releases and no eligible approver in `apps/api/plane/utils/releases/lifecycle.py`. Return `entity_name="release"` rows from `apps/api/plane/app/views/notification/base.py` (F10, R13).
- [ ] T081 [P] [US3] Add a release card to `apps/web/components/workspace-notifications/sidebar/notification-card/` and its type to `packages/types/src/workspace-notifications.ts`
- [ ] T082 [US3] Build the review screen with the full rendered content, audiences, images, comparison with the approved version, approve, send back and withdraw in `apps/web/components/releases/review/`
- [ ] T083 [US3] Build the publish and schedule dialogs with the final content, time zone and offset, image problems and consequences to confirm in `apps/web/components/releases/schedule/`
- [ ] T084 [US3] Add the workspace settings entry in `packages/constants/src/settings/workspace.ts`, the route in `apps/web/app/routes/core.ts`, the page under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/` and the client in `apps/web/services/changelog-settings.service.ts`. Build the on/off, approval, approver and audience sections in `apps/web/components/changelog-settings/`.
- [ ] T085 [US3] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: Releases publish once, on time, and only when entitled

---

## Phase 6: User Story 4 - Read the public changelog (Priority: P1)

**Goal**: Anyone can read published public content on the page and feed, and nothing else.

**Independent Test**: Publish releases with public and targeted content, then read the list, release pages and feed as an anonymous visitor (quickstart scenarios 7 and 15).

### Tests for User Story 4

- [ ] T086 [P] [US4] Contract tests for list, release, feed and images in `apps/api/plane/tests/contract/app/test_changelog_public_app.py`. Compare full responses for scheduled, archived, fully targeted and unknown releases, which must be identical.
- [ ] T087 [P] [US4] Unit tests for cached reads in `apps/api/plane/tests/unit/utils/test_changelog_public_cache.py`: archive, hide, narrow and turn off, then read, plus publication at read time
- [ ] T088 [P] [US4] Contract tests for changes after publishing in `apps/api/plane/tests/contract/app/test_release_corrections_app.py`: rename with redirect, hide, narrow, refusal to widen or add, and private edits until **Update published notes**

### Implementation for User Story 4

- [ ] T089 [US4] Implement settings lookup, publication of due releases, and cached reads keyed by `public_revision` in `apps/api/plane/utils/releases/public.py` (R5). Read only `public_content`, and cache reaction counts separately for 30 s.
- [ ] T090 [US4] Generate the RSS 2.0 feed of 50 releases, with control characters removed, in `apps/api/plane/utils/releases/public.py` (FR-063)
- [ ] T091 [US4] Add list, release, feed and image views in `apps/api/plane/space/views/changelog.py` and routes in `apps/api/plane/space/urls/changelog.py`, included from `apps/api/plane/space/urls/__init__.py`. Give them no session authentication and no per-IP limit (F3). Images redirect to a 30 s link after checking the current publication.
- [ ] T092 [US4] Implement the metadata, restriction and **Update published notes** revisions, and redirects from old addresses, in `apps/api/plane/utils/releases/publishing.py`. Add `update-published` to `apps/api/plane/app/views/release/lifecycle.py` (R6, FR-043 to FR-045).
- [ ] T093 [P] [US4] Add the public changelog client in `packages/services/src/changelog/`, exported from `packages/services/src/index.ts`, with vitest tests in the same folder
- [ ] T094 [US4] Add the list, release and feed routes in `apps/space/app/routes.ts` and `apps/space/app/[workspaceSlug]/changelog/`, outside the instance layout. Loaders never forward cookies. Return the caching headers, 404s and 301s in contracts/public-api.md.
- [ ] T095 [US4] Build the page header, release list, release, sections, reaction totals and not-found view in `apps/space/components/changelog/`
- [ ] T096 [US4] Let published changelog pages opt out of the `noindex` set in `apps/space/app/root.tsx` through a route `handle`, and keep it on every other page
- [ ] T097 [US4] Add unpublished-changes status, hide, narrow, **Update published notes** with confirmation, archive, restore and the public link to `apps/web/components/releases/editor/published/`
- [ ] T098 [US4] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: US1 to US4 together replace an external changelog page

---

## Phase 7: User Story 5 - Publish a hotfix at 2am (Priority: P2)

**Goal**: A genuine patch release can be published from draft without review, and this is recorded.

**Independent Test**: Publish a patch release from draft, then try the same with releases that do not qualify (quickstart scenario 9).

- [ ] T099 [P] [US5] Unit tests in `apps/api/plane/tests/unit/utils/test_release_patch.py`: no published release in the line, a different name, the setting turned off, a version changed during review or after send-back, and qualification lost before the scheduled time
- [ ] T100 [US5] Implement FR-029, FR-030 and FR-033 in `apps/api/plane/utils/releases/lifecycle.py`: the patch entitlement, `approval_required` with a reason, the "without review" record, and notifications to approvers on scheduling and publishing
- [ ] T101 [US5] Check the patch entitlement again at publish time, and hold the release if it is lost, in `apps/api/plane/utils/releases/publishing.py` (FR-038)
- [ ] T102 [US5] Offer publishing without review, or explain why approval is needed, in `apps/web/components/releases/schedule/`, and show "published without review" in `apps/web/components/releases/activity/`
- [ ] T103 [US5] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: On-call engineers can ship a patch release alone

---

## Phase 8: User Story 6 - Preview on the real page (Priority: P2)

**Goal**: Signed-in members see unpublished releases in place, and nobody else can receive them.

**Independent Test**: Compare what a release team member, another Member, a Guest, a member of another workspace and an anonymous visitor see, in every order (quickstart scenario 8). Entering a code in the widget is completed in US7 (T126).

- [ ] T104 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_changelog_preview_app.py`: every kind of visitor in both orders, identical empty responses for visitors with no access and unknown workspaces, `private, no-store`, and preview images per FR-015
- [ ] T105 [P] [US6] Tests for preview codes in `apps/api/plane/tests/contract/app/test_release_preview_codes_app.py`: shown once, expiry, revocation, and a creator who leaves the release team
- [ ] T106 [US6] Add the session-based `preview/` and `preview/images/` views in `apps/api/plane/space/views/changelog.py`, separate from the cached reads
- [ ] T107 [US6] Implement creating, checking and revoking preview codes in `apps/api/plane/utils/releases/readers.py`, with views in `apps/api/plane/app/views/release/preview.py`. Store only the hash. Constraints: data-model.md `ReleasePreviewCode.code_hash`, `ReleasePreviewCode.expires_at`
- [ ] T108 [US6] After hydration, request the preview with credentials and merge it in place with a "Preview" ribbon, on list, release and 404 pages, in `apps/space/components/changelog/preview/`. Put the merge logic, with tests, in `packages/services/src/changelog/`.
- [ ] T109 [US6] Add the preview link and preview code dialog, with the FR-057 warning, in `apps/web/components/releases/preview/`
- [ ] T110 [US6] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: Members preview on the real page, and visiting order never matters

---

## Phase 9: User Story 10 - Configure the changelog (Priority: P2)

**Goal**: Admins manage branding, sections, keys, feedback and image hosts. On/off, approvals and audiences were delivered with US2 and US3.

**Independent Test**: Change each setting as an admin and see its effect, then try the same as a Member (quickstart scenarios 1 and 12).

- [ ] T111 [P] [US10] Contract tests in `apps/api/plane/tests/contract/app/test_changelog_settings_full_app.py`: secrets returned once and never in reads, logs or activity, host rules on Cloud and self-managed, feedback project access, and activity for each change listed in FR-085
- [ ] T112 [US10] Add branding, section map, default section, feedback project and internal image hosts to `apps/api/plane/app/views/release/settings.py` and `apps/api/plane/app/serializers/release.py`. Increase `public_revision` when readers are affected. Constraints: data-model.md `ChangelogSettings.accent_color`, `ChangelogSettings.back_url`, `ChangelogSettings.section_map`, `ChangelogSettings.default_section`, `ChangelogSettings.feedback_project`, `ChangelogSettings.internal_image_hosts`
- [ ] T113 [US10] Add regeneration of the widget key and identity secret (formats in R8) in `apps/api/plane/app/views/release/settings.py`. The old key stops working at once. Constraints: data-model.md `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret_encrypted`
- [ ] T114 [US10] Support `CHANGELOG_LOGO` upload by workspace admins in `apps/api/plane/app/views/asset/v2.py`, and return `logo_url` from `apps/api/plane/utils/releases/public.py`
- [ ] T115 [US10] Validate the permitted hosts, and hold scheduled releases when `ENABLE_RELEASES` is turned off, in `apps/api/plane/license/api/views/configuration.py`
- [ ] T116 [P] [US10] Add the Releases screen with the feature switch and permitted image hosts, explaining their effect, in `apps/admin/app/(all)/(dashboard)/releases/`, with its route in `apps/admin/app/routes.ts`, its menu entry in `apps/admin/hooks/use-sidebar-menu/` and its keys in `packages/types/src/instance/`
- [ ] T117 [US10] Add the branding, sections, widget and identity, feedback, image hosts and activity sections to `apps/web/components/changelog-settings/`. Include the snippet, the Node and Python signing examples with the FR-077 warning, and a note on caches that ignore `s-maxage`.
- [ ] T118 [US10] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: Every setting in FR-059 and FR-070 to FR-085 can be managed by admins only

---

## Phase 10: User Story 7 - "What's new" widget with targeted entries (Priority: P2)

**Goal**: Customers embed a small script that shows public entries, and targeted entries to readers their backend vouches for.

**Independent Test**: Embed the widget in a plain page on another port and compare anonymous readers, readers with different audiences, and forged or expired tokens (quickstart scenarios 10 to 12).

### Tests for User Story 7

- [ ] T119 [P] [US7] Unit tests for identity tokens in `apps/api/plane/tests/unit/utils/test_changelog_identity.py`: wrong key, algorithm, workspace or lifetime, a future `iat`, unknown audiences, and a missing or unreadable secret
- [ ] T120 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_changelog_widget_app.py`: old key after regeneration, audience A then B, preview codes, CORS without credentials, ETag, and no use of a Plane session
- [ ] T121 [P] [US7] Unit tests in `apps/api/plane/tests/unit/middleware/test_changelog_widget_cors.py` showing that only the widget prefix gets the open CORS rule

### Implementation for User Story 7

- [ ] T122 [US7] Implement token checks, the in-process secret cache, reader records and read positions in `apps/api/plane/utils/releases/readers.py` (R8, FR-073 to FR-076). Constraints: data-model.md `ChangelogReader.kind`, `ChangelogReader.external_id`
- [ ] T123 [US7] Add `apps/api/plane/middleware/changelog_widget_cors.py`, then register it and exclude its prefix from the global rule in `apps/api/plane/settings/common.py` (R9)
- [ ] T124 [US7] Add `entries/` and `read/` in `apps/api/plane/space/views/changelog_widget.py`, with routes in `apps/api/plane/space/urls/changelog.py`. Check the key before reading any content. Use the shared cache only for the public view, and `private, no-store` for identified views.
- [ ] T125 [US7] Add signed image links valid for up to 1 hour, with entitlement checked again on use, in `apps/api/plane/utils/releases/readers.py` and `apps/api/plane/space/views/changelog.py` (FR-058)
- [ ] T126 [US7] Accept `X-Plane-Preview-Code`, limited to that one release, in `apps/api/plane/space/views/changelog_widget.py`. Limit failed codes in `apps/api/plane/throttles/changelog.py` (needs T107).
- [ ] T127 [P] [US7] Create `packages/changelog-widget/` (`package.json`, `tsconfig.json`, `tsdown.config.ts` building one IIFE file, vitest) with catalog dependencies only, and update `pnpm-lock.yaml`
- [ ] T128 [US7] Write vitest tests in `packages/changelog-widget/src/`: host page isolation, failed and slow API, unread count, queued calls, and theme override
- [ ] T129 [US7] Implement the API client, queued calls, `identify`, `preview`, `open`, `close`, badge, panel, theme and browser read position in `packages/changelog-widget/src/`, meeting the guarantees in contracts/widget.md
- [ ] T130 [US7] Serve the built script, with the API address filled in, from `apps/space/app/changelog-widget.ts`. Bundle it at build time so the container needs no extra files, add the package to `apps/space/package.json` and the route to `apps/space/app/routes.ts`.

**Checkpoint**: The widget works on any site, and targeted entries reach only their audience

---

## Phase 11: User Story 8 - Subscribe to email updates (Priority: P3)

**Goal**: Readers subscribe with confirmation and get at most one email per release.

**Independent Test**: Subscribe, confirm, publish, correct, unsubscribe and publish again (quickstart scenario 13).

- [ ] T131 [P] [US8] Contract tests in `apps/api/plane/tests/contract/app/test_changelog_subscribe_app.py`: identical responses for new and existing addresses, single use and 48 h expiry, limits per IP, address and changelog, GET never unsubscribes, and admin-only subscriber access
- [ ] T132 [P] [US8] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_release_delivery_task.py`: one email per subscriber despite retries, none after a correction or republish, cancelled after archive, and public content only
- [ ] T133 [US8] Implement subscribe, confirm, unsubscribe and token handling in `apps/api/plane/utils/releases/readers.py` (R11). Constraints: data-model.md `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.unsubscribe_token`
- [ ] T134 [US8] Add the confirmation email task in `apps/api/plane/bgtasks/changelog_subscription_task.py` and the template `apps/api/templates/emails/changelog/confirm.html`, containing no text from the submitter
- [ ] T135 [US8] Add the email sender to `apps/api/plane/bgtasks/release_delivery_task.py` and the template `apps/api/templates/emails/changelog/release.html`, with the one-click unsubscribe headers. Claim the row before SMTP, and do not retry after a crash mid-send (R3).
- [ ] T136 [US8] Add the subscribe, confirm and both unsubscribe endpoints to `apps/api/plane/space/views/changelog.py`, with the R12 limits in `apps/api/plane/throttles/changelog.py`. Return `subscribe_available` as false without email settings.
- [ ] T137 [US8] Add the subscriber list and removal for admins in `apps/api/plane/app/views/release/settings.py`, and their UI in `apps/web/components/changelog-settings/`
- [ ] T138 [P] [US8] Delete unconfirmed subscriptions after 7 days in `apps/api/plane/bgtasks/cleanup_task.py`, and schedule it in `apps/api/plane/celery.py`
- [ ] T139 [US8] Add the subscribe form in `apps/space/components/changelog/`, and confirm and unsubscribe pages with a button and the token in the URL fragment in `apps/space/app/[workspaceSlug]/changelog/`
- [ ] T140 [US8] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: Subscribers get exactly one email per release

---

## Phase 12: User Story 9 - React and send feedback (Priority: P3)

**Goal**: Readers react to entries, and identified readers send feedback to Intake.

**Independent Test**: React and send feedback as anonymous and identified readers, then check counts and Intake (quickstart scenario 14).

- [ ] T141 [P] [US9] Contract tests in `apps/api/plane/tests/contract/app/test_changelog_reactions_feedback_app.py`: replace and remove a reaction, refusal for entries the reader cannot see, limits, feedback without an email claim, name and email only from the token, and HTML in feedback treated as text
- [ ] T142 [US9] Implement reactions in `apps/api/plane/utils/releases/readers.py`, with endpoints in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/views/changelog_widget.py`. Constraints: data-model.md `ReleaseReaction.emoji`
- [ ] T143 [US9] Implement feedback as a pending Intake item with `source=CHANGELOG`, a link to the release and the FR-079 title in `apps/api/plane/utils/releases/readers.py`, with its endpoint in `apps/api/plane/space/views/changelog_widget.py`. Offer it only when FR-080 is met.
- [ ] T144 [US9] Add the reaction and feedback limits from R12 to `apps/api/plane/throttles/changelog.py`
- [ ] T145 [P] [US9] Show the source "Changelog feedback" by updating `packages/types/src/inbox.ts`, `apps/web/components/inbox/content/issue-root.tsx` and `apps/web/components/issues/issue-detail/issue-activity/activity/actions/default.tsx`
- [ ] T146 [P] [US9] Add the reaction control to `apps/space/components/changelog/`
- [ ] T147 [P] [US9] Add reactions and the feedback form, with tests, to `packages/changelog-widget/src/`
- [ ] T148 [US9] Return reaction counts, including those on targeted entries, to people who can see them in Plane from `apps/api/plane/app/serializers/release.py`, and show them in `apps/web/components/releases/editor/published/`
- [ ] T149 [US9] Add the strings for this story to every locale in `packages/i18n/src/locales/` with the `translate` skill, and run the sync check

**Checkpoint**: All user stories are functional

---

## Phase 13: Integrations and Measurements

**Purpose**: Requirements that belong to no single story: the public API (FR-086), the webhook (FR-042) and measurements (FR-089)

- [ ] T150 [P] Contract tests in `apps/api/plane/tests/contract/api/test_release_api.py`: the same rights and unresolved results as the app, `status` ignored, `confirmation_required`, and `release_note_html` on work items
- [ ] T151 Add the five operations in contracts/external-api.md in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/serializers/release.py` and `apps/api/plane/api/urls/release.py`, with drf-spectacular documentation. Reuse `apps/api/plane/utils/releases/`.
- [ ] T152 Read and write `release_note_html` through T050 in `apps/api/plane/api/serializers/issue.py` and `apps/api/plane/api/views/issue.py`. Keep T023 passing.
- [ ] T153 [P] Unit tests for the webhook in `apps/api/plane/tests/unit/bg_tasks/test_release_webhook.py`: sent once per webhook, the same `delivery_id` on retries, targeting marked at every level, and only webhooks that opted in
- [ ] T154 Add the webhook sender to `apps/api/plane/bgtasks/release_delivery_task.py`, reusing the signing, protected fetch and logging in `apps/api/plane/bgtasks/webhook_task.py`
- [ ] T155 Add `release` to `apps/api/plane/app/serializers/webhook.py` and `apps/api/plane/app/views/webhook/base.py`
- [ ] T156 [P] Add the release event to `packages/types/src/webhook.ts` and `apps/web/components/web-hooks/form/individual-event-options.tsx`. The "all events" choice in `form.tsx` must not turn it on.
- [ ] T157 [P] Unit tests in `apps/api/plane/tests/unit/utils/test_release_metrics.py`: totals add up under concurrent writes and contain no note text or reader ids
- [ ] T158 Add an atomic daily counter in `apps/api/plane/utils/releases/public.py`. Add the page, widget and email-open counters, with limits, in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/views/changelog_widget.py`. Count feed fetches, reactions, feedback, paste and search adds, hand-written notes and draft-to-published time where they happen in `apps/api/plane/utils/releases/`.
- [ ] T159 Send the page-view event from `apps/space/components/changelog/` and the widget-open event from `packages/changelog-widget/src/`, and add the open pixel to `apps/api/templates/emails/changelog/release.html`
- [ ] T160 Push instance totals only from `apps/api/plane/license/bgtasks/telemetry_metrics.py` (R16)

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [ ] T161 Add a test covering every public endpoint in `apps/api/plane/tests/contract/app/test_changelog_secrecy_app.py`: before publication, responses equal those for a release that does not exist, and no targeted entry reaches a reader outside its audiences in any request order (SC-005, SC-007)
- [ ] T162 [P] Add a test in `apps/api/plane/tests/contract/app/test_release_feature_flag_app.py` that every app, v1, public and widget route returns 404 when the feature is off and that data is kept (FR-088)
- [ ] T163 Review `apps/api/plane/app/views/release/`, `apps/api/plane/space/views/changelog.py`, `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/api/views/release.py` against the seven Design Rules in plan.md, and fix what does not comply
- [ ] T164 [P] Check keyboard use, labels and colour contrast in `apps/space/components/changelog/`, `apps/web/components/releases/` and `packages/changelog-widget/src/`
- [ ] T165 [P] Document the new variables and the space service's `API_BASE_URL` in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`, and note that the Helm chart, kept outside this repository, needs the same change
- [ ] T166 Run every command under "Automated checks" in `specs/001-releases-public-changelog/quickstart.md` and fix failures
- [ ] T167 Run the 15 scenarios and the extra checks for images, publisher outage, speed and server rendering in `specs/001-releases-public-changelog/quickstart.md`, and record any result that differs

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Needs Setup. Blocks all user stories.
- **User stories (Phases 3–12)**: Need Foundational, plus the stories listed below.
- **Integrations (Phase 13)**: T151 needs US1 and US3 (for returning a release to draft). T152 needs US2. The webhook needs US3. The metrics need US4, US7, US8 and US9.
- **Polish (Phase 14)**: Needs all stories being shipped.

### User Story Dependencies

```text
Foundational ─> US1 ─> US2 ─> US3 ─┬─> US4 ─┬─> US6 ─┐
                                   │        ├────────┴─> US7 ─> US9
                                   │        └─> US8       │
                                   ├─> US5                │
                                   └─> US10 ──────────────┘
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | — | |
| US2 (P1) | US1 | Notes are edited on release items |
| US3 (P1) | US2 | Accepted drafts, finished images and rendered content are conditions for publishing |
| US4 (P1) | US3 | Reads publications |
| US5 (P2) | US3 | Adds a second path to publishing |
| US6 (P2) | US4 | Previews appear on the public page |
| US10 (P2) | US3 | Extends the settings page. The logo task (T114) also needs US4. |
| US7 (P2) | US4, US6, US10 | Shared reads, preview codes (only T126) and the identity secret |
| US8 (P3) | US4 | Form on the public page. Uses the outbox from US3. |
| US9 (P3) | US7, US10 | Identified readers and the feedback project |

Each story can still be tested on its own once the stories it needs are in place.

### Within Each User Story

- Tests first, and failing, before implementation
- Rules in `utils/releases/`, then views, then UI, then translations
- Tasks that change the same file run in the order listed. The most shared files are `lifecycle.py`, `publishing.py`, `readers.py`, `app/serializers/release.py` and `space/views/changelog.py`.

### Parallel Opportunities

- **Setup**: T003 to T007
- **Foundational**: T008, T009 and T011 together. After T012, all test tasks together. T025 and T026 at any time.
- **After US3**: US4, US5 and US10 by different people
- **After US4**: US6 and US8 by different people
- **Integrations**: public API, webhook and metrics are mostly separate

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-007 (releases) | T009, T019, T020, T033, T040, T073 |
| FR-008 to FR-016 (adding items) | T030, T034, T036, T044, T042 |
| FR-017 to FR-023 (notes) | T022, T024, T031, T050, T051, T052, T054 |
| FR-024 to FR-028, FR-031, FR-032 (review) | T072, T073, T074, T080, T082 |
| FR-029, FR-030, FR-033 (patch releases) | T100, T101, T102 |
| FR-034 to FR-041 (scheduling and publishing) | T075, T077, T078, T079, T083, T161 |
| FR-042 (page, email, webhook) | T076, T135, T154, T155, T156 |
| FR-043 to FR-046 (after publishing) | T092, T089, T097 |
| FR-047 to FR-054 (images) | T057, T058, T059, T060, T065, T112, T116 |
| FR-055 to FR-058 (preview) | T106, T107, T108, T125, T126 |
| FR-059 to FR-064 (public page and feed) | T089, T090, T091, T094, T095, T096, T112 |
| FR-065 to FR-069 (email updates) | T133, T134, T135, T136, T137, T138, T139 |
| FR-070 to FR-077 (widget and identity) | T072, T113, T117, T122, T123, T124, T129, T130 |
| FR-078 to FR-081 (reactions and feedback) | T142, T143, T144, T146, T147 |
| FR-082 to FR-084 (audiences) | T021, T055, T056, T064, T084 |
| FR-085 (settings access and history) | T072, T112, T113 |
| FR-086 (public API) | T151, T152 |
| FR-087 (activity) | T020, T035, T043 |
| FR-088 (feature flag) | T002, T018, T077, T115, T162 |
| FR-089 (measurements) | T158, T159, T160 |

---

## Parallel Examples

```text
US1   Tests: T027, T028, T029
      API beside the main track: T036, T037
      UI after T038: T040, T041, T043, T044
US2   Tests: T046, T047, T048, T049
      UI beside the image work: T062
US3   Tests: T067, T068, T069, T070, T071
      UI: T081
US4   Tests: T086, T087, T088
      Client: T093
US5   Test T099 beside the US4 or US10 work
US6   Tests: T104, T105
US10  Test T111 and admin screen T116
US7   Tests: T119, T120, T121, with the widget package T127
US8   Tests: T131, T132, with cleanup T138
US9   After T142 and T143: T145, T146, T147
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational.
2. Complete US1, then stop and validate it. It already replaces the spreadsheet for assembling a release.
3. US1 is the first increment to demonstrate, but it publishes nothing. **The smallest release worth giving customers is US1 to US4**, as spec.md states.

### Incremental Delivery

Each step can be merged behind the feature flag.

| Step | Adds | Milestone in plan.md |
|---|---|---|
| Setup, Foundational | Data model and rules | 2027-01-29 |
| US1, US2, US3 | Assemble, write, approve, publish | 2027-02-12 |
| US4, US5, US6, US10 | Public page, hotfix path, preview, settings | 2027-02-19 |
| US7, US9 | Widget, reactions, feedback | 2027-02-26 |
| US8, Integrations, Polish | Email, public API, webhook, measurements | 2027-03-08 (Cloud beta) |

US9 may be done before US8. They have the same priority and do not depend on each other.

---

## Decisions Made While Writing Tasks

Nobody was available to confirm these.

1. **Tests are included**, because `AGENTS.md` and plan.md ask for them.
2. **Settings are split across stories.** Audience endpoints come with US2, and on/off, approvals and approvers with US3, because those stories cannot be tested without them. US10 adds the rest.
3. **The delivery outbox is built in US3**, before anything uses it, so email (US8) and the webhook (Phase 13) can be added in either order.
4. **The public API, webhook and measurements have their own phase**, because no user story covers them.
5. **A new error code, `items_flagged`,** covers the spec's rule that entries for deleted or archived work items must be removed or kept deliberately. contracts/app-api.md has no code for this yet. T073 introduces it, and the contract should be updated to match.
6. **Translations are done in each story**, not at the end, because CI fails when locales have different keys.

## Notes

- Commit after each task or logical group. The migration and its lockfile go in one commit.
- If a later task needs a model change before the migration is merged, regenerate the single migration. After that, add a new one.
- Stop at any checkpoint to validate the story.
