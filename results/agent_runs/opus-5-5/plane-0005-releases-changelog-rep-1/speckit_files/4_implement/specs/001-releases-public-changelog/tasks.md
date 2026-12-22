---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and plan.md (Testing) and research.md R-28 plan pytest unit/contract suites and vitest suites. Test tasks come first in each story phase and must fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Story phases follow spec priority (P1 → P2 → P3). Among the P2 stories, US8 (settings) comes before US4 and US5 because plan.md "Delivery order" step 4 needs the changelog to be switchable on before the public surfaces can be checked by hand (automated tests can set `ChangelogSetting.is_enabled` directly, so US4/US5 stay independently testable).

**Conventions used in every task**:

- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`). Migrations are exempt.
- Field constraints come from `data-model.md`; tasks cite them as `data-model.md Entity.field` instead of restating them.
- HTTP shapes, status codes and error bodies come from the contract named in the task (`contracts/app-api.md`, `contracts/public-changelog-api.md`, `contracts/external-api-v1.md`, `contracts/ui-routes-and-widget.md`).
- Backend tests run in Docker: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest <path>` (see `quickstart.md` → Automated checks).
- UI strings go into `packages/i18n/src/locales/en/release.json` (or `workspace-settings.json`) as they are written; other locales are filled in Phase 11.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)

## Path Conventions

Monorepo web application (plan.md → Project Structure): Django API in `apps/api/plane/`, frontends in `apps/web/`, `apps/space/`, `apps/admin/`, shared code in `packages/*`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package scaffolding, test runners and config keys used by every later phase

- [X] T001 Add `vitest` (`catalog:`) as a devDependency and a `"test": "vitest run"` script to `packages/utils/package.json`, add `packages/utils/vitest.config.ts` mirroring `packages/services` (research R-26)
- [X] T002 [P] Create the backend domain package `apps/api/plane/utils/releases/__init__.py` with typed domain errors `ReleaseTransitionError`, `ReleasePermissionError(code)`, `ImageImportError(category)` in `apps/api/plane/utils/releases/errors.py` (plan.md Constitution Check, error-handling row)
- [X] T003 [P] Create test package folders with `__init__.py`: `apps/api/plane/tests/unit/utils/releases/`, `apps/api/plane/tests/contract/space/` (with a `conftest.py` that provides an anonymous `APIClient` and a session client), per research R-28
- [X] T004 [P] Add instance config keys `IS_RELEASES_ENABLED`, `CHANGELOG_ALLOW_INTERNAL_IMAGE_HOSTS`, `CHANGELOG_INTERNAL_IMAGE_CIDRS`, `CHANGELOG_IMAGE_MAX_BYTES`, `CHANGELOG_CDN_PURGE_URL` with env defaults from data-model.md "InstanceConfiguration keys" in `apps/api/plane/utils/instance_config_variables/core.py`, and add `RELEASES_WORKSPACE_DEFAULT_ENABLED` (default `"1"`) to `apps/api/plane/settings/common.py` and `apps/api/.env.example` (research R-03)
- [X] T005 [P] Create the empty i18n namespace `packages/i18n/src/locales/en/release.json` and register the `release` namespace wherever namespaces are listed in `packages/i18n/src/` (check how existing namespaces such as `workspace-settings` are loaded)
- [X] T006 [P] Create the empty folders/index files `packages/types/src/release/index.ts`, `packages/services/src/release/index.ts`, `packages/utils/src/release/index.ts` and `packages/constants/src/release.ts`, and export each from its package index (`packages/types/src/index.ts`, `packages/services/src/index.ts`, `packages/utils/src/index.ts`, `packages/constants/src/index.ts`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, feature toggles, permissions, state-machine core, version parsing, shared types/constants and route skeletons that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T007 Add `release_note_html` and `release_note_stripped` to `Issue` (set `release_note_stripped` in `save()` with `strip_tags`) per data-model.md `Issue.release_note_html`, `Issue.release_note_stripped` in `apps/api/plane/db/models/issue.py`
- [X] T008 [P] Add `release` BooleanField per data-model.md `Webhook.release` in `apps/api/plane/db/models/webhook.py`
- [X] T009 [P] Add `RELEASE_DESCRIPTION` and `CHANGELOG_IMAGE` to `FileAsset.EntityTypeContext` per data-model.md "FileAsset.EntityTypeContext" in `apps/api/plane/db/models/asset.py`
- [X] T010 Create `Release`, `ReleaseSlugAlias`, `ReleaseEditor`, `ReleaseSection`, `ReleaseItem`, `ReleaseAudienceTarget`, `ReleaseSnapshot`, `ReleasePublishLogEntry`, `ReleaseActivity`, `ReleaseEmailDelivery` in `apps/api/plane/db/models/release.py`, with fields, choices, indexes, partial unique constraints and DB check constraints exactly as in data-model.md: `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.slug`, `Release.status`, `Release.revision_status`, `Release.owner`, `Release.target_date`, `Release.intro_html`, `Release.submitted_by`, `Release.approved_by`, `Release.approval_path`, `Release.publish_at`, `Release.publish_timezone`, `Release.schedule_token`, `Release.published_at`, `Release.current_snapshot`, `Release.archived_at` (plus the four invariants under "State transitions" as check constraints where expressible, and the derived `is_patch` property); `ReleaseSlugAlias.slug`; `ReleaseEditor.member`; `ReleaseSection.name`, `ReleaseSection.sort_order`, `ReleaseSection.is_fallback`; `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.sort_order`, `ReleaseItem.added_by`; `ReleaseAudienceTarget.section`, `ReleaseAudienceTarget.item`, `ReleaseAudienceTarget.audience`, `ReleaseAudienceTarget.audience_key`; `ReleaseSnapshot.version`, `ReleaseSnapshot.content`, `ReleaseSnapshot.published_by`, `ReleaseSnapshot.approval_path` (with `save()` refusing updates to an existing row); `ReleasePublishLogEntry.source_url`, `ReleasePublishLogEntry.outcome`, `ReleasePublishLogEntry.http_status`, `ReleasePublishLogEntry.size_bytes`, `ReleasePublishLogEntry.failure_category`, `ReleasePublishLogEntry.asset`; `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.comment`, `ReleaseActivity.metadata`; `ReleaseEmailDelivery.status` and its unique `(release, subscriber)`
- [X] T011 [P] Create `ChangelogSetting`, `ChangelogApprover`, `Audience`, `ChangelogSubscriber`, `ChangelogReaction`, `ChangelogReaderState` in `apps/api/plane/db/models/changelog.py` (class name per research R-02) with fields and constraints as in data-model.md: `ChangelogSetting.workspace`, `ChangelogSetting.is_releases_enabled`, `ChangelogSetting.is_enabled`, `ChangelogSetting.title`, `ChangelogSetting.logo_asset`, `ChangelogSetting.accent_color`, `ChangelogSetting.back_link_url`, `ChangelogSetting.widget_key`, `ChangelogSetting.identify_secret_encrypted`, `ChangelogSetting.require_approval`, `ChangelogSetting.patch_skips_approval`, `ChangelogSetting.section_map` (default list from research R-20), `ChangelogSetting.feedback_project`, `ChangelogSetting.internal_image_hosts`, `ChangelogSetting.cache_generation`; `ChangelogApprover.member`; `Audience.key`, `Audience.name`; `ChangelogSubscriber.email`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribe_token_hash`, `ChangelogSubscriber.unsubscribed_at`; `ChangelogReaction.entry_key`, `ChangelogReaction.reader_sub`, `ChangelogReaction.emoji` (partial unique where `reader_sub IS NOT NULL`); `ChangelogReaderState.reader_sub`, `ChangelogReaderState.last_seen_at`. Add a `ChangelogSetting.objects.for_workspace(workspace)` lazy `get_or_create` helper
- [X] T012 Export all new models from `apps/api/plane/db/models/__init__.py` (depends on T010, T011)
- [X] T013 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n releases_changelog`, producing `apps/api/plane/db/migrations/0126_releases_changelog.py` and the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit the lockfile; depends on T007–T012)
- [X] T014 [P] Add factory-boy factories `ReleaseFactory`, `ReleaseItemFactory`, `ReleaseSectionFactory`, `AudienceFactory`, `ChangelogSettingFactory`, `ChangelogSubscriberFactory` in `apps/api/plane/tests/factories.py` (depends on T012)

