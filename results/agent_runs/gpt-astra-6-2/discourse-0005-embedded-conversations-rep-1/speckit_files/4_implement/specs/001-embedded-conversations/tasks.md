---
description: "Implementation tasks for Embedded Conversations in Discourse core"
---

# Tasks: Embedded Conversations

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation scenarios](quickstart.md).

Paths start at the repository root. New migration names below assume available timestamps. Field citations use the entity and field descriptions from the data model, which uses prose names. Each story starts with coverage for its specified acceptance scenarios. Run those checks against the baseline and again after implementation.

## Phase 1: Setup

- [X] T001 Prepare the PostgreSQL, Redis, worker and cross-origin test environment described in `specs/001-embedded-conversations/quickstart.md`. Run its existing embed regressions and confirm the legacy cookie-blocked visitor experience before enabling the feature.

## Phase 2: Foundation

- [X] T002 [P] Register the four Embedding settings from FR-17 with their specified defaults and bounds in `config/site_settings.yml` and localize them in `config/locales/server.en.yml`.
- [X] T003 [P] Add host configuration and nullable indexed article ownership in `db/migrate/20261223000100_add_conversation_fields_to_hosts.rb` and associations in `app/models/embeddable_host.rb`. Follow data-model.md for EmbeddableHost.team group ID, EmbeddableHost.commenting flag, EmbeddableHost.sign-in URL, EmbeddableHost.feed URL, EmbeddableHost.intranet-enabled flag, EmbeddableHost.current and previous encrypted signing keys, EmbeddableHost.previous-key cutoff and TopicEmbed.owning host reference, including group/host deletion behavior. Default existing hosts to commenting off.
- [X] T004 Stamp ownership under the normalized article lock during import in `app/models/topic_embed.rb`, preserving data-model.md TopicEmbed.canonical embed URL, TopicEmbed.aliases, TopicEmbed.topic, TopicEmbed.opening post and TopicEmbed.content digest. Backfill unique matches in batches in `db/post_migrate/20261223000200_backfill_topic_embed_hosts.rb`. Keep uncertain associations read-only and allow explicit admin resolution in `app/controllers/admin/embeddable_hosts_controller.rb`.
- [X] T005 Implement shared context resolution and activation checks in `app/services/embed_conversations/resolve_article.rb`. Match allowed paths, aliases, URL and supplied topic ID against stored ownership. Require the master switch for new flows and current host commenting policy for reader mutations. Preserve pending-import and legacy paths in `app/controllers/embed_controller.rb`.
- [X] T006 Implement host key generation, locked rotation and current/previous key selection in `app/services/embed_conversations/rotate_key.rb` per data-model.md EmbeddableHost.current and previous encrypted signing keys and EmbeddableHost.previous-key cutoff. Make issuance available to trusted setup code for reader fixtures and later desk endpoints.

**Checkpoint** — Multiple hosts may share a category, yet every activated article resolves to one host. Existing embeds remain readable with activation off.

## Phase 3: US1 — Join the conversation under an article (P1, MVP)

**Independent test** — With third-party cookies blocked, exercise a linked reader, concurrent first joins and a visitor on a public article. Verify immediate ordered replies, own edit/delete, publisher sign-in and same-account continuation.

