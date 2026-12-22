---
description: "Implementation tasks for Embedded Conversations"
---

# Tasks for Embedded Conversations

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/embedding.md), and [validation quickstart](quickstart.md).

Paths are repository-relative. Proposed migration filenames use the timestamps below for ordering. Adjust them at implementation time if needed to follow the checkout's migration sequence. [P] marks work that can run alongside the explicitly paired tasks once their prerequisites are complete.

**Planning decisions** Use the existing Discourse infrastructure. Use the specification's independent scenarios as acceptance checks and run existing regression suites during validation. The specification calls for scenario validation and does not explicitly request new automated test files. Put privacy controls needed for safe public rendering in US1, then deliver authenticated restricted discussions in US2.

## Phase 1 — Setup

- [ ] T001 Register the default-off feature flag and administrator limits for reply trust level, assertion lifetime and poll interval per FR-001, FR-002, FR-005 and FR-011 in `config/site_settings.yml`, localize the settings in `config/locales/server.en.yml`, and expose them in `frontend/discourse/admin/controllers/admin-embedding/settings.js`.

## Phase 2 — Foundations

- [ ] T002 Add indexed host configuration and nullable durable article ownership in `db/migrate/20261209050100_add_embedded_conversation_host_configuration.rb`, `app/models/embeddable_host.rb` and `app/models/topic_embed.rb`. Follow `data-model.md` for `EmbeddableHost.host/path`, `EmbeddableHost.category`, `EmbeddableHost.tags`, `EmbeddableHost.ordinary forum group FK`, `EmbeddableHost.commenting boolean`, `EmbeddableHost.sign-in URL or callback mode`, `EmbeddableHost.feed URL`, `EmbeddableHost.config revision`, `EmbeddableHost.next due time`, `Article discussion.originating host FK`, `Article discussion.existing URL and aliases` and `Article discussion.native topic`.
- [ ] T003 [P] Implement shared live policy for enabled hosts, ordinary-group assignment, persisted article ownership, staff authority and Guardian read access in `lib/guardian/embedded_conversation_guardian.rb` and include it in `lib/guardian.rb` after T002. Preserve independently granted moderation permissions.
- [ ] T004 [P] Persist the matched host on new imports in `lib/topic_retriever.rb` and `app/models/topic_embed.rb`, and backfill only uniquely verifiable legacy owners in `db/post_migrate/20261209050200_backfill_topic_embed_originating_hosts.rb` after T002. Preserve topic placement, aliases and ownership across configuration changes. Keep unresolved mappings read-only and ensure host deletion cannot silently transfer ownership.
- [ ] T005 [P] Add indexed signing keys, reader links and daily activity storage in `db/migrate/20261209050300_create_embedded_conversation_identity_and_activity.rb`, `app/models/embed_signing_key.rb`, `app/models/embed_reader_link.rb` and `app/models/embed_participation.rb` after T002. Apply `data-model.md` to `Host signing key.Host FK`, `Host signing key.public key ID`, `Host signing key.encrypted symmetric secret`, `Host signing key.activation`, `Host signing key.acceptance deadline`, `Reader link.Host FK`, `Reader link.stable publisher subject`, `Reader link.user FK`, `Reader link.creation provenance`, `Reader link.last applied avatar URL or digest` and `Participation.host/user/date and event kind`.

## Phase 3 — US1 Comment under an article (P1, MVP)

**Goal** Let a publisher-authenticated reader reply, edit or delete their embedded reply, and open the same forum topic under their verified identity.

**Independent test** On a public article with third-party cookies blocked, exercise publisher sign-in, first-party proof for an existing account, Markdown posting and same-topic handoff. Verify edit and delete in the forum, held-post confirmation, and explicit confirmation before switching a conflicting forum account. Check legacy embeds with the feature off.