### Domain core (shared by app, Space and v1)

- [X] T015 [P] Write unit tests for version parsing using the fixture table in quickstart.md (`3.8.0`, `v3.8.0` parse; `3.8`, `2027.04`, `3.8.0-beta.1`, `3.8.O` don't), `is_patch`, and slug building/collision suffixes in `apps/api/plane/tests/unit/utils/releases/test_version.py`
- [X] T016 [P] Implement `parse_version`, `is_patch` and `build_unique_slug(workspace, name, version, exclude_id=None)` per research R-04/R-05 and data-model.md `Release.version`, `Release.version_major`, `Release.slug` in `apps/api/plane/utils/releases/version.py`
- [X] T017 [P] Implement `is_releases_enabled(workspace)` (instance `IS_RELEASES_ENABLED` AND data-model.md `ChangelogSetting.is_releases_enabled`) per research R-03 in `apps/api/plane/utils/releases/feature.py`
- [X] T018 [P] Write unit tests for the full FR-057 permission matrix (Guest, Member, Admin, owner, editor, listed approver, demoted approver; FR-027 self-approval) in `apps/api/plane/tests/unit/utils/releases/test_permissions.py`
- [X] T019 Implement `can_view_release`, `can_create_release`, `can_edit_content`, `can_submit`, `is_effective_approver` (live role check per research R-24 using data-model.md `ChangelogApprover.member`), `can_approve` (FR-027 exclusions on data-model.md `Release.owner`, `ReleaseEditor.member`, `Release.submitted_by`), `can_publish`, `can_archive`, `can_admin_changelog` in `apps/api/plane/utils/releases/permissions.py`
- [X] T020 Implement `record_activity(release, verb, actor, **fields)` (verbs per data-model.md `ReleaseActivity.verb`) and the transition core `transition(release, action, actor, **kw)` (atomic, `select_for_update`, transition table from research R-06, raises `ReleaseTransitionError` → `409 invalid_transition` / `ReleasePermissionError` → `403 <code>`) in `apps/api/plane/utils/releases/state.py`; only the `archive` action is wired here, the workflow actions are added in US3
- [X] T021 [P] Write unit tests for the transition core (archive from every status, refusal from `archived`, activity rows written) in `apps/api/plane/tests/unit/utils/releases/test_state.py`
- [X] T022 Create a DRF base mixin `ReleaseFeatureMixin` that returns the generic `404 {"error": "Not found"}` when `is_releases_enabled` is false or the caller is not an active Member/Admin, and maps domain errors to the contract status codes, in `apps/api/plane/app/views/release/base.py` (contracts/app-api.md "These rules apply to every endpoint")
- [X] T023 Create `apps/api/plane/app/urls/release.py` (empty `urlpatterns`) and include it in `apps/api/plane/app/urls/__init__.py`; create `apps/api/plane/space/urls/changelog.py` and include it in `apps/api/plane/space/urls/__init__.py`

### Shared frontend foundations

- [X] T024 [P] Define `TReleaseStatus`, `IRelease`, `IReleaseDetail`, `IReleaseItemRow`, `IReleaseSection`, `IReleaseActivity`, `IChangelogSettings`, `IAudience`, `IPublicRelease`, `IPreviewRelease`, `IWidgetEntry` from the contract shapes in `packages/types/src/release/release.ts`, `packages/types/src/release/changelog.ts` and re-export from `packages/types/src/release/index.ts`
- [X] T025 [P] Add release constants (statuses, `RELEASE_PASTE_LIMIT = 500`, `RELEASE_NOTE_MAX_CHARS = 2000`, `RELEASE_VERSION_MAX_CHARS = 40`, default section map, reaction emoji allowlist) in `packages/constants/src/release.ts`, matching data-model.md `Release.version`, `Issue.release_note_html`, `ChangelogSetting.section_map`, `ChangelogReaction.emoji`
- [X] T026 [P] Write vitest tests for the TS version parser using the same fixture table as T015 in `packages/utils/src/release/version.test.ts`
- [X] T027 [P] Implement `parseVersion` / `isPatchVersion` mirroring the Python regex (research R-04) in `packages/utils/src/release/version.ts`
- [X] T028 Expose `is_releases_enabled` (instance) in the `/api/instances/` payload in `apps/api/plane/license/api/views/instance.py` and add the field to the instance config type in `packages/types/src/instance/` so web and Space can hide the UI (research R-03)

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) 🎯 MVP

**Goal**: Members create releases, add items from several projects by picker or paste (≤ 500), see unresolved identifiers, invite editors, and browse a filtered/sorted releases list.

**Independent Test**: quickstart.md manual scenario 1: create `Web` / `3.8.0`, paste 46 lines (44 resolve, `SEC-1` and `NOPE-9` listed as not found), paste 501 lines (rejected, nothing added), add an item to two releases, invite an editor, check filters/sorting, and confirm a Guest gets 404.

### Tests for User Story 1 ⚠️

- [X] T029 [P] [US1] Unit tests for paste parsing (identifiers, browse links, issue links, lowercase, duplicates, blanks, other-workspace links, > 500 entries) and visible-item resolution (own project, `network = 2` project, restricted project → not found) in `apps/api/plane/tests/unit/utils/releases/test_paste.py`
- [X] T030 [P] [US1] Contract tests for release CRUD, list filters and FR-008 sort order, items add (picker + paste, `already_present`, `not_found`, 500 limit), item delete, item-search scoping, editors add/remove (Guest → 400), transfer ownership, and Guest/feature-off → 404 in `apps/api/plane/tests/contract/app/test_release_crud_app.py`
- [X] T031 [P] [US1] vitest tests for the TS paste parser (same cases as T029, parsing only) in `packages/utils/src/release/paste.test.ts`

### Implementation for User Story 1

