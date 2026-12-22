---
description: "Implementation tasks for Releases & Public Changelog"
---

# Tasks — Releases & Public Changelog

Use [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [research.md](research.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths are repository-relative. Proposed feature module names follow the plan’s existing app boundaries. In model citations, dotted field labels identify the corresponding fields or relations in the named data-model row. Include unit tests per the repository guide and API contract tests per the plan.

## Phase 1 — Setup

- [X] T001 Verify the development and isolated test stacks using `setup.sh`, `docker-compose-local.yml`, `docker-compose-test.yml` and `specs/001-releases-public-changelog/quickstart.md`. Confirm the test announcement transport supports stable idempotency keys or authoritative lookup after ambiguous handoff.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Define shared release summaries, permissions, lifecycle, note, reader and settings payloads in `packages/types/src/releases.ts` and export them in `packages/types/src/index.ts` from `specs/001-releases-public-changelog/contracts/interfaces.md`.
- [X] T003 [P] Add reusable workspace eligibility and instance off-switch checks in `apps/api/plane/utils/release_feature.py` and unit coverage in `apps/api/plane/tests/unit/test_release_feature.py`.
- [X] T004 Implement base persistence in `apps/api/plane/db/models/release.py` and register it in `apps/api/plane/db/models/__init__.py`. Implement `data-model.md` fields Release.workspace, Release.name, Release.version, Release.parsed_numeric_components, Release.target_date, Release.slug, Release.owner, Release.status, Release.publication_time, Release.content_revision, Release.due_time, ReleaseEditor.release, ReleaseEditor.editor, Settings.workspace, Settings.branding, Settings.section_rules, Settings.approval_toggle, Settings.changelog_flag, Settings.widget_flag, Settings.feedback_project, Settings.image_source_policy, Settings.embed_key_digest, Settings.embed_key_generation, Settings.signing_secret, Settings.reader_cache_revision, Activity.actor, Activity.timestamp and Activity.action. Apply declared uniqueness, indexes and workspace scoping.
- [X] T005 Implement workspace membership, release assignment, active member eligibility, role predicates and permission response flags in `apps/api/plane/utils/release_permissions.py`, reusing T003. Generate the base migration under `apps/api/plane/db/migrations/` with makemigrations and include the regenerated `apps/api/migrations_lockfile.txt`.

## Phase 3 — US1 Assemble a cross-project release (P1)

**Goal** — Assemble and share a workspace release across projects.

**Independent test** — As a member of two of five projects, paste 46 valid references and invalid inputs, verify picker scope, filter the list and transfer ownership to an editor. Repeat create and attach via CI and verify guest denial.

- [X] T006 [P] [US1] Add unit cases for version parsing, stable slug allocation, filter tie breaks, mixed reference batches and duplicate attachments in `apps/api/plane/tests/unit/test_release_authoring.py`.
- [X] T007 [P] [US1] Cover session list/create/detail, picker, attach/remove, editors, transfer and mirrored CI routes in `apps/api/plane/tests/contract/test_release_authoring.py`, including foreign and unknown reference parity and oversized batch atomicity.
- [X] T008 [US1] Add attachment persistence in `apps/api/plane/db/models/release_item.py` and model exports in `apps/api/plane/db/models/__init__.py` using `data-model.md` fields ReleaseItem.release and ReleaseItem.work_item, including unique pairs and reuse across releases. Generate the migration and lockfile as in T005.
- [X] T009 [US1] Implement version parsing, badge and sortable components, immutable workspace slug allocation, ordered filtering and pagination, scoped picker, ordered paste resolution, removal, ownership transfer under lock and attributed activity in `apps/api/plane/utils/release_authoring.py`. Apply `data-model.md` rules for Release.version, Release.slug, ReleaseEditor.editor and Release.owner.
- [X] T010 [US1] Expose session serializers, views and URLs in `apps/api/plane/app/serializers/release.py`, `apps/api/plane/app/views/release.py`, `apps/api/plane/app/urls/release.py` and `apps/api/plane/app/urls/__init__.py`. Expose token create/attach in `apps/api/plane/api/views/release.py`, `apps/api/plane/api/urls/release.py` and `apps/api/plane/api/urls/__init__.py` with the same acting-user policy and contract error codes.
- [X] T011 [US1] Wire authoring client and MobX state in `apps/web/services/release.service.ts` and `apps/web/store/release.store.ts`, then add workspace navigation and routes through `apps/web/app/routes.ts` and `apps/web/app/routes/releases.tsx`. Implement filtered summaries, creation, editor management, transfer, picker and per-input paste feedback in `apps/web/components/releases/release-authoring.tsx`.

## Phase 4 — US2 Draft and polish release notes (P1)

**Goal** — Share work-item notes with release editors and prepare ordered rich-text content and imagery.

**Independent test** — Seed mapped and unmapped attachments, edit a note as an editor outside its project, check both histories, reorder sections and stage an upload, pasted image and allowed or failing link.

- [X] T012 [P] [US2] Test visible-text counting, blank fallback, section precedence and scoped media/diagnostic behavior in `apps/api/plane/tests/unit/test_release_notes.py`.
- [X] T013 [P] [US2] Cover ordinary work-item updates, release-scoped shared edits, section updates, settings and private media in `apps/api/plane/tests/contract/test_release_notes.py`.
- [X] T014 [US2] Add the shared note to `apps/api/plane/db/models/issue.py` and ordered sections and placement to `apps/api/plane/db/models/release_item.py`. Implement `data-model.md` fields WorkItemNote.rich_text, WorkItemNote.source_revision, ReleaseSection.release, ReleaseSection.section_map_source, ReleaseSection.display_name, ReleaseSection.position, ReleaseSection.intro, ReleaseItem.section, ReleaseItem.position and ReleaseItem.manual_placement. Generate the migration and lockfile as in T005.
- [X] T015 [US2] Implement authoritative normalization and visible character validation, deterministic labeled fallback, section mapping and overrides, summary-only attachment reads and atomic shared note writes with dual activity and revision updates in `apps/api/plane/utils/release_notes.py`. Extend the existing work-item update serializer in `apps/api/plane/app/serializers/issue.py` and expose note, section and workspace section-map operations in `apps/api/plane/app/views/release.py` and `apps/api/plane/app/urls/release.py`.
- [X] T016 [US2] Implement authorized upload and paste storage, supported links, bounded policy-checked imports and placeholders in `apps/api/plane/utils/release_media.py`. Reuse existing outbound destination checks, `apps/api/plane/utils/content_validator.py` and private asset storage. Enforce instance authorization at every destination, safe diagnostics and draft access checks. Persist `data-model.md` fields Media.storage_reference, Media.owning_scope, Media.validation_status and Activity.image_outcome in `apps/api/plane/db/models/release_media.py`, register models and generate migration and lockfile as in T005.
- [X] T017 [US2] Expose media and source-policy operations in `apps/api/plane/app/views/release_media.py` and `apps/api/plane/app/urls/release.py`. Wire the shared rich-text note control beneath description in Web detail and peek using `apps/web/components/issues/release-note.tsx` and `apps/web/components/issues/peek-overview/issue-detail.tsx`. Integrate sections, summaries, upload/paste/link controls and diagnostics in `apps/web/components/releases/release-notes.tsx` and the release client.

## Phase 5 — US3 Review, preview and publish on schedule (P1)

**Goal** — Review, preview on both surfaces, schedule or publish a complete release with durable delivery intents.

**Independent test** — Seed a draft, return and approve it with another approver, polish, preview as a member, compare anonymous responses, cancel schedules from both authorizing states and race retries during the due minute.

- [X] T018 [P] [US3] Test lifecycle guards, version-bound approval, DST scheduling, cancellation and revision fencing in `apps/api/plane/tests/unit/test_release_publication.py`.
- [X] T019 [P] [US3] Cover action routes, private Space/widget preview and embargoed detail/feed/media, due-minute retries, concurrent finalization and preparation failure in `apps/api/plane/tests/contract/test_release_publication.py`. Exercise subscriber delivery completion with US4.
- [X] T020 [US3] Add publication schema in `apps/api/plane/db/models/release_publication.py` and model exports in `apps/api/plane/db/models/__init__.py`. Implement `data-model.md` fields ReleaseApprover.workspace, ReleaseApprover.approver, Review.actor, Review.decision, Review.comment, Review.version, Review.time, Schedule.due_utc, Schedule.iana_zone, Schedule.offset, Schedule.actor, Schedule.authorizing_state, Snapshot.release, Snapshot.body, Snapshot.hierarchy, Snapshot.entry_ids, Snapshot.audience_references, Snapshot.publication_time, Dispatch.publication_event, Dispatch.distribution_job, Dispatch.publication_subscriber, Dispatch.attempts, Dispatch.transport_key and Dispatch.delivery_state. Generate migration and lockfile as in T005.
- [X] T021 [US3] Implement configured approvers, submission, approve/return, patch and policy bypass, current actor/policy rechecks, DST gap/fold handling, schedule cancellation and name/version correction semantics in `apps/api/plane/utils/release_lifecycle.py`. Record transitions and preserve approval on authorized note edits. Wire actions and approval settings in `apps/api/plane/app/views/release.py` and `apps/api/plane/app/urls/release.py`.
- [X] T022 [US3] Implement audience persistence, workspace administration, retirement and release/section/item association validation in `apps/api/plane/db/models/release_audience.py` and `apps/api/plane/utils/release_audiences.py`. Implement `data-model.md` fields Audience.workspace, Audience.key, Audience.display_name, Audience.retirement_marker, Release.audience_tags, ReleaseSection.audience_tags and ReleaseItem.audience_tags. Register models, generate migration and lockfile per T005, and expose settings and targeting in `apps/api/plane/app/views/release.py` and `apps/api/plane/app/urls/release.py`.
- [X] T023 [US3] Implement snapshot preparation, sanitization, staged hosted media, revision fencing and atomic finalization in `apps/api/plane/bgtasks/release_publication.py`. Register the ten-second due sweep in `apps/api/plane/celery.py`. Use the same worker for publish-now, retain retry eligibility on preparation failure, audit lost authorization and commit snapshot, original time, activity and deduplicated outbox intents together. Dispatch the stable `release.published` event through existing webhook delivery.
- [X] T024 [US3] Implement the shared published projection, ancestor restrictions, empty container suppression, private authenticated preview and media eligibility in `apps/api/plane/space/views/release_projection.py` and `apps/api/plane/space/urls/__init__.py`. Expose explicit no-store preview and guard public endpoints by publication visibility. Render previews in Space and a staging frame via `apps/space/app/routes.ts` and `apps/space/app/routes/changelog-preview.tsx`, with the Preview ribbon and no reader writes.
- [X] T025 [US3] Add review, scheduling, cancellation, publish-now, preview, targeting and approval/audience settings controls in `apps/web/components/releases/release-publication.tsx`, `apps/web/components/releases/release-settings.tsx` and `apps/web/services/release.service.ts`.

## Phase 6 — US4 Read and subscribe to the public changelog (P2)

**Goal** — Deliver a branded public changelog, RSS and consent-based email with stable links.

**Independent test** — Seed published, targeted and archived snapshots, browse list/detail/RSS, confirm or expire subscriptions, retry sends and verify correction and archive behavior.

- [X] T026 [P] [US4] Test RSS projection, consent state, idempotent transport recovery and notification eligibility in `apps/api/plane/tests/unit/test_changelog_distribution.py`.
- [X] T027 [P] [US4] Cover public list/detail/feed and subscribe/confirm/unsubscribe contracts, archive/correction invalidation, and concurrent delivery in `apps/api/plane/tests/contract/test_changelog_public.py`.
- [X] T028 [US4] Persist subscription state in `apps/api/plane/db/models/release_subscriber.py` and model exports in `apps/api/plane/db/models/__init__.py` using `data-model.md` fields Subscriber.workspace, Subscriber.normalized_email, Subscriber.state, Subscriber.confirmation_token, Subscriber.unsubscribe_token, Subscriber.confirmation_deadline and Subscriber.confirmation_timestamp. Generate migration and lockfile as in T005.
- [X] T029 [US4] Implement consent operations and email dispatch in `apps/api/plane/space/views/release_subscriptions.py`, `apps/api/plane/space/urls/__init__.py`, `apps/api/plane/bgtasks/release_distribution.py` and `apps/api/plane/templates/emails/release_announcement.html`. Freeze the eligible cohort at publication via `apps/api/plane/bgtasks/release_publication.py`, recheck active consent on send, use stable transport keys and project public content only. Wire the generic subscription acknowledgement and tokenized one-click POST.
- [X] T030 [US4] Implement branded public list/detail responses and revision-keyed anonymous caching in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/__init__.py`. Wire correction and owner/admin archive with activity and revision refresh in `apps/api/plane/utils/release_lifecycle.py`, and branding/enablement in `apps/web/components/releases/release-settings.tsx`.
- [X] T031 [US4] Render newest-first SSR list, stable detail, subscribe and browser unsubscribe flows, and RSS 2.0 with GUIDs, canonical URLs and full public HTML in `apps/space/app/routes/changelog.tsx`, `apps/space/app/routes/changelog-detail.tsx`, `apps/space/app/routes/changelog-unsubscribe.tsx`, `apps/space/app/routes/changelog-rss.ts` and `apps/space/app/routes.ts`. Render projected reaction totals when supplied by US5.

## Phase 7 — US5 Show relevant updates inside a customer app (P2)

**Goal** — Deliver identity-aware updates, reader state, reactions and Intake feedback.

**Independent test** — Seed a widget and compare two identified audiences, anonymous and invalid identities across repeated requests, then rotate the key, mark entries read, replace reactions and send identified feedback.

- [X] T032 [P] [US5] Test widget signing claims, key rotation, audience projection, read counts and reaction replacement in `apps/api/plane/tests/unit/test_release_widget.py`.
- [X] T033 [P] [US5] Cover loader/frame and widget entry, state, reaction and feedback contracts, key validation before cache hits, preview isolation and cross-reader responses in `apps/api/plane/tests/contract/test_release_widget.py`.
- [X] T034 [US5] Add reader state in `apps/api/plane/db/models/release_reader.py` and model exports in `apps/api/plane/db/models/__init__.py` using `data-model.md` fields ReaderState.workspace, ReaderState.customer_user_id, ReaderState.browser_token_digest, ReaderState.read_marker, ReaderState.reaction, ReaderState.emoji and ReaderState.feedback. Generate migration and lockfile as in T005.
- [X] T035 [US5] Implement key generation and immediate rotation, separate confidential signing credentials, workspace-bound assertion validation and anonymous fallback in `apps/api/plane/utils/release_widget_identity.py`. Wire setup and same-workspace Intake validation in `apps/api/plane/app/views/release.py`, `apps/api/plane/app/urls/release.py` and `apps/web/components/releases/release-settings.tsx`.
- [X] T036 [US5] Implement projected latest-20 entries, cache lookup after key validation, private reader-state batching, read markers, audience-safe aggregate reactions for both widget and Space, and verified requester Intake creation in `apps/api/plane/space/views/release_widget.py`, `apps/api/plane/space/views/release_projection.py` and `apps/api/plane/space/urls/__init__.py`. Deny interactions on ineligible entries and preview responses.
- [X] T037 [P] [US5] Write widget setup instructions and Node and Python signing examples for the contract claims in `docs/releases-widget.md`.
- [X] T038 [US5] Implement the copyable snippet, Space loader and isolated frame, host color scheme, badge, unread markers, reactions, feedback and preview integration in `apps/web/components/releases/release-widget-setup.tsx`, `apps/space/app/routes/changelog-widget-loader.ts`, `apps/space/app/routes/changelog-widget.tsx` and `apps/space/app/routes.ts`.

## Phase 8 — Polish and cross-cutting work

- [X] T039 [P] Apply rollout dates, workspace entitlements and self-managed 1.15 defaults with instance off-switch precedence in `apps/api/plane/utils/release_feature.py`. Verify Web, Space, API and worker gate integration against FR-033.
- [X] T040 [P] Add FR-034 product tracking and operational measures in `apps/api/plane/utils/release_metrics.py` and call it from release authoring, publication, distribution, Space and widget entry points after the associated actions. Measure deadline, cache and delivery outcomes and email opens where measurable.
- [X] T041 Add user-facing locale keys with the translate workflow in `packages/i18n/src/locales/en/workspace.json` and corresponding locale files, verify locale parity and run `pnpm check`, backend unit/contract checks and copyright and migration checks using `COPYRIGHT_CHECK.md` and `apps/api/migrations_lockfile.txt`.
- [ ] T042 Run staged acceptance, edge benchmarks and pilot checks in `specs/001-releases-public-changelog/quickstart.md` against SC-001–007. Verify the configured announcement transport in each rollout environment before enabling subscriber delivery.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US4 and US5 → Polish. US2 can validate against seeded attachments, US3 against seeded notes, and US4/US5 against seeded snapshots. US3 provides preview and publication primitives. US4 completes subscriber delivery and public surface embargo checks, and US5 supplies projected reaction totals. Integrate those checks when the corresponding surface lands. Complete model registration and migrations serially to preserve the migration graph. US4 and US5 test work can overlap. Serialize edits to shared URL, settings, model export and projection files.

| Story | Parallel example |
|---|---|
| US1 | T006 version and authoring unit tests alongside T007 session and token contract tests |
| US2 | T012 validation unit tests alongside T013 notes and media contract tests |
| US3 | T018 lifecycle unit tests alongside T019 preview and publication contract tests |
| US4 | T026 distribution unit tests alongside T027 public changelog contract tests |
| US5 | T032 identity/state unit tests and T033 widget contract tests alongside T037 setup documentation |

## Implementation strategy

First deliver and independently validate the US1 authoring MVP. Add US2 editorial preparation and US3 guarded publication. Deliver US4 public distribution and US5 customer widget with their own seeded acceptance runs, then run the combined embargo, delivery and performance scenarios. Validate each increment through its normal entry points.


## Implementation verification

- The local development API started after applying the generated migrations. The isolated test stack ran the release contracts against PostgreSQL and Redis. A loopback HTTP transport test lost the first acknowledgement and accepted the retry using the same idempotency key, with one accepted announcement.
- The cross-project acceptance test attached 46 references in 52 ms in the isolated stack. It also verified picker scope, per-input outcomes, project filtering, and ownership transfer.
- Local HTTP acceptance exercised the server-rendered changelog and RSS, embargoed detail, session-authenticated widget preview, widget loader and frame, and anonymous Redis caching. Across 20 warm loopback requests per surface, p95 was 104 ms for Space and 27 ms for widget entries.
- Celery beat and a real local worker published an embargoed scheduled release 8.49 seconds after its due time.
- The repository build, frontend checks, locale parity, copyright checks, migration checks, backend unit suite, and targeted release and work-item contract checks passed. The new locale labels are machine translated and were checked for locale parity.
- T042 still requires the staging edge benchmark, pilot sessions with release managers and partners, and announcement transport verification in each rollout environment. Local measurements and the idempotent transport test cover the development environment.
