# Tasks: Releases & Public Changelog

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] tasks can run together in the indicated wave. Apply the interface contract's authentication, status codes and payloads throughout. Use copyright headers, strict types, Propel and Plane blocks. Translate each UI change from `packages/i18n/src/locales/en/common.json` across all locales using the translate skill. Serialize locale edits. Include unit coverage with each change and use the mandatory spec scenarios for contract checks.

## Phase 1: Setup

- [X] T001 [P] Prepare the isolated stack, controlled clocks, MinIO, mail and event sinks using `specs/001-releases-changelog/quickstart.md` and `docker-compose-local.yml`.
- [X] T002 [P] Verify PyJWT and Pillow in `apps/api/pyproject.toml`, adding missing pins via uv 0.12.21 with `apps/api/uv.lock`. Check workspace and catalog imports in `packages/services/package.json`.

## Phase 2: Foundational prerequisites

Complete before any story. Model field names below normalize the prose in data-model.md to snake_case.

- [X] T003 [P] Implement UTC Cloud boundaries and beta allowlist, self-managed default and instance opt-out in `apps/api/plane/license/releases.py`. Expose availability to clients and enforce it on routes and jobs.
- [X] T004 [P] Define settings and audience persistence with tenant validation in `apps/api/plane/db/models/changelog.py` per data-model.md (`ChangelogSettings.workspace`,  `ChangelogSettings.enabled`,  `ChangelogSettings.title`,  `ChangelogSettings.logo_asset`,  `ChangelogSettings.accent`,  `ChangelogSettings.product_url`,  `ChangelogSettings.review_required`,  `ChangelogSettings.approver_memberships`,  `ChangelogSettings.label_name_rules`,  `ChangelogSettings.section_templates`,  `ChangelogSettings.internal_sources`,  `ChangelogSettings.feedback_project`,  `ChangelogSettings.widget_enabled`,  `ChangelogSettings.key_digest`,  `ChangelogSettings.encrypted_signing_material`,  `ChangelogSettings.key_generation`,  `ChangelogSettings.public_revision`) per data-model.md (`Audience.workspace`,  `Audience.key`,  `Audience.display_name`,  `Audience.retired_at`).
- [X] T005 [P] Define release, indexes, stable slug reservation including feed.xml, and append-only history in `apps/api/plane/db/models/release.py` per data-model.md (`Release.workspace`,  `Release.creator`,  `Release.owner`,  `Release.editor_memberships`,  `Release.name`,  `Release.version`,  `Release.major`,  `Release.minor`,  `Release.patch`,  `Release.target_date`,  `Release.slug`,  `Release.status`,  `Release.approver`,  `Release.approved_at`,  `Release.scheduler`,  `Release.zone`,  `Release.local_minute`,  `Release.selected_offset`,  `Release.scheduled_utc`,  `Release.published_at`,  `Release.archived_at`,  `Release.audience_keys`) per data-model.md (`ReleaseActivity.release`,  `ReleaseActivity.actor`,  `ReleaseActivity.initiating_user`,  `ReleaseActivity.timestamp`,  `ReleaseActivity.operation`,  `ReleaseActivity.affected_identifiers`,  `ReleaseActivity.change_summary`,  `ReleaseActivity.decision`,  `ReleaseActivity.comment`,  `ReleaseActivity.schedule_context`).
- [X] T006 Register models in `apps/api/plane/db/models/__init__.py` and implement current membership predicates, settings-first locking, revision bumps and transactional sanitized FR-015 logging in `apps/api/plane/utils/releases/policy.py`.
- [X] T007 Generate release_core with `uv run python manage.py makemigrations db -n release_core` from apps/api, verify clean and upgrade paths in `apps/api/plane/db/migrations/` and include generated `apps/api/migrations_lockfile.txt`.
- [X] T008 [P] Wire instance persistence and God mode Features toggle via `apps/admin/app/(all)/features/page.tsx` and `apps/admin/app/routes.ts`.
- [X] T009 [P] Implement gated workspace route registration, admin settings GET/PATCH and validated workspace references in `apps/api/plane/app/urls/releases.py`, `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/app/views/releases.py`.
- [X] T010 [P] Cover rollout boundaries, opt-out, guest denial and distribution-independent authoring in `apps/api/plane/tests/unit/test_release_policy.py`.

## Phase 3: User Story 1 - Assemble a cross-project release (Priority: P1)

**Independent test** Create Web 3.8.0, filter it, search two joined projects and paste 46 items across five in under five minutes. Check immediate text, duplicates, unresolved inputs, transfer and guest denial.

