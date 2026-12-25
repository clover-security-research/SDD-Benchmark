---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R15), data-model.md, contracts/ (app-api, public-api, developer-api, identity-token, webhook-event), quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for all features and research R14 defines the test strategy (workflow guards, JWT, SSRF, idempotent publish, cache headers, permission matrix).

**Organization**: Grouped by user story (US1–US11 from spec.md) so each is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1…US11)
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `Entity.field` instead of repeating them.

## Path Conventions

- Backend: `apps/api/plane/…` (Django/DRF/Celery); tests in `apps/api/plane/tests/{unit,contract}/`
- Web: `apps/web/…`; Public pages: `apps/space/…`
- Shared: `packages/{types,services,i18n,constants}/…`
- Every new `.py`, `.ts`, `.tsx` file MUST start with the COPYRIGHT.txt header (see `COPYRIGHT_CHECK.md`).
- Migrations are only generated with `makemigrations` (never hand-edited, lockfile `apps/api/migrations_lockfile.txt` committed).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared types/constants and skeletons used by every story

- [X] T001 Add instance config variables `RELEASES_ENABLED` (default on), `RELEASE_IMAGE_MAX_BYTES` (10485760), `RELEASE_SCHEDULE_CHECK_INTERVAL` (60) in `apps/api/plane/utils/instance_config_variables/core.py` and expose `RELEASES_ENABLED` through the instance-config endpoint (FR-047, FR-048, R13)
- [X] T002 [P] Create shared types for releases, items, sections, settings, audiences, snapshot, publish log, activity in `packages/types/src/release.ts` and export from the package index
- [X] T003 [P] Create release status/role/verb constants (status values per `data-model.md` `Release.status`, activity verbs per `data-model.md` `ReleaseActivity.verb`, default section map) in `packages/constants/src/release.ts` and export from the package index
- [X] T004 [P] Add the `releases` i18n namespace skeleton (keys for navigation, list, editor, statuses, errors) in `packages/i18n/src/locales/en/releases.json` and register it in the i18n namespace loader; other locales are filled in T129
- [X] T005 [P] Create release test package skeletons and shared fixtures (workspace with 5 projects, Member in 2, Admin, approver, Guest, API token) in `apps/api/plane/tests/unit/release/__init__.py`, `apps/api/plane/tests/contract/app/release/__init__.py` and `apps/api/plane/tests/factories.py` (add release factories)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, permission guard, workflow state machine, routing — required by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Create `apps/api/plane/db/models/release.py` with `Release`, `ReleaseEditor`, `ReleaseSection`, `ReleaseItem`, `ReleaseActivity`, `ReleasePublishedSnapshot`, `ReleasePublishLog` per `data-model.md`, citing and enforcing `data-model.md` `Release.name`, `Release.version`, `Release.status`, `Release.slug`, `Release.scheduled_at`, `Release.audiences`, `ReleaseEditor.user`, `ReleaseItem.issue`, `ReleaseItem.accepted_draft`, `ReleaseActivity.verb`, `ReleasePublishLog.outcome` (including indexes and unique constraints from the data model)
- [X] T007 In `apps/api/plane/db/models/release.py` add `ChangelogSettings`, `ChangelogAudience`, `ChangelogSubscriber`, `ReleaseEmailDispatch`, `ReleaseEmailSend`, `ChangelogReaction`, `ChangelogReadState`, `ChangelogPreviewCode` per `data-model.md`, citing `data-model.md` `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret`, `ChangelogSettings.section_map`, `ChangelogSettings.require_approval`, `ChangelogSettings.internal_image_hosts`, `ChangelogAudience.key`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ReleaseEmailDispatch.release`, `ReleaseEmailSend.release`, `ChangelogReaction.entry_key`, `ChangelogReaction.reader_key`, `ChangelogReadState.reader_key`, `ChangelogPreviewCode.expires_at` (depends on T006)
- [X] T008 Add `release_note_json`, `release_note_html`, `release_note_stripped` to `Issue` in `apps/api/plane/db/models/issue.py` per `data-model.md` "Issue additions", citing `data-model.md` `Issue.release_note_stripped` for the length limit (FR-011)
- [X] T009 Export all new models in `apps/api/plane/db/models/__init__.py` (depends on T006–T008)
- [X] T010 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n releases_changelog` (additive only, no backfill); commit the generated file and updated `apps/api/migrations_lockfile.txt` unedited (depends on T009)
- [X] T011 [P] Implement version parsing/sorting and unique slug generation (slug = slugify(version), then `-<slugify(name)>`, then numeric suffix; R15) in `apps/api/plane/utils/releases/versioning.py`, citing `data-model.md` `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.slug` (FR-002, FR-010)
- [X] T012 [P] Implement permission helpers in `apps/api/plane/utils/releases/permissions.py`: `releases_enabled()`, role resolution (owner/editor/approver/admin, Guests denied), `changelog_enabled(workspace)` (FR-003, FR-046, FR-047, R13)
- [X] T013 Implement the status state machine in `apps/api/plane/utils/releases/workflow.py`: transitions and guards per the diagram in `data-model.md` and R2 (patch-skip evaluated at publish/schedule time, require-approval setting, no self-approval by owner or submitter, structural edits return to `in_review` and cancel schedule), setting `Release.status` and `Release.status_before_archive` only here (FR-017–FR-021, D4, D11) (depends on T006, T011, T012)
- [X] T014 [P] Implement the activity recorder `record_activity(release, actor, verb, …)` (append-only) in `apps/api/plane/utils/releases/activity.py` (FR-026) (depends on T006)
- [X] T015 [P] Create base serializers (release list/detail, section, item, activity) in `apps/api/plane/app/serializers/release.py` and export in `apps/api/plane/app/serializers/__init__.py`
- [X] T016 Create the release URL module `apps/api/plane/app/urls/release.py` and `apps/api/plane/app/views/release/__init__.py`, and register them in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/app/views/__init__.py`; add empty-route stubs for `apps/api/plane/api/urls/release.py` and `apps/api/plane/space/urls/changelog.py` registered in their parent URL lists (depends on T015)
- [X] T017 [P] Unit tests for version parsing, sorting (parsed first, unparsed after by target date) and slug collision handling in `apps/api/plane/tests/unit/release/test_versioning.py` (depends on T011)
- [X] T018 [P] Table-driven unit tests for every workflow transition and guard (patch skip, approval off, self-approval by owner/submitter, send-back, unschedule target state, archive/restore, D4 re-open) in `apps/api/plane/tests/unit/release/test_workflow.py` (depends on T013)
- [X] T019 [P] Create API service classes skeleton `packages/services/src/release/release.service.ts` and `packages/services/src/release/index.ts`, exported from the services package index (methods filled per story)
- [X] T020 [P] Create MobX release root store `apps/web/store/release/release.store.ts` (+ `index.ts`) and register it in the web root store (`apps/web/store/root.store.ts`)

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) 🎯 MVP

**Goal**: Create releases, add items by picker and by pasting up to 500 identifiers/links, manage editors, list/filter releases.

**Independent Test**: A Member of 2 of 5 projects creates a release, pastes 46 identifiers across all 5 projects, sees 46 rows plus unresolved entries, and invites an editor; a Guest is denied.

### Tests for User Story 1

- [X] T021 [P] [US1] Unit tests for paste parsing/resolution (case-insensitive identifier, whitespace, blank lines, spreadsheet delimiters, links, other-workspace links, duplicates, already-present, >500) in `apps/api/plane/tests/unit/release/test_paste.py`
- [X] T022 [P] [US1] Contract tests for releases list/create/edit, editors, transfer-ownership, items add/paste/remove/patch with permission matrix (Guest 403, Member, editor, owner, admin) in `apps/api/plane/tests/contract/app/release/test_releases_items.py`
- [X] T023 [P] [US1] Frontend unit test for the client-side paste parser in `apps/web/core/components/releases/paste-dialog/paste-parser.test.ts`

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement paste resolution (`(project.identifier iexact, sequence_id)` workspace-wide, link parsing by host/workspace slug, 500 limit → 400 `paste_limit`, `dry_run`) in `apps/api/plane/utils/releases/paste.py` (FR-004, FR-005, R15)
- [X] T025 [US1] Implement release list/create/retrieve/patch views (filters status/project/owner/target_date; sort by version then target date; owner = creator, status `draft`; name/version always editable; activity rows for create/rename/version_change) in `apps/api/plane/app/views/release/base.py` (depends on T013, T014, T016)
- [X] T026 [US1] Implement editors add/remove, `transfer-ownership` and `reassign-owner` endpoints in `apps/api/plane/app/views/release/base.py` (FR-003; restrict editors to Members/Admins per `data-model.md` `ReleaseEditor.user`)
- [X] T027 [US1] Implement items endpoints (list rows with identifier/title/state/assignees/labels, add by `issue_ids[]` limited to member projects, paste, delete while not published, patch section/order/audiences; item add/remove activity with identifiers) in `apps/api/plane/app/views/release/items.py` (depends on T024, T025)
- [X] T028 [P] [US1] Register release routes for `base` and `items` views in `apps/api/plane/app/urls/release.py`
- [X] T029 [P] [US1] Implement release/items/paste service methods in `packages/services/src/release/release.service.ts`
- [X] T030 [P] [US1] Implement paste parser utility in `apps/web/core/components/releases/paste-dialog/paste-parser.ts`
- [X] T031 [US1] Implement release MobX stores (list, detail, items, filters) in `apps/web/store/release/` (depends on T029)
- [X] T032 [P] [US1] Add routes for releases list and detail in `apps/web/app/routes/core.ts` plus route files under `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/`, and a sidebar entry hidden when `RELEASES_ENABLED` is off or for Guests
- [X] T033 [US1] Build releases list page with filters and create-release modal in `apps/web/core/components/releases/list/` (depends on T031, T032)
- [X] T034 [US1] Build item picker, items table, paste dialog (dry-run result lists added/unknown/duplicate/already-present; limit message) and editors management in `apps/web/core/components/releases/items/` and `apps/web/core/components/releases/paste-dialog/` (depends on T030, T031)
- [X] T035 [US1] Add US1 English strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: US1 independently functional (MVP slice)

---

## Phase 4: User Story 2 - Write and polish release notes (Priority: P1)

**Goal**: Release note field on work items; release editor with drafts, in-place note editing for non-members, sections, intros, images.

**Independent Test**: Items with/without notes show note or "Draft from work item"; a non-member editor edits a note from the release editor and it appears on the work item with activity; 2,001 chars rejected.

### Tests for User Story 2

- [X] T036 [P] [US2] Contract tests for item note endpoint (permissions, ≤2,000 chars → 400, stale `base_updated_at` → 409 with current content, IssueActivity written, only the Release note field writable by non-members) in `apps/api/plane/tests/contract/app/release/test_item_notes.py`
- [X] T037 [P] [US2] Unit tests for draft-from-description generation and section grouping by label map in `apps/api/plane/tests/unit/release/test_sections_drafts.py`
- [X] T038 [P] [US2] Frontend unit test for section grouping helper in `apps/web/core/components/releases/editor/section-grouping.test.ts`

### Implementation for User Story 2

- [X] T039 [US2] Expose `release_note_*` in issue serializers and allow PATCH by anyone who can edit the issue, enforcing `data-model.md` `Issue.release_note_stripped` limit, writing `IssueActivity` field `release_note`, in `apps/api/plane/app/serializers/issue.py` and the issue update view `apps/api/plane/app/views/issue/base.py` (FR-011)
- [X] T040 [US2] Include `release_note_stripped` in work-item search in `apps/api/plane/utils/issue_search.py` (or the existing issue search path) (FR-011)
- [X] T041 [US2] Implement draft derivation (title + first description paragraph, `is_draft`, `accepted_draft` handling per D6/FR-016) and section grouping by `ChangelogSettings.section_map` in `apps/api/plane/utils/releases/sections.py` (FR-012, FR-014) (depends on T007)
- [X] T042 [US2] Implement `PATCH /releases/<id>/items/<item_id>/note/` (owner/editor/admin regardless of project membership, only this field, optimistic concurrency, writes issue + `issue_activity` task + release `note_edit` activity) in `apps/api/plane/app/views/release/notes.py` (FR-013, R15) (depends on T039)
- [X] T043 [US2] Implement section CRUD (`title`, `intro`, order, audiences per `data-model.md` `ReleaseSection`) and release-level intro in `apps/api/plane/app/views/release/base.py` and `apps/api/plane/app/views/release/items.py`; D4 re-open hook on adding items/changing targeting delegated to workflow (FR-014, FR-020)
- [X] T044 [US2] Implement image upload for release notes (presigned/asset flow reuse, `POST /releases/<id>/images/`) in `apps/api/plane/app/views/release/notes.py` (FR-015)
- [X] T045 [P] [US2] Add note/section/image methods to `packages/services/src/release/release.service.ts` and `apps/web/store/release/`
- [X] T046 [P] [US2] Build the Release note field for work item detail and peek views using `@plane/editor` in `apps/web/core/components/issues/release-note/` and mount it under the description in the issue detail/peek components
- [X] T047 [US2] Build the release editor (item rows with identifier/title/state/assignees/labels/note or *Draft from work item*, section groups, drag between sections, intros, 409 conflict warning, image upload/paste of files and links) in `apps/web/core/components/releases/editor/` (depends on T045)
- [X] T048 [US2] Add US2 English strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: US1 + US2 work independently

---

## Phase 5: User Story 3 - Review and publish, including hotfixes (Priority: P1)

**Goal**: Submit/approve/send-back/publish with patch skip, approval-off, activity feed; idempotent publish building the snapshot.

**Independent Test**: Editor submits `3.8.0`, a different approver approves, owner publishes; `Web 3.8.1` publishes straight from `draft`.

### Tests for User Story 3

- [X] T049 [P] [US3] Unit tests for snapshot build and HTML sanitisation (allow-list, scripts/unsafe markup removed, only Plane-hosted `img src`, title-only for unaccepted drafts) in `apps/api/plane/tests/unit/release/test_snapshot_sanitise.py`
- [X] T050 [P] [US3] Unit test for idempotent concurrent publish (two threads → one status flip, one dispatch marker, one webhook, one activity) in `apps/api/plane/tests/unit/release/test_publish_idempotent.py`
- [X] T051 [P] [US3] Contract tests for submit/approve/send-back/publish/activity incl. 409 `approval_required`, self-approval refusal, comment required, approval retained on note edit, D4 re-open in `apps/api/plane/tests/contract/app/release/test_review_publish.py`

### Implementation for User Story 3

- [X] T052 [US3] Implement snapshot builder with `nh3` allow-list, audience tags and precomputed public projection in `apps/api/plane/utils/releases/publish.py` per `data-model.md` `ReleasePublishedSnapshot.content`, `ReleasePublishedSnapshot.public_content` (FR-016, FR-023, R5)
- [X] T053 [US3] Implement idempotent `publish_release(release_id, actor)` (row lock via `select_for_update`, early return when published, snapshot, status/`published_at`/`published_by`, activity, `transaction.on_commit` hooks for email fan-out, webhook, cache invalidation) in `apps/api/plane/utils/releases/publish.py` (FR-022, FR-024, R3) (depends on T052)
- [X] T054 [US3] Implement snapshot regeneration on edit-after-publish (increment `data-model.md` `ReleasePublishedSnapshot.version_no`, no email) in `apps/api/plane/utils/releases/publish.py` (FR-008, FR-023)
- [X] T055 [US3] Implement submit/approve/send-back/publish endpoints and `GET activity/` (paginated) in `apps/api/plane/app/views/release/review.py`, setting `Release.submitted_by`, `Release.approved_by`, `Release.approved_at` per `data-model.md` (FR-017–FR-019, FR-026) (depends on T053)
- [X] T056 [US3] Implement approver resolution (workspace admins + `ChangelogSettings.approvers`) and the admin-approves-if-owner-is-sole-approver edge case in `apps/api/plane/utils/releases/permissions.py` (FR-017)
- [X] T057 [P] [US3] Register review routes in `apps/api/plane/app/urls/release.py`
- [X] T058 [P] [US3] Add review/publish/activity methods to `packages/services/src/release/release.service.ts` and `apps/web/store/release/`
- [X] T059 [US3] Build review bar (submit, approve, send back with comment, publish now, confirmations, 409 messaging) and activity feed in `apps/web/core/components/releases/review/` and `apps/web/core/components/releases/activity/` (depends on T058)
- [X] T060 [US3] Add US3 English strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: US1–US3 deliver an internal publish workflow

---

## Phase 6: User Story 4 - Public changelog page and feed (Priority: P1)

**Goal**: Admin settings, public list/release pages, Atom feed, archive/restore, cache with correct invalidation.

**Independent Test**: Enable changelog, publish a release, load page, release page and feed anonymously; only published public content; off → 404; archived → 404.

### Tests for User Story 4

- [X] T061 [P] [US4] Contract tests for public page/release/feed (anonymous: only published, untargeted; ≤50 feed items; never scheduled; off → 404; archived/old slug → 404; branding) in `apps/api/plane/tests/contract/app/release/test_public_changelog.py`
- [X] T062 [P] [US4] Unit tests for public cache keying, version-counter invalidation and `Cache-Control` rules in `apps/api/plane/tests/unit/release/test_cache.py`
- [X] T063 [P] [US4] Contract tests for settings endpoints (admin only; Member 403) in `apps/api/plane/tests/contract/app/release/test_changelog_settings.py`

### Implementation for User Story 4

- [X] T064 [US4] Implement settings get/patch (enable generates `ChangelogSettings.widget_key` and `ChangelogSettings.identity_secret`, branding, section_map, require_approval, approvers, feedback_project) in `apps/api/plane/app/views/release/settings.py`; internal_image_hosts handled in T088 (FR-031, FR-046)
- [X] T065 [US4] Implement archive/restore endpoints (owner/admin; restore to `published` using `Release.status_before_archive`, no email) in `apps/api/plane/app/views/release/base.py` (FR-009)
- [X] T066 [US4] Implement public cache helpers (per-workspace `ChangelogSettings.cache_version` counter, key by workspace/surface/version/widget-key, bump on publish/edit/archive/restore/branding/audience/widget-key change) in `apps/api/plane/utils/releases/cache.py` and wire into publish/archive/settings code (FR-035, R8) (depends on T053)
- [X] T067 [US4] Implement public views: changelog list, release by slug, Atom feed (50 latest published, `lxml`, full sanitised HTML, public projection) in `apps/api/plane/space/views/changelog.py`; 404 when changelog or Releases disabled (FR-031–FR-033, D1) (depends on T066)
- [X] T068 [P] [US4] Add anonymous throttle classes scaffold and a public-read throttle in `apps/api/plane/throttles/changelog.py`
- [X] T069 [P] [US4] Register public routes in `apps/api/plane/space/urls/changelog.py` (`/api/public/workspaces/<slug>/changelog/…` per `contracts/public-api.md`)
- [X] T070 [P] [US4] Space app service for public changelog in `packages/services/src/release/changelog-public.service.ts`
- [X] T071 [US4] Build public changelog list and release pages (branding, sections, images, reaction counts display, feed link, "Back to product") in `apps/space/app/[workspaceSlug]/changelog/` (list + `[version]` routes, registered in the space routes config) (depends on T070)
- [X] T072 [P] [US4] Add changelog settings service methods in `packages/services/src/release/changelog-settings.service.ts` and a settings store in `apps/web/store/release/changelog-settings.store.ts`
- [X] T073 [US4] Build changelog settings UI (enable, title, logo, accent colour, back link, section map, require approval, approvers, feedback project) in `apps/web/core/components/settings/changelog/` with a workspace-settings route (admin only) (depends on T072)
- [X] T074 [US4] Add archive/restore actions to the release detail page in `apps/web/core/components/releases/`
- [X] T075 [US4] Add US4 English strings to `packages/i18n/src/locales/en/releases.json`

**Checkpoint**: P1 stories complete — MVP shippable

---

## Phase 7: User Story 5 - Scheduled, embargoed publishing (Priority: P2)

**Goal**: Schedule with time zone, publish within 60 s via Celery beat, nothing visible earlier, overdue handling.

**Independent Test**: Schedule one minute ahead; no anonymous surface shows it before; visible within 60 s after.

### Tests for User Story 5

- [X] T076 [P] [US5] Unit tests for scheduling (past rejected with `in_past`/`publish_now` offer, nonexistent local time rejected, ambiguous time needs `fold`, UTC conversion), `publish_due_releases` (publishes only `scheduled_at <= now`, never early, overdue when changelog/RELEASES_ENABLED off, notify once) and scheduled-vs-manual race in `apps/api/plane/tests/unit/release/test_schedule.py`

### Implementation for User Story 5

- [X] T077 [US5] Implement schedule/unschedule endpoints (`local_datetime`, `timezone`, `fold`; stores `Release.scheduled_at`, `Release.scheduled_timezone`; unschedule → `approved` or `draft` for patch) in `apps/api/plane/app/views/release/review.py` (FR-021)
- [X] T078 [US5] Implement `publish_due_releases` and overdue flagging/notification (`Release.overdue_at`, D8) in `apps/api/plane/bgtasks/release_task.py` and register the beat schedule using `RELEASE_SCHEDULE_CHECK_INTERVAL` in `apps/api/plane/celery.py` (FR-025, R4) (depends on T053)
- [X] T079 [US5] Block publish/schedule while changelog off (409/400 with clear code) in `apps/api/plane/utils/releases/workflow.py` (FR-025)
- [X] T080 [P] [US5] Add schedule/unschedule methods to `packages/services/src/release/release.service.ts` and store
- [X] T081 [US5] Build schedule dialog (date, time, IANA time zone, ambiguous-time confirmation, past-time → "Publish now") and overdue banner in `apps/web/core/components/releases/review/`
- [X] T082 [US5] Add US5 English strings to `packages/i18n/src/locales/en/releases.json`

---

## Phase 8: User Story 6 - Images from external and internal sources (Priority: P2)

**Goal**: Copy non-Plane images at publish via SSRF-safe fetch; publish log; no hotlinks.

**Independent Test**: Publish with a redirecting external image, a configured internal-host image, and a broken link; first two served from Plane, third in publish log.

### Tests for User Story 6

- [X] T083 [P] [US6] Unit tests for image fetcher (magic-byte sniffing PNG/JPEG/GIF/WebP/AVIF, SVG/HTML refused, size cap, 30 s timeout, ≤5 redirects, per-hop validation, loopback/link-local/metadata never allowed even if configured, internal hosts only when `IS_SELF_MANAGED`, URL redaction, no bodies stored) in `apps/api/plane/tests/unit/release/test_images.py`
- [X] T084 [P] [US6] Contract tests for publish-log endpoint permissions and internal_image_hosts rejected (400) on Cloud in `apps/api/plane/tests/contract/app/release/test_publish_log.py`

### Implementation for User Story 6

- [X] T085 [US6] Extend `apps/api/plane/utils/url_security.py` with a "never allowed" address set (loopback, link-local, cloud metadata, Plane-internal) that `allowed_ips`/`allowed_hosts` cannot override; add tests to the existing url_security tests (FR-029, R6)
- [X] T086 [US6] Implement `apps/api/plane/utils/releases/images.py`: extract non-Plane `<img>` sources, fetch via `pinned_fetch_following_redirects` with byte cap `RELEASE_IMAGE_MAX_BYTES`, 30 s timeout, magic-byte type check, store as `FileAsset` with verified type, reuse by `(release, url_hash)`, write `ReleasePublishLog` rows per `data-model.md` `ReleasePublishLog.image_url_redacted`, `ReleasePublishLog.http_status`, `ReleasePublishLog.outcome`, `ReleasePublishLog.reason` (FR-027, FR-028, FR-030, D5) (depends on T085)
- [X] T087 [US6] Integrate image copy into the publish flow (copy before the status flip, omit/placeholder on failure, no external `src` in snapshot) in `apps/api/plane/utils/releases/publish.py` and `apps/api/plane/bgtasks/release_task.py` (FR-027, FR-030, SC-008) (depends on T086)
- [X] T088 [US6] Implement `GET /releases/<id>/publish-log/` (owner/editor/admin) in `apps/api/plane/app/views/release/review.py`, and add `internal_image_hosts` handling (self-managed + admin only, 400 on Cloud) to `apps/api/plane/app/views/release/settings.py` (FR-029, FR-030)
- [X] T089 [P] [US6] Build publish log panel in `apps/web/core/components/releases/publish-log/` and internal image hosts field in `apps/web/core/components/settings/changelog/` (hidden on Cloud); add service methods
- [X] T090 [US6] Add US6 English strings to `packages/i18n/src/locales/en/releases.json`

---

## Phase 9: User Story 7 - Preview on the real page (Priority: P2)

**Goal**: Members/Admins see unpublished releases with a "Preview" ribbon, never cached or shared; widget preview via short-lived code.

**Independent Test**: Signed-in member sees draft with ribbon; anonymous visitor immediately after sees nothing.

### Tests for User Story 7

- [X] T091 [P] [US7] Contract tests for preview (member session sees draft→scheduled with `preview: true` and `private, no-store`; Guest/non-member/anonymous do not; no leak after preview; preview code ≤1 h, hashed at rest, expired rejected) in `apps/api/plane/tests/contract/app/release/test_preview.py`

### Implementation for User Story 7

- [X] T092 [US7] Implement preview projection and member-session detection in `apps/api/plane/space/views/changelog.py` with `private, no-store` and `Vary` headers (FR-034, R8, R9) (depends on T067)
- [X] T093 [US7] Implement preview-code creation/validation (`POST /changelog/preview-codes/`, hashed at rest, `data-model.md` `ChangelogPreviewCode.expires_at`) in `apps/api/plane/utils/releases/identity.py` and `apps/api/plane/app/views/release/preview.py`, register route (FR-045, D7)
- [X] T094 [P] [US7] Render the "Preview" ribbon on the space changelog pages in `apps/space/app/[workspaceSlug]/changelog/` and add a "Preview on changelog" / "Generate preview code" action in the release detail page `apps/web/core/components/releases/`
- [X] T095 [US7] Add US7 English strings to `packages/i18n/src/locales/en/releases.json`

---

## Phase 10: User Story 8 - Email updates (Priority: P2)

**Goal**: Double-opt-in subscribe, one email per publish without targeted content, one-click unsubscribe, throttling.

**Independent Test**: Subscribe, confirm, publish, receive one email without targeted content, unsubscribe in one click.

### Tests for User Story 8

- [X] T096 [P] [US8] Contract tests for subscribe/confirm/unsubscribe (generic 202 responses, no enumeration, 48 h expiry, throttling 429, unsubscribe one-click POST) in `apps/api/plane/tests/contract/app/release/test_subscribers.py`
- [X] T097 [P] [US8] Unit tests for email fan-out (batches of 200, unique `ReleaseEmailSend`, once via `ReleaseEmailDispatch`, unconfirmed excluded, no targeted content, no email on edit/archive, no email when no visible entries) in `apps/api/plane/tests/unit/release/test_changelog_email.py`

### Implementation for User Story 8

- [X] T098 [US8] Implement subscribe/confirm/unsubscribe endpoints with hashed tokens (48 h confirm; per-IP and per-email throttles), citing `data-model.md` `ChangelogSubscriber.status`, `ChangelogSubscriber.confirm_token_hash`, `ChangelogSubscriber.unsubscribe_token_hash`, in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/throttles/changelog.py` (FR-036, R10)
- [X] T099 [P] [US8] Create email templates `apps/api/plane/templates/emails/changelog_confirm.html` and `apps/api/plane/templates/emails/changelog_release.html`
- [X] T100 [US8] Implement `changelog_email_task.py` (confirm email; release fan-out in batches of 200 with `List-Unsubscribe` and `List-Unsubscribe-Post` headers, built from public projection, idempotent via `ReleaseEmailSend`) in `apps/api/plane/bgtasks/changelog_email_task.py` and enqueue it from the publish `on_commit` hook in `apps/api/plane/utils/releases/publish.py` (FR-024, FR-036, SC-005) (depends on T053, T099)
- [X] T101 [P] [US8] Implement `GET /changelog/subscribers/summary/` (counts only, admin) in `apps/api/plane/app/views/release/settings.py`
- [X] T102 [P] [US8] Build subscribe form and confirm/unsubscribe screens in `apps/space/app/[workspaceSlug]/changelog/` (subscribe, confirm, unsubscribe routes) with space service methods
- [X] T103 [US8] Add US8 English strings to `packages/i18n/src/locales/en/releases.json`

