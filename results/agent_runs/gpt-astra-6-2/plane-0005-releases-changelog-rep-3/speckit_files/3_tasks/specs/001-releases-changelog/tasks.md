---
description: "Implementation tasks for workspace releases and the public changelog"
---

# Tasks: Releases & Public Changelog

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [HTTP contracts](contracts/interfaces.md) and [validation scenarios](quickstart.md).

Paths are repository-relative. Each story starts with its unit and contract tests. Use the design contracts for payloads, status codes and role matrices. A parallel marker applies once the preceding phase and any named prerequisites are complete.

## Phase 1: Setup

- [ ] T001 [P] Define and export strict shared editorial, snapshot, settings and reader API types from `packages/types/src/releases.ts` using contracts/interfaces.md.
- [ ] T002 [P] Add reusable two-workspace test fixtures for active and inactive roles, API credentials, project memberships and a controllable publication clock in `apps/api/plane/tests/conftest.py`.

## Phase 2: Foundational prerequisites

- [ ] T003 Implement the authoritative capability and public-enablement checks in `apps/api/plane/releases/availability.py` and expose the effective value through instance/workspace configuration. Apply the dated Cloud cohorts and self-managed 1.15 default from FR-034.
- [ ] T004 Implement and export additive Django models from `apps/api/plane/db/models/release.py`, extend Issue in `apps/api/plane/db/models/issue.py`, and register the models in `apps/api/plane/db/models/__init__.py`. Apply the data-model.md field definitions below, including composite uniqueness, live-reference protection and the specified query indexes.
  - [data-model.md](data-model.md) — `ChangelogSettings.workspace`, `ChangelogSettings.enablement`, `ChangelogSettings.approval`, `ChangelogSettings.title`, `ChangelogSettings.logo`, `ChangelogSettings.accent`, `ChangelogSettings.product_url`, `ChangelogSettings.label_map`, `ChangelogSettings.feedback_project`, `ChangelogSettings.approved_image_sources`, `ChangelogSettings.widget_key_generation`, `ChangelogSettings.reader_signing_credential`, `ChangelogSettings.approvers`.
  - [data-model.md](data-model.md) — `Audience.workspace`, `Audience.key`, `Audience.display_name`.
  - [data-model.md](data-model.md) — `Release.workspace`, `Release.name`, `Release.version`, `Release.parsed_numeric_components`, `Release.target_date`, `Release.owner`, `Release.status`, `Release.revision`, `Release.current_approval`, `Release.schedule_generation`, `Release.authorizing_user`, `Release.local_zone`, `Release.utc_due`, `Release.actual_publication_time`, `Release.current_snapshot`, `Release.announcement_uuid`, `Release.audiences`.
  - [data-model.md](data-model.md) — `Editor.release`, `Editor.member`.
  - [data-model.md](data-model.md) — `Section.release`, `Section.uuid`, `Section.title`, `Section.introduction`, `Section.position`, `Section.audiences`.
  - [data-model.md](data-model.md) — `Placement.release`, `Placement.entry_uuid`, `Placement.section`, `Placement.issue`, `Placement.position`, `Placement.manual_grouping_override`, `Placement.audiences`.
  - [data-model.md](data-model.md) — `Issue.release_note`.
  - [data-model.md](data-model.md) — `ReleaseImage.workspace`, `ReleaseImage.asset_uuid`, `ReleaseImage.authoring_content_reference`, `ReleaseImage.source_diagnostic`, `ReleaseImage.storage_key`, `ReleaseImage.byte_size`, `ReleaseImage.verified_type`, `ReleaseImage.status`, `ReleaseImage.failure_reason`, `ReleaseImage.http_status`.
  - [data-model.md](data-model.md) — `History.workspace`, `History.release`, `History.actor`, `History.utc_time`, `History.action`, `History.source_revision`, `History.details`.
  - [data-model.md](data-model.md) — `Review.reviewed_rendering`, `Review.decision`, `Review.reviewer`, `Review.return_comment`.
  - [data-model.md](data-model.md) — `Snapshot.release`, `Snapshot.revision`, `Snapshot.header`, `Snapshot.sections`, `Snapshot.entries`, `Snapshot.introductions`, `Snapshot.copied_image_ids`, `Snapshot.sanitized_notes`, `Snapshot.provenance`, `Snapshot.targeting`, `Snapshot.announcement_identifier`.
  - [data-model.md](data-model.md) — `Alias.workspace`, `Alias.slug`, `Alias.release`.
  - [data-model.md](data-model.md) — `Outbox.announcement`, `Outbox.event_type`.
  - [data-model.md](data-model.md) — `Subscriber.workspace`, `Subscriber.normalized_email`, `Subscriber.consent_state`, `Subscriber.confirmation_token_digest`, `Subscriber.revocation_token_digest`, `Subscriber.expiry`, `Subscriber.confirmation_time`, `Subscriber.unsubscribe_time`.
  - [data-model.md](data-model.md) — `Delivery.announcement`, `Delivery.subscriber`, `Delivery.state`, `Delivery.attempts`, `Delivery.relay_reference`, `Delivery.acceptance_time`.
  - [data-model.md](data-model.md) — `Reader.workspace`, `Reader.customer_subject`, `Reader.anonymous_browser_identity`.
  - [data-model.md](data-model.md) — `ReadReceipt.reader`, `ReadReceipt.entry`.
  - [data-model.md](data-model.md) — `Reaction.reader`, `Reaction.entry`, `Reaction.emoji`.
  - [data-model.md](data-model.md) — `Feedback.release`, `Feedback.entry`, `Feedback.reader`, `Feedback.request_identifier`, `Feedback.issue`, `Feedback.intake_issue`.
  - [data-model.md](data-model.md) — `IntakeIssue.source_email`, `IntakeIssue.metadata`.
