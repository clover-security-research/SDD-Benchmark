---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for all features, and the plan and quickstart name the suites. `apps/web` and `apps/space` have no test runner, so their behaviour is checked through quickstart.md.

**Organization**: Tasks are grouped by user story so that each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md (US1 to US8)
- **R1–R25** are sections of research.md. **Rule 1–10** are "Rules implementers must keep" in plan.md.
- `data-model.md` is the only source for field constraints. Tasks name the fields and do not repeat the constraints.

## Conventions for every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Views only parse, call `apps/api/plane/utils/releases/` and serialize. Every service function that changes a release locks and re-reads it first (Rule 10, data-model.md "Locking order").
- Backend test files are named `test_release_*` or `test_changelog_*`, so that `pytest -k "release or changelog"` finds them.
- Every new API route is off when `releases_enabled(workspace)` is false.
- User-facing text comes from `packages/i18n/src/locales/<lang>/release.json`. Use the `translate` skill. All 22 locales get the same keys in the same task.
- UI primitives come from `@makeplane/propel`, composites from `@plane/blocks`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, configuration keys and shared package skeletons

- [ ] T001 Add Pillow with `uv add pillow==<current stable version>` in `apps/api/pyproject.toml` and commit `apps/api/uv.lock`
- [ ] T002 [P] Add `ENABLE_RELEASES` (default `"0"`) and `RELEASE_IMAGE_ALLOWED_HOSTS` (default empty), category `RELEASES`, to `apps/api/plane/utils/instance_config_variables/core.py`
- [ ] T003 [P] Create the packages `apps/api/plane/utils/releases/__init__.py` and `apps/api/plane/app/views/release/__init__.py`, both without import side effects
- [ ] T004 [P] Add `changelog-widget` to `RESTRICTED_WORKSPACE_SLUGS` in `apps/api/plane/utils/constants.py` and to `RESTRICTED_URLS` in `packages/constants/src/workspace.ts`
- [ ] T005 [P] Create release, item, section, activity, settings, audience and public changelog types from contracts/app-api.md and contracts/public-api.md in `packages/types/src/release/index.ts`, and export them from `packages/types/src/index.ts`
- [ ] T006 Create statuses, error codes, activity verbs, note limits, reaction emoji and default section names in `packages/constants/src/release.ts`, and export them from `packages/constants/src/index.ts` (depends on T005)
- [ ] T007 [P] Create the `release` namespace: `release.json` with the shared keys (feature name, statuses, error codes) in all 22 folders of `packages/i18n/src/locales/`, registered in `packages/i18n/src/constants/namespaces.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, feature switch, access rules, audience rules and the strict HTML profile. No public surface can then exist without them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [ ] T008 Create `Release`, `ReleaseEditor`, `ReleaseContributor`, `ReleaseSection` and `ReleaseItem` with their indexes, uniqueness and default order in `apps/api/plane/db/models/release.py`. Field constraints as defined in data-model.md for `Release.workspace`, `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.is_targeted`, `Release.slug_suffix`, `Release.public_slug`, `Release.content_revision`, `Release.submitted_by`, `Release.submitted_at`, `Release.scheduled_at`, `Release.schedule_timezone`, `Release.scheduled_without_review`, `Release.hold_reason`, `Release.published_at`, `Release.archived_at`, `Release.approval_notice_due_at`, `ReleaseEditor.release`, `ReleaseEditor.user`, `ReleaseContributor.release`, `ReleaseContributor.user`, `ReleaseContributor.reason`, `ReleaseContributor.created_at`, `ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.intro_html`, `ReleaseSection.image_ids`, `ReleaseSection.sort_order`, `ReleaseSection.is_targeted`, `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.sort_order`, `ReleaseItem.note_source`, `ReleaseItem.note_html`, `ReleaseItem.synced_note_revision`, `ReleaseItem.draft_confirmed_by`, `ReleaseItem.image_ids`, `ReleaseItem.is_targeted` and `ReleaseItem.publication_entry` (string reference to `PublicationEntry`)
- [ ] T009 Add `IssueReleaseNote`, `ProjectReleaseSetting`, `ReleaseApproval`, `ReleaseChangeRequest`, `ReleaseActivity` and `ReleaseImage` to `apps/api/plane/db/models/release.py`. Field constraints as defined in data-model.md for `IssueReleaseNote.issue`, `IssueReleaseNote.note_html`, `IssueReleaseNote.note_text`, `IssueReleaseNote.revision`, `IssueReleaseNote.image_ids`, `IssueReleaseNote.last_edited_by`, `ProjectReleaseSetting.project`, `ProjectReleaseSetting.items_available`, `ProjectReleaseSetting.changed_by`, `ProjectReleaseSetting.changed_at`, `ReleaseApproval.release`, `ReleaseApproval.approver`, `ReleaseApproval.content_revision`, `ReleaseApproval.content`, `ReleaseApproval.approved_at`, `ReleaseApproval.withdrawn_at`, `ReleaseApproval.withdrawn_by`, `ReleaseApproval.withdraw_reason`, `ReleaseChangeRequest.release`, `ReleaseChangeRequest.base_content_revision`, `ReleaseChangeRequest.candidate`, `ReleaseChangeRequest.status`, `ReleaseChangeRequest.requested_by`, `ReleaseChangeRequest.reviewed_by`, `ReleaseChangeRequest.reviewed_at`, `ReleaseChangeRequest.comment`, `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.issue`, `ReleaseActivity.project`, `ReleaseActivity.data`, `ReleaseActivity.created_at`, `ReleaseImage.workspace`, `ReleaseImage.source_kind`, `ReleaseImage.source_url`, `ReleaseImage.status`, `ReleaseImage.failure_reason`, `ReleaseImage.http_status`, `ReleaseImage.attempted_at`, `ReleaseImage.staging_key`, `ReleaseImage.object_key`, `ReleaseImage.content_type`, `ReleaseImage.width`, `ReleaseImage.height` and `ReleaseImage.size` (depends on T008)
- [ ] T010 [P] Create `Audience`, `ReleaseAudienceTarget`, `ReleasePublication`, `PublicationSection`, `PublicationEntry`, `PublicationImage`, `ReleaseSlugHistory` and `ReleaseDelivery` in `apps/api/plane/db/models/changelog.py`. Field constraints as defined in data-model.md for `Audience.workspace`, `Audience.key`, `Audience.name`, `ReleaseAudienceTarget.audience`, `ReleaseAudienceTarget.release`, `ReleaseAudienceTarget.section`, `ReleaseAudienceTarget.item`, `ReleasePublication.release`, `ReleasePublication.workspace`, `ReleasePublication.name`, `ReleasePublication.version`, `ReleasePublication.published_at`, `ReleasePublication.scheduled_at`, `ReleasePublication.is_targeted`, `ReleasePublication.audience_ids`, `ReleasePublication.has_public_content`, `ReleasePublication.public_updated_at`, `ReleasePublication.is_archived`, `ReleasePublication.without_review`, `ReleasePublication.fanout_status`, `ReleasePublication.fanout_claimed_at`, `PublicationSection.publication`, `PublicationSection.name`, `PublicationSection.intro_html`, `PublicationSection.sort_order`, `PublicationSection.is_targeted`, `PublicationSection.audience_ids`, `PublicationEntry.id`, `PublicationEntry.publication`, `PublicationEntry.section`, `PublicationEntry.note_html`, `PublicationEntry.note_text`, `PublicationEntry.sort_order`, `PublicationEntry.is_targeted`, `PublicationEntry.audience_ids`, `PublicationImage.public_id`, `PublicationImage.publication`, `PublicationImage.entry`, `PublicationImage.section`, `PublicationImage.image`, `PublicationImage.sort_order`, `ReleaseSlugHistory.release`, `ReleaseSlugHistory.workspace`, `ReleaseSlugHistory.slug`, `ReleaseDelivery.publication`, `ReleaseDelivery.channel`, `ReleaseDelivery.subscriber`, `ReleaseDelivery.webhook`, `ReleaseDelivery.delivery_id`, `ReleaseDelivery.status`, `ReleaseDelivery.claimed_at` and `ReleaseDelivery.finished_at`
- [ ] T011 Add `ChangelogSettings`, `ChangelogApprover`, `ChangelogSettingsActivity`, `ChangelogSubscriber`, `ChangelogReader`, `EntryReaction`, `WidgetPreviewSession` and `ReleaseMetricDaily` to `apps/api/plane/db/models/changelog.py`. Field constraints as defined in data-model.md for `ChangelogSettings.workspace`, `ChangelogSettings.releases_enabled`, `ChangelogSettings.is_changelog_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skips_review`, `ChangelogSettings.section_map`, `ChangelogSettings.fallback_section`, `ChangelogSettings.feedback_project`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.identity_secret_last4`, `ChangelogSettings.identity_secret_version`, `ChangelogSettings.image_hosts`, `ChangelogSettings.public_revision`, `ChangelogApprover.workspace`, `ChangelogApprover.user`, `ChangelogSettingsActivity.workspace`, `ChangelogSettingsActivity.actor`, `ChangelogSettingsActivity.project`, `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.old_value`, `ChangelogSettingsActivity.new_value`, `ChangelogSettingsActivity.created_at`, `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribe_token`, `ChangelogSubscriber.unsubscribed_at`, `ChangelogReader.workspace`, `ChangelogReader.kind`, `ChangelogReader.key_hash`, `ChangelogReader.last_seen_at`, `EntryReaction.entry`, `EntryReaction.reader`, `EntryReaction.emoji`, `WidgetPreviewSession.workspace`, `WidgetPreviewSession.user`, `WidgetPreviewSession.token_hash`, `WidgetPreviewSession.expires_at`, `WidgetPreviewSession.revoked_at`, `ReleaseMetricDaily.workspace`, `ReleaseMetricDaily.day`, `ReleaseMetricDaily.metric` and `ReleaseMetricDaily.value` (depends on T010)
- [ ] T012 [P] Add the opt-in flag defined in data-model.md as `Webhook.release` to `apps/api/plane/db/models/webhook.py`, and the `CHANGELOG` value defined in data-model.md for `SourceType` to `apps/api/plane/db/models/intake.py`
- [ ] T013 Export the new models from `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n releases` in `apps/api` to generate `apps/api/plane/db/migrations/0126_releases.py` and `apps/api/migrations_lockfile.txt`. Do not edit the lockfile by hand (depends on T009, T011, T012)
- [ ] T014 Add factories for releases, sections, items, notes, audiences, publications and changelog settings to `apps/api/plane/tests/factories.py` (depends on T013)