- [X] T007 [P] [US1] Cover the session, proof, view, comment and continuation HTTP contracts in `spec/requests/embed_conversations_reader_spec.rb`, including invalid claims, conflicting accounts, rotation boundaries, concurrent joins, review/denial outcomes and handoff reuse.
- [X] T008 [P] [US1] Cover the public reader journeys, callback/fallback and preserved loader options across real origins in `spec/system/topic_embed_spec.rb`; exercise the lightweight handshake and unchanged full-app flow in `frontend/discourse/tests/unit/services/embed-auth-flow-test.js`.
- [X] T009 [US1] Create identity storage in `db/migrate/20261223000300_create_embed_reader_links.rb` and `app/models/embed_reader_link.rb` following data-model.md Reader link.Host ID, Reader link.opaque external reader ID, Reader link.user ID, Reader link.origin of proof, Reader link.linked time, Reader link.continuation-consent timestamp and Reader link.last accepted avatar URL/version.
- [X] T010 [US1] Validate all interface-contract JWT claims, algorithm, key bytes, times and article context before lookup in `app/services/embed_conversations/exchange_session.rb`. Serialize first join and retry uniqueness races, preserve established links, require independent forum proof for existing accounts and use normal confirmed-account creation and username suggestion otherwise.
- [X] T011 [US1] Implement Redis credential lifecycles in `app/services/embed_conversations/credentials.rb` per data-model.md (`Pending proof, embed session and handoff.opaque random handles stored by digest`, `Pending proof, embed session and handoff.site/host/article/user or pending candidate`, `Pending proof, embed session and handoff.purpose`, `Pending proof, embed session and handoff.expiry`, `Pending proof, embed session and handoff.topic`, `Pending proof, embed session and handoff.initiating browser flow`). Bind first-party proof to the pending request, consume single-use handles atomically and reload permissions on use.
- [X] T012 [US1] Add a public-only, version-checked avatar import in `app/jobs/regular/import_embed_reader_avatar.rb`; enqueue on creation/change, retain the previous avatar on failure and allow retry.
- [X] T013 [US1] Wire session exchange, first-party proof/consent, continuation issuance and top-level POST redemption in `config/routes.rb` and `app/controllers/embed_conversations/sessions_controller.rb`. Separate bearer-only iframe routes from CSRF-protected first-party operations, recheck intent/access, confirm conflicting identities and log in through normal forum machinery. Filter credentials in `config/initializers/filter_parameter_logging.rb`.
- [X] T014 [US1] Persist embedded origin in `db/migrate/20261223000400_mark_embedded_comments.rb` and implement article-bound create/edit/delete in `app/controllers/embed_conversations/comments_controller.rb` per data-model.md Embedded comment.embedded-origin marker and existing Post topic, author, post number, raw/cooked body, timestamps and visibility. Pass the restricted Guardian context through `lib/new_post_manager.rb` and `lib/post_creator.rb`; relax only category participation for eligible replies. Preserve review, closure, trust, abuse and own-post limits and return the contract statuses.
- [X] T015 [US1] Implement the authorized reader view in `app/controllers/embed_conversations/views_controller.rb`: check current read permission before fetching visible replies, fail closed on restricted views, compose public identity and permitted controls separately, and prevent shared response caching. Wire view and comment routes in `config/routes.rb`.
- [X] T016 [US1] Connect the identity-free iframe shell and Markdown controls in `app/views/embed/comments.html.erb`, `public/javascripts/embed.js`, `frontend/discourse/scripts/js/embed-application.js` and `app/assets/stylesheets/embed.scss`. Enforce frame origin restrictions and exact origin/window handshake; keep bearer in memory. Implement callback/fallback, pending feedback, immediate ordered deduplicated refresh and user-initiated continuation. Translate labels in `config/locales/server.en.yml` and preserve legacy sizing/classes and full-app redirects without credentials.

## Phase 4: US2 — Read a subscriber discussion (P1)

**Independent test** — Alternate subscriber, nonmember and visitor against 40 visible replies. Inspect raw responses after revocation and after a warm public topic becomes private. Only the subscriber may receive bodies or post.

