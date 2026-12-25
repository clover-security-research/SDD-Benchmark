# Tasks: Embedded Conversations

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [interfaces](contracts/interfaces.md), [data model](data-model.md) and [validation guide](quickstart.md).

Paths start at the repository root. Within each phase run in order except for adjacent [P] groups. Use the validation guide for acceptance checks. The spec requests no separate test-writing phase. Field references use the record names and descriptive field labels from the model table, including proposed columns without SQL names.

## Phase 1: Setup

- [X] T001 Prepare the isolated development and test databases, Redis, worker, browser and two HTTPS publisher fixtures following specs/001-embedded-conversations/quickstart.md and capture disabled legacy behavior from app/views/embed/comments.html.erb.
- [X] T002 Map existing embed entry points, aliases and creation callers in config/routes.rb, app/controllers/embed_controller.rb and app/models/topic_embed.rb to the shared ownership boundary in specs/001-embedded-conversations/research.md.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Define the four admin settings with plan defaults and bounds in config/site_settings.yml and descriptions in config/locales/server.en.yml.
- [X] T004 [P] Add additive host and ownership schema in db/migrate/20261223000100_extend_embedding_hosts.rb with concurrent populated-table indexes per data-model.md (EmbeddableHost.ordinary group ID, EmbeddableHost.commenting, EmbeddableHost.intranet, EmbeddableHost.login URL, EmbeddableHost.feed URL, EmbeddableHost.configuration version, EmbeddableHost.next_due_at, TopicEmbed.owner host ID).
- [X] T005 [P] Create protected storage in db/migrate/20261223000200_create_embed_credentials.rb and app/models/embed_credential.rb per data-model.md (Host credentials.host ID, Host credentials.current and previous random secrets, Host credentials.rotated_at, Host credentials.issuer public key, Host credentials.approved destination references).
- [X] T006 Implement host validation, trusted publisher login paths, version changes and disable generation in app/models/embeddable_host.rb and app/services/embedded_conversations/access.rb. Require live host, generation, article, account and Guardian checks at entry and commit. Fail closed on missing configuration.
- [X] T007 Serialize canonical URL and alias discovery across visit/import callers in app/models/topic_embed.rb and app/services/embedded_conversations/resolve_article.rb per data-model.md (TopicEmbed.owner host ID). Handle ports, query encoding, ambiguous matches, legacy binding, retired owners and topic-only links.
- [X] T008 Add locked issuance, rotation and grace cutoff in app/services/embedded_conversations/rotate_key.rb and expired key cleanup in app/jobs/scheduled/purge_embed_credentials.rb. Filter sensitive inputs and headers in config/initializers/filter_parameter_logging.rb and exclude them from analytics.
- [X] T009 Implement staff logging in app/services/embedded_conversations/audit.rb per data-model.md (Audit.actor, Audit.host ID, Audit.timestamp, Audit.action, Audit.target IDs, Audit.changed field names). Connect settings changes and rotation without duplicate entries.
- [X] T010 Isolate activated article, topic-ID and full-app requests behind a neutral shell in app/controllers/embed_controller.rb and app/views/embed/comments.html.erb. Restore legacy rendering on disable and deny restricted payloads until authorized.

**Checkpoint** Migrate both databases. Verify legacy snapshots, setting bounds, ownership races and disable/re-enable invalidation before any story.

## Phase 3: User Story 1 - Comment as the same member (P1, MVP)

**Goal** Participate on a public article and continue as the same account.

