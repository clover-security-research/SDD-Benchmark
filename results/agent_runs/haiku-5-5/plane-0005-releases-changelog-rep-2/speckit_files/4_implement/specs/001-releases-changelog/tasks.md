# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires unit tests for every feature and plan.md D19 defines the unit and contract suites. Write each story's tests before its implementation tasks where practical.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US11)
- Paths are relative to the repository root. Migrations, models, and settings follow `data-model.md`; endpoints follow `contracts/`.
- Constrained fields are cited as `data-model.md` `Entity.field` in the task that implements them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the empty homes for new code so later tasks have a place to land.

- [X] T001 Create the package scaffold `packages/changelog-widget/` (`package.json` using `workspace:*` and `catalog:` only, `tsconfig.json`, vitest config, `src/index.ts`, COPYRIGHT header from `COPYRIGHT.txt`)
- [X] T002 [P] Create shared release types in `packages/types/src/releases.ts` (status, verb, section, item, audience, settings, publication types) and export them from `packages/types/src/index.ts`
- [X] T003 [P] Create `packages/services/src/releases/index.ts` with empty `ReleaseService` and `ChangelogService` classes and a vitest smoke test in `packages/services/src/releases/`
- [X] T004 [P] Create test directories `apps/api/plane/tests/unit/releases/` and `apps/api/plane/tests/contract/releases/` with `__init__.py` files, following `apps/api/plane/tests/TESTING_GUIDE.md`
- [X] T005 [P] Create the package `apps/api/plane/utils/releases/__init__.py` for pure domain helpers

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data layer, permissions, shared helpers, flag, routing, and the changelog settings core. MUST be complete before any user story starts.

### Data layer