- [X] T032 [P] [US1] Implement `parse_paste(text)` and `resolve_visible_items(user, workspace, entries)` (single query, visibility per research R-17, `400` above 500 entries) in `apps/api/plane/utils/releases/paste.py`
- [X] T033 [P] [US1] Implement `parsePaste` (client-side preview count) in `packages/utils/src/release/paste.ts`
- [X] T034 [P] [US1] Implement `place_item(release, issue, setting)` (section map by label name, case-insensitive, first match wins, create section if missing, fallback "Other") per research R-20 using data-model.md `ChangelogSetting.section_map`, `ReleaseSection.name`, `ReleaseSection.is_fallback` in `apps/api/plane/utils/releases/sections.py`
- [X] T035 [US1] Implement `ReleaseSerializer`, `ReleaseCreateSerializer` (validates data-model.md `Release.name`, `Release.version`; sets parsed parts and slug via `version.py`), `ReleaseItemRowSerializer` (exact field list from contracts/app-api.md `ReleaseItemRow`; `draft_html` left `null` until US2) and `ReleaseDetailSerializer` (sections, items, editors, `can` flags) in `apps/api/plane/app/serializers/release.py`, exported from `apps/api/plane/app/serializers/__init__.py`
- [X] T036 [US1] Implement `ReleaseViewSet` list (filters `status`, `project_id`, `owner_id`, `target_date__gte/lte`; sort per research R-04; cursor pagination), create (status `draft`, owner = caller, `record_activity(created)`), retrieve, partial update (name/version/target_date/intro_html, re-slug, `name_changed`/`version_changed` activity) and `archive` action in `apps/api/plane/app/views/release/base.py`
- [X] T037 [US1] Implement `ReleaseItemEndpoint` (POST `{issue_ids}` or `{paste}` → `{added, already_present, not_found}`, uses `place_item`, `item_added` activity with identifiers; DELETE with `item_removed` activity; PATCH `section_id`/`sort_order`) and `ReleaseItemSearchEndpoint` (FR-005, projects the caller can access) in `apps/api/plane/app/views/release/item.py`, enforcing data-model.md `ReleaseItem.issue` (same workspace, soft-deleted issues excluded) and the unique `(release, issue)` rule
- [X] T038 [US1] Implement `ReleaseEditorEndpoint` (add/remove; only active Members/Admins per data-model.md `ReleaseEditor.member`) and `ReleaseTransferOwnershipEndpoint` (data-model.md `Release.owner`; `owner_transferred`, `editor_added`, `editor_removed` activity) in `apps/api/plane/app/views/release/collaborators.py`
- [X] T039 [US1] Register the US1 routes (`releases/`, `releases/{id}/`, `archive/`, `items/`, `items/{item_id}/`, `item-search/`, `editors/`, `editors/{member_id}/`, `transfer-ownership/`) in `apps/api/plane/app/urls/release.py` and export the views from `apps/api/plane/app/views/__init__.py`
- [X] T040 [P] [US1] Implement `ReleaseService` methods `list`, `create`, `retrieve`, `update`, `archive`, `addItems`, `removeItem`, `updateItem`, `searchItems`, `addEditor`, `removeEditor`, `transferOwnership` in `packages/services/src/release/release.service.ts`, with vitest request-shape tests in `packages/services/src/release/release.service.test.ts`
- [X] T041 [US1] Implement the MobX `ReleaseStore` (list, filters, pagination, create, archive) in `apps/web/store/release/release.store.ts` and `ReleaseEditorStore` (detail, items, sections, editors) in `apps/web/store/release/release-editor.store.ts`; wire both into `apps/web/store/root.store.ts` and add a `useRelease` / `useReleaseEditor` hook in `apps/web/hooks/store/`
- [X] T042 [US1] Register `/:workspaceSlug/releases` and `/:workspaceSlug/releases/:releaseId` in `apps/web/app/routes/core.ts` and create `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/layout.tsx`, `page.tsx` and `[releaseId]/page.tsx` (pages render the components below; hidden/404 for Guests and when the feature is off)
- [X] T043 [P] [US1] Add a "Releases" entry to the workspace sidebar (hidden for Guests and when `is_releases_enabled` is false) in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx` and its constant in `packages/constants/src/workspace.ts`
- [X] T044 [P] [US1] Build the releases list with status/project/owner/target-date filters, version badge (`parseVersion`) and create-release modal in `apps/web/components/releases/list/releases-list.tsx`, `apps/web/components/releases/list/releases-filters.tsx`, `apps/web/components/releases/list/create-release-modal.tsx`, using `@makeplane/propel` and `@plane/blocks` only
- [X] T045 [US1] Build the editor shell (header with name/version/target date, item rows grouped by section, remove item, search picker) in `apps/web/components/releases/editor/release-editor.tsx`, `apps/web/components/releases/editor/item-row.tsx`, `apps/web/components/releases/editor/item-picker.tsx`
- [X] T046 [US1] Build the paste dialog (textarea, live count, 500-limit error, result summary listing `not_found` entries verbatim) in `apps/web/components/releases/editor/paste-modal.tsx`
- [X] T047 [P] [US1] Build the collaborators panel (invite/remove editor, transfer ownership; member picker limited to Members/Admins) in `apps/web/components/releases/editor/collaborators.tsx`
- [X] T048 [US1] Add all US1 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Write and polish release notes (Priority: P1)

**Goal**: Every work item has a Release note field; the editor shows notes or deterministic drafts, groups items into sections, and lets owners/editors edit notes cross-project, move/reorder items and sections, write intros, and add images.

**Independent Test**: quickstart.md manual scenario 2: labelled items land in New/Fixed/Other, empty notes show "Draft from work item", an editor removed from project `MOB` edits a `MOB` note and the work item shows the change and activity with that editor as actor; a > 2,000-character note is rejected.

### Tests for User Story 2 ⚠️

- [X] T049 [P] [US2] Unit tests for `build_draft` (title + first non-empty top-level paragraph, escaping, deterministic) and section placement (default map, unmapped label → Other, multi-label first-match) in `apps/api/plane/tests/unit/utils/releases/test_draft_sections.py`
- [X] T050 [P] [US2] Contract tests for `PATCH items/{item_id}/release-note/` (editor not in project succeeds, issue activity actor = editor, release `note_edited` activity, > 2,000 stripped chars → 400, Member who is neither owner nor editor → 403), for FR-015 (row exposes only the `ReleaseItemRow` fields), for the work-item PATCH accepting `release_note_html`, and for section CRUD/reorder (delete moves items to Other) in `apps/api/plane/tests/contract/app/test_release_notes_app.py`

### Implementation for User Story 2

- [X] T051 [P] [US2] Implement `build_draft(issue)` per research R-19 in `apps/api/plane/utils/releases/draft.py`
- [X] T052 [US2] Implement `track_release_note` and map the `release_note` field in `apps/api/plane/bgtasks/issue_activities_task.py` (real actor, FR-012/FR-014)
- [X] T053 [US2] Implement `update_release_note(issue, html, actor, release)` (`validate_html_content`, stripped-length check per data-model.md `Issue.release_note_html`, saves `Issue.release_note_stripped`, queues issue activity with the actor, writes `ReleaseActivity(note_edited)`) in `apps/api/plane/utils/releases/notes.py`
- [X] T054 [US2] Accept and return `release_note_html` (validated as in T053, data-model.md `Issue.release_note_html`) in the work-item serializers `apps/api/plane/app/serializers/issue.py` and `apps/api/plane/api/serializers/issue.py`
- [X] T055 [US2] Fill `release_note_html`, `draft_html`, `is_draft` in `ReleaseItemRowSerializer` using `build_draft`, and make sure no other issue field is serialized (FR-015) in `apps/api/plane/app/serializers/release.py`
- [X] T056 [US2] Implement `ReleaseItemReleaseNoteEndpoint` (`PATCH items/{item_id}/release-note/`, owner/editor only, uses `update_release_note`) in `apps/api/plane/app/views/release/item.py`
- [X] T057 [US2] Implement `ReleaseSectionEndpoint` (create/rename/intro/reorder/delete-moves-to-Other; data-model.md `ReleaseSection.name`, `ReleaseSection.sort_order`, `ReleaseSection.is_fallback`; `section_changed` activity) in `apps/api/plane/app/views/release/section.py` and register `sections/`, `sections/{section_id}/`, `items/{item_id}/release-note/` in `apps/api/plane/app/urls/release.py`
- [X] T058 [US2] Add the release-scoped draft-image upload and authenticated read (`entity_type=RELEASE_DESCRIPTION`, `entity_identifier=release_id`, gated on `can_view_release`) per research R-12 to `apps/api/plane/app/views/asset/v2.py` and `apps/api/plane/app/urls/asset.py`
- [X] T059 [P] [US2] Add `updateReleaseNote`, `createSection`, `updateSection`, `deleteSection` and `uploadReleaseAsset` to `packages/services/src/release/release.service.ts` (with request-shape tests in `packages/services/src/release/release.service.test.ts`), and `release_note_html` to the issue type in `packages/types/src/issues/`
- [X] T060 [US2] Build the work-item "Release note" block (`RichTextEditor` from `@plane/editor`, 0/2,000 counter, saves via issue PATCH) in `apps/web/components/issues/issue-detail/release-note/root.tsx` and render it below the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`
- [X] T061 [US2] Extend `ReleaseEditorStore` with note editing, section CRUD, item move/reorder (optimistic updates) in `apps/web/store/release/release-editor.store.ts`
- [X] T062 [US2] Show note or "Draft from work item" draft with inline note editing (counter, image upload/paste/link) in `apps/web/components/releases/editor/item-row.tsx` and `apps/web/components/releases/editor/release-note-editor.tsx`
- [X] T063 [US2] Build sections with intros, rename/add/delete and drag-and-drop of items and sections (`@atlaskit/pragmatic-drag-and-drop`) plus the release intro editor in `apps/web/components/releases/editor/section.tsx` and `apps/web/components/releases/editor/release-intro.tsx`
- [X] T064 [US2] Add all US2 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: User Stories 1 and 2 both work on their own

---

## Phase 5: User Story 3 - Review, approve and publish now or on schedule (Priority: P1)