- [X] T011 [P] [US1] Create link and bearer storage in db/migrate/20261223000300_create_embed_identities.rb per data-model.md (Reader link.host_id, Reader link.subject, Reader link.user_id, Reader link.last imported avatar URL digest, Embed session.opaque token digest, Embed session.host, Embed session.link, Embed session.canonical article key, Embed session.feature generation, Embed session.expires_at).
- [X] T012 [P] [US1] Create reply provenance and submission uniqueness in db/migrate/20261223000400_create_embedded_replies.rb and app/models/embedded_reply.rb per data-model.md (Embedded reply.post_id, Embedded reply.host_id, Embedded reply.user_id, Embedded reply.source submission ID, Embedded reply.session, Embedded reply.Reviewable linkage).
- [X] T013 [P] [US1] Verify all publisher and independent issuer claims, pinned algorithms, article binding, rotation and earlier expiry in app/services/embedded_conversations/verify_assertions.rb per specs/001-embedded-conversations/contracts/interfaces.md.
- [X] T014 [US1] Implement transactional subject then email locking, collision handling, retries, stable confirmed account reuse and username suggestion in app/models/embed_reader_link.rb and app/services/embedded_conversations/link_reader.rb. Fetch changed avatars via validated public HTTPS redirects and swap on success in app/jobs/regular/import_embed_avatar.rb.
- [X] T015 [US1] Implement one-use first-party confirmation bound to article and claims with matching authenticated confirmed account and link checks in app/controllers/embedded_conversations/confirmations_controller.rb and app/views/embedded_conversations/confirmations/show.html.erb. Require CSRF and fresh proof for every exchange.
- [X] T016 [US1] Wire reader routes in config/routes.rb and exchange, digest lookup, expiry and revocation in app/models/embed_session.rb and app/controllers/embedded_conversations/sessions_controller.rb. Enforce bearer-only cookie-free requests, write Origin, no CORS, no-store and contract errors in app/controllers/embedded_conversations/base_controller.rb. Keep cookie operations separate.
- [X] T017 [US1] Purge expired sessions in app/jobs/scheduled/purge_embed_sessions.rb and remove credentials, links and sessions on host removal or applicable user deletion/anonymization in app/models/embeddable_host.rb and app/models/embed_reader_link.rb. Retain accounts, topics and audit history on host removal.
- [X] T018 [US1] Build ordered paginated sanitized public projections with batched viewer actions in app/services/embedded_conversations/comments.rb and GET in app/controllers/embedded_conversations/comments_controller.rb. Recheck anonymous visibility before sharing and use current rows after submission.
- [X] T019 [US1] Implement topic-bound regular reply eligibility in lib/guardian/post_guardian.rb and propagate the scoped Guardian through lib/new_post_manager.rb and both creation paths in lib/post_creator.rb per research.md. Enforce closure, trust, host and native abuse controls.
- [X] T020 [US1] Implement idempotent POST and pending outcomes in app/services/embedded_conversations/create_reply.rb and app/controllers/embedded_conversations/comments_controller.rb. Preserve origin through Reviewable approval, keeping held content private.
- [X] T021 [US1] Wire PATCH and DELETE through PostRevisor and PostDestroyer in app/services/embedded_conversations/change_reply.rb and app/controllers/embedded_conversations/comments_controller.rb with current authorship, origin, host, commenting and time checks.
- [X] T022 [US1] Implement explicit transfer issuance and atomic CSRF redemption in app/controllers/embedded_conversations/transfers_controller.rb and app/services/embedded_conversations/transfer.rb per data-model.md (Embed session.transfer digests). Reauthorize, reject conflicting sessions and derive the topic path server-side.
- [X] T023 [US1] Connect exact-origin, source, type and nonce checks in public/javascripts/embed.js, app/views/embed/comments.html.erb and app/views/embedded_conversations/transfers/show.html.erb for in-memory credentials, dialog → trusted URL → link fallback and explicit new-tab handoff.
- [X] T024 [US1] Render flat comments, eligible identified Markdown composer, pending state, author actions, draft-preserving errors, reauthentication and immediate refresh in app/views/embed/comments.html.erb with accessible localized feedback in config/locales/server.en.yml and responsive styles in app/assets/stylesheets/embedded_conversations.scss. Preserve resize and styling.

**Independent check** With seeded public host, keys and blocked third-party cookies, run quickstart steps 2–3 for returning and concurrent new readers, invalid proof, rotation, review, edits, expiry and single-use continuation. Verify restricted access stays closed.

## Phase 4: User Story 2 - Keep subscriber discussions private (P1)

**Goal** Let current subscribers participate without extending ordinary forum rights.

- [X] T025 [P] [US2] Implement live readable-topic lookup, uncached subscriber lists and count-only denial across all entry variants in app/services/embedded_conversations/comments.rb and app/controllers/embed_controller.rb. Recheck grants on every action including transfer and submission in app/services/embedded_conversations/access.rb.
- [X] T026 [P] [US2] Build anonymous single-flight Redis projections in app/services/embedded_conversations/public_projection.rb keyed by tenant, host, topic, locale, page and presentation version. Limit reuse to 60 seconds and discard stale builds.
- [X] T027 [US2] Connect cache reads after live public checks in app/services/embedded_conversations/comments.rb and after-commit version bumps for publication, revision, hiding, deletion and visibility changes in app/models/post.rb and app/models/topic.rb. Keep viewer data separate.
- [X] T028 [US2] Render only the localized count and membership message on denial in app/views/embed/comments.html.erb and config/locales/server.en.yml. Clear stale content and controls on revocation and apply the scoped reply exception for readable discussions.