### Tests for the shared rules

> Write these first and see them fail

- [ ] T015 [P] Test `available_issues` for every R3 rule (public, secret, opted-in, restricted guest, workspace admin, archived project, draft, triage), role loss and row redaction in `apps/api/plane/tests/unit/utils/test_release_access.py`
- [ ] T016 [P] Test version parsing, default sorting with free-text versions, and slugs (suffix always present, stable, unique) in `apps/api/plane/tests/unit/utils/test_release_versions.py`
- [ ] T017 [P] Test visibility across all three levels, "targeted with no audiences is visible to nobody", and the widening check including moves between sections, in `apps/api/plane/tests/unit/utils/test_release_audiences.py`
- [ ] T018 [P] Test the strict HTML profile against scripts, styles, forms, unsafe link schemes, mentions, embeds and control characters in `apps/api/plane/tests/unit/utils/test_release_public_html.py`
- [ ] T019 [P] Test the instance switch, the workspace override and the management command in `apps/api/plane/tests/unit/utils/test_release_features.py`

### Shared rules

- [ ] T020 [P] Implement `releases_enabled(workspace)` (R21) and get-or-create of `ChangelogSettings` in `apps/api/plane/utils/releases/features.py`
- [ ] T021 [P] Implement `available_issues`, release roles (R, E, O, WA from contracts/app-api.md) and per-viewer row redaction in `apps/api/plane/utils/releases/access.py` (R3)
- [ ] T022 [P] Implement version parsing, ordering, and slug and suffix generation in `apps/api/plane/utils/releases/versions.py` (R9), following data-model.md `Release.version_major`, `Release.slug_suffix` and `Release.public_slug`
- [ ] T023 [P] Implement the visibility rule, effective rules and `is_widening` in `apps/api/plane/utils/releases/audiences.py` (R6, Rule 6)
- [ ] T024 [P] Implement the strict public profile with server-generated image tags in `apps/api/plane/utils/releases/public_html.py` (R16, Rule 3)
- [ ] T025 [P] Implement `record_activity` and `record_contributor` in `apps/api/plane/utils/releases/activity.py`, with the verbs of data-model.md `ReleaseActivity.verb`, the no-title rule of data-model.md `ReleaseActivity.data`, and the reasons of data-model.md `ReleaseContributor.reason`
- [ ] T026 [P] Implement service exceptions for every code and status in the contracts/app-api.md error table in `apps/api/plane/utils/releases/errors.py`
- [ ] T027 Create a view mixin that checks the feature switch and role and turns service exceptions into `{"error", "code", …}` responses in `apps/api/plane/app/views/release/base.py`. Create `apps/api/plane/app/urls/release.py` and register it in `apps/api/plane/app/urls/__init__.py` (depends on T020, T021, T026)
- [ ] T028 [P] Add the management command `set_workspace_releases` (on, off, inherit) in `apps/api/plane/license/management/commands/set_workspace_releases.py` (depends on T020)
- [ ] T029 [P] Add a Releases page with the `ENABLE_RELEASES` switch in `apps/admin/app/(all)/(dashboard)/releases/page.tsx` and `apps/admin/app/(all)/(dashboard)/releases/form.tsx`, with its route in `apps/admin/app/routes.ts`, its menu entry in `apps/admin/hooks/use-sidebar-menu/`, and both configuration keys in `packages/types/src/instance/`

**Checkpoint**: Schema and rules are in place, and `pytest -k release` passes. User stories can begin.

---

## Phase 3: User Story 1 - Assemble a release and write its notes (Priority: P1) 🎯 MVP

**Goal**: Create a cross-project release, add items by search or paste, and edit grouped notes that start from drafts.

**Independent Test**: As a Member of two of five contributing projects, create a release, paste 46 identifiers, edit several notes and confirm that the grouped notes are complete (quickstart scenario 1).

### Tests for User Story 1 ⚠️

> Write these first and see them fail

