---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec has no explicit TDD request, but `AGENTS.md` ("All features require unit tests") is the binding project rule. The plan (gate G1) and its Project Structure name every test module. Backend tests use pytest in the Docker stack (`docker-compose-test.yml`), and service tests use vitest in `packages/services`. The web and space apps have no unit runner (research R18), so their behaviour is covered by the backend tests and by quickstart.md.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment. Phases follow the plan's delivery order: the P1 stories (US1, US2, US3, US5) come first, then the P2 stories (US8, US4, US6), then the P3 story (US7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names exact file paths. Every new `.py`/`.ts`/`.tsx` file MUST start with the `COPYRIGHT.txt` header (AGENTS.md, plan gate G9). This rule is not repeated in each task.

## Path Conventions

Plane monorepo (plan.md → Project Structure):

- Backend: `apps/api/plane/…` (models `db/models/`, in-app API `app/`, public API `space/`, API-key API `api/`, domain logic `utils/releases/`, tasks `bgtasks/`, tests `tests/{unit,contract}/`)
- Web app: `apps/web/…`; Space: `apps/space/…`; Admin: `apps/admin/…`
- Shared: `packages/types`, `packages/services`, `packages/constants`, `packages/i18n`

Field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md → Entity.field` and do not restate them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration keys, shared constants, types and i18n scaffolding used by every story

- [ ] T001 Add instance configuration keys `ENABLE_RELEASES` (env default `"1"`), `RELEASES_WORKSPACE_ALLOWLIST` (default empty), `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` (env default `"1"`) and `CHANGELOG_IMAGE_MAX_BYTES` (default `10485760`) in apps/api/plane/utils/instance_config_variables/core.py (research R16)
- [ ] T002 [P] Create release constants (statuses, workflow action names, emoji allowlist of 8 emoji, paste limit 500, release note limit 2,000, widget entries limit 20, feed size 50, reserved version slugs from research R2) in packages/constants/src/release.ts and export it from packages/constants/src/index.ts
- [ ] T003 [P] Create TypeScript types for Release, ReleaseDetail, ReleaseItem, ReleaseSection, ReleaseActivity, ReleasePublishLog, ChangelogSettings, ChangelogAudience, ChangelogApprover, ChangelogInternalImageHost, ChangelogSubscriber and the public payloads (page, release, widget entries, preview) matching contracts/app-api.md and contracts/public-api.md in packages/types/src/release/index.ts (plus per-area files in the same folder), and export them from packages/types/src/index.ts
- [ ] T004 [P] Register the new `release` i18n namespace in packages/i18n/src/constants/namespaces.ts and create packages/i18n/src/locales/en/release.json with top-level groups (`releases`, `release_editor`, `workflow`, `changelog_settings`, `changelog_public`, `widget`). Stories add keys to it; all locales are filled in the Polish phase
- [ ] T005 [P] Create the throttle module apps/api/plane/throttles/changelog.py with scopes `changelog_public` (600/min per IP), `changelog_subscribe` (5/h per email hash, 20/h per IP), `changelog_reaction` (60/h per reader key, 120/h per IP), `changelog_feedback` (10/h per reader, 200/h per workspace), and add the matching rates to `DEFAULT_THROTTLE_RATES` in apps/api/plane/settings/common.py (research R8, R11, R12)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The single `db` migration, feature flag, permissions, version utils and URL mounting that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. All models are created here because the spec requires **one** migration (data-model.md intro, plan gate G2).

### Models and migration

- [ ] T006 Add the Release note fields to `Issue` in apps/api/plane/db/models/issue.py as defined in data-model.md → `Issue.release_note_html`, `Issue.release_note_json`, `Issue.release_note_stripped`. Keep `release_note_stripped` in sync in `save()` the same way `description_stripped` is kept in sync. No backfill
- [ ] T007 [P] Add the entity types from data-model.md §1.2 (`FileAsset.EntityTypeContext` `RELEASE_NOTE_DESCRIPTION`, `RELEASE_DESCRIPTION`, `CHANGELOG_IMAGE`) in apps/api/plane/db/models/asset.py, and add the field from data-model.md → `Webhook.release` in apps/api/plane/db/models/webhook.py
- [ ] T008 [P] Create apps/api/plane/db/models/release.py with these models, each field exactly as defined in data-model.md §2:
  - `Release`: `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.version_slug`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.intro_html`, `Release.intro_json`, `Release.audience_ids`, `Release.approved_by`, `Release.approved_at`, `Release.approved_content`, `Release.approved_content_hash`, `Release.published_without_approval`, `Release.scheduled_from`, `Release.publish_at`, `Release.schedule_timezone`, `Release.schedule_token`, `Release.published_at`, `Release.publish_generation`, `Release.live_snapshot`, `Release.archived_at`, with the indexes and constraints of §2.1
  - `ReleaseEditor`: `ReleaseEditor.release`, `ReleaseEditor.member`, with the unique constraint
  - `ReleaseSection`: `ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.intro_html`, `ReleaseSection.intro_json`, `ReleaseSection.sort_order`, `ReleaseSection.audience_ids`, `ReleaseSection.is_default_other`, with the unique constraint
  - `ReleaseItem`: `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.section_locked`, `ReleaseItem.sort_order`, `ReleaseItem.audience_ids`, `ReleaseItem.added_by`, with the unique constraint
  - `ReleaseSnapshot`: `ReleaseSnapshot.release`, `ReleaseSnapshot.revision`, `ReleaseSnapshot.state`, `ReleaseSnapshot.content`, `ReleaseSnapshot.content_hash`, `ReleaseSnapshot.rendered_at`, with both constraints
  - `ReleasePublication`: `ReleasePublication.release`, `ReleasePublication.snapshot`, `ReleasePublication.kind`, `ReleasePublication.trigger`, `ReleasePublication.actor`, with the partial unique constraint on `kind = 'initial'`
  - `ReleasePublishLog`: `ReleasePublishLog.release`, `ReleasePublishLog.snapshot`, `ReleasePublishLog.image_results`, `ReleasePublishLog.summary`
  - `ReleaseActivity`: `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.details`, `ReleaseActivity.via`
  - `ReleaseSlugRedirect`: `ReleaseSlugRedirect.workspace`, `ReleaseSlugRedirect.old_slug`, `ReleaseSlugRedirect.release`, with the unique constraint
- [ ] T009 [P] Create apps/api/plane/db/models/changelog.py with these models, each field exactly as defined in data-model.md §3:
  - `ChangelogSettings`: `ChangelogSettings.workspace`, `ChangelogSettings.is_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.show_reaction_counts`, `ChangelogSettings.widget_theme`, `ChangelogSettings.approval_required`, `ChangelogSettings.allow_patch_without_approval`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.widget_key`, `ChangelogSettings.identify_secret_encrypted`, `ChangelogSettings.identify_secret_rotated_at`, `ChangelogSettings.content_version`
  - `ChangelogApprover`: `ChangelogApprover.workspace`, `ChangelogApprover.member`
  - `ChangelogInternalImageHost`: `ChangelogInternalImageHost.workspace`, `ChangelogInternalImageHost.value`, `ChangelogInternalImageHost.kind`
  - `ChangelogSettingsActivity`: `ChangelogSettingsActivity.workspace`, `ChangelogSettingsActivity.actor`, `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.old_value`, `ChangelogSettingsActivity.new_value`
  - `ChangelogAudience`: `ChangelogAudience.workspace`, `ChangelogAudience.key`, `ChangelogAudience.name`
  - `ChangelogSubscriber`: `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.last_confirmation_sent_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribe_token_hash`, `ChangelogSubscriber.unsubscribed_at`
  - `ChangelogEmailDelivery`: `ChangelogEmailDelivery.release`, `ChangelogEmailDelivery.subscriber`, `ChangelogEmailDelivery.status`, `ChangelogEmailDelivery.sent_at`
  - `ChangelogReaction`: `ChangelogReaction.workspace`, `ChangelogReaction.release_item`, `ChangelogReaction.reader_key`, `ChangelogReaction.reader_kind`, `ChangelogReaction.emoji`
  - `ChangelogReaderState`: `ChangelogReaderState.workspace`, `ChangelogReaderState.reader_key`, `ChangelogReaderState.last_seen_at`

  Include the unique constraints of each subsection.
- [ ] T010 Export all new models from apps/api/plane/db/models/__init__.py (depends on T008, T009)
- [ ] T011 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n releases_public_changelog`, which creates apps/api/plane/db/migrations/0126_releases_public_changelog.py. Commit the regenerated apps/api/migrations_lockfile.txt and never edit it by hand. Then check that `makemigrations --check --dry-run` reports no changes (depends on T006–T010)
- [ ] T012 [P] Add factory-boy factories `ReleaseFactory`, `ReleaseEditorFactory`, `ReleaseSectionFactory`, `ReleaseItemFactory`, `ReleaseSnapshotFactory`, `ChangelogSettingsFactory`, `ChangelogAudienceFactory`, `ChangelogApproverFactory`, `ChangelogSubscriberFactory` in apps/api/plane/tests/factories.py (depends on T011)

### Domain core

