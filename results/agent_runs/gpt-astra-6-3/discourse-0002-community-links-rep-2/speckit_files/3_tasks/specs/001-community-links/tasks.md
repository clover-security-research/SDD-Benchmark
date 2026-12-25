# Tasks: Community Links

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [records](data-model.md), [interfaces](contracts/community-links.md) and [validation](quickstart.md).

## Format and path conventions

Paths are relative to `plugins/discourse-community-links/` unless prefixed by `repo/` for repository root or `design/` for this feature directory. Proposed filenames identify new work. [P] marks independent work within a ready phase. US labels follow spec.md. The model uses prose rows, so citations use the row name and literal field phrase. Each citation governs the associated schema and runtime behavior.

## Phase 1: Setup

- [ ] T001 Register the bundled isolated engine, admin navigation and base mount in `plugin.rb` and `config/routes.rb` following the blog plugin pattern.
- [ ] T002 [P] Define browser-contract defaults, ranges, moderation prerequisite validator and actionable translated prompt in `config/settings.yml`, `config/locales/server.en.yml` and `config/locales/client.en.yml`.
- [ ] T003 [P] Prepare isolated A/B/C fixtures, frozen time, stub transport, mail capture and receipt replay helpers in `spec/support/peers.rb` per design/quickstart.md.

## Phase 2: Foundational prerequisites

- [ ] T004 Implement runtime suspension for discovery, exchange and workers, admin and local category manager Guardian checks excluding delegated roles, and browser CSRF, parameter, rate and error handling in `lib/discourse_community_links/access.rb` and `app/controllers/discourse_community_links/base_controller.rb`.
- [ ] T005 [P] Add opt-in per-request connection grants in `repo/lib/final_destination/http.rb` and `repo/lib/final_destination/ssrf_detector.rb`. Preserve default denials and isolate grants by link and destination, including DNS changes.
- [ ] T006 [P] Create prefixed tables, indexes and ActiveRecord associations in `db/migrate/20261225000100_create_community_links.rb`, `app/models/discourse_community_links/link.rb`, `app/models/discourse_community_links/invitation.rb` and `app/models/discourse_community_links/site_identity.rb`. Implement clone reset and generation isolation per data-model.md — `Site identity.stable site UUID`, `Site identity.protocol version`, `Link.UUID`, `Link.local and peer site IDs`, `Link.normalized base URL including subfolder`, `Link.display name`, `Link.verified title/logo/upload origins`, `Link.local private grants`, `Link.version`, `Link.state`, `Link.verified_at`, `Link.last_success_in/out`, `Link.removed_at`, `Invitation and keys.Link`, `Invitation and keys.code digest`, `Invitation and keys.target origin`, `Invitation and keys.issued/expires/consumed times`, `Invitation and keys.confirmation ID`, `Invitation and keys.encrypted current and previous keys with key IDs and expiry`.
- [ ] T007 Build the ledger, stream locks and transactional audit writer in `db/migrate/20261225000200_create_community_link_deliveries.rb` and `app/models/discourse_community_links/delivery.rb`, `app/models/discourse_community_links/audit.rb` per data-model.md — `Delivery.link`, `Delivery.flow`, `Delivery.event UUID`, `Delivery.bridge`, `Delivery.topic key`, `Delivery.stream sequence`, `Delivery.queue time`, `Delivery.kind`, `Delivery.payload digest`, `Delivery.protected payload`, `Delivery.status`, `Delivery.attempts`, `Delivery.parent retries`, `Delivery.next_due`, `Delivery.received/applied/ack times`, `Delivery.sanitized failure`, `Delivery.contiguous cursor`, `Delivery.watermark`, `Audit and aggregates.actor/site`, `Audit and aggregates.action`, `Audit and aggregates.object IDs`, `Audit and aggregates.time`.
- [ ] T008 Implement verified HTTPS transport, per-hop URL validation, exact-byte signing, skew checks, authenticated receipts and sensitive data redaction per peer contract in `lib/discourse_community_links/transport.rb`.
- [ ] T009 Wire POST events and GET receipt polling in `config/routes.rb` and `app/controllers/discourse_community_links/events_controller.rb`. Validate typed envelopes, identity, generation, permissions and immutable replays before effects in `app/services/discourse_community_links/receive.rb`. Commit dedupe and effects atomically.
- [ ] T010 Implement transactional outbox, post-commit wakeups, due sweep, independent priority controls, signed retries, polling, terminal gaps, verified permanent responses and FR-17–18 retention/backoff in `app/jobs/regular/community_links_dispatch.rb` and `app/jobs/scheduled/community_links_sweep.rb`. Purge spent payloads while preserving durable cursors and notices.