**Goal**: Submit → approve / send back → publish now or schedule (IANA tz), patch exemption, FR-031 approval withdrawal, immutable snapshots with sanitized HTML and imported images, exactly-once scheduled publishing.

**Independent Test**: quickstart.md manual scenarios 3, 4 and 9: run `3.8.0` through submit → send back → resubmit → owner approve refused → approve → schedule 3 min ahead (invisible before, visible within 60 s after); publish `3.8.1` straight from draft; FR-031 withdrawal; image import outcomes in the publish log. Until US4 exists, "visible" is checked on `Release.status`/`current_snapshot` and the publish activity.

### Tests for User Story 3 ⚠️

- [X] T065 [P] [US3] Unit tests for every R-06 transition and guard (approval required/not required, patch exemption on/off, schedule in the past, unknown time zone, unschedule → approved/draft, revisions on published releases) in `apps/api/plane/tests/unit/utils/releases/test_state.py`
- [X] T066 [P] [US3] Unit tests for FR-031 detection (item add/remove, audience change, patch→non-patch; wording/intro/order edits keep approval; patch-exempt version change refused) in `apps/api/plane/tests/unit/utils/releases/test_approval.py`
- [X] T067 [P] [US3] Unit tests for `sanitize_public_html` (allowlist, scripts/handlers/iframes/forms/style removed, `javascript:` links dropped, rel added, editor nodes flattened, img src restricted) in `apps/api/plane/tests/unit/utils/releases/test_sanitize.py`
- [X] T068 [P] [US3] Unit tests for image import: magic-byte detection (PNG/JPEG/GIF/WebP accepted; SVG/HTML rejected regardless of declared type), every failure category, SSRF allowlist composition (instance off, Cloud, CIDR intersection, loopback/metadata/own services always removed) with mocked `pinned_fetch_following_redirects` in `apps/api/plane/tests/unit/utils/releases/test_image_import.py`
- [X] T069 [P] [US3] Unit tests for the publish task: two overlapping invocations → one snapshot and one `published` activity, stale `schedule_token` ETA task is a no-op, beat sweep publishes late releases and never early (freezegun) in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`
- [X] T070 [P] [US3] Contract tests for submit/approve/send-back (comment required)/publish/schedule/unschedule endpoints, `403 self_approval_forbidden`, `403 approval_required`, `409 invalid_transition`, and the activity `since_approval=true` view in `apps/api/plane/tests/contract/app/test_release_workflow_app.py`

### Implementation for User Story 3

- [X] T071 [US3] Add the actions `submit`, `send_back`, `approve`, `publish`, `schedule`, `unschedule`, `withdraw_approval` and revision handling to `transition()` per research R-06, setting/clearing data-model.md `Release.submitted_by`, `Release.approved_by`, `Release.approval_path`, `Release.publish_at`, `Release.publish_timezone` (validated with `zoneinfo.ZoneInfo`), `Release.schedule_token` (regenerated on every schedule/unschedule), `Release.revision_status` in `apps/api/plane/utils/releases/state.py`
- [X] T072 [US3] Implement `is_approval_affecting(change)` and `withdraw_if_needed(release, actor, reason)` (returns to `in_review` or sets data-model.md `Release.revision_status = in_review` on published releases, cancels schedule, writes `approval_withdrawn` with reason in data-model.md `ReleaseActivity.comment`) in `apps/api/plane/utils/releases/approval.py`, and call it from item add/remove (`apps/api/plane/app/views/release/item.py`) and version edits (`apps/api/plane/app/views/release/base.py`)
- [X] T073 [P] [US3] Implement `sanitize_public_html(html)` with `nh3` per research R-10 in `apps/api/plane/utils/releases/sanitize.py`
- [X] T074 [P] [US3] Implement `effective_audiences` and `is_visible(entry_levels, reader_audiences)` (every non-empty level must intersect, per research R-09) in `apps/api/plane/utils/releases/audience.py`, with unit tests in `apps/api/plane/tests/unit/utils/releases/test_audience.py`
- [X] T075 [US3] Implement `build_snapshot_content(release)` (sections → entries keyed by `ReleaseItem.id`, note or `build_draft`, sanitized HTML, effective audience lists) and `freeze_snapshot(release, actor)` writing data-model.md `ReleaseSnapshot.version`, `ReleaseSnapshot.content`, `ReleaseSnapshot.approval_path` and setting `Release.current_snapshot` in `apps/api/plane/utils/releases/snapshot.py`
- [X] T076 [US3] Implement `import_images(release, content, snapshot)` per research R-11 (Plane assets copied with `S3Storage.copy_object` after workspace check; external URLs via `pinned_fetch_following_redirects(max_redirects=5)` + `read_capped_body(max_bytes=CHANGELOG_IMAGE_MAX_BYTES, max_seconds=30)`; magic-byte type; `FileAsset(entity_type=CHANGELOG_IMAGE)`; src rewritten to `/api/public/changelog-assets/<id>/`; failed images removed) and publish-log writes per data-model.md `ReleasePublishLogEntry.source_url`, `ReleasePublishLogEntry.outcome`, `ReleasePublishLogEntry.failure_category`, `ReleasePublishLogEntry.asset` (no body stored) in `apps/api/plane/utils/releases/image_import.py`; build `allowed_ips` from data-model.md `ChangelogSetting.internal_image_hosts` ∩ `CHANGELOG_INTERNAL_IMAGE_CIDRS` only when allowed and not `IS_MULTI_TENANT`
- [X] T077 [US3] Implement the publish pipeline `publish_release(release_id, actor_id, expected_status, schedule_token=None)` (conditional status update, snapshot + image import inside the transaction, `published_at` set once per data-model.md `Release.published_at`, `published`/`snapshot_updated` activity, an `on_commit` side-effect hook list for later phases), the ETA task `publish_scheduled_release(release_id, schedule_token)` and the beat task `publish_due_releases` (`select_for_update(skip_locked=True)`) per research R-07 in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T078 [US3] Add the every-minute beat entry for `plane.bgtasks.release_publish_task.publish_due_releases` in `apps/api/plane/celery.py`
- [X] T079 [US3] Implement the workflow endpoints `submit/`, `approve/`, `send-back/`, `publish/`, `schedule/` (queues the ETA task on commit), `unschedule/` in `apps/api/plane/app/views/release/workflow.py`, and `ReleaseActivityEndpoint` (`cursor`, `since_approval=true`, publish-log entries merged) in `apps/api/plane/app/views/release/activity.py`; register the routes in `apps/api/plane/app/urls/release.py`
- [X] T080 [P] [US3] Add `submit`, `approve`, `sendBack`, `publish`, `schedule`, `unschedule`, `listActivity` to `packages/services/src/release/release.service.ts` (with request-shape tests in `packages/services/src/release/release.service.test.ts`)
- [X] T081 [US3] Extend `ReleaseEditorStore` with workflow actions, activity and publish log in `apps/web/store/release/release-editor.store.ts`
- [X] T082 [US3] Build the workflow bar (status pill, Submit/Approve/Send back/Publish/Schedule/Unschedule per `can` flags, send-back comment dialog) and schedule modal (date, time, IANA time-zone picker) in `apps/web/components/releases/editor/workflow-bar.tsx` and `apps/web/components/releases/editor/schedule-modal.tsx`
- [X] T083 [P] [US3] Build the activity tab (with "changes since approval" filter) and publish log (URL, outcome, status, size, failure category) in `apps/web/components/releases/editor/activity.tsx` and `apps/web/components/releases/editor/publish-log.tsx`
- [X] T084 [US3] Add all US3 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: All P1 stories work; releases can be published (public surfaces follow in US4)

---

## Phase 6: User Story 8 - Changelog settings and administration (Priority: P2)

**Goal**: Workspace admins manage enable/disable, branding, section map, approvers, approval flags, feedback project, audiences, widget key/identify secret and internal image hosts in Settings → Changelog.

**Independent Test**: quickstart.md manual scenario 10 (settings part): as an Admin, change each setting and see its effect; as a Member, every settings endpoint returns 403; a `javascript:` back link is rejected.

### Tests for User Story 8 ⚠️

- [X] T085 [P] [US8] Contract tests for `changelog/settings/` GET/PATCH (admin-only, Member → 403, back link validation, accent color validation, keys created on first enable), identify-secret read (audit row), key/secret regeneration, approvers (Guests refused), audiences CRUD (`409 audience_in_use` without `confirm=true`), internal image hosts (404 unless the instance allows it; out-of-range CIDR and loopback/link-local → 400), and the audience PUT on a release withdrawing approval in `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`

### Implementation for User Story 8

- [X] T086 [P] [US8] Implement `generate_widget_key()`, `generate_identify_secret()`, encrypt/decrypt helpers (`plane.license.utils.encryption`) and `ensure_keys(setting)` per research R-16 and data-model.md `ChangelogSetting.widget_key`, `ChangelogSetting.identify_secret_encrypted` in `apps/api/plane/utils/releases/secrets.py`
- [X] T087 [US8] Implement `ChangelogSettingSerializer` validating data-model.md `ChangelogSetting.title`, `ChangelogSetting.accent_color`, `ChangelogSetting.back_link_url`, `ChangelogSetting.section_map`, `ChangelogSetting.feedback_project` (same workspace), returning `widget_key`, `embed_snippet` (contracts/ui-routes-and-widget.md "Embed snippet"), `feedback_project_warning` and `internal_image_hosts_available`; plus `AudienceSerializer` (data-model.md `Audience.key`, `Audience.name`) in `apps/api/plane/app/serializers/release.py`
- [X] T088 [US8] Implement the settings endpoints (`changelog/settings/`, `identify-secret/` with an audit log row, `regenerate-widget-key/`, `regenerate-identify-secret/`, `approvers/` storing data-model.md `ChangelogApprover.member`, `internal-image-hosts/` validating data-model.md `ChangelogSetting.internal_image_hosts` against the instance CIDRs) in `apps/api/plane/app/views/release/settings.py`, all gated by `can_admin_changelog`
- [X] T089 [US8] Implement audience CRUD (`changelog/audiences/`; delete-in-use requires `?confirm=true` and keeps data-model.md `ReleaseAudienceTarget.audience_key`) and the per-release `PUT releases/{id}/audiences/` (writes `ReleaseAudienceTarget` rows, `audience_changed` activity, calls `withdraw_if_needed`) in `apps/api/plane/app/views/release/audience.py`; register all settings and audience routes in `apps/api/plane/app/urls/release.py`
- [X] T090 [P] [US8] Implement `ChangelogSettingsService` (settings, secret, regenerate, approvers, audiences, image hosts) and add `setAudiences` to `ReleaseService` in `packages/services/src/release/changelog-settings.service.ts` and `packages/services/src/release/release.service.ts`, with request-shape tests in `packages/services/src/release/changelog-settings.service.test.ts`
- [X] T091 [US8] Implement the MobX `ChangelogSettingsStore` in `apps/web/store/release/changelog-settings.store.ts` and wire it into `apps/web/store/root.store.ts`
- [X] T092 [US8] Register `/:workspaceSlug/settings/changelog` in `apps/web/app/routes/core.ts`, create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx` (Admin only) and add the nav entry in `packages/constants/src/settings/workspace.ts` with its label in `packages/i18n/src/locales/en/workspace-settings.json`
- [X] T093 [P] [US8] Build the branding and enable/disable panel (title, logo upload, accent color, back link) in `apps/web/components/settings/changelog/branding.tsx`
- [X] T094 [P] [US8] Build the approvals panel (require approval, patch exemption, approver picker) and section-map editor in `apps/web/components/settings/changelog/approvals.tsx` and `apps/web/components/settings/changelog/section-map.tsx`
- [X] T095 [P] [US8] Build the audiences panel (create/rename/delete with in-use confirmation) in `apps/web/components/settings/changelog/audiences.tsx`
- [X] T096 [P] [US8] Build the widget panel (embed snippet copy, regenerate key, reveal/regenerate identify secret, Node and Python token examples from contracts/public-changelog-api.md, feedback project picker with warning) in `apps/web/components/settings/changelog/widget-snippet.tsx` and `apps/web/components/settings/changelog/secrets.tsx`
- [X] T097 [P] [US8] Build the internal image hosts panel (shown only when `internal_image_hosts_available`) in `apps/web/components/settings/changelog/image-hosts.tsx`
- [X] T098 [US8] Build the audience picker for release, section and item targeting in `apps/web/components/releases/editor/audience-picker.tsx` and hook it into `release-editor.tsx`, `section.tsx` and `item-row.tsx` in `apps/web/components/releases/editor/`
- [X] T099 [US8] Add all US8 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: The changelog can be configured and switched on

