---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but `AGENTS.md` requires unit tests for every feature and plan.md / research R24 name the suites (unit, contract with role matrix, embargo, audience, cache isolation). Test tasks come first in each story; write them so they fail before the implementation exists.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Stories appear in priority order (P1 → P2 → P3); inside P2 the order follows plan.md (5, 11, 6, 7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US11)
- Every task names the files it touches

## Path Conventions

Monorepo, paths from the repository root:

- API: `apps/api/plane/` (models in `db/models/`, signed-in endpoints in `app/`, public endpoints in `space/`, v1 in `api/`, Celery tasks in `bgtasks/`, domain logic in `utils/releases/`, tests in `tests/unit/` and `tests/contract/`)
- Web: `apps/web/` · Space: `apps/space/` · Admin: `apps/admin/`
- Shared packages: `packages/types`, `packages/constants`, `packages/services`, `packages/i18n`, new `packages/changelog-widget`

Rules that apply to every task (from `AGENTS.md`): new `.py`, `.ts`, `.tsx` files carry the `COPYRIGHT.txt` header; backend dependencies only through uv; migrations only through `makemigrations` (never edit `apps/api/migrations_lockfile.txt` by hand); primitives from `@makeplane/propel`, composites from `@plane/blocks`; locale files are changed with the `translate` skill and every locale keeps the same keys.

Field constraints are not repeated here. A task that implements a constrained field cites it as data-model.md `Entity.field`; the definition in [data-model.md](./data-model.md) is authoritative.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, the new package, settings and shared type/constant/string scaffolding

