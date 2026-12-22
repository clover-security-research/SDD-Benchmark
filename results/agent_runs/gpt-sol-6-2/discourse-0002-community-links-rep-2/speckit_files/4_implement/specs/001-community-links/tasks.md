---
description: "Implementation tasks for Community Links"
---

# Community Links implementation tasks

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), the [federation contract](contracts/federation.md), the [UI contract](contracts/ui.md) and [quickstart.md](quickstart.md). Apply the repository skills listed in the plan before implementing the corresponding changes. Proposed new filenames below are implementation targets. Use repository-standard timestamps for migration filenames.

## Phase 1 – Setup

- [X] T001 Register the bundled plugin and initialization hooks in `plugins/discourse-community-links/plugin.rb`, following `plugins/discourse-assign/plugin.rb`.
- [X] T002 Define settings and localized descriptions in `plugins/discourse-community-links/config/settings.yml` and `plugins/discourse-community-links/config/locales/server.en.yml` for disabled-by-default enablement, category group moderation prerequisite, default capacity 10, backfill default 30 with zero allowed, and upload limit 25 MB capped at 100 MB.

## Phase 2 – Foundational prerequisites

- [X] T003 Add partnership tables, database constraints and backing models in `plugins/discourse-community-links/db/migrate/` and `plugins/discourse-community-links/app/models/discourse_community_links/{link,invitation,credential,destination_approval}.rb`. Implement the canonical definitions in `data-model.md` for Link.UUID, Link.local handle, Link.peer site identity, Link.canonical base URL, Link.display name, Link.title, Link.logo, Link.status, Link.last success by direction, Link.removal time, Invitation.Link, Invitation.hashed code, Invitation.intended canonical partner URL, Invitation.expiration, Invitation.consumed time, Credential.Link, Credential.peer key ID, Credential.peer public verification key, Credential.local signing key, Credential.activation and retirement timestamps, Destination approval.Link, Destination approval.purpose, Destination approval.advertised origin, Destination approval.locally approved endpoint/address scope, Destination approval.scheme policy, and Destination approval.change and approval timestamps.
- [X] T004 Implement signed peer envelopes, bounded parsing, nonce replay protection and response/error mapping in `plugins/discourse-community-links/lib/discourse_community_links/peer_authentication.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/peer_controller.rb`, separating peer and browser authentication per `contracts/federation.md`.
- [X] T005 [P] Implement the link-scoped outbound policy for handshake, metadata, delivery, control and media in `plugins/discourse-community-links/lib/discourse_community_links/peer_http.rb` using `lib/final_destination.rb` and `lib/final_destination/http.rb`. Enforce URL and connection checks per hop, explicit approval for private routes and internal HTTP, and TLS verification for HTTPS. Apply `data-model.md` Destination approval.advertised origin, Destination approval.locally approved endpoint/address scope and Destination approval.scheme policy at request time.
- [X] T006 [P] Persist restricted, sanitized lifecycle audit records in `plugins/discourse-community-links/db/migrate/` and `plugins/discourse-community-links/app/models/discourse_community_links/activity.rb` using `data-model.md` Activity and audit.Link, Activity and audit.date, Activity and audit.direction, Activity and audit.event outcome, Activity and audit.latest sanitized error, Activity and audit.latency samples or distribution, Activity and audit.actor and audit transition. Sequence migration timestamp allocation with T003.

## Phase 3 – US1 Link two communities (P1, first demo)

**Goal** Establish bilateral links from the admin UI.

**Independent test** Enable two sites, invite and confirm against the preview, and verify both links become active with no bridge. Reject expired, reused and wrong-site codes.

