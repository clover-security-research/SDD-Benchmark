# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-changelog/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires unit tests for every feature, and plan.md and quickstart.md call for pytest unit and contract tests. Test tasks sit before the implementation they cover inside each story.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story the task belongs to (US1 to US9). Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root. Field citations use `data-model.md` and the exact `Entity.field` name.

## Path Conventions

- Backend: `apps/api/plane/` (models, app/space API, bgtasks, utils, tests)
- Web authoring UI: `apps/web/`
- Public changelog and widget: `apps/space/`
- Shared: `packages/types/`, `packages/i18n/`
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag, settings and package skeletons shared by every story

- [X] T001 Add settings `RELEASES_ENABLED` (default on), `RELEASES_SCHEDULER_INTERVAL_SECONDS` (default 60), `RELEASES_IMAGE_MAX_BYTES` (default 10485760) and the public cache-control constants (`s-maxage=300`, `stale-while-revalidate=60`, image `s-maxage=86400`) in apps/api/plane/settings/common.py (FR-050, FR-052, FR-056, research D1, D9)
- [X] T002 Expose the `releases` flag in the instance configuration response in apps/api/plane/license/api/views/configuration.py (research D1)
- [X] T003 [P] Add shared TypeScript payload types for releases, changelog and widget in packages/types/src/releases.ts and export them from packages/types/src/index.ts
- [X] T004 [P] Create the `releases` i18n namespace with the English keys in packages/i18n/src/locales/en/releases.json (English first; other locales in Phase N)
- [X] T005 [P] Create the pure-helper package apps/api/plane/utils/release/__init__.py (no ORM access at import time)
- [X] T006 [P] Create test package folders apps/api/plane/tests/unit/release/__init__.py and apps/api/plane/tests/contract/release/__init__.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, pure rules (version, sections, audience filter, draft, snapshot), permissions, the status transition service and URL wiring. No user story can start until this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Models

- [X] T007 Create models `Release`, `ReleaseEditor`, `ReleaseSection` and `ReleaseItem` in apps/api/plane/db/models/release.py (workspace base model for `Release`; project base model where a row is project-scoped). Fields per `data-model.md`: `Release.name`, `Release.version`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.is_patch`, `Release.duplicate_version`, `Release.slug`, `Release.target_date`, `Release.status`, `Release.owner`, `Release.publish_at`, `Release.publish_timezone`, `Release.submitted_at`, `Release.submitted_by`, `Release.approved_at`, `Release.approved_by`, `Release.published_at`, `Release.published_by`, `Release.snapshot`, `Release.snapshot_version`, `Release.archived_at`; `ReleaseEditor.release`, `ReleaseEditor.user`; `ReleaseSection.key`, `ReleaseSection.title`, `ReleaseSection.intro`, `ReleaseSection.position`, `ReleaseSection.audiences`; `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.position`, `ReleaseItem.added_by`, `ReleaseItem.audiences`. Constraints per `data-model.md`: `UNIQUE (workspace, slug)`, `CHECK` scheduled requires `publish_at`, `CHECK` published requires `snapshot`, `UNIQUE (release, user)`, `UNIQUE (release, key)` for the default keys, `UNIQUE (release, position)`, `UNIQUE (release, issue)`. Add the release-level audience M2M (`data-model.md`, Audience section)
- [X] T008 Create models `ReleaseActivity`, `ReleasePublishLog`, `ReleaseImage` and `ReleaseEmailDelivery` in apps/api/plane/db/models/release.py (after T007, same file). Fields per `data-model.md`: `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.verb` (the enum listed in `data-model.md`), `ReleaseActivity.payload`, `ReleaseActivity.created_at`, with an index on `(release, created_at)`; `ReleasePublishLog.release`, `ReleasePublishLog.snapshot_version`, `ReleasePublishLog.image_url`, `ReleasePublishLog.status_code`, `ReleasePublishLog.body_excerpt`, `ReleasePublishLog.error`, `ReleasePublishLog.created_at`; `ReleaseImage.workspace`, `ReleaseImage.source_url`, `ReleaseImage.storage_key`, `ReleaseImage.content_type`, `ReleaseImage.byte_size`, `ReleaseImage.created_at`, with `UNIQUE (workspace, source_url)`; `ReleaseEmailDelivery.release`, `ReleaseEmailDelivery.snapshot_version`, `ReleaseEmailDelivery.subscriber`, `ReleaseEmailDelivery.sent_at`, with `UNIQUE (release, snapshot_version, subscriber)`
- [X] T009 [P] Create models `ChangelogSettings`, `Audience`, `Subscriber` and `Reaction` in apps/api/plane/db/models/changelog.py. Fields per `data-model.md`: `ChangelogSettings.workspace`, `ChangelogSettings.is_enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.section_map`, `ChangelogSettings.approval_required`, `ChangelogSettings.approvers`, `ChangelogSettings.feedback_project`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.widget_key` (`pcw_` + 32 hex), `ChangelogSettings.widget_identity_secret` (server-only, see research D8), `ChangelogSettings.updated_at`; `Audience.workspace`, `Audience.key`, `Audience.display_name`, with `UNIQUE (workspace, key)`; `Subscriber.workspace`, `Subscriber.email`, `Subscriber.confirmed_at`, `Subscriber.confirmation_token_hash`, `Subscriber.confirmation_expires_at`, `Subscriber.unsubscribe_token_hash`, `Subscriber.unsubscribed_at`, with `UNIQUE (workspace, email)`; `Reaction.release`, `Reaction.entry_key`, `Reaction.reader_key`, `Reaction.emoji`, `Reaction.created_at`, `Reaction.updated_at`, with `UNIQUE (release, entry_key, reader_key)`
- [X] T010 [P] Add the release-note fields to the existing `Issue` model in apps/api/plane/db/models/issue.py: `Issue.release_note_html`, `Issue.release_note_stripped`, `Issue.release_note_updated_at`, `Issue.release_note_updated_by` (per `data-model.md`, Issue section; follow the `description_html` / `description_stripped` pattern)
- [X] T011 Register the new models in apps/api/plane/db/models/__init__.py (after T007 to T010)
- [X] T012 Generate migration `0126_releases_changelog` with `uv run python manage.py makemigrations db -n releases_changelog` from apps/api. Commit the generated `apps/api/migrations_lockfile.txt` as written by the command; never hand-edit it (after T011)

### Pure rules (shared by page, feed, widget, email and publish)