**Checkpoint** — All stories require gated access, durable authenticated delivery and audit writes.

## Phase 3: User Story 1 - Agree on what to share (P1, MVP)

**Goal** — Pair sites and share only approved trees. **Independent test** — Run design/quickstart.md trials 1–2. Verify cancellation, no pre-consent copies, reciprocal direction, manager denial, history before live and future children.

- [ ] T011 [P] [US1] Implement site and authenticated public category discovery, daily refresh with last-good fallback and sanitized errors in `app/controllers/discourse_community_links/discovery_controller.rb` and `app/jobs/scheduled/community_links_refresh.rb`.
- [ ] T012 [P] [US1] Implement locked reservations, expiry, target checks, cancelable preview, callback challenges, compatibility, idempotent mutual confirmation and atomic rotation including grace and overlap rejection in `app/services/discourse_community_links/pair.rb` and `app/services/discourse_community_links/rotate.rb`. Audit transitions.
- [ ] T013 [US1] Expose discovery, peer preview/confirm and browser invitation, preview, confirmation, rotation and link summary routes with contract statuses in `config/routes.rb`, `app/controllers/discourse_community_links/links_controller.rb` and `app/controllers/discourse_community_links/handshakes_controller.rb`.
- [ ] T014 [P] [US1] Build translated admin FormKit settings, list, one-time code, verified preview, cancel, confirm and rotation flows in `admin/assets/javascripts/discourse/components/community-links.gjs` and `config/locales/client.en.yml`.
- [ ] T015 [P] [US1] Create bridge and descendant records with uniqueness and ACL-safe parent-first collision handling in `db/migrate/20261225000300_create_community_link_bridges.rb`, `app/models/discourse_community_links/bridge.rb` and `app/models/discourse_community_links/path.rb` per data-model.md — `Bridge.UUID`, `Bridge.link`, `Bridge.local category`, `Bridge.remote root ID`, `Bridge.proposed direction relative to proposer`, `Bridge.approvals and actors`, `Bridge.generation`, `Bridge.state`, `Bridge.history cutoff/cursors per sender`, `Bridge.moderation group ID`, `Bridge.removal snapshot`, `Path.Bridge`, `Path.origin site`, `Path.descendant ID`, `Path.parent mapping`, `Path.local category`.
- [ ] T016 [US1] Implement audited proposal and acceptance controls, pair locks, fresh consent on changes, scoped offers and reciprocal directions in `app/services/discourse_community_links/agree.rb`, `app/controllers/discourse_community_links/bridges_controller.rb` and `config/routes.rb`.
- [ ] T017 [P] [US1] Add localized category settings connector and manager navigation fallback with proposals, direction and allowed actions in `assets/javascripts/discourse/connectors/category-custom-settings/community-links.gjs`, `assets/javascripts/discourse/community-links-route-map.js` and `config/locales/client.en.yml`.
- [ ] T018 [P] [US1] Implement atomic ownership, deepest eligible root selection and persistent mappings in `db/migrate/20261225000400_create_community_link_maps.rb`, `app/models/discourse_community_links/topic_map.rb` and `app/models/discourse_community_links/post_map.rb` per data-model.md — `Topic and post maps.local topic`, `Topic and post maps.origin site`, `Topic and post maps.origin topic`, `Topic and post maps.local post`, `Topic and post maps.origin post`, `Topic and post maps.bridge`, `Topic and post maps.original URL`, `Topic and post maps.counterpart IDs`, `Topic and post maps.last valid placement`, `Topic and post maps.outside marker`, `Topic and post maps.per-field order keys`, `Topic and post maps.post parent identity`, `Topic and post maps.source raw`, `Topic and post maps.author association`, `Topic and post maps.order key`, `Topic and post maps.deletion marker`.
- [ ] T019 [US1] Implement indexed identity backfill, primary-address callbacks, active rematching, stable unclaimable staged profiles and credit snapshots in `db/migrate/20261225000500_create_community_link_authors.rb`, `app/services/discourse_community_links/resolve_author.rb` and `plugin.rb` per data-model.md — `Fingerprint.Local user ID`, `Fingerprint.indexed SHA-256 of UTF-8 lowercased primary email`, `Author and role.link`, `Author and role.remote user ID`, `Author and role.handle`, `Author and role.profile URL`, `Author and role.avatar`, `Author and role.partner name`, `Author and role.optional stable shadow user ID`, `Author and role.current match`, `Author and role.credited user per post`.
- [ ] T020 [US1] Implement transactional capture and verified native creation for new topics and historical posts in `app/services/discourse_community_links/create_topic.rb`, `plugin.rb` and where needed `repo/lib/post_creator.rb`. Apply FR-08 exclusions at capture, dispatch and receipt, require explicit creation, enforce FR-09–10, suppress deferred echoes and retain normal local effects.
- [ ] T021 [US1] Connect acceptance to consistent per-sender snapshot, bumped_at/ID selection, ordered eligible revisions, lazy paths and buffered live creation through history acknowledgement in `app/jobs/regular/community_links_backfill.rb` and `app/services/discourse_community_links/agree.rb`. Handle zero history and restart from cursors.

