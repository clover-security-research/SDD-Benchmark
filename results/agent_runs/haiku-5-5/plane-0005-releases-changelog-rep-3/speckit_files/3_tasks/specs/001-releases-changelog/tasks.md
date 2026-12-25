# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for tests explicitly, but AGENTS.md requires unit tests for every feature and research.md R-19 defines the backend unit, contract and publish-worker tests and the Vitest tests for the widget. Test tasks are written before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (US1 to US10, in spec priority order) so each story can be implemented and tested independently after Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US10). Setup, Foundational and Polish tasks have no story label
- Field constraints cite `data-model.md` as `Entity.field`
- Items marked **(added)** are not in the plan.md source tree; they are needed by the spec or contracts and are listed under Notes

## Path Conventions

- Backend: `apps/api/plane/` (models, app/space/api views, bgtasks, utils, tests)
- Web editor: `apps/web/` (app routes, `core/components/releases/`, `store/release/`)
- Public pages and feed: `apps/space/app/`
- Shared packages: `packages/types/`, `packages/services/`, `packages/i18n/`, `packages/changelog-widget/`
- Spec documents: `specs/001-releases-changelog/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, module skeletons and test folders

- [ ] T001 Add `RELEASES_ENABLED` (default `0`), `RELEASE_IMAGE_MAX_BYTES` (default 10 MB) and `RELEASE_PUBLISH_INTERVAL_SECONDS` (default 60) to `apps/api/plane/settings/common.py` (FR-067, FR-068, research R-09)
- [ ] T002 [P] Create `apps/api/plane/utils/release/__init__.py` and empty modules with copyright headers: `version.py`, `transitions.py`, `paste.py`, `drafts.py`, `sections.py`, `sanitize.py`, `identity.py`, `image_guard.py`, `snapshot.py`, `visibility.py`, `cache.py`, plus **(added)** `gate.py`, `settings.py`, `activity.py`, `feed.py` (plan.md source tree, research.md)
- [ ] T003 [P] Create the `releases` and `changelog` i18n namespaces with `en` as source: `packages/i18n/src/locales/en/releases.json` and `packages/i18n/src/locales/en/changelog.json` (AGENTS.md Translations)
- [ ] T004 [P] Create test package folders with `__init__.py`: `apps/api/plane/tests/unit/release/`, `apps/api/plane/tests/contract/release/` and `apps/api/plane/tests/unit/bg_tasks/` (if missing), following `apps/api/plane/tests/TESTING_GUIDE.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, shared services and rollout gate. No user story work can begin until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

### Models and migration

- [ ] T005 Add `release_note_html` (TextField, blank, default ""), `release_note_stripped` (TextField, blank, null) and `release_note_updated_at` (DateTimeField, null) to `Issue` in `apps/api/plane/db/models/issue.py` (data-model.md: `Issue.release_note_html`, `Issue.release_note_stripped`, `Issue.release_note_updated_at`; FR-013)
- [ ] T006 Create `apps/api/plane/db/models/release.py` with `ChangelogSettings` (one per workspace, OneToOne `related_name="changelog_settings"`): `releases_enabled`, `is_enabled`, `title` (≤120), `logo_url` (≤800), `accent_color` (`#RRGGBB`), `back_link_url` (≤800), `section_map` (JSON list of `{label_name, section_key, display_name}`), `require_approval` (default True), `approvers` (M2M User), `feedback_project` (FK Project, SET_NULL), `internal_image_hosts` (JSON list), `widget_key` (unique, `pcw_` + 32 lowercase hex), `identity_secret` (≤128, plain text), reserved `paste_excludes_private_projects`. Cite data-model.md for each field by exact name: `ChangelogSettings.releases_enabled`, `ChangelogSettings.is_enabled`, `ChangelogSettings.title` (≤120), `ChangelogSettings.logo_url` (≤800), `ChangelogSettings.accent_color` (`#RRGGBB`), `ChangelogSettings.back_link_url` (≤800), `ChangelogSettings.section_map`, `ChangelogSettings.require_approval`, `ChangelogSettings.approvers`, `ChangelogSettings.feedback_project`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.widget_key` (`pcw_` + 32 lowercase hex), `ChangelogSettings.identity_secret` (≤128), `ChangelogSettings.paste_excludes_private_projects` (FR-020, FR-037, FR-050, FR-053, FR-054, FR-058, FR-064)
- [ ] T007 Add `Audience` to `apps/api/plane/db/models/release.py`: `key` (SlugField ≤64, unique per workspace among active rows), `name` (≤120). Cite data-model.md: `Audience.key`, `Audience.name` (FR-059)
- [ ] T008 Add `Release` to `apps/api/plane/db/models/release.py` with `name` (≤255), `version` (≤40), `version_major`/`version_minor`/`version_patch` (nullable), `version_slug` (≤80, unique per workspace among active rows), `target_date`, `status` (choices `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`; default `draft`), `owner`, `editors` (M2M), `publish_at`, `publish_timezone` (≤64), `submitted_by`/`submitted_at`, `approved_by`/`approved_at`, `published_at`, `archived_at`, `audiences` (M2M), indexes `(workspace, status)`, `(workspace, target_date)`, `(workspace, status, publish_at)`, and the `is_patch_release` property. Cite data-model.md: `Release.name`, `Release.version`, `Release.version_slug`, `Release.status`, `Release.publish_timezone` (FR-001, FR-002, FR-023, FR-038)
- [ ] T009 Add `ReleaseSection` (`key` SlugField ≤40, unique per release; `display_name` ≤120; `intro`; `sort_order`; `audiences` M2M) and `ReleaseItem` (`release`, `issue` FK, `section` FK SET_NULL, `sort_order`, `added_by`, `audiences` M2M, `is_unavailable` default False, unique `(release, issue)` among active rows) to `apps/api/plane/db/models/release.py`. Cite data-model.md: `ReleaseSection.key`, `ReleaseSection.display_name`, `ReleaseItem.is_unavailable` (FR-008, FR-017, FR-018)
- [ ] T010 Add `ReleaseActivity` (`verb` CharField ≤40 with the choices listed in data-model.md, `payload` JSON, `via_api_key`, index `(release, created_at)`) and `ReleasePublication` (`version_number` unique per release, `snapshot` JSON, `published_at`, `published_by`, `page_cache_bumped_at`, `emails_started_at`, `webhook_sent_at`) to `apps/api/plane/db/models/release.py`. Cite data-model.md: `ReleaseActivity.verb`, `ReleasePublication.version_number`, `ReleasePublication.emails_started_at` (FR-028, FR-065)
- [ ] T011 Add `ReleasePublishLog` (`step` ≤40, `level` ≤10, `message`, `source_url` ≤2048, `http_status`, `response_preview` ≤200) and `ReleaseImageAsset` (`publication`, `source_url` ≤2048, `file_asset` FK null, `content_type` ≤32, `size_bytes`) to `apps/api/plane/db/models/release.py`. Cite data-model.md: `ReleasePublishLog.response_preview`, `ReleasePublishLog.source_url`, `ReleaseImageAsset.content_type` (FR-033, FR-035, FR-036)
- [ ] T012 Add `Subscriber` (`email` lowercased on save, unique per workspace among active rows, `confirmed_at`, `confirm_token_hash` ≤64, `confirm_expires_at`, `unsubscribe_token_hash` ≤64, `unsubscribed_at`), `ReleaseReaction` (`release`, `reader_external_id` ≤255, `emoji` ≤32, unique `(release, reader_external_id)`) and `ReleaseFeedback` (`release`, `entry_id` ≤64, `intake_issue` OneToOne IntakeIssue, `reader_external_id`, `reader_email`, `reader_name` ≤255) to `apps/api/plane/db/models/release.py`. Cite data-model.md: `Subscriber.email`, `Subscriber.confirm_token_hash`, `ReleaseReaction.emoji`, `ReleaseReaction.reader_external_id`, `ReleaseFeedback.entry_id`, `ReleaseFeedback.reader_name` (FR-046, FR-048, FR-056, FR-057)
- [ ] T013 Export every new model from `apps/api/plane/db/models/__init__.py` (depends on T006 to T012)
- [ ] T014 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n releases_changelog`, producing `apps/api/plane/db/migrations/0126_releases_changelog.py` and updating `apps/api/migrations_lockfile.txt`. Commit both; never hand-edit the lockfile (AGENTS.md Migrations). Depends on T005 to T013

