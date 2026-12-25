# Tasks: Embedded Conversations

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [publisher](contracts/publisher.md) and [editor](contracts/editor.md) contracts.

Paths start at repository root. Migration filenames use proposed timestamps. Field citations use the entity descriptions in data-model.md with snake_case names for prose fields. [P] indicates independent work within the groups below. Run each independent check before advancing. Use the acceptance runs in quickstart.md for verification.

## Phase 1: Setup

- [ ] T001 Prepare the multisite development environment, two HTTPS origins, mail capture, blocked-cookie browser and worker processes from specs/001-embedded-conversations/quickstart.md.
- [ ] T002 Trace legacy comments, status caching and import entry points in app/controllers/embed_controller.rb, public/javascripts/embed.js and lib/topic_retriever.rb and capture baseline output for configured paths, aliases and styles.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Add admin-only Embedding settings, server bounds and localized descriptions in config/site_settings.yml and config/locales/server.en.yml per data-model.md (SiteSetting.enabled, SiteSetting.token_hours, SiteSetting.poll_minutes, SiteSetting.minimum_trust_level).
- [ ] T004 [P] Add ownership columns, indexes, group cleanup and preserved legacy fields in db/migrate/20261223000100_add_conversation_ownership.rb and app/models/embeddable_host.rb per data-model.md (EmbeddableHost.team_group_id, EmbeddableHost.commenting_enabled, EmbeddableHost.intranet, EmbeddableHost.sign_in_url, EmbeddableHost.feed_url, EmbeddableHost.next_check_at, EmbeddableHost.configuration_revision, EmbeddableHost.category_id, EmbeddableHost.user_id, EmbeddableHost.allowed_paths, EmbeddableHost.tags, EmbeddableHost.class_name, TopicEmbed.embeddable_host_id).
- [ ] T005 [P] Create a shared staff log writer in app/services/embedded_conversations/audit.rb per data-model.md (StaffActionLog.actor, StaffActionLog.host_id, StaffActionLog.timestamp, StaffActionLog.action, StaffActionLog.changed_field_names, StaffActionLog.old_team_id, StaffActionLog.new_team_id).
- [ ] T006 Implement site-scoped gates, disable-time invalidation and host removal cleanup hooks in app/services/embedded_conversations/access.rb and app/models/embeddable_host.rb per data-model.md (SiteSetting.credential_generation). Preserve discussions and audit history.
- [ ] T007 Resolve unique host/path/port/query and canonical aliases, lock imports, recheck ownership and recover race winners in app/models/topic_embed.rb and lib/topic_retriever.rb per data-model.md (TopicEmbed.embed_url, TopicEmbed.aliases, TopicEmbed.topic_id, TopicEmbed.post_id).
- [ ] T008 Backfill active unique matches in batches in db/post_migrate/20261223000200_backfill_conversation_ownership.rb. Leave conflicts for explicit admin resolution and prevent detached or recreated hosts from inheriting authority.
- [ ] T009 Enforce admin lifecycle, assignment, settings audit and explicit conflict resolution in app/controllers/admin/embeddable_hosts_controller.rb and app/serializers/embeddable_host_serializer.rb. Exclude signing material.
- [ ] T010 Add localized team selection, conflict resolution and settings bounds in frontend/discourse/admin/components/admin-embedding-host-form.gjs, frontend/discourse/admin/templates/admin-embedding/settings.gjs and config/locales/client.en.yml.

**Checkpoint** — Confirm invalid values fail in both layers, disablement preserves legacy embeds and only unambiguous articles acquire owners.

## Phase 3: User Story 1 - Comment where you read (P1, MVP)

**Goal** — Complete public commenting and explicit forum continuation with publisher identity.