## Phase 4: User Story 2 - Participate from home (P1)

**Goal** — Converge conversations with local credit and files. **Independent test** — Use a seeded two-way pair for design/quickstart.md trials 3–5. Compare equal-time replies, Archive moves, author reuse, access and offline copies.

- [ ] T022 [P] [US2] Implement topic-locked merge by queue time, site UUID and event UUID, monotonic sequences, one-second idle progress, directional watermarks, expired ranges and missing-parent retries in `app/services/discourse_community_links/merge.rb`.
- [ ] T023 [P] [US2] Create revision-safe transfer storage in `db/migrate/20261225000600_create_community_link_media.rb` and `app/models/discourse_community_links/media_mapping.rb` per data-model.md — `Media mapping.Post`, `Media mapping.source revision`, `Media mapping.attachment identity`, `Media mapping.original reference`, `Media mapping.local Upload`, `Media mapping.outcome`, `Media mapping.error`.
- [ ] T024 [US2] Capture and apply replies, parent tuples, raw/title/tag edits and moves with per-field conflict checks in `plugin.rb` and `app/services/discourse_community_links/apply_content.rb`. Preserve outside placement and ownership, prevent relay and use native revision, cooking and notification paths exactly once.
- [ ] T025 [US2] Implement ordered pagination and stable reply navigation with opt-in stream ordering in `repo/lib/topic_view.rb` and `plugin.rb`. Preload authorized originals and attribution, enforce visibility across FR-09 surfaces and update affected model Fields and type tests alongside serialization.
- [ ] T026 [P] [US2] Render translated via credit, original links, fixed badge and shadow home card in `assets/javascripts/discourse/components/community-link-credit.gjs`, `assets/javascripts/discourse/initializers/community-links.js` and `config/locales/client.en.yml`.
- [ ] T027 [P] [US2] Implement scoped protected download grants and manifest validation in `config/routes.rb` and `app/controllers/discourse_community_links/media_controller.rb`. Bind grants to current mapped revisions and isolate credentials.
- [ ] T028 [US2] Implement asynchronous FR-15–16 streaming imports on creation and edits in `app/jobs/regular/community_links_media.rb` and `plugin.rb`. Enforce host, redirect, timeout and byte bounds, prevent preview/localization bypass, create credited ACL-protected uploads, recook current successes silently and retain failed references with individual reasons.

## Phase 5: User Story 3 - Moderate together (P1)

**Goal** — Scope partner powers and settle flags once. **Independent test** — Race opposing decisions on a mirrored flag, then close, delete and recover on a two-way pair. Compare outcomes, effects and category-only authority.

- [ ] T029 [P] [US3] Create role declarations and reconcile ownerless bridge groups on acceptance, updates and rematches in `db/migrate/20261225000700_create_community_link_roles.rb` and `app/services/discourse_community_links/reconcile_roles.rb` per data-model.md — `Author and role.bridge`, `Author and role.author`, `Author and role.latest order key`, `Author and role.granted user ID`. Follow Transitions for naming and visibility.
- [ ] T030 [P] [US3] Add bidirectional flag pairing and locked origin decisions in `db/migrate/20261225000800_create_community_link_reviews.rb` and `app/models/discourse_community_links/review_pair.rb` per data-model.md — `Review pair.Shared flag UUID`, `Review pair.post map`, `Review pair.origin`, `Review pair.local Reviewable ID`, `Review pair.peer ID`, `Review pair.pending proposal`, `Review pair.accepted decision ID`, `Review pair.action`, `Review pair.actor`, `Review pair.resolved_at`.
- [ ] T031 [US3] Capture and apply directional absolute closure, pin, listing, archive, topic/post deletion and recovery with tombstones and reversals in `plugin.rb` and `app/services/discourse_community_links/apply_content.rb`.
- [ ] T032 [US3] Coordinate every linked action before native effects in `repo/app/models/reviewable.rb` and `app/services/discourse_community_links/resolve_review.rb`. Relay flags and decisions both ways, expose pending state during outages and apply only committed effects once within direction.