### Acceptance coverage

- [X] T011 [P] [US1] Cover app and v1 creation, actor revocation, filters, collaboration, foreign references and atomic 501 rejection in `apps/api/plane/tests/contract/test_release_assembly.py`.
- [X] T012 [P] [US1] Check numeric ordering, collisions, fallback and first-match placement in `apps/api/plane/tests/unit/test_release_assembly.py`.

### Implementation

- [X] T013 [US1] Add blank-compatible note storage in `apps/api/plane/db/models/issue.py` per data-model.md (`Issue.release_note_json`,  `Issue.release_note_text`).
- [X] T014 [US1] Implement indexed links and sections in `apps/api/plane/db/models/release.py` and register in `apps/api/plane/db/models/__init__.py` per data-model.md (`ReleaseSection.release`,  `ReleaseSection.id`,  `ReleaseSection.heading`,  `ReleaseSection.intro_document`,  `ReleaseSection.rank`,  `ReleaseSection.audience_keys`) per data-model.md (`ReleaseItem.release`,  `ReleaseItem.issue`,  `ReleaseItem.section`,  `ReleaseItem.rank`,  `ReleaseItem.manual_placement`,  `ReleaseItem.contributor`,  `ReleaseItem.addition_method`,  `ReleaseItem.timestamp`,  `ReleaseItem.audience_keys`).
- [X] T015 [US1] Generate release_assembly with `uv run python manage.py makemigrations db -n release_assembly` from apps/api, verify clean and upgrade paths in `apps/api/plane/db/migrations/` and include generated `apps/api/migrations_lockfile.txt`.
- [X] T016 [P] [US1] Build draft creation, numeric parsing, cursor ordering, filters, owner-only invitations and transfer with audit in `apps/api/plane/utils/releases/assembly.py`.
- [X] T017 [P] [US1] Implement joined search, bulk workspace resolution, indexed results, minimal hydrated rows, fallback, seeded mapping, unlink and deleted-source cleanup in `apps/api/plane/utils/releases/items.py` and `apps/api/plane/db/models/issue.py`.
- [X] T018 [P] [US1] Define assembly DTOs and typed workspace client in `packages/types/src/release.ts` and `packages/services/src/workspace/release.service.ts` with package exports.
- [X] T019 [US1] Expose list, create, detail, search, editors, transfer, batch and deletion in `apps/api/plane/app/views/releases.py`. Mirror create and batch under token principal in `apps/api/plane/api/urls/releases.py` and register in `apps/api/plane/api/urls/__init__.py`.
- [X] T020 [US1] Connect MobX state in `apps/web/store/release.store.ts` to gated sidebar and routes in `apps/web/app/routes/core.ts` and filtered list, badges and creation in `apps/web/app/(all)/[workspaceSlug]/releases/page.tsx`.
- [X] T021 [US1] Build detail, collaboration, search, paste correction results and removable rows with marked fallback in `apps/web/components/releases/detail.tsx` and mount on the release route.

## Phase 4: User Story 2 - Prepare customer-facing notes (Priority: P1)

**Independent test** Seed written, empty and unmapped items in two drafts. Edit outside the project, check shared activity and local placement, then preview an intro, screenshot and wiki image. Failed copies must warn safely.

### Acceptance coverage

- [X] T022 [P] [US2] Cover ordinary and linked edits, search, activity, reorder and image submission/status in `apps/api/plane/tests/contract/test_release_notes.py`.
- [X] T023 [P] [US2] Check Unicode limits, prior value preservation, mapping precedence and image policy boundaries from quickstart in `apps/api/plane/tests/unit/test_release_documents.py`.

### Implementation

