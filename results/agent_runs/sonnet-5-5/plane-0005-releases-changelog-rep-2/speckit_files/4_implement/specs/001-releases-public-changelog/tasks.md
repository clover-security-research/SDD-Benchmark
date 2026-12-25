---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R20), data-model.md, contracts/ (app-api, public-api, widget-api, automation-api, webhook-event), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires unit tests for every feature and the plan lists pytest suites, so each story has backend tests (pytest, `apps/api/plane/tests/{unit,contract}`) and, where a UI is added, frontend unit tests. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (spec.md) so each can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1–US10 from spec.md
- All paths are relative to the repository root
- Every new `.py`, `.ts` and `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`)

## Decisions recorded while generating tasks (no one was available to ask)

- **Widget location**: plan.md leaves `apps/widget` vs `packages/widget` open. Decision: `apps/widget` (a standalone, dependency-free bundle, not a shared library). It follows the `workspace:*` and `catalog:` conventions.
- **Publish core placement**: the snapshot renderer and the idempotent `publish_release` service are needed by US3, US4, US5 and US7. They are built once in Phase 2 (Foundational). US5 then adds image copy, the publish log and race handling on top.
- **ChangelogSettings split**: enabling the changelog, branding and key generation are built in US4 because the public page needs them. The remaining admin surface (approvers, section map, image hosts, feedback project, secret regeneration, instance switch) is built in US10.
- **Guests** get `404` on every release endpoint (contracts/app-api.md, research R20).
- **Frontend strings**: UI tasks add `en` keys to a new `packages/i18n/src/locales/en/releases.json`. Task T120 copies them to every locale with the `translate` skill.

## Path Conventions

Paths follow plan.md "Project Structure": backend under `apps/api/plane/` (`app` = session, `api` = API key, `space` = public), web under `apps/web/`, public pages under `apps/space/`, shared code under `packages/`, widget under `apps/widget/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffolding and shared definitions

- [X] T001 [P] Create the shared release types (Release, ReleaseItem, ReleaseSection, ReleaseActivity, ChangelogSettings, ChangelogAudience, snapshot JSON shape, status union, error `code` union from contracts/app-api.md) in `packages/types/src/release.ts` and export them from `packages/types/src/index.ts`
- [X] T002 [P] Add release constants (status values and labels, default section map `feature→New, improvement→Improved, bug→Fixed`, widget key prefix `pcw_`, limits: 500 paste entries, 2,000 note chars, 40 version chars, 50 feed releases, 20 widget entries, 24 h max token lifetime) in `packages/constants/src/release.ts` and export from the package index
- [X] T003 [P] Scaffold the widget package `apps/widget/` (`package.json` with `workspace:*`/`catalog:` deps, `tsconfig.json`, esbuild IIFE build to a hashed `v1.js`, `src/index.ts` stub). Add a build check that fails when the gzip size exceeds 20 KB (research R17)
- [X] T004 [P] Add the `RELEASE_IMAGE_MAX_BYTES` env var (default 10485760, research R19) to `apps/api/.env.example` and read it in `apps/api/plane/settings/common.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, permissions, publish core and feature flag that every story needs

**CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T005 Create all new models in `apps/api/plane/db/models/release.py` and export them in `apps/api/plane/db/models/__init__.py`: Release, ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseActivity, ReleaseSnapshot, ReleaseImage, ReleasePublishLog, ChangelogSettings (+ approvers through table), ChangelogAudience, ChangelogSubscriber, ReleaseEmailDelivery, ReleaseReaction, ReleaseMetricDaily. Fields, indexes and unique constraints follow data-model.md. Fields that carry constraints: `Release.status`, `Release.version`, `Release.version_slug`, `Release.version_major`, `Release.version_minor`, `Release.version_patch`, `Release.audience_keys`, `Release.requires_review`, `Release.scheduled_at`, `Release.schedule_timezone`, `Release.announced_at`, `ReleaseItem.issue`, `ReleaseItem.audience_keys`, `ReleaseSection.sort_order`, `ReleaseActivity.verb`, `ReleaseImage.source_url_hash`, `ReleasePublishLog.kind`, `ReleasePublishLog.reason`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_to_product_url`, `ChangelogSettings.widget_key`, `ChangelogSettings.section_map`, `ChangelogSettings.internal_image_hosts`, `ChangelogAudience.key`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ReleaseEmailDelivery.subscriber`, `ReleaseReaction.emoji` and `ReleaseReaction.reader_kind`. Each is implemented exactly as in data-model.md under its own `Entity.field`
- [X] T006 Add `Issue.release_note_html` and `Issue.release_note_stripped` to `apps/api/plane/db/models/issue.py` per data-model.md `Issue.release_note_html` (defaulted, so no backfill), and add `RELEASE_IMAGE` to `FileAsset.EntityTypeContext` in `apps/api/plane/db/models/asset.py` (data-model.md `ReleaseImage.file_asset`)
- [X] T007 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n releases_and_changelog` (never hand-edit `apps/api/migrations_lockfile.txt`; commit it with the migration). Verify it contains no data backfill (FR-057)

### Shared utilities

- [X] T008 [P] Implement the version parser and slugger in `apps/api/plane/utils/changelog/version.py`: accept `^v?(\d+)\.(\d+)\.(\d+)$`, return major/minor/patch or none, build `version_slug`, `is_patch()` (non-zero patch). Rules per data-model.md `Release.version` and `Release.version_slug`
- [X] T009 [P] Implement the content sanitiser in `apps/api/plane/utils/changelog/sanitize.py` using `nh3` with the allow-list from research R5 (no script, iframe, style or event attributes; only http(s) or relative URLs; images only from Plane-hosted URLs). Add `text_length(html)` for the note limit in data-model.md `Issue.release_note_html`
- [X] T010 [P] Implement the cache-version helper in `apps/api/plane/utils/changelog/cache_version.py`: a per-workspace Redis counter, `bump(workspace_id)` and `get(workspace_id)`, mirrored to data-model.md `ChangelogSettings.content_version` (research R9)
- [X] T011 [P] Implement the feature flag helper `is_releases_enabled(workspace)` in `apps/api/plane/utils/changelog/feature_flag.py`, reading `InstanceConfiguration` key `IS_RELEASES_ENABLED` (default on for self-managed) with a swappable workspace-level hook (research R15). Register the config key in `apps/api/plane/license/management/commands/configure_instance.py`
- [X] T012 [P] Implement the activity recorder `record_release_activity(release, actor, verb, field, old, new, identifiers)` in `apps/api/plane/utils/changelog/activity.py`; append-only, verbs per data-model.md `ReleaseActivity.verb` (FR-055)

### Permissions

- [X] T013 Implement the permission helpers in `apps/api/plane/app/permissions/release.py` (export from `apps/api/plane/app/permissions/__init__.py`): `is_workspace_member_not_guest`, `can_edit_release` (owner, editor or admin, re-checked live against workspace role; owner falls back to admins if deactivated), `is_approver` (workspace admins plus `ChangelogSettings.approvers`), `can_archive`, and a DRF permission class that returns `404` to Guests and when the flag is off (research R20, FR-052)

### Publish core (used by US3, US4, US5, US7)

- [X] T014 Implement the snapshot renderer in `apps/api/plane/utils/changelog/snapshot.py`: build ordered sections and entries (`{entry_id, html, audience_keys}`), group items by label via `ChangelogSettings.section_map` (unmapped → *Other*), sanitise with T009, and write `ReleaseSnapshot.content` with a `version` bump (research R5, data-model.md `ReleaseSnapshot`)
- [X] T015 Implement the transition service in `apps/api/plane/utils/changelog/transitions.py`: every status change runs in `transaction.atomic()` with `select_for_update()` on the Release row and a conditional update, so only one concurrent caller wins (research R2). Side effects are queued with `transaction.on_commit`. Publish sets `published_at` and `announced_at` once, renders the snapshot, bumps the cache version, queues the webhook and email tasks (stubs until US7), and records activity. Calling it on an already `published` release returns success without side effects (FR-024)
- [X] T016 Create the base Celery task `publish_release(release_id)` in `apps/api/plane/bgtasks/release_publish_task.py`, calling T015 (re-render path for published releases bumps `snapshot_version` and never re-announces). Register it for autodiscovery in `apps/api/plane/celery.py`
- [X] T017 [P] Add the `release` event type to the webhook pipeline and the `release.published` payload builder in `apps/api/plane/bgtasks/webhook_task.py` per contracts/webhook-event.md (no notes or audience-targeted content; guarded by `announced_at`)

### Routing shells and test support

- [X] T018 [P] Create empty URL modules `apps/api/plane/app/urls/release.py`, `apps/api/plane/space/urls/changelog.py` and `apps/api/plane/api/urls/release.py`, and include them from the corresponding `urls/__init__.py` files
- [X] T019 [P] Add pytest fixtures in `apps/api/plane/tests/conftest.py` (or a new `apps/api/plane/tests/fixtures/release.py` imported from it): workspace with Admin, Member, Guest and Member-outside-project users, five projects (one private), issues with labels, a ChangelogSettings row, a release factory, an API-key client
- [X] T020 [P] Unit tests for the version parser and slugger in `apps/api/plane/tests/unit/utils/test_release_version.py` (`v` prefix, `2027.04`, `beta`, 40-char limit, patch detection, slug collisions)
- [X] T021 [P] Unit tests for the sanitiser and snapshot renderer in `apps/api/plane/tests/unit/utils/test_release_snapshot.py` (script and unsafe markup removed, default section mapping, audience tags kept, snapshot independent of later work-item edits)
- [X] T022 [P] Unit tests for the transition service concurrency in `apps/api/plane/tests/unit/utils/test_release_transitions.py` (two threads publish the same release with `transaction=True`: one `published_at`, one `announced_at`, one webhook enqueue)

**Checkpoint**: Foundation ready. User stories can now begin.

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) MVP

**Goal**: Members create releases and fill them with work items from any project (picker or paste of up to 500), manage editors, and list/filter releases.

**Independent Test**: A Member in 2 of 5 projects creates a release and pastes 46 identifiers across all 5. Resolvable ones appear as rows, and unknown ones (including those in a private project they cannot see) are listed for correction.

### Tests for User Story 1

- [X] T023 [P] [US1] Unit tests for the paste parser in `apps/api/plane/tests/unit/utils/test_release_paste.py` (mixed case, blank lines, trailing spaces, links plus identifiers, duplicates, 500 accepted and 501 rejected atomically)
- [X] T024 [P] [US1] Contract tests for release CRUD, list filters and ordering, editors and transfer-owner in `apps/api/plane/tests/contract/app/test_release.py` (owner set to creator, Guest gets 404, non-editor mutation gets 403, Guest editor invite gets 400, version desc then target date order, duplicate version slug rejected)
- [X] T025 [P] [US1] Contract tests for item add, paste and remove in `apps/api/plane/tests/contract/app/test_release_items.py` (46 pasted → 46 rows, 3 unknown listed, private-project identifier reported as unknown, same issue in two releases, 501 rejected with nothing imported, removal blocked once published, counts of added, already present and unknown)

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement the paste parser and resolver in `apps/api/plane/utils/changelog/paste.py`: normalise identifiers and links, dedupe, cap at 500, resolve with two batched queries, then filter to projects visible to the caller so hidden items are reported exactly as unknown (research R13, FR-005, FR-006)
- [X] T027 [P] [US1] Implement serializers in `apps/api/plane/app/serializers/release.py` (export from `apps/api/plane/app/serializers/__init__.py`): Release (create/read/update, computing the parsed version fields and slug, `Release.name`, `Release.version`, `Release.target_date`), ReleaseEditor, ReleaseItem
- [X] T028 [US1] Implement release list/create/read/update views in `apps/api/plane/app/views/release/releases.py` (filters status, project, owner, target_date_from/to; order parsed version desc then target date; unparsed versions sort after parsed ones; owner = creator; `draft` on create; activity via T012). Depends on T026, T027
- [X] T029 [US1] Implement editors (list, add, remove; Guests → `400`) and transfer-owner views in `apps/api/plane/app/views/release/editors.py` (FR-003)
- [X] T030 [US1] Implement item views in `apps/api/plane/app/views/release/items.py`: list, picker add (limited to the caller's projects, FR-004), paste (atomic, T026), remove (only before publish), `PATCH` section/order/audiences; item add/remove activity includes identifiers (FR-007, FR-055)
- [X] T031 [US1] Handle work-item and project deletion or archival: soft-delete the ReleaseItem rows and write an `item_removed` activity, via signal or model hooks, in `apps/api/plane/db/models/release.py` and `apps/api/plane/bgtasks/release_cleanup_task.py` (edge cases; published snapshots unchanged)
- [X] T032 [US1] Register routes in `apps/api/plane/app/urls/release.py` and add `apps/api/plane/app/views/release/__init__.py` exports
- [X] T033 [P] [US1] Create the web service in `apps/web/services/release.service.ts` (list, create, update, editors, items, paste) and the MobX stores in `apps/web/store/release/` (`release.store.ts`, `release-items.store.ts`, `index.ts`), wired into the root store
- [X] T034 [P] [US1] Add the routes for the releases list and release detail in `apps/web/app/routes/core.ts` (and `extended.ts` if the repo splits them), and add the sidebar entry hidden when the flag is off or the user is a Guest
- [X] T035 [US1] Build the releases list page with filters in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx` and `apps/web/core/components/releases/list/`, plus the create-release modal (name, version, target date). Add `en` keys to `packages/i18n/src/locales/en/releases.json`
- [X] T036 [US1] Build the release detail shell with the items table, search picker, paste dialog (outcome counts and an unknown list for correction) and the editors panel in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx` and `apps/web/core/components/releases/detail/`. Add `en` keys to `releases.json`
- [X] T037 [P] [US1] Frontend unit tests for the paste dialog outcome states and the list filters in `apps/web/core/components/releases/__tests__/` (use the existing runner in `apps/web`)

**Checkpoint**: Releases can be created, filled and listed. This is the MVP.

---

## Phase 4: User Story 2 - Draft and polish release notes (Priority: P1)

**Goal**: A Release note field exists on every work item. The release editor shows drafts, lets editors write notes in place (even outside their projects), groups items into sections and supports images.

**Independent Test**: Add items with and without Release notes to a release. Drafts appear and are marked, edits persist to the work item with activity, and grouping follows the section map.

### Tests for User Story 2

- [X] T038 [P] [US2] Contract tests for the work-item Release note field in `apps/api/plane/tests/contract/app/test_issue_release_note.py` (present in detail and peek, rejected over 2,000 text characters, sanitised, no backfill, searchable via `release_note_stripped`)
- [X] T039 [P] [US2] Contract tests for the item note endpoint and drafts in `apps/api/plane/tests/contract/app/test_release_notes.py` (a non-project editor can edit; the Issue is updated with activity attributed to the editor; empty note → `note_is_draft` with title plus first paragraph; non-owner/editor/admin refused with 403)
- [X] T040 [P] [US2] Contract tests for sections in `apps/api/plane/tests/contract/app/test_release_sections.py` (default map puts feature/improvement/bug/unlabelled in New/Improved/Fixed/Other, move/reorder/intro persist, image link accepted in a note)

### Implementation for User Story 2

- [X] T041 [US2] Add `release_note_html` to the issue detail, peek and update serializers in `apps/api/plane/app/serializers/issue.py`, enforcing the limit and sanitising per data-model.md `Issue.release_note_html` using T009. Maintain `release_note_stripped` on save and include it in issue search in `apps/api/plane/utils/issue_search.py` (FR-012)
- [X] T042 [US2] Make release-note edits flow through the existing issue activity task (`apps/api/plane/bgtasks/issue_activities_task.py`) with a `release_note` field handler so the change appears in the work item's activity (FR-014, research R14)
- [X] T043 [P] [US2] Implement draft derivation (title plus first description paragraph, `note_is_draft`, and the `unreviewed` flag for FR-017) in `apps/api/plane/utils/changelog/draft.py`
- [X] T044 [US2] Implement the item note view `PATCH releases/{id}/items/{item}/note/` in `apps/api/plane/app/views/release/notes.py`: validates, writes the Issue as the caller (bypassing project membership but not release permission), and records `note_edited` release activity. Add the `note` and `note_is_draft` fields to the item list serializer in `apps/api/plane/app/serializers/release.py` (depends on T041, T042, T043)
- [X] T045 [US2] Implement section CRUD (title, intro, order, audiences) in `apps/api/plane/app/views/release/sections.py` and the label-derived default grouping used by the item list (`ReleaseItem.section` null → map at read), and register routes in `apps/api/plane/app/urls/release.py`
- [X] T046 [US2] Implement image acceptance for notes (upload, paste, and external link) by reusing the existing editor asset upload path, and allow image links from GitHub, Figma exports, Google Drive, Confluence and internal wikis to remain in stored HTML until publish copy (FR-016) in `apps/api/plane/utils/changelog/sanitize.py`
- [X] T047 [P] [US2] Add the Release note field to the work-item detail and peek views using the existing issue-detail layout in `apps/web/core/components/issues/issue-detail/` and `apps/web/core/components/issues/peek-overview/`, backed by `packages/types/src/issues/issue.ts`. Add `en` keys to `releases.json`
- [X] T048 [US2] Build the release editor rows (identifier, title, state, assignees, labels, inline rich-text note with the *Draft from work item* marker) in `apps/web/core/components/releases/detail/item-row.tsx`, using `@plane/editor`
- [X] T049 [US2] Build the sections UI (drag between sections, reorder, intro editing) in `apps/web/core/components/releases/detail/sections.tsx` and the store actions in `apps/web/store/release/release-items.store.ts`. Add `en` keys to `releases.json`
- [X] T050 [P] [US2] Frontend unit tests for the draft marker and the section drag state in `apps/web/core/components/releases/__tests__/`

**Checkpoint**: US1 and US2 together produce a release with polished notes.

---

## Phase 5: User Story 3 - Review, approve and publish (now or scheduled) (Priority: P1)

**Goal**: Submit, approve or send back, publish now or schedule, with the patch fast path and a minutely scheduler.

**Independent Test**: Submit a minor release, approve it as another approver, schedule it one minute ahead and confirm it becomes `published` at that time. Publish a patch release straight from `draft`.

### Tests for User Story 3

- [X] T051 [P] [US3] Contract tests for review transitions in `apps/api/plane/tests/contract/app/test_release_review.py` (submit → `in_review`; approve by a non-owner; send back requires a comment and shows it; owner self-approval refused even for admins with `409 self_approval`; `approval_required` and `empty_release` codes; approval off → direct publish)
- [X] T052 [P] [US3] Contract tests for the patch fast path and the bypass guard in `apps/api/plane/tests/contract/app/test_release_patch_bypass.py` (3.8.1 publishes from draft; editing 3.8.0 → 3.8.1 while `in_review`, `approved` or `scheduled` does not bypass review; unschedule returns to `approved`, or `draft` for patch releases)
- [X] T053 [P] [US3] Unit tests for scheduling in `apps/api/plane/tests/unit/bgtasks/test_release_schedule.py` (not published before the minute, published at the minute, missed times caught up, archived or unscheduled releases skipped, two releases on the same minute both publish, DST gap and overlap resolved deterministically, past time refused with `past_schedule`)
- [X] T054 [P] [US3] Contract tests for activity in `apps/api/plane/tests/contract/app/test_release_activity.py` (every transition, rename, re-version, archive and note edit while approved or scheduled recorded with actor and time; item add/remove carry identifiers)

### Implementation for User Story 3

- [X] T055 [US3] Add `requires_review` computation in `apps/api/plane/utils/changelog/transitions.py`: set at submit or first publish attempt from `Release.requires_review` rules in data-model.md, never lowered by later version edits, cleared when the release returns to `draft` (research R3, FR-020)
- [X] T056 [US3] Implement the submit, approve, send-back, publish, schedule and unschedule views in `apps/api/plane/app/views/release/review.py`. Ineligible transitions return `409 {"error", "code"}` using the codes in contracts/app-api.md. Scheduling takes `{scheduled_at, timezone}`, stores UTC in `Release.scheduled_at` and `Release.schedule_timezone`, and returns the resolved instant plus local display (FR-019, FR-022)
- [X] T057 [US3] Implement the archive view (owner or admin) in `apps/api/plane/app/views/release/releases.py`: sets `archived`, bumps the cache version and records activity (FR-010)
- [X] T058 [US3] Implement the activity list view in `apps/api/plane/app/views/release/activity.py` (paginated) and record activity for rename and re-version in the release update view (FR-009, FR-055)
- [X] T059 [US3] Implement the beat task `publish_due_releases` in `apps/api/plane/bgtasks/release_schedule_task.py` (`status=scheduled AND scheduled_at <= now()`, each published through T015) and register `crontab(minute="*")` in `apps/api/plane/celery.py` (research R4)
- [X] T060 [US3] Implement the preflight view `GET releases/{id}/preflight/` in `apps/api/plane/app/views/release/review.py` (unreviewed drafts for FR-017, empty release, eligibility) using T043
- [X] T061 [US3] Register routes for review, schedule, activity, preflight and archive in `apps/api/plane/app/urls/release.py`
- [X] T062 [P] [US3] Add review and schedule service methods and store actions in `apps/web/services/release.service.ts` and `apps/web/store/release/release.store.ts`
- [X] T063 [US3] Build the status bar and action buttons (submit, approve, send back with comment, publish now, schedule with date, time and time-zone picker that shows the resolved local time before confirming, unschedule, archive) in `apps/web/core/components/releases/detail/status-actions.tsx`. Add `en` keys to `releases.json`
- [X] T064 [US3] Build the activity feed panel and the preflight warning (unreviewed drafts) in `apps/web/core/components/releases/detail/activity.tsx` and `apps/web/core/components/releases/detail/preflight.tsx`
- [X] T065 [P] [US3] Frontend unit tests for the action visibility matrix (FR-052) in `apps/web/core/components/releases/__tests__/status-actions.test.tsx`

**Checkpoint**: The full draft → published lifecycle works inside the app.

---

## Phase 6: User Story 4 - Public changelog page and feed with embargo (Priority: P1)

**Goal**: An admin enables the changelog and brands it. Anonymous readers get a page, release pages and an Atom feed, all reading only the snapshot of published releases.

**Independent Test**: Publish one release and schedule another. As an anonymous reader, only the published one appears on the page, release page and feed. Archive it and its page returns "not found".

### Tests for User Story 4

- [X] T066 [P] [US4] Contract tests for embargo in `apps/api/plane/tests/contract/space/test_changelog_embargo.py` (draft, in_review, approved and scheduled releases leave no trace on list, detail, feed or widget; disabled changelog, unknown workspace and flag off all return an identical `404 {}`; archive removes the page immediately; edits to a work item's note after publish do not change the page)
- [X] T067 [P] [US4] Contract tests for the feed and caching headers in `apps/api/plane/tests/contract/space/test_changelog_feed.py` (Atom 1.0, last 50 with full notes, valid empty feed, empty list → `200` with `results: []`, `Cache-Control: public, max-age=0, s-maxage=30`, an ETag that changes with `content_version`, rename visible at once with no email)
- [X] T068 [P] [US4] Contract tests for settings enable and branding in `apps/api/plane/tests/contract/app/test_changelog_settings_basic.py` (non-admin refused; first enable generates the widget key and signing secret; invalid accent colour or non-http(s) back link rejected)

### Implementation for User Story 4

- [X] T069 [US4] Implement settings GET/PATCH for enabled, title, logo, accent colour and back link in `apps/api/plane/app/views/changelog_settings.py` (first enable generates `widget_key` and `widget_signing_secret` per research R8; validation per data-model.md `ChangelogSettings.accent_color`, `ChangelogSettings.back_to_product_url`, `ChangelogSettings.widget_key`; bumps the cache version). Add serializers in `apps/api/plane/app/serializers/changelog.py`
- [X] T070 [US4] Implement the public list and release-detail views in `apps/api/plane/space/views/changelog.py`: read `ReleaseSnapshot` joined on `release.status='published'`, omit audience-targeted release, section and entry content (including keys of deleted audiences), include reaction counts, order by parsed version desc then `published_at`, and use the neutral-response headers from contracts/public-api.md. Any request with cookies, Authorization or a preview marker is never answered here with preview content
- [X] T071 [US4] Implement the Atom feed in `apps/api/plane/space/views/changelog.py` (standard-library XML with escaping, last 50, full notes, audience content omitted) per research R7
- [X] T072 [US4] Add the uniform `404 {}` helper for unknown, disabled and flag-off cases in `apps/api/plane/space/views/changelog.py`, and register routes in `apps/api/plane/space/urls/changelog.py`
- [X] T073 [US4] Re-render the snapshot when a published release's notes, sections, audiences, name or version change, via `publish_release` re-render mode (T016), hooked from the release, section, item and note views. Bump the cache version (FR-025, FR-009)
- [X] T074 [P] [US4] Add the public `ChangelogService` in `apps/space/core/services/changelog.service.ts` and shared types use from `packages/types/src/release.ts`
- [X] T075 [US4] Add the routes `:workspaceSlug/changelog` and `:workspaceSlug/changelog/:versionSlug` to `apps/space/app/routes.ts` (the static `changelog` segment must outrank `:workspaceSlug/:projectId`, research R11)
- [X] T076 [US4] Build the changelog page, release page and empty state in `apps/space/app/[workspaceSlug]/changelog/` and `apps/space/components/changelog/` (branding, sections, images, reaction counts, "Back to product" link)
- [X] T077 [P] [US4] Add the proxy rewrite for `/{slug}/changelog/feed.xml` and cache-header pass-through in `apps/proxy/Caddyfile.ce` (and `Caddyfile.aio.ce` if present)
- [X] T078 [P] [US4] Build the minimal admin changelog settings page (enable, title, logo, accent colour, back link) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/page.tsx`, with a route entry in `apps/web/app/routes/core.ts` and `en` keys in `releases.json`

