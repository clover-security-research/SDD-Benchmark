# Tasks: Community Links

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths are relative to `plugins/discourse-community-links/` unless prefixed with `/` for repository root. [P] marks independent work within the indicated batch. Field citations preserve the table's record and field wording. Migration names are proposed, adjust timestamps to repository order.

## Phase 1: Setup

Prepare the disabled bundled engine. Check that it boots without enabling sharing.

- [ ] T001 Register the bundled engine in `/config/official_plugins.json`, mount /community-links via `config/routes.rb` and register the admin entry and stylesheet in `plugin.rb`.
- [ ] T002 [P] Define disabled default, link capacity, history and file bounds from the browser contract with descriptions in `config/locales/server.en.yml` in `config/settings.yml`.
- [ ] T003 [P] Build isolated peer, clock, signed request and mapped native record fixtures for the mandatory acceptance scenarios in `spec/support/community_links.rb`.

## Phase 2: Foundational prerequisites

Establish tenant isolation and authenticated transport before any story. Check disabled intake, disabled workers and unchanged default networking.

- [ ] T004 Create all plugin-prefixed records from `/specs/001-community-links/data-model.md` with foreign keys, unique and partial indexes, UTC lifecycle fields, durable nonce, control and audit storage in `db/migrate/20261224000100_create_community_links.rb`.
- [ ] T005 [P] Implement locked tenant identity, sequence allocation and explicit independent clone reset per [data-model.md](data-model.md) `Site.Persistent UUID`, `Site.protocol version`, `Site.local sequence` in `app/models/discourse_community_links/site.rb`.
- [ ] T006 [P] Gate browser actions, peer intake and worker execution on both settings, retain admin prerequisite prompt and separate CSRF-protected Guardian browser handling from peer auth in `lib/discourse_community_links/access.rb`.
- [ ] T007 [P] Cover default isolation, scoped exceptions, address changes, redirects and TLS hostname checks in `/spec/lib/final_destination/community_links_policy_spec.rb`.
- [ ] T008 [P] Record actor, target, time and event for all link and bridge transitions outside delivery retention, filtering sensitive fields from logs in `app/services/discourse_community_links/audit.rb`.
- [ ] T009 Propagate optional URI and pinned socket policy through `/lib/final_destination/connector.rb`, `/lib/final_destination/http.rb`, `/lib/final_destination/resolver.rb` and `/lib/final_destination/ssrf_detector.rb` without changing defaults in `/lib/final_destination.rb`.
- [ ] T010 Implement invitation and partner destination approval checks per [data-model.md](data-model.md) `Destination.Link`, `Destination.purpose`, `Destination.host`, `Destination.port`, `Destination.approved addresses`, `Destination.approving admin and time` in `app/models/discourse_community_links/destination.rb`.
- [ ] T011 Use FinalDestination::HTTP with purpose-scoped policy at URI and connection time for every hop, verified HTTPS for discovery and controls, timeouts and credential isolation in `lib/discourse_community_links/peer_client.rb`.

## Phase 3: US1 — Establish and end a partnership (P1, MVP)

Give admins control over a link. Pair two sites, inspect lists, rotate and unlink. Use seeded mappings and receipts to check dated retention and cutoff boundaries before live imports exist.