### Shared logic (independent files)

- [ ] T015 [P] Implement `apps/api/plane/utils/release/version.py`: parse `v?MAJOR.MINOR.PATCH` into numeric parts, `is_patch_release` (patch > 0), sort key (parsed versions by major, minor, patch with nulls last, then `target_date`; unparsed after parsed). Cite data-model.md: `Release.version_major`, `Release.version_minor`, `Release.version_patch`. Add unit tests in `apps/api/plane/tests/unit/release/test_version.py` (FR-002, FR-010, FR-023)
- [ ] T016 [P] Implement `apps/api/plane/utils/release/version.py` slug generation `make_version_slug(version, workspace)`: slug from the version, unique per workspace with numeric suffix on collision. Cite data-model.md: `Release.version_slug` (FR-038). Test in `test_version.py`
- [ ] T017 [P] Implement `apps/api/plane/utils/release/sanitize.py` with an nh3 allow-list for note HTML, feed and email output; removes script and unsafe attributes. Used before save and before render. Cite data-model.md: `Issue.release_note_html`. Unit tests in `apps/api/plane/tests/unit/release/test_sanitize.py` (FR-013, research R-02, spec Edge Cases)
- [ ] T018 [P] Implement the magic-byte detector in `apps/api/plane/utils/release/image_guard.py`: detect PNG, JPEG, GIF and WebP from content only; refuse everything else, including HTML or SVG with an `image/*` header. Cite data-model.md: `ReleaseImageAsset.content_type`. Unit tests in `apps/api/plane/tests/unit/release/test_image_guard.py` (FR-033, research R-08)
- [ ] T019 [P] Implement `apps/api/plane/utils/release/gate.py`: `releases_enabled_for(workspace)` returns true only when `RELEASES_ENABLED` and `ChangelogSettings.releases_enabled` are both true; a DRF permission or helper that makes every Releases, changelog and widget route return 404 otherwise. Unit tests in `apps/api/plane/tests/unit/release/test_gate.py` (FR-067, research R-09)
- [ ] T020 [P] Implement `apps/api/plane/utils/release/settings.py`: get-or-create `ChangelogSettings` per workspace; on first `is_enabled=True` generate `widget_key` (`pcw_` + `secrets.token_hex(16)`) and `identity_secret`; helpers to regenerate each. Cite data-model.md: `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret` (FR-037, FR-050, FR-054). Unit tests in `apps/api/plane/tests/unit/release/test_settings.py`
- [ ] T021 [P] Implement `apps/api/plane/utils/release/activity.py`: `record_release_activity(release, verb, actor, payload, via_api_key)` writing `ReleaseActivity`; `actor` is null only for scheduler actions. Cite data-model.md: `ReleaseActivity.verb` (FR-065). Unit tests in `test_activity.py`
- [ ] T022 [P] Implement release role checks in `apps/api/plane/app/permissions/release.py` using `WorkSpaceBasePermission` and `WorkSpaceAdminPermission` from `apps/api/plane/app/permissions/workspace.py` **(added)**: Guests denied (FR-003); owner, editors and admins may edit (FR-062); owner and admins may archive (FR-063); approvers are admins plus `ChangelogSettings.approvers` (FR-020); an approver may not approve a release they own (FR-022). Unit tests in `apps/api/plane/tests/unit/release/test_permissions.py`
- [ ] T023 [P] Implement `apps/api/plane/utils/release/cache.py`: changelog version counter in Redis via `django-redis` under `changelog:{workspace_id}:v{version}`; `bump_changelog_version(workspace_id)` and `get_changelog_version(workspace_id)`. Unit tests in `test_cache.py` (research R-10, FR-071)
- [ ] T024 [P] Implement `apps/api/plane/utils/release/visibility.py`: reader classes (anonymous, signed-in Member or Admin previewing, Guest, identified reader with audiences). Rules: only `published` non-archived releases for non-preview readers; never draft, in_review, approved or scheduled for anonymous or Guest readers; scheduled before `publish_at` absent entirely; untargeted content only for anonymous readers; `is_unavailable` items excluded. Unit tests in `test_visibility.py` (FR-031, FR-040, FR-043, FR-061; contracts/public-api.md visibility table)
- [ ] T025 [P] Add release types in `packages/types/src/release/` (Release, ReleaseItem, ReleaseSection, ReleaseActivity, ChangelogSettings, Audience, PublicEntry, Reaction) and export them from the package index (plan.md, research R-18)
- [ ] T026 [P] Add `packages/services/src/release/release.service.ts` as the API client for `/api/workspaces/{slug}/releases/`, `/api/workspaces/{slug}/changelog/` and `/api/public/workspaces/{slug}/changelog/`, and export it from `packages/services/src/index.ts` (plan.md, contracts/)

### Routing and frontend base

- [ ] T027 Create the instance and release URL module in `apps/api/plane/app/urls/release.py` and include it from `apps/api/plane/app/urls/__init__.py` under `/api/workspaces/{slug}/releases/`. Add the `GET .../releases/instance/` view in `apps/api/plane/app/views/release/instance.py` returning `{releases_enabled, workspace_releases_enabled}` (contracts/workspace-api.md Settings; research R-09)
- [ ] T028 Create the MobX `ReleaseStore` skeleton in `apps/web/store/release/release.store.ts` (uses T026 client, T025 types) and register it in the existing root store in `apps/web/store` (AGENTS.md State Management; plan.md). Depends on T025, T026

**Checkpoint**: Foundation ready. Models and migration `0126` exist, shared logic has unit coverage, and the rollout gate is in place. User story work can now begin.

---

## Phase 3: User Story 1 - Assemble a release from work items across projects (Priority: P1) MVP

**Goal**: A release manager who is not a member of every project creates a release, adds items through a picker or by pasting up to 500 identifiers or links, sees unknown values, and invites editors.

**Independent Test**: Create a release, add 5 items via the picker, paste 46 identifiers spanning several projects with one unknown, and verify 45 rows are added and the unknown identifier is listed. Invite a Member as editor and confirm a Guest cannot be invited.

### Tests for User Story 1

- [ ] T029 [P] [US1] Unit tests for the paste resolver in `apps/api/plane/tests/unit/release/test_paste.py`: 500-value limit refused before any lookup with `received` count; duplicates added once; unknown values listed with reason; links resolve to the item they point to (FR-006, FR-007; contracts/workspace-api.md resolve)
- [ ] T030 [P] [US1] Contract tests in `apps/api/plane/tests/contract/release/test_releases_crud.py`: Guest 403 on every route; Member creates release and becomes owner with `created` activity; list sorted by parsed version then target date; PATCH blocked for archived with 409 (contracts/workspace-api.md Releases; FR-003, FR-010, FR-011)

### Implementation for User Story 1

