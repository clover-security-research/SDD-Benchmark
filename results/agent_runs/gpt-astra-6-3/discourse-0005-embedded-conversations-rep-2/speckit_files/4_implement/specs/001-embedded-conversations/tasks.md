# Tasks: Embedded Conversations

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/embedding.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] identifies independent work within a batch. Follow the interface contract for payloads, errors and defaults. Model citations use PascalCase for unnamed records and snake_case for prose fields. Use site-local storage and UTC timestamps. Apply the relevant AGENTS.md skills before implementation, including migrations and tests.

## Phase 1: Setup

- [X] T001 Prepare the isolated development and test sites from specs/001-embedded-conversations/quickstart.md and establish the legacy baseline with spec/requests/embed_controller_spec.rb, spec/models/topic_embed_spec.rb and spec/system/admin_embeddable_hosts_spec.rb.
- [X] T002 [P] Define the four admin-only Embedding controls with contract defaults and bounds in config/site_settings.yml and config/locales/server.en.yml.
- [X] T003 [P] Configure filtering for signing material, identity claims, grants, tickets, private fields and feed bodies in config/initializers/filter_parameter_logging.rb and exclude them from application instrumentation.

## Phase 2: Foundational prerequisites

Complete before any story. Keep unassigned hosts on their existing rendering path.

- [X] T004 Add rolling-deploy-compatible ownership columns, references and indexes in db/migrate/20261223000100_add_embedding_ownership.rb per data-model.md EmbeddableHost.team_group_id, EmbeddableHost.commenting_enabled, EmbeddableHost.intranet_enabled, EmbeddableHost.publisher_login_url, EmbeddableHost.feed_url, EmbeddableHost.identity_trusted, EmbeddableHost.authorization_epoch, EmbeddableHost.feed_version, TopicEmbed.embeddable_host_id, TopicEmbed.topic_id and TopicEmbed.embed_url.
- [X] T005 [P] Validate ordinary teams, URLs and preserved host options in app/models/embeddable_host.rb per data-model.md EmbeddableHost.host, EmbeddableHost.allowed_paths, EmbeddableHost.category, EmbeddableHost.user, EmbeddableHost.tags and EmbeddableHost.styling.
- [X] T006 [P] Implement live feature, admin, group membership and readable ownership checks in lib/guardian/embedded_conversation_guardian.rb using data-model.md GroupUser.group_id and GroupUser.user_id.
- [X] T007 Serialize visitor and future feed imports around canonical lookup and commit in app/models/topic_embed.rb. Resolve aliases, persist ownership and batch-assign only unambiguous legacy links in app/jobs/regular/backfill_embedding_ownership.rb.
- [X] T008 Centralize host/path, canonical or alias, supplied topic and target matching plus fresh Guardian checks in app/services/embedded_conversations/resolve_article.rb. Deny conflicts and preserve restricted reads through app/controllers/embed_controller.rb including status and disabled paths.
- [X] T009 Provide sanitized audit helpers in lib/staff_action_logger.rb per data-model.md History.actor, History.host_id, History.action, History.timestamp and History.changed_field_names. Preserve historical IDs after removal.

## Phase 3: User Story 1 - Join the discussion under an article (P1)

**Goal** Enable publisher identity, inline participation and explicit forum continuation.

**Independent test** Seed a trusted managed public host and key directly. With third-party cookies blocked, verify existing and new identities, repeat visits, visitor login choices, ordered Markdown publication and same-account navigation to the exact topic.

### Tests

- [X] T010 [P] [US1] Cover session and continuation contracts, invalid claims without mutations, rotation boundaries, fixed expiry, confirmation, mismatched targets and single consumption in spec/requests/embedded_conversations/sessions_spec.rb.
- [X] T011 [P] [US1] Cover concurrent subject and email matching, profile continuity, changed email, rollback and avatar failures in spec/services/embedded_conversations/link_reader_spec.rb.
- [X] T012 [P] [US1] Exercise discussion and comment response codes, ordering, review publication, normal posting limits and own-comment windows in spec/requests/embedded_conversations/comments_spec.rb.
- [X] T013 [P] [US1] Exercise the blocked-cookie journey, origin and nonce checks, visitor callback precedence, fallback URL, refusal drafts and explicit tab opening in spec/system/embedded_conversations_spec.rb.