---

## Phase 7: User Story 4 - Public changelog page and feed (Priority: P2)

**Goal**: Anonymous readers get the changelog page, release pages and RSS/Atom feed from snapshots only, with identical 404s for anything not public, shared caching (50 s) with generation invalidation, slug redirects, and a streamed public image endpoint.

**Independent Test**: quickstart.md manual scenario 5 plus the embargo part of scenario 3: in a private window, the page shows sections/images/reaction count and no targeted content; feed has ≤ 50 items and public cache headers; a version fix shows within 60 s and the old slug redirects; archive → gone everywhere and 404.

### Tests for User Story 4 ⚠️

- [X] T100 [P] [US4] Contract tests for the page, release page and feed: embargo with freezegun at 08:59 / 09:01 Europe/Oslo, byte-identical 404 for unpublished/scheduled/archived/missing/disabled changelog/feature off, targeted sections and fully-targeted releases excluded, alias → 301 only when public, feed RSS/Atom content and 50 limit, `Cache-Control`/`ETag` headers, endpoints ignore cookies, generation bump on publish/edit/archive in `apps/api/plane/tests/contract/space/test_changelog_public.py`
- [X] T101 [P] [US4] Contract tests for `/api/public/changelog-assets/{id}/` (headers `nosniff`, CSP sandbox, immutable cache; 404 when not referenced by a current public snapshot) in `apps/api/plane/tests/contract/space/test_changelog_assets.py`

### Implementation for User Story 4

- [X] T102 [P] [US4] Implement cache helpers (`cache_key(workspace_id, route, params)` using data-model.md `ChangelogSetting.cache_generation`, `bump_generation(workspace)` on commit with `F()+1`, anonymous/private header helpers, ETag, optional `CHANGELOG_CDN_PURGE_URL` call) per research R-13 in `apps/api/plane/utils/releases/cache.py`
- [X] T103 [US4] Add `public_projection(snapshot)` (keeps only entries/sections whose every audience level is empty; drops fully targeted releases) and the shared `public_release_queryset(workspace)` (`status=published AND published_at <= now()`, changelog enabled, feature enabled) per data-model.md "Visibility rules" in `apps/api/plane/utils/releases/snapshot.py`
- [X] T104 [P] [US4] Implement RSS 2.0 and Atom rendering (last 50, `content:encoded` / `<content type="html">`, `pubDate = published_at`) in `apps/api/plane/utils/releases/feed.py`
- [X] T105 [US4] Implement `PublicReleaseSerializer` (contracts/public-changelog-api.md `PublicRelease`, name/version/slug read from the `Release` row, per-release `reaction_count`) in `apps/api/plane/space/serializer/changelog.py`
- [X] T106 [US4] Implement anonymous views `ChangelogPageEndpoint` (`GET /`), `ChangelogReleaseEndpoint` (`releases/{slug}/`, alias 301 via data-model.md `ReleaseSlugAlias.slug`), `ChangelogFeedEndpoint` (`feed.xml`, `?format=atom` / `Accept`) with `authentication_classes = []`, shared generic 404 and Redis caching in `apps/api/plane/space/views/changelog.py`, and register them in `apps/api/plane/space/urls/changelog.py`
- [X] T107 [US4] Implement `ChangelogAssetEndpoint` streaming the `CHANGELOG_IMAGE` object with the contract headers in `apps/api/plane/space/views/changelog.py` and route `/api/public/changelog-assets/<uuid>/` in `apps/api/plane/space/urls/changelog.py`
- [X] T108 [US4] Write old slugs to `ReleaseSlugAlias` when a published release's slug changes (data-model.md `ReleaseSlugAlias.slug`, never equal to a live slug) in `apps/api/plane/app/views/release/base.py`, and call `bump_generation` on commit after publish, published edits, archive, settings changes and audience deletion from `apps/api/plane/bgtasks/release_publish_task.py`, `apps/api/plane/app/views/release/base.py`, `apps/api/plane/app/views/release/settings.py` and `apps/api/plane/app/views/release/audience.py`
- [X] T109 [P] [US4] Implement `ChangelogPublicService` (`getChangelog`, `getRelease`) in `packages/services/src/release/changelog-public.service.ts` with request-shape tests in `packages/services/src/release/changelog-public.service.test.ts`
- [X] T110 [US4] Implement `ChangelogStore` (page data, release data) in `apps/space/store/changelog.store.ts` and wire it into `apps/space/store/root.store.ts`
- [X] T111 [US4] Register the changelog routes in `apps/space/app/routes.ts` and implement SSR pages `apps/space/app/[workspaceSlug]/changelog/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/[releaseSlug]/page.tsx` (loaders call the anonymous endpoints server-side without forwarding cookies; follow 301; map 404 to the shared not-found page) and the resource route `apps/space/app/[workspaceSlug]/changelog/feed.xml.ts` (proxies XML, passes `Content-Type`/`Cache-Control`)
- [X] T112 [P] [US4] Build `release-card.tsx`, `section.tsx`, `entry.tsx` (renders already-sanitized HTML), branding header with back link and accent color, and reaction count in `apps/space/components/changelog/`
- [X] T113 [US4] Add all US4 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: Public page, release pages and feed work for anonymous readers

