---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires unit tests for every feature and plan.md names the test files, so each story has test tasks. Write them before the implementation tasks of the same story where practical and see them fail first. `apps/web` and `apps/space` have no test runner (plan.md, Complexity Tracking), so they get no test tasks.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Monorepo, paths from the repository root (plan.md, "Project Structure"):

- **API**: `apps/api/plane/` (models in `db/models/`, rules in `utils/releases/`, views in `app/`, `space/`, `api/`, tasks in `bgtasks/`, tests in `tests/`)
- **Web app**: `apps/web/` · **Public Space app**: `apps/space/` · **Instance admin**: `apps/admin/`
- **Shared packages**: `packages/types`, `packages/constants`, `packages/services`, `packages/i18n`, `packages/changelog-widget` (new)

## Conventions for every task

- Field constraints are defined once, in data-model.md. Tasks cite them as `data-model.md` `Entity.field` and do not repeat them.
- `R-n` refers to a decision in research.md; "Design note n" to the table "Design notes that tasks must preserve" in plan.md. A task that cites one must keep it.
- Views hold no rules: every permission and status decision is a call into `apps/api/plane/utils/releases/` (Design note 1).
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- User-facing strings go in the `release` i18n namespace; locale files are changed with the `translate` skill.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here:

1. **Tests are included** (see above).
2. **All models and the single migration are in Phase 2**, because data-model.md specifies one migration for every table; behaviour for each table is built in the story that needs it.
3. **Default section assignment is built in US1** (T029), because `data-model.md` `ReleaseItem.section` is required as soon as an item is added. US2 adds everything editors do with sections.
4. **The Changelog settings endpoint and page start in US3** (approval rule and approvers) and grow in US4, US5, US6, US7, US9 and US10, instead of all landing in US4/US10 as plan.md's delivery order suggests. Each story adds only the settings it needs.
5. **Locale strings are added per story in all 22 locales**, so `sync:check` passes at every checkpoint.
6. **External image copying stays in US10** as plan.md schedules it. Until then images that are not Plane uploads are omitted at publish and listed in the publish log (T067).
7. **A "Release" toggle is added to the web webhook form** (T168). plan.md lists only the backend flag, but contracts/widget-embed.md requires webhooks to be able to turn Release events on.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared constants, types, configuration and the new package skeleton

- [X] T001 [P] Create release constants (statuses, review routes, `added_via` values, the six reaction emoji, limits from plan.md "Constraints") in `packages/constants/src/release.ts` and export them from `packages/constants/src/index.ts`
- [X] T002 [P] Create shared types for the release object, item rows (both viewer shapes), sections, changelog settings, audiences, public changelog payload and widget payloads, as specified in contracts/app-api.md and contracts/public-api.md, in `packages/types/src/release/` and export them from `packages/types/src/index.ts`
- [X] T003 [P] Scaffold the package `@plane/changelog-widget` in `packages/changelog-widget/` (`package.json` with `catalog:` versions of `tsdown` and `vitest`, `tsconfig.json`, `tsdown.config.ts` producing one script, `vitest.config.ts`, empty `src/index.ts`) so that `pnpm --filter=@plane/changelog-widget test` and `build` run
- [X] T004 [P] Add settings `RELEASE_IMAGE_ALLOWED_HOSTS`, `RELEASE_IMAGE_ALLOWED_IPS` (parsed like `WEBHOOK_ALLOWED_*`, environment only, empty unless `IS_SELF_MANAGED`), `RELEASE_IMAGE_MAX_BYTES`, `RELEASES_ENABLED_WORKSPACES`, the publish sweep interval and the changelog throttle rates to `apps/api/plane/settings/common.py` (R-13, R-17, R-18)
- [X] T005 [P] Add the instance configuration key `ENABLE_RELEASES` (default `"1"`) to `apps/api/plane/utils/instance_config_variables/core.py` (R-17)
- [X] T006 [P] Create the `release` i18n namespace: `packages/i18n/src/locales/en/release.json` with the navigation label, and the same file in every other locale using the `translate` skill; register the namespace in `packages/i18n/src/constants/namespaces.ts`; run `pnpm --filter=@plane/i18n sync:check`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the feature switch, and the parts of the rules package every story calls

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create models `Release`, `ReleaseEditor`, `ReleaseSection`, `ReleaseItem`, `ReleaseSlugHistory` and `ReleaseActivity` in `apps/api/plane/db/models/release.py`, with fields, constraints and indexes exactly as defined in data-model.md for `Release.workspace`, `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.slug`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.intro_html`, `Release.audience_keys`, `Release.pending_audience_change`, `Release.publish_at`, `Release.publish_timezone`, `Release.published_at`, `Release.published_by`, `Release.review_route`, `Release.submitted_by`, `Release.submitted_at`, `Release.owner_at_submission`, `Release.editor_ids_at_submission`, `Release.approved_by`, `Release.approved_at`, `Release.edited_since_approval`, `Release.review_comment`, `Release.current_snapshot`, `Release.publish_log`, `Release.published_event_sent_at`, `Release.archived_at`, `Release.archived_by`; `ReleaseEditor.release`, `ReleaseEditor.member`, `ReleaseEditor.added_by`; `ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.key`, `ReleaseSection.intro_html`, `ReleaseSection.sort_order`, `ReleaseSection.audience_keys`; `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.project`, `ReleaseItem.section`, `ReleaseItem.sort_order`, `ReleaseItem.audience_keys`, `ReleaseItem.added_by`, `ReleaseItem.added_via`; `ReleaseSlugHistory.workspace`, `ReleaseSlugHistory.release`, `ReleaseSlugHistory.slug`; `ReleaseActivity.workspace`, `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb`, `ReleaseActivity.field`, `ReleaseActivity.old_value`, `ReleaseActivity.new_value`, `ReleaseActivity.details`, `ReleaseActivity.epoch` (uniqueness uses the conditional `UniqueConstraint` pattern stated at the top of data-model.md)
- [X] T008 Add models `WorkItemReleaseNote`, `ReleaseSnapshot`, `ReleaseReaction` and `ReleaseEmailDelivery` to `apps/api/plane/db/models/release.py`, as defined in data-model.md for `WorkItemReleaseNote.issue`, `WorkItemReleaseNote.note_html`, `WorkItemReleaseNote.note_stripped`, `WorkItemReleaseNote.updated_by_release`; `ReleaseSnapshot.release`, `ReleaseSnapshot.revision`, `ReleaseSnapshot.name`, `ReleaseSnapshot.version`, `ReleaseSnapshot.slug`, `ReleaseSnapshot.content`, `ReleaseSnapshot.public_content`, `ReleaseSnapshot.asset_ids`, `ReleaseSnapshot.public_asset_ids`, `ReleaseSnapshot.created_by`; `ReleaseReaction.workspace`, `ReleaseReaction.release`, `ReleaseReaction.entry_id`, `ReleaseReaction.reader_key`, `ReleaseReaction.emoji`; `ReleaseEmailDelivery.release`, `ReleaseEmailDelivery.subscriber`, `ReleaseEmailDelivery.claimed_at`, `ReleaseEmailDelivery.sent_at`, `ReleaseEmailDelivery.failed_at`, `ReleaseEmailDelivery.open_token`, `ReleaseEmailDelivery.opened_at` (depends on T007)
- [X] T009 [P] Create models `ChangelogSettings` (with a `for_workspace()` get-or-create that applies the defaults), `ChangelogApprover`, `ChangelogAudience`, `ChangelogSubscriber`, `ChangelogReaderState` and `ChangelogDailyStat` in `apps/api/plane/db/models/changelog.py`, as defined in data-model.md for `ChangelogSettings.is_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.back_link_label`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret`, `ChangelogSettings.require_approval`, `ChangelogSettings.patch_skips_review`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.cache_generation`; `ChangelogApprover.workspace`, `ChangelogApprover.member`; `ChangelogAudience.workspace`, `ChangelogAudience.key`, `ChangelogAudience.name`; `ChangelogSubscriber.workspace`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_sent_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribed_at`, `ChangelogSubscriber.unsubscribe_token_hash`; `ChangelogReaderState.workspace`, `ChangelogReaderState.reader_key`, `ChangelogReaderState.last_seen_at`; `ChangelogDailyStat.workspace`, `ChangelogDailyStat.release`, `ChangelogDailyStat.day`, `ChangelogDailyStat.metric`, `ChangelogDailyStat.count`
- [X] T010 [P] Add `RELEASE_NOTE_IMAGE` to `FileAsset.EntityTypeContext` in `apps/api/plane/db/models/asset.py` and the boolean `release` to `Webhook` in `apps/api/plane/db/models/webhook.py`, as defined in data-model.md "Changes to existing models" (`FileAsset.EntityTypeContext`, `Webhook.release`); do not add the new entity type to any public static-asset list (Design note 14)
- [X] T011 Export the new models from `apps/api/plane/db/models/__init__.py` (depends on T007–T010)
- [X] T012 Generate the migration with `uv run python manage.py makemigrations db -n releases_changelog` (creates `apps/api/plane/db/migrations/0126_releases_changelog.py` and rewrites `apps/api/migrations_lockfile.txt`; commit both, never edit the lockfile by hand) (depends on T011)
- [X] T013 Add factories for every new model to `apps/api/plane/tests/factories.py` (depends on T011)
- [X] T014 [P] Create the package `apps/api/plane/utils/releases/__init__.py` and implement `releases_enabled(workspace)` in `apps/api/plane/utils/releases/feature.py` (R-17), with unit tests in `apps/api/plane/tests/unit/utils/releases/test_feature.py`
- [X] T015 [P] Implement version parsing, sort keys, patch-release detection, slug derivation and reserved words in `apps/api/plane/utils/releases/versioning.py` (R-3; fills `data-model.md` `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.slug`), with unit tests in `apps/api/plane/tests/unit/utils/releases/test_versioning.py`
- [X] T016 [P] Implement `render_safe(html)` with the allow-list of R-6 in `apps/api/plane/utils/releases/rendering.py` (Design note 5), with unit tests in `apps/api/plane/tests/unit/utils/releases/test_rendering.py` covering script, event handlers, disallowed link schemes and disallowed tags
- [X] T017 [P] Implement the `ReleaseActivity` writer in `apps/api/plane/utils/releases/activity.py` (verbs from `data-model.md` `ReleaseActivity.verb`; never writes keys or secrets per `ReleaseActivity.old_value` / `ReleaseActivity.new_value`, R-20)
- [X] T018 Implement workspace and release roles in `apps/api/plane/utils/releases/permissions.py`: active workspace Member/Admin check, `release_role(user, release)` (owner, editor, admin, member; editors effective only while active Members or Admins per data-model.md "ReleaseEditor"), and a `can(user, action, release)` entry point covering the "view", "create" and "edit" rows of the FR-071 table, with unit tests in `apps/api/plane/tests/unit/utils/releases/test_permissions.py` (depends on T014)
- [X] T019 Expose the feature state: add `releases_enabled` to the workspace payload in `apps/api/plane/app/serializers/workspace.py` and `is_releases_enabled` to the instance configuration in `apps/api/plane/license/api/views/instance.py`; add both to `packages/types/src/workspace.ts` and `packages/types/src/instance/` (contracts/app-api.md "Workspace feature exposure") (depends on T014)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Assemble a release from work across projects (Priority: P1) 🎯 MVP

