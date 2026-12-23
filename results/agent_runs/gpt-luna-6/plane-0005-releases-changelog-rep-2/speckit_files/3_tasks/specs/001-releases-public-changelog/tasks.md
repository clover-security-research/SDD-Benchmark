---

description: "Task list for Releases and Public Changelog"
---

# Tasks: Releases and Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/releases-api.md, and quickstart.md

**Tests**: Included because the implementation plan requires API unit/contract coverage and each specified user story defines independent acceptance criteria.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently after shared rollout foundations.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the same phase because it changes separate files and has no unfinished dependency.
- **[Story]**: User story mapping from spec.md (US1–US5).
- Each task names its implementation or test file path.

## Path Conventions

- API domain, authenticated, integration, and public endpoints: `apps/api/plane/`
- Workspace management UI: `apps/web/`
- Public changelog and widget UI: `apps/space/`
- English translation source and synchronized locales: `packages/i18n/src/locales/`
- API tests: `apps/api/plane/tests/{unit,contract}/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature availability boundary in the existing monorepo without changing any user story behavior.

- [ ] T001 Add the Releases instance configuration switch and Cloud rollout gate in `apps/api/plane/utils/instance_config_variables/extended.py`, using the rollout dates and defaults in `specs/001-releases-public-changelog/research.md`.
- [ ] T002 Add the workspace Releases navigation and feature-availability route guard in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/layout.tsx` and `apps/web/app/(all)/[workspaceSlug]/(projects)/_sidebar.tsx`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide shared API and public-content boundaries required before story-specific endpoints and pages can ship.

- [ ] T003 Create the release API module and register authenticated workspace, API-key integration, and public URL groups in `apps/api/plane/app/urls/releases.py`, `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/api/urls/releases.py`, `apps/api/plane/api/urls/__init__.py`, `apps/api/plane/space/urls/releases.py`, and `apps/api/plane/space/urls/__init__.py`.
- [ ] T004 [P] Create shared release authorization helpers for active workspace Member/Admin, owner/editor, and approver checks in `apps/api/plane/app/permissions/releases.py`; deny Guests and reuse these checks from session and API-key routes.
- [ ] T005 [P] Create the shared public release projection and visibility filter in `apps/api/plane/space/services/releases.py`; require enabled changelog, published status, non-archived state, and audience filtering before any anonymous serializer, feed, email, or widget consumes content.

**Checkpoint**: Route groups, feature gating, authorization, and a single public visibility boundary are in place; story implementations can proceed by priority.

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1) 🎯 MVP

**Goal**: Create workspace releases, add cross-project work items through search or bulk resolution, invite editors, and show usable release-note drafts.

**Independent Test**: Create a release with items from multiple projects, bulk-submit valid and invalid identifiers/links, invite a non-project-member editor, and verify unique successful items, unresolved input details, and generated unsaved note drafts.

### Tests for User Story 1

- [ ] T006 [P] [US1] Add unit and contract coverage for release create/list permissions, filters, version ordering, editor invitations, and 500-value bulk resolution in `apps/api/plane/tests/unit/test_release_management.py` and `apps/api/plane/tests/contract/test_releases_api.py`.
- [ ] T007 [P] [US1] Add API tests for cross-project item access, duplicate association handling, removal isolation, and unsaved title/description-derived note drafts in `apps/api/plane/tests/unit/test_release_items.py`.

### Implementation for User Story 1