- [ ] T013 [P] Implement `parse_version`, `is_patch` and `version_slug` (canonical slug, reserved slugs refused, empty slug refused) per research R2 in apps/api/plane/utils/releases/version.py, with apps/api/plane/utils/releases/__init__.py. This task computes the values stored in data-model.md → `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.version_slug`
- [ ] T014 [P] Unit tests for version parsing (`v3.8.0` = `3.8.0`; `3.8.0-rc.1`, `2027.04` and `Spring` do not parse; `3.8.1` is a patch and `3.8.0` is not; slug collisions; reserved slugs; the 40-character limit) in apps/api/plane/tests/unit/utils/test_release_version.py
- [ ] T015 Implement `releases_enabled_for(workspace)` (reads `ENABLE_RELEASES` + `RELEASES_WORKSPACE_ALLOWLIST`, cached 60 s), the DRF permission class `ReleasesFeatureEnabled` (returns 404 when off), and the role helpers `can_view_releases`, `can_edit_release`, `is_approver`, `can_review`, `can_archive` per research R3 in apps/api/plane/utils/releases/permissions.py. Guests and non-members get 404. Effective access is re-checked against the current `WorkspaceMember` role on every request (data-model.md → `ReleaseEditor.member`, `ChangelogApprover.member`)
- [ ] T016 [P] Unit tests for the permission helpers (Admin/Member/Guest, owner/editor/approver, a demoted editor losing access, flag off, allowlist) in apps/api/plane/tests/unit/utils/test_release_permissions.py
- [ ] T017 [P] Implement `record_release_activity(release, actor, verb, details, via)`, which appends a `ReleaseActivity` row (data-model.md → `ReleaseActivity.verb`, `ReleaseActivity.via`), in apps/api/plane/utils/releases/activity.py
- [ ] T018 [P] Implement `get_or_create_changelog_settings(workspace)` (defaults per data-model.md §3.1) and `bump_content_version(workspace_id)` (`F()+1` on data-model.md → `ChangelogSettings.content_version`) plus the `Cache-Control` header constants for the public and reader endpoint classes (research R8) in apps/api/plane/utils/releases/cache.py

### Routing and flag exposure

- [ ] T019 Create the empty URL modules apps/api/plane/app/urls/release.py, apps/api/plane/space/urls/changelog.py and apps/api/plane/api/urls/release.py, and include them from apps/api/plane/app/urls/__init__.py, apps/api/plane/space/urls/__init__.py and apps/api/plane/api/urls/__init__.py
- [ ] T020 [P] Create the view packages apps/api/plane/app/views/release/__init__.py and apps/api/plane/space/views/changelog.py (an empty module with shared helpers: `get_enabled_changelog_or_404(slug)`, which also applies `ReleasesFeatureEnabled`)
- [ ] T021 [P] Expose `releases_enabled` in the workspace payload returned to the web app (the workspace serializer in apps/api/plane/app/serializers/workspace.py, computed with `releases_enabled_for`)
- [ ] T022 [P] Add the God-mode toggles for `ENABLE_RELEASES` and `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` (FR-047, FR-030) in apps/admin/app/(all)/(dashboard)/general/form.tsx

**Checkpoint**: The migration is applied, the flag works and the permissions are tested. User stories can begin.

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) 🎯 MVP

**Goal**: Members create releases, add items from several projects by picker or paste (≤ 500, with uniform "not found or not accessible"), manage editors and ownership, and browse a filtered, version-sorted list. Guests see nothing.

**Independent Test**: quickstart.md S1. Create a release, add items from three projects by picker and by paste (including unknown and inaccessible identifiers), invite an editor (a Guest is refused), and check the list filters and sorting. No publishing is involved.

### Tests for User Story 1

- [ ] T023 [P] [US1] Contract tests for release CRUD, list filters (status, project, owner, target date), version sort order (`3.10.0` > `3.8.0` > `3.7.4` > unparsed by target date), `VERSION_TOO_LONG`/`VERSION_SLUG_TAKEN`/`VERSION_SLUG_RESERVED`, editors (a Guest is refused with `NOT_WORKSPACE_MEMBER`), transfer of ownership, and Guest → 404, in apps/api/plane/tests/contract/app/test_release_crud_app.py
- [ ] T024 [P] [US1] Contract tests for adding items by `issue_ids` and by paste: identifiers and links resolve; private-project and nonexistent entries return an identical `not_found_or_not_accessible`; 501 entries → `TOO_MANY_ENTRIES` and nothing added; re-adding is a no-op; the same item can be in two releases; removal; `item-search` is limited to the caller's projects. Write them in apps/api/plane/tests/contract/app/test_release_items_paste_app.py
- [ ] T025 [P] [US1] Vitest tests for `ReleaseService` (URL building and the payload shapes of list, create, update, editors, items, paste, search) in packages/services/src/release/release.service.test.ts

### Implementation for User Story 1

- [ ] T026 [P] [US1] Implement `search_items(user, workspace, q, project_id)` and `resolve_paste(user, workspace, entries)` per FR-004/FR-005 and research R13 ("can view" = active project member, respecting `issue_hidden_from_guest`) in apps/api/plane/utils/releases/resolve.py. Use one batched query per entry kind with no early exit, so every unresolved entry returns `not_found_or_not_accessible`
- [ ] T027 [P] [US1] Create `ReleaseSerializer`, `ReleaseDetailSerializer` (fields from contracts/app-api.md; `can` and `may_skip_review` are stubbed until US3/US4) and `ReleaseEditorSerializer` in apps/api/plane/app/serializers/release.py. Validate data-model.md → `Release.name`, `Release.version` (via `version.py`) and `Release.version_slug` (uniqueness, reserved values, no collision with any `ReleaseSlugRedirect.old_slug`), and data-model.md → `ReleaseEditor.member` (must be a workspace Member/Admin)
- [ ] T028 [US1] Create `ReleaseItemSerializer` and `ReleaseItemAddSerializer`/`ReleaseItemPasteSerializer` (≤ 500 entries, `TOO_MANY_ENTRIES`) in apps/api/plane/app/serializers/release.py (depends on T027)
- [ ] T029 [US1] Implement `ReleaseViewSet` in apps/api/plane/app/views/release/base.py: list with filters and the SQL ordering from research R2, cursor pagination, create (owner = caller, status `draft`, activity `created`), retrieve, partial update of name/version/target date (activity `renamed`/`version_changed`), and the `transfer-ownership` action (activity `owner_changed`; Guests refused). All of it is guarded by `ReleasesFeatureEnabled` and `can_view_releases`/`can_edit_release`
- [ ] T030 [P] [US1] Implement the editors list/add/remove endpoints (owner or admin only; activity `editor_added`/`editor_removed`) in apps/api/plane/app/views/release/editor.py
- [ ] T031 [US1] Implement the item endpoints `GET items/`, `GET item-search/`, `POST items/`, `POST items/paste/` and `DELETE items/{item_id}/` in apps/api/plane/app/views/release/item.py. Add and paste are idempotent per data-model.md → `ReleaseItem.issue` uniqueness and set data-model.md → `ReleaseItem.added_by`; activity `items_added`/`items_removed` records the identifiers; delete returns `409 RELEASE_PUBLISHED` when the release is published (depends on T026, T028)
- [ ] T032 [US1] Register the US1 routes (releases, detail, transfer-ownership, editors, items, item-search, paste, activity list) in apps/api/plane/app/urls/release.py. Also add a read-only `GET releases/{id}/activity/` view in apps/api/plane/app/views/release/activity.py
- [ ] T033 [P] [US1] Implement `ReleaseService` (list, create, retrieve, update, transferOwnership, editors, items, search, paste, activity) in packages/services/src/release/release.service.ts and export it from packages/services/src/release/index.ts and packages/services/src/index.ts
- [ ] T034 [US1] Implement the MobX `ReleaseStore` (list, filters, sort, create, CRUD) in apps/web/store/release/release.store.ts and register it in apps/web/store/root.store.ts (depends on T033)
- [ ] T035 [US1] Add the routes `:workspaceSlug/releases` and `:workspaceSlug/releases/:releaseId` in apps/web/app/routes/core.ts
- [ ] T036 [US1] Add the "Releases" workspace navigation entry, hidden for Guests and when `releases_enabled` is false, in packages/constants/src/sidebar.ts and apps/web/components/workspace/sidebar/sidebar-menu-items.tsx
- [ ] T037 [P] [US1] Build the releases list UI (status/version badge, filters for status/project/owner/target date, empty state from `@plane/blocks/empty-state`, create-release modal) in apps/web/components/releases/list/ (`releases-list.tsx`, `release-list-filters.tsx`, `create-release-modal.tsx`)
- [ ] T038 [US1] Create the list pages apps/web/app/(all)/[workspaceSlug]/(projects)/releases/layout.tsx, page.tsx and header.tsx using the US1 list components (depends on T034, T037)
- [ ] T039 [P] [US1] Build the release editor shell: header with name/version/target date editing, editors panel (invite or remove; a Guest is refused), a paginated item table virtualized with `@plane/blocks/virtual-list`, the search picker, and a paste dialog that lists unresolved entries under one "not found or not accessible" message. Put it in apps/web/components/releases/editor/ (`release-editor-root.tsx`, `release-header.tsx`, `editors-panel.tsx`, `items-table.tsx`, `item-picker.tsx`, `paste-dialog.tsx`)
- [ ] T040 [US1] Create the release detail page apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx rendering `release-editor-root.tsx` (depends on T034, T039)
- [ ] T041 [US1] Add the `en` strings for the list, the create modal, editors, the picker and paste (including the 500-entry limit message and the "not found or not accessible" message) in packages/i18n/src/locales/en/release.json