- [X] T024 [US2] Register copy records via `apps/api/plane/db/models/__init__.py` and `apps/api/plane/db/models/release_image.py` per data-model.md (`ImageCopy.document_revision`,  `ImageCopy.node`,  `ImageCopy.workspace`,  `ImageCopy.source_locator`,  `ImageCopy.display_host`,  `ImageCopy.upload_name`,  `ImageCopy.state`,  `ImageCopy.reason_code`,  `ImageCopy.private_asset`,  `ImageCopy.completed_at`).
- [X] T025 [US2] Generate release_images with `uv run python manage.py makemigrations db -n release_images` from apps/api, verify clean and upgrade paths in `apps/api/plane/db/migrations/` and include generated `apps/api/migrations_lockfile.txt`.
- [X] T026 [P] [US2] Implement normalized visible text, allowlisted rendering and atomic note writes with IssueActivity and affected draft history in `apps/api/plane/utils/releases/documents.py`. Wire authorized issue serialization and search via `apps/api/plane/app/serializers/issue.py` and `apps/api/plane/app/views/issue/base.py`.
- [X] T027 [P] [US2] Implement locked complete reorder, intros, mapping refresh and manual overrides in `apps/api/plane/utils/releases/sections.py`.
- [X] T028 [P] [US2] Build bounded streaming, dual private grants, per-hop DNS and connected address checks, TLS, credential stripping and Pillow validation/re-encoding in `apps/api/plane/utils/releases/images.py` per research and FR-008.
- [X] T029 [US2] Queue uploads, paste, links and fallback copies on save in `apps/api/plane/bgtasks/release_images.py`. Persist private results, discard locators and ignore stale or frozen completions.
- [X] T030 [US2] Wire detail PATCH, linked note-only PATCH, image POST, safe polling and rendered preview in `apps/api/plane/app/views/releases.py` and `packages/services/src/workspace/release.service.ts`.
- [X] T031 [P] [US2] Reuse Plane editor for notes and image nodes in `packages/editor/src/release-note.tsx`, integrate below description in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/release-note.tsx` including peek mount and validation recovery.
- [X] T032 [P] [US2] Build admin mapping, template and approved source controls in `apps/web/components/releases/settings.tsx` and mount in workspace settings via `apps/web/app/routes/core.ts`.
- [X] T033 [US2] Connect shared editor, drag ordering, intros, preview and actionable per-image warnings to `apps/web/components/releases/detail.tsx`.

## Phase 5: User Story 3 - Review and launch on time (Priority: P1)

**Independent test** Use a controlled clock and recording sinks. Return, resubmit and independently approve, edit at 08:59 Oslo and race workers at 09:00. Verify no early exposure, one corrected edition and event within the minute, patch bypass and cancellation.

### Acceptance coverage

- [X] T034 [P] [US3] Exercise action permissions, required comments, activity, duplicate publish and event payload in `apps/api/plane/tests/contract/test_release_actions.py`.
- [X] T035 [P] [US3] Exercise DST gaps/folds, past times, policy changes, exemption loss and cancellation states in `apps/api/plane/tests/unit/test_release_schedule.py`.
- [X] T036 [P] [US3] Race immediate and due calls, worker restarts and frozen source edits in `apps/api/plane/tests/smoke/test_release_launch.py`.

### Implementation

- [X] T037 [US3] Register snapshots and durable intents in `apps/api/plane/db/models/publication.py` and `apps/api/plane/db/models/__init__.py` per data-model.md (`Edition.release`,  `Edition.sections`,  `Edition.intros`,  `Edition.item_ids`,  `Edition.titles`,  `Edition.notes`,  `Edition.fallback_flags`,  `Edition.audience_keys`,  `Edition.ready_asset_ids`,  `Edition.schema_version`,  `Edition.scheduled_at`,  `Edition.published_at`) per data-model.md (`Outbox.edition`,  `Outbox.kind`,  `Outbox.recipient_key`,  `Outbox.payload_reference`,  `Outbox.state`,  `Outbox.attempts`,  `Outbox.next_retry`,  `Outbox.lease`,  `Outbox.provider_receipt`).
- [X] T038 [US3] Generate release_publication with `uv run python manage.py makemigrations db -n release_publication` from apps/api, verify clean and upgrade paths in `apps/api/plane/db/migrations/` and include generated `apps/api/migrations_lockfile.txt`.
- [X] T039 [P] [US3] Implement lifecycle table, independent review, zoneinfo round trips, cancellation and eligibility rechecks on membership, transfer, policy and version changes with editor notices in `apps/api/plane/utils/releases/lifecycle.py`.
- [X] T040 [P] [US3] Implement retry leases, receipt reconciliation, permanent suppression, event_id deduplication and release.published notification consumer in `apps/api/plane/bgtasks/release_delivery.py`.
- [X] T041 [US3] Lock settings, release and ordered sources, recheck due time and authority, freeze sanitized content with ready assets only, retain references, audit scheduler and executor, bump revision and commit event and fan-out intents once in `apps/api/plane/utils/releases/publish.py`. Preserve original edition on retry.
- [X] T042 [US3] Register ten-second skip-locked scans, reserved launch queue, post-commit dispatch and recovery in `apps/api/plane/celery.py` and `apps/api/plane/bgtasks/release_schedule.py`.
- [X] T043 [US3] Expose actions, rendered review, cursor history, server permissions, correction overlays and terminal archive with immediate invalidation in `apps/api/plane/app/views/releases.py` and `packages/services/src/workspace/release.service.ts`.
- [X] T044 [US3] Build approval settings, decisions, history, schedule offset selection, Publish now, cancellation reasons, corrections and archive in `apps/web/components/releases/settings.tsx` and `apps/web/components/releases/detail.tsx`.

## Phase 6: User Story 4 - Follow a public changelog (Priority: P1)

**Independent test** Seed 51 eligible editions, mixed restrictions and varied consent. Check branded pages, latest 50 in RSS, signed-in previews, one eligible email, unsubscribe, stable corrections and warm-cache archive 404.

### Acceptance coverage

- [X] T045 [P] [US4] Verify list, detail, RSS, preview, asset access and subscription endpoints in `apps/api/plane/tests/contract/test_changelog.py`.
- [X] T046 [P] [US4] Check nested pruning, token renewal, consent cutoff and ambiguous provider acknowledgements in `apps/api/plane/tests/unit/test_changelog.py`.

### Implementation

- [X] T047 [US4] Register consent records in `apps/api/plane/db/models/subscriber.py` and `apps/api/plane/db/models/__init__.py` per data-model.md (`Subscriber.workspace`,  `Subscriber.normalized_email`,  `Subscriber.state`,  `Subscriber.token_digests`,  `Subscriber.expiry`,  `Subscriber.confirmed_at`,  `Subscriber.revoked_at`).
- [X] T048 [US4] Generate changelog_subscribers with `uv run python manage.py makemigrations db -n changelog_subscribers` from apps/api, verify clean and upgrade paths in `apps/api/plane/db/migrations/` and include generated `apps/api/migrations_lockfile.txt`.
- [X] T049 [P] [US4] Implement live availability and distribution checks, three-level intersection, empty-parent pruning before metadata, visible totals, overlays and separate session preview projections in `apps/api/plane/utils/releases/projection.py`.
- [X] T050 [P] [US4] Implement throttled generic signup, confirmation renewal, single-use expiry, idempotent unsubscribe and publication-time recipient capture in `apps/api/plane/utils/releases/subscriptions.py` and `apps/api/plane/utils/releases/publish.py`.
- [X] T051 [US4] Expose newest-first public list/detail, authorized private asset streaming and consent routes via `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/__init__.py`. Add authenticated unpublished preview in `apps/api/plane/app/views/releases.py`. Apply no-store throughout.
- [X] T052 [P] [US4] Build batched public-only mail dispatch with live consent/gate checks, empty suppression, direct and one-click unsubscribe headers, stable delivery IDs and ambiguous SMTP quarantine in `apps/api/plane/bgtasks/release_mail.py` and connect `apps/api/plane/bgtasks/release_delivery.py`.
- [X] T053 [P] [US4] Register explicit Space routes before project matches in `apps/space/app/routes.ts`. Build branded SSR list/detail, signed-in Preview ribbon, signup and consent flows in `apps/space/app/changelog/page.tsx` and full RSS 2.0 with stable GUIDs, absolute links and publication dates in `apps/space/app/changelog/feed.ts`.
- [X] T054 [P] [US4] Connect admin distribution, logo, title, accent and product link validation in `apps/web/components/releases/settings.tsx`.
- [X] T055 [US4] Repeat scheduled launch through live Space, RSS and mail sinks including disable/re-enable without backlog in `apps/api/plane/tests/smoke/test_release_channels.py`.

## Phase 7: User Story 5 - Reach the right readers in the product (Priority: P2)

**Independent test** Switch enterprise+beta, enterprise, standard and anonymous readers in one browser. Verify nested visibility, isolated unread counts, replaceable reactions, one linked Intake request after retry and immediate key revocation.

### Acceptance coverage

- [X] T056 [P] [US5] Cover settings rotation, widget entries, reads, assets, reactions and feedback outcomes in `apps/api/plane/tests/contract/test_release_widget.py`.
- [X] T057 [P] [US5] Check claim failures, nested rules, cache isolation and feedback retries in `apps/api/plane/tests/unit/test_release_widget.py`.
- [X] T058 [P] [US5] Verify expiry, account switch, restoration and stale response cleanup in `packages/services/src/workspace/widget.test.ts`.

### Implementation

- [X] T059 [US5] Register reader state in `apps/api/plane/db/models/release_reader.py` and `apps/api/plane/db/models/__init__.py` per data-model.md (`Reader.workspace`,  `Reader.identity_kind`,  `Reader.browser_id`,  `Reader.customer_subject`) per data-model.md (`Read.reader`,  `Read.edition_item_id`,  `Read.timestamp`) per data-model.md (`Reaction.reader`,  `Reaction.edition_item_id`,  `Reaction.timestamp`,  `Reaction.emoji`) per data-model.md (`Feedback.reader`,  `Feedback.edition_item`,  `Feedback.request_id`,  `Feedback.intake_issue`).
- [X] T060 [US5] Generate release_readers with `uv run python manage.py makemigrations db -n release_readers` from apps/api, verify clean and upgrade paths in `apps/api/plane/db/migrations/` and include generated `apps/api/migrations_lockfile.txt`.
- [X] T061 [US5] Implement key generation, rotation, separate encrypted signing secret and request-scoped PyJWT verification per interfaces with anonymous fallback in `apps/api/plane/utils/releases/identity.py`.
- [X] T062 [US5] Wire audience retirement, assignment validation at all levels, Intake project selection and widget enable/rotate into `apps/api/plane/app/views/releases.py` and `apps/web/components/releases/settings.tsx`. Bind assignments in `apps/web/components/releases/detail.tsx`.
- [X] T063 [US5] Apply current key and visibility on every widget operation including restricted assets in `apps/api/plane/space/views/widget.py` and register in `apps/api/plane/space/urls/__init__.py`. Implement ranked visible window, identified reads, replaceable reactions, live Space totals and revision invalidation. Cache only anonymous projections by committed workspace generation after fresh checks.
- [X] T064 [US5] Create verified-only idempotent Issue and IntakeIssue with FR-023 title, requester, message and link atomically in `apps/api/plane/utils/releases/feedback.py`. Connect unavailable-project conflict response in `apps/api/plane/space/views/widget.py`.
- [X] T065 [P] [US5] Supply copyable loader, separate admin secret reveal and server-side Node jose and Python examples in `apps/web/components/releases/embed.tsx` mounted in `apps/web/components/releases/settings.tsx`. Implement isolated origin-checked iframe messaging in `apps/space/public/changelog.js`.
- [X] T066 [P] [US5] Build typed widget client with abort, stale response guards, expiry/logout/key reset, authenticated blobs and revalidation on restore/reopen in `packages/services/src/workspace/widget.ts`.
- [X] T067 [US5] Mount system-theme What's new panel and badge in `apps/space/app/routes.ts` and `apps/space/app/changelog/widget.tsx`. Connect local anonymous markers, identified reads, reactions, retained feedback retries and separate Plane preview ribbon.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T068 [P] Instrument FR-025 cohorts, ratios, duration, channel events, opaque unique opens and delivery health in `apps/api/plane/utils/releases/metrics.py` and channel call sites per plan. Exclude sensitive data, document proxy bias and alert on missed minutes and stalled outbox jobs.
- [X] T069 [P] Complete locale parity in `packages/i18n/src/locales/en/common.json` and sibling locales, run sync:check and verify headers against `COPYRIGHT.txt`.
- [ ] T070 Run Docker, Vitest and pnpm checks plus all seven rehearsals in `specs/001-releases-changelog/quickstart.md`. Record fixture metrics, 1,000 reads per surface, p95 and cache thresholds, zero leaks/duplicates and four partner outcomes. Verify readers and workers deploy before writers and rehearse rollback with receipt reconciliation per `specs/001-releases-changelog/plan.md`.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish.

US2 uses US1 links. US3 freezes US2 documents. US4 consumes US3 editions and delivery intents. US5 reuses US4 visibility and asset checks. Use seeded prerequisites for independent tests. Run acceptance coverage first, then persistence and generated migrations, services, endpoints and UI. Finish each phase by passing its independent test. Serialize migration generation and shared registrations.

## Parallel examples by story

| Story | Concurrent work |
| --- | --- |
| US1 | After T015 run T016–T018 for assembly, items and client types. |
| US2 | After T025 run T026–T028 for documents, ordering and image validation. |
| US3 | After T038 run T039 and T040 for lifecycle and delivery. |
| US4 | After T051 run T052–T054 for mail, Space and branding controls. |
| US5 | After T064 run T065 and T066 for embed setup and reader client. |

## Implementation Strategy

Deliver T001–T021 as the internal assembly MVP. Add preparation and controlled launch behind gates. Use recording sinks until US4 connects public delivery. Validate P1 channels before adding targeted readers, then repeat embargo and withdrawal checks across all channels before rollout.