- [X] T013 [P] Implement version parsing in apps/api/plane/utils/release/version.py: parse `^v?(\d+)\.(\d+)\.(\d+)$` into `Release.version_major`, `Release.version_minor`, `Release.version_patch`; derive `Release.is_patch` (patch > 0); compute the sort key (parsed by numeric parts, then unparsed after parsed by target date); build `Release.slug` (lowercase, `v` stripped, URL-safe) and the numeric suffix for `Release.duplicate_version` (FR-003, FR-020, research D15)
- [X] T014 [P] Unit tests for version parsing, sort order, patch detection, slugs and duplicates in apps/api/plane/tests/unit/release/test_version.py (covers `2027.04`, `v3.8.1`, 40-character limit on `Release.version`)
- [X] T015 [P] Implement section mapping in apps/api/plane/utils/release/sections.py: default map `feature` → `new`, `improvement` → `improved`, `bug` → `fixed`, unmapped → `other`; workspace section map from `ChangelogSettings.section_map`; default section titles for `ReleaseSection.title` and the default keys for `ReleaseSection.key` (FR-015)
- [X] T016 [P] Unit tests for section mapping, custom maps and unmapped labels in apps/api/plane/tests/unit/release/test_sections.py
- [X] T017 [P] Implement the audience filter in apps/api/plane/utils/release/audience.py: a section or item is included when it has no `Audience` tags, or at least one tag matches the reader's audience keys; a release-level audience gates the whole release. Anonymous readers pass an empty key set. Unknown keys match nothing (FR-031, FR-043, SC-008; `ReleaseSection.audiences`, `ReleaseItem.audiences`, `Audience.key`)
- [X] T018 [P] Unit tests for the audience filter covering anonymous, identified, unknown keys and gated releases in apps/api/plane/tests/unit/release/test_audience.py
- [X] T019 [P] Implement the draft builder in apps/api/plane/utils/release/draft.py: title plus the text of the first paragraph of the item's `Issue.description_html` (BeautifulSoup); never written to the note (FR-013, research D7)
- [X] T020 [P] Unit tests for the draft builder (empty description, no paragraph, multi-paragraph) in apps/api/plane/tests/unit/release/test_draft.py
- [X] T021 Implement the snapshot builder in apps/api/plane/utils/release/snapshot.py: build the `schema: 1` snapshot shape from `data-model.md` (release header incl. `Release.slug`, `Release.version_parts`, `Release.is_patch`, `Release.duplicate_version`, `Release.published_at`; sections with `ReleaseSection.intro` (max 500), `ReleaseSection.title`; items with `Issue.release_note_html` sanitized again with nh3; draft flag; audiences); keep `Release.snapshot` and `Release.snapshot_version` writes out of this module (after T013, T015, T017, T019)
- [X] T022 Unit tests for the snapshot builder (schema shape, nh3 re-sanitizing, `note_is_draft`, audience tags carried through) in apps/api/plane/tests/unit/release/test_snapshot.py

### Permissions and services

- [X] T023 [P] Implement permission classes in apps/api/plane/app/permissions/release.py: `releases` flag check (404 when `RELEASES_ENABLED` is off), workspace Member or Admin only (Guests get 403), owner / editor / workspace Admin edit rights, approver check (workspace Admins plus `ChangelogSettings.approvers`; an approver cannot approve a release they own), and a helper that limits search to projects where the user is a `ProjectMember` (FR-005, FR-011, FR-019, research D14)
- [X] T024 [P] Unit tests for the permission classes in apps/api/plane/tests/unit/release/test_permissions.py
- [X] T025 Implement the status transition service in apps/api/plane/app/services/release_service.py: the transition table from `data-model.md` (Status machine) enforced under `select_for_update` on the `Release` row, plus the `ReleaseActivity` writer for every action in FR-028. Covers only the state rules; the publish task and emails come later (after T007, T008)
- [X] T026 Unit tests for the transition table (every allowed and refused transition, including patch rules and invariants that editing notes keeps `approved` / `scheduled`) in apps/api/plane/tests/unit/release/test_transitions.py (after T025)

### URL wiring

- [X] T027 [P] Create the authenticated routes module apps/api/plane/app/urls/release.py and include it from apps/api/plane/app/urls/__init__.py (base `/api/workspaces/{workspace_slug}/releases/`, per contracts/workspace-releases-api.md)
- [X] T028 [P] Create the public routes module apps/api/plane/space/urls/changelog.py and include it from apps/api/plane/space/urls/__init__.py (base `/api/public/changelog/`, per contracts/public-changelog-api.md)

**Checkpoint**: Foundation ready. Models, migration, pure rules, permissions, transition service and URL modules exist. User stories can start.

---

## Phase 3: User Story 1 - Assemble a release across projects (Priority: P1) 🎯 MVP

**Goal**: A workspace Member creates a release, adds work items by search and by pasting up to 500 identifiers or links (including items from projects the user is not a member of), and invites editors.

**Independent Test**: As a workspace Member, create a release, add items from a project the user belongs to using search, then paste 46 identifiers (including items from projects the user does not belong to and two unknown identifiers). Verify 44 rows are added, the two unknown identifiers are listed for correction, and the release can be opened and edited.

### Tests for User Story 1

- [X] T029 [P] [US1] Contract tests for release create, list (filters, parsed-version ordering), retrieve, patch and delete, including 422 `version_too_long`, 403 for Guests and 404 with the flag off, in apps/api/plane/tests/contract/release/test_releases_crud.py
- [X] T030 [P] [US1] Unit tests for paste parsing (identifiers, links, whitespace, the 500-entry refusal with nothing added) in apps/api/plane/tests/unit/release/test_paste.py
- [X] T031 [P] [US1] Contract tests for search-add (project-member scoping), paste (partial success, unresolved entries not revealing inaccessible items), item removal (`item_removed` activity), editor invites and owner transfer in apps/api/plane/tests/contract/release/test_release_items_editors.py

### Implementation for User Story 1