**Checkpoint**: Published releases are visible publicly. Nothing unpublished is.

---

## Phase 7: User Story 5 - Publish safely: snapshot and image handling (Priority: P1)

**Goal**: At publish, external images are copied safely into Plane storage, failures are logged without remote content, and publishing is idempotent under races.

**Independent Test**: Publish a release with a GitHub image link, a Figma export link, an internal wiki image and an unreachable link. The first three are served from Plane and the last keeps its address with a failure entry in the log.

### Tests for User Story 5

- [X] T079 [P] [US5] Unit tests for the image copy in `apps/api/plane/tests/unit/bgtasks/test_release_image_task.py` (up to 5 redirects followed; generic content type accepted when magic bytes show a supported image; HTML, script or PDF rejected; over 10 MB or over 30 s abandoned; private address blocked at every hop; metadata address blocked even when listed; internal host and CIDR allowed; reuse of an existing ReleaseImage; failure log holds only address, status or reason, never remote content)
- [X] T080 [P] [US5] Contract tests for publish idempotence in `apps/api/plane/tests/contract/app/test_release_publish_race.py` (publish now racing the beat task: one `published_at`, one webhook, re-render does not re-announce and does not duplicate images)
- [X] T081 [P] [US5] Contract tests for the publish log view in `apps/api/plane/tests/contract/app/test_release_publish_log.py` (visible to owner, editors and admins only)

