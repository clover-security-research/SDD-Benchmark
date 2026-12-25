---
description: "Implementation tasks for Embedded Conversations in Discourse core"
---

# Tasks: Embedded Conversations

Use [plan.md](plan.md) for architecture, [spec.md](spec.md) for acceptance, and [research.md](research.md) for integration decisions. Code paths are repository-relative. Record names in field citations follow the first column of [data-model.md](data-model.md). Its fields are described in prose. Migration filenames below are proposed and should receive available timestamps at implementation.

## Phase 1 — Setup

- [ ] T001 Prepare PostgreSQL, Redis, Sidekiq and the two HTTPS publisher origins per `specs/001-embedded-conversations/quickstart.md`. Run its existing RSpec and QUnit baselines before changing the legacy embed.

## Phase 2 — Foundation

- [ ] T002 Define the four FR-018 settings, bounds, defaults and Embedding area in `config/site_settings.yml` with descriptions in `config/locales/server.en.yml`. Preserve the disabled legacy path during rolling deployment.
- [ ] T003 Add additive schema and associations in `db/migrate/20261223000100_add_embedding_ownership.rb`, `app/models/embeddable_host.rb` and `app/models/topic_embed.rb` per data-model.md (EmbeddableHost.team group FK, EmbeddableHost.commenting boolean, EmbeddableHost.sign-in URL, EmbeddableHost.feed URL, EmbeddableHost.intranet toggle, EmbeddableHost.destination category, TopicEmbed.host FK). Preserve accounts, topics and replies on deletion, clear grants and disable commenting when assignment clears.
- [ ] T004 Bind new article imports transactionally in `app/models/topic_embed.rb`. Reconcile unique legacy host matches in batches in `db/post_migrate/20261223000200_backfill_topic_embed_hosts.rb`. Resolve aliases to the same row and leave ambiguous articles read-only until explicit admin reconciliation.
- [ ] T005 Implement shared article lookup and separate reader, manager and team-category eligibility predicates in `lib/guardian/embed_guardian.rb` and `app/models/embeddable_host.rb`. Resolve live membership, enablement and persisted ownership on each operation. Add operator-only provisioning in `lib/tasks/embed_conversations.rake` per data-model.md (Operator trust configuration.host ID, Operator trust configuration.existing-account assertion approval, Operator trust configuration.intranet origins/ports/address ranges).
- [ ] T006 Implement locked key generation, encrypted persistence and rotation in `app/services/embed/rotate_signing_key.rb` and `db/migrate/20261223000300_create_embed_signing_keys.rb` per data-model.md (Signing key state.active signing material, Signing key state.previous signing material, Signing key state.key identifiers, Signing key state.rotation time, Signing key state.previous acceptance deadline). Apply the reader contract overlap and replace the previous slot on repeat rotation.
- [ ] T007 Add allowlisted host audit events to `app/services/staff_action_logger.rb` and replace raw change logging in `app/controllers/admin/embeddable_hosts_controller.rb` per data-model.md (Audit.actor, Audit.action, Audit.host identifier, Audit.target identifiers, Audit.time, Audit.changed field names, Audit.export period). Preserve attribution after deletion and exclude sensitive values.

## Phase 3 — US1 · Comment where you read (P1, MVP)

**Independent test.** With third-party cookies blocked, sign in from a public article, publish Markdown and see the ordered reply with forum identity. Open the same topic in a new tab as the same account. Revisit a newly provisioned reader and verify one account.

