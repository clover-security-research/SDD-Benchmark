---
description: "Implementation tasks for Releases & Public Changelog"
---

# Tasks — Releases & Public Changelog

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — `- [ ] T### [P?] [US#?] Action with repository path`. Parallel tasks use separate files and can run alongside the named peers once their prerequisites are complete.

## Phase 1 — Setup

- [X] T001 Verify pinned tooling and the local API, worker, Beat, Space, Web, cache and private storage setup using `docker-compose-local.yml`, `docker-compose-test.yml` and `specs/001-releases-public-changelog/quickstart.md`. Prepare email capture and an idempotent test transport for delivery validation.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Write rollout and membership unit tests in `apps/api/plane/tests/unit/test_release_access.py` for active members, admins, guests, disabled instances and UTC Cloud beta/GA boundaries.
- [X] T003 [P] Define shared release objects, request payloads and viewer permissions from the interface contracts in `packages/types/src/release.ts` and export them from `packages/types/src/index.ts`.
- [X] T004 Implement shared access policy in `apps/api/plane/utils/release_access.py` and instance defaults/configuration in `apps/api/plane/license/api/views/instance.py`. Gate session, automation, worker, Space and asset entry points consistently. Implement Cloud beta from 2027-03-08 and GA from 2027-04-19, and default-on self-managed 1.15 with an instance override (FR-033).
- [X] T005 Implement release schema and exports in `apps/api/plane/db/models/release.py` and `apps/api/plane/db/models/__init__.py`. Implement `Release.workspace`, `Release.name`, `Release.raw_version`, `Release.parsed_version`, `Release.target_date`, `Release.owner`, `Release.status`, `Release.approval_provenance`, `Release.requested_utc_publication_minute`, `Release.source_time_zone`, `Release.schedule_generation`, `Release.published_time`, and `Release.audience_memberships` per [data-model.md, Release](data-model.md). Preserve historical attribution. Add the current publication reference with its target model in T027.
- [X] T006 Add workspace settings, audience, editor and approver models in `apps/api/plane/db/models/changelog.py` and register them in `apps/api/plane/db/models/__init__.py`. Implement `ReleaseEditor.release`, `ReleaseEditor.member`, `Approver.workspace`, `Approver.member`, `ChangelogSettings.workspace`, `ChangelogSettings.enabled`, `ChangelogSettings.branding`, `ChangelogSettings.back_link`, `ChangelogSettings.feedback_project`, `ChangelogSettings.embed_generation`, `ChangelogSettings.signing_generation`, `ChangelogSettings.public_generation`, `Audience.workspace`, `Audience.key`, and `Audience.display_name` per [data-model.md, ReleaseEditor / Approver and Changelog settings / Audience](data-model.md). Apply existing-workspace defaults and reserve retired audience keys.
- [X] T007 Add placement and activity records in `apps/api/plane/db/models/release.py`. Implement `Section.release`, `Section.title`, `Section.introduction`, `Section.position`, `Section.audience_memberships`, `Placement.release`, `Placement.section`, `Placement.issue`, `Placement.position`, `Placement.audiences`, and `Activity.actor`, `Activity.action`, `Activity.time`, `Activity.identifiers` per [data-model.md, Section, Placement and Activity](data-model.md). Enforce scope and append-only activity.
- [X] T008 Generate foundational migrations with Django in `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt` through makemigrations.

## Phase 3 — User Story 1 — Assemble a cross-project release (P1)

**Goal** — Create, find and assemble releases across projects, including through acting-user automation.

**Independent test** — Search in two member projects, paste 46 valid items across five plus one unknown, reuse an item in a second release, and confirm an invited editor can edit it.