**Independent check** Alternate visitor and subscriber against 40 replies, revoke and restore access, inspect entire responses and retry stale actions. Verify embed-only posting and no ordinary forum grant.

## Phase 5: User Story 3 - Run a publishing desk (P1)

**Goal** Delegate configuration and moderation within one publisher.

- [X] T029 [P] [US3] Scope assigned hosts, readable owned targets and permitted category choices in lib/guardian/embedded_conversation_guardian.rb. Recheck membership inside writes and retain independent staff powers.
- [X] T030 [P] [US3] Extend admin-only lifecycle, single ordinary team assignment, issuer and destination controls in app/controllers/admin/embeddable_hosts_controller.rb and app/serializers/embeddable_host_serializer.rb. Audit changes and handle replacement and group deletion.
- [X] T031 [US3] Update frontend/discourse/admin/models/embedding.ts and frontend/discourse/tests/types/embedding-test.ts alongside admin fields. Add validated settings and assignment controls in frontend/discourse/admin/templates/admin-embedding/settings.gjs and frontend/discourse/admin/components/admin-embedding-host-form.gjs.
- [X] T032 [US3] Add session/CSRF desk routes in config/routes.rb and scoped collection, detail, allowlisted PATCH and once-only no-store rotation in app/controllers/embedding/hosts_controller.rb and app/serializers/embedding_host_serializer.rb. Apply creation defaults prospectively and audit writes.
- [X] T033 [US3] Implement eligible reader flags with native limits via PostAction in app/controllers/embedded_conversations/flags_controller.rb and app/views/embed/comments.html.erb.
- [X] T034 [US3] Implement scoped open flags, agree/disagree, hide/delete and close/pin/unlist in app/controllers/embedding/moderation_controller.rb and app/services/embedded_conversations/moderate.rb. Use native transitions, actor history, staff logging and “the moderators” notices.
- [X] T035 [US3] Add assigned-only menu access and routing in frontend/discourse/app/components/user-menu/profile-tab-content.gjs and frontend/discourse/app/routes/embedding.js with route registration in frontend/discourse/app/routes/app-route-map.js.
- [X] T036 [US3] Build the scoped host list, FormKit settings, one-time key display and UI kit moderation controls in frontend/discourse/app/templates/embedding.gjs and frontend/discourse/app/components/embedding-host.gjs. Localize admin and desk states in config/locales/client.en.yml and handle revoked access.

**Independent check** Run quickstart steps 1 and 4 with two hosts sharing a category. Verify one-time keys, prospective category changes, flag history, closed composer, unrelated-host denial and immediate removal while staff rights persist.

## Phase 6: User Story 4 - Prepare discussions before the first visit (P2)

**Goal** Discover and revise public and approved internal articles unattended.

- [X] T037 [P] [US4] Add state and backlog schema in db/migrate/20261223000500_create_embed_feed_state.rb and app/models/embed_feed_state.rb per data-model.md (Feed state.host, Feed state.checked_at, Feed state.outcome, Feed state.HTTP status, Feed state.entry_count, Feed state.safe preview, Feed state.failure code, Feed state.lease expiry, Feed state.article key, Feed state.first_seen_at, Feed state.source version, Feed state.last successful digest, Feed state.retry state).
- [X] T038 [P] [US4] Implement FinalDestination public fetches and opt-in approved gateway requests in app/services/embedded_conversations/fetch_resource.rb. Enforce the import contract at every redirect, canonical and image hop, including connection-time address policy, timeouts and decoded byte bounds. Fail closed without gateway enforcement.
- [X] T039 [P] [US4] Parse bounded RSS 2.0, Atom 1.0 and dated sitemap XML in app/services/embedded_conversations/parse_feed.rb. Disable DTDs, external entities and pagination. Normalize, match and deduplicate entries.
- [X] T040 [US4] Implement staggered prior-due scheduling, immediate enable dispatch, leases, interval headroom and generation checks in app/jobs/scheduled/check_embed_feeds.rb and app/jobs/regular/check_embed_feed.rb. Clear obsolete work on change or deletion in app/models/embeddable_host.rb.
- [X] T041 [US4] Drain oldest pending entries with 100 new articles per check, conditional undated fetches, version/digest comparisons and next-interval retries in app/services/embedded_conversations/import_feed.rb. Fetch outside locks, require successful responses and revalidate before shared visit/import creation or opening-post revision in app/models/topic_embed.rb. Store approved images with topic access.
- [X] T042 [US4] Persist safe outcomes including failure without overwriting good content in app/jobs/regular/check_embed_feed.rb. Expose status through app/serializers/embedding_host_serializer.rb and show localized time, status, count and escaped redacted preview with sensitive bodies suppressed in frontend/discourse/app/components/embedding-host.gjs and config/locales/client.en.yml.