- [X] T001 Add Pillow with `cd apps/api && uv add pillow==<current stable release>` and commit both `apps/api/pyproject.toml` and `apps/api/uv.lock` (plan.md Complexity Tracking; research R10)
- [X] T002 [P] Scaffold the workspace package `@plane/changelog-widget` in `packages/changelog-widget/` (`package.json` with no runtime dependencies, `tsconfig.json`, `tsdown.config.ts` building one self-contained file, `vitest.config.ts`, `src/index.ts`) and add a build step that copies the output to `apps/space/public/changelog/widget.js` (research R11)
- [X] T003 [P] Add operator settings `CHANGELOG_IMAGE_MAX_BYTES`, `CHANGELOG_PUBLISH_CHECK_INTERVAL_SECONDS`, `CHANGELOG_EDGE_CACHE_SECONDS` (capped at 300), `CHANGELOG_IMAGE_BLOCKED_NETWORKS`, `RELEASES_ROLLOUT` and the throttle rates for scopes `changelog_read`, `changelog_react`, `changelog_feedback`, `changelog_subscribe` in `apps/api/plane/settings/common.py`, and document them in `apps/api/.env.example` (research R7, R15, R17; FR-086)
- [X] T004 [P] Add shared TypeScript types for releases, items, sections, capabilities, activity and publish log in `packages/types/src/release.ts`, and for changelog settings, audiences, approvers, subscribers, public snapshot payload and widget entries in `packages/types/src/changelog.ts`; export both from `packages/types/src/index.ts` (shapes from contracts/app-api.md, contracts/public-api.md and the data-model.md `ReleaseSnapshot.payload` structure)
- [X] T005 [P] Add constants (release statuses, review-skipped reasons, added-via values, image failure reasons, reaction emoji list, limits for paste / note / feedback / feed / widget) in `packages/constants/src/release.ts` and export from `packages/constants/src/index.ts`, mirroring the enumerations in data-model.md (`Release.status`, `Release.review_skipped_reason`, `ReleaseItem.added_via`, `ReleaseImage.failure_reason`, `ChangelogReaction.emoji`) and its "Validation rules drawn from requirements"
- [X] T006 [P] Create the i18n namespaces `releases` and `changelog`: add `releases.json` and `changelog.json` to `packages/i18n/src/locales/en/` and to every other locale directory with identical keys, register them in `packages/i18n/src/constants/namespaces.ts`, and run `pnpm --filter=@plane/i18n sync:check`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The schema (one migration for the whole feature, as plan.md requires), the feature switch, the single access module and the shared scaffolding every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create the `Release` and `ReleaseEditor` models with their indexes and model-level validation in `apps/api/plane/db/models/release.py`, exactly as defined in data-model.md: `Release.workspace`, `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.owner_ids_since_draft`, `Release.intro_html`, `Release.audience_ids`, `Release.requires_approval_at_submit`, `Release.submitted_by`, `Release.submitted_at`, `Release.approved_by`, `Release.approved_at`, `Release.review_skipped`, `Release.review_skipped_reason`, `Release.publish_at`, `Release.publish_timezone`, `Release.scheduled_by`, `Release.published_at`, `Release.published_by`, `Release.has_pending_changes`, `Release.email_fanout_at`, `Release.webhook_sent_at`, `Release.archived_at`, `Release.archived_by`, `Release.status_before_archive`, `Release.added_by_paste_count`, `Release.item_count_at_publish`, `Release.draft_note_count_at_publish`; `ReleaseEditor.release`, `ReleaseEditor.user`, `ReleaseEditor.added_by`
- [X] T008 Add `ReleaseSection`, `ReleaseItem` and `IssueReleaseNote` to `apps/api/plane/db/models/release.py` as defined in data-model.md: `ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.source_label_name`, `ReleaseSection.intro_html`, `ReleaseSection.sort_order`, `ReleaseSection.audience_ids`, `ReleaseSection.is_default`; `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.is_section_manual`, `ReleaseItem.sort_order`, `ReleaseItem.audience_ids`, `ReleaseItem.added_by`, `ReleaseItem.added_via`; `IssueReleaseNote.issue`, `IssueReleaseNote.note_html`, `IssueReleaseNote.note_stripped`, `IssueReleaseNote.updated_from_release` (separate table on purpose, research R2 — add no column to `Issue`)
- [X] T009 Add `ReleaseSnapshot`, `ReleaseSlug`, `ReleaseImage`, `ReleasePublishLog` and `ReleaseActivity` to `apps/api/plane/db/models/release.py` as defined in data-model.md: `ReleaseSnapshot.release`, `ReleaseSnapshot.version`, `ReleaseSnapshot.is_current`, `ReleaseSnapshot.payload`, `ReleaseSnapshot.created_by`, `ReleaseSnapshot.reason`; `ReleaseSlug.workspace`, `ReleaseSlug.slug`, `ReleaseSlug.release`, `ReleaseSlug.is_current`; `ReleaseImage.release`, `ReleaseImage.source_kind`, `ReleaseImage.source_url_hash`, `ReleaseImage.source_url`, `ReleaseImage.token`, `ReleaseImage.status`, `ReleaseImage.failure_reason`, `ReleaseImage.response_status`, `ReleaseImage.content_type`, `ReleaseImage.size`, `ReleaseImage.storage_key`; `ReleasePublishLog.release`, `ReleasePublishLog.snapshot`, `ReleasePublishLog.entries`, `ReleasePublishLog.images_over_limit`; `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.detail`, `ReleaseActivity.created_at`. `ReleaseActivity.save()` refuses updates (FR-083)
- [X] T010 [P] Create `ChangelogSettings`, `ChangelogApprover`, `ChangelogAudience` and `ChangelogSettingsActivity` in `apps/api/plane/db/models/changelog.py` as defined in data-model.md: `ChangelogSettings.workspace`, `ChangelogSettings.is_enabled`, `ChangelogSettings.is_feature_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_url`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skips_review`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.trusted_preview_origins`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.cache_generation`; `ChangelogApprover.workspace`, `ChangelogApprover.user`; `ChangelogAudience.workspace`, `ChangelogAudience.key`, `ChangelogAudience.name`; `ChangelogSettingsActivity.workspace`, `ChangelogSettingsActivity.actor`, `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.old_value`, `ChangelogSettingsActivity.new_value`, `ChangelogSettingsActivity.created_at` (append-only, FR-084). Include a `get_or_create_for_workspace` helper on `ChangelogSettings`
- [X] T011 Add `ChangelogSubscriber`, `ChangelogEmailDelivery`, `ChangelogReader`, `ChangelogReaction` and `ChangelogMetricDaily` to `apps/api/plane/db/models/changelog.py` as defined in data-model.md: `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribe_token`, `ChangelogSubscriber.unsubscribed_at`; `ChangelogEmailDelivery.release`, `ChangelogEmailDelivery.subscriber`, `ChangelogEmailDelivery.status`, `ChangelogEmailDelivery.open_token`, `ChangelogEmailDelivery.opened_at`; `ChangelogReader.workspace`, `ChangelogReader.kind`, `ChangelogReader.external_id`, `ChangelogReader.last_seen_at`; `ChangelogReaction.release`, `ChangelogReaction.item`, `ChangelogReaction.reader`, `ChangelogReaction.emoji`; `ChangelogMetricDaily.workspace`, `ChangelogMetricDaily.date`, `ChangelogMetricDaily.metric`, `ChangelogMetricDaily.count`
- [X] T012 [P] Apply the "Changes to existing models" table of data-model.md: `Webhook.release` in `apps/api/plane/db/models/webhook.py`; the new `FileAsset.EntityTypeContext` values and the nullable `FileAsset.release` in `apps/api/plane/db/models/asset.py`; the new `SourceType` value `CHANGELOG_WIDGET` in `apps/api/plane/db/models/intake.py`
- [X] T013 Export the new models from `apps/api/plane/db/models/__init__.py`, then generate the single migration with `uv run python manage.py makemigrations db -n releases_changelog` (expected `apps/api/plane/db/migrations/0126_releases_changelog.py`) and commit it together with the rewritten `apps/api/migrations_lockfile.txt` (depends on T007–T012)
- [X] T014 [P] Register the instance configuration keys `ENABLE_RELEASES`, `CHANGELOG_INTERNAL_IMAGE_HOSTS_ENABLED` and `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` (data-model.md "Changes to existing models", `InstanceConfiguration`) with their defaults in `apps/api/plane/utils/instance_config_variables/core.py` (research R17)
- [X] T015 [P] Move the existing "may view a work item" rule (`_visible_issues_q`) into `apps/api/plane/utils/issue_visibility.py` and import it from its current callers in `apps/api/plane/app/views/workspace/user.py` and `apps/api/plane/app/views/search/` without changing behaviour (research R1, F1); the existing tests must still pass
- [X] T016 Implement the feature switch `releases_enabled(workspace)` in `apps/api/plane/utils/releases/feature.py` (create `apps/api/plane/utils/releases/__init__.py`): instance key `ENABLE_RELEASES`, and under `RELEASES_ROLLOUT=allowlist` the workspace's `ChangelogSettings.is_feature_enabled` from data-model.md (research R17; FR-085)
- [X] T017 [P] Implement version parsing, patch detection, list ordering and public-address slug generation (reserved words, numeric suffixes) in `apps/api/plane/utils/releases/versioning.py`, filling data-model.md `Release.version_major`, `Release.version_minor`, `Release.version_patch` and producing values for `ReleaseSlug.slug` (research R18, R19; FR-002, FR-014)
- [X] T018 Implement the single access module in `apps/api/plane/utils/releases/access.py`: capability set for (user, release) computed per request from the active workspace role, owner, `ReleaseEditor` rows, `ChangelogApprover` rows and approver eligibility using data-model.md `Release.owner_ids_since_draft` and `Release.submitted_by`; rows of people who are no longer Member/Admin are ignored; lookups always take the workspace from the URL (research R3; FR-003, FR-005, FR-029, FR-031, FR-080)
- [X] T019 Create the workflow scaffolding in `apps/api/plane/utils/releases/workflow.py`: a `select_for_update` transaction helper for a release and `record_activity()` writing `ReleaseActivity` rows with the verbs listed for data-model.md `ReleaseActivity.verb` (research R4; FR-083)
- [X] T020 Create the shared view mixin (feature switch first → `404`, then `allow_permission([ROLE.ADMIN, ROLE.MEMBER], level="WORKSPACE")`, workspace-scoped lookups, error shape and codes from contracts/app-api.md) in `apps/api/plane/app/views/release/base.py`, create `apps/api/plane/app/views/release/__init__.py`, `apps/api/plane/app/views/changelog/__init__.py`, `apps/api/plane/app/urls/release.py` and `apps/api/plane/app/urls/changelog.py`, and include both URL modules in `apps/api/plane/app/urls/__init__.py`
- [X] T021 [P] Expose the per-workspace `releases` flag through the existing instance/workspace configuration response in `apps/api/plane/license/api/views/instance.py` and read it in `apps/web/store/instance.store.ts` so the web app can hide the feature (research R17)
- [X] T022 [P] Add factories and fixtures for releases, sections, items, release notes, changelog settings, audiences and the role set (Admin, two Members, Guest, other-workspace user) to `apps/api/plane/tests/factories.py` and `apps/api/plane/tests/conftest.py`
- [X] T023 [P] Unit tests for version parsing/ordering/slugs, the capability matrix and the feature switch in `apps/api/plane/tests/unit/utils/releases/test_versioning.py`, `test_access.py` and `test_feature.py` (create `apps/api/plane/tests/unit/utils/releases/__init__.py`); cover the version edge cases in spec.md "Edge Cases"
- [X] T024 [P] Model tests for the uniqueness rules and append-only behaviour (data-model.md `ReleaseItem` unique `(release, issue)`, `ReleaseEditor` unique `(release, user)`, `ReleaseSlug.slug`, `ReleaseImage.token`, `ReleaseActivity`, `ChangelogSettingsActivity`) in `apps/api/plane/tests/unit/models/test_release_models.py`

**Checkpoint**: Schema migrated, feature switch and access module in place — user stories can start

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) 🎯 MVP

**Goal**: Members create a release, add work items by search and by pasting up to 500 identifiers or links, see unresolved entries in one uniform "not found" list, and manage editors and ownership.

**Independent Test**: Create a release, add items from three projects through search and paste, invite an editor, and confirm the release appears in the Releases list with the right items, owner, editors and status `draft` (quickstart.md scenario 1).

### Tests for User Story 1

> Write these first; they must fail before the implementation exists

- [X] T025 [P] [US1] Unit tests for paste parsing and uniform resolution (500 limit checked before any lookup, identifier and link forms, other-workspace links, missing vs hidden indistinguishable) in `apps/api/plane/tests/unit/utils/releases/test_paste.py`
- [X] T026 [P] [US1] Contract tests for `releases/` list/create/retrieve/patch/archive and `activity/` with the role matrix (Admin, Member, Guest, other workspace, anonymous), list filters and sort, cross-workspace ids → `404` in `apps/api/plane/tests/contract/app/test_release_app.py`
- [X] T027 [P] [US1] Contract tests for items, `resolve-paste/`, `work-item-search/`, editors and `transfer-ownership/` (acceptance scenarios 3–6 and 8; an item in two releases; Guest/non-member editor refused; owner or editor who becomes a Guest loses access at once) in `apps/api/plane/tests/contract/app/test_release_items_app.py`
- [X] T028 [P] [US1] Contract tests for the v1 endpoints in contracts/v1-api-and-webhook.md (token user's rights only, uniform `not_found`, `409` when published/archived) in `apps/api/plane/tests/contract/api/test_release_api.py`

### Implementation for User Story 1

- [X] T029 [US1] Implement paste parsing and single-query resolution with the shared visibility rule in `apps/api/plane/utils/releases/paste.py` (research R1, R20; FR-007, FR-008)
- [X] T030 [US1] Create release serializers in `apps/api/plane/app/serializers/release.py` (export from `apps/api/plane/app/serializers/__init__.py`): list and detail output with `capabilities`, item output applying the "Item visibility" rule of contracts/app-api.md (FR-016–FR-018), and write serializers validating data-model.md `Release.name`, `Release.version`, `Release.target_date` and `Release.owner`
- [X] T031 [US1] Implement `GET/POST releases/`, `GET/PATCH releases/{release_id}/` and `POST releases/{release_id}/archive/` in `apps/api/plane/app/views/release/base.py` with routes in `apps/api/plane/app/urls/release.py`: creator becomes owner, version parts stored through `versioning.py`, filters and sort of FR-012 (project filter limited to the caller's projects), archive sets data-model.md `Release.status_before_archive`, `Release.archived_at`, `Release.archived_by`; every write records activity
- [X] T032 [US1] Implement `POST/DELETE releases/{release_id}/editors/` and `POST releases/{release_id}/transfer-ownership/` in `apps/api/plane/app/views/release/base.py` (routes in `apps/api/plane/app/urls/release.py`), appending to data-model.md `Release.owner_ids_since_draft` on every ownership change (FR-004, FR-031)
- [X] T033 [US1] Implement `work-item-search/`, `POST items/`, `items/resolve-paste/`, and `DELETE items/{item_id}/` in `apps/api/plane/app/views/release/item.py` (routes in `apps/api/plane/app/urls/release.py`): visibility rule on every way of adding, the default *Other* section created on demand, data-model.md `ReleaseItem.added_via` and `Release.added_by_paste_count` recorded, `409` when published or archived (FR-006–FR-011)
- [X] T034 [US1] Implement read-only `GET releases/{release_id}/activity/` in `apps/api/plane/app/views/release/base.py`, showing only counts for work items the caller may not see unless the caller is a participant (contracts/app-api.md)
- [X] T035 [P] [US1] Implement the v1 surface (`GET/POST releases/`, `GET releases/{release_id}/`, `POST releases/{release_id}/items/`) in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/serializers/release.py` and `apps/api/plane/api/urls/release.py` (register in `apps/api/plane/api/urls/__init__.py`), reusing `feature.py`, `access.py` and `paste.py` (FR-009, FR-082)
- [X] T036 [P] [US1] Add the app API client for releases, items, paste, editors and activity in `apps/web/services/release.service.ts`
- [X] T037 [P] [US1] Add the version-parsing mirror (badge parts, sort key) with Vitest tests in `packages/services/src/release/version.ts` and `packages/services/src/release/version.test.ts`, exported from `packages/services/src/index.ts`
- [X] T038 [US1] Create the MobX release store (list with filters, detail, items, people) in `apps/web/store/release/` and register it in `apps/web/store/root.store.ts`
- [X] T039 [US1] Register the routes `releases` and `releases/:releaseId` in `apps/web/app/routes/core.ts` and add the *Releases* workspace sidebar entry in `packages/constants/src/workspace.ts`, shown only to Members/Admins and only when the feature flag is on (FR-003, FR-085)
- [X] T040 [US1] Build the Releases list page in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx` with `apps/web/components/releases/list/` (status/project/owner/target-date filters, version badge, sort, create-release modal)
- [X] T041 [US1] Build the release editor shell in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx` with `apps/web/components/releases/editor/` (header with name/version/target date, item rows with identifier, title, state, assignees and labels where returned, search picker, remove item)
- [X] T042 [US1] Build the paste dialog (500-entry limit message, added / already in release / not found lists with identical wording for every unresolved entry) in `apps/web/components/releases/paste-dialog.tsx`
- [X] T043 [US1] Build owner and editor management (invite, remove, transfer ownership) in `apps/web/components/releases/people.tsx`
- [X] T044 [US1] Add the strings used by T040–T043 to `packages/i18n/src/locales/en/releases.json`, translate them into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Releases can be created and assembled in the app and through v1