- [X] T009 [P] [US1] Add tests for Web list/create/detail, search/paste, removal, ownership and editor management, activity and API-key create/add contracts in `apps/api/plane/tests/unit/test_release_assembly.py`. Cover ordering, guests, cross-workspace references, duplicates, malformed links, 501 inputs and foreign input error redaction.
- [X] T010 [P] [US1] Add frontend unit coverage of indexed paste results and list filters in `apps/web/components/releases/assembly.test.tsx`.
- [X] T011 [US1] Implement workspace roles, filtering/order, ownership transfer, editor invitations, default sections and activity writes in `apps/api/plane/utils/release_assembly.py`. Seed `Section.title` and `Section.position` per [data-model.md, Section](data-model.md). Implement parsed version ordering and badge data per FR-001 and the spec ordering assumptions.
- [X] T012 [US1] Implement member-project search using `apps/api/plane/utils/issue_search.py` and bulk local identifier/link resolution in `apps/api/plane/utils/release_items.py`. Enforce the paste bound before writes, attach atomically, report indexed errors and already-present entries, and audit additions/removals by identifier. Resolve duplicates per `Placement.release` and `Placement.issue` in [data-model.md, Placement](data-model.md).
- [X] T013 [US1] Expose session collection, detail, search, paste, removal, editors, transfer and activity contracts in `apps/api/plane/app/views/release.py`, `apps/api/plane/app/serializers/release.py`, `apps/api/plane/app/urls/release.py` and `apps/api/plane/app/urls/__init__.py`. Return release-scoped projections and contract errors.
- [X] T014 [P] [US1] Mount acting-user automation create and add using the shared services in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/urls/release.py` and `apps/api/plane/api/urls/__init__.py` after T012.
- [X] T015 [P] [US1] Wire Web workspace navigation, list, detail, permissions, version badge, filters and assembly actions in `apps/web/app/routes/core.ts`, `apps/web/components/releases/assembly.tsx`, `apps/web/services/release.service.ts` and `apps/web/store/release.store.ts` against the published contracts after T012.

## Phase 4 — User Story 2 — Write and organize notes (P1)

**Goal** — Edit one shared work-item note, organize the release and prepare publication images.

**Independent test** — Seed authored and blank notes, verify mapped/labeled drafts and cross-project write-through with both activity records, then validate image copies and failure placeholders using staged content.

- [X] T016 [P] [US2] Add tests for the existing issue mutation, placement and section contracts, shared note boundaries, mapping/order, image staging and restricted diagnostics in `apps/api/plane/tests/unit/test_release_authoring.py`.
- [X] T017 [P] [US2] Test the visible-character limit, generated-draft label and editor interactions in `apps/web/components/releases/notes.test.tsx`.
- [X] T018 [P] [US2] Persist and validate `IssueNote.issue`, `IssueNote.document` and `IssueNote.sanitized_representation` per [data-model.md, Issue note](data-model.md) in `apps/api/plane/db/models/issue.py` and `apps/api/plane/utils/release_notes.py`. Use an empty default and the same 2,000-visible-character validator for both writes. Expose the field through `apps/api/plane/app/serializers/issue.py` with existing issue edit permissions.
- [X] T019 [P] [US2] Implement image persistence and restricted diagnostics in `apps/api/plane/db/models/release_image.py`. Implement `ImageAsset.workspace`, `ImageAsset.source_reference`, `ImageAsset.staged_revision`, `ImageAsset.entry`, `ImageAsset.private_object_key`, `ImageAsset.content_type`, `ImageAsset.size`, `ImageAsset.processing_state`, `ImageCopyOutcome.redacted_source`, `ImageCopyOutcome.status` and `ImageCopyOutcome.failure_reason` per [data-model.md, Image asset / copy outcome](data-model.md).
- [X] T020 [P] [US2] Wire a common rich-text note field beneath description in `apps/web/components/issues/issue-detail/root.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`, backed by `apps/web/components/releases/note-field.tsx` and the existing Plane editor.
- [X] T021 [US2] Implement attached-item note writes with both activity records, row metadata and labeled fallback, section introductions and reorder, and admin section mapping in `apps/api/plane/app/views/release.py`, `apps/api/plane/app/serializers/release.py` and `apps/api/plane/utils/release_sections.py`. Apply `Section.introduction`, `Section.position`, `Placement.position` and workspace ordered label rules per [data-model.md, Section and Placement](data-model.md).
- [X] T022 [US2] Implement uploads, pasted images and authorized connector copying for FR-012 and FR-034 in `apps/api/plane/bgtasks/release_images.py` using `apps/api/plane/utils/url_security.py` and private storage from `apps/api/plane/settings/storage.py`. Validate bytes including generic binary responses, apply the time/size/redirect limits and operator authorization throughout retrieval, and bind safe placeholders and diagnostics to failed copies. Add the operator and workspace source settings and restricted publish log in `apps/api/plane/license/api/views/instance.py` and `apps/api/plane/app/views/release.py`.
- [X] T023 [US2] Register image models and generate authoring migrations and lockfile in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`.
- [X] T024 [US2] Integrate editor, visible drafts, drag/reorder, introductions, uploads and publish log in `apps/web/components/releases/notes.tsx` and mapping/source settings in `apps/web/components/releases/settings.tsx`.

