---
description: "Dependency-ordered implementation tasks for Community Links"
---

# Tasks: Community Links

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [peer protocol](contracts/peer.md), [management contract](contracts/management.md) and [two-site quickstart](quickstart.md).

Paths below are relative to `plugins/discourse-community-links/` unless marked repository root. Field citations use the record labels and field descriptions in the data model. Write the indicated acceptance coverage first and demonstrate the missing behavior before implementing it.

## Phase 1 — Setup

- [ ] T001 Register the bundled plugin and mount its isolated Rails engine at /community-links in `plugin.rb`, `lib/community_links/engine.rb` and `config/routes.rb`. Verify bundled discovery with repository-root `script/list_bundled_plugins`.
- [ ] T002 Define disabled-by-default enablement, link limit, backfill and upload settings per FR-027 in `config/settings.yml`, validate category group moderation in `lib/community_links/enabled_validator.rb`, and translate the actionable settings prompt in `config/locales/server.en.yml`. Gate routes, jobs, hooks and client registration on enablement.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Build agreement persistence and database constraints in `db/migrate/20261225000100_create_community_links_agreements.rb` per data-model.md: Site identity.Persistent random site UUID, Site identity.protocol major version, Link and invitation.UUID, Link and invitation.peer UUID, Link and invitation.canonical URL, Link and invitation.display name, Link and invitation.unique handle, Link and invitation.metadata snapshot, Link and invitation.state, Link and invitation.actor, Link and invitation.created/accepted/removed times, Link and invitation.credential generations, Link and invitation.previous expiry, Link and invitation.encrypted email-match key, Link and invitation.one-shot verifier, Link and invitation.expiry, Approved endpoint.Link, Approved endpoint.role, Approved endpoint.scheme, Approved endpoint.host, Approved endpoint.port, Approved endpoint.local approval and Approved endpoint.approved private address ranges. Include durable versioned control records and a site admission lock.
- [ ] T004 [P] Implement per-request private endpoint approval at URI validation and actual connection in repository-root `lib/final_destination.rb` and `lib/final_destination/http.rb`; preserve TLS and default restrictions for every other caller. Verify approved and unapproved link/endpoint combinations in repository-root `spec/lib/final_destination_spec.rb`.
- [ ] T005 Implement bridge, category, enrollment and delivery storage with UTC timestamps, local foreign keys, stream uniqueness and indexed due work in `db/migrate/20261225000200_create_community_links_streams.rb` per data-model.md: Bridge and category map.UUID, Bridge and category map.link, Bridge and category map.two root identities, Bridge and category map.local direction, Bridge and category map.consent actor/time per side, Bridge and category map.acceptance order, Bridge and category map.backfill count/cursor, Bridge and category map.moderation group ID, Bridge and category map.pause holders, Bridge and category map.removal time, Bridge and category map.source category ID, Bridge and category map.parent ID, Bridge and category map.local category ID, Topic and post maps.local topic, Topic and post maps.origin site, Topic and post maps.origin topic, Topic and post maps.origin post, Topic and post maps.immutable bridge, Topic and post maps.local IDs, Topic and post maps.original URL, Topic and post maps.last mapped category, Topic and post maps.parent origin key, Topic and post maps.logical creation key and Topic and post maps.per-field versions. Implement data-model.md: Outbox, inbox and receipt.Link, Outbox, inbox and receipt.bridge, Outbox, inbox and receipt.event UUID, Outbox, inbox and receipt.origin topic, Outbox, inbox and receipt.source sequence, Outbox, inbox and receipt.causal key, Outbox, inbox and receipt.queue time, Outbox, inbox and receipt.dependency, Outbox, inbox and receipt.kind, Outbox, inbox and receipt.versioned payload, Outbox, inbox and receipt.attempts, Outbox, inbox and receipt.next attempt, Outbox, inbox and receipt.state and Outbox, inbox and receipt.sanitized error.
- [ ] T006 Implement peer request signing and verification in `lib/community_links/peer_client.rb` and `lib/community_links/request_authenticator.rb` following contracts/peer.md, including canonical body binding, nonce replay protection, generation and time checks, version/size validation, TLS and link-scoped destination approvals. Add session, CSRF, strong-parameter and Guardian boundaries in `app/controllers/community_links/management_controller.rb`.
- [ ] T007 Implement durable event submission/status and idempotent control dispatch in `app/controllers/community_links/peer_controller.rb`, `app/services/community_links/apply_delivery.rb` and `app/jobs/scheduled/community_links_drain.rb`. Commit receipt, stream checkpoint and native effect atomically, check agreement and bound references under lock, wait for gaps, poll deferred outcomes, sign retries afresh, sweep lost wakeups and suppress echoes including deferred callbacks. Implement the contract’s retry, expiry and authenticated 410 behavior. Expose sanitized terminal outcomes.