- [ ] T008 [P] [US1] Add Release, ReleaseEditor, ReleaseItem, and ReleaseSection models with workspace scoping, uniqueness, status choices, and relationships in `apps/api/plane/db/models/release.py`; cite `data-model.md` fields Release.workspace, Release.name, Release.version, Release.slug, Release.target_date, Release.status, Release.owner, Release.editors, Release.scheduled_at, Release.published_at, Release.archived_at, Release.review_comment, Release.reviewed_by, Release.reviewed_at, Release.published_snapshot, Release.published_snapshot_version, ReleaseEditor.release, ReleaseEditor.member, ReleaseEditor.added_by, ReleaseEditor.created_at, ReleaseItem.release, ReleaseItem.issue, ReleaseItem.section, ReleaseItem.sort_order, ReleaseItem.published_snapshot, ReleaseItem.image_copy_status, ReleaseItem.diagnostic_metadata, ReleaseSection.release, ReleaseSection.name, ReleaseSection.normalized_name, ReleaseSection.sort_order, ReleaseSection.introduction_json, and ReleaseSection.introduction_html.
- [ ] T009 [US1] Register release models and extend Issue with release-note JSON, sanitized HTML, and text projections in `apps/api/plane/db/models/__init__.py` and `apps/api/plane/db/models/issue.py`; cite `data-model.md` fields Issue.release_note_json, Issue.release_note_html, and Issue.release_note_text for the 2,000-character validation boundary.
- [ ] T010 [US1] Generate the database migration for release entities and Issue release-note fields, then commit the generated migration and lockfile in `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`; preserve the unique release/issue and release/editor constraints defined in `data-model.md`.
- [ ] T011 [US1] Implement release serializers and services for create/list/detail, status/project/owner/target-date filters, semantic version sorting, and workspace scoping in `apps/api/plane/app/serializers/release.py` and `apps/api/plane/app/services/releases.py`.
- [ ] T012 [US1] Implement release CRUD and editor invite/removal endpoints with owner assignment, member validation, and release-level access independent of contributing project membership in `apps/api/plane/app/views/release.py` and `apps/api/plane/app/urls/releases.py`.
- [ ] T013 [US1] Implement work-item search and 1–500 identifier/link resolution, duplicate suppression, unresolved-value reporting, and release-local removal in `apps/api/plane/app/views/release_items.py` and `apps/api/plane/app/services/release_items.py`.
- [ ] T014 [US1] Implement release editor APIs that return item metadata and an unsaved draft from title plus first description paragraph when no saved Release note exists in `apps/api/plane/app/serializers/release_item.py` and `apps/api/plane/app/services/release_items.py`.
- [ ] T015 [P] [US1] Add release list/editor API clients and workspace MobX state for filters, editors, item search, bulk resolution results, and section/item ordering in `apps/web/services/releases.service.ts` and `apps/web/store/workspace/releases.store.ts`.
- [ ] T016 [US1] Build the release list, create flow, cross-project item picker, paste-resolution results, and editor invitation UI in `apps/web/app/(all)/[workspaceSlug]/(projects)/releases/page.tsx` and `apps/web/components/workspace/releases/release-list.tsx`.
- [ ] T017 [US1] Build the release editor item and section views with unsaved draft-note presentation, explicit save behavior, reorder/move controls, and item removal in `apps/web/components/workspace/releases/release-editor.tsx`.

**Checkpoint**: A Member/Admin can assemble and edit a cross-project draft release, and a release editor without contributing project membership can manage its items.

---

## Phase 4: User Story 2 - Write, review, and publish release notes (Priority: P1)

**Goal**: Configure approval, review releases, edit sections and notes, publish immediately or schedule by time zone, and maintain activity and stable published content.

**Independent Test**: Submit a release for review, approve it as a different authorized approver, schedule it in a selected time zone, and verify publication within one minute; separately publish a parsed patch release from draft without approval.

### Tests for User Story 2

- [ ] T018 [P] [US2] Add unit and contract tests for approval permissions, owner self-approval denial, patch bypass, return comments, schedule/unschedule transitions, activity, and published snapshots in `apps/api/plane/tests/unit/test_release_lifecycle.py` and `apps/api/plane/tests/contract/test_release_lifecycle_api.py`.
- [ ] T019 [P] [US2] Add tests for timezone normalization, due-release eligibility rechecks, idempotent publication, image-copy diagnostics, and no duplicate email on published edits in `apps/api/plane/tests/unit/test_release_publication.py`.

### Implementation for User Story 2

