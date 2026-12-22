---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. `AGENTS.md` requires unit tests for all features, and plan.md (gate G2) lists a test file per backend module and per contract, plus Vitest tests in packages. Backend tests use pytest markers `unit` / `contract` in the Docker test stack (`docker compose -f docker-compose-test.yml run --rm --build api-tests pytest ...`); package tests use Vitest. apps/web, apps/space and apps/admin have no test harness, so testable frontend logic lives in packages (research R19).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions made while generating tasks** (nobody was available to answer questions):

- All models and the single `db` migration are in Phase 2. The plan requires exactly one migration (gate G5), so no story can add its own model changes.
- The release-scoped feature gate (`ReleasesFeatureEnabledMixin`) and the section-map helper have no dedicated file in plan.md. They go in `plane/utils/releases/access.py` and `plane/utils/releases/notes.py` respectively, to avoid new modules.
- **US3** needs approval settings and approvers to be testable on its own. The approval fields of `changelog/settings/` and the approvers endpoints are therefore built in US3, and US4 extends the same settings view with enable/branding.
- **US4** owns the public asset endpoint and copying of Plane-stored uploads, so "releases can publish with uploaded images only" (US8 rationale). US8 adds external fetching, SSRF hard-blocking and the publish log.
- **US5** builds preview tokens and the Space preview. Rendering the preview *inside the widget* (US5 scenario 3) needs the widget endpoints, so it is implemented and verified in US6.
- The instance toggle page in `apps/admin` is built in US1 (FR-050 gate). US8 adds the image-host fields to it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Plane monorepo (plan.md → Project Structure):

- Backend: `apps/api/plane/...`, tests in `apps/api/plane/tests/{unit,contract}/...`
- Web app: `apps/web/...`; public pages: `apps/space/...`; instance admin: `apps/admin/...`
- Shared packages: `packages/{types,constants,services,utils,i18n}/src/...`, new `packages/changelog-widget/`
- Every new `.py`, `.ts` and `.tsx` file needs the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package and module scaffolding