---

## Phase 4: User Story 2 - Write release notes where the work happens (Priority: P1)

**Goal**: A Release note on every work item, shown and editable in the release editor (also by editors outside the item's project), with deterministic drafts, sections from the workspace section map, intros, ordering and uploaded/pasted images.

**Independent Test**: On a release with items from several projects, edit notes from both the work item and the release editor, confirm the change shows in both places and in the work item's activity, and confirm section grouping follows the section map (quickstart.md scenario 2).

### Tests for User Story 2

- [X] T045 [P] [US2] Unit tests for note sanitizing on save, the 2,000-character limit on stripped text, the deterministic draft (title + first paragraph) and removal of active content in `apps/api/plane/tests/unit/utils/releases/test_render_notes.py`
- [X] T046 [P] [US2] Contract tests for `projects/{project_id}/issues/{issue_id}/release-note/` and `releases/{release_id}/items/{item_id}/note/` (acceptance scenarios 1, 2, 4, 5: edit without project membership, activity naming the release, refusal after the item is removed, normal work-item endpoint still refused) in `apps/api/plane/tests/contract/app/test_release_note_app.py`
- [X] T047 [P] [US2] Contract tests for sections, item moves/reordering, section-map placement (first mapping wins, *Other* fallback), intros, the non-participant view (rendered note only) and release assets (served only when referenced, size limit, verification on confirm) in `apps/api/plane/tests/contract/app/test_release_sections_app.py`

### Implementation for User Story 2

- [X] T048 [US2] Implement note handling in `apps/api/plane/utils/releases/render.py`: save-time sanitizing for data-model.md `IssueReleaseNote.note_html`, `Release.intro_html` and `ReleaseSection.intro_html`, the length check on `IssueReleaseNote.note_stripped`, the deterministic draft and the safe rendered note returned to the app (research R8, R21; FR-019, FR-021, FR-027)
- [X] T049 [P] [US2] Implement section-map placement in `apps/api/plane/utils/releases/sections.py`: place items by label using data-model.md `ChangelogSettings.section_map` (default map when no settings row exists), set `ReleaseSection.source_label_name` and `ReleaseSection.is_default`, and never re-place items whose `ReleaseItem.is_section_manual` is set (FR-024)
- [X] T050 [US2] Implement `GET/PATCH projects/{project_id}/issues/{issue_id}/release-note/` in `apps/api/plane/app/views/release/note.py` (routes in `apps/api/plane/app/urls/release.py`) with the existing work-item view/edit permissions and an `IssueActivity` row with `field="release_note"` (FR-019, FR-023)
- [X] T051 [US2] Implement `PATCH releases/{release_id}/items/{item_id}/note/` in `apps/api/plane/app/views/release/note.py`: writes only the `IssueReleaseNote` of an item that is in the release in the same transaction, sets data-model.md `IssueReleaseNote.updated_from_release`, writes work-item activity naming the release and a release `note_edited` activity (FR-022, FR-023)
- [X] T052 [US2] Implement `POST/PATCH/DELETE releases/{release_id}/sections/` and `PATCH releases/{release_id}/items/{item_id}/` (`section_id`, `sort_order`, `audience_ids`) in `apps/api/plane/app/views/release/item.py`, call `sections.py` when items are added (T033), move items to *Other* when a section is deleted, validate `audience_ids` against the workspace's audiences, and accept `intro_html` and `audience_ids` on `PATCH releases/{release_id}/` in `apps/api/plane/app/views/release/base.py` (FR-025, FR-078)
- [X] T053 [US2] Extend the release detail serializer in `apps/api/plane/app/serializers/release.py` with `note_html`, `is_draft_note`, draft text only for permitted viewers, `unreviewed_draft_count`, and "unavailable" rows for work items that were deleted, archived or moved (FR-017, FR-020, FR-021; spec.md "Edge Cases")
- [X] T054 [P] [US2] Implement content verification for stored images (leading bytes plus Pillow decode with a pixel limit; PNG, JPEG, GIF, WebP only; size limit `CHANGELOG_IMAGE_MAX_BYTES`) as `verify_image()` in `apps/api/plane/utils/releases/image_fetch.py`, producing the value for data-model.md `ReleaseImage.content_type` (research R10; FR-048, FR-053)
- [X] T055 [US2] Implement `POST releases/{release_id}/assets/`, `PATCH .../assets/{asset_id}/` (verify on confirm with T054) and `GET .../assets/{asset_id}/` (only when referenced by content currently in the release) in `apps/api/plane/app/views/release/asset.py`, and accept `entity_type=ISSUE_RELEASE_NOTE` bound to the work item in `apps/api/plane/app/views/asset/v2.py` (research R21; FR-018, FR-026, FR-053)
- [X] T056 [US2] Add the Release note block (reduced `@plane/editor` extension set, character counter, limit message) in `apps/web/components/issues/release-note/root.tsx` and mount it under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`; add the note calls to `apps/web/services/release.service.ts`
- [X] T057 [US2] Show `release_note` changes (actor, time, source release) in the work-item activity in `apps/web/components/issues/issue-detail/issue-activity/`
- [X] T058 [US2] Add note editing to the release editor rows in `apps/web/components/releases/editor/` (inline editor, *Draft from work item* marker, unreviewed-draft count, image upload and paste through the release asset endpoints, unavailable rows, rendered-note-only rows for non-participants)
- [X] T059 [US2] Add sections to the release editor in `apps/web/components/releases/editor/sections.tsx` (drag items between sections, reorder items and sections, add/rename/delete sections, release intro and section intros) and the matching actions in `apps/web/store/release/`
- [X] T060 [US2] Add the strings used by T056–T059 to `packages/i18n/src/locales/en/releases.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Notes can be written on work items and in the release editor; sections and drafts work

---

## Phase 5: User Story 3 - Review, approve and publish, now or on a schedule (Priority: P1)

**Goal**: Submit → approve / send back → schedule or publish now, exactly once, with the published snapshot, the `release.published` webhook, approver notifications, re-review on new or wider content, and a complete activity feed.

**Independent Test**: With approval required, take a minor release through submit → approve → schedule → automatic publish, and verify each transition, who may perform it and the activity entries (quickstart.md scenario 3, steps 1–6).

### Tests for User Story 3

- [X] T061 [P] [US3] Unit tests for every row of the data-model.md "State transitions" table that does not involve the patch exception, approver eligibility, re-review on effective visibility (item added, targeting removed, audience added, move to a less restricted section, targeted section deleted), pending changes on published releases, and schedule time resolution (past, non-existent, ambiguous local times) in `apps/api/plane/tests/unit/utils/releases/test_workflow.py`
- [X] T062 [P] [US3] Unit tests for snapshot building and the public sanitizer (scripts, frames, event handlers, non-web links, mentions → text, embeds dropped, `img` limited to changelog image addresses) and for audience filtering at release/section/item level in `apps/api/plane/tests/unit/utils/releases/test_render_snapshot.py` and `test_entitlement.py`
- [X] T063 [P] [US3] Unit tests for the sweep and `publish_release` (never before `publish_at`, concurrent and repeated triggers → one snapshot and one webhook delivery, preconditions re-checked, changelog disabled or feature off → stays `scheduled`, overdue releases published on resume) in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`
- [X] T064 [P] [US3] Contract tests for `submit/`, `approve/`, `send-back/`, `withdraw-approval/`, `schedule/` (with and without `confirm`), `publish/`, `unschedule/` and `publish-log/` with the role matrix and the `409`/`403` codes of contracts/app-api.md (acceptance scenarios 1–8, 10) in `apps/api/plane/tests/contract/app/test_release_review_app.py`
- [X] T065 [P] [US3] Contract tests for `changelog-settings/` (admin only, identity secret never in a response, every change recorded), `changelog-settings/approvers/` and `changelog/config/` in `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`

### Implementation for User Story 3

- [X] T066 [P] [US3] Implement widget-key and identity-secret generation and encrypted storage (treating a failed decryption as "no secret") in `apps/api/plane/utils/releases/tokens.py`, producing data-model.md `ChangelogSettings.widget_key` and `ChangelogSettings.identity_secret_encrypted` (research R12, F12)
- [X] T067 [US3] Implement `GET/PATCH changelog-settings/` in `apps/api/plane/app/views/changelog/settings.py` with `apps/api/plane/app/serializers/changelog.py` and routes in `apps/api/plane/app/urls/changelog.py`: admin only, fields `is_enabled`, `require_approval` (data-model.md `ChangelogSettings.is_enabled`, `ChangelogSettings.require_approval`), key and secret created on first enable (T066), the secret never serialized, every change written to `ChangelogSettingsActivity` and bumping `ChangelogSettings.cache_generation` when public output is affected (FR-028, FR-054, FR-084)
- [X] T068 [US3] Implement `GET/POST changelog-settings/approvers/`, `DELETE changelog-settings/approvers/{user_id}/` (Member/Admin users only) in `apps/api/plane/app/views/changelog/approvers.py` and the Member-readable `GET changelog/config/` in `apps/api/plane/app/views/changelog/settings.py` (FR-029)
- [X] T069 [P] [US3] Implement effective visibility and audience filtering in `apps/api/plane/utils/releases/entitlement.py`: combine data-model.md `Release.audience_ids`, `ReleaseSection.audience_ids` and `ReleaseItem.audience_ids`, decide whether a change widens visibility, filter a snapshot payload for a set of audience ids (empty set = anonymous), compute `has_public_content` (research R4, R14; FR-073, FR-078)
- [X] T070 [US3] Implement the transitions of the data-model.md "State transitions" table in `apps/api/plane/utils/releases/workflow.py`: submit, approve, send back (comment required), withdraw approval, schedule / publish now, unschedule, return to review on added items or wider visibility, `has_pending_changes` on published releases and its approval; each under the row lock with rights re-checked and activity recorded; maintain data-model.md `Release.requires_approval_at_submit`, `Release.submitted_by`, `Release.submitted_at`, `Release.approved_by`, `Release.approved_at`, `Release.scheduled_by`, `Release.owner_ids_since_draft` (FR-030, FR-031, FR-034, FR-035, FR-037, FR-038)
- [X] T071 [US3] Implement schedule input resolution (local date-time + IANA zone → UTC instant; past and non-existent times rejected, ambiguous times resolved to the first instant) in `apps/api/plane/utils/releases/workflow.py`, storing data-model.md `Release.publish_at` and `Release.publish_timezone` (research R5)
- [X] T072 [US3] Implement snapshot building with the dedicated public sanitizer in `apps/api/plane/utils/releases/render.py`: the data-model.md `ReleaseSnapshot.payload` structure, `ReleaseSnapshot.version`, `ReleaseSnapshot.is_current`, `ReleaseSnapshot.reason`, images rewritten to changelog image addresses or left out, unavailable work items excluded (research R8; FR-027, FR-041)
- [X] T073 [US3] Implement release image preparation for uploaded and pasted images in `apps/api/plane/bgtasks/release_image_task.py` (`prepare_release_images`): copy each referenced asset to a `ReleaseImage` with data-model.md `ReleaseImage.source_kind` = `asset`, `ReleaseImage.source_url_hash`, `ReleaseImage.token`, `ReleaseImage.status`, `ReleaseImage.content_type`, `ReleaseImage.size`, `ReleaseImage.storage_key` after `verify_image()`, and write outcomes to `ReleasePublishLog.entries`; register the task module in `apps/api/plane/settings/common.py` (research R10; FR-045, FR-053)
- [X] T074 [US3] Implement `publish_due_releases` (sweep with look-ahead, ETA never longer than one interval) and `publish_release` (row lock, preconditions re-checked, snapshot, `published` status, public address through `ReleaseSlug`, data-model.md `Release.published_at`, `Release.published_by`, `Release.item_count_at_publish`, `Release.draft_note_count_at_publish`, outbox markers `Release.webhook_sent_at` and `Release.email_fanout_at`, `ChangelogSettings.cache_generation` bump) in `apps/api/plane/bgtasks/release_publish_task.py`; add the beat entry driven by `CHANGELOG_PUBLISH_CHECK_INTERVAL_SECONDS` in `apps/api/plane/celery.py` and register the module in `apps/api/plane/settings/common.py` (research R5, R18; FR-039, FR-040, FR-044)
- [X] T075 [US3] Deliver `release.published` once per release through `webhook_send_task` in `apps/api/plane/bgtasks/webhook_task.py` with the payload of contracts/v1-api-and-webhook.md (public sections only), guarded by data-model.md `Release.webhook_sent_at`; expose `Webhook.release` in `apps/api/plane/app/serializers/webhook.py` and add the Releases event toggle in `apps/web/components/web-hooks/form/` (research R16; FR-043)
- [X] T076 [P] [US3] Implement approver notifications (submitted, returned to review, edited after approval, changes pending on a published release) in `apps/api/plane/bgtasks/release_notification_task.py` and register the module in `apps/api/plane/settings/common.py` (research R22; FR-035, FR-037)
- [X] T077 [US3] Implement the review and publishing endpoints of contracts/app-api.md (`submit/`, `approve/`, `send-back/`, `withdraw-approval/`, `schedule/`, `publish/` answering `202`, `unschedule/`) and `GET releases/{release_id}/publish-log/` (owner, editors, admins) in `apps/api/plane/app/views/release/review.py` with routes in `apps/api/plane/app/urls/release.py` (FR-052)
- [X] T078 [US3] Route every content edit through the workflow in `apps/api/plane/app/views/release/base.py`, `item.py`, `note.py` and `apps/api/plane/api/views/release.py`: re-review on added items or wider visibility for `approved`/`scheduled` releases, `has_pending_changes` on published ones, snapshot refresh without email or webhook for other edits of a published release, slug update on a version change of a published release with the previous address kept, approvers notified of edits after approval, image preparation triggered on submit/approve/schedule and on note changes of `approved`/`scheduled` releases (FR-011, FR-013, FR-014, FR-034, FR-035, FR-042)
- [X] T079 [P] [US3] Add the effective-visibility helper (public vs targeted per item; does this change widen visibility) with Vitest tests in `packages/services/src/release/visibility.ts` and `packages/services/src/release/visibility.test.ts`
- [X] T080 [P] [US3] Add the changelog settings client in `apps/web/services/changelog.service.ts` and the MobX store in `apps/web/store/changelog/` (registered in `apps/web/store/root.store.ts`)
- [X] T081 [US3] Build the review bar in `apps/web/components/releases/review-bar.tsx` (submit, approve, send back with required comment, withdraw approval, publish now, unschedule, "you cannot approve this release" explanation, warning before an edit that returns the release to review) driven by `capabilities` and `changelog/config/`
- [X] T082 [US3] Build the schedule dialog (date, time, time zone, resolved absolute time shown before confirming) in `apps/web/components/releases/schedule-dialog.tsx`
- [X] T083 [US3] Build the release activity feed and the publish log panel in `apps/web/components/releases/activity.tsx` and `apps/web/components/releases/publish-log.tsx`
- [X] T084 [US3] Add the Settings → Changelog page with the General panel (turn the changelog on/off) and the Review panel (require approval, approvers) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx` and `apps/web/components/changelog-settings/general.tsx`, `review.tsx`; register the route in `apps/web/app/routes/core.ts` and the admin-only settings entry in `packages/constants/src/settings/workspace.ts`
- [X] T085 [US3] Add the strings used by T081–T084 to `packages/i18n/src/locales/en/releases.json` and `changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Releases go through review and are published once, on time, with snapshot, webhook and activity

---

## Phase 6: User Story 4 - Public changelog page and feed (Priority: P1)

**Goal**: Anyone can read published, untargeted content on the changelog page, release pages and the RSS/Atom feed; branding is configurable; unpublished, archived and unknown releases are indistinguishable.

**Independent Test**: Enable the changelog, publish two releases, and verify as a signed-out visitor that the page, release pages and feed show exactly the published, untargeted content (quickstart.md scenario 4).

### Tests for User Story 4

- [X] T086 [P] [US4] Unit tests for the generation-keyed cache (access checks before lookup, generation change visible on the next request, requests with credentials never read or fill it) and the feed builder (RSS 2.0 and Atom, 50 entries, published only, entry date = publish time) in `apps/api/plane/tests/unit/utils/releases/test_public_cache.py` and `test_feed.py`
- [X] T087 [P] [US4] Contract tests for `meta/`, `releases/`, `releases/{version_slug}/`, `feed/rss/`, `feed/atom/` and `images/{token}/` (acceptance scenarios 1–7: disabled changelog → `404`, targeted section absent with its images and counts, renamed release keeps its old address, archive → `404`, response headers) in `apps/api/plane/tests/contract/space/test_changelog_public.py` (create `apps/api/plane/tests/contract/space/__init__.py`)
- [X] T088 [P] [US4] Embargo suite: for a draft, in-review, approved and scheduled release assert that name, version, notes, images, counts and existence are absent from every public endpoint, feed, webhook payload and cached entry, and that unknown / unpublished / archived answers are byte-identical (FR-044, SC-004) in `apps/api/plane/tests/contract/space/test_changelog_embargo.py`

### Implementation for User Story 4

- [X] T089 [P] [US4] Add the DRF throttle classes for scopes `changelog_read`, `changelog_react`, `changelog_feedback` and `changelog_subscribe`, keyed with `get_ident`, in `apps/api/plane/throttles/changelog.py` (research R15, F6)
- [X] T090 [P] [US4] Implement the anonymous response cache keyed by data-model.md `ChangelogSettings.cache_generation` in `apps/api/plane/utils/releases/public_cache.py` and the HTTP cache headers plus the no-op `purge(workspace_id)` hook in `apps/api/plane/utils/releases/edge_cache.py`; call the purge hook wherever the generation is incremented (research R7; FR-058, FR-059). Do not use `cache_response`
- [X] T091 [US4] Create the public base view (feature on, workspace exists, changelog enabled — checked before any cache; one shared `404` body; `authentication_classes = []`) and the `meta/`, `releases/` and `releases/{version_slug}/` endpoints in `apps/api/plane/space/views/changelog/public.py`, with `apps/api/plane/space/serializer/changelog.py`, `apps/api/plane/space/urls/changelog.py` (included in `apps/api/plane/space/urls/__init__.py`) and `apps/api/plane/space/views/changelog/__init__.py`: current snapshot only, targeted content removed with `entitlement.py`, previous slugs resolved through `ReleaseSlug`, reaction counts for public entries only, releases without public content → `404` (FR-055–FR-057)
- [X] T092 [P] [US4] Implement the RSS 2.0 and Atom builders with Django's `feedgenerator` in `apps/api/plane/utils/releases/feed.py` and the `feed/rss/` and `feed/atom/` endpoints in `apps/api/plane/space/views/changelog/public.py` (FR-060)
- [X] T093 [P] [US4] Implement `GET images/{token}/` in `apps/api/plane/space/views/changelog/image.py`: streamed from storage with the verified data-model.md `ReleaseImage.content_type`, `nosniff`, sandbox CSP and inline disposition; only while the image's release is `published` and the image belongs to public content, otherwise the same `404` as an unknown `ReleaseImage.token` (research R10; FR-015, FR-050)
- [X] T094 [US4] Add branding to the settings endpoint in `apps/api/plane/app/views/changelog/settings.py` and `apps/api/plane/app/serializers/changelog.py`: data-model.md `ChangelogSettings.title`, `ChangelogSettings.logo_asset` (asset context `CHANGELOG_LOGO`), `ChangelogSettings.accent_color` and `ChangelogSettings.back_url`, with the web-address check of FR-054; and add the fields to the General panel in `apps/web/components/changelog-settings/general.tsx`
- [X] T095 [P] [US4] Add the public changelog client (meta, releases, release by slug) in `packages/services/src/changelog/public.service.ts`, exported from `packages/services/src/index.ts`
- [X] T096 [US4] Register the Space routes `:workspaceSlug/changelog`, `:workspaceSlug/changelog/feed.xml` and `:workspaceSlug/changelog/:versionSlug` as static segments ahead of `:workspaceSlug/:projectId` in `apps/space/app/routes.ts` (research R6, F7)
- [X] T097 [US4] Build the server-rendered changelog page and release page in `apps/space/app/[workspaceSlug]/changelog/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx`, with loaders that call the public API without forwarding cookies or any request header and return "not found" for the shared `404` (research R6; FR-059)
- [X] T098 [P] [US4] Build the changelog components (header with title, logo, accent color and back link; release card; section; entry with sanitized note HTML, images and reaction counts) in `apps/space/components/changelog/` and the store in `apps/space/store/changelog.store.ts` (registered in `apps/space/store/root.store.ts`)
- [X] T099 [US4] Add the feed resource route in `apps/space/app/[workspaceSlug]/changelog/feed[.]xml.ts`, proxying `feed/rss/` (or `feed/atom/` for `?type=atom`) with the API's cache headers and no cookies
- [X] T100 [US4] Add the strings used by T094 and T097–T098 to `packages/i18n/src/locales/en/changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: P1 complete — releases can be assembled, written, reviewed, published and read publicly

---

## Phase 7: User Story 5 - Patch releases without waiting for approval (Priority: P2)

**Goal**: With the patch exception on, a release whose version parses with PATCH > 0 can be published or scheduled from draft; the exception cannot be used to re-label a release.

**Independent Test**: With approval required and the patch exception on, publish a `3.8.1` release directly from draft; confirm `3.8.0` and `4.0.0` cannot be (quickstart.md scenario 3, step 7).

### Tests for User Story 5

- [X] T101 [P] [US5] Unit tests for the patch precondition (`3.8.1` yes; `3.8.0`, `4.0.0`, `3.8.1-rc1`, `Mobile 2027.04` no; exception off → review), the version-change rules before and after publishing, and unschedule returning to `draft` when review was skipped in `apps/api/plane/tests/unit/utils/releases/test_workflow_patch.py`
- [X] T102 [P] [US5] Contract tests for acceptance scenarios 1–5 (publish and schedule from draft, activity records the skipped approval, admin turns the exception off, scheduled unapproved patch renamed → `draft`, post-publication rename needs an eligible approver) in `apps/api/plane/tests/contract/app/test_release_patch_exception_app.py`

### Implementation for User Story 5

- [X] T103 [US5] Add the patch path to the schedule/publish preconditions in `apps/api/plane/utils/releases/workflow.py`, setting data-model.md `Release.review_skipped` and `Release.review_skipped_reason` (also for "approval not required") and recording the reason in the `published` / `scheduled` activity (FR-032, FR-033)
- [X] T104 [US5] Implement the FR-036 version-change rules in `apps/api/plane/utils/releases/workflow.py` and apply them from `PATCH releases/{release_id}/` in `apps/api/plane/app/views/release/base.py`: before publishing, a review-skipped release that stops being a patch release returns to `draft` and loses its schedule; after publishing, the change is held as `has_pending_changes` until an eligible approver makes or confirms it
- [X] T105 [US5] Accept `patch_skips_review` (data-model.md `ChangelogSettings.patch_skips_review`) in `apps/api/plane/app/views/changelog/settings.py`, return it from `changelog/config/`, and write a `settings_changed_notice` activity on each scheduled release affected when the approval requirement or the exception changes (FR-032; spec.md "Edge Cases")
- [X] T106 [US5] Add the "Patch releases skip review" toggle to `apps/web/components/changelog-settings/review.tsx`, offer publish/schedule from draft for patch releases in `apps/web/components/releases/review-bar.tsx`, and show the "published without approval" marker in `apps/web/components/releases/list/` and `apps/web/components/releases/activity.tsx` (FR-033)
- [X] T107 [US5] Add the strings used by T106 to `packages/i18n/src/locales/en/releases.json` and `changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Hotfix notes publish without an approver; the exception cannot be abused

---

## Phase 8: User Story 11 - Changelog administration (Priority: P2)

**Goal**: Workspace admins manage the remaining workspace-wide settings — section map, audiences, feedback project, settings activity — and instance admins can switch the feature off. (Panels that belong to one surface are built with that surface: widget key in US6, identity secret in US7, trusted preview sites in US8, internal image hosts in US9, subscribers in US10.)

**Independent Test**: As an admin change each setting and observe its effect; as a Member confirm the settings cannot be read or changed (quickstart.md scenario 9).

### Tests for User Story 11

- [X] T108 [P] [US11] Contract tests for the admin-only matrix over every `changelog-settings/` endpoint, audiences CRUD (key format and uniqueness, soft delete keeps targeted content hidden, a re-created key gets a new id), section map and feedback project validation, the settings activity, and the Member-readable `changelog/audiences/` in `apps/api/plane/tests/contract/app/test_changelog_admin_app.py`
- [X] T109 [P] [US11] Contract tests that with `ENABLE_RELEASES` off, or the workspace not on the allowlist under `RELEASES_ROLLOUT=allowlist`, every app, v1 and public endpoint of the feature answers `404` and nothing is published in `apps/api/plane/tests/contract/app/test_releases_feature_switch.py`

### Implementation for User Story 11

- [X] T110 [US11] Implement `GET/POST changelog-settings/audiences/`, `PATCH/DELETE changelog-settings/audiences/{audience_id}/` (soft delete, ids never reused) and the Member-readable `GET changelog/audiences/` in `apps/api/plane/app/views/changelog/audiences.py` with routes in `apps/api/plane/app/urls/changelog.py`, validating data-model.md `ChangelogAudience.key` and `ChangelogAudience.name` (research R14; FR-073, FR-077)
- [X] T111 [US11] Accept and validate `section_map` and `feedback_project` (data-model.md `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`; the project must be in the workspace) in `apps/api/plane/app/serializers/changelog.py`, and implement `GET changelog-settings/activity/` in `apps/api/plane/app/views/changelog/settings.py` (FR-081, FR-084)
- [X] T112 [P] [US11] Add the management command that turns the feature on or off for one workspace (`ChangelogSettings.is_feature_enabled`) in `apps/api/plane/db/management/commands/set_releases_rollout.py` (research R17)
- [X] T113 [P] [US11] Add the instance setting "Releases" (`ENABLE_RELEASES`) to the admin app in `apps/admin/app/(all)/(dashboard)/general/` and to the configuration handling in `apps/api/plane/license/api/views/configuration.py` (FR-085)
- [X] T114 [US11] Build the Sections, Audiences and Feedback project panels and the settings activity view in `apps/web/components/changelog-settings/sections.tsx`, `audiences.tsx`, `feedback-project.tsx` and `activity.tsx`, mounted in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx`, with the calls added to `apps/web/services/changelog.service.ts` and `apps/web/store/changelog/`
- [X] T115 [US11] Hide the Releases sidebar entry, routes and Settings → Changelog when the feature flag is off, and Settings → Changelog for non-admins, in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx`
- [X] T116 [US11] Add the strings used by T113–T115 to `packages/i18n/src/locales/en/changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Workspace-wide settings are complete and admin-only; the feature can be switched off

---

## Phase 9: User Story 6 - In-app "What's new" widget (Priority: P2)

**Goal**: An embed snippet shows a badge with an unread count and a panel of the latest 20 public entries on any site; anonymous readers can react; the widget key can be regenerated and the old one stops at once.

**Independent Test**: Embed the snippet on a test page, publish a release, and confirm the badge, unread count and panel content; regenerate the key and confirm the old snippet stops working (quickstart.md scenario 5, anonymous parts).

### Tests for User Story 6

- [X] T117 [P] [US6] Vitest tests for the loader (reads only its own `<script>` attributes, creates one badge and one frame, posts only to the Space origin, ignores messages from other sources, exposes `open`/`close`) in `packages/changelog-widget/src/loader.test.ts`
- [X] T118 [P] [US6] Contract tests for `widget/entries/` and anonymous `widget/entries/{entry_id}/reaction/` (acceptance scenarios 1–4: missing, wrong, old or other-workspace key → `403` before any cache, 20 latest public entries, regenerated key refused immediately including cached responses, one count per anonymous browser id, a Plane session cookie has no effect, throttling) in `apps/api/plane/tests/contract/space/test_changelog_widget.py`

### Implementation for User Story 6

- [X] T119 [US6] Implement `POST changelog-settings/widget-key/regenerate/` in `apps/api/plane/app/views/changelog/settings.py` (new data-model.md `ChangelogSettings.widget_key`, generation bump, edge purge, activity entry recording "regenerated" only) and return the embed snippet from `GET changelog-settings/` (FR-067)
- [X] T120 [US6] Implement the widget base view (constant-time key check against the workspace in the path before anything else and before any cache; `authentication_classes = []`) and `GET widget/entries/` for anonymous readers (latest 20 public entries from current snapshots, `identified: false`, served through `public_cache.py`) in `apps/api/plane/space/views/changelog/widget.py` with routes in `apps/api/plane/space/urls/changelog.py` (research R11, R12; FR-062, FR-068, FR-069)
- [X] T121 [US6] Implement anonymous `POST widget/entries/{entry_id}/reaction/` in `apps/api/plane/space/views/changelog/widget.py`: reader stored as data-model.md `ChangelogReader.kind` = `anonymous` with a hashed `ChangelogReader.external_id`, one `ChangelogReaction` per (item, reader) with `ChangelogReaction.emoji` from the fixed list, entry must be public and published else `404`, `changelog_react` throttle plus a per-reader Redis counter (research R15; FR-074)
- [X] T122 [P] [US6] Implement the loader in `packages/changelog-widget/src/loader.ts` and the message types in `packages/changelog-widget/src/messages.ts` per contracts/widget-embed.md (badge button, frame pointing at the Space widget route, `init`/`open`/`close` and `unread`/`resize`/`closed` messages with explicit target origins, `window.PlaneChangelog.open/close`), built to `apps/space/public/changelog/widget.js` (FR-076)
- [X] T123 [US6] Add the widget frame route `:workspaceSlug/changelog/widget` to `apps/space/app/routes.ts` and build the frame page in `apps/space/app/[workspaceSlug]/changelog/widget/page.tsx`; it is the only Space route that allows framing by other sites — every other route keeps its framing protection (research R11; plan.md design note 13)
- [X] T124 [US6] Build the widget panel in `apps/space/components/changelog/widget/` (entry list, reaction buttons, unread count kept in the frame's local storage for anonymous readers, light/dark following the host preference, handshake that records the parent origin from the first message) and add the widget calls to `packages/services/src/changelog/widget.service.ts`
- [X] T125 [US6] Build the Widget panel (snippet with copy button containing only the workspace and the widget key, regenerate with confirmation) in `apps/web/components/changelog-settings/widget.tsx`, mounted in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx`
- [X] T126 [US6] Add the strings used by T124–T125 to `packages/i18n/src/locales/en/changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: The widget works for anonymous readers on any site

---

## Phase 10: User Story 7 - Audience-targeted entries for identified readers (Priority: P2)

**Goal**: The customer's backend identifies readers with a token signed with the separate identity secret; entitled readers receive targeted entries, a per-reader unread count, one reaction per entry and can send feedback that becomes an Intake item; nobody else can obtain targeted content.

**Independent Test**: Publish a release with one public and one `enterprise` section; load the widget as an anonymous reader, an identified reader without the audience and one with it; compare what each receives (quickstart.md scenario 5).

### Tests for User Story 7

- [X] T127 [P] [US7] Unit tests for identity-token verification (HS256 only, `none` and other algorithms rejected, required claims, expired, lifetime over 24 h, signed with the widget key or an old secret, undecryptable stored secret → nothing accepted, unknown audience keys ignored) in `apps/api/plane/tests/unit/utils/releases/test_tokens.py`
- [X] T128 [P] [US7] Audience and cache-isolation suite: targeted section delivered only to an entitled token, absent from the response body for everyone else; an anonymous or differently entitled request made right after an entitled one receives only its own content; personalised responses carry `Cache-Control: private, no-store` and `Vary`; a deleted audience keeps content hidden; identity-secret regeneration invalidates old tokens (acceptance scenarios 1–5, 8; SC-006) in `apps/api/plane/tests/contract/space/test_changelog_audience.py`
- [X] T129 [P] [US7] Contract tests for `widget/seen/`, identified reactions (latest wins) and `widget/entries/{entry_id}/feedback/` (Intake item title, requester from the verified token, release linked, text escaped and limited, `403` anonymous, `404` without a usable feedback project or for an entry the reader is not entitled to, throttling), and for the admin-only `identity-secret/reveal/` and `regenerate/` endpoints in `apps/api/plane/tests/contract/space/test_changelog_feedback.py` and `apps/api/plane/tests/contract/app/test_changelog_identity_secret_app.py`

### Implementation for User Story 7

- [X] T130 [US7] Implement identity-token verification in `apps/api/plane/utils/releases/tokens.py` exactly as contracts/widget-embed.md "Identity token" and research R12 describe, resolving audience keys to the ids of existing `ChangelogAudience` rows; any failure yields an anonymous reader with no error detail (FR-070, FR-071)
- [X] T131 [US7] Implement `POST changelog-settings/identity-secret/reveal/` and `.../regenerate/` in `apps/api/plane/app/views/changelog/settings.py` (admin only, `Cache-Control: no-store`, activity entry without the value, never logged) (FR-070; plan.md design note 14)
- [X] T132 [US7] Extend `GET widget/entries/` in `apps/api/plane/space/views/changelog/widget.py` for identified readers: filter snapshots with `entitlement.py` using the token's audiences, return `identified` and `feedback_enabled`, bypass the shared cache in both directions and answer `private, no-store` with `Vary: Authorization, X-Changelog-Preview` (FR-059, FR-072, FR-073)
- [X] T133 [US7] Implement `POST widget/seen/` and identified reactions in `apps/api/plane/space/views/changelog/widget.py`: reader stored as data-model.md `ChangelogReader.kind` = `identified` with `ChangelogReader.external_id` from `sub` and `ChangelogReader.last_seen_at`; unread count per reader; the entry must be one the reader is entitled to (FR-072)
- [X] T134 [US7] Implement `POST widget/entries/{entry_id}/feedback/` in `apps/api/plane/space/views/changelog/widget.py`: identified readers only, text limited per data-model.md "Validation rules" and stored escaped, triage `Issue` plus `IntakeIssue` with source `CHANGELOG_WIDGET`, requester name and email from the token, title `Feedback on <release> — <entry>` and a link to the release, the activity row written directly; offered only when the project of data-model.md `ChangelogSettings.feedback_project` exists, is not archived and has Intake enabled; `changelog_feedback` throttle plus per-reader counter (research R15; FR-074, FR-075)
- [X] T135 [US7] Verify the Intake list and detail screens with a feedback item that has no Plane user as creator and fix any assumption of a creator in `apps/web/components/inbox/` (plan.md "Risks")
- [X] T136 [P] [US7] Add `identify(token)` and `reset()` to the loader in `packages/changelog-widget/src/loader.ts` (token passed to the frame only, never stored on the host page) with tests in `packages/changelog-widget/src/loader.test.ts`
- [X] T137 [US7] Extend the widget panel in `apps/space/components/changelog/widget/` and `packages/services/src/changelog/widget.service.ts`: send the identity token as `Authorization: Bearer`, per-reader unread count and `seen`, own reaction state, feedback form shown only when `feedback_enabled`
- [X] T138 [US7] Build the audience picker for the release, each section and each item, and the public / targeted indicators shown before submit and before publish, in `apps/web/components/releases/audience-picker.tsx` and `apps/web/components/releases/editor/`, using `packages/services/src/release/visibility.ts` (FR-078, FR-079)
- [X] T139 [US7] Add the identity secret block (reveal, regenerate with confirmation) and the server-side signing examples for Node and Python from contracts/widget-embed.md to `apps/web/components/changelog-settings/widget.tsx` (FR-071)
- [X] T140 [US7] Add the strings used by T137–T139 to `packages/i18n/src/locales/en/releases.json` and `changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: P2 complete — targeted content reaches only entitled readers; feedback lands in Intake

---

## Phase 11: User Story 8 - Preview on the real page (Priority: P3)

**Goal**: Signed-in Members and Admins see unpublished releases in place on the changelog and release pages with a "Preview" ribbon; in the widget, preview appears only on trusted preview sites through a short-lived preview token.

**Independent Test**: With one draft and one published release, load the changelog page signed in as a Member, as a Guest and signed out, in that order, and compare (quickstart.md scenario 6).

### Tests for User Story 8

- [X] T141 [P] [US8] Contract tests for `preview/releases/`, `preview/releases/{release_id}/` and `preview/images/{token}/` (Member/Admin only; Guest, other-workspace user and signed-out → `404`; `private, no-store` and `Vary: Cookie`; anonymous request right after a member's request gets published content only; no email, webhook, reaction, feed entry or counter produced) in `apps/api/plane/tests/contract/space/test_changelog_preview.py`
- [X] T142 [P] [US8] Unit and contract tests for the preview token (15-minute age, bound to user, workspace and origin; refused when the user is no longer Member/Admin, the origin is no longer listed or differs from the embedding origin; a Plane session alone never yields preview in the widget; reactions and feedback refused on preview content) in `apps/api/plane/tests/unit/utils/releases/test_preview_token.py` and `apps/api/plane/tests/contract/space/test_changelog_widget_preview.py`

### Implementation for User Story 8

- [X] T143 [US8] Accept and normalize `trusted_preview_origins` (data-model.md `ChangelogSettings.trusted_preview_origins`) in `apps/api/plane/app/serializers/changelog.py` and add the Trusted preview sites panel in `apps/web/components/changelog-settings/preview-sites.tsx` (FR-062, FR-081)
- [X] T144 [US8] Implement preview-token issue and verification in `apps/api/plane/utils/releases/tokens.py` and `POST changelog/preview-token/` in `apps/api/plane/app/views/changelog/preview.py` with its route in `apps/api/plane/app/urls/changelog.py` (research R13)
- [X] T145 [US8] Implement the session-authenticated preview endpoints (`preview/releases/`, `preview/releases/{release_id}/`, `preview/images/{token}/`) in `apps/api/plane/space/views/changelog/preview.py` with routes in `apps/api/plane/space/urls/changelog.py`: unpublished releases rendered through the snapshot builder without persisting a snapshot, flagged `preview: true`, access decided by `access.py`, never touching the shared cache (FR-061, FR-063)
- [X] T146 [US8] Honour `X-Changelog-Preview` with `X-Changelog-Embed-Origin` in `GET widget/entries/` and refuse reactions and feedback on preview content in `apps/api/plane/space/views/changelog/widget.py` (FR-062, FR-063)
- [X] T147 [US8] Add the client-side preview overlay to the Space pages: after hydration fetch `preview/releases/` with the session, merge unpublished releases in place and show the "Preview" ribbon, in `apps/space/components/changelog/preview-ribbon.tsx`, `apps/space/store/changelog.store.ts`, `apps/space/app/[workspaceSlug]/changelog/page.tsx` and `[versionSlug]/page.tsx`; server rendering stays anonymous
- [X] T148 [P] [US8] Read the `plane-changelog-preview` URL fragment in the loader, pass it to the frame as a `preview` message and remove it from the address bar, in `packages/changelog-widget/src/loader.ts` with tests in `packages/changelog-widget/src/loader.test.ts`; send it from the frame in `apps/space/components/changelog/widget/`
- [X] T149 [US8] Add the "Preview in widget" action (choose a trusted site, request a token, open the site with the token in the fragment) and a "Preview on changelog page" link to `apps/web/components/releases/review-bar.tsx`
- [X] T150 [US8] Add the strings used by T143, T147 and T149 to `packages/i18n/src/locales/en/releases.json` and `changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Editors can preview on the real page without any leak to other readers

---

## Phase 12: User Story 9 - Images in notes just work (Priority: P3)

**Goal**: Image links in notes are copied into Plane at publish with strict address and content checks; failures are left out and explained in the publish log; self-managed instances can allow internal image hosts.

**Independent Test**: Publish a release whose notes contain an uploaded image, a public image link that redirects, a link that is not an image, and a link to a private address; inspect the published page and the publish log (quickstart.md scenario 7).

### Tests for User Story 9

- [X] T151 [P] [US9] Unit tests for the address policy and retrieval (loopback, link-local, private, metadata and operator-blocked networks refused at the first request and at every redirect; pinned connection; embedded credentials refused; 5 redirects; 30-second deadline; size cap; no credentials or cookies sent; refused and unresolvable hosts logged identically with no connection attempt and no status; internal hosts only on self-managed with the instance capability, inside the allowed ranges, never loopback/link-local/metadata; webhook allowlists not consulted) in `apps/api/plane/tests/unit/utils/releases/test_image_fetch.py`; the existing `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` must pass unchanged
- [X] T152 [P] [US9] Unit tests for link copying in the image task (generic declared type with real image content accepted and stored as its verified type; HTML, SVG and oversized files refused; each distinct address fetched once; 200-image ceiling reported; failed images left out of the snapshot; publish log holds address, reason and status only) and a contract test that an image of a scheduled release is not served before publication in `apps/api/plane/tests/unit/bg_tasks/test_release_image_task.py` and `apps/api/plane/tests/contract/space/test_changelog_images.py`

### Implementation for User Story 9

- [X] T153 [US9] Add the optional `ip_policy` callback to the pinned client in `apps/api/plane/utils/url_security.py` without changing its default behaviour (research R9, F3)
- [X] T154 [US9] Implement the changelog address policy and `fetch_image()` in `apps/api/plane/utils/releases/image_fetch.py` as research R9 specifies, returning the outcome categories of data-model.md `ReleaseImage.failure_reason` and a value for `ReleaseImage.response_status` only when a public host answered (FR-046, FR-047, FR-049, FR-051)
- [X] T155 [US9] Extend `apps/api/plane/bgtasks/release_image_task.py` to copy image links: `ReleaseImage.source_kind` = `link` with `ReleaseImage.source_url` and `ReleaseImage.source_url_hash` (data-model.md), one fetch per distinct address, the per-release ceiling recorded in `ReleasePublishLog.images_over_limit`, a Celery soft time limit, a short final pass inside `publish_release` in `apps/api/plane/bgtasks/release_publish_task.py`, and `ReleasePublishLog.entries` without any response content (research R10; FR-045, FR-049)
- [X] T156 [US9] Map link images to their `ReleaseImage` in snapshot building and omit failed or pending ones so no third-party or internal address reaches published content, in `apps/api/plane/utils/releases/render.py` (FR-045, FR-049; SC-009)
- [X] T157 [US9] Accept `internal_image_hosts` (data-model.md `ChangelogSettings.internal_image_hosts`) in `apps/api/plane/app/serializers/changelog.py` only when the capability is available, refusing loopback, link-local and metadata ranges and anything outside `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES`; return `internal_image_hosts_available` from `GET changelog-settings/` (FR-051)
- [X] T158 [P] [US9] Add the instance settings for internal image hosts (`CHANGELOG_INTERNAL_IMAGE_HOSTS_ENABLED`, `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES`; self-managed only) to the admin app in `apps/admin/app/(all)/(dashboard)/image/` (FR-051)
- [X] T159 [US9] Add the Internal image hosts panel (shown only when available) in `apps/web/components/changelog-settings/image-hosts.tsx`, support pasting an image link in the note editors of `apps/web/components/releases/editor/` and `apps/web/components/issues/release-note/root.tsx`, and show failed images with their reason and the "upload the image instead" advice in `apps/web/components/releases/publish-log.tsx` (FR-026, FR-049)
- [X] T160 [US9] Add the strings used by T158–T159 to `packages/i18n/src/locales/en/releases.json` and `changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Linked images are served from Plane only; unsafe destinations are never contacted

---

## Phase 13: User Story 10 - Email updates for subscribers (Priority: P3)

**Goal**: Readers subscribe with double opt-in and receive exactly one email per published release with public notes only and a one-click unsubscribe.

**Independent Test**: Subscribe, confirm, publish a release, receive one email, unsubscribe, publish again, receive none (quickstart.md scenario 8).

### Tests for User Story 10

- [X] T161 [P] [US10] Contract tests for `subscribe/` (always `202` with the same body and timing for new, pending and existing addresses; limits per address and per source stop further mails), `subscribe/confirm/` (single use, 48 h, one message for invalid and expired), `unsubscribe/` (no sign-in, repeatable), `o/{open_token}.gif`, and the admin-only subscriber list in `apps/api/plane/tests/contract/space/test_changelog_subscribe.py`
- [X] T162 [P] [US10] Unit tests for the fan-out (one delivery per release and subscriber under repeated or concurrent triggers, public notes only, no mail on edit, re-render or rename, none to unsubscribed or pending addresses, none for a release without public content, sweep re-enqueues a fan-out that never started, `List-Unsubscribe` headers present) in `apps/api/plane/tests/unit/bg_tasks/test_changelog_email_task.py`

### Implementation for User Story 10

- [X] T163 [US10] Implement `POST subscribe/`, `POST subscribe/confirm/`, `POST unsubscribe/` and `GET o/{open_token}.gif` in `apps/api/plane/space/views/changelog/subscribe.py` with routes in `apps/api/plane/space/urls/changelog.py`, using data-model.md `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribe_token`, `ChangelogSubscriber.unsubscribed_at` and `ChangelogEmailDelivery.opened_at`; `changelog_subscribe` throttle plus per-address Redis counter; mail always sent from a task (research R15; FR-064–FR-066)
- [X] T164 [US10] Implement the confirmation mail and the batched release fan-out in `apps/api/plane/bgtasks/changelog_email_task.py` (one `ChangelogEmailDelivery` per data-model.md `ChangelogEmailDelivery.release` and `ChangelogEmailDelivery.subscriber`, with `ChangelogEmailDelivery.status` and `ChangelogEmailDelivery.open_token`; public snapshot content only; `List-Unsubscribe` and `List-Unsubscribe-Post` headers) with templates `apps/api/templates/emails/changelog/confirm_subscription.html` and `release_published.html`; register the module in `apps/api/plane/settings/common.py`
- [X] T165 [US10] Start the fan-out on commit from `publish_release` and re-enqueue unstarted fan-outs from the sweep, guarded by data-model.md `Release.email_fanout_at`, in `apps/api/plane/bgtasks/release_publish_task.py` (research R5; FR-040, FR-043)
- [X] T166 [US10] Implement `GET changelog-settings/subscribers/` and `DELETE changelog-settings/subscribers/{id}/` in `apps/api/plane/app/views/changelog/subscribers.py` with routes in `apps/api/plane/app/urls/changelog.py`, and the Subscribers panel in `apps/web/components/changelog-settings/subscribers.tsx` (FR-066)
- [X] T167 [US10] Add the subscribe form to the changelog page in `apps/space/components/changelog/subscribe-form.tsx` (shown when `meta/` offers subscription; identical response for every address), the confirm and unsubscribe pages in `apps/space/app/[workspaceSlug]/changelog/confirm/[token]/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/unsubscribe/[token]/page.tsx` (confirmation on GET, action on POST), their routes in `apps/space/app/routes.ts`, and the calls in `packages/services/src/changelog/public.service.ts`
- [X] T168 [US10] Add the strings used by T166–T167 to `packages/i18n/src/locales/en/changelog.json`, translate into every locale with the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories are functional

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Measurement, cross-story verification and repository gates

- [X] T169 [P] Implement measurement: Redis counters and release-derived measures in `apps/api/plane/utils/releases/metrics.py`, the flush into `ChangelogMetricDaily` (data-model.md `ChangelogMetricDaily.metric`, `ChangelogMetricDaily.count`) in `apps/api/plane/bgtasks/changelog_metrics_task.py` with its beat entry in `apps/api/plane/celery.py`, and counter calls in `apps/api/plane/space/views/changelog/public.py`, `widget.py` and `subscribe.py`; no note content, reader email or token is recorded (research R23; FR-087)
- [X] T170 [P] Unit tests for the metrics flush and for the absence of note text, emails and tokens in recorded metrics in `apps/api/plane/tests/unit/bg_tasks/test_changelog_metrics_task.py`
- [X] T171 Cross-surface cache-isolation suite covering the page, release page, feed, widget entries, preview and images together (SC-004, SC-006; FR-058, FR-059) in `apps/api/plane/tests/contract/space/test_changelog_cache_isolation.py`
- [X] T172 Security pass over plan.md "Design notes that tasks must carry" (items 1–14): confirm each with a named test or add the missing one under `apps/api/plane/tests/`; confirm no log statement in `apps/api/plane/utils/releases/` or `apps/api/plane/bgtasks/release_*.py` writes secrets, tokens, response bodies or headers
- [X] T173 Measure the anonymous page and widget read paths against SC-007 with warm and cold cache and tune queries or cache keys in `apps/api/plane/space/views/changelog/public.py` and `widget.py`; record the result and the edge-cache recommendation of research R7 in `specs/001-releases-changelog/quickstart.md`
- [X] T174 [P] Verify in a running Space build that `/{workspace_slug}/changelog`, `/changelog/feed.xml`, `/changelog/widget` and `/changelog/{version-slug}` resolve to the changelog routes and that an existing `/{workspace_slug}/{project_id}` board still resolves, correcting `apps/space/app/routes.ts` if not (research R6)
- [X] T175 [P] Confirm every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`) across `apps/api/plane/`, `apps/web/`, `apps/space/`, `apps/admin/` and `packages/`
- [X] T176 Run `pnpm fix`, `pnpm check`, `pnpm turbo run test --filter=@plane/changelog-widget --filter=@plane/services` and `pnpm --filter=@plane/i18n sync:check`; fix what they report
- [X] T177 Run the backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, run `uv run ruff check .` in `apps/api`, and confirm `apps/api/migrations_lockfile.txt` matches the migration graph
- [X] T178 Walk through all nine scenarios of `specs/001-releases-changelog/quickstart.md` against a local stack and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User stories (Phases 3–13)**: all depend on Foundational; see the story dependencies below
- **Polish (Phase 14)**: depends on the stories being delivered

### User Story Dependencies

```text
Foundational
   └─ US1 (assemble) ─ US2 (notes) ─ US3 (review & publish) ─┬─ US4 (page & feed) ─┬─ US6 (widget) ─ US7 (audiences, identify)
                                                             │                     ├─ US8 (preview; widget part needs US6)
                                                             │                     └─ US10 (email)
                                                             ├─ US5 (patch exception)
                                                             ├─ US11 (administration)   ← needed by US7 for audiences
                                                             └─ US9 (image links; visible result needs US4)
```

- **US1 (P1)**: only Foundational
- **US2 (P1)**: needs items in a release (US1); the work-item Release note part (T050, T056, T057) needs only Foundational
- **US3 (P1)**: needs US1 and US2 (content to review and render)
- **US4 (P1)**: needs published snapshots (US3)
- **US5 (P2)**: needs the publish flow (US3)
- **US11 (P2)**: needs the settings endpoint and page of US3; independent of US4–US10
- **US6 (P2)**: needs the public API base and cache (US4)
- **US7 (P2)**: needs the widget (US6) and audiences (US11)
- **US8 (P3)**: page preview needs US4; widget preview needs US6
- **US9 (P3)**: needs the image task and snapshot of US3 and the image endpoint of US4
- **US10 (P3)**: needs the publish outbox (US3) and the Space page (US4)

### Within Each User Story

- Tests first, failing, then implementation
- Domain logic in `utils/releases/` before serializers, serializers before views, views before web/Space UI
- Tasks that name the same file run in the listed order
- The i18n task of a story runs last in that story

### Parallel Opportunities

- Setup: T002–T006 together
- Foundational: T010 and T012 alongside T007–T009; after T013: T014, T015, T017, T021–T024 together
- All test tasks of a story are `[P]` with each other
- After US3: US4, US5 and US11 can be staffed in parallel; after US4: US6, US10 and the page part of US8; US9's fetch policy (T151, T153, T154) can start any time after Foundational
- Backend and frontend tasks of the same story can proceed in parallel once the contract in `contracts/` is taken as fixed

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for paste parsing in apps/api/plane/tests/unit/utils/releases/test_paste.py"
Task: "Contract tests for releases in apps/api/plane/tests/contract/app/test_release_app.py"
Task: "Contract tests for items and editors in apps/api/plane/tests/contract/app/test_release_items_app.py"
Task: "Contract tests for v1 in apps/api/plane/tests/contract/api/test_release_api.py"

# After the app endpoints exist (T031–T034), in parallel:
Task: "v1 surface in apps/api/plane/api/views/release.py"
Task: "App API client in apps/web/services/release.service.ts"
Task: "Version-parsing mirror in packages/services/src/release/version.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Key and secret generation in apps/api/plane/utils/releases/tokens.py"          # T066
Task: "Effective visibility in apps/api/plane/utils/releases/entitlement.py"          # T069
Task: "Approver notifications in apps/api/plane/bgtasks/release_notification_task.py" # T076
Task: "Visibility helper in packages/services/src/release/visibility.ts"              # T079
Task: "Changelog client and store in apps/web/services/changelog.service.ts"          # T080
```

## Parallel Example: User Story 4

```bash
Task: "Throttles in apps/api/plane/throttles/changelog.py"                            # T089
Task: "Cache in apps/api/plane/utils/releases/public_cache.py and edge_cache.py"      # T090
Task: "Image endpoint in apps/api/plane/space/views/changelog/image.py"               # T093
Task: "Public client in packages/services/src/changelog/public.service.ts"            # T095
Task: "Components in apps/space/components/changelog/"                                # T098
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1) — **stop and validate**: releases can be assembled in the app and through v1 (quickstart.md scenario 1). This is the smallest increment that can be demonstrated.
3. The first increment that delivers the product's purpose is P1 complete: US1 + US2 + US3 + US4 (quickstart.md scenarios 1–4). Treat that as the beta scope.