- [ ] T005 Generate the additive migration using the plan's pinned uv and `uv run python manage.py makemigrations db -n releases_changelog` from `apps/api`; verify existing issues have empty notes, lazy workspace defaults work and `apps/api/migrations_lockfile.txt` matches the generated migration.
- [ ] T006 Implement active workspace/action-role guards, workspace-scoped resource lookup, atomic revision checks (409), consistent lock order and append-only history in `apps/api/plane/releases/commands.py`. Use this boundary from session, API-key and worker adapters.
- [ ] T007 Wire the instance-admin Features switch to persisted instance configuration in `apps/api/plane/license/views/instance.py` and the Admin Features UI via `apps/admin/app/routes.ts`; verify cloud dates, overrides, guests and workspace isolation in `apps/api/plane/tests/unit/test_release_availability.py`.

## Phase 3: US1 — Assemble a cross-project release (P1, MVP)

**Goal** — Members can assemble and maintain workspace drafts through Web or automation.

**Independent test** — From New release to inviting an editor, paste 46 known items from five projects plus a typo in under five minutes. Check restricted search, duplicates, correction, ownership transfer and independent backport membership.

- [ ] T008 [P] [US1] Test numeric version parsing and ordering, role/transfer rules and 500-input atomic resolution in `apps/api/plane/tests/unit/test_release_assembly.py`.
- [ ] T009 [P] [US1] Cover session CRUD, filters, search, editor invitations, transfer, membership removal and API-key create/resolve parity, including foreign and malformed inputs, in `apps/api/plane/tests/contract/test_release_assembly.py`.
- [ ] T010 [US1] Implement draft creation, metadata corrections, editor membership, transfer, filtered list and stable numeric/date ordering in `apps/api/plane/releases/assembly.py`; audit actor and revision on mutations.
- [ ] T011 [US1] Implement project-limited search and set-based workspace identifier/link resolution in `apps/api/plane/releases/placements.py`; atomically add unique placements, report input positions, allow draft removal and log item identifiers. Return only contracted row fields.
- [ ] T012 [US1] Expose session routes in `apps/api/plane/app/urls/release.py` and API-key routes in `apps/api/plane/api/urls/release.py`; register both URL modules, share commands, enforce credential scope and existing throttles.
- [ ] T013 [US1] Connect shared client `packages/services/src/release.service.ts` and MobX store `apps/web/store/release.store.ts` to the Web routes in `apps/web/app/routes.ts`; add gated workspace sidebar navigation, sortable/filterable list, draft form, paste results with retry, search, remove, invite and transfer controls in `apps/web/components/releases/assembly.tsx`.