### Implementation for User Story 5

- [X] T082 [US5] Implement the image copy task in `apps/api/plane/bgtasks/release_image_task.py`: extract `<img>` URLs not hosted by Plane, fetch with `plane.utils.url_security.pinned_fetch_following_redirects` (`max_redirects=5`, 30 s timeout, streamed read capped by `RELEASE_IMAGE_MAX_BYTES`), pass the workspace's internal hosts as per-hop allowed addresses, detect type by magic bytes against an allow-list (png, jpeg, gif, webp; no SVG), store as `FileAsset` with `RELEASE_IMAGE`, and create a `ReleaseImage` keyed by `ReleaseImage.source_url_hash` (research R6)
- [X] T083 [US5] Add an explicit deny-list for instance and cloud metadata addresses that is checked before the allow-list at every hop, in `apps/api/plane/utils/url_security.py` or a wrapper in `apps/api/plane/utils/changelog/image_hosts.py`, if the existing `is_blocked_ip` allows them when listed (verify first per research R6). Include the parser and validator for hostnames and CIDRs per data-model.md `ChangelogSettings.internal_image_hosts` (max 100 entries)
- [X] T084 [US5] Write `ReleasePublishLog` entries (`kind`, `target`, `status_code`, `reason` from a fixed enum; never remote content) for each failed copy, and leave the original `src` unchanged on failure, in `apps/api/plane/bgtasks/release_image_task.py`
- [X] T085 [US5] Serve copied images safely: recognised image `Content-Type` only, `X-Content-Type-Options: nosniff` and `Content-Disposition` handling through the existing public asset path (FR-030), in `apps/api/plane/space/views/asset.py` or the existing asset view (check which serves public assets first)
- [X] T086 [US5] Run the image copy inside publish (and re-render) in `apps/api/plane/utils/changelog/transitions.py`: copy images, rewrite note HTML in the snapshot only to Plane-hosted copies, reuse existing `ReleaseImage` rows, and never block publish on a copy failure
- [X] T087 [US5] Implement the publish log view `GET releases/{id}/publish-log/` in `apps/api/plane/app/views/release/publish_log.py` and register it in `apps/api/plane/app/urls/release.py`
- [X] T088 [P] [US5] Build the publish log panel in `apps/web/core/components/releases/detail/publish-log.tsx` (address, status or reason only). Add `en` keys to `releases.json`