- [ ] T008 [P] [US1] Cover session, view, write and continuation responses and error codes from `specs/001-embedded-conversations/contracts/reader.md` in `spec/requests/embed_conversations_spec.rb`. Include first-use races, proof, rotation boundaries, replay, disabled hosts, stale bindings, ordinary post restrictions and approval.
- [ ] T009 [P] [US1] Cover message origin/source, multiple frames and visitor sign-in fallback in `frontend/discourse/tests/unit/lib/embed-conversation-bridge-test.js`. Exercise cookie-blocked publish, edit/delete and new-tab handoff in `spec/system/embed_conversation_spec.rb`.
- [ ] T010 [US1] Verify the reader contract claims with the locked JWT library and independently matched host keys in `app/services/embed/exchange_assertion.rb`. Implement transactional resolution, forum-controlled proof for unapproved existing-email matches, safe username provisioning and uniqueness retries in `app/services/embed/link_reader.rb` and `db/migrate/20261223000400_create_embed_reader_links.rb` per data-model.md (Reader link.host ID, Reader link.external subject, Reader link.forum user ID, Reader link.last supplied avatar fingerprint). Refresh changed avatars after commit through validated retrieval with a stale-job check.
- [ ] T011 [US1] Implement expiring opaque credentials in `app/services/embed/reader_session.rb` per data-model.md (Embed session and handoff.bearer digests, Embed session and handoff.site, Embed session and handoff.host, Embed session and handoff.article, Embed session and handoff.reader, Embed session and handoff.expiry, Embed session and handoff.target topic). Wire exchange and both continuation POSTs in `config/routes.rb` and `app/controllers/embed_conversations_controller.rb`. Enforce origin, content type, bearer isolation and no-store. Atomically consume a 60-second-or-shorter code and apply normal forum login requirements before redirecting.
- [ ] T012 [US1] Implement ordered, paginated authorized views and public author projection in `app/services/embed/conversation_view.rb` and the reader controller per data-model.md (Conversation posts.post number, Conversation posts.author, Conversation posts.topic, Conversation posts.hidden/deleted state). Factor the visible regular reply scope for counts and reporting. Recheck read access before returning content and keep unauthorized restricted requests closed pending US2.
- [ ] T013 [US1] Thread server-derived article reply eligibility through `lib/new_post_manager.rb`, `lib/post_creator.rb` and reviewed publication. In `app/controllers/embed_conversations_controller.rb` implement create/edit/delete with live bindings, ownership and forum windows. Relax only category creation restrictions for eligible embedded replies. Preserve rate, trust, account, closed-topic, watched-word, spam and review controls.
- [ ] T014 [US1] Extend `public/javascripts/embed.js`, `frontend/discourse/scripts/js/embed-application.js`, `app/views/embed/comments.html.erb` and `app/assets/stylesheets/embed.scss` with frame-bound exact-origin exchange, in-memory bearer, cookie-free requests, visitor callback/URL, translated accessible composer and explicit new-tab form handoff. Refresh through the new post number, show pending status only to its author and preserve legacy styling, resizing and full-app mode.
- [ ] T015 [US1] Capture successful eligible identified views, embedded publications and completed handoffs in `app/models/embed_participation.rb` and `db/migrate/20261223000500_create_embed_participation.rb`. Wire success paths per data-model.md (Participation.host, Participation.user, Participation.UTC day, Participation.event time, Participation.qualifying embedded-post event), with idempotent recording and indexed facts supporting exact reporting intervals and beta retention.

## Phase 4 — US2 · Read a members-only conversation (P1)

**Independent test.** Alternate subscriber, visitor and signed-in nonmember on a warm article with 40 visible replies. Only the subscriber reads and comments. The others receive the count and teaser. Repeat after changing membership while the composer is open.

- [ ] T016 [P] [US2] Cover restricted response bodies, visible-count exclusions, membership gain/loss, low-trust reading and mutations after permission loss in `spec/requests/embed_conversation_visibility_spec.rb`.
- [ ] T017 [P] [US2] Cover neutral shell reuse, concurrent fills, locale/style variants, private headers and fragment invalidation on visibility or moderation changes in `spec/requests/embed_conversation_cache_spec.rb`.
- [ ] T018 [US2] Return only visible count and localized membership teaser for unauthorized restricted views in `app/services/embed/conversation_view.rb`. Render that response in `frontend/discourse/scripts/js/embed-application.js`. Verify T016 before enabling shared caches.
- [ ] T019 [US2] Coalesce neutral shell renders for one minute in `app/controllers/embed_controller.rb` using host/article/style/locale. Reuse anonymous public fragments only after fresh authorization in `app/services/embed/conversation_view.rb`, keyed by topic, revision, locale and page. Invalidate on visibility/content changes and keep all view and protected responses private, no-store.

## Phase 5 — US3 · Run a desk’s host (P2)

**Independent test.** Assign two hosts to one ordinary group. Discover both as a member, rotate a key, change destination and import another article. Verify old topics retain their categories and removing membership withdraws both grants.

