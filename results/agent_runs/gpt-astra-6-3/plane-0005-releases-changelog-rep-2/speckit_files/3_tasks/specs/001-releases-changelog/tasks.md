# Tasks: Releases & Public Changelog

Based on [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [workspace commands](contracts/releases.md), [reader contracts](contracts/changelog.md) and [quickstart.md](quickstart.md).

## Format and paths

Paths start at repository root. [P] marks independent work within the indicated batch. Use the contract payloads, errors and authorization rules throughout. Field citations use snake_case for prose fields in [data-model.md](data-model.md), splitting Media and PublishLog. Include COPYRIGHT.txt headers on new source files. For each schema change register models in apps/api/plane/db/models/__init__.py and generate the migration under apps/api/plane/db/migrations/ with pinned uv and manage.py makemigrations. Include the generated apps/api/migrations_lockfile.txt each time. Serialize migration generation.


## Phase 1 — Setup (shared infrastructure)

- [ ] T001 [P] Add Pillow with pinned uv to apps/api/pyproject.toml and apps/api/uv.lock, checking decoder availability in the API image.
- [ ] T002 [P] Mirror apps/live Vitest scripts with catalog dependencies in apps/web/package.json and apps/space/package.json and refresh pnpm-lock.yaml.

## Phase 2 — Foundational (blocking prerequisites)

- [ ] T003 [P] Implement UTC Cloud cohort dates and self-managed defaults from FR-01 in apps/api/plane/releases/gates.py with a shared server check for routes, assets and workers.
- [ ] T004 [P] Create controlled clock, tenant, role and five-project fixtures plus recording sinks in apps/api/plane/tests/releases/conftest.py.
- [ ] T005 Implement workspace configuration persistence and unique lookup in apps/api/plane/db/models/release_settings.py per data-model.md Settings.workspace, Settings.approval_required, Settings.approvers, Settings.map, Settings.enabled, Settings.title, Settings.logo, Settings.accent, Settings.return_url, Settings.wiki_hosts, Settings.wiki_ranges, Settings.feedback_project, Settings.embed_key, Settings.generation, Settings.verification_public_key, Settings.distribution_revision.
- [ ] T006 Expose instance disable, media limits, network boundaries and sweep interval via apps/api/plane/license/views/releases.py and apps/admin/store/releases.ts with administrator controls in apps/admin/components/releases/settings.tsx.
- [ ] T007 Implement active membership, action roles, tenant lookup, settings lock, revision conflicts and contract error mapping in apps/api/plane/releases/policy.py and apps/api/plane/app/views/releases/base.py.

## Phase 3 — User Story 1 — Assemble a cross-project release (P1, MVP)

**Goal** Build and reopen a creator-owned draft across projects.

**Independent test** Run quickstart rehearsal 2 with 46 usable rows in under five minutes, joined-only search and independent backport removal.

### Tests

- [ ] T008 [P] [US1] Cover app and v1 authorization, actor spoofing, stale edits, filters, transfer, bulk resolution and atomic overflow from contracts/releases.md in apps/api/plane/tests/releases/test_assembly.py.
- [ ] T009 [P] [US1] Test badge, pasted row diagnostics and preservation of unsaved edits on conflict in apps/web/store/releases/assembly.test.ts.

### Implementation

- [ ] T010 [US1] Create assembly records, indexes and audit history in apps/api/plane/db/models/release.py per data-model.md Release.workspace, Release.name, Release.version, Release.target_date, Release.status, Release.creator, Release.owner, Release.revision, Release.major, Release.minor, Release.patch, ReleaseEditor.release, ReleaseEditor.user, Activity.release, Activity.timestamp, Activity.actor, Activity.action, Activity.revision, Activity.changed_fields, Activity.identifiers, Activity.review_comment.
- [ ] T011 [US1] Add ordered membership to apps/api/plane/db/models/release.py per data-model.md Section.release, Section.name, Section.introduction, Section.rank, Section.group_key, Placement.release, Placement.issue, Placement.section, Placement.rank, Placement.manual, Placement.added_by, Placement.added_at, Placement.source.
- [ ] T012 [US1] Implement numeric parsing, indexed ordering, cursor filters, creation, metadata edits, owner-only invitation and transfer with audit in apps/api/plane/releases/assembly.py.
- [ ] T013 [US1] Implement joined picker, scoped bulk identifier/link resolution, duplicate and unresolved indices, removal, default grouping and minimal hydrated rows with escaped fallback in apps/api/plane/releases/items.py.
- [ ] T014 [US1] Wire list/detail, collaboration, picker and placement commands in apps/api/plane/app/views/releases/assembly.py and apps/api/plane/app/urls/releases.py plus credential-owner create/add in apps/api/plane/api/views/releases.py and apps/api/plane/api/urls/releases.py. Include both URL sets in their parent routers.
- [ ] T015 [US1] Add typed assembly DTOs and clients in packages/types/src/releases.ts and packages/services/src/releases.ts and conflict-aware MobX state in apps/web/store/releases/assembly.ts.
- [ ] T016 [US1] Register gated sidebar and routes in apps/web/components/workspace/sidebar/releases.tsx and apps/web/app/routes/core.ts and connect list, filters, draft dialog, collaborator controls, picker, paste results and removable rows in apps/web/components/releases/assembly.tsx.

## Phase 4 — User Story 2 — Prepare customer-facing notes (P1)

**Goal** Share authored notes while preserving release-specific layout and safe images.

**Independent test** Run rehearsal 3 including both timelines, visible length boundaries, persistent manual moves and failed image warnings.

### Tests

- [ ] T017 [P] [US2] Cover Issue and row permissions, search, fallback, layout permutation and shared edit races in apps/api/plane/tests/releases/test_authoring.py against contracts/releases.md.
- [ ] T018 [P] [US2] Exercise upload and import contract limits, redirects, raster validation and safe diagnostics in apps/api/plane/tests/releases/test_media.py.
- [ ] T019 [P] [US2] Test editor rollback, generated marker and keyboard moves in apps/web/components/releases/notes.test.tsx.

### Implementation

- [ ] T020 [US2] Extend apps/api/plane/db/models/issue.py and scoped search indexing per data-model.md Issue.release_note_html, Issue.release_note_text, Issue.note_revision.
- [ ] T021 [US2] Create private staging and outcome tables in apps/api/plane/db/models/release_media.py per data-model.md Media.workspace, Media.revision, Media.object_key, Media.digest, Media.processing_state, PublishLog.edition, PublishLog.entry, PublishLog.section, PublishLog.sanitized_host, PublishLog.http_status, PublishLog.failure.
- [ ] T022 [US2] Implement nh3 and Beautiful Soup sanitization, normalized visible length, text extraction and read-time fallback in apps/api/plane/releases/notes.py. Strip remote sources and tracking markup.
- [ ] T023 [US2] Connect authorized Issue reads, edits and search and placement-only note PATCH in apps/api/plane/app/views/releases/notes.py and apps/api/plane/app/urls/releases.py using apps/api/plane/releases/notes.py to lock settings, affected releases then issues in UUID order, recheck inclusion and revisions and append IssueActivity and release events atomically.
- [ ] T024 [US2] Implement admin map editing, label-change reconciliation and locked full layout PUT with introductions, deterministic ranks and manual overrides in apps/api/plane/releases/layout.py and apps/api/plane/app/views/releases/layout.py.
- [ ] T025 [US2] Implement contract per-hop checks with apps/api/plane/utils/url_security.py, pinned bounded downloads, Pillow decode and private re-encoding in apps/api/plane/releases/media.py and apps/api/plane/bgtasks/release_media.py.
- [ ] T026 [US2] Expose wiki settings, item and release staging, processing status and paginated publish log in apps/api/plane/app/views/releases/media.py and register authoring routes in apps/api/plane/app/urls/releases.py.
- [ ] T027 [US2] Extend packages/services/src/releases.ts and packages/editor/src/release-note.tsx for uploads, paste and linked images. Mount below description in Web detail and peek using apps/web/components/releases/note.tsx.
- [ ] T028 [US2] Build shared row editing, map and wiki settings, drag and keyboard layout, introductions, warnings and log in apps/web/components/releases/layout.tsx with revision state in apps/web/store/releases/layout.ts.

## Phase 5 — User Story 3 — Review and launch on time (P1)

**Goal** Review, schedule and freeze a single auditable publication.

**Independent test** Run rehearsal 4 with a controlled clock and edition probe. Verify no early edition, one event under races and cancellation safety. Repeat with live channels after US5.

### Tests

- [ ] T029 [P] [US3] Test workspace action and settings contracts, role matrix, approval loss, exemptions and Oslo gap/fold cases in apps/api/plane/tests/releases/test_review.py.
- [ ] T030 [P] [US3] Race due workers, cancellation, immediate launch and retries against PostgreSQL and signed webhook receiver in apps/api/plane/tests/releases/test_publication.py.
- [ ] T031 [P] [US3] Test action visibility and offset selection in apps/web/components/releases/launch.test.tsx.

### Implementation

- [ ] T032 [US3] Extend apps/api/plane/db/models/release.py per data-model.md Release.reviewer, Release.decision_time, Release.scheduled_utc, Release.iana_zone, Release.local_minute, Release.offset, Release.scheduling_actor, Release.schedule_generation, Release.published_at, Release.archived_at including due index.
- [ ] T033 [US3] Create snapshot, alias and durable event/destination records in apps/api/plane/db/models/edition.py per data-model.md Edition.release, Edition.actual_time, Edition.document, Edition.entry_ids, Edition.display_text, Edition.authored_flags, Edition.introductions, Edition.media_ids, Edition.audience_keys, Slug.workspace, Slug.slug, Slug.release, Slug.canonical, Delivery.event, Delivery.destination, Delivery.state, Delivery.attempt_time, Delivery.receipt_time, Delivery.first_open.
- [ ] T034 [US3] Implement transition matrix, return comments, zoneinfo round trips, cancellation and generation fencing in apps/api/plane/releases/review.py. Reevaluate on role, transfer, policy, version and disable changes while retaining valid review through polish.
- [ ] T035 [US3] Implement atomic launch in apps/api/plane/releases/publication.py with ordered locks, due and permission rechecks, layout reconciliation, sanitized freeze of all targeting levels, media outcomes, actual time, activity, revision bump and unique event. Wake consumers after commit.
- [ ] T036 [US3] Implement collision-safe reserved aliases, metadata corrections, archive and projection invalidation in apps/api/plane/releases/aliases.py without refreezing or replay.
- [ ] T037 [US3] Implement durable destination claims, signed release.published payload, retry reconciliation and missed dispatch recovery in apps/api/plane/bgtasks/release_dispatch.py. Recheck delivery gates and keep network calls outside locks.
- [ ] T038 [US3] Register minute-aligned configurable Beat sweep and recovery in apps/api/plane/celery.py and apps/api/plane/bgtasks/release_due.py with stale job rejection and due/dispatch lag alerts.
- [ ] T039 [US3] Expose action, timeline, approver and enablement endpoints in apps/api/plane/app/views/releases/review.py and apps/api/plane/app/urls/releases.py including key issuance on enable, immediate disable and schedule draining.
- [ ] T040 [US3] Connect packages/services/src/releases.ts and apps/web/store/releases/launch.ts to apps/web/components/releases/launch.tsx for settings, review, scheduling, past-time recovery, corrections, archive and actor timeline.

## Phase 6 — User Story 4 — Follow product news (P2)

**Goal** Serve branded public editions and consent-based email.

**Independent test** Run rehearsal 5 with 51 editions, restricted shells, mixed consent, corrected aliases and archived media. Compare member preview and anonymous responses.

### Tests

- [ ] T041 [P] [US4] Cover list, detail, media, preview isolation, revision invalidation and hidden shells against contracts/changelog.md in apps/api/plane/tests/releases/test_changelog.py.
- [ ] T042 [P] [US4] Cover subscription POSTs, expiry, withdrawal, dispatch races and suppressed destinations in apps/api/plane/tests/releases/test_subscriptions.py.
- [ ] T043 [P] [US4] Test basename, RSS XML, stable GUIDs, dates and private rendering in apps/space/app/changelog.test.ts.

### Implementation

- [ ] T044 [US4] Implement consent storage in apps/api/plane/db/models/subscriber.py per data-model.md Subscriber.workspace, Subscriber.email, Subscriber.state, Subscriber.confirmation_digest, Subscriber.expiry, Subscriber.consumed_time, Subscriber.consent_timestamps, Subscriber.unsubscribe_digest.
- [ ] T045 [US4] Implement shared ancestor filtering before pagination, counts and delivery, separate member previews and revision-checked universal Redis caching in apps/api/plane/releases/projection.py. Purge on lifecycle and aggregate changes.
- [ ] T046 [US4] Expose branding settings in apps/api/plane/app/views/releases/review.py and apps/web/components/releases/branding.tsx. Serve list, aliases and permission-checked private image streams with contract cache headers in apps/api/plane/space/views/changelog.py and apps/api/plane/space/urls/changelog.py.
- [ ] T047 [US4] Implement throttled generic signup, atomic confirmation, fresh consent and idempotent unsubscribe in apps/api/plane/space/views/subscriptions.py and apps/api/plane/space/urls/changelog.py with CSRF where applicable.
- [ ] T048 [US4] Add paged eligible recipient fanout to apps/api/plane/bgtasks/release_dispatch.py and confirmation and frozen public mail with one-click controls and permitted opaque open receipts in apps/api/plane/releases/mail.py.
- [ ] T049 [US4] Implement typed packages/services/src/changelog.ts and register basename-aware SSR list, detail, consent and RSS routes before project matching in apps/space/app/routes.ts. Render branding, preview ribbons, public counts, signup and full RSS per contract in apps/space/app/changelog.tsx and apps/space/app/feed.ts.

## Phase 7 — User Story 5 — Reach selected customers in their app (P2)

**Goal** Deliver targeted entries with isolated reader state and Intake feedback.

**Independent test** Run rehearsal 6 across account switches, expiry, revocation and retry. Verify only eligible images and counts, independent reads and one Intake item.

### Tests

- [ ] T050 [P] [US5] Test settings, targeting joins, embed key and proof validation, handoff and all widget read/write contracts in apps/api/plane/tests/releases/test_widget.py including unavailable Intake and replay.
- [ ] T051 [P] [US5] Test loader messaging, badge window, reset, late responses, image cleanup and feedback retry in apps/space/store/widget.test.ts.

### Implementation

- [ ] T052 [US5] Add targeting joins and retirement in apps/api/plane/db/models/audience.py per data-model.md Audience.workspace, Audience.key, Audience.display_name, Audience.release, Audience.section, Audience.placement.
- [ ] T053 [US5] Add interaction records in apps/api/plane/db/models/reader.py per data-model.md Reader.workspace, Reader.subject, Reader.anonymous_id, Reader.kind, Read.reader, Read.entry, Read.timestamp, Reaction.reader, Reaction.entry, Reaction.emoji, Reaction.updated_at, Feedback.reader, Feedback.request_id, Feedback.entry, Feedback.intake_issue_id, Feedback.created_at.
- [ ] T054 [US5] Wire admin audience, verification key, Intake and rotation settings plus release/layout targets in apps/api/plane/app/views/releases/targeting.py and apps/api/plane/app/urls/releases.py. Bind joins to freeze and invalidate old generations immediately.
- [ ] T055 [US5] Implement current key checks, PyJWT RS256 claims, signed anonymous identity and nonce-bound single-use live session handoff in apps/api/plane/releases/identity.py per contracts/changelog.md.
- [ ] T056 [US5] Implement filtered widget window, audience-aware previews, authorized media, verified reads, replaceable reactions and transactional idempotent Intake feedback in apps/api/plane/space/views/widget.py and apps/api/plane/space/urls/changelog.py. Throttle writes, validate lengths, enforce CSRF and refresh public aggregates.
- [ ] T057 [US5] Add typed clients in packages/services/src/changelog.ts and targeting selectors, admin setup, copyable snippet, rotation and customer-server identification example in apps/web/components/releases/widget.tsx.
- [ ] T058 [US5] Register loader and iframe in apps/space/app/routes.ts and implement origin/source validation, in-memory identify/reset and session handoff in apps/space/app/changelog-loader.ts.
- [ ] T059 [US5] Implement workspace-local anonymous reads, verified read-on-open, authorized blob URLs, live invalidation, focus/session rechecks and complete cleanup on identity changes in apps/space/store/widget.ts.
- [ ] T060 [US5] Render system-theme badge, panel, preview, reactions and identified feedback with retained retry text in apps/space/components/widget.tsx and connect public reactions to apps/space/app/changelog.tsx.

## Phase 8 — Polish & cross-cutting concerns

- [ ] T061 [P] Instrument FR-28 events, cohort denominators, unique receipts and privacy exclusions in apps/api/plane/releases/metrics.py and edge timing and reusable hit ratios in apps/space/app/changelog-metrics.ts. Connect all publication and reader paths.
- [ ] T062 [P] Localize Web, Admin and Space strings from packages/i18n/src/locales/en/releases.json using the translate workflow and sync all locale keys.
- [ ] T063 Run Docker pytest, Vitest, locale sync and pnpm checks from specs/001-releases-changelog/quickstart.md and complete rehearsals 1–6 with real channel adapters and isolated sinks.
- [ ] T064 Record rehearsal 7 edge thresholds, metric reconciliation and separate partner signoffs in specs/001-releases-changelog/quickstart.md. Verify additive migrations and consumers precede producers, disable rollback retains records and restoration never replays suppressed events.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish.

US2 uses US1 placements. US3 freezes US2 content. US4 projects US3 editions. US5 reuses US4 visibility and cache rules. Use seeded drafts, editions and claims for isolated tests. Until US5 provides targeting joins, freeze empty targets for untargeted rows and use restricted edition fixtures for US4. Do not enable external distribution until all visibility checks pass.

Within each story write the tests first, then follow checklist order through persistence, services, adapters and UI. Run that story's tests and independent check before moving on.

## Parallel examples

| Story | Concurrent work after prerequisites |
| --- | --- |
| US1 | T008 API and T009 Web tests |
| US2 | T017 shared notes, T018 media and T019 editor tests |
| US3 | T029 review, T030 transaction and T031 scheduling UI tests |
| US4 | T041 projection, T042 consent and T043 SSR tests |
| US5 | T050 widget API and T051 browser state tests |

Setup T001 and T002 can run together, followed by T003 and T004 together. After US5 split T061 metrics and T062 localization.

## Implementation strategy

Stop first at T016 for the internal assembly MVP. Demonstrate shared notes at T028 and controlled publication at T040 to complete P1. Add public distribution at T049 and targeted interactions at T060. Gate beta and GA on T063–T064, recording pending partner decisions separately from measured results.