- [ ] T011 [P] [US1] Implement encrypted storage, locked issue/rotation and one-time key output in db/migrate/20261223000300_create_embed_signing_keys.rb and app/models/embed_signing_key.rb per data-model.md (SigningMaterial.current, SigningMaterial.previous, SigningMaterial.current_kid, SigningMaterial.previous_kid, SigningMaterial.previous_valid_until). Keep encryption keys external.
- [ ] T012 [P] [US1] Persist indexed reader mappings and revoke removed accounts in db/migrate/20261223000400_create_embed_reader_links.rb and app/models/embed_reader_link.rb per data-model.md (ReaderLink.host_id, ReaderLink.subject, ReaderLink.user_id, ReaderLink.avatar_source_fingerprint, ReaderLink.created_at, ReaderLink.updated_at).
- [ ] T013 [P] [US1] Persist reply and queued review references in db/migrate/20261223000500_create_embed_reply_origins.rb and app/models/embed_reply_origin.rb per data-model.md (EmbeddedReply.post_id, EmbeddedReply.host_id, EmbeddedReply.topic_embed_id, PendingReview.host_id, PendingReview.topic_embed_id).
- [ ] T014 [US1] Provide admin bootstrap for sign-in URL, commenting and audited key issuance via app/controllers/admin/embeddable_hosts_controller.rb and frontend/discourse/admin/components/admin-embedding-host-form.gjs. Validate HTTPS fallback and clear secrets on dismissal.
- [ ] T015 [US1] Verify fixed algorithm, key eligibility, claim types, audience, lifetime, verified email and exact article binding before lookup in app/services/embedded_conversations/verify_assertion.rb following contracts/publisher.md.
- [ ] T016 [US1] Resolve links first, serialize subject and normalized email races including secondary addresses, retry conflicts and atomically register confirmed users with safe username fallback in app/services/embedded_conversations/link_reader.rb. Preserve existing profiles and require independent proof for existing accounts.
- [ ] T017 [US1] Import changed managed avatars through public-only validated fetches in app/jobs/regular/import_embed_avatar.rb. Ignore stale jobs, overrides and failures without losing the current image.
- [ ] T018 [US1] Implement site-separated hashed Redis lookups, atomic consumption, expiry and revocation in app/services/embedded_conversations/credentials.rb per data-model.md (EmbedSession.handle, EmbedSession.host, EmbedSession.article, EmbedSession.link, EmbedSession.generation, EmbedSession.expiry, Confirmation.expiry, Continuation.expiry). Clean host keys, links and pending state on removal.
- [ ] T019 [US1] Register publisher routes in config/routes.rb and enforce same-origin JSON, bearer-only identity, filtered parameters, private no-store responses and contract errors in app/controllers/embed/conversations_controller.rb. Recheck live account, host, article and Guardian rights on every action. Deny nonpublic topics until US2.
- [ ] T020 [US1] Wire session exchange and neutral pending responses in app/controllers/embed/conversations_controller.rb and first-party CSRF-protected subject confirmation in app/controllers/embed/confirmations_controller.rb and app/views/embed/confirmations/show.html.erb.
- [ ] T021 [US1] Implement preparing state, ordered cursor pages, sanitized public projections and eligible controls in app/services/embedded_conversations/list_comments.rb and app/controllers/embed/conversations_controller.rb. Start uncached.
- [ ] T022 [US1] Integrate trust, commenting, topic status and ordinary posting checks with lib/new_post_manager.rb in app/services/embedded_conversations/publish_reply.rb. Preserve review provenance through approval and enforce author, origin, timing and ordinary edit/delete rights in app/services/embedded_conversations/change_reply.rb.
- [ ] T023 [US1] Wire create, pending, update and delete results per publisher contract in app/controllers/embed/conversations_controller.rb. Issue bound handoffs and implement first-party POST landing, explicit account conflict choice, CSRF-protected single redemption and fixed topic redirect in app/controllers/embed/continuations_controller.rb.
- [ ] T024 [US1] Implement ready, token and dialog callbacks with exact window, origin and frame nonce checks in public/javascripts/embed.js and public/javascripts/embed-conversations.js. Restrict frame ancestors in app/controllers/embed_controller.rb and preserve inactive legacy behavior.
- [ ] T025 [US1] Render localized flat comments, named Markdown composer, author actions, private review and rejection notices, dialog fallback and new-tab continuation in app/views/embed/comments.html.erb, public/javascripts/embed-conversations.js and config/locales/server.en.yml. Keep handles in memory, refresh through accepted posts and reset to visitor on expiry.
- [ ] T026 [US1] Publish runnable Node, PHP and Python signing examples with common claims, verified identities, backend key storage, rotation, renewal and dialog integration in docs/developer-guides/docs/embedded-conversations.md.