- [ ] T006 [P] [US1] Implement host-serialized generation, one-time key disclosure, previous-key grace across successive rotations and expired key retirement in `app/services/embedded_conversations/signing_keys.rb`, following the lifecycle of `Host signing key.encrypted symmetric secret` and `Host signing key.acceptance deadline` in `data-model.md`.
- [ ] T007 [P] [US1] Implement Redis-backed opaque session, replay and single-use action state in `app/services/embedded_conversations/credential_state.rb` per `data-model.md` fields `Embed credential state.Host/user/link`, `Embed credential state.scope`, `Embed credential state.expiry`, `Embed credential state.opaque token digest`, `Embed credential state.article/topic`, `Embed credential state.intended action` and `Embed credential state.host/assertion ID`. Bind consumption to the verified context and expire credentials automatically.
- [ ] T008 [P] [US1] Resolve existing stable links before email and handle transactional signup, concurrent linking, first-party ownership confirmation and protected avatar updates for embed-created accounts in `app/services/embedded_conversations/resolve_reader.rb` and `app/controllers/embed_ownership_controller.rb`. Apply `Reader link.stable publisher subject`, `Reader link.creation provenance` and `Reader link.last applied avatar URL or digest` from `data-model.md`.
- [ ] T009 [P] [US1] Add indexed immutable reply provenance for posts and pending review submissions in `db/migrate/20261209050400_add_embedded_reply_provenance.rb`, `app/models/post.rb` and `app/models/reviewable_queued_post.rb`. Implement the article and original-host binding and pending-to-approved transfer per `data-model.md` fields `Embedded reply.Native Post` and `Embedded reply.immutable embed provenance`.
- [ ] T010 [P] [US1] Implement the public-only comments shell and safe internal cooked-fragment cache in `app/controllers/embed_controller.rb`, `lib/middleware/anonymous_cache.rb`, `app/services/embedded_conversations/public_comments.rb` and `app/views/embed/comments.html.erb`. Check live anonymous visibility before cache access, bypass shared middleware and HTTP caching for enabled routes, coordinate fresh renders per article, invalidate on relevant post/visibility changes and preserve disabled behavior.
- [ ] T011 [P] [US1] Implement exact-origin and source-window checked ready, assertion and sign-in messages, publisher URL/callback support and an in-memory bearer in `public/javascripts/embed.js` and `frontend/discourse/scripts/js/embed-application.js` against `specs/001-embedded-conversations/contracts/embedding.md`. Preserve current article, topic ID, sizing, styling and full-app options.
- [ ] T012 [US1] Implement the v1 assertion exchange after T006–T008 in `app/services/embedded_conversations/exchange_assertion.rb` and `app/controllers/embed_reader_controller.rb`. Validate the contract's algorithm, claims, audience, host/article relationship, key deadlines and lifetime. Return private no-store responses, require a fresh assertion after ownership confirmation and record deduplicated sign-in activity. Filter reader credentials in `config/initializers/filter_parameter_logging.rb`.
- [ ] T013 [US1] Implement the scoped reply pipeline after T009 in `app/services/embedded_conversations/write_comment.rb`, `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb` and `lib/post_destroyer.rb`. Carry server-created context through queued approval, permit only the scoped reply-group exception, enforce trust level and native posting/review rules, and require ownership and provenance for edits and deletes.
- [ ] T014 [US1] Wire public-article reader data and reply/create/update/delete operations after T012–T013 in `app/controllers/embed_reader_controller.rb` and `config/routes.rb`. Apply live authorization to lookup and payload rendering, order comments by post order and return the contract's created, author-only held, updated and no-content responses.
- [ ] T015 [US1] Add topic-bound grant issuance and top-level first-party confirmation after T012 in `app/services/embedded_conversations/continue_discussion.rb`, `app/controllers/embed_continuations_controller.rb`, `app/views/embed_continuations/confirm.html.erb` and `config/routes.rb`. Consume grants once after fresh account and topic checks, preserve native CSRF/session handling, redirect to the canonical topic and record completed handoff activity.
- [ ] T016 [US1] Connect sign-in, composer, inline result, edit/delete and handoff controls after T010–T015 in `app/views/embed/comments.html.erb`, `frontend/discourse/scripts/js/embed-application.js`, `app/assets/stylesheets/embed.scss` and `config/locales/server.en.yml`. Check the US1 browser scenario in `specs/001-embedded-conversations/quickstart.md`.

## Phase 4 — US2 Keep members-only discussions private (P1)

**Goal** Show restricted content only to currently eligible readers.

**Independent test** Warm public rendering, restrict the topic, and compare visitor, eligible and ineligible views. Revoke membership and repeat the load and a write request. Ineligible views show only the visible reply count and teaser and receive no protected comment bodies.

- [ ] T017 [P] [US2] Add restricted teaser and published visible-reply counts in `app/services/embedded_conversations/public_comments.rb` and `app/views/embed/comments.html.erb`, with translated copy in `config/locales/server.en.yml`. Verify that cached public fragments are inaccessible after visibility changes.
- [ ] T018 [P] [US2] Extend private reads and writes to eligible members in `app/controllers/embed_reader_controller.rb` and `app/services/embedded_conversations/write_comment.rb`. Recheck current Guardian read access before selecting bodies and returning mutation results. Cover approved, held and rejected responses, category moves and membership changes using `specs/001-embedded-conversations/quickstart.md`.
- [ ] T019 [US2] Update the iframe after T017–T018 in `frontend/discourse/scripts/js/embed-application.js` to replace public teaser content with the authorized conversation and clear private content and controls when access is lost.

## Phase 5 — US3 Run a host without admin intervention (P2)

**Goal** Let staff assign hosts and let editors manage assigned hosts and publisher credentials.

