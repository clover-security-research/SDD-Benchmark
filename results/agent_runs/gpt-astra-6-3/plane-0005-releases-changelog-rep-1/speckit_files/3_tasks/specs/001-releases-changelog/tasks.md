# Tasks: Releases & Public Changelog

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [management](contracts/management.md) and [delivery](contracts/delivery.md). Paths start at repository root. IDs indicate execution order. [P] marks independent work within a ready group. [USn] identifies the story. Write the specified acceptance checks first and verify they fail before implementation. Apply COPYRIGHT.txt to new source files, strict TypeScript, Propel primitives, Blocks subpaths and app-local MobX. Add strings with each UI change via the translate workflow in packages/i18n/src/locales/en/releases.json and sync all locales.

## Phase 1: Setup

Create a reproducible development environment.
- [ ] T001 Follow specs/001-releases-changelog/quickstart.md to initialize Docker, pnpm, test storage, controllable time and an idempotent mail sink in a disposable environment.
- [ ] T002 [P] Check sanitizer, parser, PyJWT and Pillow availability in apps/api/pyproject.toml and pin missing dependencies with required uv and apps/api/uv.lock.
- [ ] T003 [P] Define shared revision, cursor, action error and workspace types in packages/types/src/releases.ts and expose through packages/types/src/index.ts.

## Phase 2: Foundational prerequisites

Build the additive schema together so publication, targeting and delivery can share one transaction. Field references below use the prose names in [data-model.md](data-model.md), normalized to snake_case for implementation.
- [ ] T004 [P] Implement configuration, approver links and permanent audience identities in apps/api/plane/db/models/changelog.py per data-model.md ChangelogSettings.workspace ChangelogSettings.enabled ChangelogSettings.paused ChangelogSettings.approval_required ChangelogSettings.title ChangelogSettings.private_logo_reference ChangelogSettings.accent ChangelogSettings.product_url ChangelogSettings.label_name_mappings ChangelogSettings.approved_internal_hosts_cidrs ChangelogSettings.widget_key_digest ChangelogSettings.protected_snippet_key ChangelogSettings.identity_secret ChangelogSettings.feedback_project ChangelogSettings.visibility_revision ChangelogSettings.approvers Audience.workspace Audience.key Audience.display_name Audience.retired_timestamp.
- [ ] T005 [P] Implement lifecycle indexes, participants, numeric parsing and permanent addresses in apps/api/plane/db/models/release.py per data-model.md Release.workspace Release.name Release.version Release.target_date Release.owner Release.state Release.revision Release.creation_time Release.reviewer Release.approval_time Release.scheduled_wall_time Release.iana_zone Release.occurrence Release.utc_due_time Release.scheduler Release.actual_publication_time Release.archive_time Release.editors Release.decimal_components Release.audience_ids ReleaseAddress.workspace ReleaseAddress.slug ReleaseAddress.release_id ReleaseAddress.current_marker.
- [ ] T006 [P] Implement shared notes and ordered membership constraints in apps/api/plane/db/models/release_content.py per data-model.md IssueReleaseNote.issue IssueReleaseNote.sanitized_html IssueReleaseNote.visible_text IssueReleaseNote.revision IssueReleaseNote.actor Section.release Section.heading Section.introduction Section.position Section.audience_ids ReleaseItem.release ReleaseItem.issue ReleaseItem.section ReleaseItem.position ReleaseItem.manual_override ReleaseItem.added_by ReleaseItem.method ReleaseItem.time ReleaseItem.audience_ids.
- [ ] T007 [P] Implement protected asset references and append-only history in apps/api/plane/db/models/release_history.py per data-model.md MediaCopy.workspace MediaCopy.release MediaCopy.parent MediaCopy.source_revision MediaCopy.source_fingerprint MediaCopy.safe_host_label MediaCopy.status MediaCopy.http_code MediaCopy.reason MediaCopy.private_object_key MediaCopy.digest MediaCopy.size MediaCopy.detected_format ReleaseActivity.release ReleaseActivity.actor ReleaseActivity.timestamp ReleaseActivity.action ReleaseActivity.changed_fields ReleaseActivity.identifiers ReleaseActivity.review_comment ReleaseActivity.scheduler_reference ReleaseActivity.correlation_id.
- [ ] T008 [P] Implement immutable snapshots and durable event claims in apps/api/plane/db/models/publication.py per data-model.md Publication.release Publication.schema_version Publication.actual_timestamp Publication.scheduled_timestamp Publication.rendered_sections Publication.entries Publication.handwritten_flags Publication.visibility_index Outbox.publication Outbox.event_type Outbox.event_uuid Outbox.payload Outbox.attempts Outbox.lease Outbox.completion.
- [ ] T009 [P] Implement subscription and send uniqueness in apps/api/plane/db/models/subscription.py per data-model.md Subscriber.workspace Subscriber.normalized_email Subscriber.confirmation_digest Subscriber.expiry Subscriber.consumed_time Subscriber.confirmed_time Subscriber.opt_out_token_digest Subscriber.unsubscribe_time Delivery.publication Delivery.subscriber Delivery.subscription_generation Delivery.provider_key Delivery.status Delivery.sent_timestamp Delivery.first_open_timestamp.
- [ ] T010 [P] Implement identities, engagement and request uniqueness in apps/api/plane/db/models/changelog_reader.py per data-model.md Reader.workspace Reader.customer_subject Reader.name Reader.email Reader.anonymous_opaque_identity Read.reader Read.entry Read.time Reaction.reader Reaction.entry Reaction.emoji Reaction.updated_time Feedback.workspace Feedback.reader Feedback.entry Feedback.request_uuid Feedback.message Feedback.requester_details Feedback.release_link Feedback.intake_issue.
- [ ] T011 Add release selection to apps/api/plane/db/models/webhook.py, register models in apps/api/plane/db/models/__init__.py and run uv run python manage.py makemigrations db -n releases_changelog from apps/api. Verify fresh and upgrade paths in apps/api/plane/db/migrations/ and retain generated apps/api/migrations_lockfile.txt.
- [ ] T012 [P] Implement UTC rollout cohorts, self-managed defaults, InstanceConfiguration limits and network boundaries, gate checks, transactional pause and explicit admin resume in apps/api/plane/releases/gates.py.
- [ ] T013 [P] Implement current actor, role and scope checks, workspace locks, revision conflicts, atomic activity and commit invalidation helpers in apps/api/plane/releases/access.py.
- [ ] T014 Wire authenticated CSRF-protected management routing and contract error mapping in apps/api/plane/app/urls/releases.py and apps/api/plane/app/urls/__init__.py. Add admin changelog enable and resume handlers in apps/api/plane/app/views/changelog.py including protected key issuance on enablement.