**Independent check** — With third-party cookies blocked, exercise linked Ana, racing new registrations, existing-email proof, avatar changes and visitor fallback. Check immediate Markdown, edit/delete, pending review, repeated rotation, invalid assertions and continuation with empty, matching and conflicting accounts.

## Phase 4: User Story 2 - Keep subscriber discussions private (P1)

**Goal** — Allow entitled participation without broadening ordinary forum access.

- [ ] T027 [P] [US2] Implement current category and membership resolution plus count-only localized teaser projection in app/services/embedded_conversations/list_comments.rb and config/locales/server.en.yml. Exclude identity, topic details and controls from denied responses.
- [ ] T028 [P] [US2] Scope the category reply exception to a verified readable article in lib/guardian/post_guardian.rb and lib/new_post_manager.rb. Propagate the scoped Guardian through queue decisions and both creation paths and reconstruct it at approval.
- [ ] T029 [US2] Replace the public-only gate with fresh entitlement checks for reads, refreshes, writes, approvals and handoff redemption in app/services/embedded_conversations/access.rb, app/controllers/embed/conversations_controller.rb and app/controllers/embed/continuations_controller.rb. Prevent shared status/cache reuse in app/controllers/embed_controller.rb.
- [ ] T030 [US2] Clear stale content, identity and controls on access loss or account changes and ignore superseded responses in public/javascripts/embed-conversations.js.

**Independent check** — Alternate visitor and subscriber on a restricted 40-reply article. Verify count only, immediate grant and revocation while composing, closed-topic denial and embedded-only reply permission.

## Phase 5: User Story 3 - Run a desk independently (P1)

**Goal** — Delegate configuration and moderation by current article ownership.

- [ ] T031 [P] [US3] Implement fresh team/admin scopes and readable active article joins in lib/guardian/embedded_conversations_guardian.rb and lib/guardian.rb. Preserve independent staff and group permissions.
- [ ] T032 [P] [US3] Build localized FormKit host controls and one-time key display in frontend/discourse/app/components/embedding-host-form.gjs and config/locales/client.en.yml using contracts/editor.md.
- [ ] T033 [US3] Implement audited editor allowlist, destination creation checks, future-only category changes, URL validation, revision updates and key reuse from T014 in app/services/embedded_conversations/update_host.rb.
- [ ] T034 [US3] Register authenticated host list, detail, save and key routes in config/routes.rb and app/controllers/embedding/hosts_controller.rb. Apply CSRF, pre-pagination scoping, restricted projections, no-store and editor contract statuses.
- [ ] T035 [US3] Connect conditional user-menu navigation, scoped list, eligible categories and host form in frontend/discourse/app/components/user-menu/profile-tab-content.gjs, frontend/discourse/app/routes/app-route-map.js and frontend/discourse/app/templates/embedding.gjs.
- [ ] T036 [US3] Scope queue rows, counts and direct lookups through flagged posts in app/models/reviewable.rb and app/controllers/reviewables_controller.rb. Omit private profiles, staff notes and account actions from delegated projections.
- [ ] T037 [US3] Reauthorize each locked target in app/services/embedded_conversations/moderate.rb and wire review, post and topic controllers in app/controllers/reviewables_controller.rb, app/controllers/posts_controller.rb and app/controllers/topics_controller.rb. Limit delegation to resolution, hide/delete, close, local pin and unlist. Write both histories even without flags per data-model.md (ReviewHistory.target, ReviewHistory.outcome).
- [ ] T038 [US3] Expose authorized existing review and moderation actions through app/serializers/reviewable_serializer.rb, app/serializers/post_serializer.rb and app/serializers/topic_view_serializer.rb and connect existing controls in frontend/discourse/app/components/topic-admin-menu.gjs.