- [ ] T030 [P] [US1] Test paste parsing (identifiers, links, other workspace, duplicates, already added, 500 and 501 entries, one wording for unavailable), a fixed query count for 500 entries, and the section map in `apps/api/plane/tests/unit/utils/test_release_items.py`
- [ ] T031 [P] [US1] Test drafts, `live` notes, `release_only` notes for unavailable items, revisions and note limits in `apps/api/plane/tests/unit/utils/test_release_notes.py`
- [ ] T032 [P] [US1] Contract tests for release CRUD, filters, editors, transfer, items, sections, notes and activity, including Guest and non-member refusal, restricted rows, and unseen projects in filters, in `apps/api/plane/tests/contract/app/test_release_app.py`
- [ ] T033 [P] [US1] Contract tests for the work-item Release note and project release settings (roles, guest visibility, activity without text), and proof that issue payloads, exports, issue webhooks and published boards do not contain the note, in `apps/api/plane/tests/contract/app/test_release_note_app.py`
- [ ] T034 [P] [US1] Parity suite that runs the same US1 permission cases against the app and automation APIs in `apps/api/plane/tests/contract/api/test_release_permission_parity.py`

### Backend for User Story 1

- [ ] T035 [US1] Implement read-time drafts, note reading and saving, the revision counter and `release_only` in `apps/api/plane/utils/releases/notes.py` (R4). Validate against data-model.md `IssueReleaseNote.note_html`, `IssueReleaseNote.note_text`, `IssueReleaseNote.revision` and `ReleaseItem.note_source`. Notes accept text only until US6
- [ ] T036 [US1] Implement `resolve_pasted`, add, remove, move and reorder, project-membership search, and automatic sectioning in `apps/api/plane/utils/releases/items.py`. Use data-model.md `ChangelogSettings.section_map`, `ChangelogSettings.fallback_section` and `ReleaseItem.section`. Availability is checked again when adding (depends on T035)
- [ ] T037 [US1] Implement create, update of name, version and target date, sections, editors and ownership transfer in `apps/api/plane/utils/releases/workflow.py`. Reader-visible changes increase data-model.md `Release.content_revision`, and each action records activity and contributors. Assignees follow data-model.md `Release.owner`
- [ ] T038 [US1] Create serializers for the release list and detail, per-viewer item rows (`access`, `note`, `also_in`), sections and per-viewer activity in `apps/api/plane/app/serializers/release.py`, exported from `apps/api/plane/app/serializers/__init__.py` (depends on T035)
- [ ] T039 [US1] Implement list with filters and cursor pagination, `filter-options`, create, detail, update, editors, transfer and activity in `apps/api/plane/app/views/release/release.py` (depends on T037, T038)
- [ ] T040 [P] [US1] Implement `search-items`, `items/resolve`, items, item note and sections endpoints in `apps/api/plane/app/views/release/item.py` (depends on T036, T037, T038)
- [ ] T041 [P] [US1] Implement the work-item `release-note` endpoint and the project `release-settings` endpoint (project-level `ROLE.ADMIN` only, R3) in `apps/api/plane/app/views/release/note.py`. Changes of data-model.md `ProjectReleaseSetting.items_available` are recorded in `ChangelogSettingsActivity` (depends on T035)
- [ ] T042 [US1] Register the US1 routes in `apps/api/plane/app/urls/release.py` and export the views from `apps/api/plane/app/views/__init__.py` (depends on T039, T040, T041)
- [ ] T043 [P] [US1] Add a `release_note` tracker that records actor, time and field but no text to `apps/api/plane/bgtasks/issue_activities_task.py`. Do not call `model_activity` (R2)
- [ ] T044 [US1] Implement the US1 part of contracts/automation-api.md with OpenAPI decorators in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/serializers/release.py` and `apps/api/plane/api/urls/release.py`, registered in `apps/api/plane/api/urls/__init__.py`. It calls the same service functions (depends on T036, T037)

### Web app for User Story 1

- [ ] T045 [US1] Add the strings for list, editor, paste dialog, rows, activity, work-item field and project setting to `packages/i18n/src/locales/*/release.json`
- [ ] T046 [P] [US1] Create the API client for the US1 endpoints in `apps/web/services/release.service.ts`
- [ ] T047 [US1] Create release list and detail stores in `apps/web/store/release/release.store.ts` and `apps/web/store/release/release-detail.store.ts`, add them to `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-release.ts`. A 404 from `filter-options` marks Releases as off for the workspace (depends on T046)
- [ ] T048 [US1] Add list and detail routes to `apps/web/app/routes/core.ts` with layouts and pages in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/` (depends on T047)
- [ ] T049 [P] [US1] Add a "Releases" static navigation item for Members and Admins to `packages/constants/src/workspace.ts`, `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx` and `apps/web/components/workspace/sidebar/helper.tsx`, hidden when Releases is off (depends on T047)
- [ ] T050 [P] [US1] Build the list with version badge, status, filters, sorting and create dialog in `apps/web/components/releases/list/` (depends on T047)
- [ ] T051 [US1] Build the release editor in `apps/web/components/releases/detail/`: header, sections with intro, item rows with identifier, title, state, assignees, labels and note editor, *Draft from work item* mark, "Item from a private project" placeholder, `also_in` hint, drag to move and reorder (depends on T047)
- [ ] T052 [P] [US1] Build the search picker and the paste dialog with resolve result and one "not found or not available" list in `apps/web/components/releases/add-items/` (depends on T047)
- [ ] T053 [P] [US1] Build the editors and ownership dialog and the activity feed in `apps/web/components/releases/people/` and `apps/web/components/releases/activity/` (depends on T047)
- [ ] T054 [P] [US1] Build the Release note field in `apps/web/components/issues/issue-detail/release-note.tsx` and place it below the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx` (depends on T046)
- [ ] T055 [P] [US1] Build the "Available to releases" switch with its explanation in `apps/web/components/project/settings/release-availability.tsx` and show it for secret projects in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/page.tsx` (depends on T046)

**Checkpoint**: US1 works alone and replaces the spreadsheet workflow. Nothing can be published yet.

---

## Phase 4: User Story 2 - Review and publish, now or on a schedule (Priority: P1)

**Goal**: Independent approval of what was actually reviewed, then exact, once-only publishing into a fixed snapshot.

**Independent Test**: Submit, approve and schedule a release. Before the time no `ReleasePublication` exists. Within one minute after it, exactly one exists. The outside-visible half of this test runs in US3 (quickstart scenario 2).

### Tests for User Story 2 ⚠️

> Write these first and see them fail

- [ ] T056 [P] [US2] Test every allowed and refused pair of the data-model.md state machine, approver eligibility after transfer and editor removal, `reset_required`, and schedule cancellation in `apps/api/plane/tests/unit/utils/test_release_workflow.py`
- [ ] T057 [P] [US2] Test freezing, suggestions, accept and dismiss, draft confirmation by viewers with and without access, and staying frozen after send-back in `apps/api/plane/tests/unit/utils/test_release_note_copies.py`
- [ ] T058 [P] [US2] Test the snapshot (strict HTML, no internal references, audience rules per level), idempotence, the re-check with hold, and deleted items or archived projects in `apps/api/plane/tests/unit/utils/test_release_publishing.py`
- [ ] T059 [P] [US2] Transactional concurrency tests for publish against publish, publish against unschedule, and approve against edit in `apps/api/plane/tests/unit/utils/test_release_concurrency.py`
- [ ] T060 [P] [US2] Test the tick: never early, overdue catch-up, overlapping runs, fan-out recovery, item sweep in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`
- [ ] T061 [P] [US2] Contract tests for review, scheduling (clock gap, repeated hour, past time, `expected_utc` mismatch), publish, archive, rendered, changes since approval, settings, approvers and audiences in `apps/api/plane/tests/contract/app/test_release_review_app.py`

### Backend for User Story 2

- [ ] T062 [US2] Implement settings read and update, approvers, and audience create, rename and delete with the in-use check in `apps/api/plane/utils/releases/changelog_settings.py`. Validate against data-model.md `ChangelogSettings.title`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link`, `ChangelogSettings.require_approval`, `ChangelogSettings.section_map`, `ChangelogSettings.widget_key`, `ChangelogApprover.user`, `Audience.key` and `Audience.name`. Turning the changelog on for the first time creates the widget key. Every change is recorded, and public changes increase data-model.md `ChangelogSettings.public_revision`
- [ ] T063 [US2] Add freezing, suggestions, accept, dismiss and draft confirmation (FR-022, FR-023) to `apps/api/plane/utils/releases/notes.py`, following data-model.md `ReleaseItem.note_source`, `ReleaseItem.synced_note_revision` and `ReleaseItem.draft_confirmed_by`
- [ ] T064 [US2] Add release, section and item targeting, and one `apply_change` guard that finds widening, added items and version changes and requires `confirm_reset` in `approved` and `scheduled`, to `apps/api/plane/utils/releases/workflow.py`. Route the US1 mutations in `apps/api/plane/utils/releases/items.py` through it. Targets follow data-model.md `ReleaseAudienceTarget.section` and `ReleaseAudienceTarget.item`
- [ ] T065 [US2] Implement submit, approve with revision check, send back, withdraw and changes since approval in `apps/api/plane/utils/releases/workflow.py` (R5). The frozen content is data-model.md `ReleaseApproval.content`, and eligibility uses data-model.md `ReleaseContributor.reason` (depends on T063, T064, T062)
- [ ] T066 [US2] Implement time resolution with `gap` and `repeated`, schedule, unschedule, and publishing or scheduling from draft when approval is not required, in `apps/api/plane/utils/releases/workflow.py`, following data-model.md `Release.scheduled_at`, `Release.schedule_timezone` and `Release.scheduled_without_review` (depends on T065)
- [ ] T067 [US2] Create in-app and email notifications for review, held, post-approval edit (grouped through data-model.md `Release.approval_notice_due_at`), published without review and item removal events of contracts/events.md in `apps/api/plane/bgtasks/release_notification_task.py`, with templates in `apps/api/templates/emails/notifications/`. Receivers are filtered by current role (depends on T065)
- [ ] T068 [US2] Implement `publish_release` and `archive_release` in `apps/api/plane/utils/releases/publishing.py`: one transaction in the data-model.md locking order, re-check with data-model.md `Release.hold_reason`, snapshot through `public_html.py`, fan-out started in `transaction.on_commit`, no network access inside the transaction (R7, R8) (depends on T066, T067)
- [ ] T069 [US2] Create `publish_due_releases` in `apps/api/plane/bgtasks/release_publish_task.py`: publish due releases, resume unfinished fan-outs, remove deleted or archived work items from unpublished releases, and send due grouped edit notices. A fan-out with no channels ends as `done` (depends on T068)
- [ ] T070 [US2] Schedule the tick every 10 seconds with `expires=10` in `apps/api/plane/celery.py`, route it to the `releases` queue and import the new task modules in `apps/api/plane/settings/common.py`, consume `celery,releases` in `apps/api/bin/docker-entrypoint-worker.sh`, create `apps/api/bin/docker-entrypoint-release-worker.sh` (`-Q releases`), and add that worker to `docker-compose-local.yml` (depends on T069)
- [ ] T071 [P] [US2] Include `entity_name="release"` notifications for active Members and Admins in `apps/api/plane/app/views/notification/base.py`
- [ ] T072 [US2] Implement `rendered` (with `audience`), `submit`, `approve`, `send-back`, `withdraw-approval`, `changes-since-approval`, `resolve-schedule`, `schedule`, `unschedule`, `publish`, `archive` and item `suggestion` in `apps/api/plane/app/views/release/workflow.py`, with routes in `apps/api/plane/app/urls/release.py` (depends on T068)
- [ ] T073 [US2] Implement `changelog-settings`, its activity, `audiences` (read access for all Members) and `changelog-approvers` in `apps/api/plane/app/views/release/settings.py`, with routes in `apps/api/plane/app/urls/release.py` (depends on T062, T072)
- [ ] T074 [US2] Add the review, publishing, archive, rendered and targeting endpoints of contracts/automation-api.md to `apps/api/plane/api/views/release.py` and `apps/api/plane/api/urls/release.py`, and the full transition table to `apps/api/plane/tests/contract/api/test_release_permission_parity.py` (depends on T068)

### Web app for User Story 2

- [ ] T075 [US2] Add the strings for review, scheduling, warnings, settings and notifications to `packages/i18n/src/locales/*/release.json`
- [ ] T076 [US2] Extend `apps/web/services/release.service.ts`, create `apps/web/services/changelog-settings.service.ts`, extend `apps/web/store/release/release-detail.store.ts` with review state, and create `apps/web/store/release/changelog-settings.store.ts`
- [ ] T077 [P] [US2] Build the rendered view, submit dialog with highlighted drafts to confirm, approve, send-back and withdraw actions, and changes since approval in `apps/web/components/releases/review/` (depends on T076)
- [ ] T078 [P] [US2] Build publish now, the schedule dialog (date, time, zone, resolved UTC time and offset, clock-change notice), unschedule and archive in `apps/web/components/releases/publish/` (depends on T076)
- [ ] T079 [US2] Add the "this withdraws approval" confirmation for `reset_required`, the reload prompt for `content_changed`, the suggestion bar on item rows and the hold banner to `apps/web/components/releases/detail/` (depends on T076)
- [ ] T080 [P] [US2] Build **Settings → Changelog** with on/off, title, accent color, back link, approval, approvers, section map and change history in `apps/web/components/releases/settings/` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx`. Register it in `apps/web/app/routes/core.ts`, `packages/types/src/settings.ts`, `packages/constants/src/settings/workspace.ts` and `apps/web/components/settings/workspace/sidebar/item-icon.tsx`, for workspace admins only (depends on T076)
- [ ] T081 [P] [US2] Add a release notification card in `apps/web/components/workspace-notifications/sidebar/notification-card/` and open the release from `apps/web/components/workspace-notifications/root.tsx`, with types in `packages/types/src/workspace-notifications.ts`