**Checkpoint**: US1 is fully functional on its own. Releases can be assembled and listed.

---

## Phase 4: User Story 2 - Write and polish release notes (Priority: P1)

**Goal**: Every work item has a Release note (≤ 2,000 characters) shown under the description. The release editor shows notes or deterministic drafts, lets owners and editors edit notes of items in their release (and only the note), groups items into label-mapped sections with intros, and supports images.

**Independent Test**: quickstart.md S2. Add items with and without notes, check the drafts, edit notes from the work item and from the release editor (including as a non-member of the item's project), and check section placement, moves, intros and images. No publishing is involved.

### Tests for User Story 2

- [ ] T042 [P] [US2] Unit tests for deterministic drafts (title + first non-empty paragraph, sanitized, ≤ 2,000 characters, identical across calls) and section-map placement (case-insensitive label names, first rule wins, unmapped → Other, `section_locked` respected) in apps/api/plane/tests/unit/utils/test_release_draft_sections.py
- [ ] T043 [P] [US2] Contract tests for the narrow note endpoint in apps/api/plane/tests/contract/app/test_release_note_scope_app.py:
  - an editor who is not a project member can update the note, and the issue activity names that editor as the actor;
  - the same editor still gets 404 on the issue endpoints;
  - the note endpoint refuses items that are not in the release and refuses any other field;
  - limited rows return exactly the FR-012 fields;
  - more than 2,000 characters → `RELEASE_NOTE_TOO_LONG`.
- [ ] T044 [P] [US2] Contract tests for reading and writing `release_note_html` through the existing work-item endpoints, including the `release_note` activity, in apps/api/plane/tests/contract/app/test_issue_release_note_app.py

### Implementation for User Story 2

- [ ] T045 [P] [US2] Expose and accept data-model.md → `Issue.release_note_html` and `Issue.release_note_json` in the issue serializers of apps/api/plane/app/serializers/issue.py, with data-model.md → `Issue.release_note_stripped` read-only. Validate with `validate_html_content` and enforce the stripped-length limit from data-model.md → `Issue.release_note_stripped`
- [ ] T046 [P] [US2] Add a `track_release_note` handler (field `release_note`) to apps/api/plane/bgtasks/issue_activities_task.py and register it in the field-to-tracker mapping
- [ ] T047 [P] [US2] Implement `build_draft(issue)` per FR-012 and research R13 in apps/api/plane/utils/releases/draft.py
- [ ] T048 [P] [US2] Implement `place_item(item, settings)` and `ensure_default_sections(release, settings)` per research R19 in apps/api/plane/utils/releases/sections.py. The map comes from data-model.md → `ChangelogSettings.section_map`. Create the default sections (New, Improved, Fixed, and Other with data-model.md → `ReleaseSection.is_default_other`), and skip items whose data-model.md → `ReleaseItem.section_locked` is set
- [ ] T049 [US2] Add `ReleaseItemLimitedSerializer` (identifier, title, state, assignees with display name and avatar, labels with name and color, note, `draft_html`, `is_draft`, `available`, `limited`) and extend `ReleaseItemSerializer` for project members in apps/api/plane/app/serializers/release.py. Rows whose issue is deleted, archived or moved out of the workspace get `available: false`
- [ ] T050 [US2] Create `ReleaseSectionSerializer` in apps/api/plane/app/serializers/release.py, validating data-model.md → `ReleaseSection.name` (unique per release), `ReleaseSection.intro_html` (`validate_html_content`) and `ReleaseSection.sort_order`
- [ ] T051 [US2] Implement the sections CRUD (delete moves items to Other; activity `section_changed`) in apps/api/plane/app/views/release/section.py
- [ ] T052 [US2] In apps/api/plane/app/views/release/item.py:
  - call `place_item` when items are added (T031);
  - add `PATCH items/{item_id}/` for section, sort order and audiences, setting data-model.md → `ReleaseItem.section_locked` on a section change;
  - add `PATCH items/{item_id}/note/`, which writes only `Issue.release_note_html`/`release_note_json` through `Issue.objects.filter(pk=…).update(…)` and fires `issue_activity.delay` with the caller as actor (FR-013, research R13).
- [ ] T053 [US2] Make release intro editing accept data-model.md → `Release.intro_html` and `Release.intro_json` in `PATCH releases/{id}/` (activity `intro_edited`) in apps/api/plane/app/serializers/release.py and apps/api/plane/app/views/release/base.py
- [ ] T054 [US2] Register the section, item PATCH and note routes in apps/api/plane/app/urls/release.py
- [ ] T055 [US2] Allow the `RELEASE_DESCRIPTION` entity type (workspace-scoped, readable by users who can view the release) and `RELEASE_NOTE_DESCRIPTION` (project-scoped like `ISSUE_DESCRIPTION`) in the asset upload and read views of apps/api/plane/app/views/asset/v2.py (data-model.md §1.2)
- [ ] T056 [P] [US2] Add the methods `updateItem`, `updateItemNote`, `listSections`, `createSection`, `updateSection` and `deleteSection` to packages/services/src/release/release.service.ts and to its test file packages/services/src/release/release.service.test.ts
- [ ] T057 [US2] Implement `ReleaseDetailStore` (items by section, drag/reorder, note editing, section intros) in apps/web/store/release/release-detail.store.ts and register it in apps/web/store/root.store.ts
- [ ] T058 [P] [US2] Create the shared Release note input (rich text from `@plane/editor`, 2,000-character counter, image upload/paste/link with `RELEASE_NOTE_DESCRIPTION`) in apps/web/components/issues/release-note/release-note-input.tsx (plus index.ts)
- [ ] T059 [US2] Render the Release note field under the description in apps/web/components/issues/issue-detail/main-content.tsx and apps/web/components/issues/peek-overview/issue-detail.tsx (depends on T058)
- [ ] T060 [US2] Build the section-grouped editor in apps/web/components/releases/editor/: `sections-board.tsx` (drag items between sections, reorder sections and items), `section-intro-editor.tsx`, `release-intro-editor.tsx` (images with `RELEASE_DESCRIPTION`), `item-note-editor.tsx` (with the *Draft from work item* marker, and limited rows showing only the FR-012 fields). Wire them into `release-editor-root.tsx` (depends on T057)
- [ ] T061 [US2] Add the `en` strings for the Release note field to packages/i18n/src/locales/en/work-item.json, and the strings for sections, drafts and intros to packages/i18n/src/locales/en/release.json

**Checkpoint**: US1 and US2 work. Notes, drafts and sections are complete without publishing.

---

## Phase 5: User Story 3 - Review, approve and publish, now or on a schedule (Priority: P1)

**Goal**: Submit → approve or send back (no self-review) → publish now or schedule to the minute (DST-safe), exactly once, never early. Sanitized snapshots are prepared ahead of time with safely copied images, plus the publish log, the full release activity, the "changed since approval" diff, archive and the `release.published` webhook.

**Independent Test**: quickstart.md S3 steps 1–7 and 9, and S7. Take a release through submit → send back → resubmit → approve → schedule → automatic publish. Check status changes, activity, the embargo before the minute, publication at the minute, exactly-once under a race, and the image-copy safety classes.

### Tests for User Story 3

- [ ] T062 [P] [US3] Unit tests for scheduling: Oslo 09:00 → UTC; nonexistent 2027-03-28 02:30 → `SCHEDULE_TIME_NONEXISTENT`; ambiguous 2027-10-31 02:30 → `SCHEDULE_TIME_AMBIGUOUS` with options, resolved by `fold`; past → `SCHEDULE_TIME_IN_PAST`; seconds zeroed. Write them in apps/api/plane/tests/unit/utils/test_release_scheduling.py
- [ ] T063 [P] [US3] Unit tests for snapshot sanitization in apps/api/plane/tests/unit/utils/test_release_render_sanitize.py:
  - script tags, event handlers, `javascript:` links, inline SVG with script, `style` and `iframe` are all removed;
  - links get `rel`/`target`;
  - mentions become plain names;
  - unavailable items are excluded;
  - no identifiers, assignees or user IDs appear in the snapshot.
- [ ] T064 [P] [US3] Regression tests for the new `never_allow` predicate in the existing apps/api/plane/tests/unit/bg_tasks/test_url_security.py:
  - loopback, link-local, metadata (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`), multicast, unspecified and embedded IPv4 are refused even when allow-listed;
  - callers that pass no `never_allow` behave as before.
- [ ] T065 [P] [US3] Unit tests for image copying in apps/api/plane/tests/unit/bg_tasks/test_release_image_fetch.py:
  - blocked address classes, directly and after a redirect;
  - more than 5 redirects → `too_many_redirects`;
  - non-http schemes → `invalid_url`;
  - SVG, or HTML declared as `image/png` → `not_an_image`;
  - an `application/octet-stream` PNG is accepted and stored as `image/png`;
  - more than 10 MB → `too_large`; more than 30 s → `timeout`;
  - an internal host on the list is allowed;
  - publish log entries never contain a response body.
- [ ] T066 [P] [US3] Unit tests for the publisher in apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py (freezegun):
  - nothing is published before `publish_at` (DB clock);
  - a concurrent manual and scheduled publish produce one `initial` publication and one webhook enqueue;
  - a stale `schedule_token` task is a no-op;
  - the beat sweep publishes after a worker outage;
  - a stale prepared snapshot is re-rendered inline;
  - an edit after publishing creates an `update` publication with no webhook.
- [ ] T067 [P] [US3] Contract tests for the workflow endpoints in apps/api/plane/tests/contract/app/test_release_workflow_app.py:
  - submit, approve and send-back (comment required, 1–2,000 characters), and publish/schedule refused while `in_review` (`APPROVAL_REQUIRED`);
  - `SELF_REVIEW_NOT_ALLOWED` for an owner or editor who is also an approver;
  - schedule and unschedule (→ `approved`), publish, archive (owner or admin only);
  - the activity verbs of FR-025;
  - `changed_since_approval` and approval-diff after an edit in `approved`;
  - `publish-logs` visibility.

### Implementation for User Story 3

- [ ] T068 [P] [US3] Add `is_always_blocked_ip(ip)` per research R6 to apps/api/plane/utils/ip_address.py, and add an optional `never_allow` parameter to `resolve_and_validate` that is applied to every resolved IP even for allow-listed hosts
- [ ] T069 [US3] Thread `never_allow` through `_fetch_validated_hop`, `pinned_fetch` and `pinned_fetch_following_redirects` in apps/api/plane/utils/url_security.py (the default `None` keeps existing behaviour) (depends on T068)
- [ ] T070 [P] [US3] Implement `local_to_utc(local_datetime, timezone, fold)` with `zoneinfo` and typed errors per research R15 in apps/api/plane/utils/releases/scheduling.py. The result fills data-model.md → `Release.publish_at` and `Release.schedule_timezone`
- [ ] T071 [P] [US3] Implement `fetch_image(url, internal_hosts)` in apps/api/plane/utils/releases/image_fetch.py, following research R6 for the fetch arguments, magic-byte type detection and failure categories. It returns bytes plus the detected type, or a failure category from data-model.md → `ReleasePublishLog.image_results`. Internal hosts come from data-model.md → `ChangelogInternalImageHost.value` and `ChangelogInternalImageHost.kind`, and are passed only when `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` is on (depends on T069)
- [ ] T072 [P] [US3] Implement `render_snapshot_content(release)`, `canonical_source(release)` and `content_hash(source)` in apps/api/plane/utils/releases/render.py. Follow the strict nh3 allowlist of research R7, emit the content shape of data-model.md → `ReleaseSnapshot.content`, use the `ReleaseItem` id as the entry id, copy `audience_ids` from release, sections and items, and skip unavailable items
- [ ] T073 [P] [US3] Implement `approval_diff(approved_content, current_content)` per research R14 in apps/api/plane/utils/releases/diff.py, reading data-model.md → `Release.approved_content`
- [ ] T074 [US3] Implement the state machine in apps/api/plane/utils/releases/workflow.py per research R3: `submit`, `approve`, `send_back`, `schedule`, `unschedule`, `archive`, `claim_publish`, plus `allowed_actions(user, release)` for the `can` block. Each transition takes a `select_for_update` lock, re-checks status and writes `ReleaseActivity` in the same transaction. It also:
  - raises the typed errors `ReleaseTransitionError` and `SelfReviewError`;
  - sets data-model.md → `Release.approved_by`, `Release.approved_at`, `Release.approved_content`, `Release.approved_content_hash` on approve;
  - sets data-model.md → `Release.scheduled_from`, `Release.schedule_token` on schedule and unschedule;
  - stubs `may_skip_review` as "approval not required" until US4.

  (depends on T017, T070, T072)
- [ ] T075 [US3] Implement the exactly-once publish claim in `claim_publish` in apps/api/plane/utils/releases/workflow.py per research R4/R5. It runs a conditional UPDATE using the DB `Now()`, swaps the prepared snapshot to live and the previous live one to superseded, sets data-model.md → `Release.published_at`, `Release.publish_generation`, `Release.live_snapshot`, inserts `ReleasePublication(kind='initial'|'update')` (data-model.md → `ReleasePublication.kind`, `ReleasePublication.trigger`), calls `bump_content_version`, and registers `transaction.on_commit` side effects only for `initial`
- [ ] T076 [US3] Implement `copy_release_images(snapshot_id)` in apps/api/plane/bgtasks/release_image_copy_task.py. It runs a Celery group with `soft_time_limit=40` per image, stores `FileAsset(entity_type=CHANGELOG_IMAGE, entity_identifier=snapshot.id)` with the detected `Content-Type`, rewrites `img[src]` to `/api/public/changelog/{slug}/assets/{asset_id}/`, replaces failed images with their alt text, and writes data-model.md → `ReleasePublishLog.image_results` and `ReleasePublishLog.summary` (depends on T071)
- [ ] T077 [US3] Implement `prepare_release_snapshot(release_id)` (debounced 30 s while scheduled), `publish_release(release_id, schedule_token=None, actor_id=None)` and `publish_due_releases()` in apps/api/plane/bgtasks/release_publish_task.py. They create the `prepared` data-model.md → `ReleaseSnapshot.state` and `ReleaseSnapshot.revision`, render inline if stale, call `claim_publish`, and use `log_exception` (depends on T075, T076)
- [ ] T078 [US3] Add the beat entry `release-publish-due` (`crontab(minute="*")` → `publish_due_releases`) to `app.conf.beat_schedule` in apps/api/plane/celery.py
- [ ] T079 [US3] Re-prepare the snapshot when the content of a `scheduled` release changes. When the content of an `approved` or `scheduled` release changes, write the activity `edited_after_approval`. When a `published` release is edited, re-render and swap the snapshot with an `update` publication (FR-008, FR-020, FR-023). Hook this into the editing views in apps/api/plane/app/views/release/base.py, item.py and section.py through a helper `on_release_content_changed(release, actor)` in apps/api/plane/utils/releases/workflow.py
- [ ] T080 [US3] Implement the workflow action views `submit`, `approve`, `send-back`, `publish`, `schedule` (`ReleaseScheduleSerializer` with `local_datetime`/`timezone`/`fold`), `unschedule` and `archive` in apps/api/plane/app/views/release/workflow.py. Map the typed errors to `409 TRANSITION_NOT_ALLOWED`, `409 APPROVAL_REQUIRED`, `403 SELF_REVIEW_NOT_ALLOWED` and `400 SCHEDULE_TIME_*`. Fill the `can` block of `ReleaseDetailSerializer` from `allowed_actions` (depends on T074, T077)
- [ ] T081 [US3] Add `GET publish-logs/` (owner, editor, admin and approver) and `GET approval-diff/` to apps/api/plane/app/views/release/activity.py, and compute `changed_since_approval` in `ReleaseSerializer` in apps/api/plane/app/serializers/release.py
- [ ] T082 [P] [US3] Implement the approver list endpoints `GET/POST approvers/` and `DELETE approvers/{id}/` (read for Members, write for Admins only; Guests refused; data-model.md → `ChangelogApprover.member`) in apps/api/plane/app/views/release/changelog_settings.py, with `ChangelogApproverSerializer` in apps/api/plane/app/serializers/changelog.py
- [ ] T083 [US3] Register the workflow, publish-logs, approval-diff and approver routes in apps/api/plane/app/urls/release.py
- [ ] T084 [P] [US3] Accept data-model.md → `Webhook.release` in apps/api/plane/app/serializers/webhook.py. Route `event="release"`, `action="published"` to active webhooks with `release=True` in apps/api/plane/bgtasks/webhook_task.py, using the payload of contracts/webhook-release-published.md
- [ ] T085 [US3] Enqueue the `release.published` webhook from the `initial` `on_commit` hook in apps/api/plane/utils/releases/workflow.py (depends on T075, T084)
- [ ] T086 [P] [US3] Add the methods `submit`, `approve`, `sendBack`, `publish`, `schedule`, `unschedule`, `archive`, `publishLogs`, `approvalDiff` and `approvers` to packages/services/src/release/release.service.ts and to its test file
- [ ] T087 [US3] Add the workflow actions and `can`-driven state to apps/web/store/release/release-detail.store.ts
- [ ] T088 [P] [US3] Build the workflow UI in apps/web/components/releases/workflow/:
  - `workflow-bar.tsx`: status, and the actions allowed by `can`;
  - `send-back-modal.tsx`: comment required;
  - `schedule-dialog.tsx`: date, time and time zone; on `SCHEDULE_TIME_AMBIGUOUS` the user chooses an option, on `SCHEDULE_TIME_NONEXISTENT` an error is shown, and on `SCHEDULE_TIME_IN_PAST` "Publish now" is offered;
  - `activity-feed.tsx`, `publish-log.tsx` and `approval-diff.tsx`.

  Wire them into apps/web/components/releases/editor/release-editor-root.tsx.
- [ ] T089 [P] [US3] Add the "Releases" event toggle to the webhook form in apps/web/components/web-hooks/ (the form's event options component)
- [ ] T090 [US3] Add the `en` strings for the workflow, scheduling errors, activity verbs, publish log categories and the approval diff to packages/i18n/src/locales/en/release.json, and the webhook toggle label to packages/i18n/src/locales/en/workspace-settings.json

**Checkpoint**: Releases can be reviewed and published, now or on schedule, exactly once, with no early exposure.

---

## Phase 6: User Story 5 - Readers read the public changelog, feed and email (Priority: P1)

**Goal**: Admins enable and brand the changelog. Anonymous readers see published, untargeted content on the Space page, release pages and RSS/Atom feeds, subscribe with double opt-in, and get one email per release with one-click unsubscribe. Renames redirect, archives return 404, and disabling returns 404 everywhere.

**Independent Test**: quickstart.md S4. Enable the changelog, publish two releases (one with a targeted section), and check the page, release pages, feeds, subscription flow and email as an anonymous reader.

### Tests for User Story 5

- [ ] T091 [P] [US5] Unit tests for `visibility.py` in apps/api/plane/tests/unit/utils/test_release_visibility.py:
  - untargeted nodes are public;
  - targeted nodes are hidden from public surfaces;
  - an identified reader matches active audience keys only;
  - a deleted audience fails closed, and a recreated key does not revive old content.
- [ ] T092 [P] [US5] Contract tests for the public endpoints in apps/api/plane/tests/contract/app/test_changelog_public_space.py:
  - page, release page and 301 redirect;
  - RSS/Atom validity, ≤ 50 items, only published releases, stable `guid`, `ETag`/304;
  - assets 404 before the snapshot is live and served with `nosniff`/CSP after;
  - `Cache-Control: public…`, and cookies/`Authorization` ignored;
  - 404 when disabled, flag off, archived, scheduled or draft;
  - targeted nodes absent.
- [ ] T093 [P] [US5] Contract tests for subscriptions in apps/api/plane/tests/contract/app/test_changelog_subscribe_space.py:
  - always `202`, and ≤ 1 confirmation per 10 minutes;
  - throttling;
  - confirm valid within 48 h and expired after;
  - unsubscribe by token and by RFC 8058 one-click POST, idempotent, `200` for unknown tokens.
- [ ] T094 [P] [US5] Unit tests for emails in apps/api/plane/tests/unit/bg_tasks/test_changelog_email_task.py:
  - fan-out in chunks of 200;
  - one delivery per subscriber per release, even when re-run;
  - no targeted content in the email;
  - `List-Unsubscribe` headers;
  - edits and renames send nothing.
- [ ] T095 [P] [US5] Contract tests for changelog settings GET/PATCH in apps/api/plane/tests/contract/app/test_changelog_settings_app.py:
  - enable generates a `pcw_` key;
  - branding validation;
  - Members get the read-only subset and a PATCH from them returns 403;
  - the secret is never present;
  - `content_version` is bumped.

### Implementation for User Story 5

- [ ] T096 [P] [US5] Implement `is_node_public(node)` and `is_node_visible_to(node, active_audience_ids)`, plus `public_view(snapshot_content)` and `reader_view(snapshot_content, audience_ids)` per research R20, in apps/api/plane/utils/releases/visibility.py. They read data-model.md → `ChangelogAudience.key` (active rows only), `Release.audience_ids`, `ReleaseSection.audience_ids` and `ReleaseItem.audience_ids`
- [ ] T097 [P] [US5] Implement RSS 2.0 and Atom rendering with `xml.etree.ElementTree` per contracts/feed.md (stable `urn:plane:release:<id>`, links to the current slug, `pubDate` = first publish, Atom `updated` = latest publication) in apps/api/plane/utils/releases/feed.py
- [ ] T098 [US5] Add the Redis payload cache helpers `cached_public_payload(workspace_id, content_version, endpoint, params, builder)` with a 300 s TTL, and an `ETag` helper, to apps/api/plane/utils/releases/cache.py
- [ ] T099 [US5] Create `ChangelogSettingsSerializer` (admin view and Member subset; the identify secret is never included) in apps/api/plane/app/serializers/changelog.py. Validate data-model.md → `ChangelogSettings.title`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.logo_asset`, `ChangelogSettings.show_reaction_counts` and `ChangelogSettings.widget_theme`. Generate data-model.md → `ChangelogSettings.widget_key` on the first enable of data-model.md → `ChangelogSettings.is_enabled`
- [ ] T100 [US5] Implement `GET/PATCH changelog/settings/` (admin write; every write records `ChangelogSettingsActivity` per data-model.md → `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.old_value`, `ChangelogSettingsActivity.new_value`, and calls `bump_content_version` on public-affecting changes) in apps/api/plane/app/views/release/changelog_settings.py, and register it in apps/api/plane/app/urls/release.py
- [ ] T101 [US5] Create `ReleaseSlugRedirect` rows when the version of a published release changes (data-model.md → `ReleaseSlugRedirect.old_slug`), and bump `content_version` on rename, version change and archive, in apps/api/plane/app/views/release/base.py and apps/api/plane/utils/releases/workflow.py
- [ ] T102 [US5] Implement the public Space views in apps/api/plane/space/views/changelog.py: `GET /` (paginated, `published_at DESC`, reaction counts unless hidden), `GET releases/{version_slug}/` (301 via redirect, else 404), `GET feed.xml`, `GET atom.xml` and `GET assets/{asset_id}/` (302 to a presigned URL only when the snapshot is live, with the response headers from contracts/public-api.md). They use `authentication_classes = []`, `AllowAny`, `ChangelogPublicReadThrottle` and the public `Cache-Control`, and read only `live` snapshots of `published` releases in enabled changelogs (depends on T096, T097, T098)
- [ ] T103 [US5] Implement the subscription views `POST subscribe/`, `POST subscribe/confirm/` and `POST unsubscribe/` (form one-click with `?token=` supported) in apps/api/plane/space/views/changelog.py. They implement the transitions of data-model.md → `ChangelogSubscriber.status`, use hashed tokens (data-model.md → `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.unsubscribe_token_hash`), the expiry in data-model.md → `ChangelogSubscriber.confirm_expires_at`, the resend limit in data-model.md → `ChangelogSubscriber.last_confirmation_sent_at`, and the lowercased data-model.md → `ChangelogSubscriber.email`. They also set data-model.md → `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribed_at`, and use `ChangelogSubscribeThrottle`
- [ ] T104 [US5] Register all US5 public routes in apps/api/plane/space/urls/changelog.py
- [ ] T105 [P] [US5] Create the email templates apps/api/templates/emails/changelog/subscribe_confirm.html and apps/api/templates/emails/changelog/release_published.html (public view only, unsubscribe link)
- [ ] T106 [US5] Implement `send_changelog_confirmation(subscriber_id, token)`, `send_release_emails(release_id)` (active subscribers, chunks of 200) and `send_release_email(release_id, subscriber_id)` in apps/api/plane/bgtasks/changelog_email_task.py. The last one inserts data-model.md → `ChangelogEmailDelivery.status` with `ON CONFLICT DO NOTHING`, sends only if it inserted, sets data-model.md → `ChangelogEmailDelivery.sent_at`, and adds the `List-Unsubscribe` + `List-Unsubscribe-Post` headers. Use `get_email_configuration` + `EmailMultiAlternatives` (depends on T105)
- [ ] T107 [US5] Enqueue `send_release_emails` from the `initial` publication `on_commit` hook in apps/api/plane/utils/releases/workflow.py (depends on T106)
- [ ] T108 [P] [US5] Implement `ChangelogPublicService` (page, release, subscribe, confirm, unsubscribe) in packages/services/src/changelog/changelog-public.service.ts with vitest tests in packages/services/src/changelog/changelog-public.service.test.ts, and export it from packages/services/src/index.ts
- [ ] T109 [P] [US5] Implement `ChangelogSettingsService` (get/patch settings, approvers) in packages/services/src/release/changelog-settings.service.ts with vitest tests in packages/services/src/release/changelog-settings.service.test.ts
- [ ] T110 [US5] Add the changelog routes before `:workspaceSlug/:projectId` in apps/space/app/routes.ts: `:workspaceSlug/changelog`, `feed.xml`, `atom.xml`, `subscribe/confirm`, `unsubscribe`, `widget` (the page is added in US6) and `:versionSlug`
- [ ] T111 [US5] Implement `ChangelogStore` (public page data, pagination, subscribe state) in apps/space/store/changelog.store.ts and register it in apps/space/store/root.store.ts (depends on T108)
- [ ] T112 [P] [US5] Build the Space components in apps/space/components/changelog/: `changelog-header.tsx` (branding, back link, feed links), `release-card.tsx`, `release-entry.tsx` (sanitized HTML, reaction counts), `subscribe-form.tsx`
- [ ] T113 [US5] Create the SSR pages apps/space/app/[workspaceSlug]/changelog/page.tsx (public list, paginated) and apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx (handles 301/404). Their loaders call only public endpoints and pass `Cache-Control` through `headers()` (depends on T111, T112)
- [ ] T114 [P] [US5] Create the resource routes apps/space/app/[workspaceSlug]/changelog/feed.xml/route.ts and apps/space/app/[workspaceSlug]/changelog/atom.xml/route.ts, which relay the API body with `Content-Type`, `Cache-Control` and `ETag`
- [ ] T115 [P] [US5] Create apps/space/app/[workspaceSlug]/changelog/subscribe/confirm/page.tsx and apps/space/app/[workspaceSlug]/changelog/unsubscribe/page.tsx (a GET shows the confirmation, and the action POSTs)
- [ ] T116 [US5] Add the changelog settings route `:workspaceSlug/settings/changelog` in apps/web/app/routes/core.ts. Create apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx with the general form (enable, title, logo, accent color, back link, show reaction counts) in apps/web/components/settings/changelog/general-form.tsx, backed by apps/web/store/release/changelog-settings.store.ts registered in apps/web/store/root.store.ts (depends on T109)
- [ ] T117 [US5] Add the `en` strings for the public changelog, subscription flow and settings general form to packages/i18n/src/locales/en/release.json and packages/i18n/src/locales/en/workspace-settings.json

**Checkpoint**: The public changelog, feeds and email work for anonymous readers. This is the MVP that replaces Headway/Beamer for public content.

---

## Phase 7: User Story 8 - Workspace changelog settings and audiences (Priority: P2)

**Goal**: Admins manage audiences, approvers, approval rules, the section map, the feedback project, internal image hosts and subscribers. Owners and editors target releases, sections and items to audiences. Members cannot change settings.

**Independent Test**: quickstart.md S5 steps 8–9. As an admin, change each setting and check its effect. As a Member, check that every setting is read-only or refused.

### Tests for User Story 8

- [ ] T118 [P] [US8] Extend apps/api/plane/tests/contract/app/test_changelog_settings_app.py with:
  - audience CRUD (`AUDIENCE_KEY_TAKEN`, key format, soft delete, re-create after delete);
  - approvers (Members only);
  - `approval_required`/`allow_patch_without_approval`/`section_map` validation;
  - feedback project (`FEEDBACK_PROJECT_NOT_MEMBER`);
  - internal image hosts (`HOST_NOT_ALLOWED` for `127.0.0.1` and `169.254.0.0/16`, `INTERNAL_HOSTS_DISABLED`, activity recorded);
  - the subscribers list;
  - a Member PATCH → 403.
- [ ] T119 [P] [US8] Contract tests for targeting `audience_ids` on a release, section or item (owner, editor or admin only; unknown IDs refused) in apps/api/plane/tests/contract/app/test_release_audience_targeting_app.py

### Implementation for User Story 8

- [ ] T120 [P] [US8] Create `ChangelogAudienceSerializer` (data-model.md → `ChangelogAudience.key` format and uniqueness among active rows, data-model.md → `ChangelogAudience.name`) and `ChangelogInternalImageHostSerializer` (data-model.md → `ChangelogInternalImageHost.value` and `ChangelogInternalImageHost.kind`: hostnames must be DNS names, and CIDRs must not overlap the ranges that `is_always_blocked_ip` refuses) in apps/api/plane/app/serializers/changelog.py
- [ ] T121 [US8] Extend `ChangelogSettingsSerializer` in apps/api/plane/app/serializers/changelog.py to validate data-model.md → `ChangelogSettings.approval_required`, `ChangelogSettings.allow_patch_without_approval` and `ChangelogSettings.section_map` (list of `{label, section}`), and data-model.md → `ChangelogSettings.feedback_project` (the admin must be a project member; `FEEDBACK_PROJECT_NOT_MEMBER`)
- [ ] T122 [US8] Implement the audience CRUD (soft delete, `bump_content_version`), the internal image hosts CRUD (`403 INTERNAL_HOSTS_DISABLED` when the instance setting is off; each change is recorded in `ChangelogSettingsActivity` with field `internal_image_hosts`), `GET settings/activity/` and `GET subscribers/` in apps/api/plane/app/views/release/changelog_settings.py, and register them in apps/api/plane/app/urls/release.py
- [ ] T123 [US8] Accept and validate `audience_ids` (active audiences of the workspace only) in `PATCH releases/{id}/`, the sections and `PATCH items/{item_id}/` (activity `audience_changed`; bumps `content_version` for published releases) in apps/api/plane/app/serializers/release.py and apps/api/plane/app/views/release/base.py. This task writes data-model.md → `Release.audience_ids`, `ReleaseSection.audience_ids` and `ReleaseItem.audience_ids`
- [ ] T124 [P] [US8] Add the methods `audiences`, `internalImageHosts`, `subscribers` and `settingsActivity` to packages/services/src/release/changelog-settings.service.ts and to its test file
- [ ] T125 [US8] Extend apps/web/store/release/changelog-settings.store.ts with audiences, approvers, internal hosts and subscribers
- [ ] T126 [P] [US8] Add an approval section (approval required, patch exemption toggle, approvers picker limited to Members), a section map editor, a feedback project selector (only projects the admin is a member of, with a warning if the project is missing), and an internal image hosts list (hidden when instance-disabled). Put them in apps/web/components/settings/changelog/ (`approval-settings.tsx`, `section-map-editor.tsx`, `feedback-project-select.tsx`, `internal-hosts-list.tsx`) and render them in the changelog settings page.tsx
- [ ] T127 [P] [US8] Create apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/audiences/page.tsx with apps/web/components/settings/changelog/audiences-list.tsx (create, rename, delete)
- [ ] T128 [P] [US8] Create apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/subscribers/page.tsx with apps/web/components/settings/changelog/subscribers-list.tsx
- [ ] T129 [US8] Add the subpage routes `audiences` and `subscribers` (and `widget`, used in US6) under `:workspaceSlug/settings/changelog` in apps/web/app/routes/core.ts, and the settings navigation entry for workspace admins
- [ ] T130 [P] [US8] Add an audience targeting picker for the release, sections and items in apps/web/components/releases/editor/audience-picker.tsx, wired into `release-header.tsx`, `sections-board.tsx` and `items-table.tsx`
- [ ] T131 [US8] Add the `en` strings for audiences, approvers, the section map, the feedback project, internal hosts and subscribers to packages/i18n/src/locales/en/workspace-settings.json and packages/i18n/src/locales/en/release.json

**Checkpoint**: Every setting is configurable by admins and refused for Members. Audience targeting is available in the editor.

---

## Phase 8: User Story 4 - Ship a patch release without waiting for approval (Priority: P2)

**Goal**: With approval required, a `draft` release whose parsed PATCH ≠ 0 can be published or scheduled directly when "Allow patch releases without approval" is on. The exemption is re-checked on every version change (auto-unschedule to `draft`) and recorded in the activity.

**Independent Test**: quickstart.md S3 step 8. With approval required, `3.8.1`/`v3.8.1` publish from `draft`; `3.8.0`, `2027.04` and `Spring launch` are refused; a scheduled `4.0.1` renamed to `4.1.0` is auto-unscheduled; turning off the setting refuses `3.8.2`.

### Tests for User Story 4

- [ ] T132 [P] [US4] Contract tests for the patch exemption in apps/api/plane/tests/contract/app/test_release_patch_exemption_app.py:
  - direct publish and schedule from `draft` for patch versions;
  - refusals for non-patch versions;
  - auto-unschedule on a version edit (`auto_unscheduled: true`, activity `auto_unscheduled`);
  - unschedule of a patch release that skipped review → `draft`;
  - `published_without_approval` and activity `{"without_approval": true}`;
  - setting off → refused;
  - approval not required → any release from `draft`.

### Implementation for User Story 4

- [ ] T133 [US4] Replace the `may_skip_review` stub in apps/api/plane/utils/releases/workflow.py with the formula of research R3, which reads data-model.md → `ChangelogSettings.approval_required` and `ChangelogSettings.allow_patch_without_approval`. Allow `publish_now`/`schedule` from `draft` when it is true. Set data-model.md → `Release.published_without_approval` and the activity detail `without_approval`. Set data-model.md → `Release.scheduled_from` = `draft` so that unschedule returns to `draft`
- [ ] T134 [US4] Add `recheck_patch_exemption(release, old_version, actor)` in apps/api/plane/utils/releases/workflow.py. When a scheduled release with `scheduled_from = draft` loses the exemption, it transitions to `draft`, regenerates `schedule_token` and writes the system activity `auto_unscheduled`. Call it from the version-change path in apps/api/plane/app/views/release/base.py and return `auto_unscheduled: true` in the response
- [ ] T135 [US4] Expose `may_skip_review` and `is_patch` in apps/api/plane/app/serializers/release.py
- [ ] T136 [P] [US4] Show "Publish"/"Schedule" from `draft` when `may_skip_review` is true, a "Published without approval" badge, and an auto-unschedule toast (`@plane/blocks/toast`), in apps/web/components/releases/workflow/workflow-bar.tsx and apps/web/components/releases/list/releases-list.tsx
- [ ] T137 [US4] Add the `en` strings for the patch exemption to packages/i18n/src/locales/en/release.json

**Checkpoint**: Hotfix releases ship without an approver, and the exemption cannot be abused by renaming the version.

---

## Phase 9: User Story 6 - In-app "What's new" widget with identified readers and audiences (Priority: P2)

**Goal**: An embeddable loader and iframe panel show a badge, an unread count and the latest 20 entries. The customer backend identifies readers with HS256 tokens signed by a separate, rotatable identify secret. Identified readers see audience-targeted entries, keep a per-reader unread count, react, and send feedback that becomes an Intake item. Anonymous readers react only.

**Independent Test**: quickstart.md S5 steps 1–7. Embed the snippet in a test page and load it anonymously, as an `enterprise` reader, and with forged tokens. Check entries, unread counts, reactions, feedback, key regeneration and secret rotation.

### Tests for User Story 6

- [ ] T138 [P] [US6] Unit tests for identify tokens in apps/api/plane/tests/unit/utils/test_release_identify_token.py:
  - valid HS256 is accepted;
  - rejected: `alg: none`, RS256/ES256, signed with the widget key, signed with a rotated secret, expired, `exp−iat` > 24 h, `exp−now` > 24 h + leeway, missing `sub`/`aud`/`iat`/`exp`, wrong `aud`, `audiences` > 50;
  - `reader_key` hashing.
- [ ] T139 [P] [US6] Contract tests for the widget in apps/api/plane/tests/contract/app/test_changelog_widget_space.py:
  - anonymous entries (20, public, cacheable) and the wrong key → 404;
  - identified entries include targeted entries and are `private, no-store` with `Vary`;
  - responses alternating 50× between identified and anonymous readers never leak targeted entries to anonymous readers;
  - `seen`/`unread_count`;
  - reaction upsert (one per reader per entry), anonymous reaction by anon ID, throttling;
  - feedback creates an `IntakeIssue` (`source="CHANGELOG"`, title format, requester email); anonymous feedback → `SIGN_IN_REQUIRED`; feedback disabled → 404;
  - after key regeneration or secret rotation the old values are refused immediately;
  - the snippet contains no secret;
  - the secret is revealed only to admins.

### Implementation for User Story 6

- [ ] T140 [P] [US6] Implement `verify_identify_token(token, workspace, secret)` → `Reader | None` and `reader_key_for(workspace_id, sub)`/`anon_reader_key(anon_id)` per research R9 in apps/api/plane/utils/releases/identify.py. These derive data-model.md → `ChangelogReaction.reader_key` and `ChangelogReaderState.reader_key`
- [ ] T141 [US6] Add the admin endpoints `POST settings/widget-key/regenerate/` (new data-model.md → `ChangelogSettings.widget_key`; delete the cached key lookup), `POST settings/identify-secret/reveal/` (`Cache-Control: no-store`; activity `revealed`), `POST settings/identify-secret/rotate/` (`pcs_` secret stored with `encrypt_data` in data-model.md → `ChangelogSettings.identify_secret_encrypted`; set data-model.md → `ChangelogSettings.identify_secret_rotated_at`; activity value `"rotated"`) and `GET snippet/` (slug + widget key only) in apps/api/plane/app/views/release/changelog_settings.py, and register them in apps/api/plane/app/urls/release.py
- [ ] T142 [US6] Implement the widget key lookup (cached ≤ 60 s under a key that includes the widget key) and the public `GET widget/entries/?key=` (latest 20 public entries flattened, `theme`, `feedback_enabled`, cacheable via `cached_public_payload`) in apps/api/plane/space/views/changelog.py
- [ ] T143 [US6] Implement the reader endpoints in apps/api/plane/space/views/changelog.py. They use bearer token or `X-Changelog-Anon-Id`, are never cached, and send `private, no-store` + `Vary: Authorization, Cookie`:
  - `GET widget/me/entries/`: entries from `reader_view`, `unread_count` from data-model.md → `ChangelogReaderState.last_seen_at`, and `my_reaction`;
  - `POST widget/me/seen/`;
  - `PUT/DELETE widget/entries/{entry_id}/reaction/`: upsert on the unique `(release_item, reader_key)` with data-model.md → `ChangelogReaction.emoji` from the allowlist and data-model.md → `ChangelogReaction.reader_kind`; uses `ChangelogReactionThrottle`;
  - `POST widget/entries/{entry_id}/feedback/`: identified only, message 1–5,000 characters as plain text, `ChangelogFeedbackThrottle`.

  (depends on T140)
- [ ] T144 [US6] Implement `create_feedback_intake_item(settings, reader, release, entry, message)` in apps/api/plane/utils/releases/feedback.py, using the same model calls as apps/api/plane/space/views/intake.py. It creates `Issue` + `IntakeIssue` in data-model.md → `ChangelogSettings.feedback_project`'s intake with the fields of data-model.md §3.10, the title `Feedback on <release> — <entry>` truncated to 255, `created_by=None`, a link to the release, and an HTML-escaped message. When the project is missing or its intake is disabled, report `feedback_enabled=false`
- [ ] T145 [US6] Register the widget routes in apps/api/plane/space/urls/changelog.py
- [ ] T146 [P] [US6] Create the dependency-free loader apps/space/public/changelog-widget.js per contracts/widget-embed.md:
  - reads `window.PlaneChangelog`;
  - renders a badge in a closed Shadow DOM, with an optional `selector`;
  - creates the iframe panel at `/{slug}/changelog/widget?key=…`;
  - implements `identify(token)`, `open()`, `close()` and `on("unread", cb)`;
  - uses `postMessage` limited to the Space origin.
- [ ] T147 [P] [US6] Add the widget methods (public entries, me entries, seen, reaction, feedback) to packages/services/src/changelog/changelog-public.service.ts and its test file
- [ ] T148 [US6] Add widget state to apps/space/store/changelog.store.ts:
  - the identify token is received by `postMessage` only from `window.parent`;
  - the anon ID and last-seen time are kept in `localStorage` under the keys from contracts/widget-embed.md;
  - the store chooses between the public and reader endpoints, tracks the unread count, and reports it to the parent.
- [ ] T149 [P] [US6] Build the widget components in apps/space/components/changelog/widget/: `widget-panel.tsx` (theme auto/light/dark), `widget-entry.tsx`, `entry-reactions.tsx` (`@plane/blocks/emoji-reaction`, allowlist), `feedback-form.tsx` (shows "sign in through your product" for anonymous readers)
- [ ] T150 [US6] Create the iframe page apps/space/app/[workspaceSlug]/changelog/widget/page.tsx (depends on T148, T149)
- [ ] T151 [P] [US6] Create apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/widget/page.tsx with apps/web/components/settings/changelog/widget-settings.tsx: a copyable snippet, regenerate key, a separate "Identify secret" area with reveal and rotate (admin only), and the Node and Python signing examples from contracts/widget-embed.md. Extend changelog-settings.store.ts and changelog-settings.service.ts with `regenerateWidgetKey`, `revealSecret`, `rotateSecret` and `snippet`
- [ ] T152 [US6] Add the `en` strings for the widget panel and widget settings to packages/i18n/src/locales/en/release.json and packages/i18n/src/locales/en/workspace-settings.json

**Checkpoint**: The widget works for anonymous and identified readers with no cross-reader leakage, and Beamer's role is covered.

---

## Phase 10: User Story 7 - Preview unpublished releases on the real page (Priority: P3)

**Goal**: Signed-in workspace Members and Admins see the draft, in-review, approved and scheduled releases they can open, in place with a "Preview" ribbon, on the changelog page, release pages and widget. Preview data is fetched client-side from private, non-cacheable endpoints and is never in SSR HTML, shared caches, feeds or email.

**Independent Test**: quickstart.md S6. Load the same changelog URL repeatedly as a signed-in Member, as an anonymous reader and as a Guest. Only the Member sees preview entries, and the SSR HTML never contains them.

### Tests for User Story 7

- [ ] T153 [P] [US7] Contract tests for preview in apps/api/plane/tests/contract/app/test_changelog_preview_space.py:
  - a Member sees draft/in_review/approved/scheduled releases with `preview: true`;
  - a Guest, another workspace's member and an anonymous reader get `{"releases": []}`;
  - `Cache-Control: private, no-store`;
  - the public endpoints alternated with preview calls never contain preview content;
  - images point to authenticated in-app asset URLs, never `/assets/`;
  - feed and email are unaffected.

### Implementation for User Story 7

- [ ] T154 [US7] Add `render_preview_content(release, viewer)` to apps/api/plane/utils/releases/render.py. It uses the same sanitizer, but image URLs point to authenticated in-app asset URLs, and it includes `status` and `preview: true`
- [ ] T155 [US7] Implement `GET preview/`, `GET preview/releases/{version_slug}/` and `GET preview/widget/?key=` in apps/api/plane/space/views/changelog.py. They use `BaseSessionAuthentication`, CORS credentials only from the Space origin, Member/Admin only (others get an empty list), and only releases the viewer can open in Plane; responses are `private, no-store` and never cached. Register them in apps/api/plane/space/urls/changelog.py
- [ ] T156 [P] [US7] Add the preview methods (`credentials: "include"`) to packages/services/src/changelog/changelog-public.service.ts and its test file
- [ ] T157 [US7] Add a client-side preview overlay to apps/space/store/changelog.store.ts, fetched after hydration only
- [ ] T158 [P] [US7] Create apps/space/components/changelog/preview-ribbon.tsx and render preview releases in place in apps/space/app/[workspaceSlug]/changelog/page.tsx, apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx and apps/space/components/changelog/widget/widget-panel.tsx (only after hydration; never in loaders)
- [ ] T159 [US7] Add the `en` strings for the preview ribbon to packages/i18n/src/locales/en/release.json

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Programmatic access (FR-046), the full permission matrix, translations, repository checks and end-to-end validation

- [ ] T160 [P] Contract tests for API-key access per contracts/external-api-v1.md in apps/api/plane/tests/contract/api/test_release_api_key.py:
  - create, list and detail;
  - paste with the uniform unresolved result for `BILL-97`;
  - `SELF_REVIEW_NOT_ALLOWED` on approving one's own release;
  - publish gating;
  - activity `via: "api"`;
  - settings, widget key and secret are not exposed.
- [ ] T161 Create the external API serializers in apps/api/plane/api/serializers/release.py. They reuse the validation of the app serializers for data-model.md → `Release.name`, `Release.version` and `Release.version_slug`. Expose data-model.md → `Issue.release_note_html`, `Issue.release_note_json` and the read-only `Issue.release_note_stripped` in apps/api/plane/api/serializers/issue.py
- [ ] T162 Implement the v1 views mirroring the in-app endpoints, with `APIKeyAuthentication`, the shared `workflow.py`/`resolve.py`/`permissions.py` and `via="api"`, documented with drf-spectacular, in apps/api/plane/api/views/release.py, and register them in apps/api/plane/api/urls/release.py (depends on T161)
- [ ] T163 [P] Contract tests for the full FR-045 permission matrix in apps/api/plane/tests/contract/app/test_release_permissions_app.py. Cover every row for Admin, Member, owner, editor, approver, Guest and anonymous, including a demoted editor losing access and an admin who still cannot approve a release they edit
- [ ] T164 Translate every new key in `release.json`, `workspace-settings.json` and `work-item.json` into all locales under packages/i18n/src/locales/<lang>/ using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`
- [ ] T165 [P] Check that every new `.py`/`.ts`/`.tsx` file has the `COPYRIGHT.txt` header (see COPYRIGHT_CHECK.md)
- [ ] T166 Run `pnpm check` (format, lint, types), `pnpm turbo run test --filter=@plane/services`, and `cd apps/api && uv run ruff check .`, then fix the findings
- [ ] T167 Run the backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` plus the `-k "release or changelog"` subsets, and check that `makemigrations --check --dry-run` is clean
- [ ] T168 Run the quickstart.md manual scenarios S1–S8 and the performance spot checks in §5 (SC-005, SC-006), and record the results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories (single migration, flag, permissions, URL mounting).
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on US1 (items must exist in a release; `item.py` and `release.py` serializers are extended).
- **US3 (Phase 5)**: Depends on US1 (a release with items) and, for rendering, on US2's `draft.py`/`sections.py` (default sections and notes in snapshots).
- **US5 (Phase 6)**: Depends on US3 (live snapshots, publication hook).
- **US8 (Phase 7)**: Depends on US5 (settings serializer, view and page) and US3 (approver endpoints).
- **US4 (Phase 8)**: Depends on US3 (workflow). Its UI toggle lives in the US8 approval settings.
- **US6 (Phase 9)**: Depends on US5 (public endpoints, settings) and US8 (audiences).
- **US7 (Phase 10)**: Depends on US5 (Space pages) and US6 (widget panel, for widget preview).
- **Polish (Phase 11)**: Depends on all desired stories. T160–T162 (external API) can start once US1 and US3 are done.

### User Story Dependencies (completion order)

```text
Setup → Foundational → US1 → US2 → US3 → US5 ─┬→ US8 → US6 → US7
                                               │
                              US3 ─────────────┴→ US4 (after US8 for the toggle UI)
```

Each story is still independently testable at its checkpoint using its quickstart.md scenario. The dependencies above are build-order dependencies, not test-time coupling.

### Within Each User Story

- Write the tests listed for the story first and confirm they fail.
- Order: domain utils → serializers → views → URLs → services → stores → components → pages → strings.
- Files shared across stories (`app/serializers/release.py`, `app/views/release/item.py`, `utils/releases/workflow.py`, `space/views/changelog.py`, `apps/web/app/routes/core.ts`, `release.json`) are edited sequentially. Tasks touching them carry no [P].

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001.
- Foundational: T007, T008, T009 in parallel (T006 runs alongside them since it is a different file); after the migration, T012–T018 and T020–T022 in parallel.
- US1: tests T023–T025 together; T026, T027, T030 and T033 in parallel; T037 and T039 (UI components) in parallel with the backend work.
- US2: tests T042–T044; T045–T048 together; T056 and T058 in parallel with the backend work.
- US3: tests T062–T067 together; T068, T070, T072 and T073 together; T082, T084, T086, T088 and T089 in parallel with the publisher work.
- US5: tests T091–T095 together; T096, T097 and T105 together; T108, T109, T112, T114 and T115 in parallel.
- US8, US6, US7: test tasks together; frontend components marked [P] in parallel with the backend.
- After US5, US8 and US4 can proceed in parallel by different developers (different files, apart from `workflow.py`, which US4 owns).

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract tests for release CRUD/list/editors in apps/api/plane/tests/contract/app/test_release_crud_app.py"
Task: "Contract tests for items add/paste/search in apps/api/plane/tests/contract/app/test_release_items_paste_app.py"
Task: "Vitest tests for ReleaseService in packages/services/src/release/release.service.test.ts"

# Launch independent building blocks together:
Task: "Implement search_items/resolve_paste in apps/api/plane/utils/releases/resolve.py"
Task: "Create ReleaseSerializer/ReleaseEditorSerializer in apps/api/plane/app/serializers/release.py"
Task: "Implement editors endpoints in apps/api/plane/app/views/release/editor.py"
Task: "Implement ReleaseService in packages/services/src/release/release.service.ts"
Task: "Build releases list UI in apps/web/components/releases/list/"
```

## Parallel Example: User Story 3

```bash
Task: "Unit tests for scheduling in apps/api/plane/tests/unit/utils/test_release_scheduling.py"
Task: "Unit tests for sanitization in apps/api/plane/tests/unit/utils/test_release_render_sanitize.py"
Task: "Unit tests for image copy in apps/api/plane/tests/unit/bg_tasks/test_release_image_fetch.py"
Task: "Unit tests for publisher in apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py"

Task: "Add is_always_blocked_ip in apps/api/plane/utils/ip_address.py"
Task: "Implement local_to_utc in apps/api/plane/utils/releases/scheduling.py"
Task: "Implement render_snapshot_content in apps/api/plane/utils/releases/render.py"
Task: "Implement approval_diff in apps/api/plane/utils/releases/diff.py"
```

## Parallel Example: User Story 5

```bash
Task: "Implement visibility in apps/api/plane/utils/releases/visibility.py"
Task: "Implement RSS/Atom rendering in apps/api/plane/utils/releases/feed.py"
Task: "Create email templates in apps/api/templates/emails/changelog/"
Task: "Build Space changelog components in apps/space/components/changelog/"
Task: "Create feed resource routes in apps/space/app/[workspaceSlug]/changelog/feed.xml/route.ts and atom.xml/route.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational, including the single migration).
2. Complete Phase 3 (US1). Releases become an internal release-tracking object that replaces "modules used as releases".
3. **STOP and VALIDATE** with quickstart.md S1, then deploy behind the `releases` flag (beta allowlist).

### Incremental Delivery

1. US1 → internal release tracking (MVP).
2. US2 → notes, drafts and sections (internal value: notes are written in Plane).
3. US3 → review and exactly-once, embargo-safe publishing (webhook consumers can already use it).
4. US5 → the public changelog, feeds and email (the first customer-facing release; replaces Headway).
5. US8 → full settings and audience targeting.
6. US4 → patch exemption.
7. US6 → the in-app widget (replaces Beamer).
8. US7 → preview (highest leak risk, built last on stable public surfaces).
9. Polish → external API, permission matrix, translations, checks, quickstart.

### Parallel Team Strategy

1. The whole team completes Setup and Foundational together (the migration is a single serialized step).
2. Then:
   - Developer A works on the backend of US1 → US2 → US3 (the workflow owner, who also does US4 later);
   - Developer B works on the web app UI of US1 → US2 → US3;
   - Developer C starts the Space UI scaffolding for US5 (components, routes, service) against contracts/public-api.md, then the US5 backend once US3's claim exists.
3. After US5: Developer A does US4, Developer B does US8, and Developer C does US6, then US7.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- The [Story] label maps each task to its spec user story for traceability.
- Decisions made without a reviewer (recorded here because nobody was available to answer questions):
  1. Tests are included because AGENTS.md requires unit tests for all features (plan gate G1).
  2. All models are in Foundational because of the single-migration rule.
  3. Phases follow the plan's delivery order (US5 before the P2 stories; US8 before US4 and US6, because audiences and settings are needed by the widget).
  4. The general changelog settings page (enable and branding) is built in US5, so US5's acceptance scenario 1 is testable there. The remaining settings are in US8.
  5. The approver list backend is built in US3, so its test (an approver who is also an editor) is runnable.
  6. The external API v1 (FR-046) is in Polish because it mirrors several stories.
  7. Two helper modules not named in the plan's structure were added to keep files focused: `utils/releases/activity.py` (activity writer used from US1 on) and `utils/releases/feedback.py` (Intake creation for US6).
- Commit after each task or logical group; stop at any checkpoint to validate a story independently.