**Independent check** — Use Culture, another desk and an unrelated topic in one category. Verify Tom’s setup, scoped controls, audit trails, future destination, shared groups, removal, reassignment and detachment while staff retain access.

## Phase 6: User Story 4 - Prepare discussions before the first visit (P2)

**Goal** — Discover and refresh articles safely on schedule.

- [ ] T039 [P] [US4] Persist latest diagnostics and indexed durable backlog in db/migrate/20261223000600_create_embed_discovery.rb and app/models/embed_feed_entry.rb per data-model.md (LatestCheck.host_id, LatestCheck.attempted_at, LatestCheck.http_status, LatestCheck.entry_count, LatestCheck.error_code, LatestCheck.excerpt, FeedEntry.host_id, FeedEntry.normalized_url, FeedEntry.source_revision, FeedEntry.last_successful_revision, FeedEntry.first_seen_at, FeedEntry.attempt_time, FeedEntry.state).
- [ ] T040 [P] [US4] Implement operator-scoped destination policy in lib/final_destination.rb and lib/final_destination/http.rb. Validate every URI, redirect and connected network, requiring host, port and network approval plus intranet opt-in for private fetches. Bound redirects and timeouts and retain TLS checks.
- [ ] T041 [P] [US4] Parse one RSS, Atom or dated sitemap page with strict non-network Nokogiri in app/services/embedded_conversations/parse_feed.rb. Enforce decoded size and XML rules before staging, resolve relative links, filter host paths and deduplicate per contracts/editor.md.
- [ ] T042 [US4] Propagate approved context through app/models/topic_embed.rb, lib/topic_retriever.rb and app/jobs/regular/pull_hotlinked_images.rb including delayed images. Revalidate canonical ownership and current policy before fetches and writes. Keep avatars outside this exception.
- [ ] T043 [US4] Implement oldest-first leasing, recovery, overflow retention, fair retries, replacement cleanup, bounded parallel imports and changed or undated opener refresh in app/services/embedded_conversations/process_feed.rb. Share T007 locking and cap new imports at 100 per check.
- [ ] T044 [US4] Schedule due hosts at site cadence in app/jobs/scheduled/check_embed_feeds.rb and execute with host exclusion in app/jobs/regular/check_embed_feed.rb. Guard revisions, disablement and deletion, replace stale results and record safe delay, duration, failures and backlog metrics.
- [ ] T045 [US4] Implement scoped check endpoint and never-checked state in config/routes.rb and app/controllers/embedding/hosts_controller.rb. Store only allowlisted structural excerpts per contracts/editor.md in app/services/embedded_conversations/sanitize_check.rb and render escaped localized diagnostics in frontend/discourse/app/components/embedding-host-form.gjs.

**Independent check** — Without visits, verify approved internal articles and images within 15 minutes, denied redirects, opener revisions preserving replies, malformed and oversized input, transient recovery and retained entry 101 after source removal.

## Phase 7: User Story 5 - Measure participation privately (P2)

**Goal** — Deliver readable-host metrics and public-only historical exports.