**Checkpoint**: Publishing is safe, idempotent and observable.

---

## Phase 8: User Story 6 - Preview unpublished releases in place (Priority: P2)

**Goal**: Signed-in Members and Admins see unpublished releases on the changelog surfaces with a "Preview" ribbon, and the content never enters a shared cache.

**Independent Test**: Signed in, a draft shows with a ribbon on the changelog page. Signed out, it is gone.

### Tests for User Story 6

- [X] T089 [P] [US6] Contract tests for preview in `apps/api/plane/tests/contract/app/test_changelog_preview.py` (Member and Admin see draft, in_review, approved and scheduled releases with `preview: true`; Guest and anonymous get nothing or 404; every response is `Cache-Control: private, no-store`; a public request after a preview request never returns preview content)

### Implementation for User Story 6

- [X] T090 [US6] Implement the preview views `GET changelog/preview/…` in `apps/api/plane/app/views/changelog_preview.py` (session auth; releases the user can open in Plane; same shapes as public; `private, no-store`, `Vary: Authorization, Cookie`) and register in `apps/api/plane/app/urls/release.py` (research R10)
- [X] T091 [US6] In the Space pages, detect the Plane session and call the preview endpoint instead of the public one when signed in; render the "Preview" ribbon, in `apps/space/app/[workspaceSlug]/changelog/` and `apps/space/components/changelog/preview-ribbon.tsx`. Add `en` keys to `releases.json`
- [X] T092 [P] [US6] Add a proxy rule in `apps/proxy/Caddyfile.ce` that never caches requests carrying the Plane session cookie on `/{slug}/changelog*` paths