## Phase 4: US2 — Turn work items into readable notes (P1)

**Goal** — Contributors and release editors maintain a single work-item note and arrange it for publication.

**Independent test** — Seed written, description-backed and title-only rows. Edit from detail, peek and a cross-project release row, verify activity and live refresh, then reorder groups, add an introduction and render a copied screenshot.

- [ ] T014 [P] [US2] Test visible Unicode length, sanitized rich text, empty suggestions, label precedence and manual override in `apps/api/plane/tests/unit/test_release_notes.py`; share fixtures with the client counter.
- [ ] T015 [P] [US2] Test note, section, order, settings and asynchronous image contracts, private failures and cross-project field boundaries in `apps/api/plane/tests/contract/test_release_authoring.py`.
- [ ] T016 [US2] Implement canonical note writes from project-authorized issue updates and placement-authorized row updates in `apps/api/plane/releases/notes.py`; retain old content on invalid edits, record Issue activity and advance history/revisions for every affected unpublished release.
- [ ] T017 [US2] Implement nonpersisted labeled suggestions, default map and first-match grouping, ordered sections, introductions, manual moves and safe nonempty-section deletion in `apps/api/plane/releases/sections.py`; expose note, settings and section actions via `apps/api/plane/app/urls/release.py`.
- [ ] T018 [US2] Implement upload, paste and supported provider normalization, pinned fetch with approved workspace/instance sources, redirect credential stripping, byte/deadline/redirect limits, pixel bounds, verified raster re-encoding and private FileAsset retention in `apps/api/plane/bgtasks/release_image.py`. Reuse url_security and pin any required decoder in pyproject.toml and uv.lock.
- [ ] T019 [US2] Wire asynchronous image submission/status, private diagnostics and failed placeholders via `apps/api/plane/app/urls/release.py`; align release image limits across API, worker, Compose and both `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`, preserving explicit administrator overrides.
- [ ] T020 [US2] Mount one shared rich-text editor beneath the description in detail and peek and inside release rows using `apps/web/components/releases/release-note.tsx`; display provenance, count visible characters, preserve saved text on error and refresh live rows after edits.
- [ ] T021 [US2] Implement section editing, ordering, introductions, row metadata and image submission/status UI in `apps/web/components/releases/sections.tsx`; wire admin label mapping and internal image source settings in `apps/web/components/releases/settings.tsx`.

## Phase 5: US3 — Review, preview and publish on time (P1)

**Goal** — Publish an attributable, immutable announcement at the authorized instant.

**Independent test** — Return and approve an Oslo minor release, polish while scheduled and compare member preview with anonymous projection across the due minute. Race worker retries and immediate patch publication. Check one snapshot, webhook identity and delivery intent.