## Phase 5 — User Story 3 — Review, preview, and publish on time (P1)

**Goal** — Review and schedule a release, preview it privately, or publish an eligible patch immediately.

**Independent test** — Return and approve a minor release with distinct actors, preview all three surfaces, validate embargo and the selected launch minute, then retry patch publication and verify one immutable snapshot and dispatch.

- [X] T025 [P] [US3] Cover review/schedule/action and preview/asset contracts, role and self-review rules, DST cases, policy changes, concurrent retries, staging and outbox recovery in `apps/api/plane/tests/unit/test_release_publication.py` and `apps/api/plane/tests/integration/test_release_embargo.py`.
- [X] T026 [P] [US3] Cover schedule errors, approval actions and preview ribbon in `apps/web/components/releases/review.test.tsx` and `apps/space/components/changelog/preview.test.tsx`.
- [X] T027 [US3] Implement `Release.current_publication` per [data-model.md, Release](data-model.md) and `Publication.release`, `Publication.revision`, `Publication.publication_time`, `Publication.stable_feed_id`, `Publication.audiences`, `Publication.sections`, `Publication.entries`, `Outbox.revision`, `Outbox.retry_state` and `Outbox.provider_idempotency_key` per [data-model.md, Publication and Outbox](data-model.md) in `apps/api/plane/db/models/release_publication.py`. Add the due index on `Release.status` and `Release.requested_utc_publication_minute`, register models, and generate Django migrations and lockfile in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`.
- [X] T028 [US3] Implement audited transitions and named-zone conversion in `apps/api/plane/utils/release_lifecycle.py` following [data-model.md lifecycle](data-model.md). Cover approval defaults and eligibility, return comments, patch bypass, edit provenance, schedule cancellation and unschedule restoration, and stage content generations when notes change.
- [X] T029 [US3] Implement locked publication in `apps/api/plane/utils/release_publication.py` with due minute, eligibility and generation rechecks. Bind validated assets or placeholders to the captured content. Commit the sanitized immutable snapshot, generation update, audit, and outbox together. Implement due tasks, reconciliation and idempotent workspace dispatch in `apps/api/plane/bgtasks/release_publication.py` and `apps/api/plane/celery.py`.
- [X] T030 [P] [US3] Expose review settings and actions and wire Web review, schedule and preview controls in `apps/api/plane/app/views/release.py` and `apps/web/components/releases/review.tsx` after T029.
- [X] T031 [P] [US3] Build authorized page, detail and widget previews with private no-store responses and entitlement-checked asset serving in `apps/api/plane/space/views/release_preview.py`, `apps/api/plane/space/urls/release_preview.py`, `apps/api/plane/space/urls/__init__.py`, `apps/space/app/routes.ts` and `apps/space/components/changelog/preview.tsx` after T029. Use existing Plane sessions, eligibility at request time and a Preview ribbon on all three surfaces. Add a minimal published availability read for the embargo checkpoint, reused by the full public projection in T036.

## Phase 6 — User Story 4 — Follow a public changelog (P2)

**Goal** — Read a branded changelog, subscribe, and follow current published releases across page, feed and email.

**Independent test** — Confirm a subscriber and publish mixed targeted/public notes. Compare page, feed and email, then correct and archive the release against warm caches.

- [X] T032 [P] [US4] Test settings, page/detail/feed, subscription, correction and archive contracts in `apps/api/plane/tests/unit/test_changelog_delivery.py` and retry/reconciliation in `apps/api/plane/tests/integration/test_release_announcements.py`.
- [X] T033 [P] [US4] Test branded rendering and the subscription form in `apps/space/components/changelog/public.test.tsx`.
- [X] T034 [US4] Implement `ReleaseVersionAlias.workspace`, `ReleaseVersionAlias.normalized_slug`, `ReleaseVersionAlias.release`, `ReleaseVersionAlias.current`, `Subscriber.workspace`, `Subscriber.normalized_email`, `Subscriber.state`, `Subscriber.confirmation_token`, `Subscriber.unsubscribe_token`, `Subscriber.expiry`, `Subscriber.timestamps`, `Announcement.release`, `Announcement.subscriber`, `Announcement.retry_state` and `Announcement.provider_idempotency_key` per [data-model.md, ReleaseVersionAlias, Subscriber and Announcement](data-model.md) in `apps/api/plane/db/models/changelog_delivery.py`. Register models and generate Django migrations and lockfile in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`.
- [X] T035 [US4] Implement branding, enable/disable, correction, archive and historical slug resolution in `apps/api/plane/utils/changelog_settings.py` and `apps/api/plane/app/views/release.py`. Enforce roles, preserve immutable notes and stable feed IDs, audit edits and archival, and increment public generation in the same transaction. Expose branding controls in `apps/web/components/releases/settings.tsx`.
- [X] T036 [US4] Extend the publication availability read from T031 with ancestor-aware public and identified projection, current-generation cache lookup at the serving edge, and entitlement-aware asset reads in `apps/api/plane/utils/changelog_projection.py` and `apps/api/plane/utils/changelog_cache.py`. Exclude hidden metadata and omit private responses from shared caches. Apply current release and changelog state to every read.
- [X] T037 [P] [US4] Serve public list, version detail, alias redirects, RSS 2.0 and assets in `apps/api/plane/space/views/changelog.py`, `apps/api/plane/space/urls/changelog.py`, `apps/api/plane/space/urls/__init__.py`, `apps/space/app/routes.ts` and `apps/space/components/changelog/public.tsx` after T036. Register explicit routes before the project fallback and show newest-first public notes and visible reaction counts.
- [X] T038 [P] [US4] Implement generic subscription acknowledgement, confirmation and one-click unsubscribe in `apps/api/plane/space/views/changelog_subscription.py` and `apps/space/components/changelog/subscribe.tsx` after T036. Add outbox fan-out and idempotent provider submission/reconciliation in `apps/api/plane/bgtasks/changelog_email.py`, checking current subscription and changelog state at send time and projecting current public content and URL. Gate subscriber delivery on a transport that supports both guarantees.
- [X] T039 [US4] Mount subscription endpoints and integrate the form in `apps/api/plane/space/urls/changelog.py` and `apps/space/components/changelog/public.tsx` after T037 and T038.

