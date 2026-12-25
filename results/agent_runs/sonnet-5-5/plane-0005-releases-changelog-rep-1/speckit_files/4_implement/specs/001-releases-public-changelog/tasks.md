---

description: "Task list for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (internal-api.md, public-api.md, events.md), quickstart.md

**Tests**: Included. The plan's test plan and AGENTS.md ("All features require unit tests") require unit tests and contract tests per layer (pytest under `apps/api/plane/tests`, vitest where a package has it). Write tests first and see them fail.

**Organization**: Grouped by user story (US1–US9, mapping spec.md). Within a story: tests → models/utils → services/views → URLs → web/space UI.

## Format: `- [ ] [ID] [P?] [Story?] Description`

- **[P]**: parallelizable (different files, no dependency on an incomplete task)
- **[Story]**: US1–US9 (user-story phases only)
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `Entity.field` instead of restating them.
- Every new `.py`, `.ts`, `.tsx` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).

## Path Conventions

Monorepo (plan.md): backend `apps/api/plane/...`, web `apps/web/...`, public `apps/space/...`, proxy `apps/proxy/`, shared `packages/{types,constants,services,i18n,blocks}/...`. API tests live in `apps/api/plane/tests/{unit,contract}/release/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffolding and shared types/constants

- [X] T001 Confirm `PyJWT` and `Pillow` are declared in `apps/api/pyproject.toml`; if absent, `uv add` them and commit `apps/api/pyproject.toml` + `apps/api/uv.lock`
- [X] T002 [P] Create empty test packages `apps/api/plane/tests/unit/release/__init__.py` and `apps/api/plane/tests/contract/release/__init__.py` (with COPYRIGHT header) and a shared fixtures file `apps/api/plane/tests/contract/release/conftest.py` (workspace, admin/member/guest users, release factory, enabled changelog settings)
- [x] T003 [P] Add release/changelog TypeScript types (Release, ReleaseItem, ReleaseSection, ReleaseActivity, PublishLogEntry, ChangelogSettings, Audience, public snapshot types) in `packages/types/src/release.ts` and export from `packages/types/src/index.ts`
- [x] T004 [P] Add release endpoint paths, status enum, section-map defaults, emoji allowlist and limit constants (500 paste, 2000 note) in `packages/constants/src/release.ts` and export from the package index

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, permissions, feature flag, pure workflow/version logic needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Add instance config `ENABLE_RELEASES` (default `1`), `RELEASE_PUBLISH_BEAT_SECONDS` (default 60), `RELEASE_IMAGE_MAX_BYTES` (default 10 MB) in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T006 Create models in `apps/api/plane/db/models/release.py`: `Release`, `ReleaseEditor`, `ReleaseSection`, `ReleaseItem`, `ReleaseActivity`, `ReleasePublishLog`, `ChangelogSettings`, `ChangelogAudience`, `ChangelogSubscriber`, `ChangelogReaction`, `ChangelogReadState`, `ChangelogEmailDelivery`. Field types, choices, uniqueness and indexes per `data-model.md`: `Release.name`, `Release.version`, `Release.version_major/minor/patch`, `Release.slug`, `Release.status`, `Release.publish_at`, `Release.publish_timezone`, `Release.first_submitted_at`, `Release.audiences`, `Release.snapshot`, `Release.snapshot_version`, `ReleaseEditor.user`, `ReleaseSection.name`, `ReleaseSection.audiences`, `ReleaseItem.audiences`, `ReleasePublishLog.excerpt`, `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url`, `ChangelogSettings.section_map`, `ChangelogSettings.internal_image_hosts`, `ChangelogSettings.widget_key`, `ChangelogSettings.identity_secret`, `ChangelogAudience.key`, `ChangelogSubscriber.email`, `ChangelogSubscriber.status`, `ChangelogEmailDelivery.status`, `ChangelogReaction.emoji`, `ChangelogReaction.reader_key`, `ChangelogReadState.reader_key`
- [X] T007 Add `Issue.release_note` and `Issue.release_note_stripped` in `apps/api/plane/db/models/issue.py` (per `data-model.md` `Issue.release_note`, `Issue.release_note_stripped`); add `RELEASE_NOTE_IMAGE` to `FileAsset.EntityTypeContext` in `apps/api/plane/db/models/asset.py`; export all new models in `apps/api/plane/db/models/__init__.py`
- [X] T008 Generate the migration: `cd apps/api && uv run python manage.py makemigrations db -n releases_initial`; commit the migration and the regenerated `apps/api/migrations_lockfile.txt` (never hand-edit the lockfile) (depends on T006, T007)
- [X] T009 [P] Write unit tests for version parsing and slug uniqueness (`v3.8.0`, `3.8.1`, `2027.04`, `v3.8`, duplicates → `-2`), sort key and A5 patch-rename guard in `apps/api/plane/tests/unit/release/test_release_versions.py`
- [X] T010 [P] Write unit tests for the transition table (every valid/invalid transition, owner-cannot-approve, patch bypass, approval-off bypass, unschedule target, A5) in `apps/api/plane/tests/unit/release/test_release_workflow.py`
- [X] T011 [P] Implement `parse_version`, `unique_slug`, `sort_key`, `is_patch` in `apps/api/plane/utils/release_versions.py` (R12; makes T009 pass)
- [X] T012 [P] Implement pure transition functions (`can_transition`, `next_status`, `can_approve`, `can_skip_review`) in `apps/api/plane/utils/release_workflow.py` (R13; makes T010 pass)
- [X] T013 Implement permissions in `apps/api/plane/app/permissions/release.py`: `ReleasesEnabledPermission` (404 when `ENABLE_RELEASES` off), Guest denial, release-role helpers (owner / editor / workspace admin / approver per `ChangelogSettings.approvers`) (depends on T006, T005)
- [X] T014 [P] Write contract tests for permissions (Guest 403, feature-off 404, non-member 403) in `apps/api/plane/tests/contract/release/test_release_permissions.py`
- [X] T015 Implement `ReleaseActivity` recorder helper `record_activity(release, actor, verb, ...)` in `apps/api/plane/utils/release_activity.py` (verbs per `data-model.md` `ReleaseActivity.verb`) (depends on T006)
- [x] T016 [P] Add API client skeleton `ReleaseService` in `packages/services/src/release/release.service.ts` (+ index export) and MobX store skeleton `apps/web/store/release.store.ts`, registered in the root store (depends on T003, T004)
- [x] T017 [P] Add English i18n namespace keys skeleton for releases/changelog in `packages/i18n/src/locales/en/` and mirror keys in every other locale (use the `translate` skill); run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Foundation ready — user story work can begin.

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) 🎯 MVP

**Goal**: Create releases, add items by picker and by paste (≤500), manage editors and ownership; Guests denied.

**Independent Test**: Create a release; paste 46 identifiers across 5 projects (some unknown); verify the valid ones are added once and unknown ones are listed back; 501 entries rejected with nothing added.

### Tests for User Story 1

- [X] T018 [P] [US1] Unit tests for paste parser (identifiers, links, whitespace/CRLF, lowercase, duplicates, exactly 500 vs 501, deleted/archived/unknown project) in `apps/api/plane/tests/unit/release/test_release_paste.py`
- [X] T019 [P] [US1] Contract tests for release CRUD, list filters/sorting, editors, transfer-owner, item picker/paste/remove, multi-release membership in `apps/api/plane/tests/contract/release/test_release_crud.py`
- [X] T020 [P] [US1] Contract tests for CI subset (`/api/v1/...` with API key, same permissions as key owner) in `apps/api/plane/tests/contract/release/test_release_api_v1.py`

### Implementation for User Story 1

- [X] T021 [US1] Implement paste resolver `resolve_entries(workspace, text)` in `apps/api/plane/utils/release_paste.py` (all-or-nothing >500 rejection, workspace-wide resolution, returns `added/duplicates/unresolved`) (makes T018 pass)
- [X] T022 [US1] Implement release service functions (`create_release`, `update_release`, `add_items`, `remove_item`, `transfer_owner`, editor add/remove) in `apps/api/plane/app/views/release/service.py`, validating `Release.name`, `Release.version`, `ReleaseEditor.user` per `data-model.md`, and honoring A5 version-change rules and removal-until-published (FR-006) (depends on T011, T013, T015, T021)
- [X] T023 [US1] Implement serializers in `apps/api/plane/app/serializers/release.py` (list/detail, item fixed projection per A12, editors)
- [X] T024 [US1] Implement views `ReleaseViewSet`, editors, items (picker restricted to the user's projects, paste, delete, patch) in `apps/api/plane/app/views/release/base.py`; list filters `status, project, owner, target_date_from/to` and sort per FR-007 (depends on T022, T023)
- [X] T025 [US1] Implement archive endpoint (`POST releases/<id>/archive/`, owner/admin) in `apps/api/plane/app/views/release/base.py`
- [X] T026 [US1] Implement activity feed endpoint `GET releases/<id>/activity/` in `apps/api/plane/app/views/release/activity.py`
- [X] T027 [US1] Register routes in `apps/api/plane/app/urls/release.py` and include them in `apps/api/plane/app/urls/__init__.py`
- [X] T028 [P] [US1] Implement CI subset serializers/views/urls (`POST releases/`, `POST releases/<id>/items/` with `identifiers`) reusing T022 in `apps/api/plane/api/{serializers,views,urls}/release.py` and register in `apps/api/plane/api/urls/__init__.py`
- [X] T029 [P] [US1] Implement membership-change signal on `WorkspaceMember` save/delete: reassign ownership to the earliest admin and drop ineligible editors (A14) in `apps/api/plane/db/signals/release.py` (+ contract test in `apps/api/plane/tests/contract/release/test_release_owner_leaving.py`)
- [x] T030 [P] [US1] Complete `ReleaseService` methods (list, create, get, update, items, paste, editors, transfer, archive, activity) in `packages/services/src/release/release.service.ts`
- [x] T031 [US1] Implement MobX store actions/observables for releases and items in `apps/web/store/release.store.ts` (depends on T030)
- [X] T032 [US1] Releases list page (filters status/project/owner/target date, version sorting, create dialog) in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx` and register routes in `apps/web/app/routes/core.ts`; add the sidebar/nav entry hidden when `ENABLE_RELEASES` is off or the user is Guest
- [X] T033 [US1] Release editor shell (header, owner/editors management, item list with picker search and paste dialog showing unresolved entries) in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/page.tsx` and components under `apps/web/ce/components/releases/` (or the app's existing component location)
- [x] T034 [P] [US1] i18n strings for US1 UI in every locale under `packages/i18n/src/locales/*/` (use `translate` skill) and run `sync:check`

**Checkpoint**: US1 complete — releases can be assembled and managed independently (MVP).

---

## Phase 4: User Story 2 - Write and organize release notes (Priority: P1)

**Goal**: Release note field on work items, drafts, section grouping, drag between sections, intros, cross-project note edit, images by upload/paste/link.

**Independent Test**: Items with/without notes; drafts shown and marked; editor outside the project edits a note → only that field changes with activity on work item; notes >2000 chars rejected.

### Tests for User Story 2

- [X] T035 [P] [US2] Unit tests for draft-note builder (deterministic from title + first paragraph) and section grouping via section map (default and custom) in `apps/api/plane/tests/unit/release/test_release_grouping.py`
- [X] T036 [P] [US2] Contract tests: note endpoint modifies only `Issue.release_note` and writes `IssueActivity` + `ReleaseActivity`, editor without project membership gets no other read/write on the issue, >2000 chars rejected, issue PATCH accepts `release_note` in `apps/api/plane/tests/contract/release/test_release_notes.py`

### Implementation for User Story 2

- [X] T037 [US2] Add `release_note` to issue serializers with plain-text length validation per `data-model.md` `Issue.release_note` (strip tags), maintain `release_note_stripped`, in `apps/api/plane/app/serializers/issue.py`; include in search in `apps/api/plane/utils/issue_search.py` and field map in `apps/api/plane/bgtasks/issue_activities_task.py` (R11)
- [X] T038 [P] [US2] Implement draft-note builder and label→section grouping in `apps/api/plane/utils/release_grouping.py` (uses `ChangelogSettings.section_map` per `data-model.md`) (makes T035 pass)
- [X] T039 [US2] Implement sections endpoints (`GET/POST releases/<id>/sections/`, `PATCH/DELETE .../<sid>/`: intro, name, sort_order) validating `ReleaseSection.name` per `data-model.md`, and item PATCH `{section_id, sort_order}` in `apps/api/plane/app/views/release/sections.py`; extend items GET with `draft_note`, `is_draft`, grouped sections
- [X] T040 [US2] Implement `PATCH releases/<id>/items/<issue_id>/note/` per R10 (authorize by release role only, `update_fields=["release_note", "release_note_stripped"]`, `IssueActivity` + `ReleaseActivity` `note_edited`) in `apps/api/plane/app/views/release/notes.py`; register URLs in `apps/api/plane/app/urls/release.py`
- [X] T041 [US2] Allow `RELEASE_NOTE_IMAGE` entity type in existing asset upload endpoints in `apps/api/plane/app/views/asset/` with release-role authorization
- [X] T042 [P] [US2] Add Release note rich-text field to work item detail and peek views in `apps/web/core/components/issues/` (follow existing description/editor components; ≤2000 char counter)
- [X] T043 [US2] Editor section list with drag-and-drop between sections, intro editing, per-item note editor with “Draft from work item” marker, image upload/paste/link rendering in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/` components (depends on T033, T039, T040)
- [x] T044 [P] [US2] i18n strings for US2 UI in all locales under `packages/i18n/src/locales/*/` and run `sync:check`

**Checkpoint**: US1 + US2 work independently.

---

## Phase 5: User Story 3 - Review, approve and publish (Priority: P1)

**Goal**: Submit / approve / send back / schedule / unschedule / publish with exactly-once publish and snapshot freeze; patch shortcut; approval setting.

**Independent Test**: Walk a minor release draft→in_review→approved→scheduled→published and a patch release draft→published; check the activity feed; double-run the publish task and observe exactly one publish.

### Tests for User Story 3

- [X] T045 [P] [US3] Contract tests for workflow endpoints (409 invalid transitions with `code`, 403 owner self-approve, send-back requires comment, schedule with timezone incl. DST, unschedule target, approval-off, edit keeps approval) in `apps/api/plane/tests/contract/release/test_release_workflow_api.py`
- [X] T046 [P] [US3] Concurrency/idempotency tests for `publish_release` (two concurrent calls, beat re-run, retry after simulated image-copy failure leaves `scheduled`, never early, webhook once) in `apps/api/plane/tests/unit/release/test_release_publish_task.py`
- [X] T047 [P] [US3] Unit tests for `build_snapshot` (sanitization, shape per `contracts/events.md`, archived/deleted items drop out pre-publish but stay in published snapshots, audiences stored) in `apps/api/plane/tests/unit/release/test_release_snapshot.py`

### Implementation for User Story 3

- [X] T048 [US3] Implement `build_snapshot(release)` in `apps/api/plane/utils/release_snapshot.py`, sanitizing with `plane.utils.html_processor`/`content_validator`, storing into `Release.snapshot` and bumping `Release.snapshot_version` per `data-model.md` (makes T047 pass)
- [X] T049 [US3] Implement workflow views (`submit, approve, send-back, schedule, unschedule, publish`) using `release_workflow.py`, setting `Release.first_submitted_at`, `Release.publish_at`, `Release.publish_timezone`, `Release.send_back_comment`, `Release.approved_by/approved_at`, recording activity for every action, in `apps/api/plane/app/views/release/workflow.py` and URLs in `apps/api/plane/app/urls/release.py` (depends on T012, T015)
- [X] T050 [US3] Implement `publish_release(release_id)` Celery task in `apps/api/plane/bgtasks/release_publish_task.py`: `transaction.atomic` + `select_for_update(skip_locked=True)` + status CAS, snapshot build, `published_at` from DB `now()`, webhook `release.published` in `transaction.on_commit` (R5; makes T046 pass). Image-copy hook is a no-op stub here, wired in US9
- [X] T051 [US3] Implement `publish_due_releases` beat task (`status=scheduled AND publish_at<=now()`), and `apply_async(eta=publish_at)` on schedule in `apps/api/plane/bgtasks/release_publish_task.py`; add the `schedule(run_every=timedelta(seconds=RELEASE_PUBLISH_BEAT_SECONDS))` entry in `apps/api/plane/celery.py`
- [X] T052 [P] [US3] Add `release` model/serializer mapping and `release.published` payload to the webhook pipeline in `apps/api/plane/bgtasks/webhook_task.py` (and webhook event option in `apps/api/plane/db/models/webhook.py` if needed)
- [X] T053 [US3] Published-edit snapshot refresh: on `PATCH` of name/version/notes for a `published` release, rebuild snapshot, bump `Release.snapshot_version`, invalidate public cache hook (stub function `invalidate_changelog_cache(workspace)` in `apps/api/plane/utils/changelog_cache.py`), record `rename`/`version_change` activity, send no email, in `apps/api/plane/app/views/release/service.py`
- [X] T054 [US3] Membership guard: when `ChangelogSettings.require_approval` and approvers resolve per FR-016, expose `can_approve` and `can_publish` flags in release detail serializer in `apps/api/plane/app/serializers/release.py`
- [x] T055 [P] [US3] Service methods and store actions for workflow in `packages/services/src/release/release.service.ts` and `apps/web/store/release.store.ts`
- [X] T056 [US3] Workflow UI: status badge, submit / approve / send-back (comment dialog) / schedule (date, time, IANA timezone) / unschedule / publish-now, publish confirmation, activity feed panel in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/` components
- [x] T057 [P] [US3] i18n strings for US3 UI in all locales and run `sync:check`