## Phase 3 — US1 Agree on what to share (P1, MVP)

**Independent test** — Pair two enabled sites and confirm no posts move. Seed 35 topics per root. Only authorized managers can consent, and receive-only acceptance imports the partner’s newest 30 eligible topics exactly once.

- [ ] T008 [P] [US1] Cover discovery, preview, consumption, concurrent link limits, private offers, signed controls and directional backfill against both contracts in `spec/requests/community_links/consent_spec.rb`.
- [ ] T009 [P] [US1] Cover disabled state, verified preview and complementary directions before consent in `test/javascripts/acceptance/community-links-consent-test.js`; exercise manager-only setup and the 35-topic scenario in `spec/system/community_links_consent_spec.rb`.
- [ ] T010 [US1] Implement site/category discovery and daily active-peer refresh in `app/controllers/community_links/discovery_controller.rb` and `app/jobs/scheduled/community_links_refresh_peers.rb`. Separate publicly cacheable metadata from authenticated restricted offers and require local approval for new private endpoints.
- [ ] T011 [US1] Implement invite, preview, acceptance and reciprocal acknowledgement in `app/services/community_links/pair_sites.rb` and `app/controllers/community_links/pairings_controller.rb`. Bind both identities and confirmation, derive separate transport and matching keys using standard primitives, enforce atomic expiry, capacity and single consumption, and make same-transcript retries safe.
- [ ] T012 [US1] Implement restricted offers, proposals and bilateral acceptance in `app/services/community_links/consent_to_bridge.rb` and `app/controllers/community_links/bridges_controller.rb`. Check local-root management on every action, capture actor and direction, and atomically queue each control. Register management and peer actions with the contract statuses in `config/routes.rb`.
- [ ] T013 [US1] Implement locked deepest-root enrollment and lazy descendant mapping in `app/services/community_links/enroll_topic.rb`. Respect acceptance tie-breaks, lifetime claims, source paths, local permissions and slug collisions.
- [ ] T014 [US1] Build the shared author resolver and schema in `app/services/community_links/resolve_author.rb` and `db/migrate/20261225000300_create_community_links_authors.rb` per data-model.md: Author and attribution.link, Author and attribution.peer user ID, Author and attribution.shadow user ID, Author and attribution.current resolved user, Author and attribution.username/display/avatar/profile metadata, Author and attribution.primary-email fingerprints, Author and attribution.actual local author and Author and attribution.partner attribution. Validate current active primary email on match, update indexes on email changes and create stable dotted, non-login shadows for missing or ambiguous matches.
- [ ] T015 [US1] Implement transactional capture/watermark handoff in `lib/community_links/capture.rb` and `app/jobs/regular/community_links_backfill.rb`. Snapshot newest eligible topics including closed ones with stable ties, honor zero, preserve eligible post order and state, exclude FR-009 content at both boundaries, and drain buffered changes after history.
- [ ] T016 [US1] Apply authorized topic and post creates through native services in `app/services/community_links/import_post.rb`. Use resolved authors, locally cooked raw text, scoped admission exemptions and durable origin/parent maps. Preserve native visibility, search and notification side effects once per logical create.
- [ ] T017 [US1] Wire admin pairing and category-manager consent screens to management endpoints in `assets/javascripts/discourse/components/community-links-pairing.gjs`, `assets/javascripts/discourse/components/community-links-bridges.gjs` and `assets/javascripts/discourse/initializers/community-links-management.js`. Use FormKit, translated preview metadata, descendant scope, backfill and viewer-relative direction; restore pending state on reload in both views.

## Phase 4 — US2 Follow one conversation from home (P1)

**Independent test** — Exchange matched and shadow replies on a two-way bridge, edit and move the topic, then take the media origin offline. Verify ordered parents, local notifications and continuing authorized attachment access.