- [X] T007 [P] [US1] Add handshake preview and confirmation request specs for partner binding, expiry, one-time consumption, idempotent confirmation replay, and peer authentication in `plugins/discourse-community-links/spec/requests/peer_handshake_spec.rb`.
- [X] T008 [P] [US1] Add enablement, admin permissions, capacity, and invite/accept UX coverage in `plugins/discourse-community-links/spec/requests/admin_links_spec.rb` and `plugins/discourse-community-links/test/acceptance/admin-links-test.js`.
- [X] T009 [US1] Implement invite, preview and confirmation services in `plugins/discourse-community-links/app/services/discourse_community_links/{invite_link,confirm_link}.rb` and `plugins/discourse-community-links/lib/discourse_community_links/handshake.rb`. Serialize capacity changes, authorize the intended peer, return the secret once, reconcile committed retries, and audit transitions.
- [X] T010 [US1] Wire admin settings, list and handshake actions, serializers and versioned peer routes in `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/{admin_links,handshakes}_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb`. Keep session CSRF, enforce the prerequisite and expose list fields without secrets.
- [X] T011 [US1] Ship localized FormKit settings, list and invitation flows with preview in `plugins/discourse-community-links/admin/assets/javascripts/admin/routes/community-links.gjs`, `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/community-links.gjs` and `plugins/discourse-community-links/config/locales/client.en.yml`.

## Phase 4 – US2 Choose which categories to share (P1)

**Goal** Approve audience and direction for a category pair and share eligible recent content and descendants.

**Independent test** Seed an active link and two managers, approve a one-way bridge, verify backfill and first-use descendant creation, and verify reverse member content stays local.