**Goal**: A workspace Member creates a release, becomes its owner, adds work items by picker and by pasting identifiers or links, and invites editors. The Releases list filters and sorts.

**Independent Test**: Create a release, add items from two projects with the picker and by pasting a list, invite an editor, and confirm the release appears in the Releases list with the right items, owner, editor and status `draft` (quickstart.md scenario 1).

### Tests for User Story 1

- [X] T020 [P] [US1] Unit tests for `addable_issues` (project Member, project Guest excluded, public project, private project, archived/draft/intake-pending items excluded; R-4) in `apps/api/plane/tests/unit/utils/releases/test_permissions.py`
- [X] T021 [P] [US1] Unit tests for paste parsing and resolution (mixed separators, blank lines, letter case, duplicates, both link forms, foreign links, already-present items, 500-entry limit, uniform `not_added`) in `apps/api/plane/tests/unit/utils/releases/test_paste.py`
- [X] T022 [P] [US1] Contract tests for release create, list (filters, sort order), detail, edit, activity, feature-off `404`, Guest and non-member `403`, and `ADDRESS_TAKEN` in `apps/api/plane/tests/contract/app/test_release_crud.py`
- [X] T023 [P] [US1] Contract tests for items: picker search limited to addable items, add by id, paste response shape with no reasons, `TOO_MANY_ENTRIES`, one item in two releases, removal, and the exact key set of an item row for each viewer type (R-5) in `apps/api/plane/tests/contract/app/test_release_items.py`
- [X] T024 [P] [US1] Contract tests for editors and ownership transfer (owner and admin only, Guest target refused with `NOT_ELIGIBLE`) in `apps/api/plane/tests/contract/app/test_release_people.py`
- [X] T025 [P] [US1] Contract tests for the token API endpoints and a parity test that runs the same permission cases against the app API and the token API (style of `apps/api/plane/tests/contract/api/test_api_permission_parity.py`) in `apps/api/plane/tests/contract/api/test_release_api.py`

### Implementation for User Story 1

- [X] T026 [US1] Implement `addable_issues(user, workspace)` in `apps/api/plane/utils/releases/permissions.py` (R-4, Design note 3)
- [X] T027 [US1] Implement paste parsing and resolution returning only `{added, not_added}` in `apps/api/plane/utils/releases/paste.py` (R-4; refuses more than 500 distinct entries before any lookup; access check before the "already in release" check) (depends on T026)
- [X] T028 [US1] Implement in `apps/api/plane/utils/releases/workflow.py`, each under a row lock and each writing activity: create release (caller becomes `data-model.md` `Release.owner`, status per `Release.status` default), edit name/version/target date (re-derives `Release.slug`, enforces the unique-address rule of data-model.md "Release → Constraints" against current and historical slugs of non-archived releases, writes `ReleaseSlugHistory.slug` on change), add editor, remove editor, transfer ownership (eligibility per data-model.md "Validation summary") (depends on T015, T017, T018)
- [X] T029 [US1] Implement add items and remove item for draft releases in `apps/api/plane/utils/releases/workflow.py`: every add goes through `addable_issues`, records `data-model.md` `ReleaseItem.added_via` and `ReleaseItem.project`, honours the uniqueness of `ReleaseItem.issue` within a release, and places the item in a section created on demand from `data-model.md` `ChangelogSettings.section_map` (`ReleaseSection.key`, `ReleaseItem.section`) (depends on T027, T028)
- [X] T030 [US1] Implement a helper in `apps/api/plane/utils/releases/workflow.py` that removes a work item from every unpublished release with a release activity entry, and call it from the delete, archive and move paths in `apps/api/plane/app/views/issue/base.py`, `apps/api/plane/app/views/issue/archive.py` and `apps/api/plane/api/views/issue.py` (data-model.md "ReleaseItem"; spec edge case "Work item deleted, archived or moved")
- [X] T031 [US1] Create serializers in `apps/api/plane/app/serializers/release.py`: the release object of contracts/app-api.md (with `permissions`) and two item-row serializers with the explicit field lists of contracts/app-api.md "Item row", selected by viewer type; no general work-item serializer is used (Design note 4)
- [X] T032 [US1] Create release views in `apps/api/plane/app/views/release/base.py` (list with filters and sort, create, detail, edit name/version/target date, activity feed, add/remove editor, transfer ownership) with the feature and Member/Admin guard applied to every endpoint (contracts/app-api.md "Releases", "People") (depends on T028, T031)
- [X] T033 [US1] Create item views in `apps/api/plane/app/views/release/item.py` (list rows, picker search, add by id, paste, remove) per contracts/app-api.md "Items and notes" (depends on T029, T031)
- [X] T034 [US1] Register routes in `apps/api/plane/app/urls/release.py` and include them in `apps/api/plane/app/urls/__init__.py`; export the views from `apps/api/plane/app/views/__init__.py` (depends on T032, T033)
- [X] T035 [P] [US1] Create token API serializers in `apps/api/plane/api/serializers/release.py`, views in `apps/api/plane/api/views/release.py` (list, create, detail, list items, add items by `issue_ids` or `identifiers` with `added_via: "api"`) and routes in `apps/api/plane/api/urls/release.py` included from `apps/api/plane/api/urls/__init__.py`, calling the same functions as the app views (contracts/external-api.md) (depends on T028, T029)
- [X] T036 [P] [US1] Create `apps/web/services/release.service.ts` for the endpoints of T032–T033
- [X] T037 [US1] Create MobX stores `apps/web/store/release/release.store.ts` and `apps/web/store/release/release-item.store.ts` and register them in `apps/web/store/root.store.ts` (depends on T036)
- [X] T038 [US1] Add the routes `/:workspaceSlug/releases` and `/:workspaceSlug/releases/:releaseId` to `apps/web/app/routes/core.ts` and create the pages `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx`
- [X] T039 [P] [US1] Build the Releases list, filters (status, project, owner, target date), version badge and create modal in `apps/web/components/releases/list/` (depends on T037)
- [X] T040 [P] [US1] Build the release editor shell in `apps/web/components/releases/editor/`: item rows, search picker, paste box with the "could not be added" list and limit message (depends on T037)
- [X] T041 [P] [US1] Build the people panel (owner, editors, invite, remove, transfer) in `apps/web/components/releases/people/` (depends on T037)
- [X] T042 [US1] Add the Releases entry to the workspace sidebar in `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`, hidden for Guests and when `releases_enabled` / `is_releases_enabled` is false (T019)
- [X] T043 [US1] Add the strings used by T039–T042 to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Story 1 is functional and testable on its own