- [ ] T022 [P] [US3] Test transitions, patch exemptions, separation of duties after transfer/policy changes, skipped/repeated wall times and schedule invalidation in `apps/api/plane/tests/unit/test_release_transitions.py`.
- [ ] T023 [P] [US3] Test action/history and preview contracts, competing edits, concurrent immediate/due claims, retries, cancellation and worker recovery in `apps/api/plane/tests/contract/test_release_publication.py`.
- [ ] T024 [US3] Implement submission, reviewed rendering, approval, commented return, admin approver settings, local-zone validation, schedule/unschedule and eligibility rechecks in `apps/api/plane/releases/review.py`; preserve approval and schedule through polishing and audit withdrawn schedules.
- [ ] T025 [US3] Implement locked publication with database time and schedule generation in `apps/api/plane/releases/publication.py`. Atomically capture latest consistent snapshot, collision-safe slug, announcement, confirmed eligible recipient intents and one webhook outbox record; replays return existing identity. Rebuild published corrections from prior snapshot, preserve aliases, and archive or disable with atomic generation invalidation and audited schedule cancellation on disablement.
- [ ] T026 [US3] Register the ten-second bounded skip-locked due scan in `apps/api/plane/celery.py`; implement recovery, eligibility checks, authorizer/system history and stable release.published webhook dispatch via existing workspace webhooks in `apps/api/plane/bgtasks/release_publish.py`.
- [ ] T027 [US3] Implement shared server-side snapshot/working-revision projection and private asset gateway in `apps/api/plane/releases/projection.py`; check current availability, session preview membership and each audience level before pagination, metadata, image bytes or cache reuse, including conditional reads and errors.
- [ ] T028 [US3] Expose action, chronological history and settings routes via `apps/api/plane/app/urls/release.py` and session-aware list/detail preview via `apps/api/plane/space/urls/changelog.py`; register URLs and return private no-store preview responses.
- [ ] T029 [US3] Wire rendered review, role-appropriate actions, comment, local time/zone/offset selection, decision history and admin approval settings into `apps/web/components/releases/review.tsx`; render session-only working revisions with a Preview ribbon via `apps/space/components/changelog/preview.tsx` for reuse on page and widget surfaces.

## Phase 6: US4 — Read and subscribe to the changelog (P2)

**Goal** — Serve the same public announcement through branded Space pages, RSS and confirmed subscriber mail.

**Independent test** — Publish mixed-audience content with confirmed and pending subscribers. Compare page, RSS and captured mail. Retry delivery, correct the version, archive, then unsubscribe before a second publication.

- [ ] T030 [P] [US4] Test consent expiry, single use, revocation before handoff, retry after relay acceptance and ambiguous SMTP outcomes in `apps/api/plane/tests/unit/test_changelog_delivery.py`.
- [ ] T031 [P] [US4] Test list/detail/images, historical aliases, feed, subscription actions, hidden paths, archive and warmed preview/public cache isolation in `apps/api/plane/tests/contract/test_changelog_public.py`.
- [ ] T032 [US4] Implement public list, detail, image and feed reads in `apps/api/plane/space/views/changelog.py`; use US3 projection, newest-first visible entries and reaction counts, authorized alias lookup, sanitized full RSS HTML, stable GUIDs and scheduled pubDate.
- [ ] T033 [US4] Implement generic subscribe response, double opt-in confirmation, idempotent one-click revocation and pending-intent cancellation in `apps/api/plane/releases/subscriptions.py`; register public actions and admin enablement/branding endpoints in `apps/api/plane/space/urls/changelog.py` and `apps/api/plane/app/urls/release.py` respectively.
- [ ] T034 [US4] Deliver captured public-only publication snapshots via instance mail in `apps/api/plane/bgtasks/release_delivery.py`; recheck availability and consent, attach one-click headers/link, skip fully targeted announcements, record stable relay identity and reconcile ambiguous acceptance before replay.
- [ ] T035 [US4] Register canonical SSR list/detail and feed resource routes in `apps/space/app/routes.ts`; render settings, visible notes, reactions, preview ribbon and subscription flows in `apps/space/components/changelog/page.tsx`. Preserve HTTP status, cache policy and canonical URL through changelog matchers before Web fallback in both `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`.
- [ ] T036 [US4] Connect admin branding/enablement in `apps/web/components/releases/settings.tsx` and correction/archive controls in `apps/web/components/releases/assembly.tsx`; verify scoped editing, old links and withdrawal on all public reads.

## Phase 7: US5 — Announce changes inside the customer's app (P2)

**Goal** — Show eligible entries in an embedded widget and route identified feedback into Intake.

**Independent test** — Embed on a second origin. Compare Enterprise, other identified, anonymous and member sessions at the same URLs. Check isolated unread state, reaction replacement, targeted assets, preview, key rotation and a retried feedback submission producing one linked Intake item.