**Checkpoint**: Editors can verify the real page before submitting.

---

## Phase 9: User Story 7 - Email updates for subscribers (Priority: P2)

**Goal**: Double opt-in subscription, one email per release per subscriber, one-click unsubscribe, batched sending.

**Independent Test**: Subscribe, confirm, publish and get one email. Unsubscribe with one click and publish again with no email sent.

### Tests for User Story 7

- [X] T093 [P] [US7] Contract tests for subscribe, confirm and unsubscribe in `apps/api/plane/tests/contract/space/test_changelog_subscribe.py` (always `202` whatever the address state; token valid at 47 h and `410` at 49 h; at most one outstanding confirmation; throttled; GET and POST one-click unsubscribe without sign-in)
- [X] T094 [P] [US7] Unit tests for the email task in `apps/api/plane/tests/unit/bgtasks/test_changelog_email_task.py` (only confirmed subscribers; exactly once via `ReleaseEmailDelivery`, including on task retry; no audience-targeted content; batches of 500; re-render or edit sends nothing; unsubscribe link in each email)

### Implementation for User Story 7

- [X] T095 [P] [US7] Add throttles in `apps/api/plane/throttles/changelog.py` (subscribe per IP and per address, confirm, unsubscribe) per FR-040
- [X] T096 [US7] Implement the subscribe, confirm and unsubscribe views in `apps/api/plane/space/views/changelog.py` (tokens random and stored hashed, `ChangelogSubscriber.confirm_token_hash` and `ChangelogSubscriber.confirm_expires_at` per data-model.md, replace-on-request, generic responses) and register routes
- [X] T097 [US7] Implement the batched email task `send_release_emails` in `apps/api/plane/bgtasks/changelog_email_task.py` (500 per batch, unique `ReleaseEmailDelivery(release, subscriber)`, `List-Unsubscribe` and `List-Unsubscribe-Post` headers, audience-neutral snapshot content) and an HTML email template in `apps/api/templates/emails/notifications/release_published.html`. Queue it from T015 only on first announce
- [X] T098 [P] [US7] Add the subscribe form and confirmation and unsubscribe result pages in `apps/space/components/changelog/subscribe.tsx` and `apps/space/app/[workspaceSlug]/changelog/`. Add `en` keys to `releases.json`

**Checkpoint**: Subscribers get exactly one email per release.

---

## Phase 10: User Story 9 - Audience targeting (Priority: P2)

**Goal**: Admins define audiences. Owners and editors target a release, section or item. Targeted content never reaches public surfaces. (Built before US8 because the widget consumes it.)

**Independent Test**: Define `enterprise`, target a section, publish. The page, feed and email omit it. A deleted audience's content stays hidden.

### Tests for User Story 9

- [X] T099 [P] [US9] Contract tests for audiences in `apps/api/plane/tests/contract/app/test_changelog_audiences.py` (admin-only CRUD; duplicate key → `400`; key is a lowercase slug of at most 64 characters)
- [X] T100 [P] [US9] Contract tests for targeting in `apps/api/plane/tests/contract/space/test_changelog_audience_targeting.py` (a targeted section, item or release is absent from page, feed and email; a key of a deleted audience is still hidden)

### Implementation for User Story 9