### Implementation

- [X] T014 [US1] Create identity and provenance tables with indexes in db/migrate/20261223000200_create_embedding_identities.rb and models in app/models/host_key.rb, app/models/reader_link.rb and app/models/embedded_reply.rb per data-model.md HostKey.host_id, HostKey.current_secret, HostKey.previous_secret, HostKey.current_version, HostKey.previous_version, HostKey.rotated_at, ReaderLink.host_id, ReaderLink.subject, ReaderLink.user_id, ReaderLink.confirmation_state, ReaderLink.trust_epoch, ReaderLink.avatar_url_fingerprint, EmbeddedReply.post_id, EmbeddedReply.host_id and EmbeddedReply.topic_id.
- [X] T015 [P] [US1] Implement locked key generation, encrypted rotation with external encryption configuration and contract HS256 verification before lookup in app/models/host_key.rb and app/services/embedded_conversations/verify_reader.rb.
- [X] T016 [P] [US1] Serialize link-first resolution and atomic confirmed account creation with conflict retries in app/services/embedded_conversations/link_reader.rb. Require explicit authenticated proof for untrusted existing matches in app/controllers/embedded_conversations/confirmations_controller.rb per data-model.md PendingConfirmation.user_id, PendingConfirmation.host_id, PendingConfirmation.subject and PendingConfirmation.expires_at.
- [X] T017 [P] [US1] Validate each public HTTPS hop with FinalDestination and bounded timeouts in app/services/embedded_conversations/fetch_resource.rb. Queue changed avatars after commit and apply only successful still-current results in app/jobs/regular/import_reader_avatar.rb.
- [X] T018 [US1] Implement Redis issue, lookup, disable invalidation and epoch checks in app/services/embedded_conversations/reader_grant.rb per data-model.md ReaderGrant.token_digest, ReaderGrant.host_id, ReaderGrant.user_id, ReaderGrant.link_id, ReaderGrant.epoch, ReaderGrant.article_key and ReaderGrant.expires_at.
- [X] T019 [US1] Register reader and proof routes in config/routes.rb. Implement cookie-independent same-origin JSON/header enforcement, private no-store responses, bearer resolution and localized contract errors in app/controllers/embedded_conversations/base_controller.rb and session exchange with visitor fallback in app/controllers/embedded_conversations/sessions_controller.rb. Preserve CSRF on first-party actions.
- [X] T020 [US1] Return import pending, ordered visible cooked posts and live capabilities in app/controllers/embedded_conversations/discussions_controller.rb. Deny restricted content by default and use the same resolver on every refresh.
- [X] T021 [US1] Implement create, edit and delete in app/controllers/embedded_conversations/comments_controller.rb and app/services/embedded_conversations/publish_reply.rb with live commenting, trust, sanctions, open state and normal posting checks. Persist provenance transactionally including approval via app/models/reviewable_queued_post.rb and restrict mutations to eligible authors.
- [X] T022 [US1] Issue and atomically consume tickets in app/services/embedded_conversations/continue_reader.rb per data-model.md ContinuationTicket.topic_id, ContinuationTicket.nonce and ContinuationTicket.expires_at bound to the original grant. Implement the interstitial, origin-checked handoff, switch confirmation, required fresh proof and CSRF-protected login with final access checks in app/controllers/embedded_conversations/continuations_controller.rb and app/views/embedded_conversations/continuations/show.html.erb.
- [X] T023 [US1] Add neutral bootstrap and matched frame ancestors in app/controllers/embed_controller.rb and app/views/embed/comments.html.erb. Implement source, origin and nonce-bound messaging and sign-in choices in public/javascripts/embed.js and frontend/discourse/scripts/js/embed-application.js preserving legacy options and keeping credentials in memory.
- [X] T024 [US1] Wire accessible localized identity, Markdown composer, pending and refreshed lists, edit/delete, draft-preserving errors, capability refresh and user-initiated continuation in frontend/discourse/scripts/js/embed-application.js, app/views/embed/comments.html.erb and config/locales/server.en.yml.
- [X] T025 [US1] Document options, trust and server-only signing in docs/developer-guides/embedded-conversations.md with Node, PHP and Python examples verified against identical claims and the session endpoint.

## Phase 4: User Story 2 - Keep subscriber discussions private (P1)