- [ ] T037 [P] [US5] Test signed claim validation, anonymous fallback, nested audience intersection, key rotation, unread and reaction uniqueness in `apps/api/plane/tests/unit/test_release_reader.py`.
- [ ] T038 [P] [US5] Cover settings/rotation, entry/read/reaction/feedback contracts, conditional and asset requests with old keys, handoff isolation and disabled Intake in `apps/api/plane/tests/contract/test_changelog_widget.py`.
- [ ] T039 [US5] Implement admin-managed audience definitions and feedback project, release/section/placement audience selection, protected signing credentials, snippet and widget key regeneration in `apps/api/plane/releases/widget_settings.py`; wire settings and placement/section actions to session URLs, prohibit referenced key reuse.
- [ ] T040 [US5] Implement current-key checks on every widget request, fixed HS256 verification of all contracted claims, anonymous browser identity and one-time session-bound preview handoff in `apps/api/plane/releases/readers.py`; keep verified claims request-scoped.
- [ ] T041 [US5] Implement latest eligible entries, read receipts and replaceable reactions in `apps/api/plane/space/views/changelog_widget.py`; authorize before limit, cache only universal fragments by current generation, invalidate reaction aggregates and keep personal overlays private. Register actions and widget asset reads in `apps/api/plane/space/urls/changelog.py`.
- [ ] T042 [US5] Implement visible-entry, identified-only feedback in `apps/api/plane/releases/feedback.py`; atomically create or reuse the request receipt, Issue and pending IntakeIssue with contracted title, links and verified requester in the configured project; expose the action via the widget view.
- [ ] T043 [US5] Implement host-theme badge/loader in `apps/space/public/changelog-widget.js` and iframe panel in `apps/space/components/changelog/widget.tsx`; register iframe and first-party preview handoff routes in `apps/space/app/routes.ts`. Check postMessage origins, revalidate on open/focus, discard revoked data and connect read, reaction and feedback actions.
- [ ] T044 [US5] Add targeting controls to `apps/web/components/releases/sections.tsx` and release header; extend `apps/web/components/releases/settings.tsx` with audiences, feedback project, copyable snippet, key rotation and runnable server-side Node/jose and Python/PyJWT identity examples.

## Phase 8: Polish and cross-cutting validation

- [ ] T045 Instrument all FR-033 metrics in `apps/api/plane/releases/metrics.py` and their client, worker and edge call sites. Include opaque per-delivery open tracking, unique opens over accepted mail, queue lag, latency by surface/reader class and cache hits including misses in the denominator. Exclude raw identities, content and audience keys.
- [ ] T046 Complete localization of new UI strings starting in `packages/i18n/src/locales/en/workspace.json` using the repository translation workflow; check all locale keys and run the quickstart format, lint, type and Django test gates with required copyright headers.
- [ ] T047 Exercise SC-001–007 using `specs/001-releases-changelog/quickstart.md`; capture assembly timing, publication and delivery counts, reader isolation including warmed caches, both proxy variants, rollout dates, disable/re-enable and the design-partner publishing cycle.
- [ ] T048 Measure representative cold/warm page and widget reads per `specs/001-releases-changelog/quickstart.md` scenario 6 and verify the edge latency, cache reuse and zero-disclosure targets together before rollout.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US4 and US5 → Polish. US3 establishes the shared projection and durable publication contracts. US4 and US5 can test independently with seeded snapshots. Sequence their edits to shared settings and route registration files; verify the combined flows after integration.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T008 assembly invariants and T009 session/automation contracts |
| US2 | T014 note invariants and T015 authoring contracts |
| US3 | T022 transition rules and T023 publication contracts |
| US4 | T030 consent/relay tests and T031 public HTTP contracts |
| US5 | T037 reader invariants and T038 widget contracts |

## Implementation strategy

Deliver phases 1–3 as the assembly MVP and time the five-project exercise before expanding scope. Validate US2 with existing work items. For US3, use the projection API, test clock, webhook capture and durable intents to verify the embargo before adding downstream readers. Deliver Space and consent, then the widget, checking each independent scenario above. Run the complete quickstart against the integrated surfaces before enabling rollout.