- [ ] T020 [P] [US3] Cover admin-only lifecycle/assignment, team category eligibility, PATCH allowlist, immediate revocation, key reveal and scoped audit in `spec/requests/embed_hosts_spec.rb` against `specs/001-embedded-conversations/contracts/management.md`.
- [ ] T021 [P] [US3] Exercise discovery, editing, accessible errors and one-time key display in `frontend/discourse/tests/acceptance/embed-hosts-test.js`.
- [ ] T022 [US3] Extend `app/controllers/admin/embeddable_hosts_controller.rb` and `frontend/discourse/admin/components/admin-embedding-host-form.gjs` with ordinary-group assignment/clearing, explicit legacy ownership reconciliation and host-page links. Keep host matching, CRUD and site settings admin-only. Align changed serializer fields with `frontend/discourse/admin/models/embedding.ts` and its type tests.
- [ ] T023 [US3] Implement session/CSRF-protected list, detail, PATCH and key POST routes in `config/routes.rb` and `app/controllers/embed_hosts_controller.rb`. Recheck manager grants, team category permission and operator intranet policy on save. Return contract statuses and allowlisted private projections, invoke T006 with one-time reveal and log changes via T007.
- [ ] T024 [US3] Build /embed-hosts and /embed-hosts/:id with routes, translated FormKit settings, eligible categories, sign-in/feed URLs, intranet toggle, commenting, key and status controls in `frontend/discourse/app/templates/embed-hosts/index.gjs` and `frontend/discourse/app/templates/embed-hosts/show.gjs`. Add eligible-user discovery to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` and link from admin Embedding.

## Phase 6 — US4 · Moderate and report on a desk (P2)

**Independent test.** Put two hosts and an unrelated topic in one category. Verify one desk sees and acts on only its flagged replies, with moderator attribution in history. Export a period containing two qualifying comments by one reader and verify one public row with count two and the later time.

- [ ] T025 [P] [US4] Cover queue counts, filters, direct/bulk actions, staff powers, revocation, moderation notices and both histories in `spec/requests/embed_host_moderation_spec.rb`.
- [ ] T026 [P] [US4] Cover both reporting routes, restricted topics, UTC boundaries, repeated readers, empty periods, spreadsheet-safe output and audit in `spec/requests/embed_host_reports_spec.rb` against `specs/001-embedded-conversations/contracts/management.md`.
- [ ] T027 [P] [US4] Implement live, readable, host-owned reply hide/delete and article close/category-pin/unlist checks in `lib/guardian/post_guardian.rb` and `lib/guardian/topic_guardian.rb`. Integrate normal mutation paths, standalone moderation history and reader-visible “the moderators” attribution.
- [ ] T028 [P] [US4] Implement scoped, paginated article and host aggregates and streamed public CSV in `app/services/embed/participation_report.rb`. Use visible replies, half-open UTC periods, distinct viewer intersections, undefined zero-denominator percentage and exactly the contract columns, ordering and escaping.
- [ ] T029 [US4] Apply T027 consistently to counts, listing, lookup, action menus and execution in `app/models/reviewable.rb` and `app/models/reviewable_flagged_post.rb`. Limit desk projections and actions to eligible flagged replies, recheck every target, preserve independent grants and record actual actor/host/target in staff and review history.
- [ ] T030 [US4] Expose the report and CSV through `app/controllers/embed_hosts_controller.rb` and `config/routes.rb`, recording successful downloads. Add rolling 30-day metrics, paginated article rows and period selection/download to `frontend/discourse/app/templates/embed-hosts/show.gjs` with translated labels.

## Phase 7 — US5 · Open discussions as articles appear (P2)

**Independent test.** Publish an approved intranet entry with an image and leave it unvisited. Verify import by the next check. Change it after a reply, then fail a check. Confirm one revised opener, retained reply and safe host diagnostics.

- [ ] T031 [P] [US5] Cover RSS/Atom/sitemap, 101 entries followed by 304, changed/unchanged entries, stale configuration, retries and concurrent first view in `spec/jobs/poll_embed_host_feed_spec.rb` against `specs/001-embedded-conversations/contracts/feed.md`.
- [ ] T032 [P] [US5] Exercise scoped public/intranet transport on feed, article, canonical, redirect and image hops, revoked policy, oversized input and restricted-media behavior in `spec/lib/embed_destination_policy_spec.rb`.
- [ ] T033 [P] [US5] Implement per-host pinned connection and URL policy in `lib/final_destination.rb` and `lib/embed_destination_policy.rb`. Validate each actual destination and address, keep TLS verification, enforce article rules and reconstruct policy on async fetches.
- [ ] T034 [P] [US5] Implement durable summaries/backlog in `db/migrate/20261223000600_create_embed_feed_state.rb` and `app/models/embed_feed_entry.rb` per data-model.md (Feed state.host, Feed state.checked time, Feed state.HTTP status, Feed state.entry count, Feed state.outcome, Feed state.sanitized excerpt, Feed state.feed validator, Feed state.configuration revision, Feed state.canonical article URL, Feed state.discovered version/fingerprint, Feed state.last successfully applied version, Feed state.pending/retry state).
- [ ] T035 [US5] Dispatch immediately due and interval-based hosts in batches in `app/jobs/scheduled/dispatch_embed_feeds.rb`. Serialize host checks in `app/jobs/regular/poll_embed_host_feed.rb`, recheck site/team/feed gates independently of commenting and discard superseded results. Reset validators on configuration changes.
- [ ] T036 [US5] Stream at most 5,000,000 decoded bytes and parse the three version signals in `app/services/embed/discover_feed_entries.rb` with bounded strict XML and no external resources. Persist validators and discoveries atomically, drain backlog on 304, cap new imports at 100 in first-seen order and budget changes/retries separately.
- [ ] T037 [US5] Coordinate polls, retries and first views in `lib/topic_retriever.rb` and `app/models/topic_embed.rb` with a shared canonical article lock, uniqueness and live ownership/category checks. Import authorized images locally, protect or omit restricted media, retain text on image failure and prevent fallback hotlinks. Commit applied versions after successful import, reuse the opener on change and preserve replies and category.
- [ ] T038 [US5] Persist success/failure diagnostics independently of import checkpoints in `app/jobs/regular/poll_embed_host_feed.rb`. Expose the latest time, nullable status/count, localized reason and escaped structural excerpt per feed contract on `frontend/discourse/app/templates/embed-hosts/show.gjs`. Verify no credentials, network details or raw content reach managers.

## Phase 8 — Polish and release gates

- [ ] T039 [P] Publish server-side Node and Python examples and shared positive/negative fixtures accompanying `docs/developer-guides/embedded-conversations.md`. Document private publisher responses, operator provisioning and WP Discourse companion acceptance for the PHP example and “Sign readers in to comments” option. Verify all three against the reader contract before release.
- [ ] T040 [P] Add the GA-targeted admin notice linking sites with hosts to team assignment in `frontend/discourse/admin/templates/admin-embedding/index.gjs` and `config/locales/client.en.yml`. Gate activation on release readiness.
- [ ] T041 Run changed-file lint, focused suites and the disable/legacy, partner browser, desk and feed trials in `specs/001-embedded-conversations/quickstart.md`. Record four-partner readiness and SC-003–006 evidence, including five staging windows at 667 views/s, p95 below 300 ms and at most one shared render/minute during alternating access checks.
- [ ] T042 Track release outcomes per `specs/001-embedded-conversations/plan.md`: review distinct signed-in viewer-to-commenter conversion by host weekly during the specified beta, compare with the 8% target, report the 3.1% historical baseline separately and evaluate the 50% ticket-reduction target across the specified pre-beta and post-GA quarters.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. Foundation → US3. US1 participation facts + US3 host controls → US4. US3 host configuration → US5. Complete all stories before final integrated validation. US3 can run alongside reader work using seeded hosts. Coordinate edits to shared routes and the host page when integrating US4 and US5.

| Story | Parallel example |
| --- | --- |
| US1 | T008 request coverage and T009 browser/bridge coverage |
| US2 | T016 permission cases and T017 cache cases |
| US3 | T020 server contract and T021 host-page acceptance |
| US4 | T025 and T026 first, then T027 moderation and T028 aggregates |
| US5 | T031 and T032 first, then T033 transport and T034 persistence |

## Implementation strategy

Start with US1 on an explicitly configured public fixture host for the MVP. Run each story’s independent test at its checkpoint. Complete US2 before enabling restricted articles or shared rendering. Add desk configuration, moderation/reporting and ingestion incrementally. Keep beta/GA and post-GA observations separate from code completion.