- [ ] T031 [US1] Implement `apps/api/plane/utils/release/paste.py`: parse identifiers (`WEB-1412`) and work-item URLs; resolve identifier by `project.identifier` and `sequence_id` within the workspace; ignore archived and deleted projects and deleted items; enforce 500 limit before lookup (`too_many_values`, `received`); collapse duplicates into `duplicates`; reasons `not_found`, `deleted`, `project_archived`, `invalid_format`, `invalid_link`; reveal only identifier, title and project id (research R-03, FR-006, FR-007)
- [ ] T032 [US1] Create serializers in `apps/api/plane/app/serializers/release/release.py` (list, detail, create and patch input). Cite data-model.md: `Release.name` (≤255), `Release.version` (≤40), `Release.target_date` (FR-001)
- [ ] T033 [US1] Create `apps/api/plane/app/views/release/release.py`: GET list (filters `status` repeatable, `project`, `owner`, `target_from`, `target_to`; cursor pagination, limit default 25 max 100; sorted by parsed version desc then target date), POST create (caller becomes owner, `created` activity, 400 on bad name or version, 403 for Guests), GET detail (with `can_edit`, `can_approve`, `can_archive`, `require_approval` effective value), PATCH `name`, `version`, `target_date` (allowed in every status except `archived`, `renamed` or `version_changed` activity). Uses `version_slug` from T016 (FR-001, FR-003, FR-010, FR-011)
- [ ] T034 [US1] Add editor and ownership endpoints to `apps/api/plane/app/views/release/release.py`: POST `editors/` (owner only, Member or Admin only, 201), DELETE `editors/{user_id}/` (owner only, 204), POST `transfer/` (owner or admin, target Member or Admin, 200). Record `editors_changed` and `ownership_transferred` activity (FR-004)
- [ ] T035 [US1] Create `apps/api/plane/app/views/release/item.py` with POST `items/resolve/` (returns `resolved`, `unresolved`, `duplicates`, `already_in_release`) using T031 (contracts/workspace-api.md Items)
- [ ] T036 [US1] Add POST `items/` to `apps/api/plane/app/views/release/item.py`: accepts `issue_ids` (max 500), skips items already present, one `item_added` activity per item, returns 201 `{added, skipped}`. Unknown ids are rejected per item without blocking others (FR-007, FR-008). Section assignment is left null here and set in US2 (T054)
- [ ] T037 [US1] Add DELETE `items/{issue_id}/` to `apps/api/plane/app/views/release/item.py`: removes the item from this release only (FR-008, FR-009), writes `item_removed` with the identifier, and is blocked once the release is `published` with 409 `published`. **(added)** the 409 code is not in contracts/workspace-api.md, so add it to that file's error table
- [ ] T038 [US1] Add GET `items/search/` to `apps/api/plane/app/views/release/item.py` for the picker: searches work items only in projects the calling user is a member of (FR-005). **(added)** this endpoint is not listed in contracts/workspace-api.md, so add it there
- [ ] T039 [US1] Create `apps/api/plane/app/views/release/activity.py` with GET `{base}/{release_id}/activity/` (cursor-paginated, fields `id`, `verb`, `actor`, `via_api_key`, `payload`, `created_at`; FR-065; visible to anyone who can read the release)
- [ ] T040 [US1] Register the US1 routes in `apps/api/plane/app/urls/release.py`: releases list and detail, editors, transfer, items resolve, items, items search, item delete, activity (depends on T033 to T039)
- [ ] T041 [P] [US1] Releases list page in `apps/web/app/(all)/[workspaceSlug]/releases/page.tsx` with filters (status, project, owner, target date) and version sort; hidden when the instance or workspace flag is off, and not shown to Guests (FR-003, FR-010)
- [ ] T042 [P] [US1] Create-release dialog in `apps/web/core/components/releases/create-release-modal.tsx` with name, version (≤40) and target date, using `@makeplane/propel` primitives (FR-001)
- [ ] T043 [P] [US1] Paste dialog in `apps/web/core/components/releases/paste-items-modal.tsx`: textarea, calls items resolve, lists resolved rows and unresolved values with reasons, adds the resolved rows, shows the 500 limit message (FR-006, FR-007)
- [ ] T044 [P] [US1] Work-item picker in `apps/web/core/components/releases/item-picker.tsx` using items search (member projects only) (FR-005)
- [ ] T045 [US1] Release editor shell in `apps/web/app/(all)/[workspaceSlug]/releases/[releaseId]/page.tsx` with item rows (identifier, title, state, assignees, labels), remove-item action, and paste and picker entry points (FR-009, FR-014)
- [ ] T046 [P] [US1] Editors panel in `apps/web/core/components/releases/editors-panel.tsx`: invite (Members and Admins only, no Guests), remove, transfer ownership (FR-004)
- [ ] T047 [US1] ReleaseStore actions for list, create, detail, items, paste, editors and transfer in `apps/web/store/release/release.store.ts` (depends on T028)
- [ ] T048 [US1] Add US1 UI strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: User Story 1 is fully functional and testable on its own (the MVP increment)

---

## Phase 4: User Story 2 - Write release notes from work items and the release editor (Priority: P1)

**Goal**: Each row shows a note or a draft; engineers write notes on the work item; editors can rewrite notes from the release editor, including items in projects they are not in; notes are grouped into sections; images can be added.

**Independent Test**: Add a work item with a description and no note; the row shows a draft marked *Draft from work item*. Edit the note from the editor and confirm the work item shows the same note and an activity entry. Add an image and confirm it displays in the release preview.

### Tests for User Story 2

- [ ] T049 [P] [US2] Unit tests in `apps/api/plane/tests/unit/release/test_drafts.py`: title only when no description; title plus first paragraph otherwise; truncated to 2,000 characters; draft never written to the work item (FR-015, US2 AS1 to AS2)
- [ ] T050 [P] [US2] Unit tests in `apps/api/plane/tests/unit/release/test_sections.py`: default map `feature` to New, `improvement` to Improved, `bug` to Fixed, no mapping to Other; a changed map applies to releases grouped afterwards (FR-017; US7 AS3)
- [ ] T051 [P] [US2] Contract tests in `apps/api/plane/tests/contract/release/test_notes.py`: note over 2,000 characters returns 400 `note_too_long`; non-owner non-editor 403; item not in release 404; an editor who is not a project member can save and the work item's `release_note` activity is written (FR-016; contracts/workspace-api.md note)

### Implementation for User Story 2

