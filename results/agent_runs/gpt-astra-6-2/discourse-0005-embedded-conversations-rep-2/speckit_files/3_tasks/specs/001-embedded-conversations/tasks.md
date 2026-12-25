---
description: "Implementation tasks for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/embedded-conversations.md) and [validation scenarios](quickstart.md).

Paths are relative to the repository root. New file paths are proposed locations. Field references use the record names in the data model, including its descriptive names for fields without SQL identifiers. Within each phase, write the listed regression cases before implementing the behavior. Tasks marked `[P]` can proceed together in the groups listed below.

## Phase 1 — Setup

- [ ] T001 Prepare the two-origin publisher/forum environment, cookie-blocked browser, database, Redis and worker using `specs/001-embedded-conversations/quickstart.md`; run its existing embedding regressions with default settings and capture the legacy read-only, className, import and full-app behavior for comparison.

## Phase 2 — Foundation

- [ ] T002 [P] Add the four admin-only Embedding controls with the defaults and bounds from plan.md in `config/site_settings.yml`, translate them in `config/locales/server.en.yml` and include them in the admin Embedding settings list.
- [ ] T003 [P] Extend host storage in `db/migrate/20261223000100_extend_conversation_hosts.rb` and `app/models/embeddable_host.rb` following data-model.md fields `EmbeddableHost.host/path`, `EmbeddableHost.category`, `EmbeddableHost.posting user`, `EmbeddableHost.tags`, `EmbeddableHost.team_group_id`, `EmbeddableHost.commenting_enabled`, `EmbeddableHost.intranet_enabled`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.current/previous signing keys`, `EmbeddableHost.generation` and `EmbeddableHost.previous_valid_until`. Apply the specified defaults, relationships, encryption and update locking.
- [ ] T004 Add the ownership association defined by data-model.md `TopicEmbed.embeddable_host_id` in `db/migrate/20261223000200_add_origin_to_topic_embeds.rb` and `app/models/topic_embed.rb`. Serialize first-view and worker imports by canonical URL, resolve aliases inside the creation transaction, set origin once and preserve existing topics on deletion or destination change.
- [ ] T005 Backfill reliable unique historical matches in batches in `db/post_migrate/20261223000300_backfill_topic_embed_origins.rb`; cover aliases, ambiguous URLs, orphan preservation and concurrent creation in `spec/models/topic_embed_spec.rb`.
- [ ] T006 Implement shared feature/host activation and live article resolution in `app/services/embed_conversations/article_context.rb`; gate dispatch in `app/controllers/embed_controller.rb`. Preserve legacy behavior for disabled or unconfigured hosts and ordinary topic-ID requests. Require current Guardian readability before returning article details or enabling any reader action; provide a count-only result for inaccessible articles from the first increment.

## Phase 3 — US1 · Comment where you read (P1, MVP)

**Independent test** — With third-party cookies blocked, link Ana, post one Markdown reply and open its forum topic in a new tab under the same account. Verify public identity, publisher sign-in, repeated new-reader visits and avatar updates.

- [ ] T007 [P] [US1] Cover the session, read, create, edit/delete and continuation HTTP contracts including failure statuses, proof, context mismatch, queueing, expiry, rotation and replay in `spec/requests/embed_conversations_spec.rb`.
- [ ] T008 [P] [US1] Cover the two-origin journey and concurrent first-link behavior in `spec/system/topic_embed_spec.rb` and `spec/services/embed_conversations/link_reader_spec.rb`; cover exact window/origin/nonce matching, legacy options and callback precedence in `frontend/discourse/tests/unit/lib/embed-handshake-test.js`.
- [ ] T009 [US1] Implement locked key issuance/rotation and per-host assertion verification in `app/services/embed_conversations/publisher_keys.rb` and `app/services/embed_conversations/verify_assertion.rb` using the installed JWT library and the contract's algorithm, generation, claims, lifetime and grace window. Filter secrets and assertions in `config/initializers/filter_parameter_logging.rb`; return a new key only at issuance. Expose issuance to desks in T024.
- [ ] T010 [US1] Implement atomic account creation/linking and first-party or trusted-provider proof in `db/migrate/20261223000400_create_embed_reader_links.rb` and `app/services/embed_conversations/link_reader.rb` per data-model.md fields `Reader link.host_id`, `Reader link.subject`, `Reader link.user_id`, `Reader link.last accepted avatar reference/version`, `Reader link.timestamps` and `User/UserEmail.verified normalized email`. Handle collision retries, available usernames and deletion cleanup. Resume the article after proof; dispatch validated avatar updates with a revision recheck in `app/jobs/regular/update_embed_reader_avatar.rb`.
- [ ] T011 [US1] Implement tenant-scoped opaque handles and atomic redemption in `lib/embed_conversations/credentials.rb` per data-model.md fields `Scoped credentials.session handle`, `Scoped credentials.host`, `Scoped credentials.user`, `Scoped credentials.subject/link`, `Scoped credentials.absolute assertion expiry`, `Scoped credentials.article contexts`, `Scoped credentials.pending link` and `Scoped credentials.continuation ticket`; enforce each binding and expiry independently of later key rotations.
- [ ] T012 [US1] Route session exchange, article reads and comment mutations in `config/routes.rb` to isolated `app/controllers/embed_conversations_controller.rb`; ignore ambient login, enforce the contract's origin, bearer and context checks, return loading or visitor state where appropriate, and set private/no-store on successes and errors. Exclude feature responses from `lib/middleware/anonymous_cache.rb` before cache lookup.
- [ ] T013 [US1] Carry bound reply permission through `lib/new_post_manager.rb` and `app/services/embed_conversations/comment.rb` for direct and queued posts. Override only the category reply check after live eligibility, preserve normal moderation and validation, and implement own-comment edit/delete. Persist data-model.md fields `Embedded reply provenance.post_id`, `Embedded reply provenance.topic_embed_id`, `Embedded reply provenance.author` and `Embedded reply provenance.server-assigned origin on the reviewable` via `db/migrate/20261223000500_create_embed_reply_origins.rb` and approval handling. Revalidate and attach once on approval.
- [ ] T014 [US1] Build the private ordered response in `app/services/embed_conversations/render_article.rb`; project eligible normal replies with public username, avatar and badges, viewer controls and the accepted reply by post number even beyond the cached page. Return pending state only to its submitter and localized validation or rate-limit feedback.
- [ ] T015 [US1] Implement gesture-initiated continuation issuance and top-level POST redemption in `app/controllers/embed_continuations_controller.rb` and `config/routes.rb`; bind the initiating frame, atomically consume the ticket, recheck login restrictions, second factor, current topic access and account mismatch before first-party session rotation and stored-topic redirect.
- [ ] T016 [US1] Wire the nonce handshake, readerToken and optional onSignInRequested into `public/javascripts/embed.js` and `frontend/discourse/scripts/js/embed-application.js`. Build the identity-free shell in `app/views/embed/conversation.html.erb` with translated identity, Markdown composer, own-comment controls, pending/errors and explicit new-tab continuation. Keep credentials in frame memory and preserve resizing, article URL and className.

## Phase 4 — US2 · Keep subscriber comments private (P1)

**Independent test** — Seed 40 eligible replies. Alternate subscriber, visitor and nonmember reads, including direct requests after a write. Verify the latter two receive only the count and teaser. Change membership while the frame is open and retry.

- [ ] T017 [P] [US2] Exercise the three-viewer response matrix, private write refresh, membership changes and closed/disabled/suspended states on reads and actions in `spec/requests/embed_conversation_visibility_spec.rb`.
- [ ] T018 [P] [US2] Cover caching before controller dispatch, concurrent cold fills, hide/delete and category visibility changes across tenants in `spec/lib/middleware/anonymous_cache_spec.rb` and `spec/services/embed_conversations/body_cache_spec.rb`.
- [ ] T019 [US2] Complete the restricted read path in `app/services/embed_conversations/render_article.rb`: aggregate eligible replies without loading authors for unauthorized readers, localize the members teaser, omit all other data/controls and render authorized restricted bodies privately. Apply identical live decisions to direct reads and refreshed results.
- [ ] T020 [US2] Implement one tenant/article public fragment per minute in `lib/embed_conversations/body_cache.rb`, integrated after the live visibility gate in `app/services/embed_conversations/render_article.rb`. Coalesce fills with a Redis lock and bounded waiter retries, invalidate before reuse on visibility and moderation changes, and compose locale, className and viewer controls outside the fragment.

## Phase 5 — US3 · Let a desk run its section (P2)

**Independent test** — Assign Culture and leave News unassigned in the same category. Manage Culture, change its destination and moderate an older article; retry on News, unrelated topics and after revocation. Verify staff history and independent grants.

- [ ] T021 [P] [US3] Specify admin lifecycle/team boundaries, allowed destinations, settings, one-time key responses, live revocation and audit records in `spec/requests/embed_hosts_spec.rb`; cover desk setup and discovery in `spec/system/admin_embeddable_hosts_spec.rb`.
- [ ] T022 [P] [US3] Cover shared-category queue/detail privacy, every delegated action, forbidden member penalties, deletion and independent grants in `spec/requests/embed_host_review_spec.rb`.
- [ ] T023 [US3] Implement admin-only ordinary-group assignment in `app/controllers/admin/embeddable_hosts_controller.rb` and `frontend/discourse/admin/components/admin-embedding-host-form.gjs`; retain admin-only creation/deletion and normal group membership administration. Implement live assignment/target checks in `lib/guardian/embed_host_guardian.rb`.
- [ ] T024 [US3] Implement CSRF-protected host detail, settings and key routes in `config/routes.rb` and `app/controllers/embed_hosts_controller.rb`. Whitelist editable fields, validate URLs, recheck destination creation permissions for the team including public baseline under the host lock, and serialize only safe status/configuration. Record embed_host_team_changed, embed_host_settings_changed and embed_host_key_rotated in `lib/staff_action_logger.rb` using data-model.md fields `Audit.actor`, `Audit.affected host/target`, `Audit.time` and `Audit.permitted field names/IDs`; redact existing host logs too.
- [ ] T025 [US3] Add assigned-host discovery to the user menu and implement /embed-hosts/:id in `frontend/discourse/app/routes/embed-hosts/show.js` and `frontend/discourse/app/components/embed-host-settings.gjs`. Use FormKit, UI kit and translated labels for URLs, destination, toggles, safe feed status and one-time key display. Cover discovery, form submission and key display in `frontend/discourse/tests/acceptance/embed-hosts-test.js`.
- [ ] T026 [US3] Integrate owned-target filtering, safe detail serializers and allowlisted flag resolution, post hide/delete and topic close/local pin/unlist/delete into `app/controllers/reviewables_controller.rb` and `app/services/embed_conversations/moderate.rb`. Expose only available controls, check current visibility, assignment and immutable origin at execution under lock, preserve independent authority, record staff/review history and localize reader notices to “the moderators”.

## Phase 6 — US4 · Open discussions when articles are published (P2)

**Independent test** — Publish and revise an article with an image on an approved intranet feed. Verify a single topic within the default interval, an updated opening post and preserved comments. Fail a check and inspect its bounded status on the host page.

- [ ] T027 [P] [US4] Specify scheduling, overlap, first-view races, revisions, formats, size/count caps, two-check progress and safe failure status in `spec/jobs/poll_embed_host_feed_spec.rb`.
- [ ] T028 [P] [US4] Cover per-host approval and its propagation through redirects, canonicals, expansion, rebakes and image jobs, including delayed work after revocation, in `spec/lib/embed_conversations/destination_policy_spec.rb`.
- [ ] T029 [US4] Add `db/migrate/20261223000600_create_embed_feed_states.rb` and `app/models/embed_feed_state.rb` following data-model.md fields `Feed state.last check start/completion`, `Feed state.due_at`, `Feed state.HTTP status`, `Feed state.entry count`, `Feed state.safe excerpt or reason`, `Feed state.outcome`, `Feed state.ETag/Last-Modified`, `Feed state.lease`, `Feed state.host_id`, `Feed state.normalized_url` and `Feed state.source revision/content fingerprint`. Implement current-run-only status writes and host cleanup.
- [ ] T030 [US4] Add a site/host-scoped operator configuration and enforce the outbound contract in `lib/embed_conversations/destination_policy.rb` and `lib/topic_retriever.rb`. Use FinalDestination URI and connection-time checks, verified TLS and deadlines at every hop. Propagate host context through article, canonical, expansion and deferred image paths; omit unapproved images. Require both intranet mode and matching operator scope for private retrieval.
- [ ] T031 [US4] Lease and stagger due hosts in `app/jobs/scheduled/enqueue_embed_feed_checks.rb` and run checks in `app/jobs/regular/poll_embed_host_feed.rb`. Schedule from start time, prioritize due checks, bound retries and measure queue lag. Recheck host/feature activation at execution.
- [ ] T032 [US4] Parse the entire bounded decoded page before mutation in `app/services/embed_conversations/import_feed.rb`. Support RSS, Atom and lastmod sitemaps with external entities/DTDs disabled. Filter unmatched/unchanged URLs, process revisions and up to 100 new articles, use T004's locked import with live ownership/destination checks, and persist progress only on success. Surface partial failures and contract-safe status text through `app/controllers/embed_hosts_controller.rb`.

## Phase 7 — US5 · Understand participation (P3)

**Independent test** — Sign two eligible readers into Culture and continue one. Give one reader two Culture replies and one News reply. Verify two readers, 50% continued, one public CSV row with count two and its last Culture timestamp; repeat with an empty period.

- [ ] T033 [P] [US5] Specify distinct UTC period aggregates, zero-comment articles, zero denominator, eligibility, duplicate events and scoped CSV dates, escaping, fields and audit in `spec/requests/embed_host_reports_spec.rb`.
- [ ] T034 [P] [US5] Specify dashboard, empty state and dated export interactions in `frontend/discourse/tests/acceptance/embed-host-reports-test.js`.
- [ ] T035 [US5] Implement data-model.md fields `Participation day.host_id`, `Participation day.user_id`, `Participation day.UTC date`, `Participation day.signed_in` and `Participation day.continued` in `db/migrate/20261223000700_create_embed_participation_days.rb` and `app/models/embed_participation_day.rb`. Upsert at eligible session establishment and successful continuation only, including both flags on completion.
- [ ] T036 [US5] Implement scoped report and streamed CSV endpoints in `app/controllers/embed_host_reports_controller.rb`, `config/routes.rb` and `app/services/embed_conversations/participation_report.rb`. Apply the contract's 30-day window, inclusive UTC range validation, distinct reader math, readable article/reply filters, exact public columns, CSV quoting and formula protection. Require live host access, use private/no-store and log embed_commenter_list_downloaded on download.
- [ ] T037 [US5] Integrate localized article metrics, reader counts, continuation percentage, empty state and period export controls into the desk page using `frontend/discourse/app/components/embed-host-report.gjs` and `frontend/discourse/app/components/embed-host-settings.gjs`.

## Phase 8 — Polish and release validation

- [ ] T038 [P] Publish interoperable server-side Node, PHP and Python snippets in `docs/developer-guides/docs/06-general-guides/embedded-conversations.md`; check all three against one fixture, including key decoding, timestamps, publisher options and callback. Document host-specific operator approval and the separate WordPress maintainer handoff.
- [ ] T039 [P] Implement the dismissible 3.7 GA admin dashboard notice linking sites with hosts to team assignment and cover audience, dismissal and destination in `spec/system/admin_embedding_notice_spec.rb`; localize the notice in `config/locales/client.en.yml`.
- [ ] T040 Run the focused RSpec, QUnit, lint and multi-origin checks from `specs/001-embedded-conversations/quickstart.md`. Verify feature shutdown restores legacy behavior and stops queued operations. Load-test 40,000 views/minute across cache expiries, checking p95 below 300 ms, at most one shared fill/article/minute and zero private disclosures.
- [ ] T041 Use `specs/001-embedded-conversations/quickstart.md` for the four-partner beta on 15 February 2027 including self-hosted Northwind. Record weekly SC-001 and SC-003–006 results, distinct eligible readers who post via embedded provenance, and historical click-through separately. Validate the notice for 29 March 2027 GA and assess SC-002 in the first full post-launch quarter against the two-quarter baseline.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. Foundation → US3, which also consumes the US1 key service (T009). Foundation → US4 ingestion; its desk status integration consumes T024–T025. US1 + US3 → US5. Complete all five increments before integrated release validation. Serialize changes to shared controllers, route tables, locale files and host settings components.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | T007 request contracts alongside T008 browser and linking coverage |
| US2 | T017 viewer matrix alongside T018 cache regressions |
| US3 | T021 host management alongside T022 review scoping |
| US4 | T027 polling alongside T028 retrieval policy |
| US5 | T033 reporting API alongside T034 dashboard acceptance |

## Implementation strategy

Deliver phases 1–3 as the public-article MVP with admin-provisioned host credentials and the live read gate. Validate posting and continuation on separate origins with third-party cookies blocked. Add US2 and validate subscriber privacy and cache behavior before partner traffic. Add delegated management, feed imports and reporting as separate increments, running each independent test at its checkpoint. Keep partner rollout behind the site and host controls.