- [X] T032 [P] [US1] Implement paste parsing in apps/api/plane/utils/release/paste.py: split on lines and whitespace, accept `PROJECT-SEQ` identifiers and work-item links, refuse more than 500 entries before any resolution (FR-006, US1 AC4)
- [X] T033 [P] [US1] Create release serializers in apps/api/plane/app/serializers/release.py: `Release.name` (max 255) and `Release.version` (max 40, refused above that), `Release.target_date`, read payloads with `version_parts`, `is_patch`, `duplicate_version`, `item_count`, and the caller's `can` flags
- [X] T034 [US1] Implement list and create in apps/api/plane/app/views/release/release.py: list with `status`, `project`, `owner`, `target_from`, `target_to` filters, ordered by parsed version then target date with cursor paging (max 100); create sets `Release.owner` to the creator and `Release.status` to `draft` (FR-001, FR-004, FR-008; after T033)
- [X] T035 [US1] Implement retrieve, patch (`name`, `version`, `target_date`; published releases refresh the snapshot header only, see T084) and delete (draft only) in apps/api/plane/app/views/release/release.py (after T034)
- [X] T036 [P] [US1] Implement the search picker endpoint `POST /releases/{id}/items/search-add/` in apps/api/plane/app/views/release/items.py, limited to projects where the caller is a `ProjectMember` (FR-005; after T023)
- [X] T037 [US1] Implement the paste endpoint `POST /releases/{id}/items/paste/` in apps/api/plane/app/views/release/items.py: resolve `Project.identifier` + `Issue.sequence_id` inside the workspace, resolve links to their item, add only items the caller can view, return `added`, `already_present` and `unresolved` without revealing inaccessible items, and let valid entries succeed alongside failing ones (FR-006; after T030, T032, T036)
- [X] T038 [US1] Implement `DELETE /releases/{id}/items/{issue_id}/` in apps/api/plane/app/views/release/items.py: remove the `ReleaseItem` before publish, write `item_removed` with the identifier, refuse for `published` and `archived` (FR-007, FR-028; after T037)
- [X] T039 [P] [US1] Implement editors and ownership in apps/api/plane/app/views/release/editors.py: `POST` and `DELETE /releases/{id}/editors/`, `POST /releases/{id}/owner/`, each restricted to the owner, targets must be workspace Members or Admins, every change written to `ReleaseActivity` (FR-004; `ReleaseEditor.user`)
- [X] T040 [US1] Wire every User Story 1 endpoint in apps/api/plane/app/urls/release.py (after T034 to T039)
- [X] T041 [P] [US1] Create the MobX stores for releases list, release editor and paste results in apps/web/store/release/ (register in the existing root store)
- [X] T042 [P] [US1] Build the release list with status, project, owner and target-date filters and parsed-version sort in apps/web/components/releases/release-list.tsx using `@makeplane/propel` primitives
- [X] T043 [P] [US1] Build the create-release modal (name, version with 40-character limit, target date) in apps/web/components/releases/create-release-modal.tsx
- [X] T044 [P] [US1] Build the item search picker limited to the user's projects in apps/web/components/releases/item-search-picker.tsx
- [X] T045 [P] [US1] Build the paste dialog that shows added, already-present and unresolved entries (with the 500-entry limit message) in apps/web/components/releases/paste-items-dialog.tsx
- [X] T046 [US1] Add the releases routes (list and release editor shell) in apps/web/app/routes, with the Releases navigation entry hidden when the `releases` flag is off and hidden from Guests (FR-011, research D1; after T041 to T045)
- [X] T047 [US1] Add editor invite, remove and owner-transfer controls to the release editor in apps/web/components/releases/ (after T046)
- [X] T048 [P] [US1] Unit tests for the release store's paste-result handling (added, unresolved, limit message) using the app's existing test framework in apps/web/store/release/ (after T041)

**Checkpoint**: User Story 1 is fully functional and testable on its own: create a release, add items by search and paste, manage editors.

---

## Phase 4: User Story 2 - Write and polish release notes (Priority: P1)

**Goal**: Every work item has a Release note (2,000 characters, with conflict detection). Release rows show a labelled draft when the note is empty. Editors can write notes for items from inside a release, group items by section and add images.

**Independent Test**: Add an item with no Release note to a release; verify its row shows a draft labelled "Draft from work item" built from the title and first paragraph. Edit the note from the release editor as a user who is not a member of the item's project; verify the change is visible on the work item and in its activity.

### Tests for User Story 2

- [X] T049 [P] [US2] Contract tests for the work-item note `GET` and `PUT` (409 `note_conflict` with `current`, 422 `note_too_long`, non-project-member editor write from the release editor allowed) in apps/api/plane/tests/contract/release/test_release_notes.py
- [X] T050 [P] [US2] Unit tests for note sanitizing (nh3 allowlist, `img src` limited to http/https) and the 2,000-character plain-text check in apps/api/plane/tests/unit/release/test_release_note_rules.py
- [X] T051 [P] [US2] Contract tests for the release items list (grouped by section, draft returned but not stored), item PATCH (section, position, audiences without approval reset), section intro and title edits and section reorder in apps/api/plane/tests/contract/release/test_release_items_sections.py

### Implementation for User Story 2

- [X] T052 [US2] Implement the note write service in apps/api/plane/app/services/release_note_service.py: sanitize with nh3, check the plain-text length (`Issue.release_note_stripped`, max 2,000), compare `Issue.release_note_updated_at` to the client's `expected_updated_at` for conflicts, set `Issue.release_note_updated_by`, and write to the work item's activity (FR-012, FR-014; research D6; after T010)
- [X] T053 [P] [US2] Implement `GET` and `PUT /projects/{project_id}/issues/{issue_id}/release-note/` in apps/api/plane/app/views/release/issue_note.py, allowed for anyone who can view or edit the work item (after T052)
- [X] T054 [US2] Implement the grouped items list `GET /releases/{id}/items/` in apps/api/plane/app/views/release/items.py: section grouping via sections.py and `ChangelogSettings.section_map`, note or draft per item via draft.py (draft not stored), state, assignees and labels (FR-013, FR-015; after T038)
- [X] T055 [US2] Implement `POST /releases/{id}/items/{issue_id}/note/` in apps/api/plane/app/views/release/items.py: editors and owners write any item's note regardless of project membership, the note saves on the work item, `note_edited` is recorded in `ReleaseActivity` (FR-014, FR-021; after T052, T054)
- [X] T056 [US2] Implement `PATCH /releases/{id}/items/{issue_id}/` in apps/api/plane/app/views/release/items.py: move section, set `ReleaseItem.position`, record `section_changed`, never reset approval (FR-016, FR-021; after T055)
- [X] T057 [P] [US2] Implement sections in apps/api/plane/app/views/release/sections.py: `GET /releases/{id}/sections/`, `PATCH /releases/{id}/sections/{key}/` for `ReleaseSection.intro` (max 500), `ReleaseSection.title` (max 100), and `ReleaseSection.audiences`, and `POST /releases/{id}/sections/reorder/` writing `ReleaseSection.position` (FR-016)
- [X] T058 [US2] Wire the User Story 2 routes in apps/api/plane/app/urls/release.py (after T053, T055 to T057)
- [X] T059 [P] [US2] Add the Release note editor below the description in the work item detail and peek views, with `@plane/editor` and the 2,000-character limit message (FR-012) in apps/web (locate the existing description section in the work item detail and peek components and reuse its layout)
- [X] T060 [P] [US2] Build the release item row in apps/web/components/releases/release-item-row.tsx: identifier, title, state, assignees, labels, note, and the "Draft from work item" label when the note is empty (FR-013)
- [ ] T061 [US2] Add release-editor note editing with the 409 conflict message (shows the other change) and the release-activity link in apps/web/components/releases/ (after T060)
- [ ] T062 [US2] Add drag-to-section, reorder and section-intro editing in the release editor, using the existing drag-and-drop utility in apps/web (FR-016; after T060)
- [ ] T063 [US2] Add image upload, paste-from-clipboard and paste-image-link support to the release-note editor using the existing file asset upload (FR-017, US2 AC8; after T059)