**Goal** Protect every projection while allowing narrowly scoped replies.

**Independent test** Alternate subscribers and visitors on a 40-reply article. Confirm only count and teaser when excluded, immediate membership changes and successful subscriber replies with ordinary forum posting still denied.

### Tests

- [X] T026 [P] [US2] Cover polls, refreshed lists, direct topic paths, membership changes and mid-draft revocation, closure and disable in spec/requests/embedded_conversations/privacy_spec.rb.
- [X] T027 [P] [US2] Verify cold bursts, cross-reader isolation, hidden posts and visibility invalidation within the render window in spec/services/embedded_conversations/public_fragment_spec.rb.

### Implementation

- [X] T028 [P] [US2] Add a server-bound reply context waiving only the final category posting-group check in lib/guardian/post_guardian.rb. Carry the scoped Guardian through lib/new_post_manager.rb, lib/post_creator.rb and app/services/embedded_conversations/publish_reply.rb including review paths.
- [X] T029 [P] [US2] Project only count and translated teaser for excluded readers across initial, pending and post-action reads in app/services/embedded_conversations/project_discussion.rb, app/controllers/embedded_conversations/discussions_controller.rb and app/controllers/embedded_conversations/comments_controller.rb. Clear stale frame content in frontend/discourse/scripts/js/embed-application.js.
- [X] T030 [US2] Gate Redis lookup on current anonymous visibility in app/services/embedded_conversations/public_fragment.rb and app/services/embedded_conversations/project_discussion.rb. Coalesce locale-neutral renders by site, owner, article and visibility generation with a rolling minute timestamp independent of invalidation. Bypass shared caching for restricted and personalized responses.
- [X] T031 [US2] Invalidate unsafe bodies on access changes, hiding and deletion in config/initializers/embedded_conversations.rb and use fresh scoped data until the render budget resets in app/services/embedded_conversations/public_fragment.rb.

## Phase 5: User Story 3 - Run a publishing desk (P1)

**Goal** Delegate configuration and moderation by host.

**Independent test** Use two desks sharing a category. Configure one host, rotate its key, change future destination and resolve its flag. Verify isolation, immediate removal, retained staff rights and sanitized histories.

### Tests

- [X] T032 [P] [US3] Cover admin assignment, safe GET/PATCH, stale saves, eligible destinations, one-time keys, reassignment, deletion and audit in spec/requests/embedded_conversations/hosts_spec.rb.
- [X] T033 [P] [US3] Cover reader flags, review scope, every action, moved topics, forum replies, mismatched IDs, sanctions denial and staff parity in spec/requests/embedded_conversations/reviews_spec.rb.
- [X] T034 [P] [US3] Exercise menu visibility, key dismissal, form errors and scoped queue controls under Embedded Conversations in frontend/discourse/tests/acceptance/embedded-conversations-test.js.

### Implementation

- [X] T035 [US3] Implement locked assignment, removal and group/host deletion cleanup in app/services/embedded_conversations/change_team.rb, app/models/group.rb and app/models/embeddable_host.rb. Revoke epochs, keys and trust, suspend stale work, detach retained topics, purge dependent records and audit changes.
- [X] T036 [US3] Restrict host lifecycle, team and trust controls to admins in app/controllers/admin/embeddable_hosts_controller.rb and frontend/discourse/admin/components/admin-embedding-host-form.gjs. Expose the four settings in Admin > Embedding and localize in config/locales/client.en.yml.
- [X] T037 [US3] Register management routes in config/routes.rb and implement scoped collection, detail, allowlisted update and no-store one-time key responses in app/controllers/embedded_conversations/hosts_controller.rb and app/serializers/embedded_host_serializer.rb. Recheck live assignment and group-only creation grants including everyone under lock in app/services/embedded_conversations/update_host.rb. Version feed changes and audit mutations.
- [X] T038 [P] [US3] Route ordinary reader flags through app/controllers/embedded_conversations/flags_controller.rb and add localized flag choices and receipt feedback in frontend/discourse/scripts/js/embed-application.js.
- [X] T039 [P] [US3] Add readable owned case queries and public projections in app/controllers/embedded_conversations/reviews_controller.rb and app/serializers/embedded_review_serializer.rb. Scope agree/dismiss availability and execution to verified targets in app/models/reviewable_flagged_post.rb.
- [X] T040 [US3] Implement the action allowlist and final target checks in app/services/embedded_conversations/moderate.rb and app/controllers/embedded_conversations/actions_controller.rb. Use ordinary post moderation and TopicStatusUpdater for hide/delete and close/pin/unlist, write both histories and attribute notices to the moderators in config/locales/server.en.yml.
- [X] T041 [US3] Register first-party navigation and assigned-host discovery in frontend/discourse/app/routes/embedding.js and frontend/discourse/app/templates/embedding.gjs with a user-menu entry in frontend/discourse/app/components/user-menu/profile-tab-content.gjs. Build localized FormKit settings, category selection and transient key display in frontend/discourse/app/components/embedding-host.gjs.
- [X] T042 [US3] Integrate the public-context queue, permitted action controls, accessible errors and refresh after decisions in frontend/discourse/app/components/embedding-reviews.gjs and frontend/discourse/app/components/embedding-host.gjs with config/locales/client.en.yml.