---

## Phase 4: User Story 2 - Write and polish the release notes (Priority: P1)

**Goal**: Every work item has a Release note field; the release editor shows the note or a marked draft, lets owner and editors rewrite notes, group them into sections, add an intro and upload images.

**Independent Test**: Fill in a Release note on one work item, leave another empty, add both to a release, and confirm the first shows the written note, the second a marked draft, both sit in the expected sections, and an edit made in the release editor shows on the work item and in its activity (quickstart.md scenario 2).

### Tests for User Story 2

- [X] T044 [P] [US2] Unit tests for `set_release_note` (limits, sanitising, activity row with actor, `updated_by_release`) and for the deterministic draft (title plus first paragraph, same input gives same output) in `apps/api/plane/tests/unit/utils/releases/test_notes.py`
- [X] T045 [P] [US2] Contract tests for the work-item Release note endpoints (view/edit rights, guest visibility unchanged, `NOTE_TOO_LONG`) in `apps/api/plane/tests/contract/app/test_release_note_work_item.py`
- [X] T046 [P] [US2] Contract tests for the release-editor note endpoint: an editor outside the item's project can write the note, no other work-item field changes, the right ends when the item leaves the release or the person stops being owner/editor, a non-editor Member is refused, and a Member without project access sees identifier and note only in `apps/api/plane/tests/contract/app/test_release_note_scope.py`
- [X] T047 [P] [US2] Contract tests for sections (default map `feature`/`improvement`/`bug`/unlabelled, move, reorder, intro, create/rename/delete) and for the `RELEASE_NOTE_IMAGE` upload binding check in `apps/api/plane/tests/contract/app/test_release_sections.py`

### Implementation for User Story 2

- [X] T048 [US2] Implement `set_release_note(issue, html, actor, via_release=None)` and the deterministic draft builder in `apps/api/plane/utils/releases/notes.py`; it is the only writer of `data-model.md` `WorkItemReleaseNote.note_html`, `WorkItemReleaseNote.note_stripped` and `WorkItemReleaseNote.updated_by_release`, runs `render_safe`, and creates the `IssueActivity` row with `field="release_note"` (R-2, Design note 2)
- [X] T049 [US2] Handle the `release_note` activity in `apps/api/plane/bgtasks/issue_activities_task.py` so the change appears in the work item's activity with the acting user (depends on T048)
- [X] T050 [US2] Create the work-item endpoints `GET`/`PUT projects/{project_id}/issues/{issue_id}/release-note/` in `apps/api/plane/app/views/issue/release_note.py` and route them in `apps/api/plane/app/urls/issue.py` (contracts/app-api.md "Work-item Release note") (depends on T048)
- [X] T051 [US2] Create the release-editor note endpoint `PUT releases/{id}/items/{item_id}/note/` in `apps/api/plane/app/views/release/note.py` and route it in `apps/api/plane/app/urls/release.py`; it accepts only `note_html` and calls `set_release_note` with `via_release` after checking the caller is owner, editor or admin of a release that currently contains the item (FR-017) (depends on T048)
- [X] T052 [US2] Add `note_html` and `note_is_draft` to both item-row serializers in `apps/api/plane/app/serializers/release.py` and to the token API rows in `apps/api/plane/api/serializers/release.py` (written note, else the draft from T048)
- [X] T053 [US2] Add section create/update/delete and item move/reorder (`section_id`, `sort_order`) to `apps/api/plane/app/views/release/item.py` and `apps/api/plane/app/urls/release.py`, and `intro_html` to the release edit, with the logic in `apps/api/plane/utils/releases/workflow.py`; `data-model.md` `ReleaseSection.intro_html` and `Release.intro_html` pass `render_safe` on write; `ReleaseSection.name`, `ReleaseSection.key` and `ReleaseSection.sort_order` as defined there
- [X] T054 [US2] Extend the upload binding check in `apps/api/plane/app/views/asset/v2.py` for entity type `RELEASE_NOTE_IMAGE`: the caller must be able to edit that work item's note or that release (contracts/app-api.md "Images for notes")
- [X] T055 [P] [US2] Build the Release note field (rich-text editor, character limit, save) in `apps/web/components/issues/release-note/` with the service calls added to `apps/web/services/release.service.ts`
- [X] T056 [US2] Show the Release note field under the description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx` (depends on T055)
- [X] T057 [P] [US2] Render the `release_note` activity entry in `apps/web/components/issues/issue-detail/issue-activity/`
- [X] T058 [US2] Extend the release editor in `apps/web/components/releases/editor/`: inline note editing per row, the *Draft from work item* marker, sections with drag-and-drop between and within sections, section and release intro, image upload and image paste using the workspace asset flow; update `apps/web/store/release/release-item.store.ts`
- [X] T059 [US2] Add the strings used by T055–T058 to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 both work

---

## Phase 5: User Story 3 - Review, approve and publish on schedule under embargo (Priority: P1)

**Goal**: Submit for review, approve or send back, publish now or on a schedule; publication creates the published snapshot exactly once and never early.

**Independent Test**: With approval required, submit a release, approve it as a different person, schedule it a few minutes ahead, and confirm it is published within one minute after the time and not before (quickstart.md scenario 3). The public-surface half of the embargo check is completed with US4.

### Tests for User Story 3

- [X] T060 [P] [US3] Unit tests for every row of the state-transition table in data-model.md, for who may not approve (current owner, owner at submission, submitter, current editors, editors at submission; R-16), and for post-approval edits (wording keeps approval and sets the marker; add/remove item returns to `in_review` and unschedules) in `apps/api/plane/tests/unit/utils/releases/test_workflow.py`
- [X] T061 [P] [US3] Unit tests for local time plus zone conversion (past time, invalid zone, daylight-saving gap, ambiguous time) in `apps/api/plane/tests/unit/utils/releases/test_scheduling.py`
- [X] T062 [P] [US3] Unit tests for snapshot building (content shape, public subset, second sanitising pass, asset binding, non-Plane images omitted and logged) in `apps/api/plane/tests/unit/utils/releases/test_snapshot.py`
- [X] T063 [P] [US3] Unit tests for `publish_release` and `publish_due_releases` (concurrent and repeated triggers publish once with one activity entry, never before `publish_at`, catch-up after downtime, re-check at fire time returns to `draft`) in `apps/api/plane/tests/unit/bg_tasks/test_release_publish_task.py`
- [X] T064 [P] [US3] Contract tests for submit, approve, send-back, withdraw, publish, schedule, unschedule and their refusal codes (`SELF_APPROVAL`, `APPROVAL_REQUIRED`, `INVALID_STATE`, `SCHEDULE_IN_PAST`, `INVALID_TIMEZONE`, `NONEXISTENT_LOCAL_TIME`), and that an admin acting as editor is still bound by approval, in `apps/api/plane/tests/contract/app/test_release_review.py`
- [X] T065 [P] [US3] Contract tests that Changelog settings and approver endpoints return `403` to Members and that a listed Member can approve in `apps/api/plane/tests/contract/app/test_changelog_settings.py`

### Implementation for User Story 3

- [X] T066 [US3] Add approver rules to `apps/api/plane/utils/releases/permissions.py`: approvers are workspace admins plus `data-model.md` `ChangelogApprover.member` rows evaluated against current active membership; approval eligibility also checks the stored `Release.submitted_by`, `Release.owner_at_submission` and `Release.editor_ids_at_submission` (R-16, Design note 16); cover the "submit", "approve", "publish" rows of FR-071
- [X] T067 [US3] Implement snapshot building in `apps/api/plane/utils/releases/snapshot.py`: writes an immutable row per `data-model.md` `ReleaseSnapshot.revision`, `ReleaseSnapshot.content`, `ReleaseSnapshot.public_content`, `ReleaseSnapshot.asset_ids`, `ReleaseSnapshot.public_asset_ids`, `ReleaseSnapshot.created_by` (plus `ReleaseSnapshot.name`, `ReleaseSnapshot.version`, `ReleaseSnapshot.slug`); every fragment passes `render_safe` again; an image reference is kept only if it is a `RELEASE_NOTE_IMAGE` asset uploaded for that item's note or that release, and any other image is removed and recorded in `Release.publish_log` with address and reason only (R-14, Design notes 5 and 13)
- [X] T068 [P] [US3] Implement local date-time plus IANA zone to instant in `apps/api/plane/utils/releases/scheduling.py` (R-7; produces `data-model.md` `Release.publish_at` and `Release.publish_timezone`)
- [X] T069 [US3] Implement review transitions in `apps/api/plane/utils/releases/workflow.py` — submit, approve, send back (comment required), withdraw approval — exactly as the state-transition table in data-model.md, setting `Release.submitted_by`, `Release.submitted_at`, `Release.owner_at_submission`, `Release.editor_ids_at_submission`, `Release.approved_by`, `Release.approved_at`, `Release.review_comment` (depends on T066)
- [X] T070 [US3] Implement publish, schedule and unschedule decisions in `apps/api/plane/utils/releases/workflow.py`: eligibility by `data-model.md` `ChangelogSettings.require_approval` and release status, `Release.review_route` recorded (`approved` or `not_required` in this story), `Release.published_by`, unschedule target by route (FR-032) (depends on T068, T069)
- [X] T071 [US3] Implement post-approval edit rules in `apps/api/plane/utils/releases/workflow.py`: wording, intro, order, name and version edits on `approved`/`scheduled` keep the status and set `data-model.md` `Release.edited_since_approval`; adding or removing an item when `Release.review_route` is `approved` returns the release to `in_review`, unschedules it and notifies approvers; note edits made through `set_release_note` on such a release are recorded in release activity; items are fixed once published (`ITEMS_FIXED`) (FR-010, FR-028, FR-029)
- [X] T072 [US3] Implement `publish_release(release_id)` and `publish_due_releases` in `apps/api/plane/bgtasks/release_publish_task.py`: one transaction that locks the row, re-checks eligibility (R-7, otherwise back to `draft` and owner notified), builds the snapshot, sets `data-model.md` `Release.status`, `Release.published_at` (first publication only), `Release.current_snapshot`, and writes the `published` activity with `reviewed`; a second trigger does nothing (R-8, Design note 7); scheduling also enqueues the task with `eta` (depends on T067, T070)
- [X] T073 [US3] Add the one-minute beat entry for `publish_due_releases` to `apps/api/plane/celery.py` (depends on T072)
- [X] T074 [P] [US3] Implement approver and owner notifications (submitted, sent back, returned to review, unscheduled at fire time) in `apps/api/plane/bgtasks/release_notification_task.py` with the template `apps/api/templates/emails/changelog/release_review.html`
- [X] T075 [US3] Create review and publishing views in `apps/api/plane/app/views/release/review.py` (submit, approve, send-back, withdraw-approval, publish, schedule, unschedule, and `publish-check` returning the images that will be omitted) and route them in `apps/api/plane/app/urls/release.py`; add `review`, `publish_at`, `publish_timezone`, `published_at` and the `can_submit`/`can_approve`/`can_publish` flags to the serializer in `apps/api/plane/app/serializers/release.py`, with `publish_log` returned only to owner, editors and admin (contracts/app-api.md "Review and publishing") (depends on T069–T072)
- [X] T076 [US3] Create admin-only Changelog settings views in `apps/api/plane/app/views/workspace/changelog.py` — `GET`/`PATCH changelog/settings/` (this story: `require_approval`) and `GET`/`POST`/`DELETE changelog/approvers/` (target must be an active Member) — route them in `apps/api/plane/app/urls/workspace.py`, and record each change with actor in `ReleaseActivity` with no release (FR-075, R-20)
- [X] T077 [P] [US3] Create `apps/web/services/changelog.service.ts` and `apps/web/store/release/changelog-settings.store.ts` (registered in `apps/web/store/root.store.ts`); extend `apps/web/services/release.service.ts` and `apps/web/store/release/release.store.ts` with the review and publishing calls
- [X] T078 [US3] Add the route `/:workspaceSlug/settings/changelog` to `apps/web/app/routes/core.ts`, create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/page.tsx` (admins only, hidden when the feature is off) and the Approval section (require approval, approvers) in `apps/web/components/settings/changelog/approval.tsx` (depends on T077)
- [X] T079 [P] [US3] Build the review bar (submit, approve, send back with comment, withdraw, "edited since approval" marker, send-back comment), the schedule modal (date, time, zone, stored moment shown back) and the publish check dialog in `apps/web/components/releases/review/` (depends on T077)
- [X] T080 [P] [US3] Build the release activity panel in `apps/web/components/releases/activity/` (depends on T077)
- [X] T081 [US3] Add the strings used by T078–T080 to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Releases can be reviewed, scheduled and published; snapshots exist