**Checkpoint**: Releases are reviewed and published on time, once, into a snapshot.

---

## Phase 5: User Story 3 - Read the public changelog (Priority: P1)

**Goal**: A hosted page, stable release addresses and a feed, all from one visibility function. *First usable public version.*

**Independent Test**: Turn on the changelog, publish a release and view the page, release address and feed in a signed-out browser (quickstart scenario 3, and step 3 of scenario 2).

### Tests for User Story 3 ⚠️

> Write these first and see them fail

- [ ] T082 [P] [US3] Create the leak matrix: every route below `/api/public/changelog/` and `/api/public/widget/` × every release status × every reader type. It lists the routes from the URL configuration and fails on an uncovered one, and compares status, headers and body of all "not found" cases, in `apps/api/plane/tests/contract/app/test_changelog_leak_matrix.py`
- [ ] T083 [P] [US3] Test `visible_content`: dropped empty sections, counts after filtering, body caching by revision, and no change of `public_updated_at` on hidden edits, in `apps/api/plane/tests/unit/utils/test_changelog_projection.py`
- [ ] T084 [P] [US3] Contract tests for page pagination, release address, `moved_to`, feed (50 releases, valid XML, scheduled absent), cache headers, 30 or more reads per minute from one address, rename, correction and archive in `apps/api/plane/tests/contract/app/test_changelog_public_app.py`