## Phase 7 — User Story 5 — Read and respond to targeted widget entries (P2)

**Goal** — Embed a changelog widget with audience-aware content, unread state, reactions and Intake feedback.

**Independent test** — Compare anonymous, matching, nonmatching and expired identities on a separate origin. Verify unread state, reaction replacement, attributed Intake feedback and immediate rejection after credential rotation.

- [X] T040 [P] [US5] Test embed authorization, claims, visibility, targeted assets, reads, reactions and feedback contracts in `apps/api/plane/tests/unit/test_changelog_widget.py`. Cover ancestor matching, hidden counts, stale keys/assertions, unavailable feedback and cross-reader isolation.
- [X] T041 [P] [US5] Test origin-checked initialization, unread acknowledgement and feedback affordances in `apps/space/components/changelog/widget.test.tsx`.
- [X] T042 [US5] Implement `Reader.workspace`, `Reader.stable_id`, `Reader.anonymous_browser_id`, `ReadMarker.reader`, `ReadMarker.entry`, `Reaction.workspace`, `Reaction.reader_kind`, `Reaction.reader_id`, `Reaction.entry`, `Reaction.emoji`, `Feedback.workspace`, `Feedback.entry`, `Feedback.reader`, `Feedback.intake_record` and `Feedback.created_at` per [data-model.md, Reader / Read marker / Reaction and Feedback](data-model.md) in `apps/api/plane/db/models/changelog_interaction.py`. Register models and generate Django migrations and lockfile in `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt`.
- [X] T043 [P] [US5] Add admin audience management, credential creation on enablement and atomic rotation, feedback project selection and editor targeting at release/section/item level in `apps/api/plane/app/views/release.py`, `apps/api/plane/utils/changelog_identity.py` and `apps/web/components/releases/targeting.tsx`. Verify backend-signed claims against workspace and current generation and keep the private credential out of the snippet. Validate `Audience.key`, `ChangelogSettings.feedback_project`, `Release.audience_memberships`, `Section.audience_memberships` and `Placement.audiences` per [data-model.md, Audience, Changelog settings, Release, Section and Placement](data-model.md).
- [X] T044 [P] [US5] Implement transactional feedback and Intake linkage with verified requester identity and the FR-028 title in `apps/api/plane/utils/changelog_feedback.py` after T042. Accept only an entitled identified reader and a configured workspace project.
- [X] T045 [US5] Expose the top 20 visible entries, unread and read acknowledgement, reactions, feedback and protected assets in `apps/api/plane/space/views/changelog_widget.py`, `apps/api/plane/space/urls/changelog_widget.py` and `apps/api/plane/space/urls/__init__.py`. Reuse the projection for reads and interactions, refresh cached public reaction counts, reject obsolete embed keys and fall back to the public projection for invalid reader assertions.
- [X] T046 [US5] Add the Space iframe, What's new badge, origin-checked assertion handshake, host color scheme, unread controls, reactions and feedback in `apps/space/app/routes.ts` and `apps/space/components/changelog/widget.tsx`. Add embed copy and regeneration controls in `apps/web/components/releases/widget-settings.tsx`.
- [X] T047 [P] [US5] Document embed initialization, rotation and backend signing with Node and Python examples against the widget contract in `docs/changelog-widget.md` after T043.