- [X] T017 [P] [US2] Exercise view, bootstrap, fallback, count, status and stale mutations across those access transitions in `spec/requests/embed_conversations_visibility_spec.rb`. Assert exact unauthorized projection and cache headers.
- [X] T018 [P] [US2] Cover concurrent cold builds, content/visibility invalidation and neutral fragments across viewers in `spec/services/embed_conversations/public_fragment_spec.rb`.
- [X] T019 [US2] Return only visible reply count and localized membership teaser for unauthorized reads in `app/controllers/embed_conversations/views_controller.rb`; protect all alternate surfaces including existing status and full-app paths in `app/controllers/embed_controller.rb`. Exclude personalized/restricted responses from `lib/middleware/anonymous_cache.rb` and mark private/no-store.
- [X] T020 [US2] Implement the 60-second neutral public-list cache in `app/services/embed_conversations/public_fragment.rb` with distributed single-flight, current public visibility checks and contract cache dimensions. Integrate with the view and invalidate synchronously on content edits, hides, deletion, ACL changes and category moves. Verify viewer-specific controls are composed after lookup.

## Phase 5: US3 — Run a desk’s host (P2)

**Independent test** — Assign one of two hosts, exercise UI and direct requests as admin, owner, member and outsider, then remove membership. Rotate keys and change destination; only future articles use the new category.

- [X] T021 [P] [US3] Cover host CRUD/assignment, team list/detail/patch/rotation, one-time secret, revocation, eligible destinations and audit fields in `spec/requests/admin/embeddable_hosts_controller_spec.rb` and `spec/requests/embedding_hosts_spec.rb`.
- [X] T022 [P] [US3] Exercise user-menu discovery, direct navigation and shared translated forms for admin/member/outsider in `frontend/discourse/tests/acceptance/embedding-hosts-test.js`.
- [X] T023 [US3] Enforce current membership or admin access per request in `lib/guardian/embedding_guardian.rb`; reserve host CRUD, matching and single ordinary group assignment for admins in `app/controllers/admin/embeddable_hosts_controller.rb`. Preserve independently granted roles.
- [X] T024 [US3] Wire scoped host list/detail, settings PATCH and no-store rotation in `config/routes.rb` and `app/controllers/embedding/hosts_controller.rb`. Allowlist fields, validate URLs and group-eligible future category, gate intranet activation on operator approval, and expose safe feed status. Log successful assignments, rotation and settings changes through `app/services/staff_action_logger.rb` per data-model.md Reports and audit.actor, host ID, time, action and changed field names, preserving attribution after deletion.
- [X] T025 [US3] Add admin assignment to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`; share host controls via `frontend/discourse/app/components/embedding-host-settings.gjs`. Register the authenticated route, link assigned hosts from `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, and implement eligible destination, commenting, sign-in/feed, approved intranet, status and one-time key display using FormKit and `config/locales/client.en.yml`.

## Phase 6: US4 — Moderate and report on the desk’s articles (P2)

**Independent test** — Flag articles from two hosts and an ordinary topic in one category. Moderate only the assigned article. Export two visible replies by one reader on that host and verify one row, the later timestamp and exactly the contracted public fields.

- [X] T026 [P] [US4] Cover queue list/count/detail/action, direct moderation, private-field exclusions, independent privileges, revocation and history in `spec/requests/embedding_moderation_spec.rb`.
- [X] T027 [P] [US4] Cover dashboard and CSV contracts, distinct reader denominators, UTC boundaries, zero denominator, hidden replies, formula-safe fields and download audit in `spec/requests/embedding_reports_spec.rb`.
- [X] T028 [US4] Add daily observations and idempotent upserts in `db/migrate/20261223000500_create_embed_reader_activity.rb` and `app/models/embed_reader_activity.rb` per data-model.md Reader activity.host, Reader activity.user, Reader activity.UTC date, Reader activity.signed-in view, Reader activity.eligible view, Reader activity.eligible viewer submitted and Reader activity.completed continuation. Instrument the successful US1 paths and correlate eligible submissions with views in the measurement period.
- [X] T029 [US4] Extend `app/models/reviewable.rb`, `lib/guardian/embedding_guardian.rb` and `app/controllers/reviewables_controller.rb` for host-attributed flags, queue counts/detail and per-target action checks. Union independent rights; restrict team grants to hide/delete comments and close/pin/unlist topics. Reauthorize in the action transaction for queue and ordinary direct tools.
- [X] T030 [US4] Project public-only desk review details and related history in `app/serializers/embedding_reviewable_serializer.rb`. Record actor/host/action in staff logs and review history, retain staff-visible history for direct actions, and localize reader attribution to “the moderators” in `config/locales/server.en.yml`.
- [X] T031 [US4] Implement host report and CSV routes in `config/routes.rb` and `app/controllers/embedding/reports_controller.rb` using `app/services/embedding/participation_report.rb`. Apply the contract period, visibility exclusions, exact CSV projection, stable order, formula protection and download audit. Aggregate distinct users across days, show article and host totals and continuation rate per data-model.md Reports and audit and Reader activity.
- [X] T032 [US4] Display 30-day host metrics, unavailable rate for zero viewers and selected-period CSV action in `frontend/discourse/app/components/embedding-host-report.gjs` on the authorized host page with translated labels in `config/locales/client.en.yml`.