- [X] T012 [P] [US2] Cover category discovery and consent control contracts, authorization and stale approval revisions in `plugins/discourse-community-links/spec/requests/peer_bridges_spec.rb`.
- [X] T013 [P] [US2] Cover both one-way orientations, two-way approval, audience restrictions, default and zero backfill, and new descendants in `plugins/discourse-community-links/spec/system/bridge_sharing_spec.rb`.
- [X] T014 [US2] Add bridge, category mapping and durable delivery tables and models in `plugins/discourse-community-links/db/migrate/` and `plugins/discourse-community-links/app/models/discourse_community_links/{bridge,category_mapping,delivery}.rb`. Apply `data-model.md` Bridge.UUID, Bridge.link, Bridge.local category and remote category ID, Bridge.consent revision, Bridge.direction relative to proposer, Bridge.bilateral approvals, Bridge.audience constraints, Bridge.state and cutoff, Category mapping.Bridge, Category mapping.remote category path IDs, Category mapping.local category ID, Category mapping.parent mapping, Delivery.Event UUID, Delivery.link/bridge/topic, Delivery.actor, Delivery.dependencies, Delivery.canonical sequence, Delivery.type, Delivery.payload, Delivery.source age, Delivery.attempts, Delivery.next attempt and Delivery.outcome.
- [X] T015 [US2] Implement topic/post mapping tables, tombstones and stable references in `plugins/discourse-community-links/db/migrate/` and `plugins/discourse-community-links/app/models/discourse_community_links/{shared_topic,shared_post}.rb` per `data-model.md` Shared topic and post maps.Bridge, Shared topic and post maps.origin site and UUID, Shared topic and post maps.local record IDs, Shared topic and post maps.canonical sequence, Shared topic and post maps.post parent UUID and stable display position.
- [X] T016 [US2] Implement Guardian-scoped category offers and signed consent in `plugins/discourse-community-links/app/services/discourse_community_links/{offer_categories,approve_bridge}.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/{bridges,peer_control}_controller.rb` and `plugins/discourse-community-links/config/routes.rb`. Audit proposal and acceptance and authorize both audiences and direction at the same revision.
- [X] T017 [US2] Implement the transactional inbox/outbox, versioned receipt endpoints and Sidekiq dispatch in `plugins/discourse-community-links/app/services/discourse_community_links/accept_delivery.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/peer_events_controller.rb`, `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/dispatch_delivery.rb` and `plugins/discourse-community-links/config/routes.rb`. Fence queued work at dispatch and application using link, bridge and topic lock order and enforce contract response codes and retry schedules.
- [X] T018 [US2] Implement bridge assignment, descendant eligibility and audience-safe category creation in `plugins/discourse-community-links/app/services/discourse_community_links/{assign_topic,map_category}.rb`. Preserve assignment through overlap and select the most specific eligible bridge for a new topic.
- [X] T019 [US2] Capture and project eligible topic/post creation into native local records via `plugins/discourse-community-links/lib/discourse_community_links/content_events.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/project_content.rb`. Use durable origin identities for both live and backfill work, prevent export loops, and apply direction checks on both paths. Use native local cooking and viewing permissions.
- [X] T020 [US2] Schedule backfill from a durable activation boundary in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/backfill_bridge.rb` with stable last-activity ordering, eligible open and closed topics and posts, and the sender’s configured limit. Merge overlapping live activity through the same mappings.
- [X] T021 [US2] Add localized manager proposal, audience review and approval forms in `plugins/discourse-community-links/assets/javascripts/discourse/components/category-sharing.gjs` and `plugins/discourse-community-links/config/locales/client.en.yml`.

## Phase 5 – US3 Participate from either home community (P1)

**Goal** Deliver convergent conversations with native local rendering, author attribution and media access.

**Independent test** Seed a two-way bridge, publish simultaneous nested replies and edits with verified and unmatched authors, move the topic out and back, then open a successfully imported attachment while the source is offline.

- [X] T022 [P] [US3] Cover event submission and receipt lookup for causal order, retries, durable deduplication and wrong-scope deliveries in `plugins/discourse-community-links/spec/requests/peer_events_spec.rb`.
- [X] T023 [P] [US3] Cover identity proof, shadow login refusal, redirects, byte ceilings, fallback references and secure upload access in `plugins/discourse-community-links/spec/services/{remote_author,import_media}_spec.rb`.
- [X] T024 [P] [US3] Cover concurrent replies, stable URLs, replies after moves, hide transitions, edits, native notifications and attachment availability in `plugins/discourse-community-links/spec/system/shared_conversation_spec.rb`.
- [X] T025 [US3] Implement the origin sequencer and projection reconciliation in `plugins/discourse-community-links/app/services/discourse_community_links/{sequence_topic,reconcile_topic}.rb`. Preserve causal dependencies, parent mapping, stable native post numbers and canonical display order. Retry missing parents up to ten times at 30-second intervals and surface terminal failures.
- [X] T026 [US3] Extend `plugins/discourse-community-links/lib/discourse_community_links/content_events.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/project_content.rb` to cover title/text edits, tags, category moves and state-only hide transitions, maintain audience checks and local discovery, and narrowly bypass duplicate posting restrictions on authorized import. Add generic hooks only where needed in `lib/post_creator.rb` and `lib/post_revisor.rb`, with targeted regression coverage in `spec/lib/`.
- [X] T027 [US3] Persist remote authors and implement shadow accounts and verified matching in `plugins/discourse-community-links/db/migrate/` and `plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb`. Use independent home-session confirmation and reviewed private equality with challenge binding, revalidation, and ambiguous-match fallback per research. Apply `data-model.md` Remote author and moderator grant.Link, Remote author and moderator grant.remote account ID, Remote author and moderator grant.local shadow ID, and Remote author and moderator grant.optional matched account and verification state. Apply dot-form collision-safe usernames and local matched-account behavior.
- [X] T028 [US3] Add localized sending-community badge and home-community profile attribution using `plugins/discourse-community-links/assets/javascripts/discourse/components/{community-link-badge,community-link-profile}.gjs` and `plugins/discourse-community-links/config/locales/client.en.yml`.
- [X] T029 [US3] Implement authenticated metadata discovery and daily staging of changed destinations in `plugins/discourse-community-links/app/controllers/discourse_community_links/peer_metadata_controller.rb`, `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/refresh_metadata.rb`, `plugins/discourse-community-links/config/routes.rb` and admin destination approval in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-link-destinations.gjs`. Apply `data-model.md` Destination approval.change and approval timestamps. Require local approval before expanding access.
- [X] T030 [US3] Store media mappings in `plugins/discourse-community-links/db/migrate/` and implement bounded streaming imports with local secure upload behavior in `plugins/discourse-community-links/app/services/discourse_community_links/import_media.rb`. Use per-hop policy, keep failure references and record activity, and support reuse on authorized edits. Apply `data-model.md` Mirrored upload.Link, Mirrored upload.remote media identity, Mirrored upload.local upload ID, Mirrored upload.source reference, Mirrored upload.import result and Mirrored upload.post references.

## Phase 6 – US4 Moderate a shared conversation (P1)

**Goal** Apply authorized moderation and flag lifecycle changes across both copies.