- [ ] T020 [P] [US2] Add ChangelogSettings, ChangelogApprover, and append-only ReleaseActivity models with workspace uniqueness, approved-user relationships, and bounded event details in `apps/api/plane/db/models/changelog_settings.py` and `apps/api/plane/db/models/release_activity.py`; cite `data-model.md` fields ChangelogSettings.workspace, ChangelogSettings.enabled, ChangelogSettings.title, ChangelogSettings.logo_asset, ChangelogSettings.accent_color, ChangelogSettings.back_to_product_url, ChangelogSettings.approval_required, ChangelogSettings.approvers, ChangelogSettings.section_map, ChangelogSettings.feedback_project, ChangelogSettings.internal_image_hosts, ChangelogSettings.widget_enabled, ChangelogSettings.widget_credential_encrypted, ChangelogSettings.widget_credential_rotated_at, ChangelogSettings.widget_embed_config, ChangelogApprover.settings, ChangelogApprover.member, ReleaseActivity.release, ReleaseActivity.actor, ReleaseActivity.event_type, ReleaseActivity.target_id, ReleaseActivity.details, and ReleaseActivity.created_at.
- [ ] T021 [US2] Add settings and activity models to `apps/api/plane/db/models/__init__.py`, generate their migration, and update `apps/api/migrations_lockfile.txt` with the generated migration graph.
- [ ] T022 [US2] Implement workspace admin settings APIs for approval policy, approvers, section map, feedback project, and image host allowlist in `apps/api/plane/app/serializers/changelog_settings.py`, `apps/api/plane/app/views/changelog_settings.py`, and `apps/api/plane/app/urls/releases.py`.
- [ ] T023 [US2] Implement lifecycle service and action endpoints for submit, approve, return, immediate publish, schedule, unschedule, archive, metadata edits, activity records, and owner self-approval protection in `apps/api/plane/app/services/release_lifecycle.py` and `apps/api/plane/app/views/release_lifecycle.py`.
- [ ] T024 [US2] Implement immutable-at-source public snapshot construction and atomic replacement when published content is edited in `apps/api/plane/space/services/releases.py` and `apps/api/plane/app/services/release_lifecycle.py`.
- [ ] T025 [US2] Implement scheduled-release sweeps, row-locked eligibility rechecks, one-minute publication cadence, and idempotent subscriber/integration dispatch in `apps/api/plane/bgtasks/release_publication_task.py` and `apps/api/plane/celery.py`.
- [ ] T026 [US2] Implement bounded, SSRF-safe remote image preparation using `pinned_fetch`, workspace internal-host allowlisting, persistent copy outcomes, and editor-visible diagnostics in `apps/api/plane/bgtasks/release_image_copy_task.py` and `apps/api/plane/app/services/release_images.py`.
- [ ] T027 [US2] Implement integration API-key create/list/add-item operations through the shared authorization and release services in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/serializers/release.py`, and `apps/api/plane/api/urls/releases.py`.
- [ ] T028 [P] [US2] Add settings, approval, publish, schedule, unschedule, archive, and activity API clients/store actions in `apps/web/services/releases.service.ts` and `apps/web/store/workspace/releases.store.ts`.
- [ ] T029 [US2] Build changelog settings, approval/review controls, timezone-aware scheduling, publication results, and activity timeline UI in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/changelog/page.tsx`, `apps/web/components/workspace/releases/changelog-settings.tsx`, `apps/web/components/workspace/releases/release-review-controls.tsx`, `apps/web/components/workspace/releases/release-schedule-form.tsx`, and `apps/web/components/workspace/releases/release-activity.tsx`.
- [ ] T030 [US2] Add English release management strings and synchronize every locale with matching keys in `packages/i18n/src/locales/en/navigation.json`, `packages/i18n/src/locales/en/workspace-settings.json`, `packages/i18n/src/locales/en/work-item.json`, and `packages/i18n/src/locales/<lang>/navigation.json`, `packages/i18n/src/locales/<lang>/workspace-settings.json`, and `packages/i18n/src/locales/<lang>/work-item.json`.

**Checkpoint**: Approval policy, lifecycle, image preparation, scheduling, and stable publication work from the authenticated management flow and integration API.

---

## Phase 5: User Story 3 - Read and follow the public changelog (Priority: P1)

**Goal**: Publish branded public release pages and RSS/Atom feeds, and let readers subscribe through confirmation and receive one public-content email per release.

**Independent Test**: Enable and brand a changelog, publish a release containing public and restricted content, verify public pages and feeds expose only public notes, then subscribe, confirm, publish another release, and verify one email with an unsubscribe link.

### Tests for User Story 3

- [ ] T031 [P] [US3] Add public API contract and unit coverage for published/archived/disabled visibility, newest-first output, RSS/Atom limits and timestamps, and exclusion of restricted content in `apps/api/plane/tests/contract/test_public_changelog_api.py` and `apps/api/plane/tests/unit/test_public_release_projection.py`.
- [ ] T032 [P] [US3] Add subscription and delivery tests for double opt-in expiry, generic subscription responses, one delivery per subscriber/release, public-only email bodies, and one-click unsubscribe in `apps/api/plane/tests/unit/test_changelog_subscriptions.py`.