- [ ] T052 [US2] Implement `apps/api/plane/utils/release/drafts.py`: draft from `Issue.name` plus the first non-empty paragraph of `description_stripped`, truncated to 2,000 characters, returned with `draft: true` and `draft_source` `title` or `title_and_description`. Generated at read time only, with no AI (research R-05, FR-015). Cite data-model.md: `Issue.release_note_stripped` for the 2,000-character bound
- [ ] T053 [US2] Implement `apps/api/plane/utils/release/sections.py`: group items using `ChangelogSettings.section_map` (default `feature`→New, `improvement`→Improved, `bug`→Fixed, no label→Other); apply on add and when the map changes for later releases (FR-017, FR-018). Cite data-model.md: `ChangelogSettings.section_map`
- [ ] T054 [US2] Wire grouping into `apps/api/plane/app/views/release/item.py` add (T036): set `ReleaseItem.section` and `sort_order` on add. Cite data-model.md: `ReleaseItem.section`, `ReleaseItem.sort_order`
- [ ] T055 [US2] Add note validation in `apps/api/plane/app/serializers/release/note.py`: 2,000-character limit on plain text (`release_note_stripped`) with `note_too_long`; sanitize HTML with T017 before save. Cite data-model.md: `Issue.release_note_stripped`, `Issue.release_note_html` (FR-013)
- [ ] T056 [US2] Implement PATCH `{base}/{release_id}/items/{issue_id}/note/` in `apps/api/plane/app/views/release/item.py`: caller must be owner or editor of this release (no project membership needed, research R-04); item must be in the release (404); writes `Issue.release_note_html`, `release_note_stripped` and `release_note_updated_at`; creates `IssueActivity(field="release_note")` through the existing `issue_activities_task` path; writes `ReleaseActivity` `note_edited`. Returns `{issue_id, release_note_html, release_note_stripped, draft: false}` (FR-016, FR-025, research R-04)
- [ ] T057 [US2] Implement GET `{base}/{release_id}/items/` in `apps/api/plane/app/views/release/item.py`: rows with identifier, title, state, assignees, labels, note or draft (`draft`, `draft_source`), section, sort order, `is_unavailable` (deleted item or archived project), and audiences (FR-014, FR-015)
- [ ] T058 [US2] Implement PATCH `{base}/{release_id}/items/{issue_id}/` in `apps/api/plane/app/views/release/item.py` for `section_key` and `sort_order`; allowed in `draft`, `approved` and `scheduled`, refused in `in_review` as a decision (the approver reviews the content being approved). Writes `section_changed` (FR-018, FR-025)
- [ ] T059 [US2] Implement `apps/api/plane/app/views/release/section.py`: PATCH `{base}/{release_id}/sections/{section_key}/` (`display_name`, `intro`, `sort_order`; editors; `section_changed`) and POST `sections/reorder/` (`section_keys`; editors; all non-archived states) (FR-018)
- [ ] T060 [US2] Implement `apps/api/plane/app/views/release/asset.py`: POST `{base}/{release_id}/assets/` accepts multipart upload or pasted image, checks type with T018 (PNG, JPEG, GIF, WebP only; 415 `unsupported_image_type`), enforces `RELEASE_IMAGE_MAX_BYTES`, stores a `FileAsset` with `entity_type="release_note"`, returns 201 `{asset_url}` (FR-019, research R-08)
- [ ] T061 [US2] Add `release_note_html`, `release_note_stripped` and `release_note_updated_at` to the work-item serializer and detail view in `apps/api/plane/app/serializers/issue.py` and the issue detail view, so anyone who can edit the work item can edit the note (FR-013). Enforce the T055 limit on this path too. Cite data-model.md: `Issue.release_note_html`, `Issue.release_note_stripped`
- [ ] T062 [US2] Register US2 routes (note, rows, sections, assets, item PATCH) in `apps/api/plane/app/urls/release.py` (depends on T056 to T060)
- [ ] T063 [P] [US2] Add the *Release note* rich-text field under the description in the work-item detail and peek views in `apps/web/core/components/issues/` using `@plane/editor` (FR-013)
- [ ] T064 [P] [US2] Release editor item row in `apps/web/core/components/releases/item-row.tsx` showing identifier, title, state, assignees, labels, note, and the *Draft from work item* badge when `draft` is true (FR-014, FR-015)
- [ ] T065 [US2] Note editor in `apps/web/core/components/releases/note-editor.tsx`: rich text via `@plane/editor`, save through the note endpoint, shows the 2,000-character error, and inserts images by upload, paste or link (FR-016, FR-019)
- [ ] T066 [US2] Section editor in `apps/web/core/components/releases/section-editor.tsx`: groups rows by section, moves items between sections, reorders items and sections, and edits each section's intro (FR-018)
- [ ] T067 [US2] ReleaseStore actions for rows, note save, section and item moves, asset upload in `apps/web/store/release/release.store.ts`
- [ ] T068 [US2] Add US2 UI strings (draft badge, note limit, section labels) to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Review, schedule and publish a release (Priority: P1)

**Goal**: Major and minor releases go through review when approval is on; patch releases can be published immediately; a release can be scheduled and is published within one minute of its time with a frozen snapshot, images copied, cache bumped and `release.published` sent once per version.

**Independent Test**: Create a minor release, submit it, approve as a different user, schedule it two minutes ahead, confirm it is invisible to anonymous readers before that time and visible within one minute after. Publish a patch release from draft with no approval.

### Tests for User Story 3

- [ ] T069 [P] [US3] Unit tests in `apps/api/plane/tests/unit/release/test_transitions.py`: each allowed transition; submit only for major or minor with approval on; approve refused to the owner (FR-022); send back needs a comment; patch skips review; approval off skips review; past `publish_at` publishes immediately; two concurrent approvals record once; edits while approved keep approval (FR-021 to FR-027)
- [ ] T070 [P] [US3] Contract tests in `apps/api/plane/tests/contract/release/test_transitions.py`: 403 for wrong role; 409 `invalid_transition`; 422 `approval_required` for major or minor published from draft with approval on; 400 `invalid_schedule` for bad timezone (contracts/workspace-api.md Transitions)
- [ ] T071 [P] [US3] Publish worker tests in `apps/api/plane/tests/unit/bg_tasks/test_release_publish.py`: scheduled release published within one tick; a retried publish creates one `ReleasePublication`; `webhook_sent_at` set once (FR-026, FR-028, spec US3 AS7; research R-07)
- [ ] T072 [P] [US3] Image guard tests in `apps/api/plane/tests/unit/release/test_image_guard_fetch.py`: private address refused unless the host is in `internal_image_hosts`; more than 5 redirects refused; each redirect hop re-checked; 30-second timeout; 10 MB cap; non-image refused; failure written to the publish log (FR-033 to FR-035)

### Implementation for User Story 3