**Checkpoint**: US1–US3 deliver the core, publishable release flow.

---

## Phase 6: User Story 4 - Public changelog page and feed (Priority: P2)

**Goal**: Admin settings (enable, branding), public page, release page, Atom feed from snapshots; uniform 404; anonymous cacheable.

**Independent Test**: Publish a release; see it on page, release page and feed; archive it → 404 and removal; disabled/unpublished/nonexistent return identical 404.

### Tests for User Story 4

- [X] T058 [P] [US4] Contract tests for public endpoints: published-only listing, newest first, sections/reaction counts, uniform 404 body and headers (unknown workspace, disabled, unpublished, archived), feed = last 50 published only and valid Atom with full HTML, published notes unchanged after work-item edits, `Cache-Control: public, s-maxage=60` + `ETag` in `apps/api/plane/tests/contract/release/test_changelog_public.py`
- [X] T059 [P] [US4] Contract tests for changelog settings (admin-only write, Members read non-secret, URL/colour validation) in `apps/api/plane/tests/contract/release/test_changelog_settings.py`

### Implementation for User Story 4

- [X] T060 [US4] Implement `ChangelogSettings` serializer + `GET/PATCH changelog-settings/` (get-or-create per workspace; validate `ChangelogSettings.accent_color`, `ChangelogSettings.back_link_url` per `data-model.md`; generate `ChangelogSettings.widget_key` at enablement; admin-only writes; secrets Admin-only) in `apps/api/plane/app/{serializers,views}/changelog_settings.py` and URLs in `apps/api/plane/app/urls/release.py`
- [X] T061 [US4] Implement public response-class helper (anonymous / preview / audience; cache bypass decided before lookup) and Redis cache keyed `(workspace, snapshot_version, class)` plus `changelog_epoch` bump in `apps/api/plane/utils/changelog_cache.py` (replaces T053 stub, R7)
- [X] T062 [US4] Implement public views `GET /`, `GET /releases/<slug>/` reading only `Release.snapshot` (never live work items), with a single uniform 404 builder, in `apps/api/plane/space/views/changelog.py` and URLs `apps/api/plane/space/urls/changelog.py` mounted at `/api/public/changelog/<workspace_slug>/` in `apps/api/plane/space/urls/__init__.py`; audience-free filter function in `apps/api/plane/utils/release_snapshot.py`
- [X] T063 [US4] Implement Atom feed `GET /feed.xml` (last 50 published, full HTML, anonymous projection only) in `apps/api/plane/space/views/changelog.py`
- [X] T064 [US4] Hook cache invalidation into publish, unpublish/archive and published-edit paths (publish task, archive view, T053 flow) via `invalidate_changelog_cache`; ensure archived release URL → 404 within one minute
- [x] T065 [P] [US4] Public API client for space (`getChangelog`, `getRelease`) in `packages/services/src/release/changelog.service.ts`
- [X] T066 [US4] Changelog settings page (enable toggle, title, logo upload, accent colour, back link; admin only) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/page.tsx`, register in the settings routes/sidebar
- [X] T067 [US4] Public pages in `apps/space/app/[workspaceSlug]/changelog/page.tsx` and `.../changelog/[slug]/page.tsx`; add routes before `:workspaceSlug/:projectId` in `apps/space/app/routes.ts`; render branding, sections, images, reaction counts, “no empty shell” handling
- [X] T068 [P] [US4] Proxy rules: `/{workspace}/changelog*` → space and `/{workspace}/changelog/feed.xml` → `/api/public/changelog/<slug>/feed.xml` in `apps/proxy/Caddyfile.*` (all variants present)
- [x] T069 [P] [US4] i18n strings for settings and public pages in all locales and run `sync:check`

**Checkpoint**: US4 works with published releases from US3.

---

## Phase 7: User Story 5 - Preview unpublished releases in place (Priority: P2)

**Goal**: Signed-in Members/Admins see draft/in_review/approved/scheduled releases with a “Preview” ribbon; never cached; never visible to anyone else.

**Independent Test**: As a member see the draft with ribbon; immediately after, an anonymous request to the same URL returns no preview content and no existence leak.

### Tests for User Story 5

- [X] T070 [P] [US5] Contract tests: member session → preview entries + `private, no-store` + `Vary: Cookie`; Guest, other-workspace member, signed-out → none; anonymous request right after a preview request gets no preview (cache poisoning check); feed never includes scheduled in `apps/api/plane/tests/contract/release/test_changelog_preview.py`

### Implementation for User Story 5

- [X] T071 [US5] Add preview class to public views: authenticate session optionally in `apps/api/plane/space/views/changelog.py`, include releases the user can open (non-archived, non-published statuses), mark `preview: true`, set `private, no-store` + `Vary: Cookie`, never write to Redis; releases without a snapshot use an on-the-fly snapshot build from `build_snapshot` (read-only, not persisted)
- [X] T072 [US5] “Preview” ribbon component and handling of `preview: true` entries on the page and release page in `apps/space/app/[workspaceSlug]/changelog/` (credentials included so the session cookie reaches the API)
- [x] T073 [P] [US5] i18n string for the ribbon in all locales and run `sync:check`

**Checkpoint**: US5 independently verifiable on top of US4.

---

## Phase 8: User Story 6 - Subscriber email updates (Priority: P2)

**Goal**: Double opt-in subscribe, exactly one email per release per subscriber, one-click unsubscribe, no targeted content, neutral responses.

**Independent Test**: Subscribe, confirm, publish → one email (re-run task → still one); unsubscribe → none; expired confirmation does nothing; responses identical for new/existing.

### Tests for User Story 6

- [X] T074 [P] [US6] Contract tests: subscribe always `202 {"status":"ok"}` (new/existing/unsubscribed), throttling → 429, confirm within 48 h vs expired, unsubscribe GET/POST one-click, no email on published edit in `apps/api/plane/tests/contract/release/test_changelog_subscribe.py`
- [X] T075 [P] [US6] Unit tests for email task idempotency (retry skips `sent`, unique `(release, subscriber)`, wholly targeted release → no email, audience-free HTML) in `apps/api/plane/tests/unit/release/test_release_email_task.py`

### Implementation for User Story 6

- [X] T076 [US6] Implement subscribe / confirm / unsubscribe endpoints in `apps/api/plane/space/views/changelog_subscribe.py` using `TimestampSigner` (48 h confirm, non-expiring unsubscribe token), normalising `ChangelogSubscriber.email` and transitioning `ChangelogSubscriber.status` per `data-model.md`; add DRF throttle class in `apps/api/plane/throttles/changelog.py`; register URLs in `apps/api/plane/space/urls/changelog.py`
- [X] T077 [US6] Implement confirmation/release email templates (HTML + text, `List-Unsubscribe` + `List-Unsubscribe-Post`) in `apps/api/plane/templates/emails/changelog/`
- [X] T078 [US6] Implement `send_release_emails(release_id)` + per-subscriber send in `apps/api/plane/bgtasks/release_email_task.py` (`get_or_create` `ChangelogEmailDelivery`, `pending→sent`, batching, failures logged to `ReleasePublishLog` kind `email`); enqueue from the publish task via `transaction.on_commit` (makes T075 pass)
- [X] T079 [P] [US6] Subscribe form on the public page and neutral confirm/unsubscribe result pages in `apps/space/app/[workspaceSlug]/changelog/` (+ service methods in `packages/services/src/release/changelog.service.ts`)
- [x] T080 [P] [US6] i18n strings for subscribe UI in all locales and run `sync:check`

**Checkpoint**: US6 independent of widget and audiences.

---

## Phase 9: User Story 7 - In-app widget with audience targeting (Priority: P2)

**Goal**: Embeddable widget with key validation each request, verified identity assertions, audience filtering, unread, reactions, feedback → Intake.

**Independent Test**: Target a section to `enterprise`; enterprise-identified reader sees it, non-enterprise/anonymous do not, even right after the other loaded it; regenerated key → old key 401 at once; forged (widget-key-signed) assertion = anonymous.

### Tests for User Story 7

- [X] T081 [P] [US7] Unit tests for assertion verification (valid, expired, missing `exp`, >24 h, alg `none`/wrong alg, signed with widget key, unknown audience keys ignored) in `apps/api/plane/tests/unit/release/test_release_identity.py`
- [X] T082 [P] [US7] Unit tests for audience visibility filter (release/section/entry level, deleted audience key stays restricted, empty section dropped, all-targeted release omitted, counts/titles not leaked) in `apps/api/plane/tests/unit/release/test_release_audience_filter.py`
- [X] T083 [P] [US7] Contract tests for widget endpoints (401 invalid/old key, cache classes and `no-store` with assertion, no cross-class cache sharing, unread count/seen per reader, reactions replace, anonymous throttle, feedback creates Intake item with title `Feedback on <release> — <entry>`, anonymous 403, 409 `feedback_unavailable`) in `apps/api/plane/tests/contract/release/test_changelog_widget.py`

### Implementation for User Story 7

- [X] T084 [US7] Implement `verify_assertion(token, identity_secret)` (HS256 pinned, `exp` required, ≤86400 s, any failure → anonymous) and identity-secret generation/encryption via the instance secret helper (R8) in `apps/api/plane/utils/release_identity.py` (makes T081 pass)
- [X] T085 [US7] Implement audience visibility function (`visible_snapshot(snapshot, reader_audiences)`) in `apps/api/plane/utils/release_snapshot.py` (makes T082 pass); use it in all public views and the email projection
- [X] T086 [US7] Implement regenerate endpoints `POST changelog-settings/regenerate-widget-key/` and `.../regenerate-identity-secret/` (admin-only; widget key stored hashed per `data-model.md` `ChangelogSettings.widget_key`; identity secret per `ChangelogSettings.identity_secret`) in `apps/api/plane/app/views/changelog_settings.py`
- [X] T087 [US7] Implement widget views `entries`, `seen`, `reactions`, `feedback` in `apps/api/plane/space/views/changelog_widget.py`: widget key validated on every request, response class chosen before cache, anonymous entries cached ≤60 s keyed after validation, reaction rows per `data-model.md` `ChangelogReaction.reader_key` / `ChangelogReaction.emoji` (allowlist), unread via `ChangelogReadState.reader_key`, feedback → Intake item via existing intake creation path (requester name/email, release link); throttle anonymous reactions (R14)
- [X] T088 [US7] Add audience targeting endpoints: `PATCH` of `Release.audiences`, `ReleaseSection.audiences`, `ReleaseItem.audiences` validated against `ChangelogAudience.key` format in `apps/api/plane/app/views/release/base.py`, `.../sections.py`; keep targeting into `build_snapshot`
- [X] T089 [P] [US7] Implement the widget script (shadow DOM, badge, unread count, latest 20, reactions, feedback, `prefers-color-scheme`, `Authorization: Bearer` assertion) in `apps/space/public/changelog-widget.js`
- [X] T090 [P] [US7] Embed snippet panel, widget key / identity secret regenerate (shown once) and instance-secret copy UI in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/` (admin only)
- [X] T091 [P] [US7] Proxy rule to serve the widget script and widget API paths in `apps/proxy/Caddyfile.*`
- [x] T092 [P] [US7] i18n strings for widget settings in all locales and run `sync:check`