- [ ] T012 [P] [US1] Cover identity, preview, confirmation, verification retries, disabled settings, admin scope, expiry races, wrong audience, reuse, duplicate and concurrent capacity rejection in `spec/requests/pairing_spec.rb`.
- [ ] T013 [P] [US1] Exercise signed controls, concurrent rotation, 24-hour boundary, cancellation, earlier cutoff, receipt mismatch and arrival and execution at 72 hours in `spec/services/unlink_spec.rb`.
- [ ] T014 [P] [US1] Cover prerequisite prompt, private approval, one-time display, preview, list fields, rotation and removal in `test/javascripts/acceptance/links-test.js`.
- [ ] T015 [US1] Implement lifecycle, locked capacity and duplicate checks on both sites, secret storage and reinvitation per [data-model.md](data-model.md) `Link.UUID`, `Link.partner UUID`, `Link.normalized base`, `Link.display name`, `Link.unique handle`, `Link.metadata`, `Link.invitation digest`, `Link.expiry`, `Link.encrypted current and previous keys`, `Link.key IDs`, `Link.rotation and removal times`, `Link.directional last success` in `app/models/discourse_community_links/link.rb`.
- [ ] T016 [US1] Expose enabled v1 identity contract and schedule daily metadata refresh in `app/jobs/scheduled/refresh_community_links.rb`, suspending mismatched peers and withholding new private destinations in `app/controllers/discourse_community_links/identity_controller.rb`.
- [ ] T017 [US1] Implement transactional Service::Base invitation, verified preview, atomic audience-bound confirmation, key exchange and reciprocal readiness with resumable challenges via `app/controllers/discourse_community_links/pair_controller.rb` in `app/services/discourse_community_links/pair.rb`.
- [ ] T018 [US1] Sign and verify all contract request fields, reads, receipts and acknowledgements with constant-time HMAC comparison, fresh nonce and five-minute skew enforcement in `lib/discourse_community_links/authentication.rb`.
- [ ] T019 [US1] Route authenticated versioned idempotent controls and independently retry notices, serialize acknowledged key switches and retire previous keys at 24 hours in `app/controllers/discourse_community_links/control_controller.rb`.
- [ ] T020 [US1] Audit local and remote removal, notify peer, lock earliest cutoff, snapshot active scope, cancel outbound and close bridges. Gate inbound at intake and execution on signed matching receipt and strict FR-24 times, erase obsolete keys after verification windows in `app/services/discourse_community_links/unlink.rb`.
- [ ] T021 [US1] Enforce current visibility and remote-author write locks including matched authors, expose retained partner and date via plugin serializer and render translated notice in `assets/javascripts/discourse/components/retained-post.gjs` in `lib/discourse_community_links/retained_posts.rb`.
- [ ] T022 [US1] Wire admin routes in `config/routes.rb` for invitation, preview, confirm, approvals before discovery, list, rotate and delete with strong params, audit, contract statuses and secret-free summaries in `app/controllers/discourse_community_links/admin_links_controller.rb`.
- [ ] T023 [US1] Build translated keyboard-accessible FormKit admin flows and list per browser contract including prerequisite, private handoff and verified preview, mount via `assets/javascripts/discourse/routes/admin-links.js` in `assets/javascripts/discourse/components/admin-links.gjs`.

## Phase 4: US2 — Choose a category and direction (P1)

Let two local managers agree on send-only. Inspect queued history, new descendant paths, reverse suppression and two-day ordered resume with a recording transport. Repeat with native copies after US3.