**Checkpoint** Verify migrations, disabled access and workspace isolation before story work.

## Phase 3: User Story 1 - Assemble a release across projects (P1) 🎯 MVP

**Goal** Assemble and maintain a release without broader project access.

**Independent test** Time Sam adding 46 distinct items from five projects in under five minutes with two joined projects. Verify duplicate and unknown reporting, blank drafts, scoped search, backport isolation, filters and Guest denial.

### Tests
- [ ] T015 [P] [US1] Cover management and v1 contracts, rollout dates, switches, revoked actors, participant rights, sort ties, paste boundaries and backports in apps/api/plane/tests/integration/test_release_assembly.py.
- [ ] T016 [P] [US1] Cover typed paste results and stale revision handling in packages/services/src/releases.test.ts using Vitest.

### Implementation
- [ ] T017 [P] [US1] Expose instance-admin Features switch and polling controls in apps/api/plane/license/api/views/releases.py and apps/api/plane/license/urls.py and bind God mode in apps/admin/app/routes.ts and apps/admin/components/releases.tsx.
- [ ] T018 [P] [US1] Implement creator ownership, owner-only invitations and transfer, draft creation, retrieval and updates, atomic slug reservations, numeric badge, filters and cursor order in apps/api/plane/releases/assembly.py.
- [ ] T019 [P] [US1] Implement joined search, local trusted link parsing, bulk workspace matching, bounded deduplication, unresolved indices, default grouping, removal and narrow attached rows with escaped marked fallback in apps/api/plane/releases/items.py.
- [ ] T020 [US1] Bind list, detail, participants, search, items and activity in apps/api/plane/app/views/releases.py and apps/api/plane/app/urls/releases.py. Mirror scoped actor creation and paste in apps/api/plane/api/views/releases.py and apps/api/plane/api/urls/releases.py and register in apps/api/plane/api/urls/__init__.py.
- [ ] T021 [US1] Implement typed management calls in packages/services/src/releases.ts and revision-aware list, detail and mutation refresh in apps/web/store/releases.ts and register with apps/web/store/root.store.ts.
- [ ] T022 [US1] Add gated sidebar and routes in apps/web/components/workspace/sidebar/releases.tsx and apps/web/app/routes/core.ts. Mount creation, filtered list, participant controls, metadata correction and activity in apps/web/components/releases/manager.tsx.
- [ ] T023 [US1] Build search, mixed paste reconciliation, attached rows and independent membership removal in apps/web/components/releases/items.tsx.