**Independent test** Assign an ordinary group, open Embedding as an editor, configure sign-in, rotate a key and change the destination. Import a new article and verify that prior topics stay in place. Remove membership and verify access is denied on the next request.

- [ ] T020 [P] [US3] Extend staff host management in `app/controllers/admin/embeddable_hosts_controller.rb`, `frontend/discourse/admin/components/admin-embedding-host-form.gjs` and `frontend/discourse/admin/components/embeddable-host.gjs` to set or clear one ordinary group, create/delete hosts and explicitly resolve unresolved ownership with staff authorization.
- [ ] T021 [P] [US3] Implement assigned-host list, settings and signing-key mutations in `app/controllers/embedding_hosts_controller.rb` and `app/services/embedded_conversations/manage_host.rb`. Recheck membership and current topic creation permission for options and submitted destinations. Keep origin, assignment and network approvals administrator-owned. Return key material only on successful generation or rotation.
- [ ] T022 [P] [US3] Add reusable audit logging for assignment, settings and key mutations in `app/services/staff_action_logger.rb` and `app/models/user_history.rb`. Apply `data-model.md` fields `Audit.actor`, `Audit.host`, `Audit.relevant topic`, `Audit.action` and `Audit.changed field names`. Keep history through host deletion and exclude credentials and private report data.
- [ ] T023 [US3] After T020–T022 wire routes and audit calls in `config/routes.rb`, `app/controllers/admin/embeddable_hosts_controller.rb` and `app/controllers/embedding_hosts_controller.rb`. Add authenticated Embedding navigation and UI Kit/FormKit host forms in `frontend/discourse/app/mapping-router.js`, `frontend/discourse/app/components/header/user-menu-wrapper.gjs`, `frontend/discourse/app/routes/embedding.js`, `frontend/discourse/app/templates/embedding.gjs` and `config/locales/client.en.yml`. Verify the US3 scenario including revocation and key grace.

## Phase 6 — US4 Moderate and report on a host (P2)

**Goal** Give editors native moderation actions and participation data for readable articles belonging to their assigned host.

**Independent test** Put two hosts and a normal topic in one category. Resolve a flag and perform applicable actions for the assigned host, verify denials for the other topics, and inspect the dashboard, public-only export and staff history after changing category or membership.

- [ ] T024 [P] [US4] Scope native review list, counts, direct lookups and flag resolution to readable owned articles in `app/models/reviewable.rb`, `app/controllers/reviewables_controller.rb` and `app/serializers/reviewable_serializer.rb`. Project team-safe queue data and retain native review history.
- [ ] T025 [P] [US4] Authorize and audit only applicable hide/delete, close/open, pin/unpin and unlist/relist operations through native actions in `lib/guardian/embedded_conversation_guardian.rb`, `app/controllers/topics_controller.rb` and `app/controllers/posts_controller.rb`. Recheck host/read access at execution, retain native staff authority and use “the moderators” in reader notices via `config/locales/server.en.yml`.
- [ ] T026 [P] [US4] Aggregate readable host articles and published regular comments, distinct signed-in readers and completed handoffs in `app/services/embedded_conversations/participation_report.rb`. Follow `data-model.md` fields `Participation.host/user/date and event kind` and `Participation.published regular comments`. Apply the contract's default period, UTC bounds, distinct account counts, percentage and empty denominator behavior.
- [ ] T027 [US4] After T026 expose dashboard and streamed CSV with explicit public projection, formula escaping and download audit in `app/controllers/embedding_reports_controller.rb` and `config/routes.rb`. Verify schema and host scoping against `specs/001-embedded-conversations/contracts/embedding.md`.
- [ ] T028 [US4] After T024–T027 integrate native review access, report period controls, dashboard and export in `frontend/discourse/app/templates/embedding.gjs`, `frontend/discourse/app/components/embedding/participation-report.gjs` and `config/locales/client.en.yml`. Run the US4 checks in `specs/001-embedded-conversations/quickstart.md`.

## Phase 7 — US5 Open discussions when articles are published (P2)

**Goal** Import eligible feed articles ahead of visits and expose recent polling results, including for administrator-approved intranet sources.

**Independent test** Check each supported feed format with new, changed, unmatched and repeated entries. Confirm one discussion, first-post updates and subsequent batches. Inspect status after a malformed feed and exercise the approved intranet path for feeds, articles and images.