**Checkpoint**: User Stories 1 and 2 work: release assembly, drafts, note editing across projects, sections and images.

---

## Phase 5: User Story 3 - Review, approve and publish on schedule (Priority: P1)

**Goal**: Review and approval, immediate or scheduled publishing, patch rules, idempotent publish, and the `release.published` event.

**Independent Test**: With approval required, submit a minor release, have an approver approve it, schedule it for two minutes ahead in a named time zone, edit a note while it is scheduled, and confirm the release is publicly visible only from the scheduled minute and the approval remains.

### Tests for User Story 3

- [X] T064 [P] [US3] Contract tests for submit, approve, send-back, publish (202), schedule and unschedule: 403 `cannot_approve_own_release`, 409 `requires_approval`, 422 `no_items` and `no_text`, 422 `publish_at_required`, repeated calls return 200 without a second activity entry, in apps/api/plane/tests/contract/release/test_release_review_publish.py
- [X] T065 [P] [US3] Unit tests for publish idempotency: a second run, and concurrent scheduler runs, produce one `Release.snapshot_version` increment, one webhook enqueue and one email fan-out, in apps/api/plane/tests/unit/bg_tasks/test_release_publish.py
- [X] T066 [P] [US3] Unit tests for the scheduler: only `scheduled` releases with `publish_at <= now` are selected, `skip_locked` is used, and the interval comes from `RELEASES_SCHEDULER_INTERVAL_SECONDS`, in apps/api/plane/tests/unit/bg_tasks/test_release_schedule.py
- [X] T067 [P] [US3] Unit tests for the `release.published` payload (stable `event_id` `{release_id}:{snapshot_version}`, no note bodies or audience-restricted content) in apps/api/plane/tests/unit/bg_tasks/test_release_webhook.py

### Implementation for User Story 3

- [X] T068 [US3] Extend the transition service in apps/api/plane/app/services/release_service.py: submit (approval required, not patch), approve (not owner), send back (comment required), publish-now rules (from `approved`; from `draft` for patch or approval off), schedule (`Release.publish_at`, `Release.publish_timezone`), unschedule (to `approved`, or `draft` for patch), editing notes keeps `approved` and `scheduled` (FR-019 to FR-024; after T025)
- [X] T069 [US3] Implement submit, approve, send-back, publish (202), schedule and unschedule endpoints in apps/api/plane/app/views/release/review.py, idempotent by status (after T068)
- [X] T070 [US3] Implement the publish task in apps/api/plane/bgtasks/release_publish_task.py as `publish_release(release_id, actor_id)`: row lock, refusals for no items and no text (FR-027), image step as a no-op hook (replaced in T129), build the snapshot with snapshot.py, then one transaction that writes `Release.snapshot`, increments `Release.snapshot_version`, sets `Release.status` to `published`, `Release.published_at` and `Release.published_by`, and writes the activity entry; after commit, enqueue the subscriber fan-out (T100) and the webhook (T073) (FR-025, FR-026; after T021, T068)
- [X] T071 [P] [US3] Implement the scheduler task in apps/api/plane/bgtasks/release_schedule_task.py as `publish_due_releases`: select `scheduled` releases with `publish_at <= now()` using `select_for_update(skip_locked=True)` and publish each through `publish_release` (FR-023, research D3)
- [X] T072 [US3] Register the beat entry in apps/api/plane/celery.py: `schedule(run_every=timedelta(seconds=RELEASES_SCHEDULER_INTERVAL_SECONDS))` for `publish_due_releases` (after T071, T001)
- [X] T073 [P] [US3] Implement the `release.published` webhook task in apps/api/plane/bgtasks/release_webhook_task.py, sent through the existing `webhook_send_task` with `event_id` `{release_id}:{snapshot_version}` (contracts/publish-webhook-and-email.md; FR-025)
- [X] T074 [P] [US3] Implement activity and publish-log reads in apps/api/plane/app/views/release/activity.py: `GET /releases/{id}/activity/` (newest first) and `GET /releases/{id}/publish-log/` (FR-028, FR-029, SC-011)
- [X] T075 [US3] Wire the User Story 3 routes in apps/api/plane/app/urls/release.py (after T069, T074)
- [X] T076 [P] [US3] Build the review panel (submit, approve, send back with a required comment, owner-visible comments) in apps/web/components/releases/review-panel.tsx
- [X] T077 [P] [US3] Build the publish and schedule dialog (publish now, or date, time and IANA time zone; unschedule) in apps/web/components/releases/publish-dialog.tsx
- [X] T078 [P] [US3] Build the activity and publish-log tabs in apps/web/components/releases/activity-and-publish-log.tsx
- [X] T079 [US3] Add the review and publish actions to the release store in apps/web/store/release/ (after T041, T076 to T078)

**Checkpoint**: User Stories 1 to 3 work: approval gate, immediate and scheduled publishing, idempotent publish, activity and webhook.

---

## Phase 6: User Story 4 - Public changelog page and feed (Priority: P2)

**Goal**: Anonymous readers see the changelog page, release pages and an RSS 2.0 feed built from snapshots. Signed-in workspace Members and Admins see unpublished releases with a Preview ribbon, without public caching.

**Independent Test**: Publish one release, schedule another, and keep one in `draft`. Anonymous readers see the published release only; the feed lists the scheduled release at its publish time; a signed-in workspace Member sees the draft with a "Preview" ribbon; archiving the published release makes its page return not found and removes it from the page and feed.

### Tests for User Story 4

- [X] T080 [P] [US4] Contract tests for the public page and release endpoints: unpublished and archived releases return 404 to anonymous readers and non-members; a Member sees a preview with `Cache-Control: private, no-store`; anonymous responses carry `s-maxage=300, stale-while-revalidate=60` and an `ETag`; changelog off returns 404, in apps/api/plane/tests/contract/release/test_public_changelog.py
- [X] T081 [P] [US4] Unit tests for the feed builder (valid RSS 2.0, last 50 releases, full HTML in `content:encoded`, scheduled item with `pubDate` = `publish_at` and an empty body before publish) in apps/api/plane/tests/unit/release/test_feed.py
- [X] T082 [P] [US4] Contract tests for archive (`published` → `archived`, page and feed drop it) and for a name or version edit of a published release (snapshot header refreshed, no email enqueued) in apps/api/plane/tests/contract/release/test_archive_and_header.py

### Implementation for User Story 4