## Phase 4: User Story 2 - Write notes once (P1)

**Goal** Share rich notes while keeping layout and prepared images release-specific.

**Independent test** Use labelled and blank items. Save in peek and edit as an invited non-project editor. Verify shared history, denied unrelated changes, persistent manual placement and private copies or safe placeholders using the renderer fixture.

### Tests
- [ ] T024 [P] [US2] Exercise both note routes, permissions, stale writes, activity, layout and media contracts including quickstart step 3 in apps/api/plane/tests/integration/test_release_content.py.
- [ ] T025 [P] [US2] Cover rendered Unicode, line breaks, blank HTML and 2,000 versus 2,001 characters in packages/editor/src/release-note.test.ts.

### Implementation
- [ ] T026 [P] [US2] Implement nh3 sanitization, visible length, live paragraph fallback, atomic revisions and IssueActivity plus unpublished fan-out in apps/api/plane/releases/notes.py. Reuse in apps/api/plane/releases/items.py.
- [ ] T027 [P] [US2] Implement ordered first-match mappings, automatic regrouping on label or mapping change, locked layout validation, manual overrides and deleted-source exclusion in apps/api/plane/releases/layout.py and apps/api/plane/db/release_signals.py. Register signal handlers in apps/api/plane/db/apps.py.
- [ ] T028 [P] [US2] Extend pinned fetching with isolated deployment and workspace policy intersection in apps/api/plane/utils/url_security.py. Validate all addresses and redirects, TLS, credentials, cumulative time and streamed size per research.md.
- [ ] T029 [US2] Implement private upload, paste and URL staging on edits, bounded decode and re-encoding, revision matching, safe attempt history, placeholders and orphan collection in apps/api/plane/releases/media.py and apps/api/plane/bgtasks/release_media.py.
- [ ] T030 [US2] Bind project and attached note writes, layout, media creation/status and admin mapping and network controls in apps/api/plane/app/views/release_content.py and apps/api/plane/app/urls/releases.py.
- [ ] T031 [US2] Implement shared normalization in packages/editor/src/release-note.ts and rich editing, local conflict recovery, image inputs and copy status in apps/web/components/releases/note.tsx with typed calls in packages/services/src/release-content.ts.
- [ ] T032 [US2] Mount under DescriptionInput in apps/web/components/issues/issue-detail/main-content.tsx and apps/web/components/issues/peek-overview/issue-detail.tsx and reuse in apps/web/components/releases/items.tsx.
- [ ] T033 [US2] Add sortable introductions, sections and entries in apps/web/components/releases/layout.tsx and admin mappings and permitted destinations in apps/web/components/releases/settings.tsx. Mount Settings → Changelog via apps/web/app/routes/core.ts.

## Phase 5: User Story 3 - Review and launch on time (P1)

**Goal** Review, preview and publish one edition across channels without early disclosure.

**Independent test** Seed a confirmed subscriber and two drafts. Run quickstart steps 4–5 with the Oslo clock, anonymous revisit, latest edit, immediate patch, lost exemption, competing workers and sender retry. Expect one event and email within the chosen minute.

### Tests
- [ ] T034 [P] [US3] Cover management actions, DST folds and gaps, policy changes, transfer, cancellation, revoked scheduler and recovery in apps/api/plane/tests/integration/test_release_review.py.
- [ ] T035 [P] [US3] Race workers and manual publication in PostgreSQL and verify outbox, webhook and mail reconciliation in apps/api/plane/tests/integration/test_release_launch.py.
- [ ] T036 [P] [US3] Test delivery list, detail, media, preview exchange and session isolation contracts in apps/api/plane/tests/integration/test_release_preview.py.