**Independent test** On a one-way bridge, resolve a shared flag from the destination and close, delete and recover shared content. Verify convergence and reject actions on unrelated content or by revoked actors.

- [X] T031 [P] [US4] Add authority-control and moderation-intent contract coverage in `plugins/discourse-community-links/spec/requests/peer_moderation_spec.rb`.
- [X] T032 [P] [US4] Cover native moderation, competing resolutions, one-way scope and grant revocation in `plugins/discourse-community-links/spec/system/shared_moderation_spec.rb`.
- [X] T033 [US4] Persist grants and flag mappings in `plugins/discourse-community-links/db/migrate/` and authorize native routes and incoming intents through `plugins/discourse-community-links/app/services/discourse_community_links/authorize_moderator.rb`. Verify current home-site role and eligible shared item, reconcile staff-visible ownerless category-slug `-partner-mods` groups, and revoke stale access. Apply `data-model.md` Remote author and moderator grant.bridge, Remote author and moderator grant.authority revision, Remote author and moderator grant.group, Remote author and moderator grant.expiration, Shared flag.Stable flag UUID, Shared flag.shared post UUID, Shared flag.local reviewable/score mapping, Shared flag.minimal reason, Shared flag.actor and Shared flag.canonical resolution and sequence.
- [X] T034 [US4] Capture and project close/reopen, pin/unpin, list/unlist, archive/unarchive, delete/recover and flag events in `plugins/discourse-community-links/lib/discourse_community_links/moderation_events.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/project_moderation.rb`. Reuse native reviewables, honor the first sequenced authorized flag resolution, and constrain bidirectional moderation to shared items and minimal data. Add a generic hook in `app/models/reviewable.rb` only if required with coverage in `spec/models/reviewable_spec.rb`.

## Phase 7 – US5 Pause or end sharing (P1)

**Goal** Stop replication on demand while retaining local copies and authorized resume behavior.

**Independent test** Pause, resume and verify the seven-day window, then remove the link with queued work and the peer offline. Verify immediate local cutoff, peer cutoff on receipt and dated notices on both sites.

- [X] T035 [P] [US5] Cover pause/resume, bridge/link removal, replayable signed notices and terminal peer responses in `plugins/discourse-community-links/spec/requests/peer_lifecycle_spec.rb`.
- [X] T036 [P] [US5] Cover in-flight deliveries, paused backlog expiry, grant revocation and offline removal in `plugins/discourse-community-links/spec/jobs/delivery_lifecycle_spec.rb` and `plugins/discourse-community-links/spec/system/sharing_ended_spec.rb`.
- [X] T037 [US5] Implement atomic lifecycle transitions in `plugins/discourse-community-links/app/services/discourse_community_links/change_sharing_state.rb` and integrate `plugins/discourse-community-links/app/controllers/discourse_community_links/{admin_links,bridges,peer_control}_controller.rb`. Fence dispatch and apply, retain eligible source timestamps on resume, revoke grants, audit transitions, and retain authenticated control retries independently of content using `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/dispatch_removal.rb`. Preserve the original cutoff and minimum tombstone verification material.
- [X] T038 [US5] Wire localized management actions and dated notices in `plugins/discourse-community-links/assets/javascripts/discourse/components/{category-sharing,sharing-ended}.gjs`, `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-link-actions.gjs` and `plugins/discourse-community-links/config/locales/client.en.yml`.

## Phase 8 – US6 Diagnose delivery and maintain the link (P2)

**Goal** Show delivery health and rotate peer credentials without interrupting authorized traffic.

**Independent test** Seed an active link, reconcile successful and failed deliveries with activity totals, and verify old-key acceptance before the overlap expires and rejection after.