- [X] T083 [US4] Add archive and the published-header refresh to apps/api/plane/app/services/release_service.py: archive sets `Release.archived_at`; a name or version edit of a published release refreshes only the snapshot header (FR-009, FR-010; after T068)
- [X] T084 [US4] Make `PATCH /releases/{id}/` in apps/api/plane/app/views/release/release.py call the header refresh for published releases (after T035, T083); add `POST /releases/{id}/archive/` in apps/api/plane/app/views/release/review.py (after T069)
- [X] T085 [P] [US4] Implement the RSS 2.0 feed builder in apps/api/plane/utils/release/feed.py (new helper, not listed in plan.md): last 50 releases, full HTML notes, scheduled releases with `publish_at` as `pubDate` and no body before publish (FR-032; after T021)
- [X] T086 [P] [US4] Create public serializers in apps/api/plane/space/serializer/changelog.py for branding (`ChangelogSettings.title`, `ChangelogSettings.logo`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`), release summaries and sections
- [X] T087 [US4] Implement page, release detail and feed views in apps/api/plane/space/views/changelog.py: snapshot-only reads, audience filter via audience.py, changelog off → 404 (`ChangelogSettings.is_enabled`), and the Preview path for signed-in Members and Admins rendered live through snapshot.py with `preview: true` (FR-030 to FR-034; after T017, T021, T085, T086)
- [X] T088 [US4] Verify that the Space public API receives the session cookie for Preview (research D9, D14); record the result in research.md under "Items to verify in the tasks phase"
- [X] T089 [US4] Add the cache rules to apps/api/plane/space/views/changelog.py: `Cache-Control: public, s-maxage=300, stale-while-revalidate=60` and an `ETag` from (workspace, `Release.snapshot_version`, `ChangelogSettings.updated_at`); `private, no-store` for Preview (FR-035; after T087)
- [X] T090 [US4] Wire the page, release and feed routes in apps/api/plane/space/urls/changelog.py (after T087, T028)
- [X] T091 [P] [US4] Build the changelog page and release page in apps/space/app/[workspaceSlug]/changelog/ (page.tsx and `[version]` route), registered in apps/space/app/routes.ts, using the apps/space store pattern
- [X] T092 [P] [US4] Serve `feed.xml` through a resource route in apps/space/app/[workspaceSlug]/changelog/feed.xml that proxies the API feed with the cache headers from T089
- [X] T093 [P] [US4] Build the Preview ribbon component and the changelog store in apps/space/store/changelog/
- [X] T094 [US4] Return 404 from the Space changelog routes when the changelog is off or the `releases` flag is off (FR-030, US4 AC3; after T091, T092)

**Checkpoint**: Public changelog page, release pages and feed work for anonymous readers, with Preview for members.

---

## Phase 7: User Story 5 - Email updates to subscribers (Priority: P2)

**Goal**: Double opt-in subscriptions with 48-hour confirmation, one email per release per subscriber with public content only, batched sends and a one-click unsubscribe.

**Independent Test**: Subscribe with an address, confirm within 48 hours, publish a release that contains one audience-restricted section and one public section, and verify the email contains only the public section and an unsubscribe link that works in one click.

### Tests for User Story 5

- [X] T095 [P] [US5] Contract tests for subscribe (always 202), confirm (within 48 hours, 410 `expired` with `resend`, 404 `invalid_token`), unsubscribe GET and POST (idempotent) and 429 rate limit, in apps/api/plane/tests/contract/release/test_subscriptions.py
- [X] T096 [P] [US5] Unit tests for the release email (public-only content, `List-Unsubscribe` and `List-Unsubscribe-Post` headers), batches of 100, and the `ReleaseEmailDelivery` ledger preventing a second send for the same `snapshot_version`, in apps/api/plane/tests/unit/bg_tasks/test_release_email.py

### Implementation for User Story 5

- [X] T097 [P] [US5] Implement the subscriber service in apps/api/plane/app/services/release_subscriber_service.py: normalize `Subscriber.email`, random confirmation and unsubscribe tokens stored as SHA-256 (`Subscriber.confirmation_token_hash`, `Subscriber.unsubscribe_token_hash`), `Subscriber.confirmation_expires_at` 48 hours after issue, idempotent unsubscribe (`Subscriber.unsubscribed_at`), and the same response for known and unknown addresses (FR-036, research D12)
- [X] T098 [P] [US5] Implement subscription endpoints in apps/api/plane/space/views/changelog_subscribers.py: subscribe, confirm, unsubscribe GET and POST, with the existing DRF throttle pattern for 429 (after T097)
- [X] T099 [P] [US5] Add the confirmation and release email templates under apps/api/templates/emails/releases/ (HTML and plain-text alternative); release template includes the release link and one-click unsubscribe (contracts/publish-webhook-and-email.md)
- [X] T100 [US5] Implement the email tasks in apps/api/plane/bgtasks/release_email_task.py: confirmation send, fan-out in batches of 100 to confirmed, non-unsubscribed subscribers, `ReleaseEmailDelivery` written before each send, public-only content through audience.py, `List-Unsubscribe` headers, per-batch retry (FR-037, FR-038, research D13; after T097, T099)
- [X] T101 [US5] Enqueue the email fan-out after commit inside apps/api/plane/bgtasks/release_publish_task.py (after T070, T100)
- [X] T102 [US5] Wire the subscription routes in apps/api/plane/space/urls/changelog.py (after T098, T090)
- [X] T103 [P] [US5] Build the subscribe form on the changelog page and the confirm and unsubscribe pages in apps/space/app/[workspaceSlug]/changelog/ (after T091)

**Checkpoint**: Subscribers receive one public-only email per release, with working one-click unsubscribe.

---

## Phase 8: User Story 6 - In-app "What's new" widget for identified readers (Priority: P2)

**Goal**: An embeddable widget with a badge and a panel of the latest 20 entries, audience-targeted through signed identity tokens, plus one reaction per identified reader per entry.

**Independent Test**: Publish a release with a section targeted to audience `enterprise` and a public section. Load the widget as an anonymous reader, as a reader identified with `enterprise`, and as a reader identified with no audiences. Verify each sees the expected entries and that a reaction is counted once per reader per entry.

### Tests for User Story 6

- [X] T104 [P] [US6] Unit tests for identity verification in apps/api/plane/tests/unit/release/test_identity.py: expired, bad signature, `iat` older than 24 hours, malformed, rotated secret, `exp` more than 24 hours after `iat`, and unknown audience keys ignored (FR-042; research D8)
- [X] T105 [P] [US6] Unit tests for widget key format and rotation: `pcw_` + 32 hex, and the old key refused immediately after regeneration, in apps/api/plane/tests/unit/release/test_widget_key.py
- [X] T106 [P] [US6] Contract tests for the widget entries endpoint: invalid or old key 401, latest 20 only, anonymous sees untargeted only, identified sees targeted plus untargeted, Preview with `private, no-store`, per-audience cache keys (SC-008), in apps/api/plane/tests/contract/release/test_widget.py
- [X] T107 [P] [US6] Contract and concurrency tests for reactions: 401 `identity_required` for anonymous readers, one row per reader per entry under two concurrent PUTs, a different emoji replaces the existing one, DELETE removes it, in apps/api/plane/tests/contract/release/test_reactions.py

### Implementation for User Story 6

- [X] T108 [P] [US6] Implement identity and widget key helpers in apps/api/plane/utils/release/identity.py: HS256 verification with PyJWT against `ChangelogSettings.widget_identity_secret` (not the widget key, research D8), claim checks for `sub`, `email`, `name`, `aud_keys`, `iat` (max 24 hours old) and `exp`, and the `pcw_` + `secrets.token_hex(16)` generator for `ChangelogSettings.widget_key`
- [X] T109 [US6] Implement the admin widget endpoints in apps/api/plane/app/views/release/widget_settings.py: `GET /changelog/widget/snippet/` (script location, workspace slug, `ChangelogSettings.widget_key`) and `POST /changelog/widget/regenerate-key/` (replaces the key and the secret together, returns them once; the read endpoints never return `ChangelogSettings.widget_identity_secret`) (FR-039, FR-040; admin only)
- [X] T110 [US6] Wire the widget settings routes in apps/api/plane/app/urls/release.py (after T058, T109)
- [X] T111 [P] [US6] Implement the widget entries endpoint in apps/api/plane/space/views/changelog_widget.py: key check against the current `ChangelogSettings.widget_key`, latest 20 entries, audience filter via audience.py, `unread_count` for identified readers, Preview for signed-in members, cache keys that include the audience set (FR-041, FR-043, research D9; after T108)
- [X] T112 [US6] Implement reactions `PUT` and `DELETE /api/public/changelog/widget/entries/{entry_key}/reaction/` in apps/api/plane/space/views/changelog_widget.py using `get_or_create` against `Reaction` (`Reaction.emoji` max 32; unique constraint) (FR-044, research D10; after T111)
- [X] T113 [US6] Wire widget routes in apps/api/plane/space/urls/changelog.py (after T111, T112, T102)
- [X] T114 [US6] Build the static widget script apps/space/public/widget/widget.js: async load, "What's new" badge with `unread_count`, panel with the latest 20 entries, `window.PlaneChangelog.identify`, anonymous unread state in `localStorage`, reactions, calls only the Plane public host, reads no other cookies or storage keys (contracts/widget-api.md, FR-041)
- [X] T115 [P] [US6] Build the Settings → Changelog → Widget tab in apps/web (snippet display, admin-only regenerate-key with the secret shown once, read-only for non-admins; FR-039, FR-040, FR-048)

**Checkpoint**: Widget works for anonymous and identified readers with audience targeting, reactions and key rotation.

---

## Phase 9: User Story 7 - Feedback from the widget (Priority: P3)

**Goal**: An identified reader sends feedback on an entry that becomes an intake item in the configured feedback project.

**Independent Test**: As an identified reader, send feedback on an entry; verify an intake item is created in the configured feedback project with the expected title, the reader's name and email, and a link to the release. As an anonymous reader, verify the feedback option is not offered.

### Tests for User Story 7

- [X] T116 [P] [US7] Contract tests for the feedback endpoint: 401 `identity_required` for anonymous readers, 503 `feedback_unavailable` with nothing created when no feedback project is set, 201 with the intake item created, in apps/api/plane/tests/contract/release/test_feedback.py
- [X] T117 [P] [US7] Unit tests for the intake mapping (title `Feedback on <release> — <entry>`, reader email in `IntakeIssue.source_email`, `IntakeIssue.external_source` set, name and release link in the description) in apps/api/plane/tests/unit/release/test_feedback_mapping.py

### Implementation for User Story 7

- [X] T118 [US7] Implement the feedback service in apps/api/plane/app/services/release_feedback_service.py: create the `Issue` in `ChangelogSettings.feedback_project` through its `Intake` and an `IntakeIssue`. Plan mapping per research D11 and the `IntakeIssue` fields in apps/api/plane/db/models/intake.py: the email goes to `IntakeIssue.source_email`; the name and the release link go in the description, because `IntakeIssue` has no requester name field; `IntakeIssue.external_source` is set to a releases-changelog value. Follow the existing intake creation path (FR-045)
- [X] T119 [US7] Add `POST /api/public/changelog/widget/entries/{entry_key}/feedback/` to apps/api/plane/space/views/changelog_widget.py (identified only; `release_id`, `message` required with a 2,000-character limit; 503 when unset) (after T112, T118)
- [X] T120 [US7] Add the feedback action for identified readers to apps/space/public/widget/widget.js, hidden for anonymous readers, showing the unavailable message on 503 (after T114, T119)

**Checkpoint**: Identified readers can send feedback; the product team triages it as intake.

---

## Phase 10: User Story 8 - Audiences and workspace administration (Priority: P3)

**Goal**: Workspace admins manage the whole changelog from one settings area: on/off, branding, section map, approvers, approval requirement, feedback project, audiences and internal image hosts. Owners and editors target releases, sections and items to audiences.

**Independent Test**: As a workspace admin, define audiences `enterprise` and `beta`, target one section to `enterprise`, and confirm that a Member who is not an admin cannot change the audience list or the widget key.

### Tests for User Story 8

- [X] T121 [P] [US8] Contract tests for the settings and audiences endpoints: non-admins get 403 for settings, widget key, audiences, approvers and image hosts; admins get 200; `Audience.key` is unique per workspace; `ChangelogSettings.widget_identity_secret` is never returned by GET, in apps/api/plane/tests/contract/release/test_changelog_settings.py
- [X] T122 [P] [US8] Unit tests for settings validation: `section_map` values, `internal_image_hosts` as host names or CIDR ranges (FR-049), `feedback_project` must belong to the workspace, in apps/api/plane/tests/unit/release/test_settings_validation.py

### Implementation for User Story 8

- [X] T123 [US8] Implement settings read and update in apps/api/plane/app/views/release/changelog_settings.py: `GET` and `PATCH /api/workspaces/{workspace_slug}/changelog/settings/` for `ChangelogSettings.is_enabled`, `title`, `logo`, `accent_color`, `back_link_url`, `section_map`, `approval_required` (default on), `approvers`, `feedback_project`, `internal_image_hosts`; admin only (FR-018, FR-030, FR-048)
- [X] T124 [P] [US8] Implement audiences in apps/api/plane/app/views/release/audiences.py: `GET`, `POST`, `PATCH /audiences/{key}/` and `DELETE /audiences/{key}/`; `Audience.key` is a lowercase slug, unique per workspace; `Audience.display_name` (FR-046; admin only)
- [X] T125 [P] [US8] Implement the validators in apps/api/plane/app/serializers/changelog.py for `ChangelogSettings.section_map`, `ChangelogSettings.internal_image_hosts` (host names or CIDR ranges) and `ChangelogSettings.feedback_project` (same workspace) (FR-049)
- [X] T126 [US8] Extend `PATCH /releases/{id}/` in apps/api/plane/app/views/release/release.py to accept audience targeting for the release (owners and editors only), and add targeting to item and section endpoints (FR-047; after T035, T056, T057)
- [X] T127 [US8] Wire the settings and audiences routes in apps/api/plane/app/urls/release.py (after T110, T123, T124)
- [X] T128 [P] [US8] Build the Settings → Changelog general page in apps/web (on/off, title, logo, accent colour, back link, "Require approval" toggle, approvers picker, feedback project picker, internal image hosts), visible to admins only (FR-048)
- [X] T129 [P] [US8] Build the section map editor and the audiences page in apps/web/components/releases/ (admin only)
- [ ] T130 [P] [US8] Build the audience picker used for release, section and item targeting in apps/web/components/releases/audience-picker.tsx and wire it into the release editor (after T062)

**Checkpoint**: Admins control the whole changelog; owners and editors target content to audiences.

---

## Phase 11: User Story 9 - Images from internal and third-party hosts (Priority: P2)

**Goal**: On publish, images in the snapshot that are not yet stored by the product are copied into product storage and served from there. Failed copies keep the original address and are recorded in the publish log.

**Independent Test**: Include one image from a public third-party link that redirects, one from a private address listed as an internal image host, and one from an unreachable host. Publish, then verify the first two render from the product's address, the third keeps its original address, and the publish log shows the URL, status code and beginning of the response for the failed one.

### Tests for User Story 9

- [X] T131 [P] [US9] Unit tests for image copying in apps/api/plane/tests/unit/release/test_images.py: at most 5 redirects, refusal above `RELEASES_IMAGE_MAX_BYTES` (10 MB), 30-second timeout, blocked private address unless listed in `ChangelogSettings.internal_image_hosts`, any content type accepted, an already-copied `ReleaseImage` is not fetched again
- [X] T132 [P] [US9] Contract tests for the publish log (failed copies show `image_url`, `status_code` and `body_excerpt` of at most 200 bytes) and the public image endpoint (stored content type, `s-maxage=86400`), in apps/api/plane/tests/contract/release/test_images_publish.py

### Implementation for User Story 9

- [X] T133 [US9] Implement image copying in apps/api/plane/utils/release/images.py: `pinned_fetch_following_redirects` from `plane/utils/url_security.py` (its default `max_redirects=5` matches FR-052; verified), `validate_url` with `allowed_hosts` set to `ChangelogSettings.internal_image_hosts`, `read_capped_body` at `RELEASES_IMAGE_MAX_BYTES` and 30 seconds, storage through the `django-storages` backend, a `ReleaseImage` row (`ReleaseImage.source_url`, `ReleaseImage.storage_key`, `ReleaseImage.content_type`, `ReleaseImage.byte_size`, unique per workspace), and a `ReleasePublishLog` row on failure (`ReleasePublishLog.image_url`, `ReleasePublishLog.status_code`, `ReleasePublishLog.body_excerpt`, `ReleasePublishLog.error`) (FR-051 to FR-053, research D5)
- [X] T134 [US9] Replace the no-op image step in apps/api/plane/bgtasks/release_publish_task.py with the image copy: rewrite image addresses in the snapshot to the served URL, keep the original address and log the failure when a copy fails, publish the note regardless (after T070, T133)
- [X] T135 [P] [US9] Implement the public image endpoint in apps/api/plane/space/views/changelog_images.py: `GET /api/public/changelog/{workspace_slug}/images/{image_id}/` returns the stored `ReleaseImage.content_type` with `s-maxage=86400`, and serves only images referenced by a published snapshot (contracts/public-changelog-api.md)
- [X] T136 [US9] Wire the image route in apps/api/plane/space/urls/changelog.py (after T113, T135)
- [X] T137 [P] [US9] Show failed-copy details (image address, status, first 200 bytes) in the publish log in apps/web/components/releases/activity-and-publish-log.tsx (after T078)

**Checkpoint**: Every image in a published release is served from the product, or its failure is visible in the publish log.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Translations, CDN behavior, the public API for automation, performance, security checks and final validation

- [X] T138 [P] Add the other locales for `packages/i18n/src/locales/<lang>/releases.json` using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check --ci` (AGENTS.md Translations)
- [ ] T139 Confirm with the CDN owners whether the CDN in front of Space can be purged on publish, edit and archive (research D9). If purge is available, call it from apps/api/plane/bgtasks/release_publish_task.py and apps/api/plane/app/services/release_service.py (archive); if not, record the five-minute visibility window in specs/001-releases-changelog/research.md (D9) and specs/001-releases-changelog/quickstart.md section 8
- [ ] T140 [P] Expose release creation and item addition through the public API for automation (FR-054), authenticated with the workspace API key and subject to the key user's permissions; add contract tests in apps/api/plane/tests/contract/release/test_public_api_key.py
- [X] T141 [P] Add query-count tests for the changelog page and widget entries in apps/api/plane/tests/contract/release/test_changelog_performance.py (SC-006, SC-007); measure latency against the production CDN in staging (FR-055), not the dev server
- [X] T142 [P] Add a cross-surface test that restricted content never appears on the page, feed, widget or email (SC-008) in apps/api/plane/tests/contract/release/test_audience_leak.py
- [X] T143 [P] Add a flag-off test: every release, changelog, widget and feedback route returns 404 with `RELEASES_ENABLED=0` (FR-050) in apps/api/plane/tests/contract/release/test_flag_off.py
- [X] T144 [P] Add a concurrency test for publish idempotency over 100 scheduled and manual publishes (SC-004) in apps/api/plane/tests/unit/bg_tasks/test_release_publish_concurrency.py
- [X] T145 Check `apps/api/migrations_lockfile.txt` against the migration graph, and confirm the `COPYRIGHT.txt` header on every new `.py`, `.ts` and `.tsx` file (COPYRIGHT_CHECK.md)
- [ ] T146 Run the backend suites from the repository root (`docker-compose-test.yml`, apps/api/plane/tests): `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit` and `pytest -m contract`
- [ ] T147 Run the frontend checks in apps/web and apps/space: `pnpm turbo run check:types --filter=web --filter=space`, `pnpm check:lint`, `pnpm fix:format`, then `pnpm check`
- [ ] T148 Walk through quickstart.md scenarios A to H and record the results in specs/001-releases-changelog/quickstart.md; record the outcomes of research.md "Items to verify in the tasks phase" (T088, T139)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 11)**: Depend on Foundational. US1 is the MVP. US2 and US3 depend on US1 for the release and item endpoints. US4 depends on US3 (snapshots and publish). US5 depends on US3 (publish fan-out). US6 depends on US4 (public API and snapshots). US7 depends on US6 (widget endpoints). US8 can start after Foundational but is needed by US3 (approvers), US6 (widget settings) and US9 (image hosts)
- **Polish (Phase N)**: Depends on the stories you ship

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency. MVP.
- **US2 (P1)**: After US1 (uses the release item endpoints)
- **US3 (P1)**: After US1 and US2 (publish reads notes and items)
- **US4 (P2)**: After US3 (reads snapshots written by publish)
- **US5 (P2)**: After US3 (publish fan-out) and US4 (public page links)
- **US6 (P2)**: After US4 (public API base) and US8 settings (widget key and secret)
- **US7 (P3)**: After US6 (widget endpoints)
- **US8 (P3)**: After Foundational; approvers are needed by US3 review checks, so start its settings endpoints early in practice
- **US9 (P2)**: After US3 (publish step) and US8 (`ChangelogSettings.internal_image_hosts`)

