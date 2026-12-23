---
description: "Implementation tasks for Releases and Public Changelog"
---

# Tasks: Releases and Public Changelog

**Input**: Design documents from `/specs/001-releases-public-changelog/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/api.md`, `quickstart.md`

**Tests**: No standalone test tasks are included; the specification does not request a test-first workflow. Each story includes independent test criteria.

**Organization**: Tasks are grouped by user story so stories can be implemented and delivered incrementally.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks marked [P] in the same phase because they touch separate files and have no incomplete-task dependency.
- **[Story]**: User story association for traceability.
- Every implementation task names its target file path.

## Path Conventions

- API: `apps/api/plane/`
- Authenticated web client: `apps/web/`
- Public space client: `apps/space/`
- Feature design documents: `specs/001-releases-public-changelog/`

## Phase 1: Setup (Shared Domain Foundation)

**Purpose**: Add the shared release domain schema using the existing Django/PostgreSQL app.

- [X] T001 Create and export the Release, ReleaseEditor, ReleaseSection, ReleaseItem, ReleaseActivity, ChangelogSettings, and Audience models in `apps/api/plane/db/models/release.py` and `apps/api/plane/db/models/__init__.py`; implement Release required/nullable fields, lifecycle choices, timezone, snapshot, and derived version parsing per `data-model.md` (`Release.workspace`, `Release.owner`, `Release.name`, `Release.version`, `Release.target_date`, `Release.status`, `Release.publish_at`, `Release.publish_timezone`, `Release.submitted_at`, `Release.approved_at`, `Release.approved_by`, `Release.approval_comment`, `Release.published_at`, `Release.archived_at`, `Release.audience_keys`, `Release.published_snapshot`, `Release.first_published_at`, `Release.version_parse`); enforce editor membership and uniqueness per `data-model.md` (`ReleaseEditor.release`, `ReleaseEditor.member`, `ReleaseEditor.invited_by`); enforce section, item, and activity field rules per `data-model.md` (`ReleaseSection.release`, `ReleaseSection.name`, `ReleaseSection.introduction`, `ReleaseSection.position`, `ReleaseSection.audience_keys`, `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.position`, `ReleaseItem.added_by`, `ReleaseItem.audience_keys`, `ReleaseItem.published_snapshot`, `ReleaseActivity.release`, `ReleaseActivity.actor`, `ReleaseActivity.action`, `ReleaseActivity.created_at`, `ReleaseActivity.details`); enforce settings field validation per `data-model.md` (`ChangelogSettings.workspace`, `ChangelogSettings.enabled`, `ChangelogSettings.title`, `ChangelogSettings.logo_asset`, `ChangelogSettings.accent_color`, `ChangelogSettings.return_url`, `ChangelogSettings.approval_required`, `ChangelogSettings.approvers`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.allowed_internal_image_sources`); and enforce workspace-scoped audience fields per `data-model.md` (`Audience.workspace`, `Audience.key`, `Audience.display_name`).
- [X] T002 Generate the release-domain schema migration and update `apps/api/migrations_lockfile.txt` using the repository's Django migration workflow.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared authorization and rendering policies used by authenticated and public story endpoints.

- [X] T003 Implement reusable workspace, owner, editor, Admin, approver, and Guest access checks in `apps/api/plane/app/permissions/release.py`, enforcing the membership rules in `data-model.md` (`Release.owner`, `ReleaseEditor.member`, `ChangelogSettings.approvers`).
- [X] T004 Implement shared published-snapshot eligibility and public-content filtering helpers in `apps/api/plane/space/serializer/release.py`, filtering by `Release.status`, `Release.published_at`, `Release.audience_keys`, `ReleaseSection.audience_keys`, and `ReleaseItem.audience_keys` as defined in `data-model.md`.

**Checkpoint**: Domain schema, common permission checks, and public rendering policy are available to the story implementations.

---

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1)

**Goal**: Let workspace Members and Admins create and manage releases containing work items across projects, with delegated editors and ownership transfer.

**Independent Test**: Create a release as a Member, add items from two projects through search and pasted identifiers, identify malformed/unknown/cross-workspace entries, invite an editor outside one item's project, and verify both authorized users can edit and remove items. Confirm list filters, version sorting, duplicate handling, and ownership transfer activity.

### Implementation for User Story 1

- [X] T005 [P] [US1] Implement release list/create/read/update/archive serializers and services in `apps/api/plane/app/serializers/release.py` and `apps/api/plane/app/views/release/releases.py`; assign the creator as owner and start new releases in draft, validate `Release.version` per `data-model.md` (`Release.version`), sort parsed versions descending then target date ascending with unparsed versions last, apply status/project/owner/target-date filters, and make delete archive rather than hard-delete.
- [X] T006 [US1] Implement workspace release CRUD, filtering, and ordering routes in `apps/api/plane/app/urls/release.py` and register them in `apps/api/plane/app/urls.py`.
- [X] T007 [US1] Implement work-item search and pasted identifier/link resolution in `apps/api/plane/app/views/release/items.py` and `apps/api/plane/app/serializers/release.py`; enforce the 500-entry cap, workspace scoping, duplicate reporting, and `ReleaseItem.issue` uniqueness per `data-model.md` (`ReleaseItem.issue`).
- [X] T008 [US1] Implement release item add/remove and activity recording in `apps/api/plane/app/views/release/items.py`, recording actor and time in `ReleaseActivity` and allowing the same `Issue` in separate releases.
- [X] T009 [US1] Implement editor invitation/removal, ownership transfer, and activity endpoints in `apps/api/plane/app/views/release/collaborators.py`, validating active workspace membership and the unique active editor relation per `data-model.md` (`ReleaseEditor.member`).
- [X] T010 [P] [US1] Implement authenticated release API methods and typed request/response contracts in `apps/web/services/release.service.ts` and `apps/web/types/release.d.ts`.
- [X] T011 [US1] Implement release list filters, version/date sorting, create/edit form, and cross-project work-item search/paste review in `apps/web/app/(all)/[workspaceSlug]/releases/page.tsx` and `apps/web/components/releases/release-list.tsx`.
- [X] T012 [US1] Implement release detail item management, editor invitation, ownership transfer, and activity display in `apps/web/app/(all)/[workspaceSlug]/releases/[releaseId]/page.tsx` and `apps/web/components/releases/release-editor.tsx`.
**Checkpoint**: A Member can independently create and assemble a cross-project release and delegate release editing.

---

## Phase 4: User Story 2 - Draft and polish release notes (Priority: P1)

**Goal**: Provide reusable work-item Release notes, release-specific organization, section introductions, previews, and copied images.

**Independent Test**: Set a work-item Release note, verify it appears in a release, then verify an empty note produces a clearly labeled non-persisted draft. Edit a note through the release as a non-project-member editor and confirm Issue activity. Reorder and regroup items, add introductions, and verify supported images use reader-accessible copies while failed sources remain identifiable to editors.

### Implementation for User Story 2

- [X] T013 [US2] Add `release_note_json` and `release_note_html` to `Issue` in `apps/api/plane/db/models/issue.py`, generate its migration, and update `apps/api/migrations_lockfile.txt`; enforce normalization and the character cap per `data-model.md` (`Issue.release_note_json`, `Issue.release_note_html`).
- [X] T014 [US2] Extend issue serializers and detail/peek update handling in `apps/api/plane/app/serializers/issue.py` and the existing issue update view to accept Release notes under normal Issue edit permission, citing `data-model.md` (`Issue.release_note_json`, `Issue.release_note_html`).
- [X] T015 [US2] Implement release-item rendering and authorized shared Release note editing in `apps/api/plane/app/serializers/release.py` and `apps/api/plane/app/views/release/items.py`; expose issue metadata, generate a labeled title/first-paragraph draft without persisting it, and write both Issue and Release activity.
- [X] T016 [US2] Implement section create/edit/delete, default mappings of feature→New, improvement→Improved, bug→Fixed and unmapped→Other, item reorder/move, section introductions, and audience assignments in `apps/api/plane/app/views/release/sections.py` and `apps/api/plane/app/views/release/items.py`, enforcing `ReleaseSection.name`, `ReleaseSection.position`, and audience-key rules from `data-model.md` (`ReleaseSection.name`, `ReleaseSection.position`, `ReleaseSection.audience_keys`, `ReleaseItem.audience_keys`).
- [X] T017 [US2] Implement image upload and linked-image copying through the existing asset and URL safety utilities in `apps/api/plane/app/views/release/images.py`; validate redirects, allowed internal sources per `data-model.md` (`ChangelogSettings.allowed_internal_image_sources`), content type, and the 10 MB limit, and return failed-source metadata for editor display.
- [X] T018 [P] [US2] Implement the release editor's rich-text Release note, section organization, introductions, ordering, and image-source error UI in `apps/web/components/releases/release-editor.tsx` and `apps/web/components/releases/release-section-editor.tsx`.
- [X] T019 [P] [US2] Add Release note editing to work-item detail and peek views in `apps/web/components/issues/issue-detail/issue-release-note.tsx` and `apps/web/components/issues/issue-peek/issue-release-note.tsx`.
- [X] T020 [US2] Implement release preview rendering for notes, sections, item metadata, and images in `apps/web/components/releases/release-preview.tsx`.
**Checkpoint**: Shared work-item notes and release-specific sectioned content are independently editable and previewable.

---

## Phase 5: User Story 3 - Review and publish with an embargo (Priority: P1)

**Goal**: Support approval, review decisions, immediate or scheduled publication, embargo-safe snapshots, archive, and publication events.

**Independent Test**: Require approval, submit a major/minor release, approve it as a different approver, schedule it in a non-UTC timezone, and verify every anonymous surface hides it until its due time and exposes it after the worker runs. Also publish a patch release directly, unschedule an eligible release, edit a scheduled release without losing approval, archive a published release, and verify the configured event occurs once.

### Implementation for User Story 3

- [X] T021 [P] [US3] Implement lifecycle transition validation for submit, approve, return, publish, schedule, unschedule, and archive in `apps/api/plane/app/services/release_lifecycle.py`, enforcing `Release.status`, parsed `Release.version`, and `Release.publish_at`/`Release.publish_timezone` rules from `data-model.md` (`Release.status`, `Release.version`, `Release.publish_at`, `Release.publish_timezone`).
- [X] T022 [US3] Implement lifecycle action serializers and authenticated action endpoints in `apps/api/plane/app/views/release/lifecycle.py` and expose them from `apps/api/plane/app/urls/release.py`; require an eligible approver distinct from the owner and record each decision in release activity.
- [X] T023 [US3] Implement immutable public snapshot creation/refresh in `apps/api/plane/app/services/release_snapshot.py`, persisting `Release.published_snapshot` and stable `Release.first_published_at` per `data-model.md` (`Release.published_snapshot`, `Release.first_published_at`).
- [X] T024 [US3] Implement an atomic due-release Celery task and periodic schedule in `apps/api/plane/bgtasks/release_task.py` and `apps/api/plane/celery.py`, publishing due rows within the one-minute delivery target and dispatching downstream work after commit.
- [X] T025 [US3] Implement the first-publication `release.published` event and idempotent subscriber-announcement dispatch in `apps/api/plane/bgtasks/release_task.py` and the existing webhook task integration; prevent repeat sends/events on published edits using `Release.first_published_at` per `data-model.md` (`Release.first_published_at`).
- [X] T026 [US3] Implement authenticated release activity and permission-checked unpublished preview endpoints in `apps/api/plane/app/views/release/activity.py` and `apps/api/plane/app/views/release/preview.py`; mark previews explicitly and keep preview reads separate from public reads.
- [X] T027 [P] [US3] Implement review status, approval/return actions, schedule date/time/timezone selection, publish-now, unschedule, and archive controls in `apps/web/components/releases/release-review-panel.tsx` and `apps/web/components/releases/release-schedule-dialog.tsx`.
- [X] T028 [US3] Implement lifecycle action wiring and visible activity history in `apps/web/services/release.service.ts` and `apps/web/components/releases/release-activity.tsx`.
**Checkpoint**: Eligible releases follow the lifecycle and remain undisclosed until publication; publishing captures a stable snapshot and triggers one-time downstream work.

---

## Phase 6: User Story 4 - Read and subscribe to the public changelog (Priority: P1)

**Goal**: Deliver branded public release pages, RSS/Atom feeds, authorized preview, and confirmed subscriber emails.

**Independent Test**: Enable a branded changelog and publish releases with sections and images. Verify anonymous listing/detail and both feeds contain only public published content; confirm subscription, reject an expired confirmation, verify one announcement and one-click unsubscribe, and verify an authorized Member sees a labeled unpublished preview while unauthorized readers do not.

### Implementation for User Story 4

- [X] T029 [US4] Add subscriber and announcement persistence in `apps/api/plane/db/models/release.py` and export the models in `apps/api/plane/db/models/__init__.py`; enforce workspace-scoped normalized unique active email, subscriber status, hashed one-time confirmation/unsubscribe tokens and expiry, confirmation/unsubscribe timestamps, and 48-hour confirmation per `data-model.md` (`ReleaseSubscriber.workspace`, `ReleaseSubscriber.email`, `ReleaseSubscriber.status`, `ReleaseSubscriber.confirmation_token`, `ReleaseSubscriber.confirmation_token_expires_at`, `ReleaseSubscriber.unsubscribe_token`, `ReleaseSubscriber.confirmed_at`, `ReleaseSubscriber.unsubscribed_at`); enforce unique release/subscriber delivery and delivery timestamps/status per `data-model.md` (`ReleaseAnnouncement.release`, `ReleaseAnnouncement.subscriber`, `ReleaseAnnouncement.queued_at`, `ReleaseAnnouncement.sent_at`, `ReleaseAnnouncement.delivery_status`, `ReleaseAnnouncement.error_metadata`).
- [X] T030 [US4] Generate the subscriber and announcement migration and update `apps/api/migrations_lockfile.txt` through the Django migration workflow.
- [X] T031 [P] [US4] Implement public changelog list/detail serializers and views in `apps/api/plane/space/serializer/release.py` and `apps/api/plane/space/views/release.py`, reading only published snapshots, excluding targeted records and returning 404 for scheduled or archived releases.
- [X] T032 [US4] Implement RSS 2.0 and Atom rendering in `apps/api/plane/space/views/release.py` and `apps/api/plane/space/urls/release.py`, limiting each feed to 50 eligible releases and including full sanitized public notes.
- [X] T033 [US4] Implement double-opt-in, confirmation, and one-click unsubscribe endpoints in `apps/api/plane/space/views/release_subscriptions.py` and register them in `apps/api/plane/space/urls/release.py`; hash one-time tokens, enforce the 48-hour expiry, and avoid disclosing whether an email exists.
- [X] T034 [US4] Implement confirmation and announcement email templates in `apps/api/templates/emails/releases/confirmation.html` and `apps/api/templates/emails/releases/announcement.html`, rendering only public snapshot content with an unsubscribe link.
- [X] T035 [US4] Implement retry-safe confirmation and first-publication announcement tasks in `apps/api/plane/bgtasks/release_task.py`, delivering only to confirmed subscribers and using the unique announcement record to prevent duplicate delivery.
- [X] T036 [US4] Implement public changelog list and release detail routes and React views in `apps/space/app/routes.ts` and `apps/space/components/releases/public-changelog.tsx` and `apps/space/components/releases/public-release.tsx`.
- [X] T037 [P] [US4] Implement RSS/Atom and public changelog API client methods and response types in `apps/space/services/release.service.ts` and `apps/space/types/release.d.ts`.
- [X] T038 [US4] Implement subscription forms, confirmation result, feed links, and visible authorized preview state in `apps/space/components/releases/changelog-subscription.tsx` and the authenticated preview route in `apps/space/app/routes.ts`.
**Checkpoint**: Public pages, feeds, previews, and subscriber delivery expose eligible snapshot content with audience and embargo rules applied.

---

## Phase 7: User Story 5 - Show relevant updates in a product widget (Priority: P2)

**Goal**: Provide an embeddable widget with verified identity, audience-filtered entries, unread state, reactions, and feedback.

**Independent Test**: Configure the widget and issue identities with different audience sets. Verify anonymous and identified readers receive only eligible entries, unread state belongs to the verified reader, key rotation invalidates old keys/tokens, reactions can be changed but remain unique per reader/entry, feedback creates a linked Issue for verified readers, and anonymous feedback is denied.

### Implementation for User Story 5

- [X] T039 [US5] Add widget key digest/generation, reader state, reaction, and feedback persistence in `apps/api/plane/db/models/release.py`; enforce widget key generation and rotation metadata per `data-model.md` (`ChangelogSettings.widget_key`, `ChangelogSettings.widget_identity_key_digest`, `ChangelogSettings.widget_key_generation`); keep reader identity pseudonymous and unread state per `data-model.md` (`ReleaseReaderState.workspace`, `ReleaseReaderState.reader_key`, `ReleaseReaderState.last_seen_at`); enforce one reaction per reader/item and hide reader identifiers from counts per `data-model.md` (`ReleaseReaction.release_item`, `ReleaseReaction.reader_key`, `ReleaseReaction.reaction_value`, `ReleaseReaction.is_anonymous`, `ReleaseReaction.created_at`); and store feedback references/details under the verified-reader and configured-destination rule per `data-model.md` (`ReleaseFeedback.release`, `ReleaseFeedback.release_item`, `ReleaseFeedback.customer_name`, `ReleaseFeedback.customer_email`, `ReleaseFeedback.message`, `ReleaseFeedback.feedback_issue`, `ReleaseFeedback.created_at`).
- [X] T040 [US5] Generate the widget and reader-state migration and update `apps/api/migrations_lockfile.txt` through the Django migration workflow.
- [X] T041 [P] [US5] Implement widget identity exchange in `apps/api/plane/space/views/release_widget.py`, validating the current public key, private-key digest, customer claims, audience keys, expiry no more than 24 hours, and generation-bound signed tokens.
- [X] T042 [US5] Implement widget entry and read-watermark endpoints in `apps/api/plane/space/views/release_widget.py`, returning up to 20 eligible entries, aggregate reactions, appearance preference, and verified-reader unread state; treat invalid identity as anonymous.
- [X] T043 [US5] Implement anonymous/identified reaction create-change and verified feedback-to-Issue endpoints in `apps/api/plane/space/views/release_widget.py`, enforcing one active reaction per entry and denying anonymous feedback.
- [X] T044 [US5] Implement widget embed snippet/key generation and rotation APIs in `apps/api/plane/app/views/release/settings.py`, showing the private identity key only at generation and immediately invalidating prior key generations.
- [X] T045 [P] [US5] Implement public widget API client, identity token handling, and widget response types in `apps/space/services/release.service.ts` and `apps/space/types/release.d.ts`.
- [X] T046 [US5] Implement the embeddable What's new route, badge, entry list, light/dark appearance, unread count, and reaction/feedback controls in `apps/space/app/routes.ts` and `apps/space/components/releases/release-widget.tsx`.
- [X] T047 [US5] Implement Admin widget snippet and key-rotation controls in `apps/web/components/releases/widget-settings.tsx` and connect them through `apps/web/services/release.service.ts`.
**Checkpoint**: The widget supports verified targeted delivery and reader actions while preserving anonymous public eligibility.

---

## Phase 8: User Story 6 - Configure changelog access and audiences (Priority: P2)

**Goal**: Let Admins configure changelog branding, approval policy, approvers, label mapping, feedback destination, trusted image sources, and audiences, while enforcing workspace roles.

**Independent Test**: As an Admin, configure branding, approval requirement and approvers, section mappings, feedback destination, allowed internal image sources, and audiences. Verify settings are persisted and reflected in release approval, item grouping, image copying, and widget targeting. Confirm Members can use authorized Releases and Guests are denied.

### Implementation for User Story 6

- [X] T048 [P] [US6] Implement Admin-only settings read/update serializers and endpoints in `apps/api/plane/app/serializers/release.py` and `apps/api/plane/app/views/release/settings.py`, default approval to required, validate active Member/Admin approvers, return URL, section-map references, feedback project, and trusted image sources per `data-model.md` (`ChangelogSettings.approval_required`, `ChangelogSettings.approvers`, `ChangelogSettings.return_url`, `ChangelogSettings.section_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.allowed_internal_image_sources`).
- [X] T049 [US6] Implement Admin audience list/create/update/delete endpoints in `apps/api/plane/app/views/release/audiences.py`, validating unique workspace `Audience.key` and preventing invalid or still-referenced keys per `data-model.md` (`Audience.key`).
- [X] T050 [US6] Register settings and audience endpoints in `apps/api/plane/app/urls/release.py` and wire settings changes to the release approval, section mapping, feedback, and image-copy services.
- [X] T051 [P] [US6] Implement authenticated settings and audience API methods and types in `apps/web/services/release.service.ts` and `apps/web/types/release.d.ts`.
- [X] T052 [US6] Implement Admin settings pages for branding, approval policy, approvers, section mapping, feedback project, trusted image sources, and audience management in `apps/web/app/(all)/[workspaceSlug]/settings/releases/page.tsx` and `apps/web/components/releases/release-settings.tsx`.
- [X] T053 [US6] Enforce Guest denial and Member/Admin release access across web navigation and release routes in `apps/web/app/(all)/[workspaceSlug]/releases/layout.tsx` and the shared release permission integration.
**Checkpoint**: Admin configuration controls the shared release workflows and Guests cannot enter Releases.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Close cross-surface cache, performance, and operational behavior from the design.

- [X] T054 Implement public changelog cache freshness and invalidation on publication, published edit, and archive in `apps/api/plane/space/views/release.py` and the release snapshot service.
- [X] T055 Optimize public changelog and widget queries with the indexes defined in `apps/api/plane/db/models/release.py`, meeting the p95 delivery targets in `specs/001-releases-public-changelog/spec.md` (FR-034).
- [X] T056 Ensure public pages, RSS/Atom, email, and widget serialization share the same snapshot and audience policies in `apps/api/plane/space/serializer/release.py` and `apps/api/plane/bgtasks/release_task.py`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Creates and migrates the shared release domain schema.
- **Foundational (Phase 2)**: Depends on Phase 1 and blocks story endpoint work through shared access and rendering policies.
- **User Stories (Phases 3–8)**: Depend on the foundation. P1 stories are ordered before P2 stories; within those priority groups, stories should be completed in the order shown.
- **Polish (Phase 9)**: Depends on all desired user stories because it harmonizes public delivery and its performance behavior.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Starts after US1's release/item foundation; uses its release editor and item associations.
- **US3 (P1)**: Depends on US1 and US2 for release content and on settings/approver data from US6; approval flow can be integrated once settings endpoints are available.
- **US4 (P1)**: Depends on US3's publication snapshot and lifecycle. Its public read paths reuse Phase 2's eligibility policy.
- **US5 (P2)**: Depends on US3 publication snapshots and US6 audience definitions; widget key APIs are implemented in this phase.
- **US6 (P2)**: Depends on Phase 1 settings/audience models; its configuration drives approval (US3), widget targeting (US5), label grouping (US2), and image policy (US2).
- To keep the listed priority order, implement US3 with the default approval setting and use seeded approver/audience data for independent development before US6 settings UI is complete; finish integration after US6.

### Within Each User Story

- Implement persistence and API contracts before UI integration.
- Keep public content reads on `plane.space` and authenticated authoring/preview on `plane.app`.
- Use published snapshots for public delivery; never serialize live work-item data to public surfaces.
- Public pages, feeds, and email exclude audience-targeted content; the widget applies verified audience claims before serialization.

### Parallel Opportunities

- T005 (API implementation) and T010 (web API client/types) can proceed in parallel against the documented API contract; T011's page UI consumes T010.
- T018 and T019 can proceed in parallel after the Release note editor contract is settled.
- T021 and T027 can proceed in parallel after lifecycle actions are agreed; T031 and T037 can proceed in parallel against the public response contract.
- T041 and T045 can proceed in parallel against the widget identity contract; T046 consumes the completed client.
- T048 and T051 can proceed in parallel against the settings contract; T052 consumes the completed client.
- The independent [P] UI and client tasks within a story can be assigned separately from backend tasks when their API contract is settled.

## Parallel Example: User Story 1

```text
Task T005: Implement release API serializers and services in apps/api/plane/app/serializers/release.py and apps/api/plane/app/views/release/releases.py
Task T010: Implement authenticated release API methods and typed request/response contracts in apps/web/services/release.service.ts and apps/web/types/release.d.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 to assemble cross-project releases with authorized editors.
3. Validate US1 against its independent test criteria before expanding scope.

### Incremental Delivery

1. Deliver US1 release assembly and delegation.
2. Add US2 shared notes and release content editing.
3. Add US3 review, scheduling, publication snapshots, and embargo controls.
4. Add US4 public changelog, feeds, and opt-in email.
5. Add US5 targeted widget and reader actions.
6. Complete US6 workspace configuration and role controls, then integrate settings across stories.

### Parallel Team Strategy

After Phase 2, backend and frontend work can proceed in parallel within a story once the endpoint contract is agreed. Keep the public client and authenticated authoring work on their planned app boundaries.