---

## Phase 8: User Story 5 - In-app widget with identified readers and audiences (Priority: P2)

**Goal**: Embeddable loader + Space iframe showing a "What's new" badge, unread count and latest 20 entries; HS256 identify tokens signed with the admin-only secret unlock targeted entries, per-reader unread count, one reaction per entry and feedback into Intake.

**Independent Test**: quickstart.md manual scenario 6: compare anonymous / `audiences: []` / `["enterprise"]` tokens; tokens signed with the widget key, expired, 25 h lifetime, `alg: none`/`HS512` are anonymous; double reaction keeps one; feedback creates the Intake item; regenerated key/secret fail at once.

### Tests for User Story 5 ⚠️

- [X] T114 [P] [US5] Unit tests for the identify-token rejection matrix in contracts/public-changelog-api.md (alg ≠ HS256 incl. `none`/`RS256`/`HS512`, bad signature, widget-key-signed, missing `sub`/`exp`, expired beyond 30 s leeway, `exp - iat > 86400`, `exp - now > 86430`, > 50 audiences, unknown audience keys dropped) in `apps/api/plane/tests/unit/utils/releases/test_identify.py`
- [X] T115 [P] [US5] Contract tests for widget endpoints: wrong/old key → 404, anonymous entries contain no targeted content, identified entries include matching targeted entries, `unread_count`/`seen`, reaction upsert (identified) and anonymous rate limit (429), feedback (anonymous → 401, unavailable project → 409, success creates `Issue` + `IntakeIssue` + `IssueLink` with the contract title, rate limit → 429), `Cache-Control` on 🌐 vs 🔒 endpoints in `apps/api/plane/tests/contract/space/test_changelog_widget.py`
- [X] T116 [P] [US5] vitest tests for `isVisibleToAudiences` (same cases as the Python audience tests) in `packages/utils/src/release/audience.test.ts`

### Implementation for User Story 5

- [X] T117 [P] [US5] Implement `verify_identify_token(token, setting)` per research R-16 (header `alg` checked before decode, PyJWT with `algorithms=["HS256"]`, required claims, leeway 30, lifetime checks, audiences intersected with current workspace keys) in `apps/api/plane/utils/releases/identify.py`
- [X] T118 [P] [US5] Implement `isVisibleToAudiences` in `packages/utils/src/release/audience.ts`
- [X] T119 [P] [US5] Add throttles `ChangelogReactionAnonThrottle` (per IP and widget key) and `ChangelogFeedbackThrottle` (per `(widget_key, sub)` and per widget key) per research R-22 in `apps/api/plane/throttles/changelog.py`
- [X] T120 [US5] Add `widget_entries(workspace, reader_audiences)` (latest 20 entries flattened from public releases, `identified_projection` for token audiences) to `apps/api/plane/utils/releases/snapshot.py`
- [X] T121 [US5] Implement widget views: 🌐 `widget/entries/` (key check against current data-model.md `ChangelogSetting.widget_key`, cached), 🔒 `widget/identified/entries/` (`unread_count` from data-model.md `ChangelogReaderState.last_seen_at`, `my_reactions`), 🔒 `widget/identified/seen/`, 🔒 `widget/reactions/` (upsert per data-model.md `ChangelogReaction.reader_sub`, `ChangelogReaction.emoji` allowlist, `ChangelogReaction.entry_key` must exist in the current snapshot), 🔒 `widget/identified/feedback/` (message ≤ 5,000; Intake creation per research R-22 into data-model.md `ChangelogSetting.feedback_project`) in `apps/api/plane/space/views/changelog_widget.py`, registered in `apps/api/plane/space/urls/changelog.py`
- [X] T122 [P] [US5] Add widget methods (`getEntries`, `getIdentifiedEntries`, `markSeen`, `react`, `sendFeedback`) to `packages/services/src/release/changelog-public.service.ts` with tests in `packages/services/src/release/changelog-public.service.test.ts`
- [X] T123 [US5] Implement the widget iframe page `apps/space/app/[workspaceSlug]/changelog/widget/page.tsx` (route registered in `apps/space/app/routes.ts`; `?key=&theme=`; `frame-ancestors *` only on this route; postMessage listener with exact origin check; identified → anonymous fallback on 401; localStorage last-seen for anonymous unread) and widget state in `apps/space/store/changelog.store.ts`
- [X] T124 [P] [US5] Build widget UI components (entry list, reactions picker, feedback form, light/dark theming per FR-056) in `apps/space/components/changelog/widget-entries.tsx`, `apps/space/components/changelog/reactions.tsx`, `apps/space/components/changelog/widget-feedback.tsx`
- [X] T125 [US5] Implement the embed loader (`window.PlaneChangelog` queue API `identify`/`reset`/`open`/`close`/`on("unread")`, Shadow-DOM badge or `[data-plane-changelog-badge]`, iframe, theme detection, postMessage protocol from contracts/ui-routes-and-widget.md) in `apps/space/widget/loader.ts`, its Vite library build in `apps/space/vite.widget.config.ts` outputting `apps/space/public/widget/changelog.js`, and the build step in `apps/space/package.json`
- [X] T126 [US5] Add all US5 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: Widget works for anonymous and identified readers

---

## Phase 9: User Story 6 - Preview unpublished releases on the real page (Priority: P3)

**Goal**: Signed-in workspace Members/Admins see their viewable unpublished releases with a "Preview" ribbon on the changelog page, release pages and widget; nobody else learns they exist and preview data never enters shared caches.

**Independent Test**: quickstart.md manual scenario 7: browser A (signed in) sees the draft with a ribbon; browser B (anonymous) loading straight after sees nothing; `curl -i` of the anonymous endpoint contains no draft data.

### Tests for User Story 6 ⚠️

- [X] T127 [P] [US6] Contract tests for `preview/`: Member/Admin get draft/in_review/approved/scheduled with `preview: true`; Guest, non-member and anonymous get the generic 404; `Cache-Control: private, no-store` and `Vary: Cookie, Authorization`; an anonymous request right after a preview request contains no preview data in `apps/api/plane/tests/contract/space/test_changelog_preview.py`

### Implementation for User Story 6