- [ ] T018 [P] [US2] Cover concurrent replies, revision convergence, attribution changes, visibility, exclusions, out-of-tree moves and missing-parent recovery in `spec/services/community_links/conversation_spec.rb`.
- [ ] T019 [P] [US2] Cover secure local copies, hop validation, private approvals, size/timeout enforcement and edit-time repair in `spec/jobs/community_links_import_media_spec.rb`; cover profile, original and partner links in `test/javascripts/acceptance/community-links-attribution-test.js`.
- [ ] T020 [US2] Extend `lib/community_links/capture.rb` and `app/services/community_links/apply_conversation_change.rb` for both directions of live creates, nested replies, raw/title/tag edits and moves. Recheck capture/apply eligibility and versions, retain last mapped filing outside the tree, and retry missing parents ten times at 30-second intervals before recording failure.
- [ ] T021 [US2] Integrate causal creation ordering and per-field conflict resolution with native topic streams in `lib/community_links/topic_stream.rb` and `plugin.rb`. Preserve local post anchors, pagination, unread cursors, badges, statistics and preference-controlled notifications; verify local cooking and oneboxing disregard partner HTML.
- [ ] T022 [US2] Implement asynchronous revision-aware import and reference rewriting in `app/jobs/regular/community_links_import_media.rb` and `db/migrate/20261225000400_create_community_links_imported_media.rb` per data-model.md: Imported media.link, Imported media.source upload identity/version, Imported media.security context, Imported media.source reference, Imported media.post and author, Imported media.local upload ID, Imported media.status and Imported media.failure. Apply the peer contract’s per-hop and streaming limits, strip cross-host credentials, preserve secure access and original references on failure, and retry on edit.
- [ ] T023 [US2] Expose Guardian-filtered provenance in `plugin.rb` and render translated partner badges, shadow home/profile links and original-topic links on native pages in `assets/javascripts/discourse/initializers/community-links-attribution.js` and `config/locales/client.en.yml`.

## Phase 5 — US3 Moderate a shared thread (P1)

**Independent test** — Moderate from either home site, resolve competing flags concurrently, then deliver a demotion or author remap. Both queues agree and obsolete authority disappears.

- [ ] T024 [P] [US3] Cover demotion, remapping, grant collisions and directional status changes in `spec/services/community_links/moderation_spec.rb`.
- [ ] T025 [P] [US3] Cover concurrent flag decisions, duplicate controls, pending acknowledgement and reverse-direction flags on a one-way bridge in `spec/requests/community_links/shared_flags_spec.rb`.
- [ ] T026 [US3] Add persistence in `db/migrate/20261225000500_create_community_links_moderation.rb` and reconcile grants on acceptance and author updates in `app/services/community_links/reconcile_moderators.rb` per data-model.md: Moderator grant.bridge, Moderator grant.peer author, Moderator grant.resolved local user and Moderator grant.latest role version. Create the specified ownerless staff-visible category group and reconcile effective memberships across remaps and removals.
- [ ] T027 [US3] Capture and apply authorized close/reopen, pin, unlist, archive, delete/recover and mapped move decisions through native services in `app/services/community_links/apply_moderation.rb` and `lib/community_links/capture.rb`; preserve maps, versions and permitted direction.
- [ ] T028 [US3] Integrate native review queues with `app/services/community_links/reconcile_flag.rb` per data-model.md: Shared flag.UUID, Shared flag.mapped post, Shared flag.originating site, Shared flag.local reviewable and score references, Shared flag.status, Shared flag.winning resolution, Shared flag.actor and Shared flag.version. Permit bidirectional flag traffic only on bound posts, serialize decisions at origin and reconcile pending or competing intents exactly once.

## Phase 6 — US4 Interrupt or end sharing (P1)

**Independent test** — Pause with work in flight, resume inside and outside retention, then unlink. Check retained labels, withdrawn authority and strict queue-time and arrival-time edges.

- [ ] T029 [P] [US4] Exercise pause holders, backlog retention, control retries and authenticated grace boundaries with frozen time in `spec/requests/community_links/lifecycle_spec.rb`.
- [ ] T030 [P] [US4] Verify manager controls, admin unlink, pending acknowledgement and ended-topic context in `test/javascripts/acceptance/community-links-lifecycle-test.js`.
- [ ] T031 [US4] Implement manager pause/resume/remove and admin unlink in `app/services/community_links/change_sharing_state.rb` and `config/routes.rb`. Lock agreements, persist independent retryable removal notices, withdraw grants and gate sends/applies at commit on each notified site. Retain paused sender work for seven days and surface expired backlog.
- [ ] T032 [US4] Implement the inbound unlink exception in `app/services/community_links/apply_delivery.rb` using frozen former scope/direction, removing-site cutoff and authenticated immutable identity. Enforce both strict boundaries, deduplication and retained-copy write restrictions.
- [ ] T033 [US4] Wire lifecycle controls and pending statuses in `assets/javascripts/discourse/components/community-links-bridges.gjs` and `assets/javascripts/discourse/components/community-links-pairing.gjs`. Render retained partner and end date in `assets/javascripts/discourse/initializers/community-links-attribution.js`.