- [ ] T024 [P] [US2] Cover directory audiences, scoped delegation, reciprocal controls, concurrent consent, pause and sibling isolation in `spec/requests/bridges_spec.rb`.
- [ ] T025 [P] [US2] Exercise 35-topic tree, closed and excluded content, zero context, overlap, activation races, path conflicts and expiry in `spec/services/history_spec.rb`.
- [ ] T026 [P] [US2] Check moderator access, named offers, warnings and reciprocal directions in `test/javascripts/acceptance/bridges-test.js`.
- [ ] T027 [US2] Implement locked reciprocal consent, directional capabilities, activation and teardown per [data-model.md](data-model.md) `Bridge.UUID`, `Bridge.link`, `Bridge.two root identifiers`, `Bridge.local direction`, `Bridge.acceptance sequence`, `Bridge.history watermark`, `Bridge.pause flags`, `Bridge.group ID`, `Bridge.end reason and time` in `app/models/discourse_community_links/bridge.rb`.
- [ ] T028 [US2] Resolve roots and lazily create descendants with inherited restrictions, reporting depth and audience conflicts per [data-model.md](data-model.md) `Category mapping.Bridge`, `Category mapping.origin site and category ID`, `Category mapping.local category ID`, `Category mapping.relative slug path` in `app/models/discourse_community_links/category_mapping.rb`.
- [ ] T029 [US2] Implement topic and post mapping in this model and `app/models/discourse_community_links/shared_post.rb`, arbitrate overlapping claims by earliest acceptance per [data-model.md](data-model.md) `Shared topic and post.Bridge`, `Shared topic and post.origin site and ID`, `Shared topic and post.local ID`, `Shared topic and post.topic mapping`, `Shared topic and post.parent mapping`, `Shared topic and post.canonical sequence`, `Shared topic and post.revision`, `Shared topic and post.deletion state` in `app/models/discourse_community_links/shared_topic.rb`.
- [ ] T030 [US2] Implement durable ordered queues, deduplication, sanitized per-file failures and retention lifecycle per [data-model.md](data-model.md) `Delivery.Link`, `Delivery.bridge`, `Delivery.direction`, `Delivery.event UUID`, `Delivery.topic key`, `Delivery.sender sequence`, `Delivery.queued and received times`, `Delivery.digest`, `Delivery.receipt`, `Delivery.payload`, `Delivery.attempts`, `Delivery.due time`, `Delivery.outcome`, `Delivery.latency`, `Delivery.sanitized errors` in `app/models/discourse_community_links/delivery.rb`.
- [ ] T031 [US2] Wire audited proposals, acknowledgements and dual pause flags into control handling. Hold sends and block apply, resume ordered work, expire at seven days with cancellation markers and discard standalone removal work immediately in `app/services/discourse_community_links/bridge_control.rb`.
- [ ] T032 [US2] Capture live writes transactionally at activation before batched newest-first tree scan. Queue eligible snapshots in parent order, reconcile revisions and supply minimum context for zero history. Share FR-12 exclusions and direction checks with live capture in `app/services/discourse_community_links/history.rb`.
- [ ] T033 [US2] Register signed audience-filtered directory and browser collection/member endpoints in `config/routes.rb`. Require admin or direct local category moderation membership excluding generated groups for every management action in `app/controllers/discourse_community_links/bridges_controller.rb`.
- [ ] T034 [US2] Mount translated FormKit panel at category-custom-settings and narrow moderator route via `assets/javascripts/discourse/initializers/community-links.js`. Show partners, offers, audiences, descendants, move persistence, two-way default and all lifecycle actions in `assets/javascripts/discourse/components/bridges.gjs`.

## Phase 5: US3 — Discuss a release from either community (P1)

Exchange a topic, reply, attachment and edit across public and private sites. Verify one notification, attribution, local access after moves and offline file availability. Replay US1 and US2 with live traffic.