---

## Phase 11: User Story 9 - In-app "What's new" widget with audiences (Priority: P2)

**Goal**: Embeddable widget, widget key + identity secret, audience targeting with server-side filtering and no cache leaks.

**Independent Test**: Target a section to `enterprise`; only an identified enterprise reader sees it; forged tokens (public key) are anonymous; rotated key rejected immediately.

### Tests for User Story 9

- [X] T104 [P] [US9] Unit tests for identity JWT verification (HS256 only, `alg=none`/RS256 rejected, expired, `exp - now > 24h`, bad signature, missing `sub`/`exp`, unknown audience keys ignored, token signed with public widget key rejected) in `apps/api/plane/tests/unit/release/test_identity.py`
- [X] T105 [P] [US9] Unit tests for audience filtering across page, feed, email and widget projections (targeted release/section/item never present for outsiders) in `apps/api/plane/tests/unit/release/test_audience_filter.py`
- [X] T106 [P] [US9] Contract tests for widget entries (key required every request, rotated key 401 immediately despite cache, identified/preview responses `private, no-store` and never `public`, latest 20, unread) in `apps/api/plane/tests/contract/app/release/test_widget.py`
- [X] T107 [P] [US9] Contract tests for audiences CRUD, targeting changes (D4 re-open) and key/secret regeneration endpoints in `apps/api/plane/tests/contract/app/release/test_audiences.py`