- [ ] T029 [P] [US5] Persist indexed feed scheduling, status and per-entry progress in `db/migrate/20261209050500_create_embed_feed_states.rb` and `app/models/embed_feed_state.rb`. Apply `data-model.md` fields `Feed state.Host FK`, `Feed state.due/attempt/completion times`, `Feed state.status`, `Feed state.HTTP status`, `Feed state.parsed entry count`, `Feed state.safe diagnostic`, `Feed state.progress`, `Feed state.config revision`, `Feed state.per-entry canonical URL` and `Feed state.successful version state`.
- [ ] T030 [P] [US5] Add staff-owned private destination approval and scoped fetch integration in `db/migrate/20261209050600_create_embed_private_destination_policies.rb`, `app/models/embed_private_destination_policy.rb`, `app/controllers/admin/embed_private_destination_policies_controller.rb` and `lib/embedded_conversations/destination_policy.rb`. Apply `data-model.md` fields `EmbeddableHost.approved private policy FK`, `Private destination policy.approved origin` and `Private destination policy.address scope`. Use FinalDestination URL and connection checks for each fetch and redirect hop including images, preserve TLS verification and re-evaluate approval after revocation.
- [ ] T031 [P] [US5] Implement bounded RSS 2.0, Atom 1.0 and sitemap parsing, version/change detection including sitemap modification dates, and safe diagnostic projection in `app/services/embedded_conversations/parse_feed.rb` and `app/services/embedded_conversations/feed_diagnostic.rb`. Enforce FR-011's input limit, disable external entity expansion and apply `Feed state.safe diagnostic` in `data-model.md`.
- [ ] T032 [US5] After T030 converge first-visit and feed import on one canonical URL path in `lib/topic_retriever.rb`, `app/models/topic_embed.rb` and `app/models/topic_embed_alias.rb`. Recheck host/path, coordinate lookups and writes under shared locking and uniqueness, preserve ownership and update changed first posts with existing import conventions. Pass approved fetch scope to article and image retrieval.
- [ ] T033 [US5] After T029–T032 implement due dispatch, per-host single-flight polling, fair progress under the entry cap and stale config-revision rejection in `app/jobs/scheduled/dispatch_embed_feed_polls.rb`, `app/jobs/regular/poll_embed_feed.rb` and `app/services/embedded_conversations/poll_feed.rb`. Bound streaming reads under FR-011, persist safe latest results and record a version as applied only after successful import.
- [ ] T034 [US5] After T033 wire audited feed settings, allowed policy selection and current diagnostics for authorized editors, plus approval/revocation controls for admins, in `app/services/embedded_conversations/manage_host.rb`, `app/controllers/embedding_hosts_controller.rb`, `config/routes.rb`, `frontend/discourse/app/templates/embedding.gjs`, `frontend/discourse/admin/templates/admin-embedding/crawlers.gjs` and `config/locales/client.en.yml`. Verify default scheduling, stale-job recovery and the feed matrix in `specs/001-embedded-conversations/quickstart.md`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T035 [P] Publish the publisher guide with Node, PHP and Python assertion and handshake examples, sign-in setup and key rotation in `docs/developer-guides/embedded-conversations.md`, using `specs/001-embedded-conversations/contracts/embedding.md`.
- [ ] T036 [P] Prepare the four-partner beta for 15 February 2027 with weekly calls, GA for 29 March 2027 with a notice for existing hosts, and separate WordPress coordination in `specs/001-embedded-conversations/quickstart.md`. Specify how to record SC-001, SC-002, SC-004 and SC-005, plus rollback by disabling the setting while retaining durable data.
- [ ] T037 Run the existing embed, admin and review regressions and the end-to-end matrix documented in `specs/001-embedded-conversations/quickstart.md`. Record SC-003 staging measurements for public and authenticated p95, identity/visibility and fresh public renders per article. Run `bin/lint --fix` on changed implementation files and rerun affected checks.

## Dependencies and execution order

- Setup → Foundations → US1. US2 builds on US1's reader routes and shell. US3 builds on Foundations and US1's key lifecycle. US2 and US3 can proceed concurrently, coordinating their validation.
- US4 depends on US3's team access and audit logging, US1's participation events and US2's private visibility behavior. US5 depends on US3's settings surface and foundational attribution. Start US5's server work while US4 proceeds and sequence edits to the shared host template and routes.
- Validate each story at its checkpoint. Finish cross-cutting validation after all stories are integrated. Document rollout milestones during implementation and collect real partner, support and load results in the environments and periods specified by the quickstart.

## Parallel execution examples

| Story | Parallel work |
| --- | --- |
| US1 | T006–T011 can proceed together once Foundations are ready. |
| US2 | T017 public teaser and T018 private authorization can proceed together before T019. |
| US3 | T020 staff controls, T021 team service and T022 audit logging can proceed together before T023. |
| US4 | T024 review projection, T025 action checks and T026 report aggregation can proceed together. |
| US5 | T029 feed state, T030 destination approval and T031 parsing can proceed together before fetch/import integration. |

## Implementation strategy

Complete Setup, Foundations and US1 for a public-article MVP with safe restricted rendering and staff-configured hosts. Verify the cookie-blocked reader journey before enabling it. Add US2 for restricted audiences and US3 for editor self-service, then deliver US4 and US5 and validate all five stories against the rollout matrix.