## Phase 8 — Polish and cross-cutting validation

- [X] T048 [P] Add unit coverage and wire FR-035 lifecycle, interaction and delivery measurements through `apps/api/plane/tests/unit/test_release_metrics.py`, `apps/api/plane/analytics/releases.py` and `apps/api/plane/license/bgtasks/telemetry_metrics.py`. Measure workspace adoption, monthly release frequency, paste adoption, note coverage, draft-to-publish duration, page/feed/widget activity, measurable email opens, reactions, feedback, delivery latency and cache hits.
- [X] T049 [P] Wire the self-managed Releases and authorized-image-source operator controls to the existing instance API in `apps/admin/app/(all)/(dashboard)/general/form.tsx` and verify the instance switch and workspace changelog switch independently.
- [X] T050 Localize Web, Space and Admin UI labels using the translation workflow in `packages/i18n/src/locales/en/releases.json` and the corresponding namespace in every locale. Run i18n sync checks and apply `COPYRIGHT.txt` headers to new source files.
- [ ] T051 Run the test stack and frontend checks defined in `specs/001-releases-public-changelog/quickstart.md`, including migration consistency, end-to-end browser workflows, publish/crash recovery, warm-cache invalidation and timing. Record edge p95 and hit-rate results and, when design partners participate, the beta pilot outcome against SC-007 in the quickstart.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → final validation. US2 uses US1 placements, US3 uses US2 notes and staged images, US4 uses US3 snapshots, and US5 extends the US4 projection. Use seeded prerequisites for each independent checkpoint. Write the listed story tests before that story's implementation and verify they fail for the expected missing behavior. Generate migrations serially to preserve the migration graph and lockfile.

### Parallel examples

| Story | Concurrent work |
|---|---|
| US1 | T009 and T010. After assembly services, T014 and T015 can proceed alongside T013 using the contracts. |
| US2 | T016 and T017 first. Then T018, T019 and T020 touch separate files. |
| US3 | T025 and T026 first. T030 and T031 can run together after publication. |
| US4 | T032 and T033 first. After projection, build public surfaces and subscriber delivery in T037 and T038. |
| US5 | T040 and T041 first. After interaction models, run T043 and T044 concurrently. Documentation can follow T043 while widget integration proceeds. |

## Implementation strategy

Deliver US1 as the first internal MVP. Validate the five-project assembly workflow before adding authoring and review. Add public delivery after the embargo and immutable publication checkpoint, then extend it with identified widget interactions. Include automated coverage per repository guidance and the test plan. Entity field names in the task citations normalize the descriptive field names in the data model for traceability. New filenames indicate proposed integration points within the plan's existing applications.