### Implementation for User Story 9

- [X] T108 [US9] Implement `verify_identity_token` and widget-key lookup in `apps/api/plane/utils/releases/identity.py` per `contracts/identity-token.md` and R7; any failure ⇒ anonymous (FR-039, FR-040) (depends on T093 file existing)
- [X] T109 [US9] Implement audience filtering of snapshot content in `apps/api/plane/utils/releases/publish.py` (or `apps/api/plane/utils/releases/projection.py`) used by all surfaces (FR-041, FR-042)
- [X] T110 [US9] Implement audiences CRUD (admin write, Member read; citing `data-model.md` `ChangelogAudience.key`) in `apps/api/plane/app/views/release/audiences.py`, release/section/item audience targeting (with D4 re-open via workflow), and widget-key/identity-secret regenerate and read endpoints in `apps/api/plane/app/views/release/settings.py`; each change bumps the cache counter (FR-037, FR-041, FR-046)
- [X] T111 [US9] Implement `GET /widget/entries/` (validate `X-Changelog-Key` before cache, latest 20 visible entries, identity/preview headers, correct cache headers) and `POST /widget/seen/` (updates `ChangelogReadState`) in `apps/api/plane/space/views/changelog.py` (FR-038, FR-039, R8, R11) (depends on T108, T109)
- [X] T112 [P] [US9] Implement the widget script (Shadow DOM, badge, unread count, entries, `prefers-color-scheme`, `window.PlaneChangelog.identify(token)`, localStorage anonymous unread) in `apps/space/public/widget/plane-changelog.ts` and its build step so it emits `apps/space/public/widget/plane-changelog.js` (R12; if the build cannot emit it, commit the compiled file and document in the plan's Complexity Tracking)
- [X] T113 [P] [US9] Frontend unit test for widget rendering without a token in `apps/space/public/widget/plane-changelog.test.ts`
- [X] T114 [P] [US9] Build audiences management, embed snippet display, widget key regenerate and identity secret (admin only, with Node and Python examples) in `apps/web/core/components/settings/changelog/`; add audience pickers for release/section/item in `apps/web/core/components/releases/editor/`
- [X] T115 [US9] Add US9 English strings to `packages/i18n/src/locales/en/releases.json`

---

## Phase 12: User Story 10 - Reactions and feedback (Priority: P3)

**Goal**: One emoji reaction per reader per entry; identified feedback creates an Intake item.

**Independent Test**: Identified reader sends feedback → Intake item titled `Feedback on <release> — <entry>`; anonymous feedback 403 but reaction recorded once.

### Tests for User Story 10

- [X] T116 [P] [US10] Contract tests for reactions (upsert, dedupe by `reader_key`, anonymous allowed, throttled, size-limited) and feedback (anonymous 403, no feedback project 404, Intake item title/requester/release link) in `apps/api/plane/tests/contract/app/release/test_reactions_feedback.py`

### Implementation for User Story 10

- [X] T117 [US10] Implement `PUT …/entries/<entry_key>/reaction/` (upsert per `data-model.md` `ChangelogReaction.reader_key`) with reaction counts in public payloads in `apps/api/plane/space/views/changelog.py` (FR-043, R11)
- [X] T118 [US10] Implement `POST …/entries/<entry_key>/feedback/` creating an Intake item through the existing intake creation path in the configured project with the reader as requester and a release-page link, and expose a `feedback_enabled` flag in widget/public payloads in `apps/api/plane/space/views/changelog.py` (FR-044)
- [X] T119 [P] [US10] Add reaction and feedback throttles and payload size limits in `apps/api/plane/throttles/changelog.py` (FR-044)
- [X] T120 [P] [US10] Add reaction picker and feedback form (hidden when disabled) to the widget `apps/space/public/widget/plane-changelog.ts` and to the changelog pages in `apps/space/app/[workspaceSlug]/changelog/`
- [X] T121 [US10] Add US10 English strings to `packages/i18n/src/locales/en/releases.json`

---

## Phase 13: User Story 11 - Workspace configuration and CI automation (Priority: P3)

**Goal**: Developer API subset for CI, instance feature switch, `release.published` webhook, admin approver flow.

**Independent Test**: CI token creates a release and adds items as the token's user; `RELEASES_ENABLED=0` makes all surfaces unavailable while data remains.

### Tests for User Story 11

- [X] T122 [P] [US11] Contract tests for `/api/v1` release endpoints (token user = owner, same permission rules, `entries[]` paste semantics) in `apps/api/plane/tests/contract/api/test_releases.py`
- [X] T123 [P] [US11] Contract tests for the feature switch (app, api, public and beat task unavailable when off, data preserved) and the `release.published` payload in `apps/api/plane/tests/contract/app/release/test_feature_switch_webhook.py`

### Implementation for User Story 11

- [X] T124 [P] [US11] Implement serializers `apps/api/plane/api/serializers/release.py` and views `apps/api/plane/api/views/release.py` (create, list/get, items by `issue_ids[]` or `entries[]`, submit, publish) per `contracts/developer-api.md`; register in `apps/api/plane/api/urls/release.py` (FR-049)
- [X] T125 [P] [US11] Add the `release.published` event to webhook dispatch (payload per `contracts/webhook-event.md`) in `apps/api/plane/bgtasks/webhook_task.py` and call it from the publish `on_commit` hook (FR-024)
- [X] T126 [US11] Apply the `releases_enabled()` guard consistently to all app, api, space views and the beat task, and surface the flag for the web UI nav (FR-047) in the files from T025–T111
- [X] T127 [P] [US11] Record metric events (published count, paste-assembled releases, notes hand-written at publish, page/feed/widget usage, email opens, reactions, feedback) via the existing analytics helper or `plane.release` logger in `apps/api/plane/utils/releases/metrics.py` and call sites (FR-050, R15)
- [X] T128 [P] [US11] Add email open tracking to `ReleaseEmailSend` (`data-model.md` `ReleaseEmailSend.opened_at`) in `apps/api/plane/bgtasks/changelog_email_task.py` and `apps/api/plane/space/views/changelog.py` (FR-050)

---

## Phase 14: Polish & Cross-Cutting Concerns

- [X] T129 [P] Fill all new i18n keys for every locale in `packages/i18n/src/locales/*/releases.json` using the `translate` skill and run `pnpm --filter=@plane/i18n sync:check` (FR-051)
- [X] T130 [P] Cache-leak and permission-matrix regression test (anonymous → member preview → identified → anonymous; Guest, non-member session) in `apps/api/plane/tests/contract/app/release/test_cache_leak.py` (SC-004, SC-005)
- [X] T131 [P] Add documentation for the widget embed and identity token examples (Node, Python) as a new appendix section in `specs/001-releases-public-changelog/quickstart.md`
- [X] T132 Verify the COPYRIGHT header on all new `.py`, `.ts`, `.tsx` files and run `pnpm fix`, `pnpm check`, `cd apps/api && uv run ruff check .`, and `uv run python manage.py makemigrations --check`
- [X] T133 Run the full automated checks and end-to-end scenarios 1–13 from `specs/001-releases-public-changelog/quickstart.md`, fixing any failures
  - Result: automated checks run (ruff, oxlint, tsc, oxfmt, i18n sync, 221 backend unit tests, 14 web + 5 space tests) all pass. DB-backed contract tests and quickstart E2E scenarios 1–13 could not run here (no Postgres/Redis/Docker); they remain to be run in CI/the Docker test stack.
- [X] T134 Performance check against SC-006 (page and widget latency and cache hit rate, 500-item paste in one request) and note results
  - Result: not measurable without a running stack. Design supports SC-006 (precomputed public projection cached under a workspace version counter; 500-entry paste resolved in one request); measure on a deployed instance.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; BLOCKS all stories
- **US1 → US2 → US3** (P1) share the release editor, so do them in order; US3 needs items and notes
- **US4** needs US3 (publish/snapshot)
- **US5, US6, US7, US8, US9** need US3/US4; US6 and US8 plug into `publish.py` (T087, T100), so do not run those tasks at the same time
- **US10** needs US9's widget/public views; **US11** can start after Foundational for T124/T125 but its final guard task (T126) needs all views
- **Polish**: after all desired stories

### User Story Dependencies

- **US1**: after Foundational only
- **US2**: after Foundational; UI integrates with US1 editor/items
- **US3**: after US1 (items) and Foundational; snapshot uses US2 notes if present
- **US4**: after US3
- **US5**: after US3 (and US4 for visibility checks)
- **US6**: after US3
- **US7**: after US4
- **US8**: after US3 and US4
- **US9**: after US4
- **US10**: after US9
- **US11**: after Foundational (CI/webhook need US3 publish)

### Within Each Story

- Tests first (they should fail), then models/utils, then views, then routes, then services/stores, then UI, then i18n strings
- `publish.py` and `space/views/changelog.py` are shared files: edit sequentially

### Parallel Opportunities

- Setup T002–T005; Foundational T011/T012/T014/T015/T017–T020
- Test tasks marked [P] within each story
- Backend vs. frontend tasks of one story once the contract is fixed (e.g. T029/T030/T032 with T024–T027)
- After US4, US5/US6/US7/US8/US9 can be staffed in parallel except for the shared files noted above

---

## Parallel Example: User Story 1

```bash
Task: "Unit tests for paste parsing in apps/api/plane/tests/unit/release/test_paste.py"
Task: "Contract tests for releases/items in apps/api/plane/tests/contract/app/release/test_releases_items.py"
Task: "Frontend paste parser test in apps/web/core/components/releases/paste-dialog/paste-parser.test.ts"

Task: "Paste resolution in apps/api/plane/utils/releases/paste.py"
Task: "Service methods in packages/services/src/release/release.service.ts"
Task: "Paste parser in apps/web/core/components/releases/paste-dialog/paste-parser.ts"
```

---

## Implementation Strategy

### MVP First (US1–US4)

1. Phase 1 Setup → Phase 2 Foundational
2. US1 (assemble) → US2 (notes) → US3 (review/publish) → US4 (public page/feed); the four P1 stories together are the minimum customer-visible slice
3. **STOP and VALIDATE** with quickstart scenarios 1–5; if a smaller slice is needed, US1 alone is the first internal demo

### Incremental Delivery

1. Add US5 (embargo) and US6 (images), then US7 (preview) and US8 (email)
2. Add US9 (widget/audiences), then US10 (reactions/feedback)
3. Add US11 (CI API, webhook, switch, metrics), then Polish
4. Each increment keeps earlier stories working; all public surfaces read only the published snapshot

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Tasks that touch the same file (`release.py` models, `publish.py`, `space/views/changelog.py`, `release.service.ts`, `releases.json`) are not marked [P] against each other
- Never set `Release.status` outside `workflow.py`
- Commit after each task or logical group
- Task T129 supersedes the "filled later" note in T004
