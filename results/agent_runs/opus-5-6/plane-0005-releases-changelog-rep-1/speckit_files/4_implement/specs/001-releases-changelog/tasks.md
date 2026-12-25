---
description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature and plan.md lists security tests that must exist. `apps/web`, `apps/space` and `apps/admin` have no unit test runner (research R25), so their screens are checked with quickstart.md and their logic goes into tested packages.

**Organization**: One phase per user story, in priority order. The P2 stories follow the delivery order in plan.md (US7, US6, US8, US9, US11).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks next to it (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- Paths are relative to the repository root
- "R4" and similar refer to research.md, "FR-009" to spec.md. A path such as `releases/<id>/submit/` is defined in the named contract

## Conventions for every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- data-model.md is the only source of field rules. Tasks cite fields as `Entity.field` and do not repeat the rules.
- Views stay thin and call `apps/api/plane/utils/releases/`. Views never repeat an access, targeting or status rule.
- Python tests are marked `unit` or `contract` and run in Docker (see `AGENTS.md`).
- Screens refer to translation keys. The strings task that ends each story adds those keys to **all** locales, because CI fails when a locale is missing a key (FR-071).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Empty packages, namespaces and shared types that later tasks fill in

- [X] T001 Create Python packages with `__init__.py` in `apps/api/plane/utils/releases/`, `apps/api/plane/app/views/release/`, `apps/api/plane/app/views/changelog/`, `apps/api/plane/space/views/changelog/`, `apps/api/plane/tests/unit/utils/releases/` and `apps/api/plane/tests/contract/space/`
- [X] T002 [P] Add `RELEASE_IMAGE_SIZE_LIMIT` (default 10 MB, read from the environment) to `apps/api/plane/settings/common.py` and document it in `apps/api/.env.example`, `deployments/cli/community/variables.env` and `deployments/aio/community/variables.env`
- [X] T003 [P] Add a `test` script (`vitest run`) and the `vitest` `catalog:` dev dependency to `packages/utils/package.json`, as in `packages/services/package.json`
- [X] T004 [P] Register the `release` and `changelog` namespaces in `packages/i18n/src/constants/namespaces.ts` and create `release.json` and `changelog.json` in every folder of `packages/i18n/src/locales/`
- [X] T005 [P] Define the request and response types of contracts/app-api.md in `packages/types/src/release/index.ts` and those of the settings, public and widget contracts in `packages/types/src/changelog.ts`, and export both from `packages/types/src/index.ts`
- [X] T006 [P] Add release statuses, activity verbs, error codes, image failure reasons and the emoji set to `packages/constants/src/release.ts` and export it from `packages/constants/src/index.ts`. The values must match data-model.md `Release.status`, `ReleaseActivity.verb`, `ChangelogImage.failure_reason` and `ChangelogReaction.emoji`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, rollout switch, access, targeting and HTML clean-up, shared by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Data

- [X] T007 [P] Create the working-copy models `IssueReleaseNote`, `Release`, `ReleaseEditor`, `ReleaseApprovalExclusion`, `ReleaseSection`, `ReleaseItem`, `ReleaseActivity`, `ReleasePendingChange` and `ReleasePreviewPass` in `apps/api/plane/db/models/release.py`, with the indexes and conditional unique rules of data-model.md. `Release.save()` fills the parsed version parts (FR-001, FR-002). Follow the data-model.md definition of each of these fields: `IssueReleaseNote.issue`, `IssueReleaseNote.workspace`, `IssueReleaseNote.project`, `IssueReleaseNote.note_html`, `IssueReleaseNote.revision`; `Release.workspace`, `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.audience_ids`, `Release.notes_held_at`, `Release.submitted_by`, `Release.submitted_at`, `Release.approved_by`, `Release.approved_at`, `Release.publish_at`, `Release.schedule_timezone`, `Release.schedule_local`, `Release.schedule_lapsed_at`, `Release.published_at`, `Release.published_by`, `Release.announce_email`, `Release.announce_webhook`, `Release.archived_at`; `ReleaseEditor.release`, `ReleaseEditor.member`; `ReleaseApprovalExclusion.release`, `ReleaseApprovalExclusion.user`, `ReleaseApprovalExclusion.reason`; `ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.intro_html`, `ReleaseSection.sort_order`, `ReleaseSection.audience_ids`, `ReleaseSection.is_fallback`; `ReleaseItem.release`, `ReleaseItem.section`, `ReleaseItem.issue`, `ReleaseItem.identifier`, `ReleaseItem.sort_order`, `ReleaseItem.audience_ids`, `ReleaseItem.added_by`, `ReleaseItem.held_note_html`, `ReleaseItem.held_from_draft`, `ReleaseItem.source_revision`, `ReleaseItem.dismissed_revision`; `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.identifiers`, `ReleaseActivity.data`, `ReleaseActivity.created_at`; `ReleasePendingChange.release`, `ReleasePendingChange.kind`, `ReleasePendingChange.payload`, `ReleasePendingChange.requested_by`, `ReleasePendingChange.status`, `ReleasePendingChange.resolved_by`, `ReleasePendingChange.resolved_at`; `ReleasePreviewPass.release`, `ReleasePreviewPass.token_hash`, `ReleasePreviewPass.expires_at`, `ReleasePreviewPass.revoked_at`
- [X] T008 [P] Create the published-version and changelog models `ReleasePublication`, `PublicationSection`, `PublicationEntry`, `ReleaseSlug`, `ChangelogSettings`, `ChangelogSettingsActivity`, `ChangelogAudience`, `ChangelogImage`, `ChangelogSubscriber`, `ChangelogEmailDelivery`, `ChangelogReader`, `ChangelogReaction` and `ChangelogMetricDaily` in `apps/api/plane/db/models/changelog.py`, using string foreign keys to avoid an import cycle. Follow the data-model.md definition of each of these fields: `ReleasePublication.release`, `ReleasePublication.name`, `ReleasePublication.version`, `ReleasePublication.published_at`, `ReleasePublication.revision`, `ReleasePublication.audience_ids`; `PublicationSection.publication`, `PublicationSection.name`, `PublicationSection.intro_html`, `PublicationSection.sort_order`, `PublicationSection.audience_ids`, `PublicationSection.image_ids`; `PublicationEntry.publication`, `PublicationEntry.section`, `PublicationEntry.release_item`, `PublicationEntry.html`, `PublicationEntry.label`, `PublicationEntry.sort_order`, `PublicationEntry.audience_ids`, `PublicationEntry.image_ids`; `ReleaseSlug.workspace`, `ReleaseSlug.release`, `ReleaseSlug.slug`, `ReleaseSlug.is_current`; `ChangelogSettings.workspace`, `ChangelogSettings.is_enabled`, `ChangelogSettings.is_rollout_enabled`, `ChangelogSettings.title`, `ChangelogSettings.accent_color`, `ChangelogSettings.website_url`, `ChangelogSettings.logo`, `ChangelogSettings.require_approval`, `ChangelogSettings.approver_ids`, `ChangelogSettings.section_map`, `ChangelogSettings.fallback_section`, `ChangelogSettings.feedback_project`, `ChangelogSettings.enabled_image_hosts`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret`, `ChangelogSettings.content_revision`; `ChangelogSettingsActivity.workspace`, `ChangelogSettingsActivity.actor`, `ChangelogSettingsActivity.field`, `ChangelogSettingsActivity.data`, `ChangelogSettingsActivity.created_at`; `ChangelogAudience.workspace`, `ChangelogAudience.key`, `ChangelogAudience.name`; `ChangelogImage.workspace`, `ChangelogImage.release`, `ChangelogImage.source`, `ChangelogImage.source_url`, `ChangelogImage.source_asset`, `ChangelogImage.status`, `ChangelogImage.failure_reason`, `ChangelogImage.http_status`, `ChangelogImage.object_key`, `ChangelogImage.content_type`, `ChangelogImage.size`, `ChangelogImage.attempts`; `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribe_nonce`; `ChangelogEmailDelivery.release`, `ChangelogEmailDelivery.subscriber`, `ChangelogEmailDelivery.status`, `ChangelogEmailDelivery.sent_at`; `ChangelogReader.workspace`, `ChangelogReader.external_id`, `ChangelogReader.last_read_at`; `ChangelogReaction.entry`, `ChangelogReaction.reader_key`, `ChangelogReaction.emoji`; `ChangelogMetricDaily.workspace`, `ChangelogMetricDaily.date`, `ChangelogMetricDaily.metric`, `ChangelogMetricDaily.count`
- [X] T009 [P] Change the existing models: data-model.md `Project.open_to_releases`, including its reset in `Project.save()` when a project becomes secret, in `apps/api/plane/db/models/project.py`; the `ISSUE_RELEASE_NOTE` value of data-model.md `FileAsset.EntityTypeContext` in `apps/api/plane/db/models/asset.py`; data-model.md `Webhook.release` in `apps/api/plane/db/models/webhook.py`; the `CHANGELOG` value of data-model.md `SourceType` in `apps/api/plane/db/models/intake.py`
- [X] T010 Export the new models from `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n releases_changelog` in `apps/api`. Commit the generated `apps/api/plane/db/migrations/0126_releases_changelog.py` together with `apps/api/migrations_lockfile.txt` (depends on T007, T008, T009)
- [X] T011 Add factories for release, section, item, note, settings, audience and publication to `apps/api/plane/tests/factories.py` (depends on T010)
- [X] T012 [P] Write model tests in `apps/api/plane/tests/unit/models/test_release_models.py`: version parsing including the `v` prefix and oversized numbers, unique rules with soft-deleted rows, reset of `open_to_releases` (depends on T011)
- [X] T013 [P] Write tests in `apps/api/plane/tests/unit/serializers/test_project_open_to_releases.py` that no existing project serializer or endpoint can change `open_to_releases` (depends on T011)
- [X] T014 Make `open_to_releases` read-only in every project serializer that uses `"__all__"` or an equivalent field list in `apps/api/plane/app/serializers/project.py` and `apps/api/plane/api/serializers/project.py` (FR-008) (depends on T010)

### Access and rollout

- [X] T015 [P] Write tests in `apps/api/plane/tests/unit/utils/releases/test_access.py`: switch off per instance and per Cloud workspace; edit, run and approve rights for each role; demoted editors; restricted project guests; projects open and closed to releases (depends on T011)
- [X] T016 Add `ENABLE_RELEASES` and `RELEASE_IMAGE_PERMITTED_HOSTS` to `apps/api/plane/utils/instance_config_variables/core.py`, following contracts/app-api.md "Instance admin"
- [X] T017 Implement `apps/api/plane/utils/releases/access.py`: `releases_enabled(workspace)` (R20), `get_changelog_settings(workspace)`, which creates the row with defaults, edit, run and approve checks, `project_open_to_releases`, and a queryset of the work items a user can see that also applies the `issue_hidden_from_guest` rule in bulk (depends on T010, T016)
- [X] T018 [P] Add the management command `apps/api/plane/db/management/commands/set_releases_rollout.py` that sets data-model.md `ChangelogSettings.is_rollout_enabled` for a workspace slug, with a test in `apps/api/plane/tests/unit/utils/releases/test_rollout_command.py` (depends on T017)
- [X] T019 [P] Add `record_activity()` to a new module `apps/api/plane/utils/releases/activity.py`. It rejects unknown verbs and any `data` key outside a per-verb allow-list, so titles and notes cannot be stored (data-model.md `ReleaseActivity.data`) (depends on T010)
- [X] T020 Add the shared endpoint base to `apps/api/plane/app/views/release/base.py`: `404` when Releases is off, Guests refused, `{error, code}` errors, `private, no-store`, and loading a release within its workspace (contracts/app-api.md "Common rules") (depends on T017)
- [X] T021 [P] Add the instance admin page with the Releases switch in `apps/admin/app/(all)/(dashboard)/releases/page.tsx` and `form.tsx`, its route in `apps/admin/app/routes.ts` and its menu entry in `apps/admin/hooks/use-sidebar-menu/core.ts` and `types.ts` (FR-069) (depends on T016)

### Targeting and clean-up

- [X] T022 [P] Write tests in `apps/api/plane/tests/unit/utils/releases/test_targeting.py`: visibility at several levels, unknown audience hides content, and `broadens()` compared with a brute-force check over small audience sets (R16)
- [X] T023 [P] Implement clauses, `is_visible(clauses, reader)` and `broadens(old, new)` in `apps/api/plane/utils/releases/targeting.py` (FR-061, R16)
- [X] T024 [P] Write tests in `apps/api/plane/tests/unit/utils/releases/test_rendering_cleanup.py`: scripts, styles, classes, ids, mentions, embeds, `javascript:` and `data:` links, workspace links reduced to text, and every linked image removed
- [X] T025 [P] Implement the strict HTML clean-up in `apps/api/plane/utils/releases/rendering.py` with `nh3` and the allow-list in contracts/public-api.md. Do not reuse `validate_html_content` (R18). Images other than `<img data-image="<uuid>">` are removed
- [X] T026 [P] Write tests in `apps/api/plane/tests/contract/app/test_changelog_audiences_app.py`: admin only, fixed key, and deletion refused with `used_in` for each place an audience can be used, including pending changes (depends on T011)
- [X] T027 Implement `changelog/audiences/` in `apps/api/plane/app/views/changelog/audience.py` with serializers in `apps/api/plane/app/serializers/changelog.py` and routes in `apps/api/plane/app/urls/changelog.py`, included from `apps/api/plane/app/urls/__init__.py`. Enforce data-model.md `ChangelogAudience.key` and `ChangelogAudience.name`, and lock the settings row on deletion (FR-060) (depends on T020)

**Checkpoint**: The migration applies, all foundation tests pass, and nothing is visible to users except the admin switch

---

## Phase 3: User Story 1 - Assemble a release from many projects (Priority: P1) 🎯 MVP

**Goal**: Members create releases, add items by search or paste across projects, and invite editors

**Independent Test**: Quickstart scenario 1. Paste a mixed list, then check the rows, the unresolved list and the invited editor's access

### Tests for User Story 1 ⚠️

> Write these tests first and make sure they fail before the implementation

- [X] T028 [P] [US1] Unit tests for parsing and resolving entries in `apps/api/plane/tests/unit/utils/releases/test_items.py`: identifiers, links to other hosts and workspaces, 500 and 501 entries, duplicates, first matching label wins, removal of deleted work items
- [X] T029 [P] [US1] Contract tests for releases, filters, sorting, editors, transfer and Guest refusal in `apps/api/plane/tests/contract/app/test_releases_app.py`
- [X] T030 [P] [US1] Contract tests for items in `apps/api/plane/tests/contract/app/test_release_items_app.py`: a hidden secret item, an unknown item, an archived item and another workspace's item give the same result through both `entries` and `issue_ids`; `items_will_be_shared`; limited rows; search returns only visible items (FR-009, FR-017, SC-011)
- [X] T031 [P] [US1] Contract tests for the automation API in `apps/api/plane/tests/contract/api/test_releases.py`, including the same FR-009 cases
- [X] T032 [P] [US1] Contract tests for `projects/<project_id>/release-settings/` in `apps/api/plane/tests/contract/app/test_project_release_settings_app.py`
- [X] T033 [P] [US1] Vitest cases for version parsing and paste splitting in `packages/utils/src/release.test.ts`

### Implementation for User Story 1

- [X] T034 [US1] Implement `apps/api/plane/utils/releases/items.py`: parse entries, resolve them all through one lookup, add items with the sharing check, choose sections from data-model.md `ChangelogSettings.section_map` and `ChangelogSettings.fallback_section`, remove items, and drop deleted work items with an activity row (FR-007 to FR-010, FR-022)
- [X] T035 [US1] Implement release, section and item-row serializers in `apps/api/plane/app/serializers/release.py`, with `is_limited` rows as in contracts/app-api.md and validation of data-model.md `Release.name`, `Release.version` and `Release.target_date`
- [X] T036 [US1] Implement `releases/`, `releases/options/` and `releases/<id>/` (list, create, read, edit) in `apps/api/plane/app/views/release/release.py` (FR-003, FR-005). Creating a release adds its owner to data-model.md `ReleaseApprovalExclusion.user` (depends on T035)
- [X] T037 [P] [US1] Implement the editors, transfer and activities endpoints in `apps/api/plane/app/views/release/member.py`. A transfer also adds the new owner to `ReleaseApprovalExclusion` (FR-004, FR-035) (depends on T035)
- [X] T038 [P] [US1] Implement the search, add, move and remove item endpoints in `apps/api/plane/app/views/release/item.py` (FR-006, FR-010) (depends on T034, T035)
- [X] T039 [P] [US1] Implement `projects/<project_id>/release-settings/` in `apps/api/plane/app/views/release/project.py` (FR-008)
- [X] T040 [US1] Add the US1 routes to `apps/api/plane/app/urls/release.py` and include them in `apps/api/plane/app/urls/__init__.py` (depends on T036, T037, T038, T039)
- [X] T041 [P] [US1] Implement the automation API in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/serializers/release.py` and `apps/api/plane/api/urls/release.py`, included from `apps/api/plane/api/urls/__init__.py`, using the same service functions as the app (FR-014, contracts/integrations.md) (depends on T034)
- [X] T042 [P] [US1] Implement version parsing and paste splitting in `packages/utils/src/release.ts` and export them from `packages/utils/src/index.ts`
- [X] T043 [P] [US1] Implement the release API client in `packages/services/src/release/release.service.ts` with an `index.ts`, exported from `packages/services/src/index.ts`
- [X] T044 [US1] Create `apps/web/store/release/release.store.ts`, register it in `apps/web/store/root.store.ts`, and add `apps/web/hooks/store/use-release.ts`. The store reads `releases/options/` once per workspace and treats `404` as "Releases is off" (depends on T043)
- [X] T045 [P] [US1] Add the Releases sidebar entry for Admins and Members to the dynamic navigation items in `packages/constants/src/workspace.ts`, its icon in `apps/web/components/workspace/sidebar/helper.tsx`, and the same key to `UserPreferenceKeys` in `apps/api/plane/db/models/workspace.py` so that it can be pinned and sorted. Hide the entry when the store reports that Releases is off, in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`, `apps/web/app/(all)/[workspaceSlug]/(projects)/extended-sidebar.tsx` and `apps/web/components/navigation/customize-navigation-dialog.tsx` (depends on T044)
- [X] T046 [US1] Build the releases list with filters and sorting, and the create dialog, in `apps/web/components/releases/list/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx`, `layout.tsx` and `header.tsx`, with the route in `apps/web/app/routes/core.ts` (FR-011) (depends on T044)
- [X] T047 [US1] Build the release editor page with item rows, search, paste dialog, unresolved list and the sharing warning in `apps/web/components/releases/editor/` and `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx`, with the route in `apps/web/app/routes/core.ts` (depends on T046, T042)
- [X] T048 [P] [US1] Build the people panel (editors, transfer) and activity feed in `apps/web/components/releases/people/` and `apps/web/components/releases/activity/`, and mount them in the editor page (depends on T047)
- [X] T049 [P] [US1] Build the project setting page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/features/releases/page.tsx` and `header.tsx`, with its entry in `packages/constants/src/settings/project.ts` and `packages/types/src/settings.ts`, icon in `apps/web/components/settings/project/sidebar/item-icon.tsx`, and route in `apps/web/app/routes/core.ts` (depends on T043, T047)
- [X] T050 [US1] Add the US1 strings to `packages/i18n/src/locales/*/release.json` and the sidebar and settings labels to the namespaces those menus use, in all locales with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check` (depends on T048, T049, T045)

**Checkpoint**: Quickstart scenario 1 passes. Teams can assemble releases inside Plane

---

## Phase 4: User Story 2 - Write the release notes (Priority: P1)

**Goal**: Notes live on work items, drafts fill the gaps, and release editors edit and arrange them

**Independent Test**: Quickstart scenario 2. Edit a note from the work item and from the release, then check the text, sections and activity in both places

**Completed later**: Holding notes on submit starts in US3 (scenario 4). Flagging images that cannot be copied arrives with US7 (scenario 5). Until then linked images are left out of the rendered view

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Unit tests in `apps/api/plane/tests/unit/utils/releases/test_notes.py`: 2,000 visible characters, title-only drafts for projects closed to releases, held copies, offered and dismissed revisions, `IssueActivity` without any text
- [X] T052 [P] [US2] Contract tests for note, offered-note and section endpoints in `apps/api/plane/tests/contract/app/test_release_notes_app.py`, including that an editor outside the project can edit the note but still cannot open the work item (FR-020)
- [X] T053 [P] [US2] Security test in `apps/api/plane/tests/contract/space/test_release_note_privacy.py`: the `release_note` text and its image ids appear in no space, issue webhook or `api/v1` issue response (FR-016)
- [X] T054 [P] [US2] Security test in `apps/api/plane/tests/contract/app/test_release_note_assets_app.py`: workspace, duplicate, static and board asset endpoints refuse `ISSUE_RELEASE_NOTE`, the project route accepts it, and the release asset route serves only images used in that release (FR-042)

### Implementation for User Story 2

- [X] T055 [US2] Implement `apps/api/plane/utils/releases/notes.py`: save a note under data-model.md `IssueReleaseNote.note_html` and `IssueReleaseNote.revision`, build automatic drafts, `hold_notes(release)`, offered text from data-model.md `ReleaseItem.source_revision` and `ReleaseItem.dismissed_revision`, and write the `IssueActivity` row (FR-018, FR-020, FR-021, R1, R23)
- [X] T056 [P] [US2] Implement `projects/<project_id>/issues/<issue_id>/release-note/` in `apps/api/plane/app/views/release/issue_note.py`, using the existing rules for who can see and edit a work item (FR-015) (depends on T055)
- [X] T057 [P] [US2] Implement the item `note/` and `offered-note/` endpoints in `apps/api/plane/app/views/release/note.py` and add `note_html`, `is_draft_note` and `offered_note` to the rows in `apps/api/plane/app/serializers/release.py` (depends on T055)
- [X] T058 [P] [US2] Implement the section endpoints in `apps/api/plane/app/views/release/section.py` under data-model.md `ReleaseSection.name`, `ReleaseSection.intro_html` and `ReleaseSection.is_fallback` (FR-022)
- [X] T059 [P] [US2] Support `ISSUE_RELEASE_NOTE` in the project asset routes and refuse it in the workspace and duplicate routes in `apps/api/plane/app/views/asset/v2.py`. Check that `apps/api/plane/api/views/asset.py` refuses it too (R2)
- [X] T060 [US2] Implement note-image uploads for an item and `assets/<asset_id>/` in `apps/api/plane/app/views/release/asset.py`, limited by `RELEASE_IMAGE_SIZE_LIMIT` (depends on T059)
- [X] T061 [US2] Add a working-copy renderer to `apps/api/plane/utils/releases/rendering.py` and expose it as `releases/<id>/rendered/` in `apps/api/plane/app/views/release/rendered.py` (depends on T055)
- [X] T062 [US2] Add the US2 routes to `apps/api/plane/app/urls/release.py` (depends on T056, T057, T058, T060, T061)
- [X] T063 [US2] Add note, section, upload and rendered calls to `packages/services/src/release/release.service.ts` and matching actions to `apps/web/store/release/release.store.ts` (depends on T062)
- [X] T064 [P] [US2] Build the Release note field in `apps/web/components/issues/release-note/` and show it under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`. Hide it when Releases is off (FR-015) (depends on T063)
- [X] T065 [P] [US2] Show `release_note` changes in the work-item activity with `apps/web/components/issues/issue-detail/issue-activity/activity/actions/release-note.tsx`, exported from that folder's `index.ts` and selected in `activity-list.tsx` one folder up
- [X] T066 [US2] Add note editing, the _Draft from work item_ mark, offered text, sections with drag and drop, introductions and the rendered view to `apps/web/components/releases/editor/` (depends on T063)
- [X] T067 [US2] Add the US2 strings to `packages/i18n/src/locales/*/release.json` in all locales with the `translate` skill and run `sync:check` (depends on T064, T065, T066)

**Checkpoint**: Quickstart scenario 2 passes

---

## Phase 5: User Story 3 - Review, schedule and publish (Priority: P1)

**Goal**: Submit, approve, schedule and publish once, on time, into a fixed published version

**Independent Test**: Take a minor release through submit, approve and schedule. The published version exists within a minute after the scheduled time, never before, with one webhook event

**Completed later**: Polling the page and feed (scenarios 6 and 7) needs US5, and the widget needs US6

### Tests for User Story 3 ⚠️

- [X] T068 [P] [US3] Unit tests for every row of the transition table in `apps/api/plane/tests/unit/utils/releases/test_workflow.py`, plus excluded approvers, daylight-saving gaps and overlaps, and schedules that lapse while Releases is off
- [X] T069 [P] [US3] Unit tests in `apps/api/plane/tests/unit/utils/releases/test_publishing.py`: two simultaneous publishes and a publish at the scheduled moment give one publication (real transactions), stable entry ids after edits, slugs with collisions and renames, and work-item changes that do not alter the published version (FR-033, FR-034)
- [X] T070 [P] [US3] Contract tests for the review and publishing endpoints and every `409` code in `apps/api/plane/tests/contract/app/test_release_review_app.py`, including `returns_to_review` for adding an item, moving it out of a targeted section and widening audiences (FR-026, FR-027)
- [X] T071 [P] [US3] Task tests in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`: due releases, lost broker message recovered by the sweep, webhook payload keys against an allow-list, `release: null` when everything is targeted

### Implementation for User Story 3

- [X] T072 [US3] Implement submit, approve, send back, schedule, unschedule, lapse and archive in `apps/api/plane/utils/releases/workflow.py`, always locking the release row. Apply data-model.md `Release.status`, `Release.notes_held_at`, `Release.publish_at`, `Release.schedule_timezone`, `Release.schedule_local`, `Release.schedule_lapsed_at` and `ReleaseApprovalExclusion.reason`, and "Needs approval" from data-model.md (FR-013, FR-019, FR-024, FR-025, FR-030)
- [X] T073 [US3] Add the search for real work-item identifiers in public text to `apps/api/plane/utils/releases/notes.py` and use it in submit, schedule and publish (R18) (depends on T072)
- [X] T074 [US3] Add the public output function to `apps/api/plane/utils/releases/rendering.py`: it takes a reader (`anonymous`, `identified(audiences)` or `preview`), drops empty sections and releases, and returns the release object of contracts/public-api.md. It reads only publication rows. The one exception is the `preview` reader, which gets unpublished releases from the working copy and must be asked for explicitly (FR-023, FR-033, FR-045)
- [X] T075 [US3] Implement `publish_release()` and slug reservation in `apps/api/plane/utils/releases/publishing.py` as in R7 and R17, comparing with the database clock and increasing data-model.md `ChangelogSettings.content_revision`. Write data-model.md `ReleasePublication.published_at`, `PublicationEntry.html`, `PublicationEntry.label`, `ReleaseSlug.slug` and `ReleaseSlug.is_current`. Set `announce_webhook` to `pending` and leave `announce_email` as `none` until US9 (depends on T072, T073, T074)
- [X] T076 [US3] Apply the `returns_to_review` check with `confirm` to item, section and release edits in `apps/api/plane/utils/releases/workflow.py`, and call it from `apps/api/plane/app/views/release/release.py`, `item.py` and `section.py` (FR-026, FR-027) (depends on T072)
- [X] T077 [US3] Apply edits of a published release to the published version in `apps/api/plane/utils/releases/publishing.py`. When approval is required, broadening an audience creates a pending change under data-model.md `ReleasePendingChange.kind`, `ReleasePendingChange.payload` and `ReleasePendingChange.status` (FR-012, FR-029) (depends on T075, T076)
- [X] T078 [US3] Implement the review, schedule, publish, archive and `pending-changes/` endpoints in `apps/api/plane/app/views/release/workflow.py` and their routes in `apps/api/plane/app/urls/release.py` (depends on T077)
- [X] T079 [US3] Implement the due-release task (every 10 seconds), the lapse check and the announcement dispatcher (on commit, plus a sweep every minute) in `apps/api/plane/bgtasks/release_publish_task.py`. Register it in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and in the beat schedule in `apps/api/plane/celery.py` (R7, R8) (depends on T075)
- [X] T080 [US3] Send `release.published` with a ready-made payload through `apps/api/plane/bgtasks/webhook_task.py`, without the actor, and add the `release` option to `apps/api/plane/app/serializers/webhook.py` and `apps/api/plane/app/views/webhook/base.py` (contracts/integrations.md) (depends on T079)
- [X] T081 [P] [US3] Add the release event to the webhook form in `packages/types/src/webhook.ts`, `apps/web/components/web-hooks/form/individual-event-options.tsx` and `apps/web/components/web-hooks/utils.ts`
- [X] T082 [US3] Add the review and publishing calls to `packages/services/src/release/release.service.ts` and `apps/web/store/release/release.store.ts`, with one handler that turns each `409` code into its confirmation (depends on T078)
- [X] T083 [US3] Build the status bar, submit, approve and send-back dialogs in `apps/web/components/releases/review/`, and the schedule dialog with time zone in `apps/web/components/releases/schedule/` (depends on T082)
- [X] T084 [P] [US3] Build the audience picker for the release, sections and items, and the pending-change banner, in `apps/web/components/releases/audience/` (FR-061) (depends on T082)
- [X] T085 [US3] Add the US3 strings to `packages/i18n/src/locales/*/release.json`, and the webhook option to the namespace of that form, in all locales with the `translate` skill, and run `sync:check` (depends on T083, T084, T081)

**Checkpoint**: Releases can be approved, scheduled and published, and webhooks fire once. Nothing is public yet

---

## Phase 6: User Story 4 - Publish a hotfix without waiting (Priority: P1)

**Goal**: Patch releases skip review, and a version change cannot be used to avoid it

**Independent Test**: Quickstart scenario 4

### Tests for User Story 4 ⚠️

- [X] T086 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_release_patch_app.py`: `3.8.1` publishes from `draft` with `review_skipped_patch`; `3.8.0`, `4.0.0` and unparsed versions are refused; a scheduled patch renamed `4.0.0` returns to `draft`; a published one creates a pending change that the requester cannot confirm (FR-028, FR-029)

### Implementation for User Story 4

- [X] T087 [US4] Add the patch exemption and the effect of version changes on scheduled releases to `apps/api/plane/utils/releases/workflow.py`, evaluated from data-model.md `Release.version_patch` and `Release.approved_at` both when scheduling and when publishing. Record `review_skipped_patch`
- [X] T088 [US4] Hold back a version change on a never-approved published patch release as a `version` pending change, and apply it on confirmation, in `apps/api/plane/utils/releases/publishing.py` (data-model.md `ReleasePendingChange.requested_by`, `ReleasePendingChange.resolved_by`) (depends on T087)
- [X] T089 [US4] Offer _Publish now_ on patch drafts, warn when a version change removes the exemption, and show the pending version, in `apps/web/components/releases/review/` (depends on T088)
- [X] T090 [US4] Add the US4 strings to `packages/i18n/src/locales/*/release.json` in all locales with the `translate` skill and run `sync:check` (depends on T089)

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 7: User Story 5 - Read the public changelog (Priority: P1)

**Goal**: A hosted page, release pages and a feed that show only published, untargeted content

**Independent Test**: Quickstart scenarios 3 and 5

**Completed later**: Images arrive with US7 and reaction counts with US10. Until then `reactions` is empty and images are left out

### Tests for User Story 5 ⚠️

- [X] T091 [P] [US5] Security test in `apps/api/plane/tests/contract/space/test_changelog_public_fields.py`: the keys of every public response match an allow-list at every nesting level (FR-023, FR-062)
- [X] T092 [P] [US5] Security test in `apps/api/plane/tests/contract/space/test_changelog_embargo.py`: for each public endpoint and each unpublished status, plus archived and fully targeted releases, the status, headers and body equal those of a release that does not exist (FR-032, SC-003)
- [X] T093 [P] [US5] Contract tests in `apps/api/plane/tests/contract/space/test_changelog_public.py`: order, paging, redirect after a rename, feed ids and dates, `Cache-Control` and `ETag` as in R9, publish on read without a worker, and changes visible at the next read
- [X] T094 [P] [US5] Contract tests for enabling and branding in `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`: Members get `403`, the first enabling creates both keys, turning off keeps them, and the secret is never returned

### Implementation for User Story 5

- [X] T095 [US5] Implement `changelog/settings/` for enablement and branding in `apps/api/plane/app/views/changelog/settings.py` and `apps/api/plane/app/serializers/changelog.py`, under data-model.md `ChangelogSettings.is_enabled`, `ChangelogSettings.title`, `ChangelogSettings.accent_color` and `ChangelogSettings.website_url`. The first enabling creates `ChangelogSettings.widget_key` and the encrypted `ChangelogSettings.identity_secret` as data-model.md defines. Add the route to `apps/api/plane/app/urls/changelog.py` (FR-044, FR-055, FR-056)
- [X] T096 [P] [US5] Add the Redis copy keyed by `content_revision`, filtered per reader after reading, to `apps/api/plane/utils/releases/rendering.py` (R9)
- [X] T097 [P] [US5] Create the public read throttle in `apps/api/plane/throttles/changelog.py` with the R21 limits
- [X] T098 [US5] Implement the changelog, release and feed endpoints in `apps/api/plane/space/views/changelog/public.py`, with one shared `404`, publish on read, cache headers and an explicit throttle (FR-050), and routes in `apps/api/plane/space/urls/changelog.py`, included from `apps/api/plane/space/urls/__init__.py` (depends on T096, T097)
- [X] T099 [US5] Move `InstanceProvider` from `apps/space/app/providers.tsx` into a new layout `apps/space/app/(instance)/layout.tsx` around the existing routes in `apps/space/app/routes.ts`, with the same provider order. Then check public boards and sign-in by hand (R11)
- [X] T100 [P] [US5] Set `API_BASE_URL` for the Space server in `docker-compose.yml`, `deployments/cli/community/docker-compose.yml` (also used by the swarm script) and `apps/space/.env.example`. Check that `[program:space]` in `deployments/aio/community/supervisor.conf` receives it from `variables.env` (R11)
- [X] T101 [US5] Implement server-side requests in `apps/space/app/(changelog)/api.server.ts`: read `API_BASE_URL` at run time through `node:process`, because `vite.config.ts` replaces `process.env`, and forward `X-Forwarded-For` (R11, R21) (depends on T098)
- [X] T102 [US5] Build the layout, list page and release page in `apps/space/app/(changelog)/` with components in `apps/space/components/changelog/`, and declare the routes before `:workspaceSlug/:projectId` and `issues/:anchor` in `apps/space/app/routes.ts`. Support `301` for earlier addresses, one `404` document and loading in the browser when `API_BASE_URL` is missing (contracts/public-api.md) (depends on T101, T099)
- [X] T103 [US5] Add the feed resource route in `apps/space/app/(changelog)/feed.ts`, answering `503` with a clear server log message when `API_BASE_URL` is missing, and register it in `apps/space/app/routes.ts` (depends on T102)
- [X] T104 [P] [US5] Implement the settings client in `packages/services/src/changelog/settings.service.ts`, exported from `packages/services/src/index.ts`, and `apps/web/store/release/changelog-settings.store.ts` (depends on T095)
- [X] T105 [US5] Build the changelog settings page with enablement and branding in `apps/web/components/changelog-settings/` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx` and `header.tsx`, with its admin-only entry in `packages/constants/src/settings/workspace.ts` and `packages/types/src/settings.ts`, icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx`, and route in `apps/web/app/routes/core.ts` (depends on T104)
- [X] T106 [US5] Add the page strings to `packages/i18n/src/locales/*/changelog.json` and the settings strings to `release.json` and the settings menu namespace, in all locales with the `translate` skill, and run `sync:check` (depends on T103, T105)

**Checkpoint**: Quickstart scenarios 3 (page and feed) and 5 (without images) pass. All P1 stories work

---

## Phase 8: User Story 7 - Copy images from anywhere, safely (Priority: P2)

**Goal**: Uploaded and linked images reach readers from Plane only, and image links cannot probe internal networks

**Independent Test**: Quickstart scenario 7

**Also completes**: US2 scenario 5, images in US5 scenario 1, and the changelog logo of US11

### Tests for User Story 7 ⚠️

- [X] T107 [P] [US7] Security test in `apps/api/plane/tests/unit/utils/test_release_image_policy.py`: each never-allowed address is refused directly, after a redirect, through IPv6 forms and when it is on the permitted list; permitted hosts need both the instance and the workspace entry; Cloud ignores both (FR-038, FR-040, SC-010)
- [X] T108 [P] [US7] Unit tests in `apps/api/plane/tests/unit/utils/releases/test_images.py`: content detection, size and time limits, five redirects, one reason for refused and unresolved names, status code kept only for public hosts, stored files refused unless they belong to the release (R4, R5, FR-042)
- [X] T109 [P] [US7] Contract tests in `apps/api/plane/tests/contract/space/test_changelog_images.py`: `404` for unpublished, archived and targeted images without a token, token bound to image and audience, a 60-second redirect, and changelog images unreachable through generic asset endpoints (FR-043)
- [X] T110 [P] [US7] Contract tests for the publish log, retry, replace, logo and permitted-host validation in `apps/api/plane/tests/contract/app/test_release_images_app.py`
- [X] T111 [P] [US7] Extend `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` to show that existing callers, which pass no `address_policy`, behave as before

### Implementation for User Story 7

- [X] T112 [US7] Add the optional `address_policy` parameter, checked for each resolved address on every hop, to `apps/api/plane/utils/ip_address.py` and `apps/api/plane/utils/url_security.py`
- [X] T113 [US7] Implement the policy in `apps/api/plane/utils/release_image_policy.py` (R4). It must not use the existing `allowed_hosts` or `allowed_ips` options (depends on T112)
- [X] T114 [P] [US7] Refuse never-allowed entries when `RELEASE_IMAGE_PERMITTED_HOSTS` is saved in `apps/api/plane/license/api/views/configuration.py`, and add the host list to `apps/admin/app/(all)/(dashboard)/releases/form.tsx` on self-managed instances (depends on T113)
- [X] T115 [US7] Implement `apps/api/plane/utils/releases/images.py`: find images in notes and introductions, fetch, detect the type from content, store under `changelog/<workspace>/<uuid>`, copy release-note and description assets, and issue signed image tokens. Apply data-model.md `ChangelogImage.source`, `ChangelogImage.source_url`, `ChangelogImage.source_asset`, `ChangelogImage.status`, `ChangelogImage.failure_reason`, `ChangelogImage.http_status`, `ChangelogImage.object_key`, `ChangelogImage.content_type` and `ChangelogImage.size` (FR-036, FR-039, R3 to R6) (depends on T113)
- [X] T116 [US7] Implement the copy task in `apps/api/plane/bgtasks/release_image_task.py`, registered in `CELERY_IMPORTS`. Queue it whenever a note or introduction in an unarchived release changes. Increase `content_revision` when an image of a published release becomes ready. Publishing never waits for it (FR-031, FR-037) (depends on T115)
- [X] T117 [US7] Replace known images with `data-image` ids when publishing in `apps/api/plane/utils/releases/publishing.py` and fill in the addresses of `ready` images per reader in `apps/api/plane/utils/releases/rendering.py`, under data-model.md `PublicationEntry.image_ids` and `PublicationSection.image_ids` (depends on T116)
- [X] T118 [US7] Implement `images/<image_id>/` in `apps/api/plane/space/views/changelog/image.py` and its route in `apps/api/plane/space/urls/changelog.py` (R6, R9) (depends on T117)
- [X] T119 [US7] Implement the publish log, retry and replace endpoints, section uploads and `complete/` in `apps/api/plane/app/views/release/image.py`, the logo upload for data-model.md `ChangelogSettings.logo` in `apps/api/plane/app/views/changelog/settings.py`, and their routes in `apps/api/plane/app/urls/release.py` and `changelog.py` (FR-041) (depends on T116)
- [X] T120 [US7] Add `enabled_image_hosts` and `available_image_hosts` to `apps/api/plane/app/serializers/changelog.py` and `apps/api/plane/app/views/changelog/settings.py`, absent and refused on Cloud, under data-model.md `ChangelogSettings.enabled_image_hosts` (FR-040) (depends on T119)
- [X] T121 [P] [US7] Let images up to `RELEASE_IMAGE_SIZE_LIMIT` through the bucket route in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`. Both cap every request at `FILE_SIZE_LIMIT` (5 MB by default), which would block direct uploads to MinIO above that size. Keep the present limit on all other routes. Decision: `Caddyfile.aio.ce` is unchanged, because the AIO proxy has no bucket route; browsers upload directly to the external S3 storage
- [X] T122 [US7] Build the publish log with retry and replace, and the image flag on notes, in `apps/web/components/releases/images/`, and the logo and image-host settings in `apps/web/components/changelog-settings/`, with calls in `packages/services/src/release/release.service.ts` and `packages/services/src/changelog/settings.service.ts` (depends on T120)
- [X] T123 [P] [US7] Show images and the logo in `apps/space/components/changelog/` and use absolute image addresses in the feed built by `apps/api/plane/space/views/changelog/public.py` (depends on T118)
- [X] T124 [US7] Add the US7 strings, including one text per failure reason, to `packages/i18n/src/locales/*/release.json` in all locales with the `translate` skill, and run `sync:check` (depends on T122)

**Checkpoint**: Quickstart scenario 7 passes. This is the minimum for the Cloud beta (plan.md steps 1 to 5)

---

## Phase 9: User Story 6 - Show "What's new" inside the customer's app (Priority: P2)

**Goal**: An embeddable widget with an unread badge and content targeted by a signed identity

**Independent Test**: Quickstart scenario 6

### Tests for User Story 6 ⚠️

- [X] T125 [P] [US6] Unit tests in `apps/api/plane/tests/unit/utils/releases/test_identity.py`: each claim rule in contracts/widget.md, tokens signed with the widget key, `alg: none`, other algorithms, another workspace, and a stored secret that cannot be decrypted (FR-056, FR-059)
- [X] T126 [P] [US6] Contract tests in `apps/api/plane/tests/contract/space/test_changelog_widget.py`: 20 entries in total, targeting at each level, rejected identity falls back to public entries, wrong and replaced keys, unread count across devices
- [X] T127 [P] [US6] Security test in `apps/api/plane/tests/contract/space/test_changelog_widget_headers.py`: no response, including preflight and errors, has a credentials header or a shareable `Cache-Control`, a session cookie changes nothing, and CORS on all other routes is unchanged (FR-048, FR-049)
- [X] T128 [P] [US6] Contract tests for the secret, key rotation and settings activity in `apps/api/plane/tests/contract/app/test_changelog_keys_app.py`

### Implementation for User Story 6

- [X] T129 [P] [US6] Implement reader-token checks in `apps/api/plane/utils/releases/identity.py` with the algorithm fixed in code. An empty decrypted secret rejects every token (R14)
- [X] T130 [P] [US6] Exclude the widget path from `django-cors-headers` with `CORS_URLS_REGEX` in `apps/api/plane/settings/common.py` (R13)
- [X] T131 [US6] Implement `entries/` and `read/` in `apps/api/plane/space/views/changelog/widget.py` with their own `OPTIONS` answer, no authentication classes and publish on read, under data-model.md `ChangelogReader.external_id` and `ChangelogReader.last_read_at`. Add the routes to `apps/api/plane/space/urls/changelog.py` (FR-058, FR-062, FR-063) (depends on T129, T130)
- [X] T132 [P] [US6] Implement `changelog/settings/secret/`, `rotate/` and `activities/` in `apps/api/plane/app/views/changelog/keys.py` with routes in `apps/api/plane/app/urls/changelog.py`. Never write a key value to data-model.md `ChangelogSettingsActivity.data` (FR-057)
- [X] T133 [P] [US6] Create the package `packages/changelog-widget` (`package.json`, `tsconfig.json`, `tsdown.config.ts`, `src/index.ts`) that builds one self-contained browser script and has a `test` script with `vitest` (R12)
- [X] T134 [US6] Implement and test the command queue, API client, identity renewal and local unread count in `packages/changelog-widget/src/client.ts`, `src/queue.ts` and `src/unread.ts` with `*.test.ts` files beside them. Requests use `credentials: "omit"` and no error reaches the host page (depends on T133)
- [X] T135 [US6] Implement and test the badge and panel in a Shadow DOM in `packages/changelog-widget/src/ui/`, with light, dark and automatic themes, keyboard use, and texts taken at build time from the `widget` keys of `packages/i18n/src/locales/*/changelog.json` (depends on T134)
- [X] T136 [US6] Serve the built script at `/changelog/widget.js` from `apps/space/app/(changelog)/widget.ts`, with the route in `apps/space/app/routes.ts` and `@plane/changelog-widget` as a `workspace:*` dependency in `apps/space/package.json` (depends on T135)
- [X] T137 [US6] Build the settings panels for the embed snippet, content-security values, widget key, signing secret with its warning, and audiences in `apps/web/components/changelog-settings/`, with calls in `packages/services/src/changelog/settings.service.ts` (contracts/widget.md) (depends on T132)
- [X] T138 [US6] Add the widget strings to `packages/i18n/src/locales/*/changelog.json` and the settings strings to `release.json` in all locales with the `translate` skill, and run `sync:check` (depends on T135, T137)

**Checkpoint**: Quickstart scenario 6 passes, and scenario 3 also holds for the widget

---

## Phase 10: User Story 8 - Preview before publishing (Priority: P2)

**Goal**: Members see unpublished releases on the changelog and, with a pass, in the widget

**Independent Test**: Quickstart scenario 8

### Tests for User Story 8 ⚠️

- [X] T139 [P] [US8] Contract tests for page previews in `apps/api/plane/tests/contract/app/test_changelog_preview_app.py`: Members and Admins only, the same `404` for everyone else, archived releases left out, targeted parts left out, `private, no-store`
- [X] T140 [P] [US8] Contract tests for passes in `apps/api/plane/tests/contract/space/test_changelog_preview_pass.py`: one release only, expiry, revocation, creator loses access, targeted parts still need an identity (FR-047)
- [X] T141 [P] [US8] Vitest cases for merging previews into the published list in `packages/utils/src/changelog-preview.test.ts`

### Implementation for User Story 8

- [X] T142 [P] [US8] Implement the page previews in `apps/api/plane/app/views/changelog/preview.py` with routes in `apps/api/plane/app/urls/changelog.py`, using the output function with the `preview` reader (FR-046). Preview images use tokens valid for 10 minutes (R6)
- [X] T143 [US8] Implement preview passes in `apps/api/plane/utils/releases/identity.py` and `apps/api/plane/app/views/release/preview_pass.py`, with routes in `apps/api/plane/app/urls/release.py`, under data-model.md `ReleasePreviewPass.token_hash`, `ReleasePreviewPass.expires_at` and `ReleasePreviewPass.revoked_at` (R15)
- [X] T144 [US8] Accept `X-Changelog-Preview` in `apps/api/plane/space/views/changelog/widget.py`, and send `previewPass` and show the ribbon in `packages/changelog-widget/src/client.ts` and `src/ui/` (depends on T143)
- [X] T145 [P] [US8] Implement the merge in `packages/utils/src/changelog-preview.ts` and export it from `packages/utils/src/index.ts`
- [X] T146 [US8] Request previews from the browser after the page loads, and show them with the ribbon, in `apps/space/components/changelog/preview.tsx`, also on the `404` document. The server document stays the same for every reader (R10) (depends on T142, T145)
- [X] T147 [US8] Build the preview links and pass management in `apps/web/components/releases/preview/`, with calls in `packages/services/src/release/release.service.ts` (depends on T143)
- [X] T148 [US8] Add the US8 strings to `packages/i18n/src/locales/*/release.json` and `changelog.json` in all locales with the `translate` skill, and run `sync:check` (depends on T144, T146, T147)

**Checkpoint**: Quickstart scenario 8 passes

---

## Phase 11: User Story 9 - Get updates by email (Priority: P2)

**Goal**: Double opt-in subscriptions and one email per release and subscriber

**Independent Test**: Quickstart scenario 9

### Tests for User Story 9 ⚠️

- [X] T149 [P] [US9] Contract tests in `apps/api/plane/tests/contract/space/test_changelog_subscriptions.py`: the same answer for new and known addresses, `410` after 48 hours, `GET` changes nothing, one-click unsubscribe, limits per address and per workspace (FR-051, FR-053, FR-067)
- [X] T150 [P] [US9] Task tests in `apps/api/plane/tests/unit/bg_tasks/test_changelog_email_task.py`: one email per subscriber after repeated runs, no repeat for a row left in `sending`, none for fully targeted releases or a changelog that is off, and unsent emails cancelled on archive (FR-034, FR-052)
- [X] T151 [P] [US9] Extend `apps/api/plane/tests/unit/middleware/test_logger.py`: changelog tokens are redacted in the message and in the `path` field

### Implementation for User Story 9

- [X] T152 [P] [US9] Redact `token` parameters and unsubscribe tokens on changelog routes in `apps/api/plane/middleware/logger.py` (R22)
- [X] T153 [P] [US9] Add the subscription limits, including the per-recipient and per-workspace ones, to `apps/api/plane/throttles/changelog.py` (R21)
- [X] T154 [US9] Implement the four `subscriptions/` endpoints in `apps/api/plane/space/views/changelog/subscription.py` with routes in `apps/api/plane/space/urls/changelog.py`, under data-model.md `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_expires_at` and `ChangelogSubscriber.unsubscribe_nonce` (depends on T153)
- [X] T155 [US9] Implement the confirmation email, release email and daily removal of old `pending` rows in `apps/api/plane/bgtasks/changelog_email_task.py`, with templates in `apps/api/templates/emails/changelog/` and the unsubscribe headers. Claim rows through data-model.md `ChangelogEmailDelivery.status`. Register the module in `CELERY_IMPORTS` and the clean-up in `apps/api/plane/celery.py` (R8) (depends on T154)
- [X] T156 [US9] Set data-model.md `Release.announce_email` to `pending` on first publication when the changelog is on and untargeted content exists, in `apps/api/plane/utils/releases/publishing.py`. Dispatch it in `apps/api/plane/bgtasks/release_publish_task.py` and cancel it on archive in `apps/api/plane/utils/releases/workflow.py` (depends on T155)
- [X] T157 [US9] Build the subscribe form, hidden without SMTP, and the confirm and unsubscribe page in `apps/space/app/(changelog)/subscription.tsx` and `apps/space/components/changelog/`, with the route in `apps/space/app/routes.ts`. The token is read from the fragment and sent only when the reader presses the button (R22) (depends on T154)
- [X] T158 [P] [US9] Implement `changelog/subscribers/` in `apps/api/plane/app/views/changelog/subscriber.py` with its route in `apps/api/plane/app/urls/changelog.py`, and the list in `apps/web/components/changelog-settings/`, with its call in `packages/services/src/changelog/settings.service.ts` (FR-054)
- [X] T159 [US9] Add the US9 strings to `packages/i18n/src/locales/*/changelog.json` and `release.json` in all locales with the `translate` skill, and run `sync:check`. Emails stay in English (open point O5) (depends on T157, T158)

**Checkpoint**: Quickstart scenario 9 passes

---

## Phase 12: User Story 11 - Configure the changelog (Priority: P2)

**Goal**: The remaining settings: approvers, approval, section map and feedback project

**Independent Test**: Quickstart scenario 11

**Already delivered**: Enablement and branding (US5), logo and image hosts (US7), keys and audiences (US6, with the audience API in Phase 2)

### Tests for User Story 11 ⚠️

- [X] T160 [P] [US11] Extend `apps/api/plane/tests/contract/app/test_changelog_settings_app.py`: approvers must be active Members, section-map order, feedback project must have Intake on, recorded changes with actor and time, Members refused on every settings route, image hosts absent and refused on Cloud (FR-068)

### Implementation for User Story 11

- [X] T161 [US11] Add the remaining fields to `apps/api/plane/app/serializers/changelog.py` and `apps/api/plane/app/views/changelog/settings.py` under data-model.md `ChangelogSettings.require_approval`, `ChangelogSettings.approver_ids`, `ChangelogSettings.section_map`, `ChangelogSettings.fallback_section` and `ChangelogSettings.feedback_project`. Record changes under data-model.md `ChangelogSettingsActivity.field`
- [X] T162 [US11] Build the approval, approvers, section map, feedback project and settings history panels in `apps/web/components/changelog-settings/` (depends on T161)
- [X] T163 [US11] Add the US11 strings to `packages/i18n/src/locales/*/release.json` in all locales with the `translate` skill, and run `sync:check` (depends on T162)

**Checkpoint**: Quickstart scenarios 11 and 12 pass

---

## Phase 13: User Story 10 - React and send feedback (Priority: P3)

**Goal**: One emoji per reader and entry, and feedback that arrives as Intake items

**Independent Test**: Quickstart scenario 10

**Depends on**: US6 for reader identity, and US11 to choose the feedback project in the app

### Tests for User Story 10 ⚠️

- [X] T164 [P] [US10] Contract tests in `apps/api/plane/tests/contract/space/test_changelog_reactions.py`: replacing and removing a reaction, `404` for entries the reader cannot see, emoji outside the set, counts on page and widget (FR-064)
- [X] T165 [P] [US10] Contract tests in `apps/api/plane/tests/contract/space/test_changelog_feedback.py`: verified name and email, escaped text, anonymous readers refused, limits, neutral title for targeted entries, and hidden when no project accepts Intake (FR-065, R19)
- [X] T166 [P] [US10] Security test in `apps/api/plane/tests/contract/space/test_intake_changelog_privacy.py`: a public board shows no requester name or email, neither while the item is in Intake nor after it is accepted, and other public Intake responses keep the fields they have today (FR-066)

### Implementation for User Story 10

- [X] T167 [P] [US10] Replace `"__all__"` with an explicit field list in `IntakeIssueSerializer` in `apps/api/plane/space/serializer/intake.py`, and exclude the `CHANGELOG` source from every action in `apps/api/plane/space/views/intake.py` (R19)
- [X] T168 [P] [US10] Add the reaction and feedback limits to `apps/api/plane/throttles/changelog.py` (R21)
- [X] T169 [US10] Implement reactions for the page and the widget in `apps/api/plane/space/views/changelog/reaction.py` with routes in `apps/api/plane/space/urls/changelog.py`, under data-model.md `ChangelogReaction.reader_key` and `ChangelogReaction.emoji`, and add counts cached for 20 seconds to `apps/api/plane/utils/releases/rendering.py` (R9) (depends on T168)
- [X] T170 [US10] Implement widget feedback in `apps/api/plane/space/views/changelog/feedback.py` with its route in `apps/api/plane/space/urls/changelog.py`, and `can_send_feedback` in `apps/api/plane/space/views/changelog/widget.py`, with the title taken from data-model.md `PublicationEntry.label` (depends on T167, T169)
- [X] T171 [P] [US10] Add reactions with a random browser id to `apps/space/components/changelog/reactions.tsx` (depends on T169)
- [X] T172 [P] [US10] Add reactions and the feedback form to `packages/changelog-widget/src/ui/` and `src/client.ts`, with tests (depends on T170)
- [X] T173 [P] [US10] Show the changelog source, requester and release link on the Intake item for project members in `apps/web/components/inbox/`
- [X] T174 [US10] Add the US10 strings to `packages/i18n/src/locales/*/changelog.json`, and the Intake source to `inbox.json`, in all locales with the `translate` skill, and run `sync:check` (depends on T171, T172, T173)

**Checkpoint**: All user stories work

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Measurement, documentation and final checks across stories

- [X] T175 [P] Write tests in `apps/api/plane/tests/unit/bg_tasks/test_changelog_metrics_task.py`: hourly roll-up without double counting, the metric names in data-model.md `ChangelogMetricDaily.metric`, and no content, reader ids or emails in any key (FR-070)
- [X] T176 Add Redis counters in a new module `apps/api/plane/utils/releases/metrics.py`, the hourly roll-up in `apps/api/plane/bgtasks/changelog_metrics_task.py` (registered in `CELERY_IMPORTS` and `apps/api/plane/celery.py`), and totals in `apps/api/plane/license/bgtasks/telemetry_metrics.py` (R24)
- [X] T177 Count each metric at its source in `apps/api/plane/utils/releases/publishing.py`, the public views in `apps/api/plane/space/views/changelog/` and the image and email tasks in `apps/api/plane/bgtasks/`. A counter failure must never fail the request (depends on T176)
- [X] T178 [P] Extend `apps/api/plane/tests/contract/space/test_changelog_embargo.py` to cover the image, subscription, reaction and feedback endpoints, so that every public route is checked
- [X] T179 [P] Document `API_BASE_URL`, `RELEASE_IMAGE_SIZE_LIMIT`, `NUM_PROXIES` and the effect of changing `SECRET_KEY` for self-managed upgrades in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`
- [X] T180 [P] Run the `react-doctor` skill on the changed React code in `apps/web`, `apps/space` and `apps/admin`, and fix what it finds
- [X] T181 Review the full change against the "Security Tests That Must Exist" table in `specs/001-releases-changelog/plan.md` and add any missing case under `apps/api/plane/tests/`
- [X] T182 Run every command under "Automated checks" in `specs/001-releases-changelog/quickstart.md` and fix failures (depends on T177, T178, T181)
- [X] T183 Run scenarios 1 to 12 and the performance check in `specs/001-releases-changelog/quickstart.md` on the local stack, including public boards and sign-in on Space (depends on T182)

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Needs Setup. Blocks every user story
- **User stories (Phases 3 to 13)**: See the graph below
- **Polish (Phase 14)**: Needs every story that will be delivered

### User story dependencies

```text
Foundational ─► US1 ─► US2 ─► US3 ─┬─► US4
                                   └─► US5 ─┬─► US7
                                            ├─► US6 ─┬─► US8
                                            │        └─► US10
                                            ├─► US9
                                            └─► US11 ──► US10
```

- The P1 stories build on each other: a release needs items, then notes, then publishing, then a public page. Each still has its own test.
- US4 and US5 can run side by side after US3.
- US7, US6, US9 and US11 can run side by side after US5, but they share files (see below).
- US8 needs US6 only for passes in the widget. Its page previews need only US5.
- US10 can be tested before US11 by setting the feedback project directly in the test data.

### Within each story

- Tests first, and they must fail before the implementation
- Services, then views and routes, then API clients and stores, then screens, then strings

### Files shared by several stories

Merge one story at a time when changing these: `apps/api/plane/utils/releases/rendering.py`, `publishing.py` and `workflow.py`; `apps/api/plane/app/urls/release.py` and `changelog.py`; `apps/api/plane/space/urls/changelog.py`; `apps/api/plane/throttles/changelog.py`; `apps/api/plane/settings/common.py`; `apps/api/plane/celery.py`; `apps/space/app/routes.ts`; `apps/web/app/routes/core.ts`; the release client and store; and the locale files.

---

## Parallel Examples

| Story        | Can run together                                                                               |
| ------------ | ---------------------------------------------------------------------------------------------- |
| Foundational | T007, T008, T009; later T022 to T025                                                           |
| US1          | Tests T028 to T033; then T037, T038, T039; the front-end tasks T042 and T043 alongside the API |
| US2          | Tests T051 to T054; then T056, T057, T058, T059                                                |
| US3          | Tests T068 to T071; T081 alongside the API                                                     |
| US4          | One developer; four small tasks after T086                                                     |
| US5          | Tests T091 to T094; API (T095 to T098) alongside Space groundwork (T099, T100)                 |
| US7          | Tests T107 to T111; T114 and T121 alongside T115                                               |
| US6          | Tests T125 to T128; API (T129 to T132) alongside the package (T133 to T135)                    |
| US8          | Tests T139 to T141; T142, T143 and T145                                                        |
| US9          | Tests T149 to T151; T152, T153 and T158                                                        |
| US11         | One developer; three tasks after T160                                                          |
| US10         | Tests T164 to T166; T167 and T168; then T171 and T172                                          |

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 and 2.
2. Complete Phase 3 (US1), then stop and run quickstart scenario 1. This is the smallest part that can be shown: it replaces modules and labels as releases.
3. The smallest part worth giving to customers is all P1 stories (Phases 3 to 7). The Cloud beta on 2027-03-08 also needs safe images (Phase 8).

### Incremental delivery

1. Each phase is one or more pull requests against `preview`, hidden behind the rollout switch.
2. After each phase, run that story's quickstart scenario and the full API test suite.
3. Phases 9 to 13 can ship in any order that the graph allows.

---

## Decisions Made While Generating Tasks

Nobody was available to answer questions. These choices fill gaps between the documents and can be changed without affecting other tasks.

| #   | Decision                                                                                      | Reason                                                                                           |
| --- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 1   | US7 comes before US6, although both are P2                                                    | plan.md delivers images in step 5 and the widget in step 6                                       |
| 2   | US11 is spread out. US5, US6 and US7 take the settings they need, and Phase 12 holds the rest | plan.md marks parts of US11 in steps 4 and 6                                                     |
| 3   | The audience API is in Phase 2                                                                | US3, US5 and US6 all need audiences to test targeting                                            |
| 4   | One migration creates all tables in Phase 2                                                   | plan.md places all models in step 1, and one migration avoids lockfile conflicts between stories |
| 5   | Each story adds its strings in every locale                                                   | CI runs `sync:check --ci`, so waiting until the end would block every pull request               |
| 6   | Release emails stay off until US9                                                             | US3 publishes releases before email exists, and a waiting announcement could go out much later   |
| 7   | Two small modules are added to the service layer: `activity.py` and `metrics.py`              | plan.md names no place for these helpers                                                         |
| 8   | The web app learns whether Releases is on from `releases/options/` returning `404`            | The contracts define no separate flag                                                            |
| 9   | T121 raises the upload limit of the self-managed proxy for storage only                       | The proxy caps requests at 5 MB, while FR-039 allows 10 MB images. plan.md does not mention this |

## Notes

- Stop at each checkpoint and test the story before continuing.
- Commit after each task or small group of tasks.
- The pull request checks run format, lint, type and build steps but not `pytest` or `vitest`. Run both locally before each pull request.
- The open points O1 to O6 in research.md still need confirmation. None blocks a task.