---

## Phase 6: User Story 4 - Readers follow the public changelog page and feed (Priority: P1)

**Goal**: Admins turn the changelog on and brand it; anyone can read the changelog page, a release page and the feed; published releases can be corrected and archived.

**Independent Test**: Enable the changelog, publish one release, and confirm an unauthenticated visitor sees it on the changelog page, on its own release page and in the feed, with branding applied and images loading from Plane (quickstart.md scenario 4, and scenario 3 step 4 for the embargo).

### Tests for User Story 4

- [X] T082 [P] [US4] Unit tests for the generation counter and public payload cache (key shape, bump orphans old payloads, 60 s expiry, recovery from `ChangelogSettings.cache_generation`) in `apps/api/plane/tests/unit/utils/releases/test_cache.py`
- [X] T083 [P] [US4] Contract tests for the public list, release and feed endpoints: byte-identical `404` for feature off, unknown workspace, changelog off, unknown, unpublished, archived and no-public-content releases; draft/in-review/approved/scheduled releases absent everywhere; feed capped at 50 and published only; `301` from an old address; `Cache-Control: public, max-age=30`; a session cookie or token changes nothing; payload has no status, audience, schedule, owner or work-item identifier fields, in `apps/api/plane/tests/contract/app/test_changelog_public.py`
- [X] T084 [P] [US4] Contract tests for the image endpoint (public asset of a published snapshot gives `302` to a 60-second URL with `no-store`; assets of unpublished or archived releases, other workspaces' assets and non-release assets give the standard `404`) and for edit-after-publish and archive in `apps/api/plane/tests/contract/app/test_changelog_assets.py`
- [X] T085 [P] [US4] Vitest tests for the Space-side changelog service (no credentials sent on public calls, `404` and `301` handling) in `packages/services/src/release/changelog.service.test.ts`

### Implementation for User Story 4

- [X] T086 [US4] Implement the generation counter and public payload cache in `apps/api/plane/utils/releases/cache.py` (R-9; mirrors to `data-model.md` `ChangelogSettings.cache_generation`; `plane.utils.cache.cache_response` is not used, Design note 8)
- [X] T087 [US4] Implement the public subset reader in `apps/api/plane/utils/releases/snapshot.py`: published releases of a workspace with non-null `data-model.md` `ReleaseSnapshot.public_content`, newest first, and lookup by current slug or `ReleaseSlugHistory.slug` (archived releases ignored) (Design note 6)
- [X] T088 [US4] Implement Atom 1.0 feed rendering from public snapshot content in `apps/api/plane/utils/releases/rendering.py` (R-6; 50 most recent)
- [X] T089 [US4] Implement in `apps/api/plane/utils/releases/workflow.py`: edit of a published release (new snapshot revision, slug history row, no email, cache bump), archive by owner or admin (`data-model.md` `Release.archived_at`, `Release.archived_by`, cache bump), and bump the cache generation after commit in `apps/api/plane/bgtasks/release_publish_task.py` (FR-012, FR-014, FR-036, FR-040)
- [X] T090 [P] [US4] Create per-client-address throttle classes for public changelog endpoints in `apps/api/plane/throttles/changelog.py` (R-18)
- [X] T091 [US4] Create the public serializer in `apps/api/plane/space/serializer/changelog.py` with exactly the fields of contracts/public-api.md "Changelog payload" (reaction counts included, empty until US7)
- [X] T092 [US4] Create public views in `apps/api/plane/space/views/changelog.py` — list, release (with `301` for old addresses), `feed.xml`, and `assets/{asset_id}/` (public-snapshot condition only in this story; presigned URL of 60 seconds with pinned image type, `no-store`) — with no authentication classes, one shared not-found path (R-7), the cache from T086 and the throttle from T090; route them in `apps/api/plane/space/urls/changelog.py` included from `apps/api/plane/space/urls/__init__.py` (depends on T086–T091)
- [X] T093 [US4] Extend `PATCH changelog/settings/` in `apps/api/plane/app/views/workspace/changelog.py` with `is_enabled`, `title`, `logo_asset`, `accent_color`, `back_link_url`, `back_link_label`, validated per `data-model.md` `ChangelogSettings.is_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.back_link_label`; first enable creates `ChangelogSettings.widget_key` and `ChangelogSettings.identity_secret` (stored encrypted, never returned by this endpoint, Design note 17); return `public_url` and `feed_url`; every change bumps the cache generation and is recorded (FR-042, FR-075)
- [X] T094 [US4] Add the archive endpoint to `apps/api/plane/app/views/release/base.py` and `apps/api/plane/app/urls/release.py`, and `public_url` and `can_archive` to `apps/api/plane/app/serializers/release.py`
- [X] T095 [P] [US4] Create the Space-side changelog service in `packages/services/src/release/` (exported from `packages/services/src/index.ts`): public list, release, feed relay, with public calls made without credentials
- [X] T096 [US4] Create `apps/space/store/changelog.store.ts` and register it in the Space root store (depends on T095)
- [X] T097 [US4] Add the changelog routes to `apps/space/app/routes.ts`, declared before `:workspaceSlug/:projectId`, and create `apps/space/app/[workspaceSlug]/changelog/layout.tsx`, `page.tsx`, `[versionSlug]/page.tsx` and `feed[.]xml.ts`; loaders fetch only the public endpoints and forward no cookies; an API `404` renders the not-found page with status `404`; the feed route relays status and cache headers (R-10, R-22, Design note 9) (depends on T095)
- [X] T098 [P] [US4] Build the Space components header (title, logo, accent color, back link), release card, sections and entries in `apps/space/components/changelog/`; `*_html` fragments from the snapshot are inserted as HTML and every other value as text (contracts/public-api.md rule 4)
- [X] T099 [P] [US4] Build the General and Branding sections (on/off, title, logo, accent color, back link, public and feed addresses) in `apps/web/components/settings/changelog/general.tsx` and `apps/web/components/settings/changelog/branding.tsx`, and the archive action and public link in `apps/web/components/releases/`
- [X] T100 [US4] Add the strings used by T097–T099 to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All four P1 stories work end to end — the first releasable increment

---

## Phase 7: User Story 5 - Ship a hotfix note without waiting for approval (Priority: P2)

**Goal**: Workspaces that turn on "Patch releases skip review" can publish or schedule a patch release directly from draft; approvers are told.

**Independent Test**: With the patch exemption on, publish a `3.8.1` release directly from draft as a Member; with it off, the same action is refused until the release is approved (quickstart.md scenario 5).

### Tests for User Story 5

- [X] T101 [P] [US5] Unit tests for the patch exemption (setting on/off, patch number zero, unparseable versions such as `2027.04`, version change on a scheduled exempt release, setting turned off before fire time) in `apps/api/plane/tests/unit/utils/releases/test_workflow_patch.py`
- [X] T102 [P] [US5] Contract tests for publishing and scheduling a patch release from draft, the approver notification and the `reviewed: false` activity in `apps/api/plane/tests/contract/app/test_release_patch.py`

### Implementation for User Story 5

- [X] T103 [US5] Add the patch-exemption path to publish/schedule in `apps/api/plane/utils/releases/workflow.py`: allowed from `draft` only when `data-model.md` `ChangelogSettings.patch_skips_review` is on and the release is a patch release by its parsed version columns; records `Release.review_route` as `patch_exempt`; notifies approvers and writes activity with `reviewed: false` (FR-026, R-16)
- [X] T104 [US5] Implement the version-change rule in `apps/api/plane/utils/releases/workflow.py`: an unpublished release whose route is `patch_exempt` and whose version no longer parses as a patch returns to `draft` and is unscheduled (FR-027); the fire-time re-check in `apps/api/plane/bgtasks/release_publish_task.py` covers the same case (depends on T103)
- [X] T105 [P] [US5] Add the "published without review" notification to `apps/api/plane/bgtasks/release_notification_task.py`
- [X] T106 [US5] Accept `patch_skips_review` in `PATCH changelog/settings/` in `apps/api/plane/app/views/workspace/changelog.py` and return `is_patch` in `apps/api/plane/app/serializers/release.py`
- [X] T107 [US5] Add the "Patch releases skip review" switch to `apps/web/components/settings/changelog/approval.tsx`, show the "not reviewed" state in `apps/web/components/releases/review/`, and add the strings to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill

**Checkpoint**: Hotfix releases can skip review where the workspace allows it

---

## Phase 8: User Story 6 - Show "What's new" inside the customer's own app (Priority: P2)

**Goal**: An embeddable widget shows a badge, an unread count and the latest 20 public entries; the widget key selects the changelog and can be regenerated.

**Independent Test**: Embed the snippet in a test page on another origin, publish a release, and confirm the badge, unread count and latest entries appear; regenerate the widget key and confirm the old snippet stops working (quickstart.md scenario 6).

### Tests for User Story 6

- [X] T108 [P] [US6] Contract tests for `GET widget/entries/`: wrong key, key of another workspace, regenerated key and changelog off all give the same `404`; 20 public entries; `Access-Control-Allow-Origin: *` present and `Access-Control-Allow-Credentials` absent on responses and preflights; a Plane session cookie changes nothing; cache headers, in `apps/api/plane/tests/contract/app/test_changelog_widget.py`
- [X] T109 [P] [US6] Unit tests for the widget CORS middleware (only the widget prefix is handled, other paths untouched) in `apps/api/plane/tests/unit/middleware/test_changelog_widget_cors.py`
- [X] T110 [P] [US6] Vitest tests for the widget's API client (`credentials: "omit"`, key and workspace from the script tag), state (local unread count, last seen) and rendering (only `*_html` inserted as HTML, everything else as text) in `packages/changelog-widget/src/api.test.ts`, `packages/changelog-widget/src/state.test.ts` and `packages/changelog-widget/src/render.test.ts`

### Implementation for User Story 6

- [X] T111 [US6] Create the credential-free CORS middleware for the widget path prefix in `apps/api/plane/middleware/changelog_widget_cors.py` and register it before `CorsMiddleware` in `apps/api/plane/settings/common.py` (R-11, Design note 10)
- [X] T112 [US6] Create `GET widget/entries/` in `apps/api/plane/space/views/changelog_widget.py` and route it in `apps/api/plane/space/urls/changelog.py`: no authentication classes, constant-time comparison with `data-model.md` `ChangelogSettings.widget_key`, 20 most recent public entries built with `apps/api/plane/utils/releases/snapshot.py`, cached with `apps/api/plane/utils/releases/cache.py`, standard not-found otherwise (contracts/public-api.md "Widget")
- [X] T113 [US6] Add `POST changelog/settings/widget-key/regenerate/` and the `widget_key` and `embed_snippet` fields of `GET changelog/settings/` to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/workspace.py`; regeneration bumps the cache generation and is recorded as an event without the value (FR-054, R-20)
- [X] T114 [P] [US6] Implement the widget API client in `packages/changelog-widget/src/api.ts` and local state (entries, unread count, last seen in local storage) in `packages/changelog-widget/src/state.ts`
- [X] T115 [P] [US6] Implement widget rendering in a shadow root (badge, unread count, panel, light/dark from the host page) in `packages/changelog-widget/src/render.ts` and `packages/changelog-widget/src/styles.ts`
- [X] T116 [US6] Implement `window.PlaneChangelog` (`open`, `close`, `mount`; `identify` and `reset` as stubs until US7) and script-tag start-up in `packages/changelog-widget/src/index.ts` (contracts/widget-embed.md "Script interface") (depends on T114, T115)
- [X] T117 [US6] Copy the built script to `apps/space/public/changelog-widget.js` as part of the Space build (`apps/space/package.json` and `turbo.json` dependency on `@plane/changelog-widget`), and ignore the copied file in `apps/space/.gitignore`
- [X] T118 [US6] Build the Widget section (embed snippet with copy, regenerate key with confirmation) in `apps/web/components/settings/changelog/widget.tsx`, and add the strings to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill

**Checkpoint**: The widget shows public entries on third-party pages

---

## Phase 9: User Story 7 - Target notes to audiences; readers react and send feedback (Priority: P2)

**Goal**: Admins define audiences; editors target a release, section or item; identified readers in the audience see targeted entries in the widget and nobody else does; readers react; identified readers send feedback into Intake.

**Independent Test**: Target a section to `enterprise`; load the widget as an anonymous reader, as an identified reader without the audience and as one with it, and confirm only the last sees the section; a token not signed with the identity signing secret is ignored (quickstart.md scenario 7).

### Tests for User Story 7

- [X] T119 [P] [US7] Unit tests for identity token verification (wrong secret, signed with the widget key, `alg: none`, other algorithms, missing `exp`/`iat`/`sub`, expired, lifetime over 24 hours, `iat` in the future, oversized claims, more than 50 audiences, unknown audience keys dropped; every failure yields anonymous) in `apps/api/plane/tests/unit/utils/releases/test_identity.py`
- [X] T120 [P] [US7] Unit tests for the audience filter (visibility needs item, section and release level; deleted audience never makes content public; entirely targeted release has no public content) in `apps/api/plane/tests/unit/utils/releases/test_snapshot_audience.py`
- [X] T121 [P] [US7] Contract tests for `POST widget/session/`, `seen`, `reactions` and `feedback`: targeted entries only for matching verified readers; an anonymous request immediately after an identified one gets public entries only; `Cache-Control: private, no-store`; targeted content absent from page, release page, feed and `GET widget/entries/`; one reaction per reader per entry; reaction to an invisible entry gives `404`; feedback creates the Intake item with requester and release link; anonymous feedback gives `IDENTITY_REQUIRED`; throttles, in `apps/api/plane/tests/contract/app/test_changelog_audience.py`
- [X] T122 [P] [US7] Contract tests for audience management and the identity-secret endpoints (admin only, secret never in `GET changelog/settings/` or activity), and for targeting changes on approved, scheduled and published releases (FR-029) in `apps/api/plane/tests/contract/app/test_changelog_targeting.py`
- [X] T123 [P] [US7] Vitest tests for `identify`/`reset`, the switch from the shareable endpoint to `POST widget/session/`, reactions and feedback in `packages/changelog-widget/src/identity.test.ts`

### Implementation for User Story 7

- [X] T124 [US7] Implement identity token verification and the reader key in `apps/api/plane/utils/releases/identity.py`: `HS256` only with the decrypted `data-model.md` `ChangelogSettings.identity_secret`, required claims and lifetime per R-12, audience keys limited to existing `ChangelogAudience.key` values, any failure returns anonymous; reader key is an HMAC as required by `ReleaseReaction.reader_key` (Design note 11, R-18)
- [X] T125 [US7] Add short-lived image tokens bound to one asset to `apps/api/plane/utils/releases/identity.py` and accept them as the second condition of `assets/{asset_id}/` in `apps/api/plane/space/views/changelog.py` (R-14)
- [X] T126 [US7] Implement the per-reader audience filter over `data-model.md` `ReleaseSnapshot.content` in `apps/api/plane/utils/releases/snapshot.py` (R-15; keys are never removed automatically, Design note 15)
- [X] T127 [US7] Add audience endpoints (`GET`/`POST changelog/audiences/`, `PATCH`/`DELETE` with the `in_use` warning) and `GET changelog/settings/identity-secret/` (`no-store`) and `POST changelog/settings/identity-secret/regenerate/` to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/workspace.py`; keys per `data-model.md` `ChangelogAudience.key` and `ChangelogAudience.name`; regeneration recorded without values (Design note 17)
- [X] T128 [US7] Accept `audience_keys` on release, section and item edits in `apps/api/plane/app/views/release/base.py` and `apps/api/plane/app/views/release/item.py`, with the rules in `apps/api/plane/utils/releases/workflow.py`: keys must exist when set (`data-model.md` `Release.audience_keys`, `ReleaseSection.audience_keys`, `ReleaseItem.audience_keys`); a change on an `approved`/`scheduled` release with route `approved` returns it to `in_review`; on a `published` release that required approval the change is held in `Release.pending_audience_change` and applied with a new snapshot when an eligible approver approves (FR-029, R-15)
- [X] T129 [P] [US7] Add per-reader and per-address throttles for reactions and feedback to `apps/api/plane/throttles/changelog.py` (limits in contracts/public-api.md)
- [X] T130 [US7] Create `POST widget/session/` and `POST widget/seen/` in `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/space/urls/changelog.py`: token in the body, never cached, entries filtered by T126, `unread_count` from `data-model.md` `ChangelogReaderState.last_seen_at` keyed by `ChangelogReaderState.reader_key`, image addresses for targeted entries carry image tokens (Design note 8) (depends on T124–T126)
- [X] T131 [US7] Create `POST widget/reactions/` in `apps/api/plane/space/views/changelog_widget.py`: upsert or delete one row per `data-model.md` `ReleaseReaction.entry_id` and `ReleaseReaction.reader_key` with `ReleaseReaction.emoji` from the fixed set, only for entries visible to that reader; include reaction counts in the public payloads of `apps/api/plane/space/serializer/changelog.py` and bump the cache generation (depends on T130)
- [X] T132 [US7] Create `POST widget/feedback/` in `apps/api/plane/space/views/changelog_widget.py`: identified readers only, entry visible to the reader, creates a work item and `IntakeIssue` with `source="CHANGELOG"` in `data-model.md` `ChangelogSettings.feedback_project` as described in R-18 (title from snapshot text, text escaped, requester name and email, release link); `404` when no usable feedback project (depends on T130)
- [X] T133 [US7] Accept `feedback_project` in `PATCH changelog/settings/` in `apps/api/plane/app/views/workspace/changelog.py`, validated per `data-model.md` `ChangelogSettings.feedback_project`
- [X] T134 [P] [US7] Implement `identify`, `reset`, the personalised session call, server-side unread marking, reactions and the feedback form in `packages/changelog-widget/src/index.ts`, `api.ts`, `state.ts` and `render.ts`
- [X] T135 [P] [US7] Build the Audiences section and the identity signing secret panel (reveal, regenerate, the two-values explanation of contracts/widget-embed.md) and the feedback project picker in `apps/web/components/settings/changelog/audiences.tsx` and `apps/web/components/settings/changelog/widget.tsx`
- [X] T136 [P] [US7] Add audience targeting controls for release, section and item, the deleted-audience warning and the pending-change state to `apps/web/components/releases/editor/`, and reaction counts to `apps/space/components/changelog/`
- [X] T137 [US7] Add the strings used by T134–T136 to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Targeted content reaches only verified readers in the audience

---

## Phase 10: User Story 8 - Preview unpublished releases on the real page (Priority: P2)

**Goal**: Signed-in workspace Members and Admins see unpublished releases in place on the changelog page with a "Preview" ribbon; widget preview needs a deliberate, time-limited action.

**Independent Test**: As a signed-in Member open the changelog page and see a draft with a Preview ribbon; open the same address signed out immediately afterwards and confirm no trace of the draft (quickstart.md scenario 8).

### Tests for User Story 8

- [X] T138 [P] [US8] Contract tests for `GET preview/` and `GET preview/releases/{version_slug}/` (Member and Admin get unpublished releases; Guest, non-member and signed-out get the empty shape or `404`; `private, no-store`; the public endpoints are unchanged after a preview request), for the session condition of the image endpoint, and for the widget preview token (issued to Members only, 15 minutes, re-checked on use, ignored when invalid, a session cookie alone gives no preview in the widget) in `apps/api/plane/tests/contract/app/test_changelog_preview.py`
- [X] T139 [P] [US8] Vitest tests for reading the preview token from the address fragment, moving it to `sessionStorage`, removing it from the address bar and sending it with the session call in `packages/changelog-widget/src/preview.test.ts`

### Implementation for User Story 8

- [X] T140 [US8] Implement the preview renderer in `apps/api/plane/utils/releases/snapshot.py`: builds the same shape as a snapshot from an unpublished release without storing it, with `preview_status`
- [X] T141 [US8] Create `GET preview/` and `GET preview/releases/{version_slug}/` with session authentication in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py`, never cached; add the Member/Admin session condition to `assets/{asset_id}/` (R-10, R-14) (depends on T140)
- [X] T142 [US8] Add preview tokens (Django `signing`, 15 minutes, bound to workspace and user, read-only) to `apps/api/plane/utils/releases/identity.py`, the endpoint `POST changelog/widget-preview/` to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/workspace.py`, and `preview_token` handling in `POST widget/session/` in `apps/api/plane/space/views/changelog_widget.py` with the membership re-check on every use (R-11, Design note 10)
- [X] T143 [P] [US8] Fetch preview in the browser after hydration, with credentials, in `apps/space/store/changelog.store.ts` and `packages/services/src/release/`, merge preview releases in place and show the ribbon from `apps/space/components/changelog/preview-ribbon.tsx`; the loaders of `apps/space/app/[workspaceSlug]/changelog/` stay public-only (Design note 9)
- [X] T144 [P] [US8] Handle the preview token and ribbon in `packages/changelog-widget/src/index.ts`, `state.ts` and `render.ts`
- [X] T145 [US8] Add the "Preview in widget" action (page address input, opens it with the token in the fragment) and a "Preview on changelog" link to `apps/web/components/releases/review/`, and add the strings to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill

**Checkpoint**: Members can preview on the page and in the widget without exposing anything to other readers

---

## Phase 11: User Story 9 - Subscribe to changelog updates by email (Priority: P3)

**Goal**: Readers subscribe on the changelog page, confirm through a link, receive exactly one email per published release, and can unsubscribe in one click.

**Independent Test**: Subscribe, confirm via the link, publish a release and receive one email without audience-targeted content; unsubscribe and receive none for the next release (quickstart.md scenario 9).

### Tests for User Story 9

- [X] T146 [P] [US9] Contract tests for subscribe (identical `202` for new, pending, confirmed and unsubscribed addresses; throttles per address and per source), confirm (single use, 48 hours, one answer for expired/used/unknown), unsubscribe (no sign-in, RFC 8058 form post, unknown token still `200`), the open pixel and the admin-only subscriber endpoints in `apps/api/plane/tests/contract/app/test_changelog_subscription.py`
- [X] T147 [P] [US9] Unit tests for email sending: one delivery per confirmed subscriber at first publication only, two workers cannot both send one delivery, no rows for edits or re-snapshots, none when the release has no public content, public content only, unsubscribe headers present, in `apps/api/plane/tests/unit/bg_tasks/test_release_email_task.py`

### Implementation for User Story 9

- [X] T148 [US9] Insert one `ReleaseEmailDelivery` row per confirmed subscriber inside the publish transaction in `apps/api/plane/bgtasks/release_publish_task.py`, at first publication only and only when the snapshot has public content, relying on the uniqueness of `data-model.md` `ReleaseEmailDelivery.release` with `ReleaseEmailDelivery.subscriber`; queue the sender after commit (R-8, Design note 7)
- [X] T149 [US9] Implement the confirmation email and the release email sender in `apps/api/plane/bgtasks/release_email_task.py`: claims each row through `data-model.md` `ReleaseEmailDelivery.claimed_at` / `ReleaseEmailDelivery.sent_at` before sending, records `ReleaseEmailDelivery.failed_at`, sets `List-Unsubscribe` and `List-Unsubscribe-Post`, uses the existing email configuration (R-19)
- [X] T150 [P] [US9] Implement email rendering from public snapshot content in `apps/api/plane/utils/releases/rendering.py` and create the templates `apps/api/templates/emails/changelog/confirm_subscription.html` and `apps/api/templates/emails/changelog/release_published.html` (auto-escaping on; open pixel addressed by `data-model.md` `ReleaseEmailDelivery.open_token`)
- [X] T151 [P] [US9] Add subscribe throttles per client address and per email address to `apps/api/plane/throttles/changelog.py`
- [X] T152 [US9] Create `POST subscribe/`, `POST subscribe/confirm/`, `POST unsubscribe/` and `GET email/open/{open_token}.gif` in `apps/api/plane/space/views/changelog_subscription.py` and `apps/api/plane/space/urls/changelog.py`, following the transitions of data-model.md "ChangelogSubscriber" and the fields `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.confirm_sent_at`, `ChangelogSubscriber.confirmed_at`, `ChangelogSubscriber.unsubscribed_at`, `ChangelogSubscriber.unsubscribe_token_hash`; opens set `ReleaseEmailDelivery.opened_at`; `can_subscribe` in the public payload is false when email is not configured (contracts/public-api.md "Subscriptions") (depends on T149, T151)
- [X] T153 [US9] Add `GET changelog/subscribers/` and `DELETE changelog/subscribers/{id}/` (admins only) to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/workspace.py`
- [X] T154 [P] [US9] Build the subscribe form in `apps/space/components/changelog/subscribe-form.tsx` and the pages `apps/space/app/[workspaceSlug]/changelog/subscribe/confirm/page.tsx` and `apps/space/app/[workspaceSlug]/changelog/unsubscribe/page.tsx` (each submits its token with `POST`; "ask for a new link" on an expired one), with routes in `apps/space/app/routes.ts` and calls in `packages/services/src/release/`
- [X] T155 [P] [US9] Build the Subscribers section (list, remove) in `apps/web/components/settings/changelog/subscribers.tsx`
- [X] T156 [US9] Add the strings used by T154–T155 to `packages/i18n/src/locales/en/release.json` and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Subscribers receive exactly one email per release

---

## Phase 12: User Story 10 - Configure and roll out the changelog (Priority: P3)

**Goal**: The remaining settings, the instance switch, copying of external images (with instance-allowed internal hosts on self-managed installs), the `release.published` webhook and measurement.

**Independent Test**: As an admin change each setting and observe its effect; as a Member confirm the settings are not available; turn Releases off for the instance and confirm every surface is unavailable; publish notes with allowed and disallowed image addresses (quickstart.md scenario 10).

### Tests for User Story 10

- [X] T157 [P] [US10] Unit tests for the `hard_block` option (loopback, link-local, unspecified, multicast, broadcast, IPv6 forms embedding those IPv4 addresses; applied even to allow-listed hosts and ranges; existing callers unchanged) in `apps/api/plane/tests/unit/utils/test_ip_address_hard_block.py`
- [X] T158 [P] [US10] Unit tests for the image fetcher (every blocked range, redirect to a blocked target, more than 5 redirects, allowed internal host resolving to a hard-blocked address, allow-lists ignored when not self-managed, user-info in the address, non-`http(s)` schemes, oversize body cut during download, 30-second deadline across redirects, wrong content with an image content type, each supported signature, detected type stored, publish log holds address and reason only) in `apps/api/plane/tests/unit/utils/releases/test_images.py`
- [X] T159 [P] [US10] Unit tests for the image task (pre-publish check result, images copied once and reused at publish, failed image omitted while the release publishes) in `apps/api/plane/tests/unit/bg_tasks/test_release_image_task.py`
- [X] T160 [P] [US10] Contract tests that every endpoint of contracts/app-api.md "Changelog settings" returns `403` to Members, that settings changes appear in the settings audit trail without keys or secrets, and that with `ENABLE_RELEASES` off or the workspace not in `RELEASES_ENABLED_WORKSPACES` every app, token and public endpoint is unavailable, in `apps/api/plane/tests/contract/app/test_changelog_rollout.py`
- [X] T161 [P] [US10] Unit tests for the `release` webhook event (sent once per release, public content only, `public_url` null without public content) and the metric task in `apps/api/plane/tests/unit/bg_tasks/test_release_webhook_and_metrics.py`

### Implementation for User Story 10

- [X] T162 [US10] Add the optional `hard_block` predicate to `resolve_and_validate` in `apps/api/plane/utils/ip_address.py` and pass it through the pinned fetch helpers in `apps/api/plane/utils/url_security.py`, applied to every resolved address of every hop and not overridable by an allow-list; callers that pass nothing keep today's behaviour (R-13, Design note 12)
- [X] T163 [US10] Implement the image fetcher in `apps/api/plane/utils/releases/images.py`: `pinned_fetch_following_redirects` with at most 5 redirects, the hard block, `RELEASE_IMAGE_ALLOWED_HOSTS` / `RELEASE_IMAGE_ALLOWED_IPS` honoured only when `IS_SELF_MANAGED`, size and time limits enforced while streaming, signature and header verification for PNG, JPEG, GIF and WebP, storage as a `RELEASE_NOTE_IMAGE` `FileAsset` with the detected type, and failure reasons from R-14 written to `data-model.md` `Release.publish_log` with no response content (FR-065 – FR-069, Design notes 12 and 13) (depends on T162)
- [X] T164 [US10] Implement the pre-publish check and image copying in `apps/api/plane/bgtasks/release_image_task.py` with a Celery time limit; run it from `publish-check` and at scheduling, and copy any remaining images at publish (R-14 "timing") (depends on T163)
- [X] T165 [US10] Use copied images in `apps/api/plane/utils/releases/snapshot.py` (replace the US3 behaviour of omitting every non-Plane image: rewrite to the copy when one exists, omit and log otherwise) and return per-image results and warnings from `publish-check` in `apps/api/plane/app/views/release/review.py` (FR-070) (depends on T164)
- [X] T166 [US10] Accept `section_map` in `PATCH changelog/settings/` (per `data-model.md` `ChangelogSettings.section_map`) and add `GET changelog/settings/activity/` to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/workspace.py` (FR-075)
- [X] T167 [P] [US10] Send the `release` / `published` webhook event from `apps/api/plane/bgtasks/webhook_task.py`, queued after commit by `apps/api/plane/bgtasks/release_publish_task.py` and guarded by `data-model.md` `Release.published_event_sent_at`; payload per contracts/widget-embed.md "Webhook event"; expose `Webhook.release` in `apps/api/plane/app/serializers/webhook.py`
- [X] T168 [P] [US10] Add `release` to `packages/types/src/webhook.ts` and a Release option to `apps/web/components/web-hooks/form/individual-event-options.tsx` and `apps/web/components/web-hooks/utils.ts`
- [X] T169 [P] [US10] Implement the counter task in `apps/api/plane/bgtasks/changelog_metric_task.py` writing `data-model.md` `ChangelogDailyStat.metric` / `ChangelogDailyStat.count` rows, and queue it from the public views in `apps/api/plane/space/views/changelog.py`, `changelog_widget.py` and `changelog_subscription.py` (page view, feed fetch, widget open, email open, reaction, feedback) without inline database writes (R-21)
- [X] T170 [US10] Add `GET changelog/stats/` (adoption, quality from `ReleaseItem.added_via` and snapshot `note_source`, reach from `ChangelogDailyStat`) to `apps/api/plane/app/views/workspace/changelog.py` and `apps/api/plane/app/urls/workspace.py` (FR-076) (depends on T169)
- [X] T171 [P] [US10] Add the Releases on/off switch for `ENABLE_RELEASES` to the instance admin general settings in `apps/admin/app/(all)/(dashboard)/general/form.tsx`
- [X] T172 [P] [US10] Build the Section map editor, the settings audit trail and the stats view in `apps/web/components/settings/changelog/section-map.tsx`, `apps/web/components/settings/changelog/activity.tsx` and `apps/web/components/settings/changelog/stats.tsx`, and show per-image warnings and the publish log in `apps/web/components/releases/review/`
- [X] T173 [US10] Add the strings used by T168, T171 and T172 to `packages/i18n/src/locales/en/release.json` (and the admin app's namespace if it uses one) and every other locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories are functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T174 [P] Add a contract test that walks every release and changelog route on all three API surfaces and asserts each one checks `releases_enabled` and, for app and token routes, Member/Admin membership, in `apps/api/plane/tests/contract/app/test_release_route_guards.py`
- [X] T175 [P] Add a contract test that an owner, editor or approver who is removed from the workspace or becomes a Guest loses every release ability at once while a scheduled release stays scheduled, and that an admin can reassign ownership, in `apps/api/plane/tests/contract/app/test_release_access_loss.py`
- [X] T176 [P] Confirm every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`) and fix any that do not
- [X] T177 Run `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, `pnpm --filter=@plane/changelog-widget test` and the `packages/services` tests; fix what they report
- [X] T178 Run the full API suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` and confirm `uv run python manage.py makemigrations --check` leaves `apps/api/migrations_lockfile.txt` unchanged — *Implementation note: the full API suite was run with `uv run pytest plane/tests` against local Postgres, Valkey and RabbitMQ containers instead of the compose file (2,841 passed); `makemigrations --check` reported no changes and left the lockfile as generated.*
- [ ] T179 Run every scenario of `specs/001-releases-changelog/quickstart.md`, including the performance spot check for SC-007, and fix deviations — *Implementation note: partly done. Every scenario's API behaviour is covered by the contract tests, and an in-process spot check of the public page and widget entries gave p95 of 6 ms and 8 ms from the prepared copy. The browser walkthrough on the Docker stack, the cross-origin widget page, real email delivery and real image fetching were not run, and the SC-007 figures were not measured over a network.*
- [X] T180 Review the four **⚠ confirm** decisions in `specs/001-releases-changelog/research.md` (R-4, R-7, R-13, R-16) and the ten PRD departures in `specs/001-releases-changelog/spec.md` "Assumptions" against the implementation, and list them in the pull request description for the PM and eng lead — *Implementation note: reviewed against the implementation; all four ⚠ confirm decisions and the ten PRD departures are implemented as written. No pull request was opened in this step, so the list is in the implementation completion report.*

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story dependencies below
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

The stories form a pipeline around publishing, so they are less independent than the template assumes:

```text
Foundational ─► US1 ─► US2 ─► US3 ─┬─► US4 ─┬─► US6 ─► US7
                                   │        ├─► US8 (widget preview part needs US6)
                                   │        └─► US9
                                   ├─► US5
                                   └─► US10 (settings and webhook; images need US3 only)
```

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: Needs US1 (items in a release). The work-item Release note field (T048–T050, T055–T057) needs only Foundational.
- **US3 (P1)**: Needs US1 and US2 (items and notes to snapshot).
- **US4 (P1)**: Needs US3 (published snapshots). Completes the public half of US3's embargo test.
- **US5 (P2)**: Needs US3.
- **US6 (P2)**: Needs US4 (public entries, cache, settings on/off).
- **US7 (P2)**: Needs US6 (widget and widget endpoints).
- **US8 (P2)**: Page preview needs US4; widget preview needs US6 and, for the session endpoint, US7 (T130).
- **US9 (P3)**: Needs US3 and US4.
- **US10 (P3)**: Needs US3; the stats and webhook payload also read US4 output.

### Within Each User Story

- Tests first where practical, and failing before the implementation
- Rules in `apps/api/plane/utils/releases/` before serializers, serializers before views, views before routes
- API before the web, Space and widget code that calls it
- Locale strings last, after the UI that uses them

### Parallel Opportunities

- All Phase 1 tasks
- In Phase 2: T009 and T010 alongside T007; T014–T017 together once the models exist
- Test tasks of one story together
- Within a story, backend and frontend tasks marked [P] once the service or store they depend on exists
- After US3: US4, US5 and the image part of US10 by different people; after US4: US6, US9 and page preview of US8

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for addable_issues in apps/api/plane/tests/unit/utils/releases/test_permissions.py"
Task: "Unit tests for paste parsing in apps/api/plane/tests/unit/utils/releases/test_paste.py"
Task: "Contract tests for release CRUD in apps/api/plane/tests/contract/app/test_release_crud.py"
Task: "Contract tests for items in apps/api/plane/tests/contract/app/test_release_items.py"
Task: "Contract tests for people in apps/api/plane/tests/contract/app/test_release_people.py"
Task: "Contract and parity tests for the token API in apps/api/plane/tests/contract/api/test_release_api.py"

# After the app views exist (T034), in parallel:
Task: "Token API in apps/api/plane/api/ (T035)"
Task: "Web service in apps/web/services/release.service.ts (T036)"

# After the stores exist (T037), in parallel:
Task: "Releases list in apps/web/components/releases/list/ (T039)"
Task: "Editor shell in apps/web/components/releases/editor/ (T040)"
Task: "People panel in apps/web/components/releases/people/ (T041)"
```

## Parallel Example: User Story 3

```bash
# Independent rule modules:
Task: "Scheduling conversion in apps/api/plane/utils/releases/scheduling.py (T068)"
Task: "Notifications in apps/api/plane/bgtasks/release_notification_task.py (T074)"

# After the web service and stores (T077):
Task: "Review bar, schedule modal, publish check in apps/web/components/releases/review/ (T079)"
Task: "Activity panel in apps/web/components/releases/activity/ (T080)"
```

## Parallel Example: User Story 6

```bash
Task: "Widget API client and state in packages/changelog-widget/src/api.ts, state.ts (T114)"
Task: "Widget rendering in packages/changelog-widget/src/render.ts, styles.ts (T115)"
# while the API side proceeds:
Task: "CORS middleware (T111)" then "GET widget/entries/ (T112)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 and the US1 tests
5. Demo internally: US1 replaces the "modules and labels as releases" workaround but publishes nothing

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → internal demo (MVP)
3. US2 → notes and drafts
4. US3 + US4 → **first customer-facing increment**: reviewed, scheduled releases on a public page and feed. All four P1 stories are needed before anything is announced publicly.
5. US5, then US6 → US7 → US8 (P2), each validated with its quickstart scenario
6. US9, US10 (P3)
7. Polish

The `releases` flag (T014, `RELEASES_ENABLED_WORKSPACES`) keeps unfinished increments off for every workspace not listed.

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. US1 → US2 → US3 are sequential on the API side; frontend work for each can run alongside its backend
3. After US3: one developer on US4, one on US5, one on the image fetcher of US10 (T157–T165)
4. After US4: US6 → US7 (widget), US9 (email) and US8 page preview by different developers

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Several files are extended by more than one story (`workflow.py`, `snapshot.py`, `views/workspace/changelog.py`, `changelog_widget.py`, `release.json`); tasks touching the same file are never marked [P] against each other within a phase
- Security-bearing tasks cite a design note; do not simplify them: T027 (uniform paste result), T031 (fixed field lists), T051 (note-only write), T067 (asset binding), T092 (one not-found, public only), T111–T112 (no credentials, no authentication classes), T124 (identity verification), T130 (never cached), T141–T142 (preview), T162–T163 (image fetching)
- Commit after each task or logical group; open pull requests against `preview`
- Stop at any checkpoint to validate the story with its quickstart.md scenario