### Backend for User Story 3

- [ ] T085 [US3] Implement `visible_content(publications, audience_ids)`, the page, release and feed bodies, and the Redis body cache keyed by `(workspace, public_revision, view)` with a 30-second reaction count cache in `apps/api/plane/utils/releases/projection.py` (R8, R10)
- [ ] T086 [US3] Add renaming after publishing (name and version update in place, old address in data-model.md `ReleaseSlugHistory.slug`, no email or webhook) and direct corrections of wording to `apps/api/plane/utils/releases/publishing.py`. Entry ids stay stable through data-model.md `ReleaseItem.publication_entry`. Until T148, corrections that add content or widen an audience are refused when approval is required
- [ ] T087 [US3] Add `POST releases/{id}/corrections/` to `apps/api/plane/app/views/release/workflow.py` and `apps/api/plane/app/urls/release.py`, and notify approvers of corrections in `apps/api/plane/bgtasks/release_notification_task.py` (depends on T086)
- [ ] T088 [US3] Implement the page, release and feed endpoints of contracts/public-api.md with `authentication_classes = []`, `throttle_classes = []`, no read replica, one shared 404 helper and the R10 cache headers in `apps/api/plane/space/views/changelog.py`, `apps/api/plane/space/serializer/changelog.py` and `apps/api/plane/space/urls/changelog.py`, registered in `apps/api/plane/space/urls/__init__.py` (depends on T085)

### Space app for User Story 3

- [ ] T089 [P] [US3] Create the public changelog client with Vitest tests in `packages/services/src/changelog/changelog.service.ts` and `packages/services/src/changelog/changelog.service.test.ts`, exported from `packages/services/src/index.ts`
- [ ] T090 [P] [US3] Create `apps/space/lib/server-api.server.ts`: read `API_INTERNAL_BASE_URL` at runtime through `process["env"]`, fall back to `VITE_API_BASE_URL`, never use the `Host` header, never forward cookies, and turn 5xx or timeout into 503 `no-store`. Set the variable to `http://api:8000` for Space in `docker-compose.yml` (R20)
- [ ] T091 [P] [US3] Let routes choose a light provider set without `InstanceProvider` through `handle` in `apps/space/app/root.tsx` and `apps/space/app/providers.tsx`
- [ ] T092 [US3] Add the strings for the public page, corrections and address display to `packages/i18n/src/locales/*/release.json`
- [ ] T093 [US3] Build the branding header, release article, version badge, section, entry with reaction counts, and pagination, with light and dark styles, in `apps/space/components/changelog/` (depends on T089)
- [ ] T094 [US3] Add server-rendered page and release routes and the feed resource route before the catch-all in `apps/space/app/routes.ts`, with files `apps/space/app/[workspaceSlug]/changelog/page.tsx`, `apps/space/app/[workspaceSlug]/changelog/[releaseSlug]/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/feed.ts`. Use the headers, `302` for old slugs and `frame-ancestors 'none'` from contracts/public-api.md (depends on T088, T090, T091, T093)
- [ ] T095 [US3] Show the public address and add the correction mode for published releases in `apps/web/components/releases/detail/` and `apps/web/services/release.service.ts` (depends on T087)

**Checkpoint**: All P1 stories work. A team can stop using a separate changelog page.

---

## Phase 6: User Story 4 - Ship a hotfix without waiting for approval (Priority: P2)

**Goal**: Real patch releases can skip review, on the record. Nothing else can.

**Independent Test**: With `Web 3.8.0` published, publish `Web 3.8.1` from draft. Then try `Web 4.0.1` when no `Web 4.0.x` was published (quickstart scenario 4).

- [ ] T096 [P] [US4] Test the patch rule (name case, archived line, free-text version, zero patch, setting off), all three `approval_required` reasons, and schedule cancellation on rename, version change or setting change in `apps/api/plane/tests/unit/utils/test_release_patch_rule.py`
- [ ] T097 [US4] Implement `patch_exception(release)` with its refusal reason in `apps/api/plane/utils/releases/versions.py`, using data-model.md `Release.version_patch`, `ChangelogSettings.patch_skips_review` and `Release.published_at`
- [ ] T098 [US4] Apply it in publish and schedule from draft, in edits that end eligibility while scheduled, and in the publish-time re-check, in `apps/api/plane/utils/releases/workflow.py` and `apps/api/plane/utils/releases/publishing.py`. Record `published_without_review` and notify approvers (depends on T097)
- [ ] T099 [US4] Offer "Publish without review" with draft confirmation when allowed and show the refusal reason in `apps/web/components/releases/publish/`. Add the **Patch releases skip review** switch in `apps/web/components/releases/settings/`, with strings in `packages/i18n/src/locales/*/release.json` (depends on T098)

**Checkpoint**: Hotfixes ship at 2am, and major versions still need approval.

---

## Phase 7: User Story 6 - Use images from where they already live (Priority: P2)

**Goal**: Images are copied safely while editing and served only by Plane.

**Independent Test**: Paste one link per supported source plus one unreachable and one disallowed link. Check the editor status and the published page (quickstart scenario 6).

> US6 comes before US5 (same priority), because the widget serves targeted images built here.

### Tests for User Story 6 ⚠️

> Write these first and see them fail

- [ ] T100 [P] [US6] Test the `address_policy` hook, the never-allowed list (including `0.0.0.0/0` approvals and IPv4 in IPv6), URL credentials on every hop, and unchanged behaviour for existing callers in `apps/api/plane/tests/unit/bg_tasks/test_release_address_policy.py`
- [ ] T101 [P] [US6] Test copying against a local server: redirects, DNS change, slow and oversized bodies, HTML as PNG, SVG, generic type, pixel and frame limits, and failure output without content in `apps/api/plane/tests/unit/utils/test_release_image_fetch.py`
- [ ] T102 [P] [US6] Contract tests for image endpoints, `asset` references from secret projects and other workspaces, approved hosts, the publish log, `images_pending`, and public image visibility before publishing and after archiving in `apps/api/plane/tests/contract/app/test_release_images_app.py`

### Implementation for User Story 6