### Implementation
- [ ] T037 [P] [US3] Implement data-model.md transition guards, independent review, required return comment, policy and approvers, patch parsing, zoneinfo scheduling and cancellation in apps/api/plane/releases/review.py. Reassess on transfer, version, policy and role changes and notify owners on loss.
- [ ] T038 [P] [US3] Implement shared live gates, level-by-level audience intersection, empty ancestor pruning before limits, counts, safe rendering and parent-authorized media in apps/api/plane/releases/projection.py.
- [ ] T039 [US3] Lock settings, release and sources consistently, retry conflicts, recheck due time, authorization and nonempty eligibility, freeze latest ordered notes and owned media or placeholders and atomically create publication, event and eligible subscriber intents in apps/api/plane/releases/publish.py.
- [ ] T040 [P] [US3] Register configurable minute-aligned beat, batched skip-locked overdue processing, lease recovery and commit dispatch in apps/api/plane/celery.py and apps/api/plane/bgtasks/release_launch.py.
- [ ] T041 [P] [US3] Dispatch the delivery contract event only to selected workspace sinks using stable IDs in apps/api/plane/bgtasks/webhook_task.py. Expose event selection in apps/web/components/releases/webhook.tsx within existing webhook settings.
- [ ] T042 [P] [US3] Implement public-only launch mail, opt-out links, generation and gate rechecks, durable provider keys and ambiguous-send reconciliation in apps/api/plane/releases/mail.py and apps/api/plane/bgtasks/release_mail.py.
- [ ] T043 [US3] Expose policy, transition and idempotent publish actions in apps/api/plane/app/views/releases.py and apps/api/plane/app/urls/releases.py. Add review, schedule, preview and launch controls plus actor timeline to apps/web/components/releases/manager.tsx and apps/web/components/releases/settings.tsx.
- [ ] T044 [US3] Expose public JSON list, aliases, detail and opaque media under apps/api/plane/space/views/changelog.py and apps/api/plane/space/urls/__init__.py. Add session-bound live previews, media and single-use origin/workspace/nonce popup exchange in apps/api/plane/app/views/changelog.py and apps/api/plane/app/urls/releases.py.
- [ ] T045 [US3] Implement revision-keyed public fragments behind live checks, private no-store and transactional revision bumps for all delivery contract changes in apps/api/plane/releases/cache.py and apps/api/plane/releases/access.py.
- [ ] T046 [US3] Register basename-aware list and detail SSR before generic project routing and staging panel in apps/space/app/routes.ts. Implement ribbon merge, verified unpublished detail, popup preview and session-bound images in apps/space/components/changelog/preview.tsx and apps/space/components/changelog/list.tsx.
- [ ] T047 [US3] Revalidate on commit, focus, navigation, restoration and minute boundaries, evict stale sessions and isolate previews from all engagement in apps/space/store/changelog.ts and apps/web/store/releases.ts.

## Phase 6: User Story 4 - Follow a branded changelog (P2)

**Goal** Deliver branded public pages, RSS and confirmed subscriptions with stable links.

**Independent test** Seed 51 public editions and restricted decoys. Verify newest 50 in RSS, one valid and one expired confirmation, unsubscribe, frozen content after correction and 404 on all archived aliases.

### Tests
- [ ] T048 [P] [US4] Test branding, full RSS, alias collisions, immutable notes, archive, signup, expiry, replay and rejoining against both contracts in apps/api/plane/tests/integration/test_changelog.py.
- [ ] T049 [P] [US4] Verify cursor, confirmation and opt-out client responses in packages/services/src/changelog.test.ts.

### Implementation
- [ ] T050 [P] [US4] Implement admin branding, private logo, validated product link, permanent correction aliases, frozen-content guards and owner/admin archive with invalidation and send suppression in apps/api/plane/releases/edition.py. Connect management handlers in apps/api/plane/app/views/changelog.py and apps/api/plane/app/views/releases.py.
- [ ] T051 [P] [US4] Implement throttled generic signup, single-use confirmation, fresh generations and idempotent unsubscribe in apps/api/plane/releases/subscriptions.py and apps/api/plane/space/views/subscriptions.py. Register in apps/api/plane/space/urls/__init__.py and send confirmation via apps/api/plane/releases/mail.py.
- [ ] T052 [US4] Add typed reader calls in packages/services/src/changelog.ts, admin branding in apps/web/components/releases/settings.tsx and branded detail/list with counts, owned images and subscription forms in apps/space/components/changelog/list.tsx.
- [ ] T053 [US4] Register confirmation, direct opt-out and feed.xml routes in apps/space/app/routes.ts. Implement token POST pages in apps/space/components/changelog/subscriptions.tsx and RSS 2.0 with filtered full notes, stable GUIDs, absolute links and scheduled or actual dates in apps/space/app/routes/changelog-feed.ts.

## Phase 7: User Story 5 - Reach the right in-app readers (P2)