## Phase 6: User Story 4 - Control and end sharing (P1)

**Goal** — Suspend or terminate exchange safely. **Independent test** — Run design/quickstart.md trials 6–7 with two bridges. Check isolated pause, ordered resume, strict noon and 72-hour boundaries, retained notices and revoked roles.

- [ ] T033 [P] [US4] Implement audited reciprocal pause, resume and terminal bridge removal in `app/services/discourse_community_links/control_bridge.rb`. Preserve phase, cursors and deadlines, detach groups and handle authenticated permanent removal without grace.
- [ ] T034 [P] [US4] Implement locked link cutoff, eligibility snapshots, outbound cancellation, durable authenticated notice and delayed key cleanup in `app/services/discourse_community_links/remove_link.rb`. Audit and reconcile concurrent removals to earliest cutoff.
- [ ] T035 [US4] Integrate both controls with dispatch and final locked apply in `app/jobs/regular/community_links_dispatch.rb` and `app/services/discourse_community_links/receive.rb`. Enforce contract pause responses and strict late-work rules without role grants or reopening.
- [ ] T036 [US4] Wire authorized actions and translated controls in `config/routes.rb`, `app/controllers/discourse_community_links/bridges_controller.rb`, `app/controllers/discourse_community_links/links_controller.rb`, `admin/assets/javascripts/discourse/components/community-links.gjs` and `assets/javascripts/discourse/connectors/category-custom-settings/community-links.gjs`. Display dated retained partner notices in `assets/javascripts/discourse/components/community-link-credit.gjs`.

## Phase 7: User Story 5 - Diagnose delivery problems (P2)

**Goal** — Explain failures and measure participation. **Independent test** — Compare a normal reply and oversized attachment against receipts, retained text, admin-only Activity and seeded weekly cohorts.

- [ ] T037 [P] [US5] Persist deduplicated UTC receipt summaries beyond ledger cleanup in `db/migrate/20261225000900_create_community_link_metrics.rb` and `app/jobs/scheduled/community_links_metrics.rb` per data-model.md — `Audit and aggregates.daily link/flow counts`, `Audit and aggregates.latency distribution`, `Audit and aggregates.weekly attribution/reply cohorts`.
- [ ] T038 [P] [US5] Implement consented active-site indicator, bridges per link and FR-22 cohort calculations including unanswered counts and opposite-origin denominator in `lib/discourse_community_links/reports.rb`. Exclude user IDs and content.
- [ ] T039 [US5] Expose admin-only daily counts, median queue-to-apply latency and recent redacted delivery, refresh and per-file errors in `config/routes.rb` and `app/controllers/discourse_community_links/activity_controller.rb`. Render translated Activity in `admin/assets/javascripts/discourse/components/community-link-activity.gjs`.

## Phase 8: Polish & cross-cutting concerns

- [ ] T040 Review responsive BEM styling, keyboard access, translated strings and disabled defaults in `assets/stylesheets/community-links.scss`, `config/locales/client.en.yml`, `config/locales/server.en.yml` and `plugin.rb`.
- [ ] T041 Run repository lint with fixes on changed sources and follow `design/quickstart.md` for suite, replay, privacy, load and beta acceptance checks. Record results, 3.7 compatibility, rollback by suspension and outstanding GA +90 measurements in `design/quickstart.md`.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish. US4 needs US3 role withdrawal. US5 reporting can start once US2 produces file outcomes, with final reconciliation after US4. Within phases follow ID order except independent groups below. Finish each story's independent check before advancing. The specification gives acceptance scenarios without requesting new test files, so use the planned validation procedures at checkpoints.

## Parallel examples

- Setup and foundation — T002/T003 after T001, then T004/T005/T006 before T007–T010.
- US1 — T011/T012 then T013, T014/T015 then T016, T017/T018 before T019–T021.
- US2 — T022/T023 then T024–T025, T026/T027 before T028.
- US3 — T029/T030 before T031–T032. Coordinate migration application in timestamp order.
- US4 — T033/T034 before worker and UI integration.
- US5 — T037/T038 using the agreed cohort definitions before T039.

## Implementation strategy

Deliver phases 1–3 as the isolated consent and initial-copy MVP. Add participation, moderation and lifecycle controls incrementally before beta. Split parallel work by the files above and serialize shared registrations and locale edits. Complete diagnostics and the plan's correctness and performance gates before beta, then require all three independent team trials before GA. Schedule SC-04 evaluation for the full observation window.
