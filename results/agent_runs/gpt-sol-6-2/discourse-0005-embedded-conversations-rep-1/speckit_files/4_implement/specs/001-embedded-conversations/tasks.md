---
description: "Implementation tasks for Embedded Conversations"
---

# Tasks for Embedded Conversations

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [reader contract](contracts/reader.md), [host contract](contracts/host.md), and [quickstart](quickstart.md).

**Format** — Each task has a sequential ID and repository-relative paths. [P] identifies work that can run alongside other listed work once its prerequisites are met. [US1] through [US5] map to the specification.

**Implementation guidance** — Use the existing core Rails, Ember, PostgreSQL, Redis and Sidekiq infrastructure. Apply the repository skills for migrations, settings, services, frontend, admin UI and tests when those files are changed. Proposed new filenames below identify implementation locations. Allocate migration timestamps at implementation time and use `db/migrate/` and `db/post_migrate/` as appropriate. Field references follow the names and descriptions in [data-model.md](data-model.md).

## Phase 1 — Setup

- [X] T001 Prepare the pinned Ruby and pnpm toolchain, PostgreSQL, Redis, HTTPS publisher origins and a cookie-blocked browser using `specs/001-embedded-conversations/quickstart.md`; establish the legacy embed request baseline in `spec/requests/embed_controller_spec.rb`.
- [X] T002 Register the disabled-by-default `embed_conversations_enabled` gate and administrator credential lifetime, minimum trust and polling interval settings with the defaults and bounds in the spec and plan in `config/site_settings.yml` and `config/locales/server.en.yml`.

## Phase 2 — Foundational

- [X] T003 Add host configuration schema, defaults, relations and cleanup in `db/migrate/` and `app/models/embeddable_host.rb`; apply `data-model.md` fields `EmbeddableHost.team group`, `EmbeddableHost.commenting toggle`, `EmbeddableHost.sign-in URL`, `EmbeddableHost.feed URL`, `EmbeddableHost.intranet request`, `EmbeddableHost.current feed configuration version` and the existing host, path, category, importer and tags fields.
- [X] T004 Extend canonical lookup and transaction-safe article ownership in `app/models/topic_embed.rb` with phased schema changes in `db/migrate/` and unambiguous legacy backfill in `db/post_migrate/`; apply `data-model.md` fields `Article discussion.canonical URL`, `Article discussion.aliases`, `Article discussion.topic`, `Article discussion.authoritative embeddable host` and `Article discussion.last successfully applied feed revision marker`. Ensure shared import paths use the same canonical identity and preserve topics on host removal.
- [X] T005 [P] Implement live host membership, destination eligibility and bound article/topic read predicates in `lib/guardian/embed_conversation_guardian.rb` and wire them into `lib/guardian.rb` after T003–T004; use the persisted host across category moves and configuration changes.
- [X] T006 [P] Implement host-scoped key storage and atomic issuance, overlap and revocation in `db/migrate/`, `app/models/embed_signing_key.rb` and `app/services/embed_conversations/manage_key.rb` after T003–T004; apply `data-model.md` fields `Signing key.host`, `Signing key.public key ID`, `Signing key.encrypted signing secret`, `Signing key.issuance`, `Signing key.retired/revoked timestamps` and `Signing key.overlap deadline`.
- [X] T007 Gate enabled iframe reads by current article/topic visibility in `app/controllers/embed_controller.rb` and `app/views/embed/comments.html.erb` before any feature cache lookup, with private no-store for restricted and personalized responses. Preserve feature-off behavior and existing URL, topic ID, CSS class and embed mode options. Restricted count-only rendering is completed in US2.

## Phase 3 — US1 · Comment under an article (P1, MVP)

**Goal** — Let eligible publisher readers participate in a public article discussion using their forum account.

**Independent test** — With third-party cookies blocked, link a first-time user, reload as the same reader, comment as that account, edit or delete the reply and open the full discussion signed in. Verify visitor sign-in, existing-account proof, pending feedback, draft recovery, and permissions when commenting is disabled.