- [ ] T073 [US3] Implement `apps/api/plane/utils/release/transitions.py`: single owner of status changes for `submit`, `approve`, `send_back`, `schedule`, `unschedule`, `publish` and `archive`, following the state table in data-model.md. Runs in `transaction.atomic()` with `select_for_update()` on the release row. Patch detection and `require_approval` drive the rules. Keeps `approved_by` and `approved_at` through later edits. Writes `submitted`, `approved`, `sent_back`, `scheduled`, `unscheduled`, `published`, `archived`. Cite data-model.md: `Release.status`, `Release.publish_at`, `Release.approved_by` (FR-020 to FR-027, FR-063; research R-06)
- [ ] T074 [US3] Implement `apps/api/plane/utils/release/snapshot.py`: freeze public content at publish time (sections, items with note HTML sanitized by T017, copied image URLs, audiences kept for per-surface filtering) into `ReleasePublication.snapshot`; `version_number` is previous plus 1. Cite data-model.md: `ReleasePublication.snapshot`, `ReleasePublication.version_number` (FR-029)
- [ ] T075 [US3] Extend `apps/api/plane/utils/release/image_guard.py` with fetch: resolve host; allow private addresses only for hosts or CIDR ranges in `ChangelogSettings.internal_image_hosts`; otherwise refuse loopback, link-local and private addresses; `requests` with `allow_redirects=False`, follow up to 5 hops re-checking each; 30-second total timeout; stream and abort past `RELEASE_IMAGE_MAX_BYTES`. Cite data-model.md: `ChangelogSettings.internal_image_hosts` (FR-033, FR-034, research R-08)
- [ ] T076 [US3] Implement `apps/api/plane/bgtasks/release_image_task.py`: for each `img` source not already in Plane storage, copy via T075 and T018, store as `FileAsset`, rewrite the source, create `ReleaseImageAsset`. On failure keep the original link and write `ReleasePublishLog` with `source_url`, `http_status` or reason, and `response_preview` (first 200 bytes decoded with `errors="replace"`). Cite data-model.md: `ReleasePublishLog.source_url`, `ReleasePublishLog.response_preview` (FR-032, FR-035)
- [ ] T077 [US3] Implement `apps/api/plane/bgtasks/release_publish_task.py`: beat task `publish_due_releases` selects `status=scheduled` and `publish_at <= now()` with `select_for_update(skip_locked=True)`; `publish_release(release_id, actor_id)` creates `ReleasePublication` (unique per release and version), runs image copy, snapshot, cache bump, then webhook, with `emails_started_at`, `webhook_sent_at` and `page_cache_bumped_at` each set atomically. Gated by T019. Writes `ReleasePublishLog` steps `image_copy`, `snapshot`, `cache`, `webhook`. Cite data-model.md: `ReleasePublishLog.step` (≤40), `ReleasePublishLog.level` (≤10) (FR-026, FR-028, research R-07)
- [ ] T078 [US3] Register the beat entry in `apps/api/plane/celery.py`: `publish_due_releases` every `RELEASE_PUBLISH_INTERVAL_SECONDS` (default 60) (FR-026, FR-068)
- [ ] T079 [US3] Add `release.published` to `MODEL_MAPPER` and `SERIALIZER_MAPPER` in `apps/api/plane/bgtasks/webhook_task.py`; implement `apps/api/plane/bgtasks/release_webhook_task.py` that dispatches via `webhook_send_task` once per publication, guarded by `webhook_sent_at` (FR-028, research R-07)
- [ ] T080 [US3] Bump the changelog version through `apps/api/plane/utils/release/cache.py` on publish, edit of a published release, archive and settings change, recording `page_cache_bumped_at` (FR-071, research R-10)
- [ ] T081 [US3] Implement the transition endpoint `apps/api/plane/app/views/release/transition.py`: POST `{base}/{release_id}/transitions/` with discriminated `action` body (`submit`, `approve`, `send_back` with comment ≤2,000, `schedule` with `publish_at` and `timezone`, `unschedule`, `publish`); responses 200, 403, 409 `invalid_transition`, 422 `approval_required`, 400 `invalid_schedule`; a past `publish_at` publishes now (contracts/workspace-api.md Transitions; FR-021, FR-022, FR-024, FR-026, FR-027)
- [ ] T082 [US3] Implement archive: POST `{base}/{release_id}/archive/` (owner or admin only, cancels any schedule, removes from public surfaces; 200 detail; 403 otherwise) in `apps/api/plane/app/views/release/transition.py` (FR-012, FR-063)
- [ ] T083 [US3] Implement the publish-log endpoint GET `{base}/{release_id}/publish-log/` in `apps/api/plane/app/views/release/activity.py`: owner, editors and workspace admins only (403 otherwise); returns the latest publication's `ReleasePublishLog` rows (FR-036)
- [ ] T084 [US3] Apply the edit rules for published releases: name and version edits take effect immediately with no email and no new publication; note, section and item edits re-render at the next publish (FR-011, FR-030). Implement in `apps/api/plane/app/views/release/release.py` and `snapshot.py`
- [ ] T085 [US3] Register US3 routes (transitions, archive, publish-log) in `apps/api/plane/app/urls/release.py` (depends on T081 to T083)
- [ ] T086 [P] [US3] Transition controls in `apps/web/core/components/releases/transition-controls.tsx`: submit, approve, send back with comment, schedule with date, time and timezone picker, unschedule, publish now; actions hidden when the role or status does not allow them (FR-021 to FR-027)
- [ ] T087 [P] [US3] Activity panel `apps/web/core/components/releases/activity-panel.tsx` (cursor paging) and publish-log panel `apps/web/core/components/releases/publish-log-panel.tsx` (owner, editors and admins only) (FR-036, FR-065)
- [ ] T088 [US3] ReleaseStore actions for transitions, archive, activity and publish log in `apps/web/store/release/release.store.ts`
- [ ] T089 [US3] Add archive confirmation UI for owner and admin in the release editor (`apps/web/core/components/releases/archive-release-modal.tsx`) (FR-012)
- [ ] T090 [US3] Add US3 UI strings (transitions, schedule, publish log) to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: User Stories 1 to 3 work independently. Releases can be built, noted, reviewed and published internally.

---

## Phase 6: User Story 4 - Public changelog page, release pages and feed (Priority: P2)

**Goal**: Anonymous readers can open the changelog page, release pages and an RSS or Atom feed of the 50 latest published releases, all in the workspace's branding.

**Independent Test**: Publish two releases with the changelog on. Open the page, a release page and the feed signed out. Verify order, sections, images, branding and the 50-item limit. Archive one and confirm its page returns not found and it is absent from the page and feed.

### Tests for User Story 4

- [ ] T091 [P] [US4] Contract tests in `apps/api/plane/tests/contract/release/test_public_changelog.py`: newest first; 404 when changelog or Releases off; scheduled release absent entirely; archived 404 and absent; `Cache-Control: public, s-maxage=60` on anonymous responses (contracts/public-api.md; FR-039, FR-043)
- [ ] T092 [P] [US4] Feed tests in `apps/api/plane/tests/unit/release/test_feed.py`: 50 most recent published releases; RSS 2.0 and Atom output; `pubDate` or `updated` equals the latest `published_at`; notes sanitized; scheduled releases absent (FR-041, FR-042)

### Implementation for User Story 4

- [ ] T093 [US4] Implement GET `/api/public/workspaces/{slug}/changelog/` in `apps/api/plane/space/views/changelog.py` (`AllowAny`): cursor, limit default 20 max 50; branding object; published releases newest first; sections, items, note HTML from the snapshot, images, reaction totals; name and version from the live `Release` row; uses `visibility.py` (FR-011, FR-039, FR-040)
- [ ] T094 [US4] Implement GET `/api/public/workspaces/{slug}/changelog/releases/{version_slug}/` in `apps/api/plane/space/views/changelog.py`: 404 for unpublished, archived, scheduled-not-due, fully targeted, changelog off or malformed slug (FR-012, FR-031, FR-038)
- [ ] T095 [US4] Implement `apps/api/plane/utils/release/feed.py` generating RSS 2.0 or Atom: the 50 most recent published releases, newest first, full untargeted notes sanitized with T017. Cite data-model.md: `ReleasePublication.published_at` (FR-041, FR-042)
- [ ] T096 [US4] Implement GET `/api/public/workspaces/{slug}/changelog/feed.xml` in `apps/api/plane/space/views/changelog.py` with `format=rss|atom` and `Accept` handling, content types `application/rss+xml; charset=utf-8` or `application/atom+xml; charset=utf-8`, `Cache-Control: public, s-maxage=60` (FR-041)
- [ ] T097 [US4] Cache rendered public JSON under the version key in `apps/api/plane/utils/release/cache.py`, and serve the changelog page and feed from it (SC-005, research R-10)
- [ ] T098 [US4] Create `apps/api/plane/space/urls/changelog.py` and include it from `apps/api/plane/space/urls/__init__.py`
- [ ] T099 [P] [US4] Add static routes `/:workspaceSlug/changelog`, `/:workspaceSlug/changelog/:versionSlug` and `/:workspaceSlug/changelog/feed.xml` in `apps/space/app/routes.ts` (static segment ranks above `:projectId`; research R-10)
- [ ] T100 [P] [US4] Changelog list page `apps/space/app/[workspaceSlug]/changelog/page.tsx` (SSR, calls the public API, branding header, sections, images, reaction counts) (FR-039, FR-069)
- [ ] T101 [P] [US4] Release page `apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx` (version, date, sections, notes; 404 handling)
- [ ] T102 [P] [US4] Feed resource route `apps/space/app/[workspaceSlug]/changelog/feed.xml.ts` proxying the API feed with the content type set (FR-041)
- [ ] T103 [US4] Presentational components in `apps/space/app/[workspaceSlug]/changelog/components/` (entry, section, branding header) (depends on T100 and T101)

**Checkpoint**: Public changelog works for anonymous readers

---

## Phase 7: User Story 5 - Preview unpublished releases on the public pages (Priority: P2)