- [X] T101 [US9] Implement audience CRUD in `apps/api/plane/app/views/changelog_settings.py` per data-model.md `ChangelogAudience.key` (rename and delete do not strip keys from content) and register routes `changelog/audiences/`
- [X] T102 [US9] Validate and store `audience_keys` on the release, section and item update paths (`apps/api/plane/app/serializers/release.py`) per data-model.md `Release.audience_keys` and `ReleaseItem.audience_keys`, and ensure T014 copies them into the snapshot
- [X] T103 [US9] Add a central `filter_public(snapshot)` helper in `apps/api/plane/utils/changelog/snapshot.py` that drops any entity with non-empty `audience_keys` regardless of whether the audience exists, and use it from the page, feed, email and neutral widget paths (FR-050)
- [X] T104 [P] [US9] Build the audience picker on release, section and item in `apps/web/core/components/releases/detail/audience-picker.tsx` and the audiences management section in the settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/audiences/page.tsx`. Add `en` keys to `releases.json`

**Checkpoint**: Targeted content is controlled and never public.

---

## Phase 11: User Story 8 - In-app "What's new" widget with audiences (Priority: P2)

**Goal**: An embeddable widget with badge, unread count and a panel of 20 entries. Identified readers get audience content, reactions and feedback.

**Independent Test**: An anonymous visitor sees untargeted entries. A visitor with an `enterprise` token also sees the `enterprise` section. Tampered or expired tokens fall back to anonymous.

### Tests for User Story 8

- [X] T105 [P] [US8] Unit tests for token verification in `apps/api/plane/tests/unit/utils/test_widget_token.py` (valid; expired; `exp` over 24 h; unsigned; `alg=none` or other algorithms; signed with the widget key; wrong secret; missing `sub` → anonymous; unknown audience keys ignored)
- [X] T106 [P] [US8] Contract tests for the widget in `apps/api/plane/tests/contract/space/test_widget.py` (neutral entries are `public, s-maxage=30` and limited to 20; the identified path is always `private, no-store`; two audiences never see each other's content; regenerated key → `404 {}` at once, including through the cache; reactions are one per reader and replace; anonymous reaction works and feedback is refused; identified feedback creates an intake item titled `Feedback on <release> — <entry>` with requester name and email; no feedback project → `403`; feedback text over 2,000 characters rejected; throttles)
- [X] T107 [P] [US8] Widget bundle tests in `apps/widget/src/__tests__/widget.test.ts` (renders badge, unread count and panel; never throws on the host page; follows `prefers-color-scheme`; size budget script passes)

### Implementation for User Story 8

- [X] T108 [P] [US8] Implement token verification in `apps/api/plane/utils/changelog/widget_token.py` with PyJWT pinned to `algorithms=["HS256"]`, `exp` and `sub` required, a lifetime check of at most 24 h, and the signing secret only (research R8)
- [X] T109 [US8] Implement the widget entries views in `apps/api/plane/space/views/widget.py`: neutral `GET entries/` (latest 20, untargeted, cache key includes widget key and `content_version`), `POST entries/identified/` (always `private, no-store`; invalid token → neutral payload, still `no-store`), `POST seen/` for the unread count. The key → workspace lookup is never cached, and unknown keys return `404 {}` with no workspace information
- [X] T110 [US8] Implement react and feedback views in `apps/api/plane/space/views/widget.py`: reactions upsert on `ReleaseReaction` per data-model.md `ReleaseReaction.emoji` and `ReleaseReaction.reader_kind` (anonymous reader via `browser_id`, identified via the token's `sub`); feedback creates an `Issue` plus `IntakeIssue` in `ChangelogSettings.feedback_project` with `external_source="changelog_widget"` (research R16)
- [X] T111 [P] [US8] Add widget throttles for react, feedback and entries in `apps/api/plane/throttles/changelog.py` and register routes in `apps/api/plane/space/urls/changelog.py`
- [X] T112 [US8] Implement the widget client in `apps/widget/src/` (async loader, Shadow DOM panel, badge, unread count stored locally, token passed through `window.PlaneChangelog.identify`, reaction and feedback UI only for identified readers, light and dark via `prefers-color-scheme`) and the build pipeline output to `v1.js`, served at `/spaces/widget/v1.js` through the Space static path
- [X] T113 [P] [US8] Add the embed snippet and the Node and Python token-minting examples (FR-048) to the settings page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/widget/page.tsx`. Add `en` keys to `releases.json`

**Checkpoint**: The widget works with audience safety and cache safety.

---

## Phase 12: User Story 10 - Changelog administration and automation (Priority: P2)

**Goal**: Complete the admin settings area, add the API-key automation endpoints and the instance switch, and deliver the publish webhook.

**Independent Test**: As an admin, add an approver and confirm that user can approve. As a non-admin, settings are unavailable. A CI key creates a release and adds items.

### Tests for User Story 10

- [X] T114 [P] [US10] Contract tests for the remaining settings in `apps/api/plane/tests/contract/app/test_changelog_settings_admin.py` (non-admin refused on every settings route; approvers list; require_approval toggle; section map; feedback project; internal image hosts validation and max 100; widget key regeneration; secret regeneration returned once and masked afterwards; an unlisted Admin can still approve)
- [X] T115 [P] [US10] Contract tests for the automation API in `apps/api/plane/tests/contract/api/test_release_api.py` (API key creates a release and adds up to 500 identifiers atomically with the same unknown semantics; a key owned by a Guest → `403`; non-editor key → `403`; instance flag off → `404`; `release.published` webhook delivered once)

### Implementation for User Story 10