### Implementation for User Story 3

- [ ] T033 [P] [US3] Add Subscriber and ReleaseDelivery models with normalized workspace email uniqueness, hashed expiring tokens, unsubscribe state, and unique subscriber/release delivery identity in `apps/api/plane/db/models/changelog_subscription.py`; cite `data-model.md` fields Subscriber.workspace, Subscriber.normalized_email, Subscriber.confirmed_at, Subscriber.confirmation_token_hash, Subscriber.confirmation_expires_at, Subscriber.unsubscribe_token_hash, Subscriber.unsubscribed_at, ReleaseDelivery.subscriber, ReleaseDelivery.release, ReleaseDelivery.state, ReleaseDelivery.attempt_metadata, and ReleaseDelivery.sent_at.
- [ ] T034 [US3] Register subscriber models, generate their migration, and update `apps/api/migrations_lockfile.txt` in `apps/api/plane/db/models/__init__.py` and `apps/api/plane/db/migrations/`.
- [ ] T035 [US3] Implement anonymous changelog/release JSON endpoints plus RSS 2.0 and Atom 1.0 feeds using the shared public projection and scheduled publication timestamps in `apps/api/plane/space/views/public_changelog.py`, `apps/api/plane/space/feeds/releases.py`, and `apps/api/plane/space/urls/releases.py`.
- [ ] T036 [US3] Implement subscription, 48-hour confirmation, unsubscribe, and publication email tasks using hashed tokens, rate limits, and unique delivery rows in `apps/api/plane/space/views/changelog_subscriptions.py`, `apps/api/plane/bgtasks/changelog_email_task.py`, `apps/api/plane/templates/emails/changelog/release-published.html`, `apps/api/plane/templates/emails/changelog/release-published.txt`, `apps/api/plane/templates/emails/changelog/subscription-confirmation.html`, and `apps/api/plane/templates/emails/changelog/subscription-confirmation.txt`.
- [ ] T037 [P] [US3] Add public changelog, release detail, feed, and subscription API clients and rendering state in `apps/space/services/changelog.service.ts` and `apps/space/store/changelog/changelog.store.ts`.
- [ ] T038 [US3] Build branded public changelog and release pages with newest-first releases, public sections, notes, images, and reaction counts in `apps/space/app/[workspaceSlug]/changelog/page.tsx`, `apps/space/app/[workspaceSlug]/changelog/[releaseSlug]/page.tsx`, and `apps/space/components/changelog/release-list.tsx`.
- [ ] T039 [US3] Build the public email subscription form and confirmation/unsubscribe completion routes in `apps/space/app/[workspaceSlug]/changelog/subscribe/page.tsx`, `apps/space/app/changelog/subscriptions/confirm/[token]/page.tsx`, `apps/space/app/changelog/subscriptions/unsubscribe/[token]/page.tsx`, and `apps/space/components/changelog/subscription-form.tsx`.

**Checkpoint**: Anonymous readers can access only current public content through pages and feeds; confirmed subscribers receive a single public-only update per release.

---

## Phase 6: User Story 4 - Preview and target announcements (Priority: P2)

**Goal**: Provide private authenticated previews and audience-targeted widget content, personalized reader state, reactions, and feedback.

**Independent Test**: Preview an unpublished release as an authorized workspace member on changelog and widget surfaces, then use two signed reader identities with different audiences and verify content, unread state, reactions, feedback access, and credential rotation behavior.

### Tests for User Story 4

- [ ] T040 [P] [US4] Add tests for private/no-store preview authorization, audience composition across release/section/item, and rejection of audience claims absent from validated identity tokens in `apps/api/plane/tests/unit/test_release_preview_audiences.py`.
- [ ] T041 [P] [US4] Add widget contract tests for signed identity expiry/workspace checks, personal unread state, one reaction per entry, anonymous feedback rejection, feedback linking, and credential rotation in `apps/api/plane/tests/contract/test_changelog_widget_api.py`.

### Implementation for User Story 4

