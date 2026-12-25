---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature and plan.md names the pytest and vitest suites, so each story starts with its test tasks. Write them first and see them fail before implementing. `apps/web`, `apps/space` and `apps/admin` have no test runner; none is added (plan.md, Constitution Check).

**Organization**: Tasks are grouped by user story, in the priority order of spec.md (P1 → P3), so each story can be implemented and tested as its own increment behind the `releases` switch.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US13)
- Every task names the file(s) it touches

## Path Conventions

- Backend: `apps/api/plane/` (Django project), tests in `apps/api/plane/tests/`, email templates in `apps/api/templates/`
- Web app: `apps/web/`; public app: `apps/space/`; instance admin: `apps/admin/`
- Shared packages: `packages/types`, `packages/constants`, `packages/services`, `packages/blocks`, `packages/i18n`
- "research §n" = `specs/001-releases-changelog/research.md`; "contracts/x.md" = `specs/001-releases-changelog/contracts/x.md`; `data-model.md` = `specs/001-releases-changelog/data-model.md`

## Rules that apply to every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Migrations are generated with `cd apps/api && uv run python manage.py makemigrations db -n <name>`; commit the migration together with the rewritten `apps/api/migrations_lockfile.txt` and never edit the lockfile by hand. Migration tasks are sequential — never run two at once.
- Field types, lengths, defaults, nullability, enum values and unique constraints come from `data-model.md`. Tasks cite the fields (`Entity.field`) instead of repeating the constraints.
- Views stay thin: every rule lives in `apps/api/plane/utils/release/` and is called from all routes (research §1, FR-064). Views never set `Release.status`.
- User-visible strings go in the `release` i18n namespace; `en` is the source of truth, every locale gets the same keys, and locale files are changed with the `translate` skill.
- Front-end primitives come from `@makeplane/propel`; shared composite components from `@plane/blocks` subpath imports.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty scaffolding that later phases fill in. No behaviour.

- [X] T001 Create the rules package `apps/api/plane/utils/release/__init__.py` and the new contract-test directory `apps/api/plane/tests/contract/space/__init__.py`
- [X] T002 [P] Add release settings to `apps/api/plane/settings/common.py`: scoped throttle rates for the changelog scopes (values in research §8, §11, §12 and contracts/public-api.md) and the image limits `RELEASE_IMAGE_MAX_BYTES` (10 MB), per-image timeout (30 s), redirect limit (5) and publish-time image budget (40 s) from research §10
- [X] T003 [P] Create shared types from the payload shapes in contracts/app-api.md, contracts/public-api.md and contracts/widget.md in `packages/types/src/release/release.ts`, `packages/types/src/release/changelog.ts` and `packages/types/src/release/index.ts`, and export them from `packages/types/src/index.ts`
- [X] T004 [P] Create `packages/constants/src/release.ts` (status values and labels keys, default section map, paste limit 500, note limit 2,000, reaction emoji allow-list, widget entry count 20) and export it from `packages/constants/src/index.ts`
- [X] T005 [P] Add the `release` namespace: register it in `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/<lang>/release.json` for all 22 locales with the shared keys (feature name, status names); use the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The core tables, the feature switch, live role resolution, version parsing and the audit writer. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T006 [P] Unit tests for version parsing, patch detection and sort keys (including `v` prefix, `2027.04`, leading zeros, 9-digit limit) in `apps/api/plane/tests/unit/utils/test_release_version.py`
- [X] T007 [P] Model tests for defaults, unique constraints with soft delete, parsed-version columns set on save and append-only owner history in `apps/api/plane/tests/unit/models/test_release_models.py`
- [X] T008 [P] Unit tests for the feature switch and live role resolution (Admin, Member, Guest, deactivated member, non-member; owner/editor/approver rows that stop counting after demotion) in `apps/api/plane/tests/unit/utils/test_release_roles.py`

### Implementation of the foundation