### Incremental Delivery

1. Setup + Foundational → schema and access rules in place
2. US1 → US2 → US3 → US4: each is validated with its quickstart scenario before the next starts; the embargo suite (T088) must pass before anything is exposed publicly
3. US5 and US11 → US6 → US7: the audience suite (T128) must pass before targeting is offered to customers
4. US8, US9, US10 in any order; US9 can ship after uploaded images, US10 last (plan.md "Risks")
5. Polish phase before general availability

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Backend and frontend pairs move through US1 → US3 together; a third person can start US9's fetch policy and tests (T151, T153, T154) early because they touch no shared file
3. After US3: one group on US4 → US6 → US7, one on US5 + US11, one on US9/US10

---

## Notes

- `[P]` = different files and no dependency on an unfinished task
- Commit after each task or logical group; open PRs against `preview`
- A migration conflict in `apps/api/migrations_lockfile.txt` means another PR added a `db` migration first: merge `preview`, delete `0126_releases_changelog.py`, run `makemigrations` again
- Never widen an access rule in a view: change `access.py`, `entitlement.py` or `issue_visibility.py` and their tests instead

### Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made from the design documents and the repository and can be revisited.

1. **Tests are included** although the specification does not ask for TDD, because `AGENTS.md` requires unit tests for every feature and research R24 names the suites.
2. **All models and the single migration are in Foundational.** plan.md and data-model.md prescribe one migration in the `db` app, so entities used only by later stories (subscribers, readers, reactions, metrics) are created up front rather than in their story.
3. **Settings are split by the story that first needs them**: the settings endpoint, enable switch, approval requirement and approvers in US3; branding in US4; the patch toggle in US5; widget key in US6; identity secret in US7; trusted preview sites in US8; internal image hosts in US9; subscribers in US10. US11 holds what is workspace-wide and not tied to one surface (section map, audiences, feedback project, settings activity, instance switch, role matrix). Until US11 ships, the default section map applies and targeting can only be set through the API.
4. **The v1 programmatic interface (FR-082) is part of US1** (T028, T035) because it is another way of assembling a release and must share its access rule (FR-009); it can be deferred within US1 without affecting the app.
5. **Uploaded and pasted images are handled in US2 (authoring) and US3 (copy at publish)**; US9 adds image links only, as plan.md "Risks" allows.
6. **research R1 is applied as written** (items can be added only from projects the person is a member of). It is one of the four points plan.md lists under "Decisions to confirm" (R1, R4, R7, R13); none of them is reopened here.
7. **i18n**: two new namespaces, `releases` and `changelog`, in every locale. Each story with UI ends with one task that adds its English strings and translates them, so `sync:check` passes after every story.
8. **Section-map placement lives in `apps/api/plane/utils/releases/sections.py`**, a file not listed in plan.md's tree, to keep it apart from rendering.
9. **Route ranking in Space (research R6 mentions a route test)** is verified by T174 in a running build, because `apps/space` has no test runner (research R24). If a runner is added to Space later, turn T174 into an automated test.
10. **`.specify/memory/constitution.md` is still the unfilled template**, so no constitution gates were applied; the repository rules in `AGENTS.md` were used instead, as in plan.md.