- [X] T006 Add the `Release`, `ReleaseEditor`, `ReleaseSection`, `ReleaseItem`, and `ReleaseActivity` models and the through tables `ReleaseAudience`, `ReleaseSectionAudience`, `ReleaseItemAudience` in `apps/api/plane/db/models/release.py`. Use the partial unique constraints and indexes from `data-model.md` (Release, ReleaseSection, ReleaseItem). Cite `data-model.md` `Release.name` (varchar 255), `Release.version` (at most 40 characters), `Release.version_slug` (unique per workspace among non-deleted rows), `Release.status` (enum), `Release.publish_at`, `Release.publish_wall_time`, and `Release.publish_timezone` (all set or all null), `ReleaseSection.key` (at most 32, unique per release), `ReleaseSection.title` (at most 64), and `ReleaseActivity.verb` (enum)
- [X] T007 Add the `ReleasePublication`, `ReleasePublishLog`, `ReleaseEmailDelivery`, `Reaction`, `ReaderFeedback`, and `IssueReleaseNote` models in `apps/api/plane/db/models/release.py`. Cite `data-model.md` `ReleasePublication.state` (enum), `ReleasePublication.sequence` (unique per release), `ReleasePublishLog.status` (`copied`, `failed`, `refused`), `ReleasePublishLog.reason` (at most 255), `ReleaseEmailDelivery` (unique per publication and subscriber), `Reaction.reader_key` (at most 64), `Reaction.emoji` (at most 16), `Reaction` (unique per release, entry key, and reader key), `IssueReleaseNote.text` (at most 2,000 characters, enforced on the server), and `ReaderFeedback.intake_issue`
- [X] T008 Add the `Audience`, `Subscriber`, and `ChangelogSettings` models in `apps/api/plane/db/models/release.py`. Cite `data-model.md` `Audience.key` (slug at most 64, unique per workspace among non-deleted rows), `Audience.name` (at most 128), `Subscriber.email` (unique per workspace among non-deleted rows), `ChangelogSettings.widget_key` (at most 64, unique), `ChangelogSettings.identity_secret_encrypted`, `ChangelogSettings.section_map`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.feedback_project`, and `ChangelogSettings.approvers`
- [X] T009 Export all new models from `apps/api/plane/db/models/__init__.py`
- [X] T010 Add the `release` boolean (default false) to the `Webhook` model in `apps/api/plane/db/models/webhook.py`, and add the `RELEASE_IMAGE` choice to `EntityTypeContext` on `FileAsset` in `apps/api/plane/db/models/asset.py`
- [X] T011 Generate the single migration with `uv run python manage.py makemigrations db -n releases_changelog` into `apps/api/plane/db/migrations/0126_releases_changelog.py`. Commit the rewritten `apps/api/migrations_lockfile.txt` and never edit it by hand. Verify with `makemigrations --check --dry-run`. Add no column to `Issue` and no backfill (FR-067)

### Flag, permissions, shared helpers

- [X] T012 Add the instance flag `RELEASES_ENABLED` (InstanceConfiguration key, env default on) read through `get_configuration_value` in `apps/api/plane/license/utils/instance_value.py`, and expose it in the instance payload (FR-065)
- [X] T013 Implement permission helpers in `apps/api/plane/app/permissions/release.py`: guests denied (FR-059); `can_edit_release` for owner, editors, and admins (FR-060); `can_approve` for admins and listed approvers, never the owner (FR-021, FR-022); `can_publish` for owner and editors (FR-063); `can_archive` for owner and admins (FR-013); `is_changelog_admin` for settings (FR-064)
- [X] T014 [P] Implement the activity writer in `apps/api/plane/utils/releases/activity.py`: one `ReleaseActivity` row per action with actor, verb, work item, comment, and data (FR-030). Cite `data-model.md` `ReleaseActivity.verb` (enum values only)
- [X] T015 [P] Implement the note helper in `apps/api/plane/utils/releases/notes.py`: sanitise with `nh3` through `apps/api/plane/utils/content_validator.py`, derive plain text, and enforce the limit. Cite `data-model.md` `IssueReleaseNote.html`, `IssueReleaseNote.text` (at most 2,000 characters), and `ReleaseSection.intro_html` (sanitised, at most 2,000 characters of text)
- [X] T016 [P] Implement the cache-header helper in `apps/api/plane/utils/releases/cache.py`: `Cache-Control: public, max-age=60` with `Vary: Cookie, Authorization` for anonymous-only content, and `Cache-Control: private, no-store` whenever a response includes preview or identity-token content (D10, FR-037)

### Settings core and routing

- [X] T017 Create the changelog settings view in `apps/api/plane/app/views/changelog_settings/settings.py`: GET and PATCH `/changelog/settings/`, admin only, singleton get-or-create, enabling the changelog generates the widget key (FR-031). Cite `data-model.md` `ChangelogSettings.widget_key`, `ChangelogSettings.section_map` (default `feature` to New, `improvement` to Improved, `bug` to Fixed), and `ChangelogSettings.require_approval` (default true)
- [X] T018 Create `PUT /changelog/settings/approvers/` in `apps/api/plane/app/views/changelog_settings/approvers.py` (admin only, FR-021). Cite `data-model.md` `ChangelogSettings.approvers`
- [X] T019 Mount the internal routes in `apps/api/plane/app/urls/release.py` under `/api/workspaces/{slug}/` and register them in the app URL aggregator under `apps/api/plane/app/urls/`, with empty `releases/` and `changelog/` prefixes
- [X] T020 Create `apps/api/plane/space/urls/changelog.py` mounted under `/api/public/changelog/`, and an empty `apps/api/plane/space/views/changelog.py`
- [X] T021 Create MobX root stores `apps/web/store/releases/index.ts` and `apps/space/store/changelog/index.ts`, and the shared client wiring in `packages/services/src/releases/`
- [X] T022 Add the "Releases" nav entry in `packages/constants/src/workspace.ts` (hidden for guests and when the flag is off), and the "Changelog" settings entry (admins only) in `packages/constants/src/settings/workspace.ts`
- [X] T023 Add the routes `/:workspaceSlug/changelog`, `/:workspaceSlug/changelog/:versionSlug`, and `/:workspaceSlug/changelog/feed.xml` in `apps/space/app/routes.ts` (served under the `/spaces` base path, D3)
- [X] T024 [P] Create the source strings file `packages/i18n/src/locales/en/releases.json` first, and register the `releases` namespace in `packages/i18n`

**Checkpoint**: The schema, permissions, flag, routing, and settings core exist. User stories can start.

---

## Phase 3: User Story 1 - Assemble a cross-project release quickly (Priority: P1) 🎯 MVP

**Goal**: A member creates a release, becomes its owner, adds work items from any project by picker or paste, and invites editors.

**Independent Test**: A member of two of five projects creates a release and pastes 46 valid identifiers across all five projects plus two unknown ones. 46 items appear, and the two unknown identifiers are listed for correction. A paste of 501 identifiers is refused.

### Tests for User Story 1

- [X] T025 [P] [US1] Unit test for identifier and link resolution in `apps/api/plane/tests/unit/releases/test_resolver.py`: `PROJECT-123` and work-item links resolve across all workspace projects, unknown identifiers return a reason, duplicates are reported (FR-005, FR-006, FR-007, FR-010, D6)
- [X] T026 [P] [US1] Unit test for version parsing, slug, and sort in `apps/api/plane/tests/unit/releases/test_versioning.py`: `v` prefix accepted, `3.8.1` before `3.8.0`, `2027.04` after parsed versions, 40-character limit (FR-002, US11-1)
- [X] T027 [P] [US1] Contract test in `apps/api/plane/tests/contract/releases/test_release_create_items.py`: create returns 201 with the caller as owner (FR-003); 409 on a slug clash (FR-032); guest gets 403; a paste of 501 entries gets 413 and adds nothing; duplicates and unresolved entries are listed (US1-1 to US1-3)

### Implementation for User Story 1

- [X] T028 [P] [US1] Implement `apps/api/plane/utils/releases/versioning.py`: parse `^v?\d+\.\d+\.\d+$` into parts, derive `version_slug`, and build the sort key (parsed versions by version then target date, unparsed after). Cite `data-model.md` `Release.version` (at most 40 characters), `Release.version_slug` (at most 64), `Release.version_major`, `Release.version_minor`, `Release.version_patch`, and `Release.patch_release`
- [X] T029 [P] [US1] Implement `apps/api/plane/utils/releases/resolver.py`: the single resolution rule (D6). Identifiers and links resolve to any workspace work item for members and admins (FR-007). Returns added, duplicate, and unresolved entries with reasons (FR-006, FR-010)
- [X] T030 [US1] Implement serializers in `apps/api/plane/app/serializers/release.py`: `ReleaseSerializer` (`Release.name`, `Release.version`, target date, status, owner, editors) and `ReleaseItemSerializer` (identifier, title, state, assignees, labels)
- [X] T031 [US1] Implement create and detail views in `apps/api/plane/app/views/release/release.py`: POST `/releases/` (creator becomes owner, FR-003); GET and PATCH `/releases/{id}/` (name and version editable in any status, FR-012); 409 on a `Release.version_slug` clash that names the clash (FR-032)
- [X] T032 [US1] Implement item add in `apps/api/plane/app/views/release/items.py`: POST `/releases/{id}/items/` accepting `issue_ids`, `identifiers`, or `links`; 413 above 500 entries with "The limit is 500 identifiers per paste." and nothing added; 409 after publish (FR-009); logs `item_added` with identifiers
- [X] T033 [US1] Implement item removal DELETE `/releases/{id}/items/{release_item_id}/` in `apps/api/plane/app/views/release/items.py`: 409 after publish, logs `item_removed` with the identifier (FR-009, FR-030)
- [X] T034 [US1] Implement picker search GET `/releases/{id}/items/search/` in `apps/api/plane/app/views/release/items.py`: searches only projects the caller is a member of (FR-005). Paste and links remain cross-project (FR-007)
- [X] T035 [US1] Implement editors and ownership in `apps/api/plane/app/views/release/editors.py`: POST and DELETE `/releases/{id}/editors/` (owner only; any member or admin; `ReleaseEditor` unique per release and member, FR-004); owner transfer through PATCH of `owner` on the release (owner only)
- [X] T036 [US1] Add the MobX store `apps/web/store/releases/release.store.ts` and client methods in `packages/services/src/releases/release.service.ts` for create, get, patch, items, and editors
- [X] T037 [P] [US1] Create the create-release modal `apps/web/components/releases/create-release-modal.tsx` with name, version (at most 40 characters, `data-model.md` `Release.version`), and target date
- [X] T038 [US1] Create the release editor page `apps/web/app/(all)/[workspaceSlug]/releases/[releaseId]/page.tsx` and item rows in `apps/web/components/releases/item-row.tsx` (identifier, title, state, assignees, labels)
- [X] T039 [US1] Create the add-item picker `apps/web/components/releases/add-items-picker.tsx` (searches member projects) and the paste dialog `apps/web/components/releases/paste-items-dialog.tsx` (up to 500 identifiers or links; lists unresolved entries with reasons; corrections can be re-submitted; duplicates reported)
- [X] T040 [P] [US1] Create the editors panel `apps/web/components/releases/editors-panel.tsx` (owner invites or removes editors and transfers ownership)

**Checkpoint**: US1 works alone. A release can be assembled from cross-project items, and editors can be invited.

---

## Phase 4: User Story 2 - Draft and polish release notes in one place (Priority: P1)

**Goal**: Every item shows a draft note at once. Notes are edited on the work item or from the release editor, grouped into sections by label, and can carry images.

**Independent Test**: Add ten items with no notes and confirm all ten show drafts marked "Draft from work item". As an editor who is not in the item's project, edit one note in the release editor and confirm the work item shows the note and an activity entry. Save a note over 2,000 characters and confirm it is rejected with the text kept.

### Tests for User Story 2

- [X] T041 [P] [US2] Unit test in `apps/api/plane/tests/unit/releases/test_drafts.py`: draft from title and first paragraph of the description as plain text, empty description, and `source` of `draft` versus `hand_written` (US2-1, SC-002)
- [X] T042 [P] [US2] Contract test in `apps/api/plane/tests/contract/releases/test_release_notes.py`: PUT on the work item by a user who can edit it (FR-061); PUT from the release editor by an editor who is not in the item's project (US2-3, FR-016); 400 above 2,000 characters keeps the text (US2-4); activity appears on both the release and the work item

### Implementation for User Story 2

- [X] T043 [P] [US2] Implement the draft builder in `apps/api/plane/utils/releases/drafts.py`: title plus the first paragraph of `description_html`, plain text via `nh3` (D5)
- [X] T044 [US2] Implement GET and PUT `/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/release-note/` in `apps/api/plane/app/views/release/notes.py`, using `apps/api/plane/utils/releases/notes.py`. Cite `data-model.md` `IssueReleaseNote.html` and `IssueReleaseNote.text` (at most 2,000 characters, server-enforced)
- [X] T045 [US2] Implement PUT `/releases/{id}/items/{release_item_id}/release-note/` in `apps/api/plane/app/views/release/notes.py`: owner and editors for any item in the release, regardless of project membership (FR-016). Writes the same `IssueReleaseNote` row and logs `note_edited`
- [X] T046 [US2] Add `track_release_note` in `apps/api/plane/bgtasks/issue_activities_task.py` so note changes appear in the work item's activity (FR-016, D4). Call it from both note paths in T044 and T045
- [X] T047 [US2] Extend the item serializer in `apps/api/plane/app/serializers/release.py` with `release_note: { html, text, source }`, where `source` is `hand_written` or `draft` (FR-015, D5). Cite `data-model.md` `IssueReleaseNote.html`
- [X] T048 [P] [US2] Implement the label-to-section mapping in `apps/api/plane/utils/releases/sections.py`: `feature` to New, `improvement` to Improved, `bug` to Fixed, unmapped to Other, honouring `ChangelogSettings.section_map` (FR-017)
- [X] T049 [US2] Implement the sections API in `apps/api/plane/app/views/release/sections.py`: POST, PATCH, and DELETE `/releases/{id}/sections/` with `title`, `intro_html`, and `sort_order`. Cite `data-model.md` `ReleaseSection.key` (at most 32, unique per release), `ReleaseSection.title` (at most 64), and `ReleaseSection.intro_html` (sanitised, at most 2,000 characters of text)
- [X] T050 [US2] Extend the item PATCH in `apps/api/plane/app/views/release/items.py` with `section_id` and `sort_order`, so items move between sections of this release only (FR-008, FR-017)
- [X] T051 [P] [US2] Create the release-note editor component `apps/web/components/releases/release-note-section.tsx` using `packages/editor`, with upload, paste, and image-link support (FR-018), a 2,000-character counter, and the text kept on rejection
- [X] T052 [US2] Render the release-note section under the description in `apps/web/components/issues/issue-detail/root.tsx` and in the work-item peek view, using `apps/web/components/releases/release-note-section.tsx` (FR-014)
- [X] T053 [US2] Create the section-grouped editor `apps/web/components/releases/release-sections.tsx`: drag items between sections, reorder sections, add a section intro (at most 2,000 characters), and show "Draft from work item" on draft rows (FR-015, FR-017)
- [X] T054 [P] [US2] Add the strings for the draft label, section titles, and note errors to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: US1 and US2 work. Items show drafts, notes can be edited from either side, and sections group items.

---

## Phase 5: User Story 3 - Review, approve and publish on schedule (Priority: P1)

**Goal**: Submit for review, approve or send back, publish now, schedule with a time zone, unschedule, and keep a full activity feed. Publishing is two-phase and idempotent, and fires the webhook once.

**Independent Test**: Submit a minor release from a member account, approve it from an approver account, schedule it for 09:00 Europe/Oslo the next morning, and confirm nothing is visible to an anonymous visitor before 09:00 and that it is visible within one minute after 09:00.

### Tests for User Story 3

- [X] T055 [P] [US3] Unit test in `apps/api/plane/tests/unit/releases/test_schedule.py`: wall-clock to UTC through `zoneinfo`, DST gap and overlap, minute precision, past times refused (`data-model.md` `Release.publish_wall_time`, `Release.publish_timezone`; edge cases)
- [X] T056 [P] [US3] Unit test in `apps/api/plane/tests/unit/releases/test_transitions.py`: every edge of the state diagram in `data-model.md`; an approver cannot approve a release they own (FR-022); approval off publishes a minor release from draft; note edits keep `approved` (FR-024)
- [X] T057 [P] [US3] Contract test in `apps/api/plane/tests/contract/releases/test_transitions_api.py`: 200 and 409 cases; publish returns 202, a repeat returns 200 and does not duplicate (FR-027); every action in the activity feed (FR-030, SC-011); a notes edit while approved keeps the status (FR-024)

### Implementation for User Story 3

- [X] T058 [P] [US3] Implement `apps/api/plane/utils/releases/schedule.py`: wall-clock to UTC through `zoneinfo`, minute precision, past times refused. Cite `data-model.md` `Release.publish_wall_time` and `Release.publish_timezone`
- [X] T059 [P] [US3] Implement the pure transition table in `apps/api/plane/utils/releases/transitions.py` following the state transitions in `data-model.md`. Cite `data-model.md` `Release.status` (enum values only)
- [X] T060 [US3] Implement the snapshot builder in `apps/api/plane/utils/releases/snapshot.py`: sections, items, sanitised notes and intros, and the publication snapshot (FR-028). Audience tags are added in US9
- [X] T061 [US3] Implement POST `/releases/{id}/transitions/` in `apps/api/plane/app/views/release/transitions.py` for `submit`, `approve`, `send_back` (with comment), `schedule`, `unschedule`, and `publish`. Enforce `ChangelogSettings.require_approval` (default true) and the approver rules (FR-021, FR-022). Return 409 on invalid transitions. `schedule` requires `publish_wall_time` and `publish_timezone`
- [X] T062 [US3] Implement publication creation in `apps/api/plane/utils/releases/publish.py`: create a `ReleasePublication` with the next `sequence` and state `copying_images`, with the snapshot from T060; return 202 with its id; a repeated publish returns the existing publication (FR-027). Cite `data-model.md` `ReleasePublication.state` and `ReleasePublication.sequence`
- [X] T063 [US3] Implement the finalise task `publish_publication` in `apps/api/plane/bgtasks/release_publish_task.py`: one conditional update `WHERE state = 'copying_images'` sets the publication to `ready`, sets `ready_at`, and moves the release to `published`. This single winning transition is also the only trigger for the webhook and the email fan-out (D8)
- [X] T064 [US3] Implement the beat task `publish_due_releases` in `apps/api/plane/bgtasks/release_publish_task.py`, selecting `scheduled` releases with `publish_at <= now()` using `select_for_update(skip_locked=True)`. Register it in `apps/api/plane/celery.py` with the interval from `RELEASE_SCHEDULE_INTERVAL_SECONDS` (default 60, FR-066)
- [X] T065 [US3] Implement the publish webhook in `apps/api/plane/bgtasks/release_webhook_task.py`: one `webhook_send_task` per publication with event `release` and action `published` (D15, FR-029). Add the `release` subscription check in `apps/api/plane/bgtasks/webhook_task.py`
- [X] T066 [US3] Record every action in the activity feed through `apps/api/plane/utils/releases/activity.py` from the transitions, item, and note paths (FR-030). Cite `data-model.md` `ReleaseActivity.verb` (enum values only)
- [X] T067 [US3] Create the release actions component `apps/web/components/releases/release-actions.tsx`: submit, approve, send back with comment, publish now, schedule (date, time, and time zone at minute precision), and unschedule. Add the store actions to `apps/web/store/releases/release.store.ts`
- [X] T068 [US3] Create the activity feed `apps/web/components/releases/release-activity.tsx` showing actor, time, verb, and approval or send-back comments (FR-030)
- [X] T069 [P] [US3] Add the strings for statuses, actions, and activity verbs to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: US1 to US3 work. A release can be reviewed, scheduled, and published exactly once, with the webhook fired once.

---

## Phase 6: User Story 4 - Hotfix a patch release without waiting for approval (Priority: P2)

**Goal**: A patch release (non-zero patch number) skips review even when approval is required. Unparsed versions are accepted and sorted after parsed ones.

**Independent Test**: With approval required, create `Web 3.8.1` as a member, add two items, write two notes, and publish. It is published with no approver action and recorded as published by that member.

### Tests for User Story 4

- [X] T070 [P] [US4] Unit test in `apps/api/plane/tests/unit/releases/test_versioning.py` (extend): `3.8.1-beta` is a patch release, `3.8.0` is not, `2027.04` is not and is accepted (US4-3, edge cases)
- [X] T071 [P] [US4] Contract test in `apps/api/plane/tests/contract/releases/test_patch_release.py`: a patch published from draft with approval on (US4-1); `v3.8.0` requires review (US4-2); an unparsed version is accepted and not a patch (US4-3)

### Implementation for User Story 4

- [X] T072 [US4] Extend `apps/api/plane/utils/releases/transitions.py` so patch releases skip review regardless of `ChangelogSettings.require_approval` (FR-023), can be published or scheduled from draft, and return to draft on unschedule. Cite `data-model.md` `Release.patch_release`
- [X] T073 [US4] Recompute `Release.version_major`, `Release.version_minor`, `Release.version_patch`, and `Release.patch_release` on every version change in `apps/api/plane/app/views/release/release.py` (FR-002, FR-012). Cite `data-model.md` `Release.version` (at most 40 characters)
- [X] T074 [P] [US4] Add the patch badge and the direct "publish" path for members in `apps/web/components/releases/release-actions.tsx` (SC-009)

**Checkpoint**: US4 works alone on top of US3.

---

## Phase 7: User Story 5 - Public changelog page and feed (Priority: P1)

**Goal**: Anyone can read published releases on `/spaces/{workspace_slug}/changelog` (D3), open a release page, and subscribe to the RSS or Atom feed. Archiving removes a release from the public surfaces.

**Independent Test**: Publish two releases and keep one in draft. As an anonymous visitor, open the changelog page, release pages, and feed. Both published releases appear newest first and the draft appears nowhere. Archiving one removes it from all three, and its URL returns not found.

### Tests for User Story 5

- [X] T075 [P] [US5] Unit test in `apps/api/plane/tests/unit/releases/test_feed.py`: RSS 2.0 and Atom output; 50 most recent, newest first; full sanitised HTML; drafts, in-review, approved, and scheduled releases excluded (FR-034, FR-035)
- [X] T076 [P] [US5] Contract test in `apps/api/plane/tests/contract/releases/test_public_visibility.py` for anonymous viewers: published releases newest first; draft absent; archived gives 404; unknown workspace, changelog disabled, or flag off gives 404; a name or version edit updates the page without email (FR-012); `Cache-Control: public, max-age=60` with `Vary: Cookie, Authorization`

### Implementation for User Story 5

- [X] T077 [US5] Implement public serializers in `apps/api/plane/space/serializers/changelog.py`, built only from the latest `ready` `ReleasePublication` snapshot (FR-028, FR-033). Cite `data-model.md` `Release.version_slug`
- [X] T078 [US5] Implement the public page and release views in `apps/api/plane/space/views/changelog.py`: GET `/{workspace_slug}/` (newest first, `next_cursor` pagination, empty state is not an error) and GET `/{workspace_slug}/releases/{version_slug}/` (404 when archived or unknown), using `apps/api/plane/utils/releases/cache.py`
- [X] T079 [US5] Implement the feed view in `apps/api/plane/space/views/changelog_feed.py`: RSS 2.0 by default, Atom with `?format=atom`, built with `django.utils.feedgenerator`, 50 most recent published releases with full HTML, and the correct `Content-Type`
- [X] T080 [US5] Add the archive transition to `apps/api/plane/app/views/release/transitions.py`: `published` to `archived` by owner or admin (FR-013), logs `archived`. Cite `data-model.md` `Release.status`
- [X] T081 [US5] Make a PATCH of name or version on a published release update the name and version in the latest `ready` publication snapshot, without a new publication or email. Implement it in `apps/api/plane/app/views/release/release.py`, log `renamed` or `version_changed`, and add the corresponding `ReleaseActivity.verb` values (FR-012)
- [X] T082 [US5] Create the Space changelog page `apps/space/app/[workspaceSlug]/changelog/page.tsx` with branding (title, logo, accent colour, back-to-product link), the list, and the empty state
- [X] T083 [US5] Create the Space release page `apps/space/app/[workspaceSlug]/changelog/[versionSlug]/page.tsx` rendering sections and images, with sanitised HTML that cannot execute script (FR-019)
- [X] T084 [P] [US5] Create the Space store `apps/space/store/changelog/changelog.store.ts` and the public client `packages/services/src/releases/changelog.service.ts`

**Checkpoint**: US5 works. The public page, release pages, and feed serve only published, non-archived content.

---

## Phase 8: User Story 6 - Subscribe to email updates (Priority: P2)

**Goal**: Readers subscribe with double opt-in. Each confirmed subscriber gets exactly one email per release, batched, with a one-click unsubscribe.

**Independent Test**: Subscribe with a test address, confirm within 48 hours, publish a release, and verify one email with no targeted content. Unsubscribe through the link and publish again to verify no email.

### Tests for User Story 6

- [X] T085 [P] [US6] Unit test in `apps/api/plane/tests/unit/releases/test_email_batching.py`: batches of 100; unconfirmed and unsubscribed subscribers excluded; a retried batch skips recorded deliveries; 1,200 subscribers each get one email (SC-010)
- [X] T086 [P] [US6] Contract test in `apps/api/plane/tests/contract/releases/test_subscriptions.py`: POST always 202; confirm 200 within 48 hours and 400 after (`data-model.md` `Subscriber.confirm_expires_at`); unsubscribe takes effect at once (FR-039); throttled requests get 429

### Implementation for User Story 6

- [X] T087 [US6] Implement the subscription endpoints in `apps/api/plane/space/views/changelog_subscriptions.py`: POST `/subscriptions/` (202 always), POST `/subscriptions/confirm/`, and GET `/unsubscribe/?token=`. Store only token hashes. Cite `data-model.md` `Subscriber.email`, `Subscriber.confirm_expires_at` (48 hours), and `Subscriber.unsubscribed_at`
- [X] T088 [US6] Implement `send_confirmation_email` in `apps/api/plane/bgtasks/release_email_task.py`, sent immediately on subscribe (Assumptions, Email)
- [X] T089 [US6] Implement the release email fan-out in `apps/api/plane/bgtasks/release_email_task.py`: confirmed, non-unsubscribed subscribers in batches of 100 with one connection per batch; a `ReleaseEmailDelivery` row inserted before each send, unique per publication and subscriber; notes without targeted content; a signed one-click unsubscribe link (FR-039, FR-040, D14). Cite `data-model.md` `ReleaseEmailDelivery` uniqueness
- [X] T090 [US6] Queue the fan-out only from the winning `copying_images` to `ready` transition in `apps/api/plane/bgtasks/release_publish_task.py` (FR-027, SC-010)
- [X] T091 [P] [US6] Create the subscribe form, confirm page, and unsubscribe page under `apps/space/app/[workspaceSlug]/changelog/` (subscribe component in `apps/space/app/[workspaceSlug]/changelog/subscribe/`)
- [X] T092 [P] [US6] Add the strings for subscription pages and emails to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: US6 works. Subscribers get exactly one email per publish, and unsubscribing is immediate.

---

## Phase 9: User Story 7 - Preview unpublished releases on the real page (Priority: P2)

**Goal**: A signed-in member sees draft, in-review, approved, and scheduled releases they may open, in place with a "Preview" ribbon. Preview is never cached for anyone else.

**Independent Test**: As an anonymous visitor, load the changelog page and feed. As a member, load the same page and see the draft with a Preview ribbon. Request the page anonymously again through the cache and confirm the draft is absent.

### Tests for User Story 7

- [X] T093 [P] [US7] Contract test in `apps/api/plane/tests/contract/releases/test_preview.py`: a member sees the releases they may open with `preview: true` and `Cache-Control: private, no-store`; anonymous viewers and guests see none; an anonymous request after a member preview gets no preview content (FR-036, FR-037, US7-1 to US7-4)

### Implementation for User Story 7

- [X] T094 [US7] Add member-only preview to `apps/api/plane/space/views/changelog.py`: include the releases the session user may open (`apps/api/plane/app/permissions/release.py`), mark them `preview: true`, and send `private, no-store` for any response containing preview content (FR-036, FR-037)
- [X] T095 [US7] Create GET `/releases/{id}/preview/` in `apps/api/plane/app/views/release/preview.py`: returns the public shape with `preview: true` and `Cache-Control: private, no-store` (FR-037)
- [X] T096 [US7] Add the Preview ribbon and in-place preview rendering in `apps/space/app/[workspaceSlug]/changelog/`. Forward the session cookie only for member SSR requests, never for anonymous requests

**Checkpoint**: US7 works. Members see drafts in place, and no preview content reaches shared caches.

---

## Phase 10: User Story 8 - In-app "What's new" widget with identity (Priority: P2)

**Goal**: A snippet shows a "What's new" badge and panel. Identified readers, using a token signed with the identity secret, see their audiences' entries, react, and send feedback that becomes an intake item.

**Independent Test**: Embed the widget on a test page with one public release and one section targeted to `enterprise`. An anonymous visitor sees only public entries. A reader with a token listing `enterprise` sees the section. Feedback from that reader creates an intake item in the feedback project.

### Tests for User Story 8

- [X] T097 [P] [US8] Unit test in `apps/api/plane/tests/unit/releases/test_identity.py`: valid token; bad signature; expired token; `exp` beyond `iat + 86400` rejected; unknown audience keys ignored; constant-time comparison (FR-043, FR-044, SC-005)
- [X] T098 [P] [US8] Vitest test in `packages/changelog-widget/src/__tests__/identity.test.ts`: a token that fails verification or has expired is ignored; `Authorization: Bearer` sent on widget requests; `window.PlaneChangelog.identify` behaviour (FR-044)
- [X] T099 [P] [US8] Contract test in `apps/api/plane/tests/contract/releases/test_widget.py`: latest 20 entries with `unread_count`; anonymous readers see untargeted entries only; identified readers see audience intersections; the old key returns 404 after rotation (US8-8); one reaction per reader (US8-5); feedback gives 403 for anonymous readers and 404 with no feedback project; 201 creates an intake item titled `Feedback on <release> — <entry>` (US8-6)

### Implementation for User Story 8

- [X] T100 [US8] Implement identity verification in `apps/api/plane/utils/releases/identity.py`: PyJWT HS256, constant-time signature check, 24-hour expiry cap, audience filter. Decrypt `ChangelogSettings.identity_secret_encrypted` with `apps/api/plane/license/utils/encryption.py`
- [X] T101 [US8] Implement the key rotation endpoints in `apps/api/plane/app/views/changelog_settings/keys.py`: POST `rotate-widget-key/` (old key stops working at once, FR-041) and POST `rotate-identity-secret/` (returns the secret once, FR-043). Cite `data-model.md` `ChangelogSettings.widget_key` (at most 64, unique)
- [X] T102 [US8] Implement GET `/widget/{widget_key}/entries/` in `apps/api/plane/space/views/widget.py`: latest 20 published entries with `unread_count`; 404 for an unknown key; `public, max-age=60` for anonymous responses and `private, no-store` for identified responses (D10)
- [X] T103 [US8] Implement PUT `/releases/{version_slug}/reactions/` in `apps/api/plane/space/views/reactions.py`: upsert one emoji per reader per entry, 204, never cached. Anonymous readers are keyed by an HMAC of the `X-Changelog-Reader` token (D12). Cite `data-model.md` `Reaction.reader_key` (at most 64), `Reaction.emoji` (at most 16), and `Reaction` uniqueness
- [X] T104 [US8] Implement the feedback endpoint in `apps/api/plane/space/views/feedback.py`: identified readers only (403 otherwise); 404 without a feedback project; body at most 5,000 characters; creates an intake `Issue` in `ChangelogSettings.feedback_project` titled `Feedback on <release> — <entry>` with the reader's name and email as requester and the release linked; writes a `ReaderFeedback` row. Cite `data-model.md` `ReaderFeedback.reader_email`, `ReaderFeedback.reader_name`, `ReaderFeedback.intake_issue`, and `ChangelogSettings.feedback_project`
- [X] T105 [US8] Implement the widget core in `packages/changelog-widget/src/widget.ts`: `window.PlaneChangelog.identify(token)`, Shadow DOM root, "What's new" badge with unread count, panel of 20 entries, one-emoji reactions, reload notice on a 404, follows the host's light or dark preference and the accent colour (FR-042, FR-046, FR-049)
- [X] T106 [US8] Build the widget bundle from `packages/changelog-widget` into `apps/space/public/changelog-widget.js` (versioned name) and wire the build into the Space build script
- [X] T107 [P] [US8] Implement the feedback form in `packages/changelog-widget/src/feedback.ts`, rendered only for identified readers when a feedback project is configured (FR-047, FR-048)

**Checkpoint**: US8 works. The widget shows the right entries per identity and creates feedback intake items.

---

## Phase 11: User Story 9 - Audiences and targeting (Priority: P2)

**Goal**: Admins define audiences. Owners and editors target releases, sections, and items. Targeted content is excluded from public pages, feeds, and emails, and shown in the widget only to matching identities.

**Independent Test**: Create audiences `enterprise` and `beta`. Target a published section to `enterprise` and one item to `beta`. Check the page, feed, email, and widget for anonymous and identified readers.

### Tests for User Story 9

- [X] T108 [P] [US9] Contract test in `apps/api/plane/tests/contract/releases/test_audiences.py`: admin-only CRUD (non-admins get 403); duplicate keys refused; deleting an audience removes its targets and records `audience_removed`; an item left with no audiences becomes public; targeted content is absent from page, feed, and email; the widget filters by token audiences (US9-1 to US9-4)

### Implementation for User Story 9

- [X] T109 [US9] Implement the audience CRUD in `apps/api/plane/app/views/changelog_settings/audiences.py`: GET and POST `/changelog/audiences/`, PATCH and DELETE `/changelog/audiences/{id}/`, admin only. Cite `data-model.md` `Audience.key` (slug at most 64, unique among non-deleted rows) and `Audience.name` (at most 128)
- [X] T110 [US9] Implement targeting on releases, sections, and items with `audience_ids` in `apps/api/plane/app/views/release/release.py`, `apps/api/plane/app/views/release/sections.py`, and `apps/api/plane/app/views/release/items.py`, writing `ReleaseAudience`, `ReleaseSectionAudience`, and `ReleaseItemAudience`. Owner, editors, and admins only (FR-051)
- [X] T111 [US9] Handle deleted audiences in `apps/api/plane/app/views/changelog_settings/audiences.py`: remove through rows, leave items with no remaining audience public, and record `audience_removed` through `apps/api/plane/utils/releases/activity.py` so the owner sees the notice
- [X] T112 [US9] Freeze audience tags in the publication snapshot in `apps/api/plane/utils/releases/snapshot.py` (FR-028)
- [X] T113 [US9] Enforce audience filtering on public surfaces: `apps/api/plane/space/serializers/changelog.py` excludes targeted sections and items from page, feed, and emails (FR-033, FR-052); the widget in `apps/api/plane/space/views/widget.py` matches the token audiences from `apps/api/plane/utils/releases/identity.py` (FR-045)
- [X] T114 [P] [US9] Create the audience picker `apps/web/components/releases/audience-picker.tsx` for release, section, and item targeting in the release editor

**Checkpoint**: US9 works. Targeting applies everywhere it should, and nowhere else.

---

## Phase 12: User Story 10 - Images copied for public pages (Priority: P2)

**Goal**: At publish, images not already on Plane are copied into the changelog's storage through pinned, validated fetches. Failures keep the original link and are logged, and publishing still succeeds.

**Independent Test**: Publish a release with an image from a public host that redirects twice, an allowed internal-host image, and a private-address image. The first two are served from changelog storage. The third keeps its link, and the publish log shows its status and response excerpt.

### Tests for User Story 10

- [X] T115 [P] [US10] Unit test in `apps/api/plane/tests/unit/releases/test_image_policy.py`: private, loopback, and link-local addresses refused unless within `ChangelogSettings.internal_image_hosts`; every redirect hop re-checked; the redirect limit of 5 enforced
- [X] T116 [P] [US10] Unit test in `apps/api/plane/tests/unit/releases/test_image_sniff.py`: PNG, JPEG, GIF, and WebP accepted by magic bytes whatever the declared type; SVG and unknown bytes refused; the detected format kept (FR-054)
- [X] T117 [P] [US10] Contract test in `apps/api/plane/tests/contract/releases/test_publish_images.py`: a redirected public image is copied and the reference rewritten; an oversized (10 MB) or timed-out (30 s) copy is logged with the original kept; a private address is refused and logged; publishing still succeeds; the publish log is visible only to owner, editors, and admins (FR-058)

### Implementation for User Story 10

- [X] T118 [P] [US10] Implement `apps/api/plane/utils/releases/image_policy.py`: resolve each hop, check every address, connect to the validated address (pinning), refuse private, loopback, and link-local addresses unless they fall in `ChangelogSettings.internal_image_hosts` (hostnames and CIDR ranges); re-check each redirect (FR-055, FR-056, D9). Cite `data-model.md` `ChangelogSettings.internal_image_hosts`
- [X] T119 [P] [US10] Implement `apps/api/plane/utils/releases/image_sniff.py`: detect PNG, JPEG, GIF, and WebP by magic bytes; refuse SVG and anything else; keep the detected format (FR-054)
- [X] T120 [US10] Implement `apps/api/plane/bgtasks/release_image_copy_task.py`: `httpx` with manual redirects (at most 5), streamed 10 MB cap, 30 s timeout, bounded pool of 8, stored as `FileAsset` with `RELEASE_IMAGE`; writes one `ReleasePublishLog` per attempt. Cite `data-model.md` `ReleasePublishLog.status` (`copied`, `failed`, `refused`), `ReleasePublishLog.reason` (at most 255), and `ReleasePublishLog.response_excerpt` (first 200 bytes on failure)
- [X] T121 [US10] Add the copy phase to `apps/api/plane/bgtasks/release_publish_task.py`: copy during `copying_images`, rewrite snapshot references to Plane asset URLs, keep the original link on failure, and never block publishing (FR-053, FR-057). Size and timeout come from instance configuration (FR-066)
- [X] T122 [US10] Implement GET `/releases/{id}/publications/{publication_id}/log/` in `apps/api/plane/app/views/release/publish_log.py` (owner, editors, admins, FR-058)
- [X] T123 [US10] Confirm anonymous readers can load `RELEASE_IMAGE` assets through the existing `assets/v2/static/<uuid>/` route (D9 open check, `apps/api/plane/app/views/asset.py`). If not, add a public streaming route with `Cache-Control: public` in `apps/api/plane/space/views/asset.py`
- [X] T124 [P] [US10] Create the publish log panel `apps/web/components/releases/publish-log.tsx`

**Checkpoint**: US10 works. Public pages never call third-party or internal hosts for copied images.

---

## Phase 13: User Story 11 - Browse, filter, and configure (Priority: P3)

**Goal**: Members browse and filter the Releases list. Admins configure the changelog in settings. The instance flag hides the feature when off.

**Independent Test**: As a member, filter and sort the list. As an admin, configure each settings page. As a non-admin, confirm no settings can be changed.

### Tests for User Story 11

- [X] T125 [P] [US11] Contract test in `apps/api/plane/tests/contract/releases/test_release_list.py`: filters by status, project, owner, and target date; sort by parsed version then target date; `2027.04` placed after parsed versions; guests get 403 (FR-011, FR-059, US11-1)
- [X] T126 [P] [US11] Contract test in `apps/api/plane/tests/contract/releases/test_settings_permissions.py`: non-admins get 403 on every changelog settings route (FR-064, US11-3); with the flag off the public changelog returns 404 (FR-065, US11-4)

### Implementation for User Story 11

- [X] T127 [US11] Implement GET `/releases/` with filters and sort in `apps/api/plane/app/views/release/release.py`, with cursor pagination (FR-011). Cite `data-model.md` `Release.status`
- [X] T128 [US11] Create the Releases list page `apps/web/app/(all)/[workspaceSlug]/releases/page.tsx` and `apps/web/components/releases/release-list.tsx` with status, project, owner, and target-date filters and sort
- [X] T129 [US11] Guard the routes in `apps/web/app/(all)/[workspaceSlug]/releases/` so guests are refused and the area is hidden when the flag is off (FR-059, FR-065)
- [X] T130 [US11] Create the general and branding settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/general/page.tsx` (enable, title, logo, accent colour, back-to-product link)
- [X] T131 [US11] Create the publishing settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/publishing/page.tsx` (require approval, section map, approvers, internal image hosts)
- [X] T132 [US11] Create the audiences settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/audiences/page.tsx` using the endpoints from T109
- [X] T133 [US11] Create the widget settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/changelog/widget/page.tsx`: copy-ready snippet containing only the workspace and `widget_key` (FR-041), regenerate-key action, identity secret rotation that shows the secret once (FR-043), and the feedback project picker
- [X] T134 [P] [US11] In `apps/space/app/[workspaceSlug]/changelog/`, return not-found from the loaders when the flag is off (FR-065)
- [X] T135 [P] [US11] Add the strings for the list, settings, and flag messages to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: All user stories work. Each story is independently testable.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Translations, headers, quality gates, security, and end-to-end validation.

- [X] T136 Translate `packages/i18n/src/locales/en/releases.json` into the other 18 locales in `packages/i18n/src/locales/*/releases.json` with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check --ci`
- [X] T137 Add the COPYRIGHT header (from `COPYRIGHT.txt`) to every new `.py`, `.ts`, and `.tsx` file under `apps/api/plane/`, `packages/changelog-widget/`, `apps/web/`, and `apps/space/` (see `COPYRIGHT_CHECK.md`)
- [X] T138 [P] Run `pnpm check` for format, lint, and types, and `uv run ruff check .` in `apps/api/`, then fix any findings in the changed files
- [X] T139 [P] Run `pnpm --filter @plane/changelog-widget test` and `pnpm --filter @plane/services test` for `packages/changelog-widget/` and `packages/services/src/releases/`
- [X] T140 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then `makemigrations --check --dry-run`, and record the results in `docker-compose-test.yml` run output
- [ ] T141 Security review of the outbound image fetch (SSRF, address pinning, redirects), identity secret handling, and preview cache headers. Record the product and security sign-offs in the open items of `specs/001-releases-changelog/research.md`. This is a release gate, not a code task
- [ ] T142 Walk through the scenarios in `specs/001-releases-changelog/quickstart.md` section 5 on a staging workspace, and check `Cache-Control` on the changelog responses (SC-006, SC-007)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 13)**: All depend on Foundational
- **Polish (Phase 14)**: Depends on the stories you ship

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency
- **US2 (P1)**: Needs US1 (releases and items exist)
- **US3 (P1)**: Needs US1 and US2 (notes and sections are in the snapshot)
- **US4 (P2)**: Needs US3 (transitions and publish)
- **US5 (P1)**: Needs US3 (publication snapshot)
- **US6 (P2)**: Needs US5 (public surfaces) and US3 (finalise)
- **US7 (P2)**: Needs US5 (public page) and the permission helpers
- **US8 (P2)**: Needs US5 (public surfaces). Identity audiences are finished in US9
- **US9 (P2)**: Needs US5 and US8 (identity and widget)
- **US10 (P2)**: Needs US3 (publish pipeline)
- **US11 (P3)**: List needs US1. Settings need Foundational and the endpoints from US9 and US8

### Within Each User Story

- Tests before implementation
- Models and helpers before services; services before endpoints
- Backend before the frontend that calls it

### Parallel Opportunities

- Setup tasks T002 to T005 run in parallel
- In Foundational, T014, T015, and T016 run in parallel, and T024 runs alongside them
- Within each story, tests and pure helpers marked [P] run in parallel
- After US5 lands, US6, US7, US8, and US10 can run in parallel by different developers

---

## Parallel Example: User Story 3

```bash
# Tests together:
Task: "T055 Unit test apps/api/plane/tests/unit/releases/test_schedule.py"
Task: "T056 Unit test apps/api/plane/tests/unit/releases/test_transitions.py"
Task: "T057 Contract test apps/api/plane/tests/contract/releases/test_transitions_api.py"

# Pure helpers together:
Task: "T058 apps/api/plane/utils/releases/schedule.py"
Task: "T059 apps/api/plane/utils/releases/transitions.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1)
3. **STOP and VALIDATE**: test US1 on its own (cross-project paste, 500 limit, editors)
4. Demo or deploy only if the approval and publishing path is not needed yet

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1: assemble releases (MVP)
3. US2 and US3: notes, review, and publishing (the core of the feature)
4. US5: public page and feed (first customer-visible value)
5. US4, US6, US7, US8, US9, US10: adds in priority order
6. US11 and Polish: configuration, translations, and release gates

---

## Notes

- Tests are included because AGENTS.md requires unit tests for every feature and plan.md D19 defines the suites. The spec does not ask for TDD, so the order inside each story is a guide, not a gate.
- **Decision (picker scope)**: the search picker (T034) searches only projects the caller belongs to, as FR-005 says. Paste and links (T029, T032) resolve any workspace item, as FR-007 says. The resolver is the only place this rule lives (D6).
- **Decision (settings core in Foundational)**: the settings GET and PATCH and the approvers endpoint (T017, T018) are in Foundational, because approvals in US3 depend on `require_approval` and `approvers`. The rest of the settings UI and endpoints are in US8, US9, and US11.
- **Decision (two-phase publish)**: US3 publishes with an empty copy phase. US10 (T120, T121) adds image copying into the same `copying_images` phase, so the publish state machine does not change between stories.
- **Decision (public URL)**: pages live under `/spaces/{workspace_slug}/changelog` as in D3, not the spec's unprefixed path. This needs product confirmation, as plan.md records.
- **Release gate (not a task to skip)**: the cross-project access sign-off (FR-007, D6) and the other sign-offs in research.md open items block the release (T141). They do not block the code tasks.
- Each story's checkpoint is a point where that story can be tested on its own.
- Commit after each task or logical group. Pull requests target `preview`.