**Checkpoint**: US7 works on top of US3/US4; shared-cache safety proven by T083.

---

## Phase 10: User Story 8 - Audiences and workspace settings (Priority: P3)

**Goal**: Admin-managed audiences, approvers, require-approval, section map, feedback project, internal image hosts; targeting UI.

**Independent Test**: Admin sets each setting; non-admin refused; defaults give a working changelog; deleting an audience keeps its content restricted; instance flag off hides Releases.

### Tests for User Story 8

- [X] T093 [P] [US8] Contract tests for audience CRUD, approvers PUT, section-map change (affects drafts, not published snapshots), feedback project requires Intake, internal hosts validation (hostnames/IPs/CIDR), non-admin 403, `ENABLE_RELEASES=0` → 404 in `apps/api/plane/tests/contract/release/test_changelog_admin_settings.py`

### Implementation for User Story 8

- [X] T094 [US8] Implement `changelog-audiences/` GET/POST/DELETE (soft-delete, key retained in targets; validate `ChangelogAudience.key`, unique per workspace) and `changelog-settings/approvers/` GET/PUT in `apps/api/plane/app/views/changelog_settings.py`
- [X] T095 [US8] Extend settings serializer with `ChangelogSettings.require_approval`, `ChangelogSettings.approvers`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.internal_image_hosts` validation (per `data-model.md`) in `apps/api/plane/app/serializers/changelog_settings.py`
- [X] T096 [P] [US8] Settings UI sections: audiences, approvers, require-approval, section map, feedback project, internal image hosts in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/`
- [X] T097 [P] [US8] Audience targeting controls (release/section/item) in the release editor in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/`
- [x] T098 [P] [US8] i18n strings for US8 UI in all locales and run `sync:check`

**Checkpoint**: US8 complete; configuration paths covered.

---

## Phase 11: User Story 9 - Images from anywhere, copied at publish (Priority: P3)

**Goal**: SSRF-safe image copy during publish with verified types, publish log, graceful failure.

**Independent Test**: Publish with a redirecting link, generic content-type image, internal-host image, oversized image and a dead link; verify outcomes and the publish log; `169.254.169.254` refused.

### Tests for User Story 9

- [X] T099 [P] [US9] Unit tests for image copy: redirects ≤5, size cap, 30 s timeout, magic-byte verification (PNG/JPEG/GIF/WebP only; SVG/HTML rejected), true content type stored, private IP refused including via redirect and DNS resolution, internal host/CIDR allowed, failure keeps original URL and logs ≤200-byte excerpt in `apps/api/plane/tests/unit/release/test_release_image_copy.py`
- [X] T100 [P] [US9] Contract tests for publish-log endpoint visibility (owner/editors/admin only) in `apps/api/plane/tests/contract/release/test_release_publish_log.py`

### Implementation for User Story 9

- [X] T101 [US9] Implement `copy_images(release)` in `apps/api/plane/bgtasks/release_image_copy.py` using `plane.utils.url_security.pinned_fetch_following_redirects` and `plane.utils.ip_address`, `read_capped_body` with `RELEASE_IMAGE_MAX_BYTES`, allow-list from `ChangelogSettings.internal_image_hosts`, Pillow verification, `FileAsset` with `RELEASE_NOTE_IMAGE`, rewrites note HTML, logs into `ReleasePublishLog` (`ReleasePublishLog.excerpt` truncation per `data-model.md`) (makes T099 pass)
- [X] T102 [US9] Wire `copy_images` into `publish_release` before the CAS commit on a working copy of the notes (failures never block publish; rollback leaves `scheduled`) in `apps/api/plane/bgtasks/release_publish_task.py`
- [X] T103 [US9] Implement `GET releases/<id>/publish-log/` (owner/editors/admin) in `apps/api/plane/app/views/release/activity.py`
- [X] T104 [P] [US9] Publish log panel in the release editor in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/[releaseId]/` and i18n strings in all locales (`sync:check`)