- [ ] T046 [P] [US5] Create indexed daily upserts and scheduled retention in db/migrate/20261223000700_create_embed_activity.rb, app/models/embed_activity.rb and app/jobs/scheduled/prune_embed_activity.rb per data-model.md (DailyActivity.host, DailyActivity.article, DailyActivity.user, DailyActivity.day, DailyActivity.view, DailyActivity.continuation). Remove activity on host deletion.
- [ ] T047 [P] [US5] Build readable article and visible regular reply scopes with site-day UTC boundaries in app/services/embedded_conversations/report_scope.rb per data-model.md (Post.created_at). Include ordinary replies and exclude openers and withheld content.
- [ ] T048 [US5] Record eligible authenticated views and successful redemptions in app/controllers/embed/conversations_controller.rb and app/controllers/embed/continuations_controller.rb. Keep historical click-through distinct from signed-in viewers.
- [ ] T049 [US5] Compute period-wide uniques, viewer intersection and per-article groups in app/services/embedded_conversations/report.rb per data-model.md (ParticipationReport.comments_count, ParticipationReport.distinct_commenters, ParticipationReport.distinct_readers, ParticipationReport.continuation_percent).
- [ ] T050 [US5] Validate inclusive site dates and batch historical posts independently of activity retention in app/services/embedded_conversations/export_commenters.rb. Stream one public row per user with exact editor contract headers, blank unavailable fields, UTC latest time, quoting and formula protection.
- [ ] T051 [US5] Wire report and CSV routes in config/routes.rb and app/controllers/embedding/hosts_controller.rb. Recheck authorization before streaming and audit downloads without payloads.
- [ ] T052 [US5] Add localized host and article dashboard, empty states and FormKit date-range download in frontend/discourse/app/components/embedding-report.gjs, frontend/discourse/app/templates/embedding.gjs and config/locales/client.en.yml.

**Independent check** — Seed three Culture replies by one member, unrelated and hidden replies, repeated readers and date boundaries. Expect one public row with three replies and correct latest time, deduplicated metrics and headings only with unavailable percentage for an empty host.

## Phase 8: Polish & cross-cutting concerns

- [ ] T053 [P] Add a once-per-site GA notice for admins with existing hosts linking to team assignment in app/jobs/regular/notify_embedding_admins.rb and config/locales/server.en.yml.
- [ ] T054 [P] Reconcile changed model payloads with Fields and type assertions starting from app/serializers/post_serializer.rb and app/serializers/topic_view_serializer.rb. Include corresponding frontend types and type tests in each payload change.
- [ ] T055 Run bin/lint --fix on changed implementation files and execute the focused suites, browser journeys, privacy checks and disable/delete rollback in specs/001-embedded-conversations/quickstart.md. Verify publisher examples against shared claims and inspect query counts.
- [ ] T056 Record equivalent-baseline load results in specs/001-embedded-conversations/quickstart.md at 40,000 views/minute, requiring display p95 below 300 ms, forum regression at most 5%, public lag at most 60 seconds and zero disclosure.
- [ ] T057 Track four independent partner runs, blocked-cookie success, 30-day publication conversion and two-quarter support comparisons against SC-001–007 in specs/001-embedded-conversations/quickstart.md. Separate beta, GA and later measurement evidence.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US3 → (US4 ∥ US5) → Polish. US3 uses the final readable-article policy. US4 and US5 share editor routes and controllers, so merge T045 and T051 sequentially. Neither requires the other’s data. Complete each phase’s prerequisites before starting its parallel group, then integrate remaining tasks in order.

## Parallel examples by story

| Story | Concurrent tasks |
| --- | --- |
| US1 | T011 keys, T012 links and T013 provenance |
| US2 | T027 projections and T028 posting policy |
| US3 | T031 server scopes and T032 form |
| US4 | T039 storage, T040 network policy and T041 parsing |
| US5 | T046 activity and T047 reply scope |

## Implementation strategy

Deliver foundation and US1 as a public-only MVP on a disposable site. Validate subscriber privacy before enabling restricted conversations. Add delegation before partner onboarding, then deliver discovery and reporting independently. Use the site switch for rollback. Keep the external integration release separate. Treat post-GA measurements as follow-up evidence.