- [X] T009 Create the release models in `apps/api/plane/db/models/release.py`, each field as defined in `data-model.md`: `Release.workspace`, `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.intro_html`, `Release.audiences`, `Release.submitted_by`, `Release.submitted_at`, `Release.approved_by`, `Release.approved_at`, `Release.approved_content_digest`, `Release.review_comment`, `Release.publish_at`, `Release.publish_timezone`, `Release.scheduled_by`, `Release.scheduled_under_patch_exemption`, `Release.published_at`, `Release.published_by`, `Release.published_under_patch_exemption`, `Release.public_slug`, `Release.update_review`, `Release.update_requested_by`, `Release.assembled_by_paste`, `Release.archived_at`, `Release.archived_by` (plus the constraints, indexes and validation listed under that entity); `ReleaseOwnerHistory.release`, `ReleaseOwnerHistory.user`, `ReleaseOwnerHistory.since`; `ReleaseEditor.release`, `ReleaseEditor.user`, `ReleaseEditor.added_by`; `ReleaseSection.release`, `ReleaseSection.key`, `ReleaseSection.title`, `ReleaseSection.intro_html`, `ReleaseSection.sort_order`, `ReleaseSection.audiences`; `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.entry_id`, `ReleaseItem.section`, `ReleaseItem.section_assigned_manually`, `ReleaseItem.sort_order`, `ReleaseItem.added_by`, `ReleaseItem.added_via`, `ReleaseItem.audiences`, `ReleaseItem.accepted_draft_html`, `ReleaseItem.draft_accepted_by`, `ReleaseItem.draft_accepted_at`, `ReleaseItem.pinned_note_html`, `ReleaseItem.pinned_at`, `ReleaseItem.ignored_note_digest`; `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.field`, `ReleaseActivity.old_value`, `ReleaseActivity.new_value`, `ReleaseActivity.issue_identifier`, `ReleaseActivity.comment`, `ReleaseActivity.epoch`
- [X] T010 Create the changelog configuration models in `apps/api/plane/db/models/changelog.py`, each field as defined in `data-model.md`: `ChangelogSettings.workspace`, `ChangelogSettings.is_enabled`, `ChangelogSettings.is_feature_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.section_map`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skips_approval`, `ChangelogSettings.feedback_project`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.credentials_rotated_at`, `ChangelogSettings.cache_generation`; `ChangelogApprover.workspace`, `ChangelogApprover.user`, `ChangelogApprover.added_by`; `ChangelogAudience.workspace`, `ChangelogAudience.key`, `ChangelogAudience.name`; `ChangelogSettingsActivity.workspace`, `ChangelogSettingsActivity.actor`, `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.old_value`, `ChangelogSettingsActivity.new_value`, `ChangelogSettingsActivity.created_at` (must exist before the previous task's audience relations resolve — implement the two model files together)
- [X] T011 Export the new models from `apps/api/plane/db/models/__init__.py`, generate the migration in `apps/api/plane/db/migrations/` (`-n releases_core`) and commit the rewritten `apps/api/migrations_lockfile.txt`
- [X] T012 [P] Add factories for Release, ReleaseEditor, ReleaseSection, ReleaseItem, ChangelogSettings, ChangelogApprover and ChangelogAudience to `apps/api/plane/tests/factories.py`
- [X] T013 [P] Implement `MAJOR.MINOR.PATCH` parsing, `is_patch` and list sort keys in `apps/api/plane/utils/release/version.py` and call it from `Release.save` so `data-model.md` `Release.version_major`, `Release.version_minor` and `Release.version_patch` are always derived, never client-supplied
- [X] T014 [P] Add `ENABLE_RELEASES` (key, category and default as in the Instance configuration table of `data-model.md`) to `apps/api/plane/utils/instance_config_variables/core.py` and implement `releases_enabled(workspace)` in `apps/api/plane/utils/release/feature.py` (research §13; uses `data-model.md` `ChangelogSettings.is_feature_enabled` only when not self-managed)
- [X] T015 Implement live role resolution (viewer, owner, editor, workspace admin, approver, and the per-action checks of the permission matrix in contracts/app-api.md) in `apps/api/plane/utils/release/roles.py` (research §2)
- [X] T016 [P] Implement the release and settings audit writers (verbs from contracts/events.md) in `apps/api/plane/utils/release/activity.py`
- [X] T017 Create `ReleaseViewerPermission`, `ChangelogAdminPermission` (role == 20 only) and a view mixin that answers the generic `404` when the feature is off or the caller is not a viewer in `apps/api/plane/app/permissions/release.py`, and export them from `apps/api/plane/app/permissions/__init__.py` (do not reuse `WorkSpaceAdminPermission` or `WorkspaceEntityPermission` — research §2)
- [X] T018 [P] Add `is_releases_enabled` to the instance payload in `apps/api/plane/license/api/views/instance.py` and to the instance type in `packages/types/src/instance/`

**Checkpoint**: Foundation ready — migrations apply, `makemigrations --check` is clean, foundation tests pass

---

## Phase 3: User Story 1 - Assemble a release from work across projects (Priority: P1) 🎯 MVP

**Goal**: A Member creates a release, becomes its owner, adds work items by picker and by paste, invites editors, and finds releases in a filterable list. Guests have no access.

**Independent Test**: Create a release, add items by search and by pasting a mixed list of valid, unknown and inaccessible identifiers, invite an editor, and confirm the release shows the expected rows, one "not found or not available to you" list and the right people (quickstart.md, Scenario 1).

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests for paste parsing and resolution (separators, identifiers and links, foreign host or workspace slug, duplicates, 500 limit refused before any lookup, constant query count, unknown and inaccessible identifiers in the same `unresolved` list) in `apps/api/plane/tests/unit/utils/test_release_items_paste.py`
- [X] T020 [P] [US1] Contract tests for release create/list/detail/patch, list filters and ordering, and the `404`/`403` rules for Admin, Member, Guest, non-member, anonymous and feature-off in `apps/api/plane/tests/contract/app/test_release_crud_app.py`
- [X] T021 [P] [US1] Contract tests for editors, ownership transfer, admin reassignment and immediate loss of rights on demotion (FR-004, FR-065) in `apps/api/plane/tests/contract/app/test_release_people_app.py`
- [X] T022 [P] [US1] Contract tests for the picker, add, paste and remove endpoints: only viewable work items, `acknowledge_visibility` required, allow-listed row payload with no other work-item field, an item in two releases, an editor adding an item the owner cannot view, the activity feed entries in `apps/api/plane/tests/contract/app/test_release_items_app.py`

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement `viewable_issues(user, workspace)`, paste parsing/one-query resolution with `added` / `already_present` / `unresolved`, and the allow-listed row payload in `apps/api/plane/utils/release/items.py` (research §3; writes `data-model.md` `ReleaseItem.added_by`, `ReleaseItem.added_via`, `ReleaseItem.entry_id` and sets `Release.assembled_by_paste`)
- [X] T024 [P] [US1] Implement the section map lookup and initial placement of an item from its labels (creating sections on first use, `other` always present) in `apps/api/plane/utils/release/sections.py` (`data-model.md` `ChangelogSettings.section_map`, `ReleaseSection.key`, `ReleaseItem.section`, `ReleaseItem.sort_order`)
- [X] T025 [US1] Create the release list/detail/write serializers and the row serializer (never nesting the issue serializer, no `expand`/`fields`) in `apps/api/plane/app/serializers/release.py` and export them from `apps/api/plane/app/serializers/__init__.py` (validation per `data-model.md` `Release.name`, `Release.version`, `Release.target_date`)
- [X] T026 [US1] Implement release list (filters, ordering), create, detail and `PATCH` of name, version and target date, plus the editors and owner endpoints (owner-history row and activity on every change) in `apps/api/plane/app/views/release/base.py` (contracts/app-api.md, Releases and People; `data-model.md` `ReleaseEditor.user`, `ReleaseOwnerHistory.since`)
- [X] T027 [US1] Implement items list, work-item search, add, paste and delete in `apps/api/plane/app/views/release/item.py` (contracts/app-api.md, Items; removal refused once published)
- [X] T028 [P] [US1] Implement the activity feed endpoint in `apps/api/plane/app/views/release/activity.py`
- [X] T029 [US1] Create `apps/api/plane/app/views/release/__init__.py` and `apps/api/plane/app/urls/release.py` with the routes above, and register them in `apps/api/plane/app/views/__init__.py` and `apps/api/plane/app/urls/__init__.py`
- [X] T030 [US1] Remove a deleted work item from unpublished releases and record `item_removed` with its identifier: add the helper to `apps/api/plane/utils/release/items.py` and call it from the issue-delete paths in `apps/api/plane/app/views/issue/base.py` and `apps/api/plane/api/views/issue.py` (research §14)
- [X] T031 [P] [US1] Create the web service for the US1 endpoints in `apps/web/services/release.service.ts`
- [X] T032 [US1] Create the release list/detail store in `apps/web/store/release/release.store.ts` and register it in `apps/web/store/root.store.ts`
- [X] T033 [US1] Add the `releases` and `releases/:releaseId` routes to `apps/web/app/routes/core.ts` and the "Releases" sidebar item (hidden for Guests and when `is_releases_enabled` is false) to `packages/constants/src/workspace.ts`
- [X] T034 [P] [US1] Build the Releases list page with status/project/owner/target-date filters, version badge and create modal in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/header.tsx`, `apps/web/components/releases/list/root.tsx`, `apps/web/components/releases/list/filters.tsx`, `apps/web/components/releases/version-badge.tsx` and `apps/web/components/releases/create-release-modal.tsx`
- [X] T035 [US1] Build the release page with read-only item rows grouped by section in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx`, `apps/web/components/releases/editor/root.tsx` and `apps/web/components/releases/editor/item-row.tsx`
- [X] T036 [P] [US1] Build the work-item picker and the paste dialog, both showing the FR-008 visibility notice and the single "not found or not available to you" result list, in `apps/web/components/releases/editor/work-item-picker.tsx` and `apps/web/components/releases/editor/paste-dialog.tsx`
- [X] T037 [P] [US1] Build the people panel (editors, transfer, admin reassign) and the activity list in `apps/web/components/releases/people/people-panel.tsx` and `apps/web/components/releases/activity/activity-list.tsx`
- [X] T038 [US1] Add the US1 strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: A release can be assembled end to end in the app; Guests get `404` everywhere

---

## Phase 4: User Story 2 - Write and organise the release notes (Priority: P1)

**Goal**: A Release note field on every work item; the release editor shows each item's note or a draft, lets owners and editors edit notes of any item in the release, accept drafts, and arrange items into sections with intros.

**Independent Test**: Add items with and without Release notes, edit notes from the work item and from the release editor (including as a non-member of the item's project), move items between sections, and confirm rows and work-item activity reflect every change (quickstart.md, Scenario 2).

### Tests for User Story 2

- [X] T039 [P] [US2] Unit tests for the effective note order, the deterministic draft (title + first non-empty paragraph, 500 characters, no images/mentions/links) and draft acceptance in `apps/api/plane/tests/unit/utils/test_release_notes.py`
- [X] T040 [P] [US2] Contract tests for the work-item Release note field (2,000-character limit, activity row), the release-editor note endpoint (non-member editor, item must be in the release, only the three note columns change, nothing else returned), accept-drafts, and section create/edit/delete/move with intro in `apps/api/plane/tests/contract/app/test_release_notes_app.py`

### Implementation for User Story 2

- [X] T041 [US2] Add the Release note columns to `apps/api/plane/db/models/issue.py` as defined in `data-model.md` — `Issue.release_note_html`, `Issue.release_note_stripped`, `Issue.release_note_updated_at` — generate the migration in `apps/api/plane/db/migrations/` (`-n issue_release_note`) and commit `apps/api/migrations_lockfile.txt`
- [X] T042 [US2] Make `release_note_html` readable and writable (sanitised with `validate_html_content`, limit enforced on the stripped text per `data-model.md` `Issue.release_note_stripped`) in `apps/api/plane/app/serializers/issue.py` and `apps/api/plane/api/serializers/issue.py`
- [X] T043 [P] [US2] Add `track_release_note` to `ISSUE_ACTIVITY_MAPPER` (`field = "release_note"`) in `apps/api/plane/bgtasks/issue_activities_task.py`
- [X] T044 [P] [US2] Implement the effective note, `note_source`, the deterministic generated draft and draft acceptance (single and bulk) in `apps/api/plane/utils/release/notes.py` (research §4; writes `data-model.md` `ReleaseItem.accepted_draft_html`, `ReleaseItem.draft_accepted_by`, `ReleaseItem.draft_accepted_at`)
- [X] T045 [US2] Add the note endpoint (`update_fields` limited to the three note columns, `IssueActivity` written under the editor's name), `accept-drafts` and item `PATCH` (`section_id`, `sort_order`; sets `data-model.md` `ReleaseItem.section_assigned_manually`) to `apps/api/plane/app/views/release/item.py`, and extend the row serializer in `apps/api/plane/app/serializers/release.py` with `note_html` and `note_source`
- [X] T046 [P] [US2] Complete ordering, moving and section create/edit/delete (items of a deleted section move to *Other*; `other` cannot be deleted) in `apps/api/plane/utils/release/sections.py` and expose them in `apps/api/plane/app/views/release/section.py` (`data-model.md` `ReleaseSection.title`, `ReleaseSection.intro_html`, `ReleaseSection.sort_order`)
- [X] T047 [US2] Add `intro_html` (`data-model.md` `Release.intro_html`) to release `PATCH` in `apps/api/plane/app/views/release/base.py`, add `counts.unaccepted_drafts` to the detail serializer, and register the section, note and accept-drafts routes in `apps/api/plane/app/urls/release.py`
- [X] T048 [P] [US2] Add `release_note_html` to the work-item types in `packages/types/src/issues/` and build the Release note field (existing rich-text editor, character counter, images off until User Story 12) in `apps/web/components/issues/release-note/release-note-field.tsx`
- [X] T049 [US2] Show the Release note field under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`, and render the `release_note` activity row in `apps/web/components/issues/issue-detail/issue-activity/`
- [X] T050 [US2] Add note, draft and section methods to `apps/web/services/release.service.ts` and create `apps/web/store/release/release-editor.store.ts` (registered in `apps/web/store/root.store.ts`)
- [X] T051 [US2] Build inline note editing, the *Draft from work item* marker with accept / accept-all, drag between sections, reordering, and release and section intros in `apps/web/components/releases/editor/note-editor.tsx`, `apps/web/components/releases/editor/section-block.tsx`, `apps/web/components/releases/editor/item-row.tsx` and `apps/web/components/releases/editor/root.tsx`
- [X] T052 [US2] Add the US2 strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Releases have usable notes; acceptance scenario 2.6 (confirmation of unaccepted drafts on submit/publish) is completed by the workflow in User Story 3

---

## Phase 5: User Story 3 - Review, approve and publish with an embargo (Priority: P1)

**Goal**: Submit → approve or send back → publish now or schedule; exactly-once automatic publishing; a published snapshot; activity for every step. Nothing leaves the workspace before the publish moment.

**Independent Test**: Take a release through submit → approve → schedule; confirm the approver exclusions, the approval-kept/approval-lost rules, publication within a minute after the scheduled time and exactly one `release.published` event (quickstart.md, Scenario 3; the public-surface checks of steps 7–8 are completed with User Story 4).

### Tests for User Story 3

- [X] T053 [P] [US3] Unit tests for every row of the State transitions table in `data-model.md` except the patch-exemption and targeting rows: eligibility, FR-023 exclusions (owner, former owner, submitter), digest mismatch, wording edit keeps approval, adding an item resets it, unschedule target, empty release, changelog off, unaccepted-draft confirmation, pinning and pending updates in `apps/api/plane/tests/unit/utils/test_release_workflow.py`
- [X] T054 [P] [US3] Unit tests for local time + zone → instant (gap moves forward, fold takes the earlier, past refused, instant mismatch) in `apps/api/plane/tests/unit/utils/test_release_schedule.py`
- [X] T055 [P] [US3] Unit tests for the customer-safe allow-list (script, event handlers, `style`, `class`, `iframe`, `form`, SVG, `javascript:` links, mentions removed, Plane links unwrapped, every `img` dropped unless produced by the image step) in `apps/api/plane/tests/unit/utils/test_release_sanitizer.py`
- [X] T056 [P] [US3] Unit tests for snapshot build/refresh, content digest, the anonymous projection, slug allocation (duplicates, reserved words, immutability) and the absence of identifiers, assignees, states and labels in `apps/api/plane/tests/unit/utils/test_release_snapshot.py`
- [X] T057 [P] [US3] Task tests for `publish_due_releases` / `publish_release`: never before the time, catch-up after a missed minute, second attempt is a no-op, changelog off stays scheduled with one notification, no-longer-eligible returns to draft, webhook enqueued once on commit in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`
- [X] T058 [P] [US3] Contract tests for every Workflow endpoint and its `409` codes, role checks, archive, `activity/?since_approval=true`, pending-update accept/ignore, and the minimal changelog settings endpoints (admin only) in `apps/api/plane/tests/contract/app/test_release_workflow_app.py`

### Implementation for User Story 3

- [X] T059 [US3] Add `ReleaseSnapshot` to `apps/api/plane/db/models/release.py` (`data-model.md` `ReleaseSnapshot.release`, `ReleaseSnapshot.revision`, `ReleaseSnapshot.content`, `ReleaseSnapshot.content_digest`, `ReleaseSnapshot.stats`, `ReleaseSnapshot.built_at`, `ReleaseSnapshot.built_by`) and `data-model.md` `Webhook.release` to `apps/api/plane/db/models/webhook.py`; export, generate the migration in `apps/api/plane/db/migrations/` (`-n release_snapshot_webhook`) and commit `apps/api/migrations_lockfile.txt`
- [X] T060 [US3] Create the admin-only changelog settings endpoint limited to `is_enabled`, `require_approval` and `patch_skips_approval` (lazy creation with defaults, every change written to the settings audit) and the viewer-readable `changelog/editor-context/` endpoint in `apps/api/plane/app/views/workspace/changelog.py`, with routes in `apps/api/plane/app/urls/release.py` (`data-model.md` `ChangelogSettings.is_enabled`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skips_approval`; the rest of the settings arrives in User Story 6)
- [X] T061 [P] [US3] Implement the customer-safe sanitiser in `apps/api/plane/utils/release/sanitizer.py` (allow-list in research §7)
- [X] T062 [P] [US3] Implement schedule resolution in `apps/api/plane/utils/release/schedule.py` (research §6; `data-model.md` `Release.publish_at`, `Release.publish_timezone`)
- [X] T063 [US3] Add pinning, `pending_update` and accept/ignore of pending updates to `apps/api/plane/utils/release/notes.py` (research §4; `data-model.md` `ReleaseItem.pinned_note_html`, `ReleaseItem.pinned_at`, `ReleaseItem.ignored_note_digest`); editing a note through the release editor updates the pin and the work item together
- [X] T064 [US3] Implement snapshot build and refresh, the content digest, the anonymous projection, publish-time `stats`, header-only refresh for name/version edits and `public_slug` allocation in `apps/api/plane/utils/release/snapshot.py` (research §7; `data-model.md` `ReleaseSnapshot.content`, `ReleaseSnapshot.stats`, `Release.public_slug`); no code path from the snapshot to `Issue` after build
- [X] T065 [US3] Implement the state machine in `apps/api/plane/utils/release/workflow.py`: submit, withdraw, approve (digest check, FR-023), send back, publish, schedule, unschedule, update (refresh), archive, the eligibility test, the wording-vs-scope classification with approval reset on item add, the unaccepted-drafts confirmation, row locking and an activity entry per transition (research §5; State transitions in `data-model.md`; fields `Release.status`, `Release.submitted_by`, `Release.submitted_at`, `Release.approved_by`, `Release.approved_at`, `Release.approved_content_digest`, `Release.review_comment`, `Release.scheduled_by`, `Release.published_at`, `Release.published_by`, `Release.archived_at`, `Release.archived_by`)
- [X] T066 [US3] Route item add/remove, note edits, intro/section edits and name/version edits through the workflow classification in `apps/api/plane/app/views/release/item.py`, `apps/api/plane/app/views/release/section.py` and `apps/api/plane/app/views/release/base.py` so approved/scheduled releases keep or lose approval per FR-027/FR-028 and responses carry the resulting `status`
- [X] T067 [US3] Implement `publish_due_releases` (beat) and `publish_release` (single guarded transaction, `transaction.on_commit` hooks) in `apps/api/plane/bgtasks/release_publish_task.py` and add the every-minute beat entry in `apps/api/plane/celery.py` (research §6)
- [X] T068 [P] [US3] Add the `release` event payload (contracts/events.md) to `apps/api/plane/bgtasks/webhook_task.py` and the `release` toggle to `apps/api/plane/app/serializers/webhook.py`
- [X] T069 [US3] Create the in-app notifications listed in contracts/events.md (submitted, approved / sent back, scheduled release could not publish, published by the scheduler) from `transaction.on_commit` hooks in `apps/api/plane/utils/release/workflow.py`
- [X] T070 [US3] Implement the workflow endpoints (`submit`, `withdraw`, `approve`, `send-back`, `schedule/resolve`, `schedule`, `unschedule`, `publish`, `update`, `archive`) in `apps/api/plane/app/views/release/workflow.py`, the `pending-update` endpoint in `apps/api/plane/app/views/release/item.py`, `?since_approval=true` in `apps/api/plane/app/views/release/activity.py`, the detail fields `content_digest`, `permissions`, `requires_approval`, `counts.pending_updates` in `apps/api/plane/app/serializers/release.py`, and the routes in `apps/api/plane/app/urls/release.py`
- [X] T071 [P] [US3] Add workflow methods to `apps/web/services/release.service.ts` and `apps/web/store/release/release.store.ts`, and the `release` toggle to `packages/types/src/webhook.ts` and the webhook form in `apps/web/components/web-hooks/form/`
- [X] T072 [US3] Build the review bar (status, submit/withdraw, approve with digest, send back with comment, publish, update, archive, the reason a person cannot approve) and the unaccepted-drafts confirmation dialog in `apps/web/components/releases/review/review-bar.tsx` and `apps/web/components/releases/review/unaccepted-drafts-dialog.tsx`
- [X] T073 [P] [US3] Build the schedule dialog (date, time, zone; shows the resolved instant before confirming) in `apps/web/components/releases/review/schedule-dialog.tsx`
- [X] T074 [P] [US3] Show pending updates on rows with accept/ignore and "changed since approval" in the activity list in `apps/web/components/releases/editor/item-row.tsx` and `apps/web/components/releases/activity/activity-list.tsx`
- [X] T075 [US3] Add the US3 strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Releases move through review to `published` on time and exactly once; the targeting half of acceptance scenario 3.7 is completed in User Story 8

---

## Phase 6: User Story 4 - Read the public changelog and feed (Priority: P1)

**Goal**: Anyone can read published releases on `/{workspace_slug}/changelog`, on a page per release and in an Atom feed; edits and archives show within a minute; a changelog that is off looks like a workspace that does not exist.

**Independent Test**: Publish two releases, open the changelog address and feed signed out, and confirm they show exactly the public content of published releases and nothing else (quickstart.md, Scenario 3 steps 7–8 and Scenario 12).

### Tests for User Story 4

- [X] T076 [P] [US4] Unit tests for the anonymous-payload cache and generation counter (hit, bump on publish/refresh/archive/rename/settings change, TTL backstop) in `apps/api/plane/tests/unit/utils/test_release_cache.py`
- [X] T077 [P] [US4] Contract tests for `settings/`, `releases/`, `releases/{slug}/` and `feed.xml`: fields limited to FR-020, newest first, pagination, 50-entry feed with real publish times, rename keeps the address, archive removes, identical refusal for every "not available" case, cache headers, no `Vary: Cookie` in `apps/api/plane/tests/contract/space/test_changelog_public.py`
- [X] T078 [P] [US4] Contract tests for the embargo: draft, in-review, approved and scheduled releases leave no trace in any public response, an unpublished release address is byte-identical to an unknown one, and a session cookie or API key changes nothing in `apps/api/plane/tests/contract/space/test_changelog_embargo.py`
- [X] T079 [P] [US4] Vitest tests for the public changelog service in `packages/services/src/changelog/sites-changelog.service.test.ts`
- [X] T080 [P] [US4] Vitest tests for the shared renderer (renders sections, entries and reaction counts; renders nothing it was not given; names and titles escaped) in `packages/blocks/src/__tests__/changelog.test.tsx`

### Implementation for User Story 4

- [X] T081 [P] [US4] Implement the anonymous-payload cache keyed by workspace and `data-model.md` `ChangelogSettings.cache_generation` in `apps/api/plane/utils/release/cache.py`, and bump the generation inside the publish, update, archive, name/version and settings transactions in `apps/api/plane/utils/release/workflow.py` and `apps/api/plane/app/views/workspace/changelog.py` (research §8)
- [X] T082 [P] [US4] Create the scoped read throttles in `apps/api/plane/throttles/changelog.py`
- [X] T083 [P] [US4] Implement the Atom 1.0 document in `apps/api/plane/utils/release/feed.py` (research §8, contracts/public-api.md)
- [X] T084 [US4] Create the public serializers in `apps/api/plane/space/serializer/changelog.py` and the identity-blind views (`authentication_classes = []`, one refusal helper, snapshot only) for `settings/`, `releases/`, `releases/{release_slug}/` and `feed.xml` in `apps/api/plane/space/views/changelog.py`
- [X] T085 [US4] Create `apps/api/plane/space/urls/changelog.py` and register it in `apps/api/plane/space/urls/__init__.py` and `apps/api/plane/space/views/__init__.py`
- [X] T086 [P] [US4] Create the public service in `packages/services/src/changelog/sites-changelog.service.ts` and `packages/services/src/changelog/index.ts`, exported from `packages/services/src/index.ts`
- [X] T087 [P] [US4] Create the read-only renderer (release entry, section, entry list, reaction counts) in `packages/blocks/src/changelog/release-entry.tsx`, `packages/blocks/src/changelog/section.tsx`, `packages/blocks/src/changelog/entry-list.tsx`, `packages/blocks/src/changelog/reactions.tsx` and `packages/blocks/src/changelog/index.ts`, and add the `./changelog` subpath export to `packages/blocks/package.json`
- [X] T088 [US4] Create `apps/space/store/changelog.store.ts` and register it in `apps/space/store/root.store.ts`
- [X] T089 [US4] Add the changelog routes to `apps/space/app/routes.ts` and build the layout, list page and release page (client-side fetch only, same not-found for every refusal) in `apps/space/app/[workspaceSlug]/changelog/layout.tsx`, `apps/space/app/[workspaceSlug]/changelog/page.tsx`, `apps/space/app/[workspaceSlug]/changelog/[releaseSlug]/page.tsx` and `apps/space/components/changelog/page-shell.tsx`
- [X] T090 [P] [US4] Add the feed resource route that answers every slug with the same redirect to the API feed in `apps/space/app/[workspaceSlug]/changelog/feed[.]xml.ts`
- [X] T091 [P] [US4] Show the public address of a published release (`public_url`) on the release page in `apps/web/components/releases/review/review-bar.tsx`
- [X] T092 [US4] Add the public-page strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: The P1 set is complete — a team can assemble, write, approve, publish and be read publicly. Images appear on public surfaces from User Story 12; until then the snapshot omits them (never hot-links)

---

## Phase 7: User Story 5 - Publish a hotfix note without waiting for approval (Priority: P2)

**Goal**: A patch release can be published or scheduled from `draft` without review while the exemption is on, and the exemption cannot be used to dodge review.

**Independent Test**: With approval required, publish a `3.8.1` release from `draft` as its owner, then try to turn it into a non-patch version and confirm the review requirement cannot be sidestepped (quickstart.md, Scenario 4).

### Tests for User Story 5

- [X] T093 [P] [US5] Extend `apps/api/plane/tests/unit/utils/test_release_workflow.py` with the patch rows of the State transitions table in `data-model.md`: exempt publish/schedule from draft, exemption off, unparsed and `x.y.0` versions never exempt, version leaving patch withdraws schedule and flag, post-publish version change limited to an eligible approver, publisher re-check after settings change
- [X] T094 [P] [US5] Contract tests for the four acceptance scenarios of User Story 5 and the recorded activity (`published` with `patch_exemption`, `version_changed`, `approval_reset`) in `apps/api/plane/tests/contract/app/test_release_patch_exemption_app.py`

### Implementation for User Story 5

- [X] T095 [US5] Add the patch exemption to eligibility and to publish/schedule from `draft`, the version-change rules for unpublished and published releases, and the "approval now required" reset in `apps/api/plane/utils/release/workflow.py` (research §5; `data-model.md` `Release.scheduled_under_patch_exemption`, `Release.published_under_patch_exemption`, `ChangelogSettings.patch_skips_approval`)
- [X] T096 [US5] Re-check eligibility in the publisher so a scheduled, unapproved release that is no longer exempt returns to `draft` with a notification in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T097 [US5] Apply the version-change rules on release `PATCH` (refusal with a reason for a non-approver, `status` in the response) in `apps/api/plane/app/views/release/base.py`
- [X] T098 [US5] Show "publishes without review (patch release)" on the review bar, the exemption in the activity list and the version-change refusal message in `apps/web/components/releases/review/review-bar.tsx` and `apps/web/components/releases/activity/activity-list.tsx`, with strings added to every locale's `packages/i18n/src/locales/<lang>/release.json` using the `translate` skill

**Checkpoint**: Hotfix flow works and is recorded; the exemption cannot be abused

---

## Phase 8: User Story 6 - Set up the changelog (Priority: P2)

**Goal**: Workspace admins manage the changelog switch, branding, section map, approvers, approval rules, feedback project and widget credentials; instance admins can switch Releases off.

**Independent Test**: As an admin change each setting and observe its effect; as a Member confirm none can be read in editable form or changed (quickstart.md, Scenario 5).

### Tests for User Story 6

- [X] T099 [P] [US6] Contract tests for all changelog settings endpoints: admin only (Member `403`, Guest `404`), first enable generates key and secret, field validation, approver list (active Members only; removed or demoted approver can no longer approve), key and secret regeneration with immediate effect, secret never in any other payload, reveal audited, settings audit trail, editor-context exposes no secrets in `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`
- [X] T100 [P] [US6] Contract tests for the instance-admin configuration endpoints and for the switch turning off the app API and every public surface in `apps/api/plane/tests/contract/app/test_release_instance_config_app.py`

### Implementation for User Story 6

- [X] T101 [P] [US6] Implement widget-key and identity-secret generation, encryption at rest with `plane.license.utils.encryption`, rotation and constant-time key comparison in `apps/api/plane/utils/release/identity.py` (research §9; `data-model.md` `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.credentials_rotated_at`)
- [X] T102 [P] [US6] Add the `CHANGELOG_LOGO` entity type (FileAsset table in `data-model.md`) to `apps/api/plane/db/models/asset.py` without adding it to the `StaticFileAssetEndpoint` allow-list
- [X] T103 [US6] Complete the settings serializer and `GET`/`PATCH changelog/settings/` (branding, section map, feedback project in the same workspace with Intake enabled, credentials on first enable, `public_url`, `feed_url`, `embed_snippet`, cache-generation bump, audit) in `apps/api/plane/app/serializers/release.py` and `apps/api/plane/app/views/workspace/changelog.py` (`data-model.md` `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`)
- [X] T104 [US6] Add the approvers, `widget-key/regenerate`, `identity-secret` (reveal, `no-store`, audited), `identity-secret/regenerate` and `settings/activity` endpoints to `apps/api/plane/app/views/workspace/changelog.py` and their routes to `apps/api/plane/app/urls/release.py` (`data-model.md` `ChangelogApprover.user`, `ChangelogApprover.added_by`, `ChangelogSettingsActivity.field`)
- [X] T105 [US6] Serve the changelog logo while the changelog is on and return branding from the public `settings/` endpoint in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`
- [X] T106 [US6] Add the instance-admin endpoints `releases/configuration/` (`enable_releases`) and `releases/workspaces/{workspace_id}/` in `apps/api/plane/license/api/views/release.py`, exported from `apps/api/plane/license/api/views/__init__.py` and routed in `apps/api/plane/license/urls.py` (contracts/app-api.md, Instance admin)
- [X] T107 [P] [US6] Create `apps/web/services/changelog-settings.service.ts` and `apps/web/store/release/changelog-settings.store.ts` (registered in `apps/web/store/root.store.ts`)
- [X] T108 [US6] Add the admin-only "Changelog" entry to `packages/constants/src/settings/workspace.ts`, the settings route to `apps/web/app/routes/core.ts` and the page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx`
- [X] T109 [P] [US6] Build the settings sections in `apps/web/components/settings/changelog/general.tsx` (switch, title, logo, accent colour, back link), `apps/web/components/settings/changelog/sections.tsx` (section map), `apps/web/components/settings/changelog/approvals.tsx` (require approval, patch exemption, approvers, feedback project) and `apps/web/components/settings/changelog/widget-credentials.tsx` (embed snippet, regenerate key, reveal/regenerate secret)
- [X] T110 [P] [US6] Apply title, logo, accent colour and the "Back to product" link on the public page in `apps/space/app/[workspaceSlug]/changelog/layout.tsx` and `apps/space/components/changelog/page-shell.tsx`
- [X] T111 [P] [US6] Build the instance-admin Releases page (switch) in `apps/admin/app/(all)/(dashboard)/releases/page.tsx` and add it to `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`
- [X] T112 [US6] Add the settings strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Everything an admin needs to run the changelog is in the interface; audiences are added in User Story 8, subscribers in User Story 10, internal image hosts in User Story 12

---

## Phase 9: User Story 7 - Show "What's new" inside the customer's own app (Priority: P2)

**Goal**: The embed snippet shows a badge, an unread count and a panel with the latest 20 public entries, isolated from the host page.

**Independent Test**: Embed the snippet on a test page, publish a release, and confirm badge, unread count and panel show public entries; an invalid or regenerated key gets nothing (quickstart.md, Scenario 6 steps 2 and 6).

### Tests for User Story 7

- [X] T113 [P] [US7] Unit tests for widget-key checking (current key only, regenerated key refused, constant-time comparison, key of another workspace) in `apps/api/plane/tests/unit/utils/test_release_identity.py`
- [X] T114 [P] [US7] Contract tests for `GET widget/entries/`: latest 20 anonymous entries, missing/wrong/outdated key gets the generic refusal, cacheable headers, a Plane session cookie has no effect, unpublished and changelog-off cases in `apps/api/plane/tests/contract/space/test_changelog_widget.py`

### Implementation for User Story 7

- [X] T115 [US7] Add the entries projection (latest 20 entries a reader may see, grouped under their release, `latest_published_at`) to `apps/api/plane/utils/release/snapshot.py`
- [X] T116 [US7] Implement `GET widget/entries/` (no authentication classes, key check through `identity.py`, cached anonymous payload, widget read throttle) in `apps/api/plane/space/views/changelog_widget.py`, with the route in `apps/api/plane/space/urls/changelog.py` and the throttle in `apps/api/plane/throttles/changelog.py`
- [X] T117 [P] [US7] Add widget methods (requests without credentials, key as query parameter on `GET` and body field on `POST`) to `packages/services/src/changelog/sites-changelog.service.ts`
- [X] T118 [US7] Build the widget frame route with a minimal layout (no user store, no session lookup, the only Space route that may be framed) in `apps/space/app/[workspaceSlug]/changelog/widget/page.tsx`, registered in `apps/space/app/routes.ts`, rendering with `@plane/blocks/changelog`
- [X] T119 [US7] Write the dependency-free loader in `apps/space/public/changelog/widget.js`: badge in a closed shadow root with `textContent`, sandboxed iframe on first open, the `postMessage` envelope and origin/source checks, anonymous unread count from `latest_published_at`, the two namespaced `localStorage` values, `prefers-color-scheme` (contracts/widget.md)
- [X] T120 [US7] Add the widget strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: The widget shows public entries on any site and cannot affect the host page

---

## Phase 10: User Story 8 - Target notes to an audience (Priority: P2)

**Goal**: Admins define audiences; owners and editors target a release, section or item; readers identified by a token signed with the identity secret see their entries, and nobody else does.

**Independent Test**: Target a section to `enterprise`, then load the widget unidentified, as `beta`, as `enterprise`, and with a token forged from page-visible values; only the genuine `enterprise` reader sees the section (quickstart.md, Scenario 6 steps 1 and 3–5).

### Tests for User Story 8

- [X] T121 [P] [US8] Unit tests for targeting evaluation at every level, deleted audiences staying hidden, unknown keys ignored, and widening detection (per-level subset rule, moving an item between sections) in `apps/api/plane/tests/unit/utils/test_release_audience.py`
- [X] T122 [P] [US8] Extend `apps/api/plane/tests/unit/utils/test_release_identity.py` with identity-token verification: HS256 only, signed with the widget key or another secret, missing/expired `exp`, missing `iat`, lifetime over 24 h, `exp` more than 24 h ahead, regenerated secret, reader key derivation
- [X] T123 [P] [US8] Extend `apps/api/plane/tests/contract/space/test_changelog_widget.py` with `widget/identified/` and `widget/seen/`: entitled reader sees targeted entries, others get exactly the anonymous payload with `identified: false`, own unread count, whole-release targeting absent from page, release address and feed
- [X] T124 [P] [US8] Contract tests for response isolation: identified responses are `private, no-store` and never written to the cache, an anonymous request right after an entitled one contains no targeted entry, the cached anonymous URL never varies by token or cookie in `apps/api/plane/tests/contract/space/test_changelog_cache_isolation.py`
- [X] T125 [P] [US8] Contract tests for audience create/rename/remove (admin only, key rules), targeting through release/section/item `PATCH`, approval reset on widening, and the update-review flow on published releases in `apps/api/plane/tests/contract/app/test_release_audience_app.py`

### Implementation for User Story 8

- [X] T126 [US8] Add `ChangelogReaderState` to `apps/api/plane/db/models/changelog.py` (`data-model.md` `ChangelogReaderState.workspace`, `ChangelogReaderState.reader_key`, `ChangelogReaderState.last_seen_at`), export it, generate the migration in `apps/api/plane/db/migrations/` (`-n changelog_reader_state`) and commit `apps/api/migrations_lockfile.txt`
- [X] T127 [P] [US8] Implement targeting evaluation and widening detection in `apps/api/plane/utils/release/audience.py` (research §5)
- [X] T128 [P] [US8] Add identity-token verification and the reader key to `apps/api/plane/utils/release/identity.py` (research §9, contracts/widget.md; `data-model.md` `ChangelogAudience.key`, `ChangelogReaderState.reader_key`)
- [X] T129 [US8] Add audience list/create/rename/remove (soft delete) to `apps/api/plane/app/views/workspace/changelog.py`, audiences to `changelog/editor-context/`, and the routes to `apps/api/plane/app/urls/release.py` (`data-model.md` `ChangelogAudience.key`, `ChangelogAudience.name`)
- [X] T130 [US8] Accept `audience_ids` on release, section and item `PATCH` (`data-model.md` `Release.audiences`, `ReleaseSection.audiences`, `ReleaseItem.audiences`) in `apps/api/plane/app/views/release/base.py`, `apps/api/plane/app/views/release/section.py` and `apps/api/plane/app/views/release/item.py`, recording `audience_changed`
- [X] T131 [US8] Treat widening as a scope change in `apps/api/plane/utils/release/workflow.py`: reset approval and schedule on approved/scheduled releases; on published releases set `data-model.md` `Release.update_review` and `Release.update_requested_by`, refuse **Update** until approved, and add the `update-review/request/` and `update-review/approve/` endpoints to `apps/api/plane/app/views/release/workflow.py` and `apps/api/plane/app/urls/release.py`
- [X] T132 [US8] Add the audience projection to `apps/api/plane/utils/release/snapshot.py` (audience ids stored, matched at every targeted level) and make the webhook payload report `is_targeted` with a null `public_url` for whole-release targeting in `apps/api/plane/bgtasks/webhook_task.py`
- [X] T133 [US8] Implement `POST widget/identified/` and `POST widget/seen/` (`private, no-store`, never cached, token only in the body) in `apps/api/plane/space/views/changelog_widget.py` with routes in `apps/api/plane/space/urls/changelog.py`
- [X] T134 [US8] Add `["identify", token]` handling to `apps/space/public/changelog/widget.js` (token forwarded by `postMessage`, never in a URL) and identified loading, unread count and "seen" to `apps/space/app/[workspaceSlug]/changelog/widget/page.tsx` and `packages/services/src/changelog/sites-changelog.service.ts`
- [X] T135 [P] [US8] Build the audiences settings section in `apps/web/components/settings/changelog/audiences.tsx` and add its methods to `apps/web/services/changelog-settings.service.ts` and `apps/web/store/release/changelog-settings.store.ts`
- [X] T136 [P] [US8] Build the audience picker for release, section and item, the "needs approval again" notice and the update-review controls in `apps/web/components/releases/editor/audience-select.tsx`, `apps/web/components/releases/editor/section-block.tsx`, `apps/web/components/releases/editor/item-row.tsx` and `apps/web/components/releases/review/review-bar.tsx`
- [X] T137 [US8] Add the audience strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Targeted content reaches only verified members of its audiences; acceptance scenario 3.7 is now complete

---

## Phase 11: User Story 9 - Preview unpublished releases as readers will see them (Priority: P3)

**Goal**: Signed-in Members see their unpublished releases in place on the public page under a "Preview" ribbon, and can preview the widget inside Plane. Nobody else ever receives preview content.

**Independent Test**: With a draft release, load the changelog page as an editor, as a Guest and signed out; only the editor sees the draft, even immediately after the editor's visit (quickstart.md, Scenario 7).

### Tests for User Story 9

- [X] T138 [P] [US9] Contract tests for `releases/{id}/preview/` and `changelog-preview/`: Member sees draft/in-review/approved/scheduled releases, archived excluded, Guest and other-workspace user get `404`, `private, no-store`, output equals what the snapshot builder and sanitiser would publish in `apps/api/plane/tests/contract/app/test_release_preview_app.py`
- [X] T139 [P] [US9] Extend `apps/api/plane/tests/contract/space/test_changelog_cache_isolation.py`: a public request right after a member's preview contains published content only, and widget endpoints ignore a Plane session

### Implementation for User Story 9

- [X] T140 [US9] Implement `releases/{release_id}/preview/` (`as=anonymous` or `audience_ids`) and `changelog-preview/` list and detail in `apps/api/plane/app/views/release/preview.py`, routed in `apps/api/plane/app/urls/release.py`
- [X] T141 [US9] Load the public JSON first and then, only when a Plane session exists, fetch the preview from the app API and merge it client-side under a ribbon in `apps/space/store/changelog.store.ts`, `apps/space/app/[workspaceSlug]/changelog/page.tsx`, `apps/space/app/[workspaceSlug]/changelog/[releaseSlug]/page.tsx` and `apps/space/components/changelog/preview-ribbon.tsx`
- [X] T142 [P] [US9] Build the in-app page and widget preview with `@plane/blocks/changelog` in `apps/web/components/releases/widget-preview/root.tsx`, with the preview method in `apps/web/services/release.service.ts`
- [X] T143 [US9] Add the preview strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Editors see exactly what readers will see; no preview byte is ever cacheable or shared

---

## Phase 12: User Story 10 - Get release updates by email (Priority: P3)

**Goal**: Readers subscribe with confirmation, get one email per published release with public notes only, and unsubscribe in one step.

**Independent Test**: Subscribe, confirm, publish a release with one targeted section, check one email arrives with public notes only; unsubscribe and confirm no further email (quickstart.md, Scenario 8).

### Tests for User Story 10

- [X] T144 [P] [US10] Unit tests for subscribe/confirm/unsubscribe tokens and transitions (hash only stored, 48 h expiry, single use, re-subscribe confirms again, resend at most once per 24 h) in `apps/api/plane/tests/unit/utils/test_release_subscribers.py`
- [X] T145 [P] [US10] Task tests for confirmation and release emails: one per confirmed subscriber, none to pending or unsubscribed, none for whole-release targeting or on update/rename/archive, targeted content absent, `List-Unsubscribe` headers, claim-before-send idempotency in `apps/api/plane/tests/unit/bg_tasks/test_changelog_email_task.py`
- [X] T146 [P] [US10] Contract tests for `subscribe/` (identical `202` for new and existing addresses, throttles), `subscribe/confirm/`, `unsubscribe/` (idempotent, one-click form post), `email/open/`, and the admin-only subscribers list in `apps/api/plane/tests/contract/space/test_changelog_subscribe.py`

### Implementation for User Story 10

- [X] T147 [US10] Add `ChangelogSubscriber` and `ChangelogEmailDelivery` to `apps/api/plane/db/models/changelog.py` (`data-model.md` `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.confirm_sent_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribed_at`, `ChangelogSubscriber.unsubscribe_token_hash`; `ChangelogEmailDelivery.release`, `ChangelogEmailDelivery.subscriber`, `ChangelogEmailDelivery.status`, `ChangelogEmailDelivery.open_token_hash`, `ChangelogEmailDelivery.opened_at`, `ChangelogEmailDelivery.sent_at`), export them, generate the migration in `apps/api/plane/db/migrations/` (`-n changelog_subscribers`) and commit `apps/api/migrations_lockfile.txt`
- [X] T148 [P] [US10] Implement subscribe, confirm and unsubscribe logic and token handling in `apps/api/plane/utils/release/subscribers.py` (research §11)
- [X] T149 [P] [US10] Create the email templates `apps/api/templates/emails/changelog/confirm_subscription.html` and `apps/api/templates/emails/changelog/release_published.html`
- [X] T150 [US10] Implement the confirmation and release email tasks (rendered from the anonymous projection, conditional claim on `data-model.md` `ChangelogEmailDelivery.status`, one-click unsubscribe headers) in `apps/api/plane/bgtasks/changelog_email_task.py`
- [X] T151 [US10] Insert one delivery row per confirmed subscriber inside the publish transaction and enqueue sending on commit, skipping whole-release targeting, in `apps/api/plane/utils/release/workflow.py` and `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T152 [US10] Add `subscribe/`, `subscribe/confirm/`, `unsubscribe/` and `email/open/{token}.gif` to `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`, the subscribe throttles (per client address and per target address) to `apps/api/plane/throttles/changelog.py`, and `subscriptions_available` (SMTP configured) to the public and admin settings payloads
- [X] T153 [P] [US10] Add the admin-only `changelog/subscribers/` endpoint to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/release.py`, and the subscribers list to `apps/web/components/settings/changelog/subscribers.tsx` and `apps/web/services/changelog-settings.service.ts`
- [X] T154 [US10] Build the subscribe form, the confirmation page (needs a click) and the unsubscribe page (posts on load) in `apps/space/components/changelog/subscribe-form.tsx`, `apps/space/app/[workspaceSlug]/changelog/subscribe/confirm/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/unsubscribe/page.tsx`, registered in `apps/space/app/routes.ts`, with methods in `packages/services/src/changelog/sites-changelog.service.ts`
- [X] T155 [US10] Add the email and subscription strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Subscriber email works end to end and cannot be used to mail third parties

---

## Phase 13: User Story 11 - React and send feedback from the widget (Priority: P3)

**Goal**: Any reader reacts to an entry with one emoji; identified readers send feedback that becomes an Intake item in the feedback project.

**Independent Test**: React as an anonymous and as an identified reader, send feedback as an identified reader, and confirm the counts and the Intake item (quickstart.md, Scenario 9).

### Tests for User Story 11

- [X] T156 [P] [US11] Unit tests for feedback creation (title format, name and email from the token only, body escaped, 2,000-character limit, release link, feedback project validated again on arrival) in `apps/api/plane/tests/unit/utils/test_release_feedback.py`
- [X] T157 [P] [US11] Extend `apps/api/plane/tests/contract/space/test_changelog_widget.py` with `widget/reactions/` and `widget/feedback/`: latest reaction replaces the earlier one, emoji allow-list, entry must be visible to the reader, anonymous and identified limits, feedback refused without a valid token or feedback project, body `name`/`email` ignored, no Intake identifier returned

### Implementation for User Story 11

- [X] T158 [US11] Add `ChangelogReaction` to `apps/api/plane/db/models/changelog.py` (`data-model.md` `ChangelogReaction.workspace`, `ChangelogReaction.release`, `ChangelogReaction.entry_id`, `ChangelogReaction.reader_key`, `ChangelogReaction.is_identified`, `ChangelogReaction.emoji`), export it, generate the migration in `apps/api/plane/db/migrations/` (`-n changelog_reactions`) and commit `apps/api/migrations_lockfile.txt`
- [X] T159 [P] [US11] Implement Intake item creation from feedback in `apps/api/plane/utils/release/feedback.py` (research §12; `data-model.md` `ChangelogSettings.feedback_project`)
- [X] T160 [US11] Implement `POST widget/reactions/` and `POST widget/feedback/` in `apps/api/plane/space/views/changelog_widget.py` with routes in `apps/api/plane/space/urls/changelog.py` and the reaction and feedback throttles in `apps/api/plane/throttles/changelog.py`
- [X] T161 [US11] Add per-entry reaction counts to the public release, page and widget payloads, and `my_reactions` and `feedback_available` to the identified payload, in `apps/api/plane/space/serializer/changelog.py` and `apps/api/plane/space/views/changelog_widget.py`
- [X] T162 [P] [US11] Make the reactions component interactive and add the feedback form in `packages/blocks/src/changelog/reactions.tsx` and `packages/blocks/src/changelog/feedback-form.tsx`, covered in `packages/blocks/src/__tests__/changelog.test.tsx`
- [X] T163 [US11] Wire reactions (anonymous id from the loader) and feedback (identified readers with a feedback project only) into `apps/space/app/[workspaceSlug]/changelog/widget/page.tsx` and `packages/services/src/changelog/sites-changelog.service.ts`
- [X] T164 [US11] Add the reaction and feedback strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Readers can respond; Plane keeps only a reader key for reactions and name/email only on feedback sent

---

## Phase 14: User Story 12 - Use images in release notes (Priority: P3)

**Goal**: Editors add images by upload, paste or link; at publication Plane hosts a verified copy of each one, never fetches from non-allowed private addresses, and never hot-links.

**Independent Test**: Publish a release with an uploaded image, a redirecting public link, a non-image link and an internal address, then inspect the published page and the publish log (quickstart.md, Scenario 10).

### Tests for User Story 12

- [X] T165 [P] [US12] Unit tests for reference resolution (asset ownership rules, `data:` and other schemes refused), guarded fetch (private/loopback/metadata refused at the first hop and at every redirect with no request sent, five-redirect limit, credentials in URL, ports, size cap, deadline), signature-based type detection ignoring the declared type, the internal hosts list with the hard-block predicate, and reason codes in `apps/api/plane/tests/unit/utils/test_release_images.py`
- [X] T166 [P] [US12] Task tests for staging and the publish-time budget (missing images recorded as timed out, publish proceeds, failed images omitted from the snapshot, log holds no response content) in `apps/api/plane/tests/unit/bg_tasks/test_release_image_task.py`
- [X] T167 [P] [US12] Contract tests for the public image endpoint (refused before publication and after archive, not in current snapshot, signed address required for targeted-only images, pinned type and `inline`), the release asset endpoints, the publish log, and the instance internal-hosts validation in `apps/api/plane/tests/contract/space/test_changelog_images.py`

### Implementation for User Story 12

- [X] T168 [US12] Add `ReleaseImage` to `apps/api/plane/db/models/release.py` (`data-model.md` `ReleaseImage.release`, `ReleaseImage.source_kind`, `ReleaseImage.source_ref`, `ReleaseImage.source_digest`, `ReleaseImage.status`, `ReleaseImage.failure_reason`, `ReleaseImage.asset`, `ReleaseImage.content_type`, `ReleaseImage.size`, `ReleaseImage.in_snapshot`, `ReleaseImage.targeted_only`, `ReleaseImage.attempted_at`) and the `ISSUE_RELEASE_NOTE`, `RELEASE_NOTE_IMAGE` and `RELEASE_PUBLISHED_IMAGE` entity types (FileAsset table in `data-model.md`) to `apps/api/plane/db/models/asset.py`; export, generate the migration in `apps/api/plane/db/migrations/` (`-n release_images`) and commit `apps/api/migrations_lockfile.txt`
- [X] T169 [P] [US12] Add the optional hard-block predicate (applied even to trusted hosts and allowed ranges) to `apps/api/plane/utils/ip_address.py` and pass it through `apps/api/plane/utils/url_security.py`; existing callers unchanged (research §10)
- [X] T170 [P] [US12] Add `RELEASE_IMAGE_INTERNAL_HOSTS` (Instance configuration table in `data-model.md`) to `apps/api/plane/utils/instance_config_variables/core.py` and `internal_image_hosts` (validated at save, self-managed only) to the instance-admin endpoint in `apps/api/plane/license/api/views/release.py`
- [X] T171 [US12] Implement reference resolution, the guarded fetch, content sniffing (PNG, JPEG, GIF, WebP), verified storage as `RELEASE_PUBLISHED_IMAGE` and the publish-log rows in `apps/api/plane/utils/release/images.py` (research §10; `data-model.md` `ReleaseImage.status`, `ReleaseImage.failure_reason`, `ReleaseImage.content_type`)
- [X] T172 [US12] Implement staging on approve/schedule/content change in `apps/api/plane/bgtasks/release_image_task.py`, trigger it from `apps/api/plane/utils/release/workflow.py`, and finish missing images within the budget before the publish transaction in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T173 [US12] Rewrite image references to Plane-hosted ids and omit failed ones during snapshot build in `apps/api/plane/utils/release/snapshot.py` and `apps/api/plane/utils/release/sanitizer.py` (`data-model.md` `ReleaseImage.in_snapshot`, `ReleaseImage.targeted_only`)
- [X] T174 [US12] Implement release-editor uploads and the release-scoped asset redirect in `apps/api/plane/app/views/release/asset.py`, the `publish-log/` endpoint in `apps/api/plane/app/views/release/activity.py`, `counts.failed_images` in `apps/api/plane/app/serializers/release.py`, routes in `apps/api/plane/app/urls/release.py`, and accept `ISSUE_RELEASE_NOTE` in the existing project asset endpoint in `apps/api/plane/app/views/asset/v2.py`
- [X] T175 [US12] Implement `GET images/{image_id}/` (published + in current snapshot, HMAC-signed `exp`/`sig` for targeted-only images, 60-second presigned redirect) in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`, and add signed image addresses to the identified payload in `apps/api/plane/space/views/changelog_widget.py`
- [X] T176 [P] [US12] Enable image upload, paste and link in the Release note field and release-editor note/intro editors in `apps/web/components/issues/release-note/release-note-field.tsx` and `apps/web/components/releases/editor/note-editor.tsx`, with upload methods in `apps/web/services/release.service.ts`
- [X] T177 [P] [US12] Build the publish log (image link, result, reason; failed-image count on the release) in `apps/web/components/releases/publish-log/root.tsx`
- [X] T178 [P] [US12] Add the internal image hosts editor to `apps/admin/app/(all)/(dashboard)/releases/page.tsx` and the read-only list to `apps/web/components/settings/changelog/general.tsx` (returned by `changelog/settings/` in `apps/api/plane/app/views/workspace/changelog.py`)
- [X] T179 [US12] Add the image and publish-log strings to `packages/i18n/src/locales/en/release.json` and every other locale's `release.json` with the `translate` skill

**Checkpoint**: Published notes carry only Plane-hosted, verified images; quickstart Scenario 10 passes row by row

---

## Phase 15: User Story 13 - Create releases from a delivery pipeline (Priority: P3)

**Goal**: A Plane API token can create a release, read it, update name/version/target date and add or remove items, with exactly the token user's rights.

**Independent Test**: With a personal API token, create a release and add items; confirm the same access rules apply as for that person in the app (quickstart.md, Scenario 11).

### Tests for User Story 13

- [X] T180 [P] [US13] Contract tests for every `/api/v1/` release endpoint, read-only fields ignored, `added_via = "api"`, the 500 limit, missing `acknowledge_visibility`, `409` after publication and feature-off `404` in `apps/api/plane/tests/contract/api/test_releases.py`
- [X] T181 [P] [US13] Parity tests running the same fixtures through `/api/` and `/api/v1/` for Admin, Member (owner, editor, neither), Guest and non-member, modelled on `test_api_permission_parity.py`, in `apps/api/plane/tests/contract/api/test_release_permission_parity.py`

### Implementation for User Story 13

- [X] T182 [P] [US13] Create the v1 serializers (representation in contracts/external-api.md) in `apps/api/plane/api/serializers/release.py`, exported from `apps/api/plane/api/serializers/__init__.py`
- [X] T183 [US13] Implement the v1 views by calling the same `plane/utils/release/` functions as the app API in `apps/api/plane/api/views/release.py`, exported from `apps/api/plane/api/views/__init__.py`
- [X] T184 [US13] Create `apps/api/plane/api/urls/release.py` and register it in `apps/api/plane/api/urls/__init__.py`

**Checkpoint**: All user stories are independently functional

---

## Phase 16: Polish & Cross-Cutting Concerns

**Purpose**: Product measures (FR-070), hardening against the confidentiality criteria, and repository gates

- [X] T185 Add `ChangelogMetricDaily` to `apps/api/plane/db/models/changelog.py` (`data-model.md` `ChangelogMetricDaily.workspace`, `ChangelogMetricDaily.release`, `ChangelogMetricDaily.metric`, `ChangelogMetricDaily.day`, `ChangelogMetricDaily.count`), export it, generate the migration in `apps/api/plane/db/migrations/` (`-n changelog_metrics`) and commit `apps/api/migrations_lockfile.txt`
- [X] T186 Implement Redis counters in `apps/api/plane/utils/release/metrics.py`, the five-minute flush in `apps/api/plane/bgtasks/changelog_metric_task.py` with its beat entry in `apps/api/plane/celery.py`, and unit tests in `apps/api/plane/tests/unit/utils/test_release_metrics.py` (research §14)
- [X] T187 Increment the reach counters (page view, release view, feed fetch, widget load/open, email open, reaction, feedback, cache hit vs. miss) in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/views/changelog_widget.py` without a database write on the read path
- [X] T188 [P] Hardening pass for SC-003 and SC-005: review every view in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/views/changelog_widget.py` for a single refusal helper, no authentication classes, no query outside snapshots, and add any missing cases to `apps/api/plane/tests/contract/space/test_changelog_embargo.py` and `apps/api/plane/tests/contract/space/test_changelog_cache_isolation.py`
- [X] T189 [P] Hardening pass for SC-008: re-run quickstart.md Scenario 10 against `apps/api/plane/utils/release/images.py` and add any uncovered address class or content type to `apps/api/plane/tests/unit/utils/test_release_images.py`
- [X] T190 [P] Permission sweep for FR-064: assert every route in `apps/api/plane/app/urls/release.py`, `apps/api/plane/api/urls/release.py` and `apps/api/plane/space/urls/changelog.py` appears in a role test, adding missing cases to `apps/api/plane/tests/contract/api/test_release_permission_parity.py`
- [X] T191 [P] Check paste performance for SC-001 (500 identifiers, one request, constant query count) with an assertion in `apps/api/plane/tests/unit/utils/test_release_items_paste.py`
- [X] T192 Run the repository gates from the repo root and fix what they report: `pnpm check`, `pnpm --filter=@plane/services test`, `pnpm --filter=@plane/blocks test`, `pnpm --filter=@plane/i18n sync:check`, `cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run`, the copyright-header check in `COPYRIGHT_CHECK.md`, and the backend suite with `docker-compose-test.yml`
- [X] T193 Run every scenario and the success-criteria spot checks in `specs/001-releases-changelog/quickstart.md` and record deviations as follow-up tasks in `specs/001-releases-changelog/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks every story
- **User stories (Phases 3–15)**: all depend on Foundational; story-to-story dependencies are below
- **Polish (Phase 16)**: depends on the stories being shipped

### User Story Dependencies

```text
Foundation
 └─ US1 assemble (P1)
     ├─ US2 notes (P1)
     │   └─ US3 review & publish (P1)
     │       ├─ US4 public page & feed (P1)
     │       │   ├─ US7 widget (P2) ──┬─ US8 audiences (P2) ── needs US6 credentials
     │       │   │                    └─ US11 reactions & feedback (P3) ── feedback needs US8 tokens and US6 feedback project
     │       │   ├─ US9 preview (P3)
     │       │   ├─ US10 email (P3)
     │       │   └─ US12 images (P3)
     │       ├─ US5 hotfix (P2)
     │       └─ US6 settings (P2) ── public branding needs US4
     └─ US13 pipeline API (P3)
```

- **US1**: Foundation only.
- **US2**: needs US1 (items in a release). The work-item Release note field itself needs only the Foundation.
- **US3**: needs US1 and US2 (notes to pin and snapshot). Brings its own minimal settings endpoint so it does not wait for US6.
- **US4**: needs US3 (published snapshots).
- **US5**: needs US3 (workflow).
- **US6**: needs US3 (settings endpoint to extend) and US4 for the public branding task only.
- **US7**: needs US4 (public API, cache, renderer) and US6 (widget key).
- **US8**: needs US7 (widget endpoints) and US6 (identity secret, settings page).
- **US9**: needs US4 (public page to merge into); independent of US5–US8.
- **US10**: needs US4; independent of the widget stories.
- **US11**: needs US7; feedback additionally needs US8 (verified identity) and US6 (feedback project).
- **US12**: needs US3 and US4; the signed-address task for targeted images needs US8.
- **US13**: needs US1 only (US2 already adds `release_note_html` to the v1 work-item serializer).

Each story remains testable on its own once its prerequisites are in place, using its Independent Test.

### Within Each User Story

- Tests first; they must fail before implementation
- Models and migration → `utils/release` rules → serializers → views → URLs → services/stores → components → i18n
- Migration tasks are never run in parallel with each other (shared `migrations_lockfile.txt`)
- Tasks that touch `apps/api/plane/utils/release/workflow.py`, `apps/api/plane/app/urls/release.py`, `apps/api/plane/space/urls/changelog.py` or the `release.json` locale files are sequential across stories

### Parallel Opportunities

- Setup: everything after the first task
- Foundation: the three test tasks; then `version.py`, `feature.py`, `activity.py`, factories and the instance payload once the migration exists
- Within a story: all test tasks; backend rule modules marked [P]; front-end components marked [P] once the service and store exist
- Across stories, after US4: US5, US6, US9, US10, US12 and US13 can be staffed in parallel if their owners coordinate migrations and the shared files listed above; US7 → US8 → US11 form one chain

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "Unit tests for paste parsing and resolution in apps/api/plane/tests/unit/utils/test_release_items_paste.py"
Task: "Contract tests for release CRUD and roles in apps/api/plane/tests/contract/app/test_release_crud_app.py"
Task: "Contract tests for people in apps/api/plane/tests/contract/app/test_release_people_app.py"
Task: "Contract tests for items in apps/api/plane/tests/contract/app/test_release_items_app.py"

# Rule modules, together:
Task: "viewable_issues, paste resolution and row payload in apps/api/plane/utils/release/items.py"
Task: "Section map lookup and initial placement in apps/api/plane/utils/release/sections.py"

# Front-end components, together, once the service and store exist:
Task: "Releases list page, filters, version badge and create modal"
Task: "Work-item picker and paste dialog"
Task: "People panel and activity list"
```

## Parallel Example: User Story 3

```bash
# Independent rule modules:
Task: "Customer-safe sanitiser in apps/api/plane/utils/release/sanitizer.py"
Task: "Schedule resolution in apps/api/plane/utils/release/schedule.py"
Task: "release event payload in apps/api/plane/bgtasks/webhook_task.py"
```

## Parallel Example: User Story 4

```bash
Task: "Anonymous-payload cache in apps/api/plane/utils/release/cache.py"
Task: "Atom document in apps/api/plane/utils/release/feed.py"
Task: "Public service in packages/services/src/changelog/sites-changelog.service.ts"
Task: "Read-only renderer in packages/blocks/src/changelog/"
```

---

## Implementation Strategy

### MVP First

User Story 1 alone gives an internal release object and is the first shippable increment behind the switch:

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: User Story 1
4. **Stop and validate** with quickstart.md Scenario 1

The first increment with customer-facing value is the whole P1 set (US1 → US2 → US3 → US4); plan it as the beta target.

### Incremental Delivery

1. Setup + Foundation
2. US1 → US2 → US3 → US4, validating each with its quickstart scenario — **public changelog live**
3. US5 and US6 — hotfix flow and full settings
4. US7 → US8 — widget and audiences
5. US9, US10, US11, US12, US13 in any order that respects the dependency list
6. Polish: measures, hardening, gates, full quickstart run

### Parallel Team Strategy

1. Whole team: Setup + Foundation, then US1
2. Backend pair continues US2 → US3 while a front-end developer builds the US1/US2 interface
3. After US4: one developer each on US5+US6, US7→US8→US11, US10, US12, with US9 and US13 picked up as capacity allows; one person owns migration ordering

---

## Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made here and can be revised before implementation.

- **Tests are included.** The spec does not ask for TDD, but `AGENTS.md` requires unit tests and plan.md names the suites, so every story has test tasks placed first.
- **Phase order follows spec.md priorities, not plan.md's delivery order.** plan.md builds US5 and US6 before US4 and US12 before the widget; the task rules require priority order. To keep that workable, US3 carries a minimal settings endpoint (`is_enabled`, `require_approval`, `patch_skips_approval`) so the P1 stories do not wait for US6. Until the US6 settings page exists these three values are set through the API.
- **Migrations are split per story** (`releases_core`, `issue_release_note`, `release_snapshot_webhook`, `changelog_reader_state`, `changelog_subscribers`, `changelog_reactions`, `release_images`, `changelog_metrics`), as plan.md allows ("0126_… and follow-ups per story"), so each story ships only the tables it uses.
- **All image handling is in US12.** plan.md says that before US12 publishing "keeps only images already uploaded to Plane", but it also places uploads, storage copies and the public image endpoint in US12. Until US12 the sanitiser drops every image from the snapshot and the note editors have images switched off, which is the FR-062 failure behaviour and never hot-links. "Images" in acceptance scenario 4.1 is therefore met when US12 lands.
- **Audience management is in US8**, not US6, although US6's description mentions audiences: nothing can use an audience before the widget and identity tokens exist. The audience tables are created in the Foundation because `Release`, `ReleaseSection` and `ReleaseItem` relate to them. The targeting half of acceptance scenario 3.7 is also completed in US8.
- **Subscribers list is in US10 and internal image hosts in US12**, for the same reason; the US6 settings page gains those sections when the stories land.
- **Initial section placement is in US1** (an item cannot be stored without a section); arranging sections is US2.
- **Archive is implemented with the workflow in US3**; its effect on public surfaces is covered in US4.
- **Files not named in plan.md** were given concrete names under the directories plan.md does name (for example `apps/web/components/releases/review/review-bar.tsx`, `apps/api/plane/license/api/views/release.py`, `apps/api/plane/tests/unit/utils/test_release_roles.py`).
- **FR-070 measures** are a Polish task set, matching step 10 of plan.md's delivery order; `ReleaseSnapshot.stats` is filled from US3 onward so no publication lacks its facts.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template; as in plan.md, the rules in `AGENTS.md` were applied instead.

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group; migrations always with the lockfile
- Stop at any checkpoint to validate the story with its quickstart scenario
- PRs target `preview`

## Implementation record

All 193 tasks are complete. Decisions made during implementation (nobody was available to answer questions) and follow-ups found by T192/T193:

**Decisions**

- **Rules that tasks placed in views live in `plane/utils/release/`** so the app API, the token API and the tasks share them: `changelog_settings.py` (settings, approvers, audiences), `listing.py` (list filters and ordering), `reactions.py`. The image-budget step of T172 and the publisher re-check of T096 are in `workflow.publish_scheduled`, which `release_publish_task.py` calls.
- **Removed audiences keep their rows on targeted content** and match no reader, so content targeted only to a removed audience stays hidden (spec edge case); an editor changing the targeting drops them, which counts as widening.
- **A release with nothing public in it** (everything targeted below release level) is treated like one targeted as a whole: no public page, no feed entry, `public_url` null.
- **Widget CORS**: the widget routes accept any origin (`plane/space/apps.py`, through the `corsheaders` request signal) because the sandboxed frame has an opaque origin; the routes are identity-blind. contracts/public-api.md says the CORS configuration is unchanged; that could not hold. `apps/proxy/Caddyfile.ce` and `apps/space/nginx/nginx.conf` send `Access-Control-Allow-Origin: *` for the Space static assets for the same reason.
- **Preview images** are served to viewers from `releases/{id}/preview-images/{image_id}/` (not in the contract); images that have no verified copy yet (drafts) are omitted from previews.
- **Release-only assets** (`RELEASE_NOTE_IMAGE`, `RELEASE_PUBLISHED_IMAGE`) are refused by the generic asset routes; `CHANGELOG_LOGO` is admin-only.
- **Web UI**: the "Releases" sidebar item is static rather than pinnable; reordering uses move controls rather than drag and drop (T051); the admin sidebar entry is in `apps/admin/hooks/use-sidebar-menu/` because `sidebar-menu.tsx` only renders that list (T111).
- **Reactions**: sending `emoji: null` removes the reader's reaction (not in the contract; the client does not use it yet).
- **Space framing**: only the changelog routes got explicit framing headers; existing Space routes were left as they were so current board embeds keep working.

**Gates (T192)**

- `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, `pnpm --filter=@plane/services test` (42) and `pnpm --filter=@plane/blocks test` (411) pass; web, space and admin build. One blocks run failed a single test while the machine was under load and passed on three re-runs.
- `uv run ruff check .` and `makemigrations --check --dry-run` pass. The backend suite passes (4,831 tests); it was run with pytest against local Postgres, Valkey and RabbitMQ containers, not through `docker-compose-test.yml`.
- Copyright headers were checked with a script equivalent to the `addlicense` commands (the tool is not installed here).

**Follow-ups (T193)**

- [ ] F001 Run the quickstart.md scenarios by hand in a browser against a running stack. They were exercised only through the contract tests and one scripted API flow; the web, Space and widget UI was type-checked, linted and built but never driven against the backend.
- [ ] F002 Native review of the 21 machine-translated `release.json` locale files (lowest confidence: `ka-ge`, `ua`, `vi-VN`).
- [ ] F003 `packages/constants/src/release.ts` `RELEASE_OTHER_SECTION_TITLE` is the English "Other" and is interpolated into translated settings sentences.
- [ ] F004 `workflow.publish` commits pins and confirmed drafts before the image step; if the final guarded transaction then refuses, a draft keeps its pins.
- [ ] F005 Late image copies that finish after the publish budget leave an unreferenced object in storage; the metrics flush can double-count a batch if the worker dies between the write and the delete.
- [ ] F006 An unresolvable image host is logged as `not_allowed` rather than `not_found_or_refused`; the `<updated>` of an empty feed changes on every rebuild.
- [ ] F007 Version prefix `V` (upper case) is not parsed as a version; decide whether FR-002 means both cases.