- [ ] T042 [P] [US4] Add Audience, AudienceTarget, WidgetReaderState, WidgetEntryRead, ReleaseReaction, and ReleaseFeedback models with workspace uniqueness, exactly-one target constraint, and per-reader entry uniqueness in `apps/api/plane/db/models/release_audience.py` and `apps/api/plane/db/models/release_widget.py`; cite `data-model.md` fields Audience.workspace, Audience.key, Audience.display_name, AudienceTarget.release, AudienceTarget.section, AudienceTarget.release_item, AudienceTarget.audiences, WidgetReaderState.workspace, WidgetReaderState.reader_digest, WidgetReaderState.last_seen_at, WidgetEntryRead.reader_state, WidgetEntryRead.entry, ReleaseReaction.entry, ReleaseReaction.reader_digest, ReleaseReaction.anonymous_visitor_digest, ReleaseReaction.reaction_value, ReleaseReaction.created_at, ReleaseFeedback.entry, ReleaseFeedback.reader_digest, ReleaseFeedback.external_requester_display, ReleaseFeedback.external_requester_email, ReleaseFeedback.body, ReleaseFeedback.created_at, and ReleaseFeedback.issue; the requester fields implement the external requester display/email metadata defined in `data-model.md`.
- [ ] T043 [US4] Register audience and widget models, generate their migration, and update `apps/api/migrations_lockfile.txt` in `apps/api/plane/db/models/__init__.py` and `apps/api/plane/db/migrations/`.
- [ ] T044 [US4] Implement audience administration, release/section/item targeting, audience-composed public filtering, and authorized private preview APIs with `private, no-store` caching in `apps/api/plane/app/views/release_audiences.py`, `apps/api/plane/app/views/release_preview.py`, and `apps/api/plane/space/services/releases.py`.
- [ ] T045 [US4] Implement encrypted widget credential generation/rotation, short-lived signed identity validation, widget entries, personal unread counts, reactions, and identified-reader feedback issue creation in `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/space/services/changelog_widget.py`.
- [ ] T046 [US4] Implement authenticated changelog and widget preview rendering with a visible Preview indicator and no shared caching in `apps/space/app/[workspaceSlug]/changelog/preview/page.tsx` and `apps/space/components/changelog/preview-banner.tsx`.
- [ ] T047 [US4] Implement audience-targeted widget content, identity token forwarding, unread indicators, reaction controls, and feedback submission in `apps/space/components/changelog/widget/widget.tsx`; add admin credential and embed configuration in `apps/web/components/workspace/releases/widget-settings.tsx`.

**Checkpoint**: Authorized members can preview unpublished content privately; identified readers see only matching audiences and maintain personal interaction state.

---

## Phase 7: User Story 5 - Add release notes while doing project work (Priority: P2)

**Goal**: Let project contributors maintain customer-facing Release notes on work-item detail/peek and make those notes available to release editors without project membership.

**Independent Test**: Edit an item's Release note as an authorized project contributor, add the item to a release, and verify a release editor outside that project can refine the note and see the change in work-item activity.

### Tests for User Story 5

- [ ] T048 [P] [US5] Add unit and contract tests for issue edit permission, 2,000-character rich-text validation, detail/peek persistence, release-editor cross-project edits, activity, and section mapping in `apps/api/plane/tests/unit/test_issue_release_notes.py` and `apps/api/plane/tests/contract/test_issue_release_note_api.py`.

### Implementation for User Story 5

- [ ] T049 [P] [US5] Implement Release note read/write serializers and detail/peek endpoint integration with issue edit authorization, sanitization, validation, and issue activity recording in `apps/api/plane/app/serializers/issue_release_note.py` and `apps/api/plane/app/views/issue/release_note.py`.
- [ ] T050 [P] [US5] Add Release note editor fields and save behavior to work-item detail and peek views in `apps/web/components/issues/issue-detail/release-note-editor.tsx` and `apps/web/components/issues/peek-overview/release-note-editor.tsx`.
- [ ] T051 [US5] Connect release editor note saves to the shared Issue Release note service and map configured labels to New/Improved/Fixed sections with unmapped items in Other in `apps/api/plane/app/services/release_items.py` and `apps/web/components/workspace/releases/section-mapping.ts`.

**Checkpoint**: A project contributor can author a note from the work-item UI, and an authorized release editor can refine it from a release without project membership.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story rollout, localization, and end-to-end acceptance readiness.