**Goal**: A signed-in Member or Admin sees the unpublished releases they can open, with a Preview ribbon, on the changelog page and release pages. Anonymous readers and Guests never see them, and preview content is never shared.

**Independent Test**: As a signed-in Member with a draft release, open the changelog and see the draft with a Preview ribbon. Sign out and reload and the draft is gone. As a Guest, the draft is not shown.

### Tests for User Story 5

- [ ] T104 [P] [US5] Contract tests in `apps/api/plane/tests/contract/release/test_preview.py`: Member sees draft with `preview: true` and `Cache-Control: private, no-store` with `Vary: Cookie`; anonymous and Guest do not see it; preview payload never written to the shared cache (FR-044, FR-045)

### Implementation for User Story 5

- [ ] T105 [US5] Add optional session authentication to the public changelog views in `apps/api/plane/space/views/changelog.py` (keep `AllowAny`): a signed-in Member or Admin who can open the release gets unpublished releases with `preview: true`; Guests get none (FR-044)
- [ ] T106 [US5] Return `private, no-store` with `Vary: Cookie` for any response that contains preview content; bypass the Redis cache for preview payloads in `apps/api/plane/utils/release/cache.py` (FR-045, FR-070)
- [ ] T107 [US5] Preview ribbon component in `apps/space/app/[workspaceSlug]/changelog/components/preview-ribbon.tsx`; SSR forwards the session cookie to the API when present (FR-044)

**Checkpoint**: Preview works for members, and public responses are unaffected

---

## Phase 8: User Story 6 - Email updates to subscribers (Priority: P2)

**Goal**: A reader subscribes with an email, confirms it within 48 hours, and receives exactly one email per published release, without targeted content, with a one-click unsubscribe link. Sends run in batches of at most 500.

**Independent Test**: Subscribe with a test address, confirm, publish a release with one targeted section, and check the email holds only untargeted notes and a working unsubscribe link. Unsubscribe, then confirm the next publish sends nothing.

### Tests for User Story 6

- [ ] T108 [P] [US6] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_release_email.py`: batches of at most 500; one email per subscriber per publication; targeted content removed; unsubscribed skipped; nothing sent when Releases is off (FR-047 to FR-049; research R-14)
- [ ] T109 [P] [US6] Contract tests in `apps/api/plane/tests/contract/release/test_subscriptions.py`: subscribe always 202 with the same body; duplicate subscribe creates no row; confirm within 48 h; expired gives 410 with `can_resend`; unsubscribe by GET and POST returns 200 (contracts/public-api.md; FR-046, FR-048)

### Implementation for User Story 6

- [ ] T110 [US6] Implement subscribe, confirm and unsubscribe in `apps/api/plane/space/views/changelog.py`: subscribe returns 202 uniformly; tokens are random and stored as SHA-256 hashes (`confirm_token_hash`, `unsubscribe_token_hash`); `confirm_expires_at` is created plus 48 hours; uses the repo's throttle classes; `no-store`. Cite data-model.md: `Subscriber.email`, `Subscriber.confirm_token_hash`, `Subscriber.unsubscribe_token_hash`, `Subscriber.confirm_expires_at` (FR-046, FR-048, research R-14)
- [ ] T111 [US6] Implement `apps/api/plane/bgtasks/release_email_task.py` confirmation send: one email with a single-use confirmation link (FR-046)
- [ ] T112 [US6] Implement publish fan-out in `apps/api/plane/bgtasks/release_email_task.py`: set `emails_started_at` atomically; split confirmed, not-unsubscribed subscribers into batches of at most 500 (FR-049); one Celery task per batch; render from the snapshot with targeted content removed (FR-040, FR-047); one-click unsubscribe link and `List-Unsubscribe` headers (FR-048; contracts/public-api.md RFC 8058). Cite data-model.md: `ReleasePublication.emails_started_at`
- [ ] T113 [US6] Queue the email fan-out from `publish_release` in `apps/api/plane/bgtasks/release_publish_task.py` (T077), once per publication, gated by T019 (FR-028, FR-067)
- [ ] T114 [US6] Add subscriber admin endpoints in `apps/api/plane/app/views/release/settings.py`: GET `changelog/subscribers/` and DELETE `changelog/subscribers/{subscriber_id}/` (admin only; hard delete on request, Assumptions)
- [ ] T115 [US6] Add the unsubscribe and confirm endpoint routes in `apps/api/plane/space/urls/changelog.py` (depends on T110)
- [ ] T116 [P] [US6] Subscribe form in `apps/space/app/[workspaceSlug]/changelog/components/subscribe-form.tsx`: shows "check your email" for every outcome, and a resend prompt on expiry (FR-046)
- [ ] T117 [P] [US6] Confirm and unsubscribe routes `apps/space/app/[workspaceSlug]/changelog/subscribe/confirm/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/unsubscribe/page.tsx`, which call the public API (FR-048)

**Checkpoint**: Subscribers receive one email per release

---

## Phase 9: User Story 7 - Workspace changelog settings and approvers (Priority: P2)

**Goal**: Admins turn the changelog on, set branding, section map, approvers, approval requirement, feedback project and internal image hosts. Members see settings read-only.

**Independent Test**: As an admin, enable the changelog, set a title and accent colour, add an approver and an internal host, and confirm the changes show on the page. As a Member, confirm the settings are read-only.

### Tests for User Story 7

- [ ] T118 [P] [US7] Contract tests in `apps/api/plane/tests/contract/release/test_settings.py`: Member GET allowed and PATCH 403; Guest 403; `identity_secret` not in the GET response; invalid accent colour 400; enabling generates `widget_key` and `identity_secret`; changing `section_map` bumps the changelog version (contracts/workspace-api.md Settings)

### Implementation for User Story 7

- [ ] T119 [US7] Implement `apps/api/plane/app/serializers/release/settings.py` with validation: `accent_color` must be `#RRGGBB`; `internal_image_hosts` must be hostnames or CIDR ranges; `section_map` must be an ordered list of `{label_name, section_key, display_name}`; `approver_ids` must be Members or Admins; `feedback_project_id` must belong to the workspace. Cite data-model.md: `ChangelogSettings.accent_color`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.section_map`, `ChangelogSettings.approvers` (FR-037, FR-064)
- [ ] T120 [US7] Implement `apps/api/plane/app/views/release/settings.py`: GET settings (Members and Admins read, Guests 403; includes `feedback_project_warning`, excludes `identity_secret`); PATCH admin only with fields `is_enabled`, `title`, `logo_url`, `accent_color`, `back_link_url`, `section_map`, `require_approval`, `approver_ids`, `feedback_project_id`, `internal_image_hosts`. Enabling calls T020; a `section_map` change bumps the version (FR-020, FR-037, FR-058, FR-064; US7 AS1 to AS5)
- [ ] T121 [US7] Register the settings routes in `apps/api/plane/app/urls/release.py`
- [ ] T122 [P] [US7] Settings page `apps/web/app/(all)/[workspaceSlug]/settings/changelog/page.tsx`: admins edit; Members see read-only; covers on or off, title, logo, accent colour, back link, section map, approvers, approval requirement, feedback project (with warning), internal image hosts (FR-037, FR-058, FR-064)
- [ ] T123 [P] [US7] Changelog settings store in `apps/web/store/release/changelog-settings.store.ts` (MobX, AGENTS.md)
- [ ] T124 [US7] Subscriber list and delete in the settings page (`apps/web/core/components/releases/subscribers-panel.tsx`) (depends on T114)
- [ ] T125 [US7] Show the release section and changelog settings only when the instance and workspace flags are on, using the instance endpoint from T027 (FR-067)