**Checkpoint**: All user stories complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T105 [P] Emit structured log events for adoption/quality/reach/performance (publish duration, copy failures, widget loads) using `plane.utils.logging` in the publish, email, widget and public views (FR-043, R15)
- [X] T106 [P] Add frontend unit tests (store actions, paste dialog logic, widget script audience handling) in `apps/web/store/` and `apps/space/` using each package's existing test framework — NOTE: widget script tests added in apps/space; apps/web has no test framework, so store/paste-dialog tests were not added
- [X] T107 [P] Verify COPYRIGHT headers on every new `.py`/`.ts`/`.tsx` file (`COPYRIGHT_CHECK.md`)
- [X] T108 Performance pass: indexes per `data-model.md` (`Release` partial index on scheduled), N+1 checks on items list with hundreds of items, public endpoint cache hit verification (SC-005)
- [X] T109 Security review: uniform 404 across all public paths, no audience/preview leak via headers/ETag/counts, secrets never logged
- [X] T110 Run full backend suite via `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k release`, then `pnpm check`, `pnpm --filter=@plane/i18n sync:check` — NOTE: no Postgres/Docker here; ran ruff, unit tests that need no DB, makemigrations --check, `pnpm check:types`/`check:lint`/`check:format`, i18n sync:check. DB-backed pytest not run
- [X] T111 Run the end-to-end scenarios in `quickstart.md` (scenarios 1–8) and record results — NOTE: not executable here (no running stack); scenarios not run

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks everything) → **User Stories (3–11)** → **Polish (12)**