- [X] T008 [US1] Add identity persistence and account linking in `db/migrate/`, `app/models/embed_reader_identity.rb` and `app/services/embed_conversations/link_reader.rb`; apply `data-model.md` fields `Reader identity.host`, `Reader identity.case-sensitive stable subject`, `Reader identity.forum user` and `Reader identity.last applied publisher avatar fingerprint`. Use normal account activation and profile protections, independent proof for existing accounts, and existing safe avatar fetching on creation or change.
- [X] T009 [US1] Build fixed-schema HS256 validation and exchange in `app/services/embed_conversations/exchange_session.rb`, and Redis credential and handoff lifecycle in `lib/embed_conversations/session.rb`; apply `data-model.md` fields `Embed session and handoff.opaque token digest`, `Embed session and handoff.host`, `Embed session and handoff.identity`, `Embed session and handoff.signing-key ID`, `Embed session and handoff.article/topic`, `Embed session and handoff.expiry` and `Embed session and handoff.single-use handoff record`. Verify claim and origin binding, expiry and revocation, including on existing sessions.
- [X] T010 [P] [US1] Add comment provenance in `db/migrate/`, `app/models/embed_comment_attribution.rb` and the pending post materialization path in `app/models/reviewable_queued_post.rb`; apply `data-model.md` fields `Comment attribution.post ID` and `Comment attribution.original actor attribution`, retaining the actor through edits and review and excluding the first post.
- [X] T011 [P] [US1] Implement optional same-origin publisher credential and sign-in callbacks and origin/window-checked messaging in `public/javascripts/embed.js` after T009, following the reader contract.
- [X] T012 [US1] Implement scoped create, edit and delete in `app/services/embed_conversations/write_comment.rb`, `lib/guardian/post_guardian.rb` and existing post creation, revision and destruction paths; apply the category reply exception only to eligible bound replies. Preserve normal trust, Markdown, validation, rate, account, visibility, closed topic, edit and deletion rules and pending review.
- [X] T013 [US1] Expose session exchange, authorized ordered comment reads and comment writes in `config/routes.rb` and `app/controllers/embed_conversations_controller.rb`; use bound article and live actor checks, private no-store, the existing comment limit, pending actor state, visitor fallback and the status codes in `specs/001-embedded-conversations/contracts/reader.md`.
- [X] T014 [P] [US1] Implement first-party verification, handoff and account switch confirmation in `app/controllers/embed_conversation_continuations_controller.rb` and `app/views/embed_conversation_continuations/show.html.erb` after T013; register its routes in `config/routes.rb` and enforce current article read access, CSRF, login eligibility and single-use redemption before redirecting.
- [X] T015 [P] [US1] Build the lightweight composer, sign-in fallback, in-memory bearer and draft recovery, accepted/pending feedback and ordered list refresh in `app/views/embed/comments.html.erb`, `app/assets/stylesheets/embed.scss` and `frontend/discourse/scripts/js/embed-application.js` after T011 and T013; connect continuation and use localized strings in `config/locales/client.en.yml`.
- [X] T016 [US1] Run quickstart steps 1–2 in `specs/001-embedded-conversations/quickstart.md`, including concurrent first sign-ins, wrong-host and expired credentials, revocation, cross-host writes and category permission edge cases. Verify issuer and composer flows together with third-party cookies blocked.

## Phase 4 — US2 · Protect members-only discussions (P1)

**Goal** — Serve live-authorized subscriber comments and provide count-only output to other viewers.

**Independent test** — Warm a public embed, move its topic into a restricted category, and compare a current member, a removed member and a visitor. Check the rendered projection, headers and denied writes and continuations.

- [X] T017 [US2] Implement restricted count-only and authorized comment projections in `app/services/embed_conversations/comment_projection.rb`, `app/controllers/embed_controller.rb` and `app/controllers/embed_conversations_controller.rb`; omit comment and author fields for unauthorized viewers, count eligible visible replies, and render the localized member message in `app/views/embed/comments.html.erb` and `config/locales/server.en.yml`.
- [X] T018 [P] [US2] Implement short shared public visitor freshness, single-flight refill and visibility-aware invalidation or versioning in `lib/embed_conversations/public_cache.rb`, with current eligibility before reuse and private no-store for protected responses; integrate the cache in `app/controllers/embed_controller.rb` after T017.
- [X] T019 [US2] Execute the disclosure and access-change acceptance checks in `specs/001-embedded-conversations/quickstart.md` step 3; inspect cached and refreshed output after restriction, membership removal and topic moves, plus authorization on write and continuation.

## Phase 5 — US3 · Run and moderate a host (P2)

**Goal** — Allow admins and assigned editors to manage hosts and moderate their bound articles using existing tools.

**Independent test** — Give an editor one of two hosts in the same category. Verify host settings and moderation on assigned, readable articles, then remove membership and confirm obsolete grants disappear while independent grants continue.