### Within Each User Story

- Tests first, and they must fail before implementation
- Models before services; services before endpoints; endpoints before web UI
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T003 to T006 in parallel
- Foundational: model files T009 and T010 in parallel with T007; pure helpers T013 to T020 in parallel; T023, T027, T028 in parallel
- Each story: test tasks in parallel; web components marked [P] in parallel; the backend view files marked [P] in parallel with each other

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T029 Contract tests for release CRUD in apps/api/plane/tests/contract/release/test_releases_crud.py"
Task: "T030 Unit tests for paste parsing in apps/api/plane/tests/unit/release/test_paste.py"
Task: "T031 Contract tests for search-add, paste, removal, editors in apps/api/plane/tests/contract/release/test_release_items_editors.py"

# Web components together, after the store exists:
Task: "T042 Release list in apps/web/components/releases/release-list.tsx"
Task: "T043 Create-release modal in apps/web/components/releases/create-release-modal.tsx"
Task: "T044 Item search picker in apps/web/components/releases/item-search-picker.tsx"
Task: "T045 Paste dialog in apps/web/components/releases/paste-items-dialog.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: test User Story 1 independently
5. Demo if ready

### Usable first release (all P1 stories)

1. Setup and Foundational
2. US1, then US2, then US3 (review, approval and scheduled publish), which gate anything customer-facing
3. Validate US1 to US3 together; the release is then usable inside the workspace, without the public surface

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 + US3 → workspace release management and publishing (P1)
3. US4 + US5 → public changelog, feed and email (P2)
4. US6 + US9 → widget and image copying (P2)
5. US7 + US8 → feedback and administration (P3)
6. Polish