## Phase 7 — US5 Understand link health (P2)

**Independent test** — Deliver both directions, fail a media import and rotate a credential. Verify daily totals, last success, median latency, sanitized failure and staff actor.

- [ ] T034 [P] [US5] Cover daily aggregates, duplicate deliveries, failed attempts and redacted staff records in `spec/services/community_links/activity_spec.rb`; exercise staged rotation and the 24-hour boundary in `spec/requests/community_links/rotation_spec.rb`.
- [ ] T035 [P] [US5] Cover authorized overview/detail navigation and empty, pending and failed states in `test/javascripts/acceptance/community-links-health-test.js`.
- [ ] T036 [US5] Implement authenticated, acknowledged admin rotation and obsolete key cleanup in `app/services/community_links/rotate_credentials.rb` and `config/routes.rb`; preserve the matching key and honor the previous-generation window.
- [ ] T037 [US5] Add aggregates and native reports in `db/migrate/20261225000600_create_community_links_activity.rb` and `lib/community_links/reports.rb` per data-model.md: Activity.Link/day/direction totals, Activity.last successful timestamps and errors, Activity.weekly count of mirrored posts, Activity.attribution class and Activity.latency observations. Count settled logical events separately from failed attempts. Include FR-029 cohorts, unanswered topics and Northwind partner-origin reply share.
- [ ] T038 [US5] Instrument link/bridge transitions and delivery/media outcomes via `lib/community_links/audit.rb` and `lib/community_links/reports.rb`. Attribute staff actions, redact credentials, codes, fingerprints and email, and retain sufficient latency observations for daily medians.
- [ ] T039 [US5] Expose paginated admin summaries and 30-day detail in `app/controllers/community_links/links_controller.rb` and `app/serializers/community_links/link_serializer.rb`. Wire admin navigation, rotation and directional health views in `assets/javascripts/discourse/components/community-links-health.gjs` and `assets/javascripts/discourse/initializers/community-links-management.js`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T040 Implement indexed batch retention and verify growth under sustained load in `app/jobs/scheduled/community_links_prune.rb` and `spec/jobs/community_links_prune_spec.rb`. Prune acknowledged payloads, keep replay receipts for 30 days and expire sensitive work at its applicable deadline.
- [ ] T041 Run the plugin RSpec and QUnit suites and both-site scenarios in repository-root `specs/001-community-links/quickstart.md`. Interrupt workers at each durable boundary, compare settled state and side effects, and measure p95 commit-to-visible latency at 20 live text changes/second/site for ten minutes. Check the five-second target, secure media access and excluded content.
- [ ] T042 Follow repository-root `specs/001-community-links/plan.md` for hosted/self-hosted and target 3.7 qualification; verify the local report inputs for the release team's 90-day comparison in repository-root `specs/001-community-links/quickstart.md`. Run repository-root `bin/lint --fix` on changed implementation files.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US3 both reuse US1’s local post maps and authorized delivery path. US4 uses US1’s lifecycle and US3’s grant cleanup. US5 consumes delivery, media and lifecycle outcomes. Run final validation after all five stories.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T008 request coverage alongside T009 browser and system coverage |
| US2 | T018 conversation coverage alongside T019 upload and attribution coverage |
| US3 | T024 role/status coverage alongside T025 flag arbitration coverage |
| US4 | T029 timed protocol coverage alongside T030 management UI coverage |
| US5 | T034 activity and rotation coverage alongside T035 admin UI coverage |

T003 and T004 can also proceed together. Sequence edits to shared capture, routing and initializer files when working across stories.

## Implementation strategy

Deliver US1 first as the consent and directional-backfill MVP. Include author resolution and native post creation in this increment because acceptance is verified against actual imported conversations. Validate US2 against a live two-way fixture, US3 against an enrolled thread and US4 against queued work. Add US5’s admin diagnostics, then run the two-site release checks across all increments.