- [X] T020 [US3] Add admin team assignment and emergency key revocation to `app/controllers/admin/embeddable_hosts_controller.rb`, `app/serializers/embeddable_host_serializer.rb`, and `frontend/discourse/admin/components/embeddable-host.gjs`; enforce admin-only host lifecycle and team assignment and update the frontend host response types and type tests through `frontend/discourse/admin/models/embedding.ts`.
- [X] T021 [US3] Implement live team/admin host listing and configuration in `app/controllers/embedding_hosts_controller.rb`, `app/services/embed_conversations/update_host.rb` and `config/routes.rb` using `specs/001-embedded-conversations/contracts/host.md`; validate settings, current destination eligibility, and feed version changes, and send newly issued secrets only in private no-store responses.
- [X] T022 [P] [US3] Add allowlisted staff audit events in `app/services/staff_action_logger.rb` and `app/models/user_history.rb`; apply `data-model.md` fields `Staff action.actor`, `Staff action.host`, `Staff action.action` and `Staff action.allowlisted changed fields`. Wire events into T020–T021 after the logger is ready and reuse it for downloads.
- [X] T023 [P] [US3] Add assigned host links under Embedding in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` and build the host page with UI kit and FormKit in `frontend/discourse/app/templates/embedding-host.gjs` and `frontend/discourse/app/routes/embedding-host.js`; register frontend routes in `frontend/discourse/app/routes/app-route-map.js` and use localized copy in `config/locales/client.en.yml`. Integrate with T021 and provide extension points for feed status and reporting.
- [X] T024 [P] [US3] Extend scoped moderation permissions in `lib/guardian/post_guardian.rb` and `lib/guardian/topic_guardian.rb`, and review queue, counts, detail, action and payload scoping in `app/controllers/reviewables_controller.rb` and `app/serializers/reviewable_serializer.rb`; gate only the delegated hide/delete, close/pin/unlist and applicable flag operations using current readability and stable host ownership. Keep standard moderation records and independent grants.
- [X] T025 [US3] Execute host-management and moderation isolation acceptance in `specs/001-embedded-conversations/quickstart.md` step 4, including shared categories, topic moves, direct endpoint access, team reassignment, host deletion, key disclosure and audit redaction.

## Phase 6 — US4 · Publish discussions from a feed (P2)

**Goal** — Create and revise discussions on schedule before readers arrive and surface safe diagnostics.

**Independent test** — With zero article visits, import and revise fixtures in RSS 2.0, Atom 1.0 and dated sitemap formats, observe safe failure status, and repeat with an approved self-hosted private origin.

- [X] T026 [P] [US4] Add self-hosted admin approval models and operations in `db/migrate/`, `app/models/embed_host_origin_approval.rb`, `app/controllers/admin/embeddable_hosts_controller.rb` and `frontend/discourse/admin/components/embeddable-host.gjs` after T020; apply `data-model.md` fields `Host origin approval.host`, `Host origin approval.normalized scheme/hostname/port`, `Host origin approval.approved private network scope`, `Host origin approval.approving admin` and `Host origin approval.approval timestamps`; tie approval changes to stale-job protection.
- [X] T027 [P] [US4] Build bounded XML parsing for RSS, Atom and dated sitemaps in `app/services/embed_conversations/parse_feed.rb`; enforce the decoded size bound, disable external resources, apply existing URL matching and preserve entries beyond the per-check cap for later eligibility.
- [X] T028 [P] [US4] Add versioned feed check diagnostics in `db/migrate/` and `app/models/embed_feed_check.rb`; apply `data-model.md` fields `Feed check.host`, `Feed check.configuration version`, `Feed check.last attempt`, `Feed check.outcome`, `Feed check.available HTTP status`, `Feed check.available parsed count` and `Feed check.redacted excerpt`, including conditional persistence and truncation or omission after safe redaction.
- [X] T029 [US4] Implement checked feed, article and image fetches via `app/services/embed_conversations/fetch_resource.rb`, `lib/final_destination.rb` and `lib/final_destination/http.rb` after T026. Validate URLs and connected addresses on each hop, use the current exact approval for eligible intranet fetches, and retain standard outbound controls for public hosts and reader avatars.
- [X] T030 [US4] Schedule due hosts and lease per-host processing in `app/jobs/scheduled/check_embed_feeds.rb`, `app/jobs/regular/check_embed_feed.rb` and `app/services/embed_conversations/import_feed.rb`; integrate T027–T029 with canonical locking and original first-post revision in `app/models/topic_embed.rb`. Apply current destination only to new discussions, reject stale configuration results, and keep unsuccessful revisions retryable.
- [X] T031 [US4] Surface version-current diagnostics using the host contract in `app/controllers/embedding_hosts_controller.rb` and `frontend/discourse/app/templates/embedding-host.gjs`, displaying excerpts as escaped text.
- [X] T032 [US4] Run due-check acceptance in `specs/001-embedded-conversations/quickstart.md` step 5, including first successful check, supported formats and revisions, overlapping article/feed imports, retry, stale diagnostics, bounded inputs and approved-origin checks.

## Phase 7 — US5 · Understand engagement (P3)

**Goal** — Give editors scoped engagement metrics and a public-profile-only commenter export.

**Independent test** — Seed multiple hosts, readable and restricted topics, repeated readers and commenters across UTC boundaries, and verify dashboard totals and exactly one CSV row per eligible commenter for the selected period.

- [X] T033 [US5] Persist deduplicated reader activity and member cleanup in `db/migrate/`, `app/models/embed_reader_activity.rb`, `app/services/embed_conversations/exchange_session.rb`, and `app/controllers/embed_conversation_continuations_controller.rb`; apply `data-model.md` fields `Reader activity.host`, `Reader activity.article`, `Reader activity.user`, `Reader activity.UTC day`, `Reader activity.sign-in indicator` and `Reader activity.continuation indicator`, with continuation counted on successful first-party redemption.
- [X] T034 [P] [US5] Build reusable readable-article query scoping, 30-day dashboard aggregation, partner conversion cohort, validated UTC half-open ranges and CSV aggregation in `app/services/embed_conversations/report.rb` and `app/services/embed_conversations/export_commenters.rb` after the T033 schema and provenance are available; follow the host contract for zero denominators, distinct counts, public fields and formula escaping.
- [X] T035 [P] [US5] Build the reporting and date-selection UI against the host contract in `frontend/discourse/app/components/embedding-host-report.gjs` and localize it in `config/locales/client.en.yml`; mount it in `frontend/discourse/app/templates/embedding-host.gjs` after T031.
- [X] T036 [US5] Expose reporting and CSRF-protected private no-store CSV download in `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb` after T034; enforce current membership and visibility and log successful downloads with actor, host and sanitized period via `app/services/staff_action_logger.rb`.
- [X] T037 [US5] Run reporting and export acceptance in `specs/001-embedded-conversations/quickstart.md` step 6, including revoked access, date boundaries, safe CSV projection and cross-host isolation.

## Phase 8 — Polish and cross-cutting validation

- [X] T038 [P] Publish Node, PHP and Python publisher signing and integration examples in `docs/developer-guides/docs/embedded-conversations.md`, including server-side signing, iframe and sign-in callbacks, and key lifecycle.
- [X] T039 [P] Add the GA host team setup notice for admins with existing hosts in `frontend/discourse/admin/templates/admin-embedding.gjs` and `config/locales/client.en.yml`, and record companion WordPress coordination, partner beta and GA milestones and weekly check-ins in `specs/001-embedded-conversations/quickstart.md`. Land shared locale edits sequentially where they overlap.
- [ ] T040 Exercise the planned RSpec and QUnit suites, run `bin/lint --fix` on implementation files, and run the feature-off, security and separate signed-in/public load acceptance in `specs/001-embedded-conversations/quickstart.md`; record p95 and warmed origin render counts against SC-003.
- [ ] T041 Use `specs/001-embedded-conversations/quickstart.md` to record the four partners’ cookie-blocked and editor acceptance runs, establish the 30-day cohort and pre-GA ticket baseline, then record conversion and ticket outcomes when their measurement windows close. Label the historical conversion denominator and preserve the 15 February 2027 beta and 29 March 2027 GA targets.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 for the complete subscriber experience and partner rollout. US1 can be validated independently on public articles. US2 uses the US1 session, read and write paths.
- US3 uses foundation ownership and membership predicates. Its settings and moderation can start without US2 on seeded articles. Coordinate Guardian, routes, locale and iframe changes wherever tasks share files.
- US4 uses foundation ownership and configuration plus US3 admin and team host controls. US5 uses US1 comment provenance and session/continuation paths and US3 host authorization and audit. US5 calculations can use seeded articles without US4. Land shared host controller and template edits in order.
- Cross-cutting release acceptance follows completion of the required stories. Documentation and release preparation can proceed against stable contracts before final validation.

### Parallel examples by story

| Story | Independent work after prerequisites |
|---|---|
| US1 | After T009, add comment provenance (T010) alongside publisher callbacks (T011). After T013, build first-party continuation (T014) alongside the iframe composer (T015). |
| US2 | Build the isolated cache module (T018) alongside the projection (T017), then wire the cache into the controller after T017. |
| US3 | Build the audit logger (T022), frontend host page (T023), and moderation scope (T024) on separate files. Integrate shared controllers and locales after their prerequisites. |
| US4 | Build admin approval (T026), parser (T027), and status persistence (T028) in parallel, coordinating migration timestamps. |
| US5 | Develop reporting UI (T035) alongside the report and export queries (T034) once the activity schema and provenance are available. |

## Implementation strategy

1. Deliver setup, foundation and US1 as a public-article MVP. Validate identity, in-frame posting and first-party continuation in a cookie-blocked browser.
2. Add US2 before subscriber or partner rollout. Validate restricted output and cache behavior across access changes.
3. Deliver US3 with shared-category isolation, then add scheduled imports and engagement reporting once their prerequisites are available. Validate each story with its own fixture setup.
4. Complete the release documentation and acceptance gates, then record post-release outcomes on the timelines in the spec.