- [ ] T052 Verify every constrained data-model field cited by implementation tasks has an explicit `data-model.md` entity-field citation in `specs/001-releases-public-changelog/tasks.md`.
- [ ] T053 Execute the applicable end-to-end scenarios and repository quality commands documented in `specs/001-releases-public-changelog/quickstart.md`, recording any required fixes in their implementation tasks.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Start immediately; the rollout gate precedes feature routes and UI entry points.
- **Foundational (Phase 2)**: Depends on Setup and blocks story API work because every endpoint requires route registration, shared permissions, and the common public projection.
- **User Stories (Phase 3+)**: Depend on Foundational. Complete in priority order for MVP delivery; US1, US2, and US3 are P1. US4 and US5 are P2 and can begin after their shared model/API prerequisites are ready.
- **Polish (Phase 8)**: Depends on the user stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Uses US1 release/item entities and editing services. Its lifecycle work can begin alongside US1 model work, but release workflow integration requires US1 APIs.
- **US3 (P1)**: Uses the published snapshot and settings behavior from US2. Public pages can be built against the projection contract while lifecycle publication is in progress; end-to-end validation depends on US2 publication.
- **US4 (P2)**: Extends US2 settings and US3 public projection; widget/audience authorization must compose with their lifecycle and visibility rules.
- **US5 (P2)**: Uses the Issue Release note field from US1 and release editor APIs from US1; the work-item UI can be implemented independently once the API contract is available.

### Within Each User Story

- Tests are separate and can be authored in parallel before implementation; verify behavior through the stated independent test criteria.
- Create/extend data models and migrations before endpoints that depend on them.
- Implement domain services and authorization before wiring route handlers and UI.
- Build UI API clients independently from backend implementation once the contract is stable; integrate at each story checkpoint.

### Parallel Opportunities

- T003–T005 can be split across route registration, authorization, and public projection after T001 is defined.
- US1: T006 and T007 can be written in parallel; T015 can proceed independently from backend serializers after the API contract is fixed.
- US2: T018 and T019 can be authored in parallel; T025 image/publication workers and T028 client work can proceed separately after the lifecycle contract is set.
- US3: T031, T032, and T037 can proceed in parallel; public API/feed implementation and public UI use the shared projection contract.
- US4: T040 and T041 can be authored in parallel; admin audience UI and public widget UI can proceed after widget API shapes are set.
- US5: T048 and T050 can proceed in parallel; API validation and work-item editor UI integrate through the issue Release note contract.
- Different stories can be assigned to separate contributors after Phase 2, observing the story dependencies above.

## Parallel Example: User Story 1

```bash
# Write story tests in parallel:
Task: "Add release management API coverage in apps/api/plane/tests/unit/test_release_management.py and apps/api/plane/tests/contract/test_releases_api.py"
Task: "Add cross-project item and note-draft tests in apps/api/plane/tests/unit/test_release_items.py"

# After the API contract is stable, implement client state separately:
Task: "Add release API clients and MobX state in apps/web/services/releases.service.ts and apps/web/store/workspace/releases.store.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 rollout gate and Phase 2 shared API foundations.
2. Complete US1 models, API, and workspace release list/editor.
3. Validate cross-project assembly, mixed bulk resolution, invited editor access, and note drafts independently.
4. Ship the assembly workflow as the MVP increment; continue with lifecycle and public delivery for the customer-facing changelog release.

### Incremental Delivery

1. Deliver US1 cross-project assembly and release editing.
2. Add US2 review, scheduling, publication snapshots, and integration operations.
3. Add US3 public pages, feeds, and confirmed subscriber delivery.
4. Add US4 previews, audiences, and personalized widget behavior.
5. Add US5 work-item detail/peek Release note authoring and verify both authoring paths share the same note.

### Parallel Team Strategy

1. Complete rollout, route, permission, and projection foundations together.
2. Assign US1, US2 lifecycle, and US3 public surfaces to separate contributors once their contracts and shared models are agreed.
3. Assign US4 audience/widget work after projection rules are stable and US5 work-item UI after the shared note API is ready.

## Notes

- `[P]` marks tasks that can run concurrently without editing the same files or depending on incomplete work.
- Story labels map implementation work to the five user stories in `spec.md`.
- `data-model.md` is canonical for field constraints. Tasks implementing constrained fields cite the exact `Entity.field` names and avoid duplicating the canonical constraint prose.
- Migration tasks must use Django `makemigrations` and update the generated `apps/api/migrations_lockfile.txt` as required by repository guidance.
- Locale updates must retain the English key set across all locales.