**Checkpoint**: Admins can configure the changelog without touching code

---

## Phase 10: User Story 8 - In-app "What's new" widget (Priority: P3)

**Goal**: A customer pastes one embed snippet. The widget shows a badge, unread count and the latest 20 entries. Identified readers (signed identity tokens) see targeted entries, react with one emoji and send feedback that becomes an intake item.

**Independent Test**: Paste the snippet on a test page; the badge and panel show up to 20 entries. Mint a token with audience `enterprise`, identify the reader, and see the targeted section. React and send feedback, then confirm an intake item in the feedback project.

### Tests for User Story 8

- [ ] T126 [P] [US8] Unit tests in `apps/api/plane/tests/unit/release/test_identity.py`: valid token accepted; expired, tampered, wrong secret, `alg: none`, missing required claims, and more than 24 hours to expiry all treated as anonymous; unknown audience keys ignored; latest valid token's audiences only (FR-053; research R-11)
- [ ] T127 [P] [US8] Contract tests in `apps/api/plane/tests/contract/release/test_widget.py`: missing or wrong key 401 `invalid_widget_key`; regenerated key fails at once; anonymous reaction and feedback 403 `identity_required`; identified reaction replaces the previous one; feedback without a project 503 `feedback_unavailable`; feedback creates the intake item with the required title (contracts/widget-api.md; FR-050 to FR-058)
- [ ] T128 [P] [US8] Vitest tests in `packages/changelog-widget/src/__tests__/` for the API client, badge count and panel rendering, and error states

### Implementation for User Story 8

- [ ] T129 [US8] Implement `apps/api/plane/utils/release/identity.py`: PyJWT verification with `algorithms=["HS256"]` only, using `ChangelogSettings.identity_secret` read on each request; requires `sub`, `email`, `iat`, `exp`; `exp` must be at most `iat + 86400`; `iat` at most 60 seconds in the future; returns `aud_keys` filtered to existing `Audience` keys; malformed or invalid tokens become anonymous with a log category (FR-053, FR-054; research R-11)
- [ ] T130 [US8] Implement `apps/api/plane/space/views/widget.py` with key auth on `X-Changelog-Widget-Key`, slug must match the key's workspace (404 on mismatch), invalid key 401 (FR-052)
- [ ] T131 [US8] Add GET `/api/public/widget/{slug}/entries/` to `apps/api/plane/space/views/widget.py`: latest 20 visible entries (anonymous untargeted; identified adds audiences), `unread_count` for identified readers only, `can_react`, `can_feedback`, `reactions` with `mine`; cache rules (FR-051, FR-055; contracts/widget-api.md)
- [ ] T132 [US8] Add POST and DELETE `/api/public/widget/{slug}/entries/{release_id}/reaction/` to `apps/api/plane/space/views/widget.py`: identified only; one emoji from an allow-list stored in `ReleaseReaction.emoji`; a new reaction replaces the reader's previous one on that entry; 404 when the entry is not visible to the reader (FR-056). Cite data-model.md: `ReleaseReaction.emoji`, `ReleaseReaction.reader_external_id`
- [ ] T133 [US8] Add POST `/api/public/widget/{slug}/entries/{release_id}/feedback/` to `apps/api/plane/space/views/widget.py`: identified only; creates `Issue` and `IntakeIssue` in the feedback project's default intake with `source="RELEASE_FEEDBACK"`, `source_email`, `extra`; title `Feedback on <release> — <entry>`; `ReleaseFeedback` row; 503 `feedback_unavailable` with no feedback project; rate limited per reader and per workspace (FR-057, FR-058, research R-13). Cite data-model.md: `ReleaseFeedback.entry_id` (≤64), `ReleaseFeedback.reader_email`, `ReleaseFeedback.reader_name` (≤255), `ReleaseFeedback.intake_issue`
- [ ] T134 [US8] Register widget routes in `apps/api/plane/space/urls/__init__.py` (or `apps/api/plane/space/urls/changelog.py`)
- [ ] T135 [US8] Scaffold `packages/changelog-widget/` with `package.json` (`workspace:*` and `catalog:`), `tsconfig.json` (strict), `tsdown.config.ts` (single IIFE `changelog-widget.js`), `src/index.ts` exposing `window.PlaneChangelog` with `identify`, `clearIdentity` and data-attribute bootstrap (contracts/widget-api.md Embed snippet; research R-16)
- [ ] T136 [P] [US8] Widget API client `packages/changelog-widget/src/api.ts`: key header, optional `Authorization: Bearer` identity token, handles 401, 403, 404, 429 states (contracts/widget-api.md widget error states)
- [ ] T137 [P] [US8] Widget render `packages/changelog-widget/src/render.ts`: badge with unread count, panel of up to 20 entries, Shadow DOM styles, follows the host light or dark preference, feedback and reaction controls hidden when not allowed (FR-051)
- [ ] T138 [US8] Build step to copy `changelog-widget.js` into `apps/space/public/` (research R-16, plan.md)
- [ ] T139 [US8] Widget section in the settings page `apps/web/app/(all)/[workspaceSlug]/settings/changelog/`: shows the embed snippet with the workspace and public widget key; regenerate widget key; view and regenerate identity secret (admin only, `no-store`) (FR-050, FR-054)
- [ ] T140 [US8] Add the identity and widget API endpoints for widget key regeneration and identity-secret view and regeneration in `apps/api/plane/app/views/release/settings.py` (POST `changelog/widget-key/regenerate/`, GET and POST `changelog/identity-secret/`; admin only; old key and old tokens stop working at once) (FR-050, FR-054)

**Checkpoint**: The widget works for anonymous and identified readers

---

## Phase 11: User Story 9 - Audiences for targeted content (Priority: P3)

**Goal**: Admins define audiences. Owners and editors target a release, section or item. Targeted content appears only in the widget, and only to identified readers with the audience.

**Independent Test**: Define audience `enterprise`, target a section to it, then check the changelog page, feed, subscriber email and widget for anonymous and identified readers with and without the audience.

### Tests for User Story 9

- [ ] T141 [P] [US9] Contract tests in `apps/api/plane/tests/contract/release/test_audiences.py`: admin-only CRUD; `key` unique per workspace; deleting an audience removes it from every target; targeted section absent for anonymous page, feed and email (SC-006; contracts/workspace-api.md audiences)

### Implementation for User Story 9

- [ ] T142 [US9] Implement audience endpoints `GET|POST changelog/audiences/` and `PATCH|DELETE changelog/audiences/{audience_id}/` in `apps/api/plane/app/views/release/settings.py` (admin only). Cite data-model.md: `Audience.key`, `Audience.name` (FR-059)
- [ ] T143 [US9] Add audience targets to the release PATCH (`audiences`), section PATCH (`audiences`) and item PATCH (`audiences`) in `apps/api/plane/app/views/release/release.py`, `section.py` and `item.py`; owners and editors only; `audiences_changed` activity (FR-060)
- [ ] T144 [US9] Apply the audience filter in `apps/api/plane/utils/release/visibility.py` to every surface: changelog page, release page, feed, subscriber email and widget entries; a targeted section or item is removed, not blanked (FR-040, FR-061, SC-006; spec US9 AS2 to AS4)
- [ ] T145 [US9] Handle a release whose sections are all targeted: list it with empty sections for the reader, and omit it from the widget for that reader (spec US9 AS5; contracts/public-api.md)
- [ ] T146 [US9] Mark targeted sections in the preview output (`apps/api/plane/space/views/changelog.py`) (spec US9 AS1)
- [ ] T147 [P] [US9] Audience picker in `apps/web/core/components/releases/audience-picker.tsx` for release, section and item in the release editor (FR-060)
- [ ] T148 [P] [US9] Audience management in the settings page (`apps/web/core/components/releases/audiences-panel.tsx`) (FR-059)