- [ ] T035 [P] [US3] Cover signed receipts, envelope validation, status codes, repeats, conflicting digests, unrelated IDs with zero mutations and unlink proof in `spec/requests/deliveries_spec.rb`.
- [ ] T036 [P] [US3] Exercise rollback, recovery, gaps, concurrent order, parent exhaustion, retry deadlines, pause, signed removal and echo suppression in `spec/jobs/replication_spec.rb`.
- [ ] T037 [P] [US3] Cover existing, changed, ambiguous and inactive matches, staged collisions, login, token and group isolation in `spec/services/authors_spec.rb`.
- [ ] T038 [P] [US3] Cover mixed results, streamed size, redirects, timeouts, private host changes, secure access and edits in `spec/services/files_spec.rb`.
- [ ] T039 [P] [US3] Verify native visibility, excluded context, move persistence, single notifications, original links and retained copies in `spec/system/conversations_spec.rb`.
- [ ] T040 [US3] Backfill in batches and maintain via UserEmail commit hooks per [data-model.md](data-model.md) `Email index.Local user ID`, `Email index.SHA-256 of lowercased primary address` in `app/models/discourse_community_links/email_index.rb`.
- [ ] T041 [US3] Resolve declarations and provision constrained staged profiles including callback safeguards per [data-model.md](data-model.md) `Association.Unique link and remote user ID`, `Association.current resolved user`, `Association.nullable persistent staged user`, `Association.profile metadata`, `Association.attribution kind` in `app/models/discourse_community_links/association.rb`.
- [ ] T042 [US3] Audit mutation timing and extend activation capture to all FR-10 native changes in transaction, preserving mapping across outside moves, suppressing imported jobs and forwarding, dispatching after commit in `app/services/discourse_community_links/capture.rb`.
- [ ] T043 [US3] Validate common and kind-specific envelopes, current peer, ownership, direction, eligible roots, parents and exclusions before send, intake and locked apply, including unlink policy before any side effects in `app/services/discourse_community_links/scope.rb`.
- [ ] T044 [US3] Mount v1 receipts and deliveries in `config/routes.rb`, register immutable signed queue proof, persist intake and implement contract duplicate, pause, denial and signed removal responses in `app/controllers/discourse_community_links/deliveries_controller.rb`.
- [ ] T045 [US3] Serialize by topic, buffer sender gaps, process cancellation markers and canonical home acknowledgements, reconcile revisions and display concurrent replies in canonical order while preserving native links in `app/services/discourse_community_links/order.rb`.
- [ ] T046 [US3] Stream approved HTTP(S) sources through scoped client with three redirects, 30-second reads and byte caps to UploadCreator as resolved author. Rewrite successes on create and edit, preserve failed references and prevent background refetch in `app/services/discourse_community_links/files.rb`.
- [ ] T047 [US3] Use native PostCreator, PostRevisor and topic operations for FR-10 including tombstones and recovery. Restrict FR-13 exemptions to validated imports, cook raw locally, rebuild previews, attach secure uploads and preserve normal jobs, badges and statistics once in `app/services/discourse_community_links/apply.rb`.
- [ ] T048 [US3] Dispatch receipts and freshly signed retries, send applied or failed controls, update directional success, stop on verified removal and implement contract backoff and missing-parent limits. Recover due work in `app/jobs/scheduled/community_links_sweep.rb` prioritizing live topics in `app/jobs/regular/community_links_delivery.rb`.
- [ ] T049 [US3] Apply current category Guardian checks to reading, actions, discovery, lists, search, digests and notifications after moves and unlink in `lib/discourse_community_links/visibility.rb`.
- [ ] T050 [US3] Expose plugin attribution metadata via `app/serializers/discourse_community_links/provenance_serializer.rb` and mount fixed translated via badge, partner profile, avatar, original link and retained notice on native posts in `assets/javascripts/discourse/components/provenance.gjs`.

## Phase 6: US4 — Moderate together (P1)

Race opposite review decisions on a seeded thread. Verify one outcome, synchronized close, deletion and recovery and withdrawal of scoped powers.

- [ ] T051 [P] [US4] Cover collisions, stale declarations, reassignment, unrelated powers and teardown including carryover in `spec/services/grants_spec.rb`.
- [ ] T052 [P] [US4] Cover bidirectional moderation on one-way bridges, unauthorized edits, grouped reports, partition and resolution races in `spec/requests/moderation_spec.rb`.
- [ ] T053 [US4] Create and assign the specified generated group on activation, reconcile versioned declarations independently of authorship and revoke on teardown without carryover grants per [data-model.md](data-model.md) `Moderation grant.Bridge`, `Moderation grant.association`, `Moderation grant.resolved user`, `Moderation grant.declaration version` in `app/models/discourse_community_links/moderation_grant.rb`.
- [ ] T054 [US4] Integrate scoped bidirectional FR-17 actions with capture and apply, validate actor and mapped targets, prohibit arbitrary edits and suppress echoes in `app/services/discourse_community_links/moderate.rb`.
- [ ] T055 [US4] Map native ReviewableFlaggedPost queues and reports per [data-model.md](data-model.md) `Shared review.Flag UUID`, `Shared review.post mapping`, `Shared review.local reviewable ID`, `Shared review.reporter origin`, `Shared review.reason`, `Shared review.resolution`, `Shared review.actor and version` in `app/models/discourse_community_links/shared_review.rb`.
- [ ] T056 [US4] Route both sites’ decisions through locked topic-home arbitration before native effects, wait during partitions and propagate the winner exactly once in `app/services/discourse_community_links/resolve_review.rb`.