**Goal** Deliver a personalized widget with authorized engagement and Intake routing.

**Independent test** Switch both-groups, Enterprise, Basic, expired, anonymous and preview sessions in one embed. Verify visible twenty, media, counts, cross-device reads, replacement reactions, linked Intake, unavailable routing, retirement and immediate key rotation.

### Tests
- [ ] T054 [P] [US5] Test targeting, retarget, key and identity contracts, hidden media, reactions, reads and atomic feedback retries in apps/api/plane/tests/integration/test_changelog_widget.py.
- [ ] T055 [P] [US5] Test origin and source checks, expiry, logout, stale responses and scoped anonymous storage in packages/services/src/widget.test.ts.

### Implementation
- [ ] T056 [P] [US5] Implement audience administration, retirement, audited overlay retargeting and three-level targeting in apps/api/plane/releases/audiences.py. Bind management and layout actions in apps/api/plane/app/views/changelog.py and apps/api/plane/app/views/release_content.py.
- [ ] T057 [P] [US5] Implement snippet rotation, protected admin secret provisioning, live workspace key checks before cache and pinned PyJWT validation with anonymous fallback in apps/api/plane/releases/identity.py per contracts/delivery.md.
- [ ] T058 [P] [US5] Create Issue, IssueLink, IntakeIssue and Feedback atomically as system actor with requester, prescribed title, authorized deep link and request deduplication in apps/api/plane/releases/feedback.py. Return feedback_unavailable for invalid destinations.
- [ ] T059 [US5] Expose admin key and project controls in apps/api/plane/app/views/changelog.py and apps/api/plane/app/urls/releases.py. Implement widget entries, authenticated media, read, reaction and feedback routes in apps/api/plane/space/views/widget.py and apps/api/plane/space/urls/__init__.py with per-action visibility, rate limits, anonymous IDs and batched totals.
- [ ] T060 [P] [US5] Add settings for audiences, project, snippet, rotation and customer-server signing examples in apps/web/components/releases/settings.tsx and per-level targeting and explicit remediation in apps/web/components/releases/layout.tsx.
- [ ] T061 [P] [US5] Build origin-checked iframe loader with identify and logout in apps/space/public/widget.js and typed header-based requests, cancellation, expiry and stale-response handling in packages/services/src/widget.ts.
- [ ] T062 [US5] Register widget route in apps/space/app/routes.ts and implement theme-aware What's new badge, panel, preview integration, restricted blob images, deep links and feedback errors in apps/space/components/changelog/widget.tsx. Manage anonymous local and identified remote reads, unread totals, reaction replacement and identity cleanup in apps/space/store/widget.ts.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T063 [P] Instrument FR-024 server metrics, opaque first-open pixel and monthly denominators in apps/api/plane/releases/metrics.py and apps/api/plane/space/views/changelog.py. Verify fixture totals, proxy bias and preview and sensitive-data exclusions in apps/api/plane/tests/integration/test_release_metrics.py.
- [ ] T064 [P] Instrument widget opens, public fragment hits and edge timings in apps/space/store/changelog.ts and apps/api/plane/releases/cache.py. Replay quickstart step 8 and record sample sizes, concurrency, misses and SC-004 thresholds in specs/001-releases-changelog/quickstart.md.
- [ ] T065 Run all checks and acceptance steps in specs/001-releases-changelog/quickstart.md including Docker pytest, Vitest, locale parity, pnpm check, mail capability and partner walkthrough. Record SC-001–005 evidence and unresolved rollout blockers before each cohort.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → {US4, US5} → Polish. US3 supplies basic Space, staging preview and launch mail for seeded subscribers. US4 and US5 can use separate publication fixtures. Serialize edits to shared routes, settings, locale catalogs and handlers. Within each phase complete tests first, then independent services, HTTP integration and UI. Run each independent test before advancing.

## Parallel examples by story

- US1 — Build membership matching alongside ownership and sorting.
- US2 — Develop note normalization, grouping and isolated fetching independently.
- US3 — After publication commits are defined, split worker recovery, webhook and mail work.
- US4 — Implement subscription lifecycle alongside edition corrections.
- US5 — Develop audience, identity and Intake services in separate modules.

## Implementation Strategy

Deliver US1 as the internal assembly MVP. Add shared authoring and scheduled launch incrementally to complete P1. Split public distribution and widget work after US3, integrate shared files sequentially, then run the complete rollout rehearsal.