## Phase 6: User Story 4 - Prepare discussions before the first visit (P2)

**Goal** Import public and approved internal articles before visits and expose safe status.

**Independent test** Publish and revise an unvisited internal article. Check one topic within 15 minutes, imported images, retained replies and safe diagnostics on failure.

### Tests

- [X] T043 [P] [US4] Cover all formats, decoded size boundary, malformed XML, redirects, internal images and redacted status in spec/services/embedded_conversations/feed_spec.rb.
- [X] T044 [P] [US4] Exercise 101 entries, retries, stale versions, visitor races, revisions, disabled jobs and default deadline in spec/jobs/regular/poll_embedded_feed_spec.rb.

### Implementation

- [X] T045 [US4] Add indexed feed state and cleanup in db/migrate/20261223000300_create_embedding_feed_state.rb, app/models/feed_check.rb and app/models/feed_entry.rb per data-model.md FeedCheck.host_id, FeedCheck.feed_version, FeedCheck.due_at, FeedCheck.checked_at, FeedCheck.http_status, FeedCheck.entry_count, FeedCheck.safe_excerpt, FeedCheck.outcome, FeedEntry.host_id, FeedEntry.normalized_article_key, FeedEntry.source_revision, FeedEntry.last_successful_revision, FeedEntry.pending_since and FeedEntry.retry_at.
- [X] T046 [P] [US4] Extend app/services/embedded_conversations/fetch_resource.rb and app/models/topic_embed.rb with the fixed operator gateway from research.md for approved origins only. Enforce per-hop limits, TLS, credential isolation and host/path checks through canonicalization, revisions and deferred images in app/jobs/regular/pull_hotlinked_images.rb. Fail closed without approval.
- [X] T047 [P] [US4] Strictly parse one bounded RSS, Atom or lastmod urlset page in app/services/embedded_conversations/parse_feed.rb per contracts/embedding.md. Reject unsafe XML and overflow before staging deduplicated eligible entries.
- [X] T048 [US4] Schedule minute dispatch with deadline headroom in app/jobs/scheduled/dispatch_embedded_feeds.rb. Lock per host, check assignment, switch and version before work and commit, reset changed sources and track oldest due age and latency in app/jobs/regular/poll_embedded_feed.rb.
- [X] T049 [US4] Process oldest pending entries via shared canonical imports in app/services/embedded_conversations/import_feed.rb. Cap new topics at 100, compare undated digests, preserve overflow and failures with bounded retries and advance success only after commit.
- [X] T050 [US4] Persist every attempt including transport failures in app/jobs/regular/poll_embedded_feed.rb. Redact before exposing bounded status through app/serializers/embedded_host_serializer.rb and render escaped localized text in frontend/discourse/app/components/embedding-host.gjs and config/locales/client.en.yml.

## Phase 7: User Story 5 - Measure participation (P2)

**Goal** Provide scoped activity figures and public-only downloads.

**Independent test** Compare overlapping hosts and dates. Expect article counts 2 and 1, three comments, one commenter, 50% for one of two readers continuing and no percentage for zero readers. Check one public CSV row per eligible account.

### Tests