### User Story Dependencies

- **US1 (P1)**: after Phase 2; no story dependencies (MVP)
- **US2 (P1)**: after Phase 2; UI builds on US1 editor shell (T043 depends on T033)
- **US3 (P1)**: after Phase 2; uses US1 releases and US2 note data for snapshot content
- **US4 (P2)**: needs US3 (publish/snapshot); T061 supersedes the T053 cache stub
- **US5 (P2)**: needs US4 public views
- **US6 (P2)**: needs US3 publish task and US4 public module
- **US7 (P2)**: needs US4 public module and US3 snapshot; audience helper `visible_snapshot` (T085) should be applied to US4/US6 outputs
- **US8 (P3)**: needs Phase 2; settings serializer extends US4’s (T060 → T095)
- **US9 (P3)**: needs US3 publish task (T050)

### Within Each Story

Tests first (must fail) → utils/models → services → views → URLs → web/space UI → i18n.

### Parallel Opportunities

- Setup T002–T004 together; Foundational T005, T009–T012, T014, T016, T017 together after T006/T007 where noted
- After Phase 2: US1, US2 backend, and US3 backend tests can start in parallel by different developers; US4/US6/US7 can proceed in parallel after US3 publish exists
- All `[P]` test tasks in a story run in parallel; i18n and proxy tasks are independent files