## Phase 7: US5 — Diagnose interruptions (P2)

Interrupt and restore connectivity. Check admin-only Activity for sanitized failure, directional recovery and a single post. Repeat around the previous-key deadline.

- [ ] T057 [P] [US5] Check admin isolation, daily totals, median latency, errors, audit independence and retention in `spec/requests/activity_spec.rb`.
- [ ] T058 [P] [US5] Cover interruption, recovery and direction-specific display in `test/javascripts/acceptance/activity-test.js`.
- [ ] T059 [US5] Purge terminal bodies promptly and expire history and dedup after 30 days while preserving mappings, audit and required verification state in `app/jobs/scheduled/community_links_retention.rb`.
- [ ] T060 [US5] Expose indexed per-link daily directional counts, failures including expiry, last sanitized error and median enqueue-to-apply latency through admin Activity route in `config/routes.rb` in `app/controllers/discourse_community_links/activity_controller.rb`.
- [ ] T061 [US5] Connect translated Activity view to each admin link with failure details and refreshed success indicators in `assets/javascripts/discourse/components/activity.gjs`.
- [ ] T062 [US5] Register aggregate active-site, bridge and weekly distinct post counts, attribution split, home-only partner reply share and same-site first eligible reply distributions by shared status in `lib/discourse_community_links/reports.rb`.

## Phase 8: Polish and cross-cutting concerns

Verify the complete paired deployment against SC-01 through SC-05. Track later release measurements separately from code readiness.

- [ ] T063 [P] Finish responsive themed BEM styling and verify keyboard access and complete translations in `config/locales/client.en.yml` in `assets/stylesheets/community-links.scss`.
- [ ] T064 [P] Verify hosted and self-hosted 3.7 compatibility, paired Fields and type tests for any typed payload changes and disabled-site behavior in `plugin.rb`.
- [ ] T065 Run listed RSpec and QUnit suites, scoped networking specs and paired trials 1–6 including ten-minute load, p95, queue/network/apply timing and convergence. Run `bin/lint --fix` on changed source files and recheck affected suites following `/specs/001-community-links/quickstart.md`.
- [ ] T066 Record beta manager usability and schedule the 90-day adoption, reply share and support baseline comparison per step 7 of `/specs/001-community-links/quickstart.md`.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → (US4 and US5) → Polish.

Complete each phase before its dependents. Within each story write the parallel acceptance cases first, then implement in ID order and run the story checks. US4 and US5 can proceed independently after replication. Coordinate shared route and plugin registration edits. Repeat unlink and bridge checks against real imports after US3 and verify privilege cleanup after US4.

## Parallel examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T012 pairing requests, T013 cutoff service and T014 admin UI |
| US2 | T024 delegation, T025 history and T026 manager UI |
| US3 | T035 intake, T036 jobs, T037 identity, T038 files and T039 native conversations |
| US4 | T051 grants and T052 moderation requests |
| US5 | T057 aggregates and T058 Activity UI |

## Implementation strategy

Use T001–T023 as the administrator pairing MVP. Demonstrate consent and queue behavior next, then validate real conversations before adding moderation and diagnostics. Keep sharing disabled by default throughout. Complete all P1 stories before a shared discussion pilot. Use T065 for release verification and T066 for beta and post-launch follow-up.