**Independent check** Run quickstart step 5 and time internal publication without visits. Verify 101 entries drain across checks, races converge, revisions retain replies, images respect access, failures recover and disabled jobs stop.

## Phase 7: User Story 5 - Measure participation (P2)

**Goal** Give each desk accurate readable-host metrics and a public-only export.

- [X] T043 [US5] Create indexed participation storage in db/migrate/20261223000600_create_embed_participation.rb and app/models/embed_participation.rb per data-model.md (Daily participation.host_id, Daily participation.forum_date, Daily participation.topic_id, Daily participation.user_id, Daily participation.signed_in, Daily participation.continued).
- [X] T044 [US5] Record distinct successful exchanges and completed transfers in app/controllers/embedded_conversations/sessions_controller.rb and app/services/embedded_conversations/transfer.rb. Implement window retention and deletion/anonymization cleanup in app/jobs/scheduled/purge_embed_participation.rb and app/models/embed_participation.rb.
- [X] T045 [P] [US5] Implement scoped rolling per-article and total replies, distinct commenters and readers, continuation and conversion cohorts in app/services/embedded_conversations/report.rb following data-model.md aggregation, including DST, separate joins and empty denominators.
- [X] T046 [P] [US5] Validate inclusive ordered dates and stream batched grouped public profiles in app/services/embedded_conversations/export_commenters.rb. Follow the exact CSV contract for columns, quoting, formula protection, unavailable fields and latest timestamp.
- [X] T047 [US5] Add authorized report and audited CSV GET routes in config/routes.rb and app/controllers/embedding/reports_controller.rb. Connect localized totals, unavailable rates and FormKit date download controls in frontend/discourse/app/components/embedding-report.gjs, frontend/discourse/app/templates/embedding.gjs and config/locales/client.en.yml.

**Independent check** Run quickstart step 6 across forum midnight and DST with native, held, hidden and embedded replies. Verify two local comments yield one row, unrelated data stays absent and empty results give zeros, unavailable rate and headers only.

## Phase 8: Polish & cross-cutting concerns

- [X] T048 [P] Supply server-side verified identity, lifetime and optional dialog examples in docs/embedded-conversations/node.js, docs/embedded-conversations/example.php and docs/embedded-conversations/example.py using docs/embedded-conversations/fixtures.json. Document separate integration maintainer handoff for checkbox, PHP distribution and compatibility in docs/embedded-conversations/integration.md.
- [X] T049 [P] Gate a once-per-admin GA notice for existing hosts in app/jobs/scheduled/notify_embedding_admins.rb and config/locales/server.en.yml linking to Admin > Embedding team assignment.
- [X] T050 Run applicable existing suites and browser checks from specs/001-embedded-conversations/quickstart.md, verifying nonzero coverage. Check locales, mobile, keyboard access, rollback and private data exclusion. Run bin/lint --fix on changed implementation files.
- [X] T051 Record staging results and release measurement owners in specs/001-embedded-conversations/quickstart.md for steps 7–8. Gate rollout on hot-read, isolation, feed latency and four-desk trials. Schedule 30-day conversion and full-quarter support comparisons separately from historical clicks.
  - Release record added to quickstart.md. External measurements remain pending and block rollout.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → {US4, US5} → polish. US3 moderation relies on current visibility. US4 and US5 share desk access but neither requires the other's data. Serialize edits to shared routes, translations and templates. Apply migrations before enabling dependent code.

## Parallel examples

| Story | Concurrent work |
|---|---|
| US1 | T011 identity storage, T012 provenance and T013 assertion checks |
| US2 | T025 visibility and T026 cache internals |
| US3 | T029 authorization and T030 admin lifecycle |
| US4 | T037 storage, T038 network policy and T039 parsing |
| US5 | After T044, T045 report and T046 export |

## Implementation strategy

Validate US1 first on seeded public hosts with the global switch off elsewhere. Complete privacy and desk checks before the partner beta targeted for 15 February 2027. Integrate feeds and reporting independently, then validate the combined release for 3.7 GA targeted for 29 March 2027. Roll back with the global switch while retaining discussions.