**Checkpoint**: Targeted content reaches only the right readers on every surface

---

## Phase 12: User Story 10 - Create and update releases through the public API for CI pipelines (Priority: P3)

**Goal**: A CI pipeline with an existing API key creates releases, adds items by identifier and sets the version, under the same permission rules as the app.

**Independent Test**: With a Member's API key, create a release, add 10 items by identifier and read the list back. With a Guest's key, confirm creation is refused.

### Tests for User Story 10

- [ ] T149 [P] [US10] Contract tests in `apps/api/plane/tests/contract/release/test_ci_api.py`: Member key creates a release and adds 10 items; Guest key 403; more than 500 identifiers 400 `too_many_values`; activity names the key's user with `via_api_key=true` (contracts/workspace-api.md, FR-066)

### Implementation for User Story 10

- [ ] T150 [US10] Create `apps/api/plane/api/views/release.py` with `APIKeyAuthentication` (`apps/api/plane/api/middleware/api_authentication.py`) that reuses the services, serializers and permission checks from US1 to US3 for release create, read, patch, items resolve, add, remove, transitions and archive under `/api/v1/workspaces/{slug}/releases/` (FR-066; research R-15)
- [ ] T151 [US10] Create `apps/api/plane/api/urls/release.py` and include it from the `/api/v1` URL configuration (depends on T150)
- [ ] T152 [US10] Ensure every CI write records the key's user as actor and `via_api_key=true` in `ReleaseActivity` through `apps/api/plane/utils/release/activity.py` (FR-066, FR-065)

**Checkpoint**: All user stories are complete and independently testable

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Translations, rollout checks, validation and repo gates

- [ ] T153 [P] Translate the `releases` and `changelog` namespaces into every locale in `packages/i18n/src/locales/*/` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check` (AGENTS.md Translations)
- [ ] T154 [P] Verify the copyright header on every new `.py`, `.ts` and `.tsx` file, following `COPYRIGHT_CHECK.md` and the `COPYRIGHT.txt` header
- [ ] T155 [P] Feature-off tests: with `RELEASES_ENABLED=0` or the workspace flag off, every Releases route, changelog page, feed, widget route returns 404 and no email or webhook is sent (FR-067)
- [ ] T156 Run `cd apps/api && uv run ruff check .` and `pnpm check` (format, lint, types), and fix all findings
- [ ] T157 Confirm the migration check: the lockfile matches the migration graph (`migration-check.yml`), and `pyproject.toml` and `uv.lock` are unchanged because no Python dependency is added
- [ ] T158 Run the Docker test suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` (or `run --rm api-tests pytest -m unit` for a subset) and fix failures (`apps/api/tests/RUNNING_TESTS.md`)
- [ ] T159 Walk through `quickstart.md`, mark each acceptance scenario as covered by a test or manual check, and record any gap in the Notes section
- [ ] T160 Measure SC-004 and SC-005 locally: changelog page and widget entries p95 with a warm cache, and record results in `specs/001-releases-changelog/quickstart.md`
- [ ] T161 Update `contracts/workspace-api.md` with the added picker-search endpoint (T038), the 409 `published` code for item removal (T037), and `contracts/public-api.md` with any added errors, so the contracts match the code

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; starts immediately
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phase 3 to 12)**: All depend on Foundational. Work in priority order (P1, then P2, then P3) for a single developer. With a team, the stories can run in parallel after Phase 2, with the cross-story notes below
- **Polish (Final Phase)**: Depends on the stories you ship

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories. MVP
- **US2 (P1)**: Starts after Phase 2. Extends the US1 item add (T036 to T054) and rows (T057). Can be built alongside US1 once T036 is merged
- **US3 (P1)**: Starts after Phase 2 and needs US2 notes and sections for the snapshot (T074). Publish is the first end-to-end user value
- **US4 (P2)**: Needs US3 publication snapshot (T074) and cache (T097)
- **US5 (P2)**: Needs US4 public endpoints (T093, T094)
- **US6 (P2)**: Needs US3 publish worker (T077) and the snapshot
- **US7 (P2)**: Needs Foundational settings model (T006, T020). Approval settings are used by US3 transitions (T073); the settings UI and endpoints do not block US3
- **US8 (P3)**: Needs US4 entries (T093), US7 settings (T120) and US9 visibility (T144) for targeted entries
- **US9 (P3)**: Needs US1 and US2 targets and US4 public surfaces; the visibility filter (T144) is also used by US4, US6 and US8
- **US10 (P3)**: Needs US1 to US3 services

### Within Each User Story

- Tests are written first and must fail before the implementation
- Models before services; services before endpoints; endpoints before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup tasks T002, T003 and T004 can run in parallel
- Foundational tasks T015 to T026 are in different files and can run in parallel
- Within a story, tasks marked [P] touch different files
- Frontend tasks in `apps/web` and `apps/space` can run in parallel with backend tasks once the API contract for the story is fixed

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Unit tests for the paste resolver in apps/api/plane/tests/unit/release/test_paste.py"
Task: "Contract tests in apps/api/plane/tests/contract/release/test_releases_crud.py"

# Frontend pieces together once the endpoints exist:
Task: "Releases list page in apps/web/app/(all)/[workspaceSlug]/releases/page.tsx"
Task: "Create-release dialog in apps/web/core/components/releases/create-release-modal.tsx"
Task: "Paste dialog in apps/web/core/components/releases/paste-items-modal.tsx"
Task: "Work-item picker in apps/web/core/components/releases/item-picker.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the US1 independent test and the paste scenario (46 items, one unknown)
5. Demo or deliver internally behind `RELEASES_ENABLED`

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1 (+ US2): assemble and write notes; internal MVP
3. US3: review, schedule and publish; the P1 band is complete and shippable behind the flags
4. US4 + US5 + US6 + US7: public changelog, preview, email, settings (P2 band)
5. US8 + US9 + US10: widget, audiences, CI API (P3 band)
6. Each band adds value without breaking the previous one

---

## Notes

### Decisions made without a reviewer (to be confirmed)

- **Tests included** (T029 to T072 and others): AGENTS.md requires unit tests for all features and research R-19 defines them, although spec.md does not explicitly ask for TDD.
- **Picker search endpoint** (T038) and **409 `published` on item removal** (T037) were not in contracts/workspace-api.md; added and recorded in T161.
- **Helper modules** `gate.py`, `settings.py`, `activity.py`, `feed.py` (T002, T019 to T021, T095) and `plane/app/permissions/release.py` (T022) are not in the plan.md tree; added to hold shared logic used across stories. The existing permission module is `apps/api/plane/app/permissions/workspace.py` (the `utils/permissions` copy is not used).
- **Items in `in_review` cannot be edited** (T058): the approver reviews the content they approve. Edits there go through send-back.
- **Paste scope** follows research R-03: workspace-wide resolution, identifier and title only. The security owner must confirm (spec Assumptions).
- **Feed** shows published releases only (spec FR-042).
- **Migration** is a single `0126_releases_changelog` (plan.md).

### Open items to resolve during implementation

- `ChangelogSettings.paste_excludes_private_projects` is created by the migration but not read (reserved, R-03).
- Preview ribbon and the Member-only preview depend on the session cookie reaching the space SSR (T107). Verify on a staging host.

---

## Summary Counts

Total tasks: 161 (Setup 4, Foundational 24, Polish 9, user stories 124). Per user story: US1 = 20, US2 = 20, US3 = 22, US4 = 13, US5 = 4, US6 = 10, US7 = 8, US8 = 15, US9 = 8, US10 = 4. Parallelizable tasks ([P]): 59.