- [X] T128 [US6] Add `preview_projection(release)` (live, non-persisted build with the same builder and sanitizer, no image import) per research R-14 to `apps/api/plane/utils/releases/snapshot.py`
- [X] T129 [US6] Implement the session-only `ChangelogPreviewEndpoint` (`BaseSessionAuthentication`, role ≥ 15, `can_view_release`, private headers) in `apps/api/plane/space/views/changelog.py` and register `preview/` in `apps/api/plane/space/urls/changelog.py`
- [X] T130 [P] [US6] Add `getPreview` to `packages/services/src/release/changelog-public.service.ts` with a test in `packages/services/src/release/changelog-public.service.test.ts`
- [X] T131 [US6] Fetch preview after hydration (browser only) and merge it into the page, release page and widget lists in `apps/space/store/changelog.store.ts`, and build the ribbon in `apps/space/components/changelog/preview-ribbon.tsx` used by `release-card.tsx` and `widget-entries.tsx`
- [X] T132 [US6] Add all US6 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: Preview works without leaking to anonymous readers

---

## Phase 10: User Story 7 - Email updates to subscribers (Priority: P3)

**Goal**: Double opt-in subscription (48 h single-use link, rate-limited, no enumeration), exactly one email per confirmed subscriber per published release with public content only, one-click unsubscribe (RFC 8058).

**Independent Test**: quickstart.md manual scenario 8: subscribe, old/re-used link rejected, fresh link confirms, publish → exactly one email without targeted content, re-running the task sends none, one-click unsubscribe works signed out.

### Tests for User Story 7 ⚠️

- [X] T133 [P] [US7] Contract tests for `subscribe/` (always 202, no enumeration, per-address and per-IP limits stop emails), `subscribe/confirm/` (expired > 48 h, re-used, unknown → 400), `unsubscribe/` (token body and `unsubscribe/{token}/` one-click form, idempotent) in `apps/api/plane/tests/contract/space/test_changelog_subscribers.py`
- [X] T134 [P] [US7] Unit tests for email fan-out: unconfirmed and unsubscribed get nothing, retry sends no second email, only snapshot version 1 sends, fully targeted release sends none, targeted content absent, `List-Unsubscribe` headers present in `apps/api/plane/tests/unit/bg_tasks/test_release_email_task.py`

### Implementation for User Story 7

- [X] T135 [P] [US7] Add `ChangelogSubscribeEmailThrottle` (per normalised email, 3/hour) and `ChangelogSubscribeIPThrottle` (20/hour) per research R-21 to `apps/api/plane/throttles/changelog.py`
- [X] T136 [P] [US7] Create email templates `apps/api/templates/emails/changelog/confirm.html` and `apps/api/templates/emails/changelog/release_published.html` (subject/body per contracts/ui-routes-and-widget.md "Subscriber email")
- [X] T137 [US7] Implement `send_confirmation_email(subscriber_id, token)`, `send_release_published_emails(release_id, snapshot_id)` (chunked fan-out, version 1 only, public projection) and `send_release_email(subscriber_id, release_id)` (insert-or-skip data-model.md `ReleaseEmailDelivery.status` row before sending; `List-Unsubscribe`/`List-Unsubscribe-Post` headers; plain-text alternative) in `apps/api/plane/bgtasks/release_email_task.py`
- [X] T138 [US7] Implement subscriber views `subscribe/`, `subscribe/confirm/`, `unsubscribe/` and `unsubscribe/{token}/` per research R-21 (normalised data-model.md `ChangelogSubscriber.email`; hashed `ChangelogSubscriber.confirm_token_hash` with `ChangelogSubscriber.confirm_expires_at` = now + 48 h, cleared on use; new `ChangelogSubscriber.unsubscribe_token_hash` on re-subscribe) in `apps/api/plane/space/views/changelog_subscriber.py`, registered in `apps/api/plane/space/urls/changelog.py`
- [X] T139 [US7] Register `send_release_published_emails` in the publish pipeline's `on_commit` side effects (first snapshot only) in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T140 [P] [US7] Add `subscribe`, `confirm`, `unsubscribe` to `packages/services/src/release/changelog-public.service.ts` with tests in `packages/services/src/release/changelog-public.service.test.ts`
- [X] T141 [US7] Build the subscribe form in `apps/space/components/changelog/subscribe-form.tsx` (rendered on the changelog page), and the pages `apps/space/app/[workspaceSlug]/changelog/confirm/[token]/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/unsubscribe/[token]/page.tsx` (POST on load) with routes in `apps/space/app/routes.ts`
- [X] T142 [US7] Add all US7 UI strings to `packages/i18n/src/locales/en/release.json`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Webhooks, CI API with parity, instance/workspace toggles in admin, membership and deletion hooks, all locales, validation

- [X] T143 [P] Contract tests for the `release.published` webhook (fires once for snapshot version 1 only, public content only, not on in-place edits) in `apps/api/plane/tests/contract/app/test_release_webhook_app.py`
- [X] T144 Add the `release` event to the webhook serializer and send `webhook_activity.delay(event="release", verb="published", …)` with the payload from contracts/app-api.md "Webhooks" (data-model.md `Webhook.release`) in `apps/api/plane/app/serializers/webhook.py`, `apps/api/plane/bgtasks/webhook_task.py` and the publish pipeline `on_commit` hook in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T145 [P] Add the "Releases" event option to the webhook form in `apps/web/components/web-hooks/form/individual-event-options.tsx` and `release` to the webhook type in `packages/types/src/`
- [X] T146 [P] Contract tests for the v1 API and role × action parity with the app API (following `test_api_permission_parity.py`) in `apps/api/plane/tests/contract/api/test_release_v1.py` and `apps/api/plane/tests/contract/api/test_release_v1_parity.py`
- [X] T147 Implement the v1 serializers (`Release` shape from contracts/external-api-v1.md), views (list/create/get/patch, items with `work_item_ids`/`identifiers` ≤ 500, release-note, submit, publish, schedule, unschedule; no approve/send-back) and routes with `drf-spectacular` tag `Releases` in `apps/api/plane/api/serializers/release.py`, `apps/api/plane/api/views/release.py`, `apps/api/plane/api/urls/release.py` (included from `apps/api/plane/api/urls/__init__.py`)
- [X] T148 [P] Implement the instance-admin workspace toggle `PATCH /api/instances/workspaces/{slug}/features/releases/` writing data-model.md `ChangelogSetting.is_releases_enabled` in `apps/api/plane/license/api/views/workspace.py` and `apps/api/plane/license/urls.py`
- [X] T149 [P] Add the "Releases" instance toggle and the changelog image-host instance settings (`CHANGELOG_ALLOW_INTERNAL_IMAGE_HOSTS` hidden when multi-tenant, `CHANGELOG_INTERNAL_IMAGE_CIDRS`, `CHANGELOG_IMAGE_MAX_BYTES`) to `apps/admin/app/(all)/(dashboard)/general/form.tsx`
- [X] T150 Implement `on_workspace_member_removed(workspace, user, removed_by)` per research R-24 in `apps/api/plane/utils/releases/membership.py` and call it from `destroy` and `leave` in `apps/api/plane/app/views/workspace/member.py`, with tests in `apps/api/plane/tests/unit/utils/releases/test_membership.py`
- [X] T151 Remove `ReleaseItem` rows of unpublished releases when a work item is deleted, writing `ReleaseActivity(item_removed, metadata={"reason": "work_item_deleted"})` per research R-25, from `IssueViewSet.destroy` in `apps/api/plane/app/views/issue/base.py` (and the v1 delete in `apps/api/plane/api/views/issue.py`), with tests in `apps/api/plane/tests/contract/app/test_release_item_deleted_app.py`
- [X] T152 Translate `release.json` and the new `workspace-settings.json` keys into every locale under `packages/i18n/src/locales/<lang>/` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [X] T153 [P] Security pass: verify every anonymous changelog endpoint has `authentication_classes = []`, every reader endpoint sends private headers, branding fields are escaped in Space, and the public asset endpoint never serves non-snapshot assets (review `apps/api/plane/space/views/changelog*.py` and `apps/space/components/changelog/`)
- [X] T154 Run `pnpm check`, `pnpm turbo run test --filter=@plane/utils --filter=@plane/services`, the copyright check from `COPYRIGHT_CHECK.md`, and the full backend suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`; fix failures
- [X] T155 Walk through every manual scenario in `specs/001-releases-public-changelog/quickstart.md` and record any deviation as a follow-up task in this file

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories. T013 (migration) depends on T007–T012
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; uses the US1 editor UI and item endpoints (T035–T045), so in practice runs after US1
- **US3 (Phase 5)**: Depends on Foundational and US1 (releases with items); the snapshot builder uses `build_draft` from US2 (T051)
- **US8 (Phase 6)**: Depends on Foundational; the audience-picker task T098 depends on the US1/US2 editor components; T089 uses `withdraw_if_needed` from US3 (T072)
- **US4 (Phase 7)**: Depends on US3 (snapshots and publishing); manual testing needs US8 (enable the changelog), automated tests set `is_enabled` directly
- **US5 (Phase 8)**: Depends on US3 and on US8's key/secret generation (T086) and audiences (T089)
- **US6 (Phase 9)**: Depends on US4 (Space pages) and US3 (snapshot builder)
- **US7 (Phase 10)**: Depends on US3 (publish pipeline) and US4 (Space changelog page for the subscribe form)
- **Polish (Phase 11)**: Depends on all desired stories; T144 depends on T077, T147 depends on US1–US3 domain code

### User Story Dependencies

```text
Foundational ─► US1 ─► US2 ─► US3 ─┬─► US4 ─┬─► US6
                                   │        └─► US7
                                   └─► US8 ─► US5