---

## Notes

### Decisions made for this task list (no reviewer was available)

1. **Tests included.** AGENTS.md requires unit tests for every feature, and plan.md and quickstart.md call for pytest unit and contract tests. The template's "only if requested" rule was therefore not applied.
2. **Identity token signing (FR-042 vs research D8).** FR-042 says tokens are signed "with the widget key". The widget key is public in the embed snippet, so anyone could mint a token for any audience and read restricted entries (SC-008). The tasks follow research D8: a separate server-only `ChangelogSettings.widget_identity_secret`, shown once and rotated with the key. **The spec owner still needs to amend FR-042** before release.
3. **Feedback requester fields (research D11).** `IntakeIssue` has no requester name or email field. The email goes to `IntakeIssue.source_email`; the name and release link go in the issue description (T118).
4. **Redirect limit (research D5, open item).** Verified: `pinned_fetch_following_redirects` defaults to `max_redirects=5` in apps/api/plane/utils/url_security.py.
5. **Service-layer location.** plan.md names a "service layer" but no path. Services go in apps/api/plane/app/services/.
6. **Feed builder file.** `apps/api/plane/utils/release/feed.py` is added beyond the plan.md file list (T085).
7. **Publish image step.** US3 publishes with a no-op image step (T070); US9 replaces it (T134). This keeps US3 testable before US9.
8. **CDN purge (research D9, open item).** Not verified in the repository. Until T139 is done, the five-minute cache window (`s-maxage=300`) is accepted.
9. **Work-item activity for note edits.** T052 uses the existing work-item activity mechanism (FR-014). No new activity table is added.
10. **Implementation decisions (speckit-implement run).** Publish runs synchronously in the review view, so the 202 body carries the new version; the image copy runs outside the row lock, then the commit runs under the lock (max 3 rounds). Email fan-out and the `release.published` webhook are enqueued with `send_task` after commit. Unsubscribe tokens are derived from `SECRET_KEY` plus the subscriber id (only the SHA-256 is stored), so rotating `SECRET_KEY` invalidates old unsubscribe links. The widget unread count uses a client-supplied `since` timestamp, because the server keeps no read state. Feed: scheduled releases appear as title-only entries (FR-032); the 50-release cap applies before audience gating, so the feed can return fewer than 50 items. Page ordering reads live version columns; the public output reads the snapshot only.
11. **Known gaps, not implemented in this run.** T140 (public API key exposure) is not done. T061–T063 and T130 are partial: no drag-and-drop section reorder, no image upload in the release-note editor, no item-level audience picker. The `release.published` webhook goes to every active workspace webhook (no per-webhook event subscription exists); the stable `event_id` is in the body, and only the `X-Plane-Delivery` header is random per attempt. T139 (CDN purge) is not verified; the five-minute `s-maxage` window stands. T146 to T148: backend suites for the release modules were run locally against Postgres and Valkey containers (not the full docker stack); the quickstart walk-through was not run against a live stack.

### Format and citation checks

- Every task uses `- [ ] Txxx [P?] [USn?] Description` with a file path or explicit repository location.
- Setup, Foundational and Polish tasks carry no story label; all story-phase tasks carry one.
- Each constrained field in `data-model.md` is cited by its exact `Entity.field` in an implementing task: `Release.*` and `ReleaseEditor`, `ReleaseSection`, `ReleaseItem` in T007; `ReleaseActivity`, `ReleasePublishLog`, `ReleaseImage`, `ReleaseEmailDelivery` in T008; `ChangelogSettings`, `Audience`, `Subscriber`, `Reaction` in T009; `Issue.release_note_*` in T010 and T052; `ChangelogSettings` branding and section map in T086, T123 and T125; `Subscriber` fields in T097; `ReleaseImage` and `ReleasePublishLog` in T133.