- [X] T039 [P] [US6] Add rotation control contract coverage, including key overlap, replay and removal, in `plugins/discourse-community-links/spec/requests/peer_rotation_spec.rb`.
- [X] T040 [P] [US6] Test per-direction daily totals, retry deduplication, latest sanitized error, latency median and audit attribution in `plugins/discourse-community-links/spec/services/link_activity_spec.rb`.
- [X] T041 [US6] Implement signed rotation and expiry in `plugins/discourse-community-links/app/services/discourse_community_links/rotate_credential.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/{admin_links,peer_control}_controller.rb`. Audit rotation and enforce the 24-hour prior-key overlap independently of active-link authorization.
- [X] T042 [US6] Aggregate committed outcomes, last success by direction and sanitized failures in `plugins/discourse-community-links/app/services/discourse_community_links/link_activity.rb`. Expose admin-only activity via `plugins/discourse-community-links/app/controllers/discourse_community_links/admin_activity_controller.rb` and `plugins/discourse-community-links/config/routes.rb`. Ship accessible localized activity and rotation UI in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/{community-link-activity,community-link-actions}.gjs` and `plugins/discourse-community-links/config/locales/client.en.yml`.
- [X] T043 [US6] Report active sites, bridges per link, mirrored posts per week, matched versus shadow authorship, partner reply share, and time to first reply against local non-bridged topics in `plugins/discourse-community-links/app/services/discourse_community_links/report_metrics.rb`.

## Phase 9 – Cross-cutting validation

- [X] T044 Run targeted lint with `bin/lint --fix` for changed implementation files and run `bin/rspec` against `plugins/discourse-community-links/spec/` and `bin/qunit` against `plugins/discourse-community-links/test/`. Run affected core regressions for any generic hooks.
- [ ] T045 Execute the two-site scenarios and 20 changes/sec/site mixed workload in `specs/001-community-links/quickstart.md`. Verify final convergence, duplicate-free replay, offline media access and at least 95% of eligible changes visible within ten seconds.
- [ ] T046 Run the independent beta manager exercise and compare completion with SC-004. Record release measurements and compare active links, Northwind partner reply share and support-ticket reduction at GA + 90 days against the baselines and targets in `specs/001-community-links/spec.md` and the procedure in `specs/001-community-links/quickstart.md`.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → US6 → Cross-cutting validation.

US2 consumes active links from US1. US3 builds on US2 delivery and mappings. US4 requires US3 sequencing and actor identity. US5 applies the terminal and pause transitions to US2 delivery and US4 grants. US6 measures the resulting pipeline and rotates active link credentials. Each story’s independent test can seed its prerequisites. Write the requested regression and contract coverage before the associated implementation and check that it fails for the intended reason. The spec’s explicit acceptance scenarios and convergence criteria, together with the plan’s test strategy, determine the automated coverage above.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | T007 handshake requests and T008 admin/browser coverage |
| US2 | T012 discovery and consent contracts and T013 bridge behavior |
| US3 | T022 event contracts, T023 identity and media services, and T024 conversation behavior |
| US4 | T031 peer moderation requests and T032 native moderation behavior |
| US5 | T035 lifecycle contracts and T036 job and system behavior |
| US6 | T039 key rotation contracts and T040 activity aggregation |

T005 and T006 can run alongside T004 after T003. Serialize work on shared routes, locale files and migration allocation. Tasks inside a story otherwise follow their listed order.

## Implementation strategy

Complete US1 first and demo bilateral consent with zero category sharing. For the first usable sharing release, complete all five P1 stories so sites can share, participate, moderate and stop sharing. Add US6 for operational visibility and key maintenance, then run the full validation. Beta usability and GA adoption measurements depend on their respective release windows.

## Implementation validation

- PostgreSQL migrations ran in the Discourse Docker development image. The plugin and affected core RSpec suites passed, including focused coverage for private account comparison, scoped moderator revocation, causally ordered replies, and destination upload permissions. The admin invitation QUnit test and the plugin TypeScript project passed.
- The targeted `bin/lint --fix` run classified the new plugin as external because the bundled-plugin list reads `HEAD`. The repository's Ruby and frontend linters were also run directly on the working-tree files.
- Two running sites established a bilateral link over explicitly approved internal HTTP routes, activated a one-way bridge, mirrored a topic, and approved a two-way bridge. The mixed workload planned 200 source changes per site over ten seconds. It took about 23 seconds per site. Follow-up work added ordered delivery wakeups and queue reservations, with focused specs for both. The follow-up ingress probe timed out while waiting for its setup deliveries. The 95% latency target and final convergence remain unverified, so T045 remains open.
- T046 remains open. The beta exercise requires participants, and the GA measurements require a release, the Northwind support and participation baselines, and 90 days of production data.