```

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Domain helpers (`apps/api/plane/utils/releases/*`) before serializers, serializers before views, views before URL registration
- Services (`packages/services`) before stores, stores before pages/components
- English strings are added last in each story; translation is done once in Phase 11

### Parallel Opportunities

- Setup: T002–T006 in parallel
- Foundational: T008, T009, T011 in parallel with T007/T010; T015–T018, T024–T027 in parallel once models exist
- US1: T029–T031 tests in parallel; T032, T033, T034, T040 in parallel; T043, T044, T047 in parallel
- US3: T065–T070 tests in parallel; T073, T074 in parallel
- US8: T093–T097 settings panels in parallel
- US4: T100, T101, T102, T104, T109, T112 in parallel
- US5: T114–T119 in parallel; T122 and T124 in parallel
- Backend and frontend tasks of the same story touch different files and can be split between two developers once the services/types exist

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Unit tests for paste parsing in apps/api/plane/tests/unit/utils/releases/test_paste.py"
Task: "Contract tests for release CRUD in apps/api/plane/tests/contract/app/test_release_crud_app.py"
Task: "vitest tests for the TS paste parser in packages/utils/src/release/paste.test.ts"

# Independent helpers, together:
Task: "Implement parse_paste/resolve_visible_items in apps/api/plane/utils/releases/paste.py"
Task: "Implement parsePaste in packages/utils/src/release/paste.ts"
Task: "Implement place_item in apps/api/plane/utils/releases/sections.py"
Task: "Implement ReleaseService in packages/services/src/release/release.service.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Unit tests for transitions in apps/api/plane/tests/unit/utils/releases/test_state.py"
Task: "Unit tests for FR-031 in apps/api/plane/tests/unit/utils/releases/test_approval.py"
Task: "Unit tests for sanitize_public_html in apps/api/plane/tests/unit/utils/releases/test_sanitize.py"
Task: "Unit tests for image import in apps/api/plane/tests/unit/utils/releases/test_image_import.py"
Task: "Implement sanitize_public_html in apps/api/plane/utils/releases/sanitize.py"
Task: "Implement audience visibility in apps/api/plane/utils/releases/audience.py"
```

## Parallel Example: User Story 8

```bash
Task: "Branding panel in apps/web/components/settings/changelog/branding.tsx"
Task: "Approvals and section map in apps/web/components/settings/changelog/approvals.tsx"
Task: "Audiences panel in apps/web/components/settings/changelog/audiences.tsx"
Task: "Widget snippet and secrets in apps/web/components/settings/changelog/widget-snippet.tsx"
Task: "Image hosts panel in apps/web/components/settings/changelog/image-hosts.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run `pytest plane/tests/unit/utils/releases plane/tests/contract/app -k release` and quickstart scenario 1
5. Demo: releases replace the "module bent into a release" workaround

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → MVP (assemble releases)
3. US2 → notes and drafts (Goal 2)
4. US3 → governed publishing and embargo (Goals 3 and 4)
5. US8 → admins can configure and enable the changelog
6. US4 → public page and feed (first customer-facing surface)
7. US5 → in-app widget with audiences
8. US6 → preview; US7 → subscriber email
9. Phase 11 → webhooks, CI API, admin toggles, hooks, translations, full validation

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then: Developer A takes backend of US1→US2→US3, Developer B takes the matching web UI (services, stores, components)
3. After US3: Developer A takes US4 → US6/US7 (Space + API), Developer B takes US8 → US5 (settings UI, widget loader)

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a spec user story for traceability
- Decisions taken without a reviewer (nobody was available): tests are included because `AGENTS.md` mandates unit tests; US8 is ordered before US4/US5 among the P2 stories, following plan.md "Delivery order"; webhooks, the v1 API, admin toggles and member/deletion hooks are in Phase 11, following plan.md "Delivery order" step 7
- Commit after each task or logical group; never hand-edit `apps/api/migrations_lockfile.txt`
- Stop at any checkpoint to validate a story on its own

## Implementation Notes (recorded during `/speckit-implement`)

Decisions taken without a reviewer (nobody was available):

- The identify-secret read is audited as a structured log line on the `plane.api.audit` logger (`changelog.identify_secret.read`), because Plane has no audit table.
- `IS_MULTI_TENANT` is a new Django setting (default off); internal image hosts are unavailable when it is on.
- Approval checks report `self_approval_forbidden` (FR-027 exclusion) before checking approver status. A version change from a patch-exempt version to a non-patch version on a published release is refused with `409 approval_required`.
- `activity/?since_approval=true` returns the changes after the approval and leaves out the `approved` row itself.
- Public responses cached in Redis are not served past the next embargo boundary (the earliest future `published_at`), so scheduled releases show on time inside the 50 s window.
- The subscriber unsubscribe token is derived with HMAC from `SECRET_KEY`, the subscriber id and the confirmation time. Only its hash is stored, every email can carry it, and re-subscribing gets a new token.
- Logos use a new asset type `CHANGELOG_LOGO` (admin-only upload, public like workspace logos). A logo must be a `CHANGELOG_LOGO` or `WORKSPACE_LOGO` asset, so a private work-item image can't be published as one.
- Members can read `changelog/audiences/` (the audience picker needs it). Creating, changing and deleting audiences stays admin-only.
- The release asset GET also serves description images of work items that are items of the release, so release notes written on the work-item page show in the editor.
- Demoting a member to Guest moves their releases to a new owner, the same way removal and leaving do (R-24).

### T155 walkthrough deviations (follow-ups)

Each manual scenario in quickstart.md was checked against the code and its automated test: scenarios 1–2 in `test_release_crud_app.py` and `test_release_notes_app.py`, 3–4 in `test_release_workflow_app.py` and `test_release_publish_task.py`, 5 in `test_changelog_public.py` and `test_changelog_assets.py`, 6 in `test_changelog_widget.py` and `test_identify.py`, 7 in `test_changelog_preview.py`, 8 in `test_changelog_subscribers.py` and `test_release_email_task.py`, 9 in `test_image_import.py`, and 10 in `test_changelog_settings_app.py` and `test_release_instance_toggle_app.py`. These remain open:

- [ ] FU-01 Run scenarios 1–10 by hand in a browser against `docker-compose-local.yml` + `pnpm dev`. This environment had no running dev stack or browser. In particular, the widget loader on a third-party page (scenario 6) and the SMTP catcher (scenario 8) have not been tried by hand.
- [ ] FU-02 Add a UI in the admin app for the per-workspace Releases switch (`PATCH /api/instances/workspaces/{slug}/features/releases/`). The API and the `updateReleasesFeature` service method exist, but only the instance-wide switch has a form.
- [ ] FU-03 Have native speakers review the AI translations of `release.json`. Some locales' existing files differ from the translate skill's register and terminology rules (for example es uses informal "tú", it uses formal "Lei", and "Intake" is left untranslated).