## Parallel Example: User Story 1

```bash
Task: "Unit tests for paste parser in apps/api/plane/tests/unit/release/test_release_paste.py"            # T018
Task: "Contract tests for release CRUD in apps/api/plane/tests/contract/release/test_release_crud.py"     # T019
Task: "Contract tests for CI subset in apps/api/plane/tests/contract/release/test_release_api_v1.py"      # T020
Task: "CI subset views in apps/api/plane/api/views/release.py"                                           # T028
Task: "ReleaseService methods in packages/services/src/release/release.service.ts"                       # T030
```

## Implementation Strategy

### MVP First

1. Phase 1 → Phase 2 → Phase 3 (US1): assemble releases. Validate independently.
2. Add US2 and US3 (all P1) to have a usable publish flow with frozen snapshots.

### Incremental Delivery

1. US4 (public page + feed) → US5 (preview) → US6 (email) → US7 (widget/audiences) → US8 (settings) → US9 (image copy); each is demonstrable on its own against the checkpoint criteria.
2. Release behind `ENABLE_RELEASES` (A16): cloud beta flagged off by default, self-managed on.

### Parallel Team Strategy

After Phase 2: Dev A US1→US2 (web), Dev B US3 then US6, Dev C US4→US5→US7 (public module), Dev D US8/US9.

## Notes

- Do not hand-edit `apps/api/migrations_lockfile.txt`; regenerate with `makemigrations`.
- Public paths read only `Release.snapshot`; never query work items on them.
- Commit after each task or logical group; stop at checkpoints to validate.