## Phase 7: US5 — Open discussions when articles are published (P2)

**Independent test** — Poll a configured intranet fixture before first visit, update its opener, drain 101 entries across polls including a 304 and recover from a failed fetch. Verify one topic per article, approved images and safe status on the host page.

- [X] T033 [P] [US5] Exercise three feed formats, limits, changed entries, fair retry/304 drain, feed replacement, first-visit races and failed fetch recovery in `spec/jobs/poll_embed_feed_spec.rb`.
- [X] T034 [P] [US5] Verify operator approval at every hop for feed, article, canonical URL and queued images, public-only avatars and redacted diagnostics in `spec/services/embed_conversations/feed_fetch_spec.rb`.
- [X] T035 [US5] Implement operator configuration lookup in `lib/embed_conversations/network_policy.rb` per data-model.md Operator network approval.site, Operator network approval.immutable host ID, Operator network approval.allowed origin (scheme, hostname and port) and Operator network approval.permitted internal address ranges. Connect the US3 approval gate and scope FinalDestination URL validation, DNS and actual connection to current policy on every hop. Preserve public-only defaults and TLS verification.
- [X] T036 [US5] Create poll and pending-entry storage in `db/migrate/20261223000600_create_embed_feed_state_and_entries.rb` per data-model.md (`Feed poll state and entry.host`, `Feed poll state and entry.source generation`, `Feed poll state and entry.due/attempt/success times`, `Feed poll state and entry.validators`, `Feed poll state and entry.HTTP status`, `Feed poll state and entry.parsed count`, `Feed poll state and entry.outcome`, `Feed poll state and entry.safe preview`, `Feed poll state and entry.normalized article URL`, `Feed poll state and entry.observed version`, `Feed poll state and entry.imported version`, `Feed poll state and entry.pending state`, `Feed poll state and entry.retry time`, `Feed poll state and entry.last error class`). Reset validators and retire stale work on feed replacement.
- [X] T037 [US5] Fetch and parse the three contracted formats in `app/services/embed_conversations/feed_fetch.rb`. Enforce decoded byte and parser/time/redirect bounds, disable external XML resolution and DTDs, normalize eligible links, detect updates and persist only allowlisted redacted structural preview or safe failure class. Expose the contracted check details via `app/controllers/embedding/hosts_controller.rb`.
- [X] T038 [US5] Implement due-host dispatch in `app/jobs/scheduled/poll_embed_feeds.rb` and per-host work in `app/jobs/regular/poll_embed_feed.rb`. Stage before advancing validators, enforce 100 new imports/check, bound updates separately, drain backlog on 304 and retry fairly with backoff. Respect activation, generation and configured interval.
- [X] T039 [US5] Reuse normalized article locking and revision in `app/models/topic_embed.rb` and `app/jobs/regular/retrieve_topic.rb` across feed and first visit. Propagate scoped policy through article, canonical and deferred image fetches; confirm successful validated import before marking version complete. Preserve the existing opener on failure.