- [ ] T103 [US6] Add the `address_policy` callable to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`, and pass it through every hop and refuse URL credentials in `apps/api/plane/utils/url_security.py` (R14)
- [ ] T104 [US6] Implement the guarded download, effective host list (always empty when `IS_SELF_MANAGED` is false) and Pillow checks in `apps/api/plane/utils/releases/image_fetch.py`. Never pass `allowed_hosts` or a bare `allowed_ips` (Rule 2). Results follow data-model.md `ReleaseImage.content_type`, `ReleaseImage.failure_reason`, `ReleaseImage.http_status`, `ReleaseImage.width`, `ReleaseImage.height` and `ReleaseImage.size` (depends on T103, T001)
- [ ] T105 [US6] Create the copy task (30 s soft and 35 s hard limits; staging key to final key for uploads) in `apps/api/plane/bgtasks/release_image_task.py`, imported in `apps/api/plane/settings/common.py`. Follow data-model.md `ReleaseImage.status`, `ReleaseImage.staging_key` and `ReleaseImage.object_key` (depends on T104)
- [ ] T106 [P] [US6] Validate `RELEASE_IMAGE_ALLOWED_HOSTS` on save (host names or CIDR ranges only) in `apps/api/plane/license/api/views/configuration.py`, and add the host list to `apps/admin/app/(all)/(dashboard)/releases/form.tsx`, hidden on Cloud
- [ ] T107 [US6] Accept images in notes and intros in `apps/api/plane/utils/releases/notes.py`: represent them as the editor's `image-component` whose `src` is the `ReleaseImage` id, check each newly added reference as the person adding it (R15), and keep data-model.md `ReleaseItem.image_ids`, `ReleaseSection.image_ids` and `IssueReleaseNote.image_ids` in step (depends on T105)
- [ ] T108 [US6] Implement create, `uploaded`, `retry` and read for releases and work-item notes, the publish log, and logo upload in `apps/api/plane/app/views/release/image.py`, with routes in `apps/api/plane/app/urls/release.py`. Add `POST changelog-settings/logo/` and `POST changelog-settings/logo/uploaded/` (workspace admins) and document them in `specs/001-releases-public-changelog/contracts/app-api.md`, because the contract has no way to set data-model.md `ChangelogSettings.logo` (depends on T107)
- [ ] T109 [US6] Let workspace admins choose data-model.md `ChangelogSettings.image_hosts` in `apps/api/plane/utils/releases/changelog_settings.py`, and return the approved hosts as `available_image_hosts` from `apps/api/plane/app/views/release/settings.py` (depends on T104)
- [ ] T110 [US6] Refuse approval while copies are pending in `apps/api/plane/utils/releases/workflow.py`. Create `PublicationImage` rows and leave out and log images that are not ready in `apps/api/plane/utils/releases/publishing.py`, also for corrections (depends on T107)
- [ ] T111 [US6] Implement the public image and logo endpoints (visibility checked per request, redirect to a 30-second presigned URL, `no-store`) in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`, with image tags in `apps/api/plane/utils/releases/public_html.py`, and cover them in `apps/api/plane/tests/contract/app/test_changelog_leak_matrix.py` (depends on T110)
- [ ] T112 [US6] Add pasting, linking and uploading of images with copy status, reason category, retry and upload fallback to the note editors in `apps/web/components/releases/images/`, `apps/web/components/releases/detail/` and `apps/web/components/issues/issue-detail/release-note.tsx`, with calls in `apps/web/services/release.service.ts` and strings in `packages/i18n/src/locales/*/release.json` (depends on T108)
- [ ] T113 [US6] Build the publish log in `apps/web/components/releases/publish/publish-log.tsx`, and add logo upload and image host selection to `apps/web/components/releases/settings/` (depends on T112, T109)

**Checkpoint**: Published pages contain images and make no request to an original host.

---

## Phase 8: User Story 5 - Show targeted notes in the customer's own app (Priority: P2)

**Goal**: An embeddable widget with verified reader identity, targeted entries, reactions and feedback.

**Independent Test**: Embed the widget in a test page. View it as anonymous, as an identified `enterprise` user and as another identified user, compare entries, then react and send feedback (quickstart scenario 5).

### Tests for User Story 5 ⚠️

> Write these first and see them fail

- [ ] T114 [P] [US5] Test identities (wrong algorithm, `none`, expired, 25 hours, no `sub`, over 4 KB, other workspace, widget key as secret, empty or undecryptable secret, regenerated secret) and image grants in `apps/api/plane/tests/unit/utils/test_changelog_identity.py`
- [ ] T115 [P] [US5] Contract tests for all widget endpoints: audiences, anonymous request right after an identified one, latest 20, unread count, reactions, feedback to Intake, throttles, ignored Plane session, and replaced widget key in `apps/api/plane/tests/contract/app/test_changelog_widget_app.py`
- [ ] T116 [US5] Scaffold `packages/changelog-widget/` (`package.json`, `tsconfig.json`, `tsdown.config.ts`, `vitest.config.ts`, `src/index.ts`) with no runtime dependencies, and write tests for command replay, origin and source checks, the 5-second timeout and swallowed errors in `packages/changelog-widget/src/loader.test.ts`

### Backend for User Story 5

- [ ] T117 [US5] Implement secret creation and encryption, HS256 verification and signed image grants in `apps/api/plane/utils/releases/identity.py` (R13, R15, Rule 8), using data-model.md `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.identity_secret_last4` and `ChangelogSettings.identity_secret_version`
- [ ] T118 [US5] Add widget key regeneration, identity secret creation (shown once, `no-store`) and feedback project selection to `apps/api/plane/utils/releases/changelog_settings.py` and `apps/api/plane/app/views/release/settings.py`, with routes in `apps/api/plane/app/urls/release.py`. Follow data-model.md `ChangelogSettings.widget_key` and `ChangelogSettings.feedback_project`, and record no secret values (depends on T117)
- [ ] T119 [P] [US5] Implement the reaction, feedback and invalid-identity throttles of R19 in `apps/api/plane/throttles/changelog.py`
- [ ] T120 [US5] Add the latest-20 query by audience overlap, unread counts and the anonymous widget body with its hash `ETag` to `apps/api/plane/utils/releases/projection.py`, with read state in data-model.md `ChangelogReader.key_hash` and `ChangelogReader.last_seen_at`
- [ ] T121 [US5] Implement reactions (data-model.md `EntryReaction.emoji`, one per data-model.md `EntryReaction.reader`) and feedback as a pending Intake item with escaped text and source `CHANGELOG` in `apps/api/plane/utils/releases/interactions.py` (R22). Do not call `issue_activity` (depends on T120)
- [ ] T122 [US5] Implement anonymous entries, reader entries, seen, reaction, feedback and widget images of contracts/public-api.md in `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/space/urls/changelog.py`, and cover them in `apps/api/plane/tests/contract/app/test_changelog_leak_matrix.py` (depends on T117, T119, T121)

### Widget and web app for User Story 5

- [ ] T123 [US5] Implement the loader (badge in a shadow root, iframe panel, command queue, message protocol) of contracts/widget-embed.md in `packages/changelog-widget/src/loader.ts` and `packages/changelog-widget/src/protocol.ts` (depends on T116)
- [ ] T124 [P] [US5] Add the widget client with `credentials: "omit"` and its tests in `packages/services/src/changelog/widget.service.ts` and `packages/services/src/changelog/widget.service.test.ts`
- [ ] T125 [US5] Serve the built loader (`public, max-age=300`) and the iframe document (framing allowed, no session) from `apps/space/app/changelog-widget/loader.ts` and `apps/space/app/changelog-widget/frame.tsx`, with routes in `apps/space/app/routes.ts` and the workspace dependency in `apps/space/package.json` (depends on T123)
- [ ] T126 [US5] Build the frame: entries, unread count per reader or browser, reactions, feedback form when `can_send_feedback`, light and dark preference, and clearing on `reset`, in `apps/space/components/changelog/widget/` (depends on T124, T125, T122)
- [ ] T127 [US5] Add the strings for the widget, audiences, targeting, keys and setup guidance to `packages/i18n/src/locales/*/release.json`
- [ ] T128 [P] [US5] Build the audience picker for release, section and item, "preview as audience or public", and the `also_in` targeting warning in `apps/web/components/releases/audiences/`, placed in `apps/web/components/releases/detail/` and `apps/web/components/releases/review/` (depends on T127)
- [ ] T129 [P] [US5] Add audience management, widget key, identity secret, feedback project with its warning, embed snippet, and Node and Python examples with the "server only" warning to `apps/web/components/releases/settings/`, with calls in `apps/web/services/changelog-settings.service.ts` (depends on T118, T127)