- [X] T051 [P] [US5] Cover report and CSV contracts, readable scope, private fields, inclusive DST boundaries, formula escaping and download history in spec/requests/embedded_conversations/reports_spec.rb.
- [X] T052 [P] [US5] Verify event deduplication, cohort intersection, rolling boundaries, forum replies and hidden/deleted exclusions in spec/services/embedded_conversations/participation_spec.rb.

### Implementation

- [X] T053 [US5] Add indexed event storage and host cleanup in db/migrate/20261223000400_create_embedding_reader_events.rb and app/models/reader_event.rb per data-model.md ReaderEvent.host_id, ReaderEvent.kind, ReaderEvent.occurred_at, ReaderEvent.user_id, ReaderEvent.topic_id and ReaderEvent.request_id.
- [X] T054 [US5] Record retry-safe successful signed-in views and completed transitions in app/controllers/embedded_conversations/discussions_controller.rb and app/services/embedded_conversations/continue_reader.rb. Apply data-model.md retention in app/jobs/scheduled/purge_embedding_events.rb.
- [X] T055 [US5] Aggregate readable owned replies and distinct event cohorts separately in app/services/embedded_conversations/participation.rb per data-model.md Post.post_number and Post.created_at. Implement rolling article and host totals and nullable intersection percentage.
- [X] T056 [P] [US5] Register both report routes in config/routes.rb and implement authorized report and download actions with sanitized download history in app/controllers/embedded_conversations/reports_controller.rb.
- [X] T057 [P] [US5] Validate inclusive forum dates, convert to half-open UTC bounds and stream grouped public-only rows in bounded batches in app/services/embedded_conversations/commenters_csv.rb using exact contract headers, ISO times, quoting and formula protection.
- [X] T058 [US5] Add localized accessible totals, article table, empty percentage and FormKit date export in frontend/discourse/app/components/embedding-report.gjs, frontend/discourse/app/components/embedding-host.gjs and config/locales/client.en.yml.

## Phase 8: Polish and cross-cutting concerns

- [X] T059 [P] Implement the idempotent GA notice linking existing-host admins to assignment in app/jobs/regular/notify_embedding_admins.rb and config/locales/server.en.yml. Verify repeat delivery suppression in spec/system/admin_embeddable_hosts_spec.rb.
- [X] T060 [P] Check changed serializer models against frontend/discourse/app/data/ and update corresponding Fields and type tests alongside each applicable change. Verify translations, keyboard focus, live errors and legacy styling in spec/system/embedded_conversations_spec.rb.
- [X] T061 Run the regression and feature commands in specs/001-embedded-conversations/quickstart.md plus all added specs. Inspect report query plans, run the ten-minute SC-03 load scenario and verify immediate rollback with active grants and jobs.
- [X] T062 Record four-partner walkthrough evidence, gateway prerequisites, beta and GA gates, rollback and SC-01/SC-02 follow-up measurement windows in docs/developer-guides/embedded-conversations.md per specs/001-embedded-conversations/quickstart.md. Keep future results pending until measured. Run bin/lint --fix on changed implementation files.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → {US4, US5} → polish. US2 uses US1's reader pipeline. US3 uses the same projections and posting scope. US4 and US5 need the desk but are independent of each other. Serialize edits to shared host UI and locale files. Within phases write contract coverage first, implement dependencies in order and pass the independent test before integration.

## Parallel examples

| Story | Independent work |
| --- | --- |
| US1 | T010–T013 together, then T015–T017 after storage |
| US2 | T026 and T027 together, then T028 and T029 |
| US3 | T032–T034 together, then T038 and T039 after T037 |
| US4 | T043 and T044 together, then T046 and T047 after T045 |
| US5 | T051 and T052 together, then T056 and T057 after T055 |

## Implementation strategy

Start with US1 as an isolated public-host demonstration using seeded configuration. Keep rollout off until all three P1 journeys pass together. Deliver feeds and reporting incrementally on separate branches after the desk checkpoint. Merge shared files before final validation. Target the four-partner beta on 15 February 2027 and 3.7 GA on 29 March 2027 subject to the plan's acceptance gates.

## Implementation validation

T061 and T062 track running checks and recording evidence. The local SC-03 run missed throughput and browser latency targets. Keep rollout disabled pending the staging rerun, gateway verification and four independent partner walkthroughs. See the [release record](../../docs/developer-guides/embedded-conversations.md) for measured results and follow-up windows.