## Phase 8: Polish and release validation

- [X] T040 [P] Document legacy and new loader options, trusted proof, activation and interoperable server-side Node, PHP and Python examples in `docs/developer-guides/docs/embedding-conversations.md`. Check each against the same contract fixtures.
- [X] T041 [P] Add the GA notice linking admins with existing hosts to team assignment in `app/models/admin_notice.rb` and `config/locales/server.en.yml`; verify audience and destination.
- [X] T042 Run the focused Ruby, browser and QUnit regressions in `specs/001-embedded-conversations/quickstart.md`, check host/report query plans and run `bin/lint --fix` on changed implementation files. Confirm master-switch rollback preserves legacy reading, associations and posts.
- [ ] T043 Execute the staging load and privacy scenarios in `specs/001-embedded-conversations/quickstart.md`; record p95 at 40,000 views/minute, builds per unchanged public article/minute across workers and unauthorized payload findings against SC-03/05.
- [ ] T044 Track four partner demonstrations, weekly beta calls, external WordPress checkbox coordination and GA notice verification against `specs/001-embedded-conversations/plan.md`. Record the first full 30-day eligible-reader conversion and same-site ticket comparison per SC-01/02, keeping the historical click-through cohort separate.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3 can start after foundation. US4 integrates US1 readership events and US3 desk permissions. US5 uses foundational attribution and the US3 host page. Until US5 supplies operator configuration, the US3 approval lookup must default to no approved origins. Release validation follows integration of all five stories.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T007 reader request coverage alongside T008 browser and loader coverage |
| US2 | T017 permission-transition requests alongside T018 fragment lifecycle coverage |
| US3 | T021 team API coverage alongside T022 host navigation and form coverage |
| US4 | T026 moderation coverage alongside T027 report and CSV coverage |
| US5 | T033 scheduling/import scenarios alongside T034 network-policy scenarios |

T002/T003 and T040/T041 also touch independent files. Serialize integrations editing shared routes, host controllers or locale files.

## Implementation strategy

Deliver the public, linked-reader journey through T016 as the MVP on explicitly enabled test hosts. Require the US2 access-transition checkpoint before activating subscriber discussions. Deliver desk configuration next, then moderation/reporting and feed discovery. Use the quickstart checkpoints for each increment and the plan’s partner and GA milestones for rollout.

## Implementation record

Rails assigned the migration timestamps used by the working tree. Host assignment uses the admin Embedding edit screen. The launch notice uses the existing ProblemCheck registry that supplies the admin dashboard. The local environment uses PostgreSQL, Redis, a worker and HTTPS publisher and forum origins served through browser test fixtures.

Two simultaneous first joins against a separate database returned valid reader sessions with one user and one reader link. The documented Node, PHP and Python examples produced the same signed contract fixture. Browser validation covered legacy reading, linked posting, first-party continuation and visitor callback and fallback with third-party cookies blocked. The master-switch rollback test retained the reply and its host association.

The final focused run passed 389 Ruby and browser examples and 13 QUnit tests. The frontend build, TypeScript check, changed-file lint and clean-database structure check passed.

Local query plans on two 40-reply articles used the host ownership index for report attribution (0.209 ms) and the user/group membership index for desk lookup (0.103 ms). These measurements use fixture cardinalities.

T043 remains open. At 40,000 scheduled arrivals the isolated local run completed 9,384 successful views with a 3,119 ms successful-response p95. The two shared builds were 60.05 seconds apart and all 1,897 unauthorized responses passed the exact payload check. See the [local load results](quickstart.md#local-validation-on-23-december-2026). Production-like staging capacity is still required. T044 requires partner participation, a deployment and production measurements. The rollout tracker in [plan.md](plan.md#rollout-evidence) records the four pending demonstrations, external integration and measurement period.