**Checkpoint**: Targeted entries reach only entitled readers in the widget.

---

## Phase 9: User Story 7 - Preview on the real page (Priority: P3)

**Goal**: Members see unpublished releases in place, and nobody else can.

**Independent Test**: Open the changelog as a Member with a scheduled release, then immediately in a signed-out browser (quickstart scenario 7).

- [ ] T130 [P] [US7] Contract tests for page preview (Member, Admin, Guest, other workspace, anonymous), private-project redaction, widget preview sessions (expiry, revocation, lost membership, feature off) and `no-store` in `apps/api/plane/tests/contract/app/test_changelog_preview_app.py`
- [ ] T131 [US7] Build the preview content for unpublished releases, with per-viewer redaction and a status mark and without the shared cache, in `apps/api/plane/utils/releases/projection.py`
- [ ] T132 [US7] Implement both session-based `preview/` endpoints in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`. They are the only public views that read the session (Rule 5) (depends on T131)
- [ ] T133 [US7] Implement widget preview sessions in `apps/api/plane/utils/releases/identity.py` (data-model.md `WidgetPreviewSession.token_hash`, `WidgetPreviewSession.expires_at` and `WidgetPreviewSession.revoked_at`), `widget-preview-sessions/` in `apps/api/plane/app/views/release/preview.py` and `apps/api/plane/app/urls/release.py`, and `preview/entries/` in `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/space/urls/changelog.py`. Extend `apps/api/plane/tests/contract/app/test_changelog_leak_matrix.py` (depends on T131, T132)
- [ ] T134 [P] [US7] Fetch the preview from the browser after load, on the page and on the release 404 view, and show the "Preview" ribbon in `apps/space/components/changelog/preview.tsx`, `apps/space/app/[workspaceSlug]/changelog/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/[releaseSlug]/page.tsx` (depends on T132)
- [ ] T135 [P] [US7] Read the token from the URL fragment and remove it from the address bar in `packages/changelog-widget/src/loader.ts`, with tests in `packages/changelog-widget/src/loader.test.ts`. Keep it in memory and show the ribbon in `apps/space/components/changelog/widget/` (depends on T133)
- [ ] T136 [P] [US7] Build the "Preview in widget" dialog with staging address, expiry, end-early action and the warning that the staging app can read the content in `apps/web/components/releases/preview/`, with strings in `packages/i18n/src/locales/*/release.json` (depends on T133)

**Checkpoint**: Preview works, and the embargo and leak tests still pass.

---

## Phase 10: User Story 8 - Get release updates by email (Priority: P3)

**Goal**: Confirmed subscribers get one public-only email per release. Opted-in webhooks get one event through the same delivery table.

**Independent Test**: Subscribe, confirm, publish a partly targeted release, check the email and unsubscribe (quickstart scenario 8).

### Tests for User Story 8 ⚠️

> Write these first and see them fail

- [ ] T137 [P] [US8] Contract tests for identical subscribe responses, single-use 48-hour tokens, one-click unsubscribe, `GET` without effect, limits, admin-only subscriber list and hard deletion in `apps/api/plane/tests/contract/app/test_changelog_subscriptions_app.py`
- [ ] T138 [P] [US8] Test one delivery per recipient under retries and crashes, stale `sending` to `unknown`, cancellation on archive, no email or event without public content, public-only payload, stable `X-Plane-Delivery`, and webhooks that did not opt in, in `apps/api/plane/tests/unit/bg_tasks/test_release_delivery_task.py`

### Implementation for User Story 8

- [ ] T139 [US8] Implement subscribe, confirm, unsubscribe and delete in `apps/api/plane/utils/releases/subscriptions.py` (R18, Rule 9), following data-model.md `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at` and `ChangelogSubscriber.unsubscribe_token`
- [ ] T140 [P] [US8] Create the confirmation and release email templates (HTML and text) in `apps/api/templates/emails/changelog/`
- [ ] T141 [P] [US8] Add an optional `delivery_id` and still-published check to `webhook_send_task` in `apps/api/plane/bgtasks/webhook_task.py`, and expose data-model.md `Webhook.release` in `apps/api/plane/app/serializers/webhook.py` and `apps/api/plane/app/views/webhook/base.py`
- [ ] T142 [US8] Implement fan-out into `ReleaseDelivery`, claim before send, the subscription confirmation task, release emails with `List-Unsubscribe` headers, and `release.published` dispatch without `webhook_activity` (Rule 1) in `apps/api/plane/bgtasks/release_delivery_task.py`. Connect it to the fan-out in `apps/api/plane/bgtasks/release_publish_task.py` on the default queue, and import it in `apps/api/plane/settings/common.py`. Follow data-model.md `ReleaseDelivery.status`, `ReleaseDelivery.delivery_id` and `ReleasePublication.fanout_status` (depends on T139, T140, T141)
- [ ] T143 [US8] Add the public subscription endpoints to `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`, their limits to `apps/api/plane/throttles/changelog.py`, the admin `changelog-subscribers/` endpoint to `apps/api/plane/app/views/release/settings.py` and `apps/api/plane/app/urls/release.py`, and the new routes to `apps/api/plane/tests/contract/app/test_changelog_leak_matrix.py` (depends on T142)
- [ ] T144 [P] [US8] Create the daily cleanup of unconfirmed subscribers, expired preview sessions and unused staging images in `apps/api/plane/bgtasks/changelog_cleanup_task.py`, scheduled in `apps/api/plane/celery.py` and imported in `apps/api/plane/settings/common.py` (depends on T142)
- [ ] T145 [P] [US8] Build the subscribe form in `apps/space/components/changelog/subscribe-form.tsx`, and the confirm and unsubscribe pages (token from the fragment, action by button) in `apps/space/app/[workspaceSlug]/changelog/subscription/confirm.tsx` and `apps/space/app/[workspaceSlug]/changelog/subscription/unsubscribe.tsx`, with routes in `apps/space/app/routes.ts` and calls in `packages/services/src/changelog/changelog.service.ts` (depends on T143)
- [ ] T146 [P] [US8] Add the subscriber list with delete in `apps/web/components/releases/settings/subscribers.tsx`, and "Release published" as a separate choice in `apps/web/components/web-hooks/form/`, with the type in `packages/types/src/webhook.ts` and strings in `packages/i18n/src/locales/*/release.json` (depends on T143)

**Checkpoint**: All eight stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Approved corrections, metrics, deployment and full validation

- [ ] T147 [P] Test corrections that need approval: added content, wider audience, superseded and rejected requests, stale base revision, and an ineligible reviewer in `apps/api/plane/tests/unit/utils/test_release_change_requests.py`
- [ ] T148 Implement change requests (FR-050) in `apps/api/plane/utils/releases/publishing.py`, `corrections/{cr_id}/review/` in `apps/api/plane/app/views/release/workflow.py` and `apps/api/plane/app/urls/release.py`, and their notifications in `apps/api/plane/bgtasks/release_notification_task.py`. Follow data-model.md `ReleaseChangeRequest.candidate`, `ReleaseChangeRequest.status` and `ReleaseChangeRequest.base_content_revision`, and include pending requests in the audience in-use check in `apps/api/plane/utils/releases/changelog_settings.py` (depends on T147)
- [ ] T149 Build the change request review in `apps/web/components/releases/review/change-request.tsx`, with strings in `packages/i18n/src/locales/*/release.json` (depends on T148)
- [ ] T150 [P] Implement Redis counters for adoption, quality, reach, body cache hits and publish delay in `apps/api/plane/utils/releases/metrics.py` and the daily roll-up into data-model.md `ReleaseMetricDaily.metric` and `ReleaseMetricDaily.value` in `apps/api/plane/bgtasks/release_metrics_task.py`, scheduled in `apps/api/plane/celery.py`. Test that no email, token or reader id is stored in `apps/api/plane/tests/unit/utils/test_release_metrics.py` (R25)
- [ ] T151 [P] Add the release worker to `docker-compose.yml`, and both the worker and `API_INTERNAL_BASE_URL` to `deployments/cli/community/docker-compose.yml`, `deployments/aio/community/supervisor.conf`, `deployments/aio/community/start.sh` and both `variables.env` files (`http://api:8000`, or `http://localhost:3004` for AIO)
- [ ] T152 [P] Document the optional worker, the delay metric to alert on, `NUM_PROXIES`, CDN cache headers, image host approval, and the effect of changing `SECRET_KEY` in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`
- [ ] T153 [P] Add a seed command for 200 published releases with 50 entries each, a third of them targeted, in `apps/api/plane/db/management/commands/create_dummy_releases.py`, then measure every row of the quickstart.md performance table and fix what misses its target
- [ ] T154 Review the finished code against Rules 1 to 10 in `specs/001-releases-public-changelog/plan.md`, and confirm that the leak matrix covers every public route
- [ ] T155 [P] Check keyboard use, focus, labels and contrast in light and dark mode in `apps/web/components/releases/`, `apps/space/components/changelog/` and `packages/changelog-widget/src/loader.ts`
- [ ] T156 Run and fix all automated checks of `specs/001-releases-public-changelog/quickstart.md`, plus `uv run ruff check .` in `apps/api` and `uv run python manage.py makemigrations --check --dry-run`
- [ ] T157 Run manual scenarios 1 to 8 of `specs/001-releases-public-changelog/quickstart.md`, including the two-minute beat outage, and fix deviations (depends on T156)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 → US2 ─┬→ US3 ─┬→ US6 → US5 → US7
                                  │       └→ US8
                                  └→ US4
All stories → Polish
```

- **Setup** has no dependencies. **Foundational** depends on Setup and blocks every story.
- **Polish** depends on every story that is being shipped. T148 needs only US3.

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Reviews and publishes releases with notes |
| US3 (P1) | US2 | Reads the published snapshot |
| US4 (P2) | US2 | Adds one exception to the review rules |
| US6 (P2) | US2; public output needs US3 | Images are part of the snapshot and the page |
| US5 (P2) | US3, US6 | Uses the projection, Space shell and image endpoint |
| US7 (P3) | US3; the widget part needs US5 | Previews the page and the widget |
| US8 (P3) | US3 | Emails link to the page. Release email and webhook use the snapshot |

The stories form a chain by nature, but each can be tested alone with factories for the earlier state.

### Within Each User Story

- Tests first, and they must fail. Then services, views, routes and UI.
- Backend and frontend of one story can run side by side once the contract types (T005) exist, except where a dependency is stated.
- Tasks that name the same file run in ID order, even in different stories. This matters for `workflow.py`, `publishing.py`, `notes.py`, `projection.py`, `apps/api/plane/app/urls/release.py`, `apps/web/services/release.service.ts` and `release.json`.

### Parallel Opportunities

- **Setup**: T002, T003, T004, T005 and T007.
- **Foundational**: T015 to T019 together, then T020 to T026 together.
- **Stories**: after US2, US3 and US4 can run together. After US3, US6 and US8 can run together.
- All test tasks marked [P] within a story.

---

## Parallel Examples

```bash
# Foundational: shared rules
Task: "T021 access.py"   Task: "T022 versions.py"   Task: "T023 audiences.py"   Task: "T024 public_html.py"

# US1: after the store exists (T047)
Task: "T050 list"   Task: "T052 add items"   Task: "T053 people and activity"   Task: "T054 work-item field"

# US2: tests, then after the client exists (T076)
Task: "T056 workflow"   Task: "T058 publishing"   Task: "T059 concurrency"   Task: "T060 tick"
Task: "T077 review"   Task: "T078 schedule"   Task: "T080 settings"

# US3: independent foundations
Task: "T089 client"   Task: "T090 server API"   Task: "T091 light shell"

# US4: write the test (T096) while US3 is in progress; the rest is sequential

# US6: tests
Task: "T100 address policy"   Task: "T101 fetch"   Task: "T102 endpoints"

# US5: tests, then the two web tasks after T127
Task: "T114 identity"   Task: "T115 widget API"
Task: "T128 targeting"   Task: "T129 settings"

# US7: after the endpoints exist
Task: "T134 page"   Task: "T135 widget"   Task: "T136 dialog"

# US8: tests, then independent parts
Task: "T137 subscriptions"   Task: "T138 deliveries"
Task: "T140 templates"   Task: "T141 webhook"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational.
2. Complete US1, then stop and run quickstart scenario 1. This is the smallest useful increment: it replaces the spreadsheet and shared document inside the workspace.
3. The smallest **public** increment is US1 + US2 + US3. Do not turn on `ENABLE_RELEASES` for customers before the leak matrix (T082) passes.

### Incremental Delivery

1. US1: internal release notes
2. US2 and US3: public changelog and feed
3. US4: hotfixes. US6: images
4. US5: widget and targeting
5. US7 and US8: preview, email and webhook
6. Polish: approved corrections, metrics, deployment. Then general availability

### Parallel Team Strategy

One group takes Setup to US2 together, because the rules are shared. After US3, one developer can take US6 → US5 → US7 while another takes US8 and then T148.

---

## Decisions made while generating tasks

Nobody was available to confirm these. Each can be changed without redesign.

| # | Decision | Reason |
|---|---|---|
| D1 | US6 is placed before US5, both P2 | plan.md delivery order: the widget needs image serving |
| D2 | Audience and targeting **endpoints** are in US2, their **UI** is in US5 | US2 scenario 7 and US3 scenario 2 need targeted content. plan.md brings the targeting editor with the widget |
| D3 | The `release.published` webhook is in US8 | plan.md step 8: it shares the delivery table with email. US2 and US3 therefore do not send it yet |
| D4 | Logo upload gets two new endpoints (T108) | contracts/app-api.md has none, but FR-052 requires a logo |
| D5 | The web app learns that Releases is off from a 404 on `filter-options` | No contract offers a separate flag, and the switch can differ per workspace |
| D6 | "Releases" is a fixed sidebar item | A customizable item would need a new stored preference key |
| D7 | Files not listed in plan.md: `activity.py`, `errors.py`, `changelog_settings.py`, `interactions.py`, `subscriptions.py` and `metrics.py` in `apps/api/plane/utils/releases/`, and `release_metrics_task.py` in `bgtasks/` | Keeps rules in the shared package, as plan.md requires |

## Notes

- Commit after each task or logical group. Open PRs against `preview`.
- If another migration lands first, merge `preview`, delete `0126_releases.py` and run T013 again.
- Stop at any checkpoint to validate the story on its own.