- [X] T001 Create Python package scaffolding with COPYRIGHT headers: `apps/api/plane/utils/releases/__init__.py`, `apps/api/plane/app/views/release/__init__.py`, `apps/api/plane/app/views/changelog/__init__.py`, `apps/api/plane/tests/unit/releases/__init__.py`
- [X] T002 [P] Create the `packages/changelog-widget` workspace package (`@plane/changelog-widget`, private): `package.json` (`workspace:*`/`catalog:` deps, `build`/`test`/`check:*` scripts), `tsconfig.json` (ES2019 target, strict), `tsdown.config.ts` (single IIFE output `dist/widget.js`), `vitest.config.ts` (happy-dom, mirroring `packages/blocks`), and `src/index.ts` stub, per research R12
- [X] T003 [P] Create the `releases` i18n namespace: `packages/i18n/src/locales/en/releases.json` (empty object to start) and register `releases` in `packages/i18n/src/constants/namespaces.ts`; add the same file to the other 21 locales so `pnpm --filter=@plane/i18n sync:check` passes

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: All models + the single migration, instance gate, core domain modules (version, slug, access roles, state machine, cache generation), shared types/constants/services and store registration

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T004 Create `Release` in `apps/api/plane/db/models/release.py` with the fields, indexes and constraints of data-model.md `Release`: `Release.workspace`, `Release.name`, `Release.version`, `Release.version_major`/`Release.version_minor`/`Release.version_patch`, `Release.slug`, `Release.status`, `Release.owner`, `Release.target_date`, `Release.approved_by`/`Release.approved_at`, `Release.skipped_review`, `Release.publish_at`, `Release.publish_timezone`, `Release.schedule_token`, `Release.publish_requested_at`, `Release.published_at`, `Release.archived_at`, `Release.snapshot_version`, `Release.current_snapshot` (data-model.md), plus the derived `is_patch` property
- [X] T005 Add `ReleaseEditor` (data-model.md `ReleaseEditor.release`, `ReleaseEditor.member`, `ReleaseEditor.invited_by`), `ReleaseSection` (data-model.md `ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.intro_html`, `ReleaseSection.sort_order`) and `ReleaseItem` (data-model.md `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.sort_order`, `ReleaseItem.added_by`) with their partial unique constraints in `apps/api/plane/db/models/release.py`
- [X] T006 Add the three audience through tables `ReleaseAudienceTarget`, `ReleaseSectionAudienceTarget`, `ReleaseItemAudienceTarget` with unique pairs (data-model.md "Audience targeting", fields `ReleaseAudienceTarget.audience`, `ReleaseSectionAudienceTarget.audience`, `ReleaseItemAudienceTarget.audience`) in `apps/api/plane/db/models/release.py`
- [X] T007 Add `IssueReleaseNote` (ProjectBaseModel; data-model.md `IssueReleaseNote.issue`, `IssueReleaseNote.note_html`, `IssueReleaseNote.note_json`, `IssueReleaseNote.note_stripped`) in `apps/api/plane/db/models/release.py`
- [X] T008 Add `ReleaseSnapshot` (data-model.md `ReleaseSnapshot.version`, `ReleaseSnapshot.kind`, `ReleaseSnapshot.content`), `ReleasePublication` (data-model.md `ReleasePublication.snapshot`, `ReleasePublication.kind`, `ReleasePublication.emails_started_at`, `ReleasePublication.emails_completed_at`, `ReleasePublication.webhook_dispatched_at`, including the partial unique constraint on `kind='initial'`) and `ReleaseEmailDelivery` (data-model.md `ReleaseEmailDelivery.publication`, `ReleaseEmailDelivery.subscriber`, `ReleaseEmailDelivery.status`, `ReleaseEmailDelivery.sent_at`) in `apps/api/plane/db/models/release.py`
- [X] T009 Add `ReleaseImage` (data-model.md `ReleaseImage.source_url`, `ReleaseImage.source_hash`, `ReleaseImage.status`, `ReleaseImage.http_status`, `ReleaseImage.failure_reason`, `ReleaseImage.object_key`, `ReleaseImage.content_type`, `ReleaseImage.size`, `ReleaseImage.attempted_at`), `ReleaseSlugRedirect` (data-model.md `ReleaseSlugRedirect.slug`, `ReleaseSlugRedirect.release`) and `ReleaseActivity` (data-model.md `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.field`/`old_value`/`new_value`, `ReleaseActivity.comment`, `ReleaseActivity.metadata`; ordering `created_at`) in `apps/api/plane/db/models/release.py`
- [X] T010 [P] Create `apps/api/plane/db/models/changelog.py` with `ChangelogSettings` (data-model.md `ChangelogSettings.workspace`, `ChangelogSettings.is_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skip_review`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.widget_key`, `ChangelogSettings.identify_secret`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.cache_generation`), `ChangelogApprover` (data-model.md `ChangelogApprover.member`) and `ChangelogSettingsActivity` (data-model.md `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.old_value`/`new_value`)
- [X] T011 Add `ChangelogAudience` (data-model.md `ChangelogAudience.key`, `ChangelogAudience.display_name`), `ChangelogSubscriber` (data-model.md `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_sent_at`, `ChangelogSubscriber.confirmed_at`/`unsubscribed_at`/`bounced_at`, `ChangelogSubscriber.unsubscribe_token_hash`), `ChangelogReaction` (data-model.md `ChangelogReaction.entry_key`, `ChangelogReaction.reader_kind`, `ChangelogReaction.reader_id`, `ChangelogReaction.emoji`) and `ChangelogReadState` (data-model.md `ChangelogReadState.reader_kind`/`reader_id`, `ChangelogReadState.last_seen_published_at`) in `apps/api/plane/db/models/changelog.py`
- [X] T012 [P] Apply data-model.md "Changes to existing models": `Webhook.release` in `apps/api/plane/db/models/webhook.py`, `FileAsset.EntityTypeContext` values `ISSUE_RELEASE_NOTE`/`RELEASE_NOTE` in `apps/api/plane/db/models/asset.py`, `IntakeIssue.SourceType` value `CHANGELOG_WIDGET` in `apps/api/plane/db/models/intake.py`
- [X] T013 Export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T014 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n releases_changelog` (expected `apps/api/plane/db/migrations/0126_releases_changelog.py`) and commit the rewritten `apps/api/migrations_lockfile.txt` unedited; verify `makemigrations --check --dry-run` reports no changes
- [X] T015 [P] Add factories for `Release`, `ReleaseEditor`, `ReleaseSection`, `ReleaseItem`, `IssueReleaseNote`, `ChangelogSettings`, `ChangelogAudience`, `ChangelogSubscriber` in `apps/api/plane/tests/factories.py`

### Instance gate and core domain modules

- [X] T016 [P] Seed instance keys `IS_RELEASES_ENABLED`, `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS`, `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES`, `CHANGELOG_IMAGE_MAX_BYTES` (defaults per data-model.md "Changes to existing models") in `apps/api/plane/utils/instance_config_variables/core.py`, and expose `config.is_releases_enabled` in `apps/api/plane/license/api/views/instance.py` (research R17)
- [X] T017 [P] Implement `parse_version(text)` and `version_badge` per research R4, populating data-model.md `Release.version_major`/`Release.version_minor`/`Release.version_patch` (all null when unparsed), in `apps/api/plane/utils/releases/version.py`
- [X] T018 [P] Implement `make_version_slug(version)` and `allocate_unique_slug(workspace, version)` (suffix `-2`, `-3`, retry on `IntegrityError`) for data-model.md `Release.slug` per research R4 in `apps/api/plane/utils/releases/slug.py`
- [X] T019 [P] Implement the per-workspace cache generation counter (`changelog:gen:{workspace_id}` in Redis with fallback to data-model.md `ChangelogSettings.cache_generation`), `bump_generation()`, and response helpers `apply_public_cache_headers()` / `apply_personal_cache_headers()` per contracts/public-api.md "Rules" and research R10 in `apps/api/plane/utils/releases/cache.py`
- [X] T020 Implement role helpers in `apps/api/plane/utils/releases/access.py`: `is_owner`, `is_editor`, `can_edit_release` (owner/editor/workspace Admin), `is_eligible_approver` (active Admin or `ChangelogApprover` member, never owner/editor — research R3), `can_archive`, `get_changelog_settings(workspace)` (get-or-create with defaults: data-model.md `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skip_review`, `ChangelogSettings.section_map` default from research R7), plus `ReleasesFeatureEnabledMixin` and a DRF permission class returning 404 when `IS_RELEASES_ENABLED` is off (FR-050)
- [X] T021 Implement `log_release_activity(release, actor, verb, **details)` writing data-model.md `ReleaseActivity.verb` values only from the enumerated list, in `apps/api/plane/utils/releases/transitions.py`
- [X] T022 Implement the state machine `apply(release, action, actor, **payload)` with `transaction.atomic()` + `select_for_update()` for all rows of the data-model.md "State transitions" action table (submit, approve, send_back, schedule, unschedule, publish_now, mark_published, archive), enforcing the "allowed from draft" rule, data-model.md `Release.skipped_review`, clearing `Release.approved_by`/`Release.approved_at` on return to draft, and rotating data-model.md `Release.schedule_token` on schedule/unschedule; plus `on_content_change(release, change_kind)` for `item_added`, `visibility_widened`, `became_patch` (FR-020) returning side-effects for callers, in `apps/api/plane/utils/releases/transitions.py`
- [X] T023 [P] Create empty URL modules and register them: `apps/api/plane/app/urls/release.py` (in `apps/api/plane/app/urls/__init__.py`), `apps/api/plane/space/urls/changelog.py` (in `apps/api/plane/space/urls/__init__.py`), `apps/api/plane/api/urls/release.py` (in `apps/api/plane/api/urls/__init__.py`)

### Foundational tests

- [X] T024 [P] Unit tests for `parse_version`, badge and `is_patch` (`3.8.0`, `v3.8.1`, `2027.04`, `Web Spring`, whitespace, 10-digit parts) in `apps/api/plane/tests/unit/releases/test_version.py`
- [X] T025 [P] Unit tests for slug generation and collision suffixes (`3.8.0`, `v3.8.0`, `Web Spring`, empty → `release`, duplicate → `-2`) in `apps/api/plane/tests/unit/releases/test_slug.py`
- [X] T026 [P] Unit tests for the full transition table, approval-required vs. patch skip-review, self-approval ban, unschedule target (`approved` vs `draft` when `skipped_review`), and `on_content_change` triggers in `apps/api/plane/tests/unit/releases/test_transitions.py`
- [X] T027 [P] Unit tests for generation bump and cache header helpers in `apps/api/plane/tests/unit/releases/test_cache.py`

### Shared frontend foundation

- [X] T028 [P] Define types `TRelease`, `TReleaseStatus`, `TReleaseItemRow`, `TReleaseSection`, `TReleaseActivity`, `TChangelogSettings`, `TChangelogAudience`, `TPublicRelease`, `TReleasePermissions` (shapes from contracts/app-api.md and contracts/public-api.md) in `packages/types/src/releases.ts`; export from the package index; add `is_releases_enabled` and the image-host keys to `packages/types/src/instance/*.ts`; add `"changelog"` to `TWorkspaceSettingsTabs`; add `ISSUE_RELEASE_NOTE`/`RELEASE_NOTE` to `EFileAssetType`
- [X] T029 [P] Define constants (statuses, default section map, limits 500/2000/5000, reaction emoji allowlist of 8, error codes `PASTE_LIMIT`, `NOTE_TOO_LONG`, `SELF_APPROVAL`, `APPROVAL_REQUIRED`, `SCHEDULE_IN_PAST`, `RELEASE_EMPTY`, `RELEASE_PUBLISHED`) in `packages/constants/src/releases.ts` and export it from the package index
- [X] T030 [P] Implement `parseVersion` and `versionBadge` (same regex as research R4) in `packages/utils/src/releases/version.ts` with Vitest tests in `packages/utils/src/releases/version.test.ts`; export from `packages/utils/src/index.ts`
- [X] T031 [P] Create `ReleaseService`, `ChangelogSettingsService` and `SitesChangelogService` class skeletons (base URL helpers only) in `packages/services/src/release/` and export them from `packages/services/src/index.ts`
- [X] T032 Create MobX store skeletons `apps/web/store/release/release.store.ts`, `apps/web/store/release/release-detail.store.ts`, `apps/web/store/release/changelog-settings.store.ts`, register them in `apps/web/store/root.store.ts` (constructor and `resetOnSignOut`), and add hooks `apps/web/hooks/store/use-releases.ts` and `apps/web/hooks/store/use-changelog-settings.ts`

**Checkpoint**: Foundation ready — migration applied, domain rules unit-tested, user story implementation can now begin

---

## Phase 3: User Story 1 - Assemble a release from work items across projects (Priority: P1) 🎯 MVP

**Goal**: Members create releases, add work items by picker and by pasting up to 500 identifiers/links, manage editors and ownership, and browse a filtered, version-sorted Releases list with an activity feed. CI can do the same via `/api/v1`.

**Independent Test**: quickstart.md S1 — create `Web`/`3.8.0`, paste 46 entries (3 invalid/inaccessible), paste a duplicate, paste 501 lines, add an item to two releases, invite an editor and transfer ownership, confirm Guest gets 403, and check list ordering.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T033 [P] [US1] Unit tests for `parse_paste` (identifiers, browse links, UUID links, wrong host/slug, tabs/commas/blank lines, 501 entries) and `accessible_issue_queryset` (member project, public-network project, secret non-member project, project Guest excluded, archived project excluded) in `apps/api/plane/tests/unit/releases/test_access.py`
- [X] T034 [P] [US1] Contract tests for releases CRUD, list filters/sort order (US1-8), paste report (`added`/`already_in_release`/`not_found_or_inaccessible`, `PASTE_LIMIT`), item search, item removal, editors/transfer-ownership, activity feed and Guest 403 / feature-off 404 in `apps/api/plane/tests/contract/app/test_releases_app.py`
- [X] T035 [P] [US1] Contract tests for the CI API (list/create/retrieve/patch, items POST with the same report shape, `PASTE_LIMIT`, Guest token 403) per contracts/ci-api.md in `apps/api/plane/tests/contract/api/test_releases_api.py`

### Implementation for User Story 1 (backend)

- [X] T036 [US1] Implement `accessible_issue_queryset(user, workspace)`, `parse_paste(text, workspace)` (400 before lookup when over 500 entries) and `resolve_and_add_items(release, entries|issue_ids, actor)` (single resolution query, `already_in_release` / `not_found_or_inaccessible` report, `item_added` activity with identifiers in `metadata`) per research R5 in `apps/api/plane/utils/releases/access.py`
- [X] T037 [US1] Implement `handle_member_downgrade(workspace, user, acting_user)` (transfer ownership of data-model.md `Release.owner` to the acting admin or earliest-joined admin, delete `ReleaseEditor` rows, log `owner_changed`/`editor_removed`) in `apps/api/plane/utils/releases/access.py`, and call it from the remove, role-change-to-Guest, leave and deactivate paths in `apps/api/plane/app/views/workspace/member.py`
- [X] T038 [P] [US1] Create `ReleaseSerializer` (validates data-model.md `Release.name` required/trimmed and `Release.version` max length; read-only `version_badge`, `slug`, `status`, `owner`), `ReleaseEditorSerializer`, `ReleaseActivitySerializer` and a basic `ReleaseItemRowSerializer` (identifier, name, state, assignees, labels — research R6) in `apps/api/plane/app/serializers/release.py`, exported from `apps/api/plane/app/serializers/__init__.py`
- [X] T039 [US1] Implement `ReleaseViewSet` (list with `status`, `project_id`, `owner_id`, `target_date_after/before` filters and research R4 ordering; create with owner = caller, `draft`, slug allocation, `created` activity; retrieve with `editors[]` and `permissions`; partial update of name/version/target date with re-parse, slug change + `ReleaseSlugRedirect` (data-model.md `ReleaseSlugRedirect.slug`), `renamed`/`version_changed` activity and `on_content_change(..., "became_patch")`) and `GET activity/`, gated by `allow_permission([ADMIN, MEMBER], level="WORKSPACE")` and `ReleasesFeatureEnabledMixin`, in `apps/api/plane/app/views/release/base.py`
- [X] T040 [US1] Add editors (`POST editors/` with data-model.md `ReleaseEditor.member` validated as active Member/Admin, `DELETE editors/{member_id}/`) and `POST transfer-ownership/` (owner or Admin) with activity entries to `apps/api/plane/app/views/release/base.py`
- [X] T041 [US1] Implement `GET items/` (sections + rows), `GET item-search/?q=` (≤ 20 results from `accessible_issue_queryset`), `POST items/` (`issue_ids` and/or `paste`, calls `resolve_and_add_items` then `on_content_change(..., "item_added")`) and `DELETE items/{item_id}/` (409 `RELEASE_PUBLISHED` when published, `item_removed` activity) in `apps/api/plane/app/views/release/item.py`
- [X] T042 [US1] Wire release, editor, item and activity routes from contracts/app-api.md "Releases", "Editors and ownership" and "Items" into `apps/api/plane/app/urls/release.py`
- [X] T043 [P] [US1] Create the CI API serializer (API `Release` shape from contracts/ci-api.md) in `apps/api/plane/api/serializers/release.py` and add `release_docs` (tag `Releases`) to `apps/api/plane/utils/openapi/decorators.py`
- [X] T044 [US1] Implement CI endpoints (list/create/retrieve/patch releases; GET/POST items with `{"work_items": [...]}` through the same resolver) with `APIKeyAuthentication` + `ApiKeyRateThrottle` in `apps/api/plane/api/views/release.py`, routed in `apps/api/plane/api/urls/release.py`

### Implementation for User Story 1 (frontend)

- [X] T045 [P] [US1] Add `ReleaseService` methods (list, create, retrieve, update, activity, editors, transfer ownership, items list/search/add/remove) in `packages/services/src/release/release.service.ts`
- [X] T046 [US1] Implement list state, filters and create action in `apps/web/store/release/release.store.ts`, and release detail/items/editors/activity state in `apps/web/store/release/release-detail.store.ts`
- [X] T047 [P] [US1] Add the `releases` sidebar item (access Admin, Member) to `WORKSPACE_SIDEBAR_DYNAMIC_NAVIGATION_ITEMS` in `packages/constants/src/workspace.ts`, hidden when `is_releases_enabled` is false
- [X] T048 [US1] Register `:workspaceSlug/releases` and `:workspaceSlug/releases/:releaseId` in `apps/web/app/routes/extended.ts` and create `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/{layout,header,page}.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/{layout,header,page}.tsx` (Guests see an access-denied state)
- [X] T049 [P] [US1] Build the Releases list, filter bar (status, project, owner, target date) and create-release modal in `apps/web/components/releases/list/`
- [X] T050 [P] [US1] Build the release editor shell, item search picker and paste dialog (shows added rows and the not-added report, surfaces the 500-entry limit) in `apps/web/components/releases/editor/`
- [X] T051 [P] [US1] Build the editors/ownership modal and the release activity feed in `apps/web/components/releases/editors-modal.tsx` and `apps/web/components/releases/activity/`
- [X] T052 [P] [US1] Create the instance toggle page for `IS_RELEASES_ENABLED` in `apps/admin/app/(all)/(dashboard)/releases/{page,form}.tsx`, register it in `apps/admin/app/routes.ts` and `apps/admin/hooks/use-sidebar-menu/core.ts`
- [X] T053 [US1] Add US1 strings (list, filters, create, paste report, editors, activity verbs) to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: User Story 1 is fully functional — releases can be assembled and audited (MVP)

---

## Phase 4: User Story 2 - Write release notes from the work (Priority: P1)

**Goal**: Every work item has a Release note field; the release editor shows rows with written or drafted notes, lets owners/editors edit notes without project membership, groups items by label-mapped sections with drag-and-drop, intros and images.

**Independent Test**: quickstart.md S2 — drafts for empty notes; `ed` (not a BILL member) edits a BILL note in the release editor and the issue activity shows `ed`; `ed` cannot open the issue; 2,001 characters rejected; `bug` item lands in *Fixed*; images render.

### Tests for User Story 2 ⚠️

- [X] T054 [P] [US2] Unit tests for `draft_note_html` (title + first non-empty paragraph, escaping, sanitizing) and `save_release_note` (sanitize, `note_stripped`, 2,000 limit, activity enqueue) and the section-map helper (first match wins, case-insensitive, fallback *Other*) in `apps/api/plane/tests/unit/releases/test_render.py`
- [X] T055 [P] [US2] Contract tests for the project-scope release-note GET/PATCH (issue edit permission, `NOTE_TOO_LONG`, activity actor) in `apps/api/plane/tests/contract/app/test_issue_release_note_app.py`
- [X] T056 [US2] Extend `apps/api/plane/tests/contract/app/test_releases_app.py` with release-editor note edit by a non-member editor (saved, `IssueActivity` actor = editor, issue endpoints still 403/404), row draft fields, section CRUD/move/reorder and placement on add by label

### Implementation for User Story 2 (backend)

- [X] T057 [US2] Implement `save_release_note(issue, note_html, note_json, actor)` writing data-model.md `IssueReleaseNote.note_html`, `IssueReleaseNote.note_json` and `IssueReleaseNote.note_stripped` (validation per data-model.md `IssueReleaseNote.note_stripped`; raise `NOTE_TOO_LONG`) and enqueueing `issue_activity` with field `release_note`, plus `assign_section_for_item(release, item)` applying data-model.md `ChangelogSettings.section_map` (creates the missing data-model.md `ReleaseSection.name`) per research R7, in `apps/api/plane/utils/releases/notes.py`
- [X] T058 [P] [US2] Add `track_release_note` to `ISSUE_ACTIVITY_MAPPER` in `apps/api/plane/bgtasks/issue_activities_task.py`
- [X] T059 [P] [US2] Implement `draft_note_html(issue)` and `sanitize_public_html(html)` (nh3 public subset, FR-016) in `apps/api/plane/utils/releases/render.py`
- [X] T060 [US2] Extend `ReleaseItemRowSerializer` with `release_note_html`, `draft_note_html`, `is_draft_note`, `section_id`, `sort_order`, `audience_ids` (research R6) and add `ReleaseSectionSerializer` (data-model.md `ReleaseSection.name`, `ReleaseSection.intro_html` sanitized with the 2,000 visible-character limit) in `apps/api/plane/app/serializers/release.py`
- [X] T061 [US2] Call `assign_section_for_item` when items are added, and add `PATCH items/{item_id}/` (data-model.md `ReleaseItem.section`, `ReleaseItem.sort_order`) and `PATCH items/{item_id}/release-note/` (owner, editor or Admin; issue must be in this release; `note_edited` release activity) in `apps/api/plane/app/views/release/item.py`
- [X] T062 [P] [US2] Implement section endpoints (POST/PATCH/DELETE, delete moves items to "Other", `section_changed` activity) in `apps/api/plane/app/views/release/section.py`
- [X] T063 [P] [US2] Implement the project-scope `GET/PATCH .../issues/{issue_id}/release-note/` (existing issue view/edit permissions) in `apps/api/plane/app/views/issue/release_note.py`
- [X] T064 [P] [US2] Implement `POST releases/{id}/assets/` presigned upload with entity type `RELEASE_NOTE` in `apps/api/plane/app/views/release/asset.py`, and accept `ISSUE_RELEASE_NOTE` in the existing project asset endpoint in `apps/api/plane/app/views/asset/v2.py`
- [X] T065 [US2] Route section, item-placement, release-note and asset endpoints in `apps/api/plane/app/urls/release.py` and the project-scope release-note route in the existing issue URL module under `apps/api/plane/app/urls/`

### Implementation for User Story 2 (frontend)

- [X] T066 [P] [US2] Add release-note, section and asset methods to `packages/services/src/release/release.service.ts` and a work-item release-note service method in `packages/services/src/issue/`
- [X] T067 [P] [US2] Build the work-item Release note field (RichTextEditor, `EFileAssetType.ISSUE_RELEASE_NOTE`, 2,000-character limit message) in `apps/web/components/issues/release-note/` and render it under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`
- [X] T068 [US2] Add note editing, section CRUD and item move/reorder actions to `apps/web/store/release/release-detail.store.ts`
- [X] T069 [US2] Build release rows (identifier, title, state, assignees, labels, note or *Draft from work item* badge; no project link for non-members), inline note editor with image upload/paste/link, section groups with intros and drag-and-drop in `apps/web/components/releases/editor/`
- [X] T070 [US2] Add US2 strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: User Stories 1 and 2 work — releases have editable notes and sections

---

## Phase 5: User Story 3 - Review, approve and publish (Priority: P1)

**Goal**: Submit → approve/send back → schedule (IANA tz, DST dry run) or publish now, with patch skip-review, approval integrity, immutable snapshots, exactly-once publication (ETA + beat), `release.published` webhook and fan-out.

**Independent Test**: quickstart.md S3 — full status walk with role checks, auto return to draft on item add, scheduled publish within the minute, no duplicate webhook/email after re-running tasks, patch publish from draft with and without the skip setting, unschedule makes the ETA a no-op.

### Tests for User Story 3 ⚠️

- [X] T071 [P] [US3] Unit tests for `resolve_local` (Europe/Oslo normal time, spring-forward gap, fall-back overlap, past time rejected, invalid tz, truncation to minute) in `apps/api/plane/tests/unit/releases/test_scheduling.py`
- [X] T072 [P] [US3] Unit tests for `snapshot.build` (sanitized HTML, ordered sections, `audience_ids` on every node, draft text used for empty notes, missing items skipped, immutable rows, `rerender` kind) in `apps/api/plane/tests/unit/releases/test_snapshot.py`
- [X] T073 [P] [US3] Unit tests for `publish_release`/`publish_due_releases`/`fan_out_publication`: not before `publish_at`, stale `schedule_token` no-op, archived/unscheduled no-op, concurrent triggers create one `ReleasePublication`, webhook claimed once (freezegun) in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`
- [X] T074 [US3] Extend `apps/api/plane/tests/contract/app/test_releases_app.py` with workflow endpoints: `APPROVAL_REQUIRED`, `SELF_APPROVAL` for owner and editor, send-back comment required, schedule dry run / `SCHEDULE_IN_PAST`, unschedule targets, patch publish from draft (`published_without_review`), `RELEASE_EMPTY`, approval kept on wording edits and lost on item add/version→patch
- [X] T075 [P] [US3] Contract tests for approval settings and approvers endpoints (Admin only) in `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`

### Implementation for User Story 3 (backend)

- [X] T076 [P] [US3] Implement `resolve_local(local_datetime, timezone)` per research R9 (output stored as data-model.md `Release.publish_at`, tz name as `Release.publish_timezone`) in `apps/api/plane/utils/releases/scheduling.py`
- [X] T077 [US3] Implement `snapshot.build(release, kind)` producing the data-model.md `ReleaseSnapshot.content` shape, incrementing data-model.md `Release.snapshot_version` and setting `Release.current_snapshot`, with `img src` rewritten to `/api/public/changelog/{slug}/assets/{image_id}/` for `copied` data-model.md `ReleaseImage.status` rows and other images removed, in `apps/api/plane/utils/releases/snapshot.py`
- [X] T078 [US3] Implement `publish_release(release_id, schedule_token)`, `publish_due_releases()` and `fan_out_publication(publication_id)` (conditional-update claims on data-model.md `ReleasePublication.webhook_dispatched_at` and `ReleasePublication.emails_started_at`; first publish sets data-model.md `Release.published_at` once; `transaction.on_commit` enqueue; `bump_generation`; email dispatch hook calls `send_release_emails` when available) per research R8 in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T079 [US3] Register `publish-due-releases` every minute (`crontab(minute="*")`) in `apps/api/plane/celery.py` and add `plane.bgtasks.release_publish_task` to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`
- [X] T080 [P] [US3] Add the `"release"` event branch (payload per contracts/webhook-event.md, `X-Plane-Event: release`, stable `X-Plane-Delivery` per webhook × publication) in `apps/api/plane/bgtasks/webhook_task.py` and `release` (data-model.md `Webhook.release`) to `apps/api/plane/app/serializers/webhook.py`
- [X] T081 [US3] Implement workflow endpoints `submit/`, `approve/`, `send-back/` (comment 1..2000, data-model.md `ReleaseActivity.comment`), `schedule/` (dry run, `apply_async(eta=publish_at)` on commit), `unschedule/` and `publish/` (202, sets data-model.md `Release.publish_requested_at`) calling `transitions.apply`, with the error codes from contracts/app-api.md "Workflow", in `apps/api/plane/app/views/release/workflow.py`
- [X] T082 [US3] Add `approval_blockers[]`, `draft_note_items[]` and full `permissions` (`can_approve`, `can_publish`) to the release retrieve response in `apps/api/plane/app/serializers/release.py`, and route workflow endpoints in `apps/api/plane/app/urls/release.py`
- [X] T083 [P] [US3] Implement Admin-only `GET/PATCH changelog/settings/` for the approval fields (data-model.md `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skip_review`) with `ChangelogSettingsActivity` rows, plus `GET changelog/settings/activity/`, in `apps/api/plane/app/views/changelog/settings.py` and a `ChangelogSettingsSerializer` in `apps/api/plane/app/serializers/changelog.py`
- [X] T084 [P] [US3] Implement approvers endpoints (`GET/POST changelog/approvers/`, `DELETE changelog/approvers/{member_id}/`; data-model.md `ChangelogApprover.member` must be an active Member) in `apps/api/plane/app/views/changelog/approver.py`
- [X] T085 [US3] Route changelog settings, settings activity and approvers in `apps/api/plane/app/urls/release.py`

### Implementation for User Story 3 (frontend)

- [X] T086 [P] [US3] Add workflow methods to `packages/services/src/release/release.service.ts` and settings/approvers methods to `packages/services/src/release/changelog-settings.service.ts`
- [X] T087 [US3] Add workflow actions to `apps/web/store/release/release-detail.store.ts` and approval settings/approvers state to `apps/web/store/release/changelog-settings.store.ts`
- [X] T088 [US3] Build the workflow bar (status, submit/approve/send back/schedule/unschedule/publish by `permissions`), send-back comment modal, approve/publish dialog listing `draft_note_items`, "no other eligible approver" notice, and schedule dialog (date, time, IANA tz picker, dry-run UTC preview) in `apps/web/components/releases/workflow/`
- [X] T089 [P] [US3] Add the `release` event checkbox to the webhook form in `apps/web/components/web-hooks/form/`
- [X] T090 [US3] Add the `changelog` entry to `WORKSPACE_SETTINGS` (FEATURES category) in `packages/constants/src/settings/workspace.ts`, register the settings route in `apps/web/app/routes/extended.ts`, and build `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx` with the approval section and approvers picker from `apps/web/components/settings/changelog/`
- [X] T091 [US3] Add US3 strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: All P1 stories work — releases can be reviewed and published exactly once

---

## Phase 6: User Story 4 - Public changelog page, feed and email (Priority: P2)

**Goal**: Admins enable and brand the changelog; anyone reads the page, release pages and RSS/Atom feeds; readers subscribe with double opt-in and get one email per publish; archive, rename and disable propagate within 1 minute; embargo holds everywhere.

**Independent Test**: quickstart.md S4 plus the embargo matrix — enable, publish two releases (one with a targeted section), check page/feed/headers anonymously, subscribe twice, confirm, receive one email, unsubscribe, archive, rename (301), disable (all 404).

### Tests for User Story 4 ⚠️

- [X] T092 [P] [US4] Contract tests for page list/pagination, release by slug and old-slug redirect, feeds (≤ 50, published only), public cache headers (no `Set-Cookie`/`Vary: Cookie`), subscribe/confirm/unsubscribe (identical 202, 48 h expiry via freezegun, idempotent unsubscribe), page reactions, archive/rename/disable propagation via generation bump in `apps/api/plane/tests/contract/app/test_changelog_public.py`
- [X] T093 [P] [US4] Embargo matrix contract test: every public surface (page, release page by guessed slug, redirect table, feeds, widget `entries/`, asset URL, subscribe, error bodies) × every unpublished status (`draft`, `in_review`, `approved`, `scheduled`, `archived`) plus changelog disabled and instance flag off, asserting identical 404s/absence (SC-004 gate) in `apps/api/plane/tests/contract/app/test_changelog_embargo_matrix.py`
- [X] T094 [P] [US4] Unit tests for confirmation and release emails (one per confirmed subscriber, unique delivery rows under retries, targeted nodes removed, `List-Unsubscribe`/`List-Unsubscribe-Post` headers, permanent 5xx → `bounced`) in `apps/api/plane/tests/unit/bg_tasks/test_changelog_email_task.py`
- [X] T095 [US4] Extend `apps/api/plane/tests/contract/app/test_changelog_settings_app.py` with enable/branding validation (`accent_color`, http/https `back_link_url`), widget key generated on first enable, generation bump and subscriber list

### Implementation for User Story 4 (backend)

- [X] T096 [US4] Implement `ChangelogPublicQuerySet.visible()` (published, `published_at <= now`, changelog enabled, instance flag on — research R11) and `filter_snapshot(content, audience_keys)` (research R7 visibility rule; anonymous = no audiences) in `apps/api/plane/utils/releases/audience.py`
- [X] T097 [US4] Extend `apps/api/plane/app/views/changelog/settings.py` and `ChangelogSettingsSerializer` with data-model.md `ChangelogSettings.is_enabled` (generate data-model.md `ChangelogSettings.widget_key` on first enable), `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url` (validation per data-model.md "Validation summary"), and response fields `public_url`, `feed_urls`, `snippet`; bump generation on visible changes
- [X] T098 [P] [US4] Implement the read-only subscribers list with status counts in `apps/api/plane/app/views/changelog/subscriber.py` and route it in `apps/api/plane/app/urls/release.py`
- [X] T099 [US4] Implement `POST releases/{id}/archive/` via `transitions.apply(..., "archive")` (owner or Admin; data-model.md `Release.archived_at`; bumps generation) in `apps/api/plane/app/views/release/workflow.py`
- [X] T100 [US4] Re-render published releases on edit: call `snapshot.build(release, "rerender")` + `bump_generation` (no email, no webhook — FR-008) from name/version PATCH in `apps/api/plane/app/views/release/base.py`, note edits in `apps/api/plane/app/views/release/item.py` and section edits in `apps/api/plane/app/views/release/section.py`
- [X] T101 [US4] Implement Plane-stored image copying (`/api/assets/v2/...`/`FileAsset` sources → `S3Storage.copy_object` into `changelog/{workspace_id}/{release_id}/{uuid}`, recording data-model.md `ReleaseImage.source_hash`, `ReleaseImage.status`, `ReleaseImage.object_key`, `ReleaseImage.content_type`) as `copy_release_images(release_id)` in `apps/api/plane/bgtasks/release_image_task.py`, called before `snapshot.build` in `apps/api/plane/bgtasks/release_publish_task.py`, and added to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`
- [X] T102 [US4] Implement public views in `apps/api/plane/space/views/changelog.py`: page list (20/page, branding, generation-keyed Redis cache, public headers), release by slug with `redirect_to` for `ReleaseSlugRedirect`, asset endpoint (302 to ≤ 5 min presigned URL with `ResponseContentType`, `nosniff`, sandbox CSP, 404 unless visible — FR-048), RSS/Atom feeds via `django.contrib.syndication` (`Rss201rev2Feed`, `Atom1Feed`, guid = release UUID), page reactions (data-model.md `ChangelogReaction.entry_key`, `ChangelogReaction.reader_kind`, `ChangelogReaction.reader_id`, `ChangelogReaction.emoji` from the allowlist) with counts — all returning the same 404 body for every not-found reason
- [X] T103 [US4] Implement subscribe (always 202; data-model.md `ChangelogSubscriber.email` lowercased, `ChangelogSubscriber.status` transitions, `ChangelogSubscriber.confirm_token_hash`, re-send at most once per 10 min), confirm (data-model.md `ChangelogSubscriber.confirm_sent_at` 48 h window, issues `ChangelogSubscriber.unsubscribe_token_hash`, `TOKEN_INVALID`) and one-click unsubscribe (RFC 8058, idempotent) in `apps/api/plane/space/views/changelog.py`
- [X] T104 [P] [US4] Create subscribe and reaction throttles (`SimpleRateThrottle`, per IP and per email/reader — research R16) in `apps/api/plane/throttles/changelog.py` and add their rates to `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]` in `apps/api/plane/settings/common.py`
- [X] T105 [P] [US4] Create email templates `apps/api/templates/emails/changelog/confirm_subscription.html` and `apps/api/templates/emails/changelog/release_published.html` (branding, filtered public notes, unsubscribe link)
- [X] T106 [US4] Implement `send_confirmation_email` and chunked `send_release_emails(publication_id)` (500 subscribers per task; `get_or_create` data-model.md `ReleaseEmailDelivery.status` rows, `pending→sending` conditional flip, retries resume pending only, sets data-model.md `ReleasePublication.emails_completed_at`, `bounced` on permanent 5xx) in `apps/api/plane/bgtasks/changelog_email_task.py`; add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`
- [X] T107 [US4] Route page, release, asset, feed, reaction, subscribe, confirm and unsubscribe endpoints in `apps/api/plane/space/urls/changelog.py`

### Implementation for User Story 4 (frontend)

- [X] T108 [P] [US4] Implement `SitesChangelogService` (page, release, subscribe, confirm, unsubscribe, reactions) in `packages/services/src/release/sites-changelog.service.ts` with Vitest tests in `packages/services/src/release/sites-changelog.service.test.ts`
- [X] T109 [US4] Register `:workspaceSlug/changelog`, `:workspaceSlug/changelog/:versionSlug`, `:workspaceSlug/changelog/subscribe/confirm` and `:workspaceSlug/changelog/unsubscribe` in `apps/space/app/routes.ts`
- [X] T110 [US4] Create `apps/space/app/[workspaceSlug]/changelog/{layout,page}.tsx` and `apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx` with anonymous server loaders (no cookie forwarding), `meta` (indexable, RSS/Atom alternate links), `headers` (public cache) and 301 on `redirect_to`, plus a static identical not-found view
- [X] T111 [P] [US4] Create `apps/space/app/[workspaceSlug]/changelog/subscribe/confirm/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/unsubscribe/page.tsx` (POST on load, `no-store`)
- [X] T112 [P] [US4] Build release card, sections, reactions and subscribe form components in `apps/space/components/changelog/`
- [X] T113 [US4] Add the enable toggle and branding form (title, logo, accent colour, back link), public URL/feed URLs and the subscribers list to the changelog settings page in `apps/web/components/settings/changelog/` and `apps/web/store/release/changelog-settings.store.ts`
- [X] T114 [US4] Add the archive action to the workflow bar in `apps/web/components/releases/workflow/` and US4 strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: The public changelog is live and embargo-safe

---

## Phase 7: User Story 5 - Preview unpublished releases in place (Priority: P2)

**Goal**: Signed-in workspace Members/Admins see unpublished releases with a "Preview" ribbon on the Space pages; editors can mint a 1-hour, release-scoped widget preview link.

**Independent Test**: quickstart.md S5 steps 1–2 — signed-in Member sees previews; immediate anonymous `curl` sees none; `preview/` without session returns `{"releases": []}` with `no-store`; preview link token is issued and expires after 1 hour. (Widget rendering of the preview is verified in US6.)

### Tests for User Story 5 ⚠️

- [X] T115 [P] [US5] Unit tests for preview token create/verify (1 h `max_age`, wrong workspace, archived release, tampered signature) in `apps/api/plane/tests/unit/releases/test_identify.py`
- [X] T116 [US5] Extend `apps/api/plane/tests/contract/app/test_changelog_public.py` with `preview/` for Member/Admin (preview releases, `no-store` + `Vary`), Guest/non-member/anonymous (`{"releases": []}`), and `POST releases/{id}/preview-link/` permissions

### Implementation for User Story 5

- [X] T117 [US5] Implement `create_preview_token(release)` and `verify_preview_token(token, workspace)` with `TimestampSigner(salt="plane.changelog.preview")` per research R13 in `apps/api/plane/utils/releases/identify.py`
- [X] T118 [US5] Implement `POST releases/{id}/preview-link/` (owner, editor) in `apps/api/plane/app/views/release/workflow.py` and route it in `apps/api/plane/app/urls/release.py`
- [X] T119 [US5] Implement `GET changelog/{slug}/preview/` (session auth; Member/Admin only, live-rendered draft/in_review/approved/scheduled releases with `preview: true`; everyone else `200 {releases: []}`; personal cache headers) in `apps/api/plane/space/views/changelog.py` and route it in `apps/api/plane/space/urls/changelog.py`
- [X] T120 [US5] Add a client-side preview effect to the Space changelog pages (after `/api/users/me/` succeeds, fetch `preview/` and merge releases) in `apps/space/app/[workspaceSlug]/changelog/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx`, with a preview ribbon component in `apps/space/components/changelog/preview-ribbon.tsx`
- [X] T121 [US5] Add a "Copy widget preview link" action in `apps/web/components/releases/workflow/`, `preview-link` in `packages/services/src/release/release.service.ts`, and US5 strings in `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: Editors can preview releases on the public page without leaking them

---

## Phase 8: User Story 6 - In-app "What's new" widget with identified readers and audiences (Priority: P2)

**Goal**: An embeddable, framework-free widget with badge, unread count and 20 latest entries; HS256-identified readers with audiences, per-reader unread state, reactions and Intake feedback; regenerable widget key and identify secret; widget preview via preview links.

**Independent Test**: quickstart.md S6 (and S5 step 3) — embed on a static page; anonymous badge/entries; identified with and without `enterprise`; forged/expired/`alg=none` tokens degrade to anonymous; one reaction kept; identified feedback creates an Intake item; anonymous feedback refused; rotated key 404s; unset feedback project hides the action; preview link shows the ribbon.

### Tests for User Story 6 ⚠️

- [X] T122 [P] [US6] Extend `apps/api/plane/tests/unit/releases/test_identify.py` with identify-token cases (valid HS256; signed with widget key; `alg=none`; RS256 header; `exp - iat > 86400`; expired; missing `sub`/`iat`; > 50 audiences; > 200-char claim; malformed)
- [X] T123 [P] [US6] Contract tests for widget endpoints: key required/rotated → 404, CORS `*` + `OPTIONS`, `entries/` public headers and no targeted content even with a token, `me/` `no-store` with targeted/preview entries and unread count, `seen/`, reactions (one per reader, anonymous dedup by reader header), feedback (identified → Intake item with title, requester email, `extra`, link; anonymous → `IDENTIFY_REQUIRED`; no project → 404), identify-secret regenerate/reveal (Admin only, `no-store`), back-to-back requests for different readers never share content (SC-005) in `apps/api/plane/tests/contract/app/test_changelog_widget.py`
- [X] T124 [P] [US6] Vitest tests for reader id persistence, token kept in memory only, preview param pickup, unread badge/event, panel rendering in Shadow DOM, and `credentials: "omit"` fetches in `packages/changelog-widget/src/*.test.ts`
- [X] T125 [P] [US6] Implement `buildWidgetSnippet(spaceBaseUrl, workspaceSlug, widgetKey)` with Vitest tests in `packages/utils/src/releases/snippet.ts` and `packages/utils/src/releases/snippet.test.ts`

### Implementation for User Story 6 (backend)

- [X] T126 [US6] Implement `verify_identify_token(token, settings)` per research R13 (decrypting data-model.md `ChangelogSettings.identify_secret`; claim rules from contracts/widget.md "Identify token"), `generate_widget_key()` (data-model.md `ChangelogSettings.widget_key` format) and `generate_identify_secret()` in `apps/api/plane/utils/releases/identify.py`
- [X] T127 [US6] Add `POST changelog/settings/regenerate-widget-key/` and `POST changelog/settings/identify-secret/` (`regenerate`/`reveal`, Admin only, `no-store`; data-model.md `ChangelogSettingsActivity.old_value`/`new_value` record only "regenerated"; bump generation) and data-model.md `ChangelogSettings.feedback_project` (must have intake enabled) to `apps/api/plane/app/views/changelog/settings.py`, routed in `apps/api/plane/app/urls/release.py`
- [X] T128 [US6] Implement widget views in `apps/api/plane/space/views/changelog_widget.py`: CORS base class (`*`, no credentials, own `OPTIONS`, allowed headers from contracts/widget.md), key lookup → 404, `config/` (`feedback_enabled` false when the project is unset/deleted/archived/intake off), `entries/` (20 latest public entries, public cache, ignores tokens), `me/` (identified, `targeted_entries` from the audience-set-hash Redis cache, `preview_entries` from `X-Plane-Changelog-Preview`, unread count via data-model.md `ChangelogReadState.last_seen_published_at`, `my_reactions`; personal headers), `seen/`, `reactions/` (upsert one row per data-model.md `ChangelogReaction.reader_kind`/`ChangelogReaction.reader_id`/`ChangelogReaction.entry_key`; emoji from allowlist)
- [X] T129 [US6] Implement `feedback/` (valid identify token required; plain text 1–5,000 chars; Triage `Issue` titled `Feedback on {name} {version} — {entry}`; `IntakeIssue` with `SourceType.CHANGELOG_WIDGET`, `source_email`, `extra`; `IssueLink` to the release page; system activity) in `apps/api/plane/space/views/changelog_widget.py`
- [X] T130 [US6] Add feedback throttles (per IP and per reader) to `apps/api/plane/throttles/changelog.py` with rates in `apps/api/plane/settings/common.py`, and narrow `CORS_URLS_REGEX` to `^(?!/api/public/changelog-widget/).*$` in `apps/api/plane/settings/common.py`
- [X] T131 [US6] Route `changelog-widget/{slug}/{config,entries,me,seen,reactions,feedback}/` in `apps/api/plane/space/urls/changelog.py`

### Implementation for User Story 6 (widget package and frontend)

- [X] T132 [P] [US6] Implement API client (`credentials: "omit"`, `?key=`, reader/preview/`Authorization` headers) in `packages/changelog-widget/src/api.ts`
- [X] T133 [P] [US6] Implement anonymous reader id (`localStorage["plane_changelog_reader"]`, UUID v4) in `packages/changelog-widget/src/reader-id.ts` and state (in-memory token, entries merge, unread count, `unread` event) in `packages/changelog-widget/src/state.ts`
- [X] T134 [US6] Implement Shadow DOM UI (launcher or `data-target` badge, `data-position`, panel with 20 entries, reactions, feedback form or sign-in prompt, preview ribbon, `prefers-color-scheme`) in `packages/changelog-widget/src/ui.ts`
- [X] T135 [US6] Implement bootstrap from `script[data-workspace][data-key]`, `plane_changelog_preview` URL param, and `window.PlaneChangelog` (`identify`, `logout`, `open`, `close`, `on`) in `packages/changelog-widget/src/index.ts`
- [X] T136 [US6] Copy `packages/changelog-widget/dist/widget.js` to `apps/space/public/changelog-widget/v1.js` as part of the Space build (build script in `apps/space/package.json`, `turbo.json` dependency on `@plane/changelog-widget#build`)
- [X] T137 [US6] Build the widget settings page (snippet via `buildWidgetSnippet`, regenerate key with confirmation, reveal/regenerate identify secret, feedback project picker) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/widget/page.tsx` and `apps/web/components/settings/changelog/`, with store actions in `apps/web/store/release/changelog-settings.store.ts` and service methods in `packages/services/src/release/changelog-settings.service.ts`
- [X] T138 [US6] Add US6 strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: The widget works anonymously, identified, with previews and feedback

---

## Phase 9: User Story 7 - Audiences and targeting (Priority: P3)

**Goal**: Admins manage audiences; owners/editors target a release, section or item; targeted content is excluded from page/feed/email and shown in the widget only to matching readers; deleted-audience content stays hidden; widening visibility forces re-approval.

**Independent Test**: quickstart.md S7 — create `beta`, target a whole release, publish; absent from page/feed/email, visible in the widget only for `beta`; delete `beta` → usage warning and content hidden from everyone.

### Tests for User Story 7 ⚠️

- [X] T139 [P] [US7] Unit tests for `filter_snapshot` and visibility (untargeted public, release/section/item targeting, ancestor rule, deleted audience stays hidden, multiple audiences) in `apps/api/plane/tests/unit/releases/test_audience.py`
- [X] T140 [US7] Extend `apps/api/plane/tests/contract/app/test_changelog_settings_app.py` with audience CRUD, key validation, usage count, soft delete + generation bump; and `apps/api/plane/tests/contract/app/test_releases_app.py` with targeting PUTs, `audience_changed` activity, and auto return to draft when a target is removed while approved/scheduled

### Implementation for User Story 7

- [X] T141 [P] [US7] Implement audience CRUD and `usage/` (distinct releases at any level) with data-model.md `ChangelogAudience.key` validation and `ChangelogAudience.display_name`, soft delete keeping target rows, settings activity and generation bump, in `apps/api/plane/app/views/changelog/audience.py` with a serializer in `apps/api/plane/app/serializers/changelog.py`
- [X] T142 [P] [US7] Implement `PUT releases/{id}/audiences/`, `PUT .../sections/{section_id}/audiences/`, `PUT .../items/{item_id}/audiences/` (diff target rows of data-model.md `ReleaseAudienceTarget.audience`, `ReleaseSectionAudienceTarget.audience`, `ReleaseItemAudienceTarget.audience`; removal → `on_content_change(..., "visibility_widened")`; `audience_changed` activity; re-render if published) in `apps/api/plane/app/views/release/audience.py`
- [X] T143 [US7] Route audience and targeting endpoints in `apps/api/plane/app/urls/release.py`
- [X] T144 [US7] Verify every reader applies `filter_snapshot` (page, release, feeds in `apps/api/plane/space/views/changelog.py`; email in `apps/api/plane/bgtasks/changelog_email_task.py`; widget `entries/`/`me/` in `apps/api/plane/space/views/changelog_widget.py`) and that a fully targeted release is omitted entirely from page/feed/email
- [X] T145 [P] [US7] Build the audiences settings page (list, create, rename, delete with usage warning) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/audiences/page.tsx` and `apps/web/components/settings/changelog/`, with store/service methods in `apps/web/store/release/changelog-settings.store.ts` and `packages/services/src/release/changelog-settings.service.ts`
- [X] T146 [US7] Add audience targeting pickers for release, section and item in `apps/web/components/releases/editor/`, actions in `apps/web/store/release/release-detail.store.ts`, and US7 strings in `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: Audience targeting is enforced on every surface

---

## Phase 10: User Story 8 - Images in notes that work for readers (Priority: P3)

**Goal**: External image links are copied into Plane storage at schedule/publish time with type sniffing, size/time/redirect limits and SSRF hard-blocking; internal hosts work only when instance-enabled and workspace-configured; a publish log shows outcomes without response content.

**Independent Test**: quickstart.md S8 — publish with uploaded image, redirecting link, octet-stream PNG, HTML-as-PNG, SVG, 11 MB file, loopback/metadata/private URLs (local listener records no hits), internal host with flag on/off; inspect the publish log and asset URL before/after publish.

### Tests for User Story 8 ⚠️

- [X] T147 [P] [US8] Unit tests for `is_always_blocked_ip` and `resolve_and_validate(..., always_blocked=...)` (loopback, `169.254.169.254`, `fd00:ec2::254`, `0.0.0.0/8`, multicast, Plane service IPs blocked even when allowlisted) in `apps/api/plane/tests/unit/utils/test_ip_address_always_blocked.py`
- [X] T148 [P] [US8] Unit tests for `sniff_image_type` (PNG, JPEG, GIF87a/89a, WebP, HTML, SVG, empty) and internal-host policy (exact host, `*.suffix`, CIDR inside/outside instance ranges, flag off) in `apps/api/plane/tests/unit/releases/test_images.py`
- [X] T149 [P] [US8] Unit tests for external copying (≤ 5 redirects, redirect hop to private IP blocked before connect, `too_large`, `timeout`, `unsupported_type`, `http_error`, stored with detected type, log never contains body, failed images removed from snapshot) in `apps/api/plane/tests/unit/bg_tasks/test_release_image_task.py`

### Implementation for User Story 8

- [X] T150 [US8] Add `is_always_blocked_ip()` (including Plane service hostnames resolved from `DATABASE_URL`, `REDIS_URL`, `AMQP_URL`, `AWS_S3_ENDPOINT_URL` and base URLs) and the `always_blocked` parameter to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`, checked before the allowlist (research R14)
- [X] T151 [US8] Thread `always_blocked` and `allowed_ips` through `pinned_fetch_following_redirects` (every hop) in `apps/api/plane/utils/url_security.py`
- [X] T152 [P] [US8] Implement `sniff_image_type(bytes)` and `internal_host_policy(settings, instance_config)` (validating data-model.md `ChangelogSettings.internal_image_hosts` against `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES`) in `apps/api/plane/utils/releases/images.py`
- [X] T153 [US8] Extend `copy_release_images` with external fetches (`pinned_fetch_following_redirects(max_redirects=5, timeout=30, stream=True)`, `read_capped_body(max_bytes=CHANGELOG_IMAGE_MAX_BYTES, max_seconds=30)`, magic-byte type, `ContentDisposition: inline`), recording data-model.md `ReleaseImage.http_status`, `ReleaseImage.failure_reason` (fixed codes only), `ReleaseImage.size`, `ReleaseImage.attempted_at`; run it at schedule time (prepare) from `apps/api/plane/app/views/release/workflow.py` and again at publish, in `apps/api/plane/bgtasks/release_image_task.py`
- [X] T154 [US8] Implement `GET releases/{id}/publish-log/` (owner, editor, Admin; URL, status, HTTP status, reason) in `apps/api/plane/app/views/release/workflow.py` and route it in `apps/api/plane/app/urls/release.py`
- [X] T155 [US8] Accept data-model.md `ChangelogSettings.internal_image_hosts` in the settings PATCH only when `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS` is on and entries are within the instance ranges; return `internal_image_hosts_allowed` and `instance_allowed_ranges` in `apps/api/plane/app/views/changelog/settings.py`
- [X] T156 [US8] Extend `apps/api/plane/tests/contract/app/test_changelog_settings_app.py` with internal image host acceptance/rejection and `apps/api/plane/tests/contract/app/test_releases_app.py` with publish-log access
- [X] T157 [P] [US8] Add `ENABLE_CHANGELOG_INTERNAL_IMAGE_HOSTS`, `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` and `CHANGELOG_IMAGE_MAX_BYTES` fields to `apps/admin/app/(all)/(dashboard)/releases/form.tsx`
- [X] T158 [P] [US8] Build the publish log panel in `apps/web/components/releases/publish-log/` and the internal image hosts setting (shown only when allowed) in `apps/web/components/settings/changelog/`, with service/store methods and US8 strings in `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Translations, docs, quality gates and end-to-end validation

- [X] T159 Translate the `releases` namespace into all 21 non-English locales under `packages/i18n/src/locales/<lang>/releases.json` using the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T160 [P] Verify drf-spectacular output for the `Releases` tag (examples, error codes) via `apps/api/plane/utils/openapi/decorators.py` and `apps/api/plane/api/views/release.py`
- [X] T161 [P] Check the widget bundle size (target < 25 kB gzip, research R12) and trim dependencies in `packages/changelog-widget/`
- [X] T162 [P] Confirm every new `.py`, `.ts` and `.tsx` file under `apps/` and `packages/` carries the COPYRIGHT header per `COPYRIGHT_CHECK.md`
- [X] T163 Run `cd apps/api && uv run ruff check .` and `pnpm check`; fix all findings (`pnpm fix` for format/lint)
- [X] T164 Run `cd apps/api && uv run python manage.py makemigrations --check --dry-run` and confirm `apps/api/migrations_lockfile.txt` lists `0126_releases_changelog`
- [X] T165 Run the package tests `pnpm turbo run test --filter=@plane/changelog-widget --filter=@plane/utils --filter=@plane/services`
- [X] T166 Run the full backend suite defined in `docker-compose-test.yml`: `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` (no regressions in issues, webhooks, intake, member removal)
- [X] T167 Walk through quickstart.md manual scenarios S1–S8 in `specs/001-releases-public-changelog/quickstart.md` and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (single migration, domain rules)
- **User Stories (Phase 3–10)**: All depend on Foundational completion
- **Polish (Phase 11)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories. **MVP.**
- **US2 (P1)**: After Foundational. Uses US1's release, items endpoints and editor shell (T039, T041, T050), so it is built on top of US1.
- **US3 (P1)**: Needs releases with items (US1). Snapshot uses notes/drafts from US2 (T057, T059). Testable without public pages: it checks state, activity, webhook and publication rows.
- **US4 (P2)**: Needs published snapshots from US3 (T077, T078). The email fan-out plugs into US3's `fan_out_publication`.
- **US5 (P2)**: Needs US4's Space pages and public views (T102, T110).
- **US6 (P2)**: Needs US4 visibility/filter helpers (T096) and the widget key generated on enable (T097). It also consumes US5's preview tokens (T117) for widget preview (US5 scenario 3).
- **US7 (P3)**: Targeting tables exist from Phase 2. Needs US4 readers (T102, T106) and US6 widget endpoints (T128) to verify filtering on every surface (T144).
- **US8 (P3)**: Needs US4's image copy task and asset endpoint (T101, T102) and US3's publish/schedule paths (T078, T081).

### Within Each User Story

- Tests are written first and must FAIL before implementation
- Domain modules (`plane/utils/releases/*`) before serializers, serializers before views, views before URLs
- Backend endpoints before services/stores, stores before components
- English strings added with each story; translations in Polish

### Parallel Opportunities

- Setup: T002 and T003 in parallel with T001
- Foundational: T010 and T012 alongside the `release.py` model chain (T004→T009); T015–T019, T023 in parallel once models exist; all foundational tests T024–T027 in parallel; frontend foundation T028–T031 in parallel with the backend
- Inside each story, all test tasks marked [P] run together, and backend vs. frontend [P] tasks run in parallel once the contract is fixed
- US7's settings UI (T145) and US8's admin form (T157) can be built in parallel with their backend work

---

## Parallel Example: User Story 1

```bash
# Tests first (all [P]):
Task: "Unit tests for parse_paste and accessible_issue_queryset in apps/api/plane/tests/unit/releases/test_access.py"
Task: "Contract tests for releases CRUD/paste/editors in apps/api/plane/tests/contract/app/test_releases_app.py"
Task: "Contract tests for the CI API in apps/api/plane/tests/contract/api/test_releases_api.py"

# Independent implementation pieces:
Task: "Create ReleaseSerializer & friends in apps/api/plane/app/serializers/release.py"
Task: "Create CI API serializer in apps/api/plane/api/serializers/release.py"
Task: "Add ReleaseService methods in packages/services/src/release/release.service.ts"
Task: "Add the releases sidebar item in packages/constants/src/workspace.ts"
Task: "Create the admin instance toggle page in apps/admin/app/(all)/(dashboard)/releases/"
```

## Parallel Example: User Story 4

```bash
Task: "Public contract tests in apps/api/plane/tests/contract/app/test_changelog_public.py"
Task: "Embargo matrix in apps/api/plane/tests/contract/app/test_changelog_embargo_matrix.py"
Task: "Email task unit tests in apps/api/plane/tests/unit/bg_tasks/test_changelog_email_task.py"
Task: "Throttles in apps/api/plane/throttles/changelog.py"
Task: "Email templates in apps/api/templates/emails/changelog/"
Task: "SitesChangelogService in packages/services/src/release/sites-changelog.service.ts"
```

## Parallel Example: User Story 6

```bash
Task: "Widget contract tests in apps/api/plane/tests/contract/app/test_changelog_widget.py"
Task: "Widget Vitest tests in packages/changelog-widget/src/*.test.ts"
Task: "Snippet builder in packages/utils/src/releases/snippet.ts"
Task: "Widget API client in packages/changelog-widget/src/api.ts"
Task: "Reader id and state in packages/changelog-widget/src/{reader-id,state}.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md S1 and the US1 tests
5. Deploy/demo: releases replace the "module bent into a release" workaround

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → assemble releases (MVP)
3. US2 → notes and sections
4. US3 → review and exactly-once publishing (internal end-to-end complete)
5. US4 → public changelog, feeds, email (first customer-facing surface; embargo matrix is the gate)
6. US5 → in-place preview
7. US6 → widget
8. US7 → audiences
9. US8 → external images
10. Polish → translations, full suite, quickstart walk-through

### Parallel Team Strategy

1. The whole team completes Setup + Foundational.
2. Then:
   - Developer A: US1 → US2 → US3 (critical path)
   - Developer B: frontend for US1/US2 alongside A, then the Space pages for US4
   - Developer C: `packages/changelog-widget` (T132–T135) against the widget contract, and the SSRF/image work of US8 (T147–T152), which only depends on Phase 2
3. Integrate in priority order and validate each story at its checkpoint.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Field constraints are cited as data-model.md `Entity.field`; data-model.md stays the canonical source
- Several stories extend the same files (`test_releases_app.py`, `release.service.ts`, `release-detail.store.ts`, `urls/release.py`, `releases.json`); those tasks are sequential across stories
- Commit after each task or logical group; the migration and lockfile are committed together
- Avoid: vague tasks, same-file conflicts within a phase, hand-editing `migrations_lockfile.txt`