- [X] T116 [US10] Complete the settings view in `apps/api/plane/app/views/changelog_settings.py`: approvers, `require_approval` (default per data-model.md), `section_map` and `internal_image_hosts` validation, `feedback_project`, `POST regenerate-widget-key/` (old key invalid at once, cache version bumped) and `POST regenerate-secret/` (new secret returned once; stored encrypted if the repo's instance-secret helper exists, research R8). Register routes
- [X] T117 [US10] Implement the automation views in `apps/api/plane/api/views/release.py` (create, read, add items by `identifiers` or `issue_ids`; reuse T013 and T026; OpenAPI docs via `plane/utils/openapi`) and register routes in `apps/api/plane/api/urls/release.py`
- [X] T118 [US10] Finish the admin settings UI sections (approvers, approval toggle, section map editor, feedback project, internal image hosts, key and secret regeneration with a show-once secret) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/` and the matching store in `apps/web/store/release/changelog-settings.store.ts`. Add `en` keys to `releases.json`
- [X] T119 [P] [US10] Add the instance-admin switch for Releases in `apps/admin/app/(all)/(dashboard)/general/` (a toggle bound to `IS_RELEASES_ENABLED`), using the existing instance configuration form pattern

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Items that span several stories

- [X] T120 [P] Copy every key from `packages/i18n/src/locales/en/releases.json` into all other locales using the `translate` skill, register the `releases` namespace in `packages/i18n/src/`, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T121 [P] Implement usage metrics (FR-056): Redis counters for page views, feed fetches, widget opens and reactions, rolled up daily into `ReleaseMetricDaily` by `apps/api/plane/bgtasks/release_metrics_task.py` (registered in beat), plus server events through the existing telemetry path for publishes, paste share, hand-written note share and draft-to-publish time (research R18)
- [X] T122 [P] Add a no-backfill test in `apps/api/plane/tests/unit/db/test_release_migration.py` confirming existing issues have an empty `release_note_html` after migration (FR-057) and that the feature flag off hides routes and public surfaces (FR-054)
- [X] T123 [P] Add a security regression test in `apps/api/plane/tests/unit/bgtasks/test_release_ssrf_regression.py` for SC-011 (a request log asserts that no connection is attempted to private or metadata addresses outside the allow-list)
- [X] T124 Review caching end to end against research R9: confirm every reader-dependent response sets `private, no-store`, 404s are `no-store`, and the proxy and CDN config in `apps/proxy/` do not strip these headers. Document the Cloud edge purge hook if one is used
- [X] T125 [P] Performance checks: a 500-identifier paste resolves in under 10 s (SC-002) in `apps/api/plane/tests/unit/utils/test_release_paste_perf.py` (assert the query count is constant), and widget gzip size under 20 KB via the build check (T003)
- [X] T126 [P] Documentation: add short admin and customer docs for the changelog, the widget and the token examples to `apps/web/` help links or the existing docs location, and note Releases in the self-managed 1.15 release notes if the repo keeps them
- [X] T127 Confirm every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header, then run `pnpm fix`, `pnpm check`, `cd apps/api && uv run ruff check .`, and the backend suite `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- [X] T128 Walk through every scenario in `specs/001-releases-public-changelog/quickstart.md` against a local stack and record any deviation — Deviation: no full local stack was run; scenarios were exercised through the pytest contract suite on Docker Postgres/Redis instead.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. BLOCKS all user stories. Inside it: T005 → T006 → T007; T013, T014 and T015 need T005 and T007; T016 needs T015; T020–T022 need their targets
- **User Stories (Phases 3–12)**: all depend on Phase 2
- **Polish (Phase 13)**: depends on the stories you intend to ship (T120 needs all `en` keys written)

### User Story Dependencies

- **US1 (P1)**: starts after Phase 2. No story dependencies (MVP)
- **US2 (P1)**: needs US1's items views and serializers (T027, T030) to attach notes and sections
- **US3 (P1)**: needs US1 (a release with items). Publish uses the Phase 2 publish core, so it does not need US4 or US5 to function
- **US4 (P1)**: needs Phase 2 snapshot (T014) and US3's publish to produce data. Tests can create published releases directly
- **US5 (P1)**: extends T015/T016 from Phase 2. Independent of US4 and US6–US10
- **US6 (P2)**: needs US4's pages and routes
- **US7 (P2)**: needs T015's announce hook and US4's public routes; independent of US8
- **US9 (P2)**: needs US1/US2 (targets) and US4 (public filtering). Do it before US8
- **US8 (P2)**: needs US9 (filtering and audiences) and US4 settings (widget key and secret)
- **US10 (P2)**: independent for the backend. T116 needs T069. T117 needs T026

### Within Each User Story

- Tests first, and they must fail before implementation
- Serializers and helpers before views; views before routes; backend before frontend
- Frontend: service and store before pages, pages before component tests

### Parallel Opportunities

- Setup: T001–T004 all parallel
- Foundational: T008–T012 parallel after T005; T017–T022 parallel after their prerequisites
- After Phase 2, different developers can take US1, US5 and US10-backend in parallel
- Inside a story, all `[P]` test tasks run together, and the web store, routes and tests run together with the backend views

---

## Parallel Example: User Story 1

```text
# Tests together:
Task: "Unit tests for the paste parser in apps/api/plane/tests/unit/utils/test_release_paste.py"
Task: "Contract tests for release CRUD in apps/api/plane/tests/contract/app/test_release.py"
Task: "Contract tests for item add, paste and remove in apps/api/plane/tests/contract/app/test_release_items.py"

# Then in parallel (different files):
Task: "Paste parser and resolver in apps/api/plane/utils/changelog/paste.py"
Task: "Serializers in apps/api/plane/app/serializers/release.py"
Task: "Web service and stores in apps/web/services/release.service.ts and apps/web/store/release/"
Task: "Routes in apps/web/app/routes/core.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (US1)
3. **Stop and validate**: create a release and paste 46 identifiers across 5 projects (quickstart step 1)
4. Demo to the design partner (Brightwater's pain point)

### Incremental Delivery

1. Setup and Foundational, then US1 (assemble), US2 (notes), US3 (lifecycle). This gives a complete internal release workflow
2. US4 and US5 give the safe public changelog and feed, the minimum for a Cloud beta (2027-03-08)
3. US6 and US7, then US9 and US8, then US10 complete the "replace Headway/Beamer" goal for GA (2027-04-19) and self-managed 1.15
4. Each increment is validated against its Independent Test before the next starts

### Parallel Team Strategy

After Phase 2: Developer A takes US1 then US2, B takes US5 then US4, C takes US10-backend then US7. Then US3 and the widget group (US9, US8) are picked up as capacity allows.

---

## Notes

- `[P]` means different files with no unfinished dependency. Tasks that edit the same file (`views/changelog.py`, `routes/core.ts`, `releases.json`, `app/urls/release.py`) are not marked `[P]` against each other
- Never edit `apps/api/migrations_lockfile.txt` by hand
- Commit after each task or logical group, and stop at any checkpoint to validate the story
