---
description: "Implementation tasks for Embedded Conversations"
---

# Tasks — Embedded Conversations

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [reader contract](contracts/reader.md), [host operations contract](contracts/host-operations.md), and [quickstart](quickstart.md).

**Conventions** — Paths are repository-relative except links to design artifacts. New file names are proposed implementation targets. [P] identifies tasks that can proceed independently of other tasks in the indicated batch. Acceptance checks follow the specification and quickstart. The unfilled constitution leaves AGENTS.md as the repository guidance.

## Phase 1 — Setup

- [ ] T001 Prepare the existing Core development stack and separate HTTPS publisher origin using `Gemfile`, `pnpm-lock.yaml`, and `specs/001-embedded-conversations/quickstart.md`.

## Phase 2 — Foundation

- [X] T002 [P] Add the admin-only feature gate, reader credential lifetime, minimum trust and feed interval settings with defaults, bounds and descriptions from the spec in `config/site_settings.yml` and `config/locales/server.en.yml`.
- [ ] T003 [P] Add the default-off host commenting setting and durable article ownership schema in `db/migrate/20261209000001_add_embedded_conversation_ownership.rb` and `app/models/embeddable_host.rb`. Apply [data-model.md](data-model.md) to `EmbeddableHost.commenting flag`, `Article discussion.topic FK` and `Article discussion.nullable durable host owner`.
- [ ] T004 Centralize normalized article and alias resolution, transactional ownership claims, and conservative legacy attribution in `app/models/topic_embed.rb` and `app/models/topic_embed_alias.rb`. Preserve discussions and reserve their identities after host deletion. Apply [data-model.md](data-model.md) to `Article discussion.canonical URL key` and `Article discussion.nullable durable host owner`.

## Phase 3 — US1 Comment under an article with a host account (P1)

**Goal** — Let publisher readers participate and continue into the forum with their existing or newly linked identity.

**Independent test** — On a public article with third-party cookies blocked, link an existing reader and create a new one, post and refresh in order, edit and delete within ordinary limits, and open the full discussion as the same user. Confirm visitor sign-in and legacy behavior with the flag off.

- [ ] T005 [P] [US1] Implement encrypted host keys, atomic rotation and expiry cleanup in `app/models/embedded_conversation_signing_key.rb` and `db/migrate/20261209000002_create_embedded_conversation_signing_keys.rb`. Apply [data-model.md](data-model.md) to `Signing key.Host FK`, `Signing key.public key identifier`, `Signing key.encrypted symmetric secret`, `Signing key.creation` and `Signing key.optional grace expiry`.
- [ ] T006 [P] [US1] Add durable reader links with database uniqueness, deletion handling and privileged verification provenance in `app/models/embedded_conversation_reader_link.rb` and `db/migrate/20261209000003_create_embedded_conversation_reader_links.rb`. Apply [data-model.md](data-model.md) to `Host reader link.Host FK`, `Host reader link.case-sensitive stable reader ID`, `Host reader link.user FK`, `Host reader link.last applied avatar source fingerprint` and `Host reader link.privileged-link verification provenance`.
- [ ] T007 [US1] Implement contract JWT verification, transaction-safe eligible account reuse or creation, prior reverified privileged linking and stale-safe public avatar import in `app/services/embedded_conversations/exchange.rb`, `app/controllers/session_controller.rb` and `app/jobs/regular/import_embedded_reader_avatar.rb`.
- [X] T008 [US1] Implement Redis bearer and one-use continuation grants with live eligibility checks in `lib/embedded_conversations/grants.rb`. Apply [data-model.md](data-model.md) to `Embed session and continuation grant.digest of opaque token`, `Embed session and continuation grant.host`, `Embed session and continuation grant.reader link and user IDs`, `Embed session and continuation grant.expiry`, `Embed session and continuation grant.article` and `Embed session and continuation grant.short redemption deadline`.
- [ ] T009 [US1] Persist embedded reply provenance and use Guardian and ordinary post creation, edit and deletion paths with a narrowly scoped reply exception in `db/migrate/20261209000004_add_embedded_reply_provenance.rb`, `app/models/post.rb`, `lib/guardian/post_guardian.rb` and `app/services/embedded_conversations/write_comment.rb`. Apply [data-model.md](data-model.md) to `Comment.author`, `Comment.topic` and `Comment.optional embedded reply provenance tied to article/host`. Check flag, current account, article read access, trust, topic state and commenting before granting new replies.
- [ ] T010 [US1] Wire the reader contract routes, post-ordered scoped responses, status codes, no-store headers and explicit top-level continuation login in `config/routes.rb` and `app/controllers/embedded_conversations_controller.rb`. Require server-bound article and host context and redact credentials from request logs in `config/initializers/filter_parameter_logging.rb`.
- [ ] T011 [US1] Implement the origin-bound readiness handshake, callback precedence, Markdown composer and comment refresh and continuation UI in `public/javascripts/embed.js`, `app/views/layouts/embed.html.erb`, `app/views/embed/comments.html.erb` and `config/locales/server.en.yml`. Preserve legacy options and flag-off output. Provide an administrator-only configuration path for MVP credentials and host opt-in in `app/controllers/admin/embedding_controller.rb` and `frontend/discourse/admin/components/admin-embedding-host-form.gjs`.

## Phase 4 — US2 Protect members-only conversations (P1)

**Goal** — Preserve topic confidentiality and grant eligible subscribers the embed-only reply exception.

**Independent test** — Open a restricted article as a subscriber, nonmember and visitor. Verify count-only output for unauthorized readers, live membership changes, direct write enforcement, and subscriber replies in a reply-restricted category.

- [ ] T012 [P] [US2] Implement the cacheable anonymous shell and coalesced one-minute regeneration across workers in `app/controllers/embed_controller.rb` and `app/views/embed/comments.html.erb`. Render public comments or the restricted count and teaser using anonymous permissions.
- [ ] T013 [P] [US2] Extend scoped reader list, mutation and continuation authorization in `app/controllers/embedded_conversations_controller.rb` and `app/services/embedded_conversations/write_comment.rb` for restricted articles. Recheck live read access and bound article scope and omit all per-comment fields for count-only responses.
- [ ] T014 [US2] Connect restricted reader hydration and teaser state in `app/views/layouts/embed.html.erb`. Keep personalized content in private no-store responses and verify flag-off and concurrent-reader isolation using `specs/001-embedded-conversations/quickstart.md`.

## Phase 5 — US3 Run a host without administrator intervention (P2)

**Goal** — Delegate daily host settings while retaining admin control over provisioning and team assignment.

**Independent test** — Exercise administration and scoped management with an admin, editor and unrelated user. Verify category eligibility, one-time key disclosure, rotation grace and destination selection for future imports.

- [ ] T015 [P] [US3] Add optional group assignment, live host authorization and group-deletion cleanup in `db/migrate/20261209000005_add_embeddable_host_team_groups.rb`, `app/models/embeddable_host.rb` and `lib/guardian/embeddable_host_guardian.rb`. Apply [data-model.md](data-model.md) to `EmbeddableHost.optional team group` and `EmbeddableHost.destination category`.
- [ ] T016 [P] [US3] Add host settings storage and sign-in URL handling in `db/migrate/20261209000006_add_embeddable_host_settings.rb` and `app/services/embedded_conversations/host_settings.rb`. Apply [data-model.md](data-model.md) to `EmbeddableHost.sign-in URL`, `EmbeddableHost.feed URL` and `EmbeddableHost.intranet flag`.
- [ ] T017 [US3] Implement scoped index, show, updates and key creation with normal forum CSRF, server-side category eligibility and safe responses in `config/routes.rb` and `app/controllers/embedding/hosts_controller.rb`. Preserve admin-only provisioning and assignment in `app/controllers/admin/embedding_controller.rb`.
- [ ] T018 [P] [US3] Record actor, host and safe changed field names for assignment, key and settings actions through `app/services/staff_action_logger.rb`. Apply [data-model.md](data-model.md) to `Staff and review history.actor`, `Staff and review history.target`, `Staff and review history.action records`, `Staff and review history.host context` and `Staff and review history.changed field names`.
- [ ] T019 [US3] Build the signed-in Embedding menu item, host index and FormKit settings in `frontend/discourse/app/components/user-menu.gjs`, `frontend/discourse/app/templates/embedding/hosts/index.gjs` and `frontend/discourse/app/templates/embedding/hosts/show.gjs`. Extend the admin form in `frontend/discourse/admin/components/admin-embedding-host-form.gjs` and update corresponding model fields and type assertions for changed payloads.

## Phase 6 — US4 Moderate a host's conversations (P2)

**Goal** — Give current host teams ordinary moderation actions within their own discussions.

**Independent test** — Flag comments on two hosts and an ordinary topic in one category. Resolve only the team's flags, exercise topic tools, remove delegation, and verify ordinary independent moderator privileges and audit attribution.

- [ ] T020 [US4] Add the shared topic-to-host moderation predicate and matching review scope using live membership and read checks in `lib/guardian/topic_guardian.rb` and `app/models/reviewable.rb`.
- [ ] T021 [P] [US4] Apply the scoped predicate to review list, counts, detail and resolution in `app/controllers/reviewables_controller.rb` and `app/models/reviewable_flagged_post.rb`. Preserve independent moderation access and log the acting member and host in review history.
- [ ] T022 [P] [US4] Apply the scoped predicate to hide, delete, close, pin and unlist paths and expose corresponding capabilities in `app/controllers/posts_controller.rb`, `app/controllers/topics_controller.rb` and `app/serializers/topic_view_serializer.rb`. Update changed frontend model types and type assertions. Record moderation through `app/services/staff_action_logger.rb` after T021 to coordinate audit call sites. Keep reader-facing notices attributed to the moderators.

## Phase 7 — US5 Open conversations when articles publish (P2)

**Goal** — Import new articles and refresh existing discussions through scheduled public or approved intranet feeds.

**Independent test** — Publish and revise test entries in RSS, Atom and sitemap feeds. Verify scheduled creation, same-topic refresh, duplicate suppression, private asset approval and bounded failure diagnostics.

- [ ] T023 [P] [US5] Add due-host scheduling, per-host overlap protection and last-check persistence in `app/jobs/scheduled/check_embeddable_host_feeds.rb`, `app/models/embedded_feed_check.rb` and `db/migrate/20261209000007_create_embedded_feed_checks.rb`. Apply [data-model.md](data-model.md) to `EmbeddableHost.scheduler state`, `Feed check.Host`, `Feed check.attempted time`, `Feed check.outcome`, `Feed check.optional HTTP status`, `Feed check.matching entry count`, `Feed check.bounded sanitized diagnostic` and `Feed check.next due time`.
- [ ] T024 [P] [US5] Implement bounded feed parsing with external entities and network resolution disabled in `lib/embedded_conversations/feed_parser.rb`. Apply the host operations contract format, byte and per-check article limits, and reject off-host entries.
- [ ] T025 [P] [US5] Add admin-managed self-hosted private destination approvals and require current approval when executing feed, article and deferred image retrieval in `app/models/embedded_private_destination.rb`, `db/migrate/20261209000008_create_embedded_private_destinations.rb`, `app/controllers/admin/embedding_controller.rb`, `lib/final_destination.rb` and `lib/final_destination/embedded_host_policy.rb`. Preserve TLS verification and enforce the approved scope throughout retrieval. Apply [data-model.md](data-model.md) to `Private destination approval.Host FK`, `Private destination approval.exact scheme/hostname/port` and `Private destination approval.allowed private address ranges`.
- [ ] T026 [US5] Integrate bounded retrieval, per-item retry and existing topic import and opener refresh in `app/jobs/regular/check_embeddable_host_feed.rb`, `app/jobs/regular/retrieve_topic.rb`, `app/models/topic_embed.rb` and `db/migrate/20261209000009_add_topic_embed_feed_markers.rb`. Share identity and locking with visit-triggered import and carry current scope into asynchronous asset retrieval. Apply [data-model.md](data-model.md) to `Article discussion.feed marker` and `Article discussion.optional content fingerprint`.
- [ ] T027 [US5] Display safe last-attempt status and diagnostic summaries and wire the approved intranet toggle in `app/controllers/embedding/hosts_controller.rb` and `frontend/discourse/app/templates/embedding/hosts/show.gjs`.

## Phase 8 — US6 Understand participation without exposing contact data (P3)

**Goal** — Provide host-scoped readership and comment reporting plus a public-fields export.

**Independent test** — Seed several hosts and site-local dates. Verify article counts, the 30-day distinct count, successful continuation share and one eligible CSV row per user. Check privacy, audit and direct download access.

- [ ] T028 [P] [US6] Store indexed, deduplicated reader and successful redemption observations with the eligible commenting cohort in `db/migrate/20261209000010_create_embedded_participation_observations.rb` and `app/models/embedded_participation_observation.rb`. Apply [data-model.md](data-model.md) to `Participation observations.Host`, `Participation observations.forum user`, `Participation observations.event kind`, `Participation observations.article when applicable`, `Participation observations.site day` and `Participation observations.event time`.
- [ ] T029 [US6] Wire reader and redeemed-continuation observations in `app/controllers/embedded_conversations_controller.rb` and derive eligible visible reply counts, distinct commenters, conversion and continuation rates with site-local half-open dates in `app/services/embedded_conversations/participation_report.rb`.
- [ ] T030 [P] [US6] Implement the contract's public-field CSV projection and formula escaping in `app/services/embedded_conversations/commenter_csv.rb`. Use the report interface defined for T029.
- [ ] T031 [US6] Add host metrics display and the period-filtered CSV download with current authorization, no-store, and host and period audit in `config/routes.rb`, `app/controllers/embedding/hosts_controller.rb`, `frontend/discourse/app/templates/embedding/hosts/show.gjs` and `app/services/staff_action_logger.rb`.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T032 [P] Document publisher signing and integration with Node, PHP and Python, expiry and rotation, callback setup and blocked-cookie continuation in `docs/developer-guides/docs/03-code-internals/embedded-conversations.md`.
- [ ] T033 [P] Add the GA admin notice for sites with existing embeddable hosts through `app/controllers/admin/embedding_controller.rb`, `frontend/discourse/admin/templates/admin-embedding/index.gjs` and `config/locales/client.en.yml`.
- [ ] T034 Run the acceptance matrix, existing regressions and load scenarios in `specs/001-embedded-conversations/quickstart.md`. Verify the 300 ms p95 target and coalescing at 40,000 views per minute, the default 15-minute import target, and zero unauthorized disclosures or writes. Run `bin/lint --fix` on changed implementation files and record results with the quickstart validation.
- [ ] T035 Record and execute release milestones in `specs/001-embedded-conversations/release-validation.md`. Schedule the four-partner beta for 15 February 2027 with Northwind and weekly calls, validate SC-004 and SC-005 per partner and track SC-001 against the 8% cohort target. Target Discourse 3.7 GA on 29 March 2027, coordinate the optional WordPress companion with its maintainers, and compare the specified support-ticket quarters against the SC-002 target.

## Dependencies and execution order

- Setup → foundation → US1 → US2. US2 extends the reader flow. Complete both P1 stories before enabling the feature for hosts with restricted discussions.
- US3 can begin after the US1 key and host foundations. US4 depends on US3 team authorization and durable article ownership. US5 depends on US3 settings and the shared article ownership path. US4 and US5 can proceed concurrently once those prerequisites are ready.
- US6 depends on reader events, comment provenance and US3 authorization. Its persistence and query work can proceed while moderation and feed work continue. Coordinate shared controller, template and audit edits before integration.
- Polish and full quickstart validation follow the relevant integrations. The post-GA support outcome is measured after the specified quarter closes.

### Parallel execution examples

| Story | Work that can run concurrently |
| --- | --- |
| US1 | T005 key persistence and T006 reader-link persistence |
| US2 | T012 anonymous cache and T013 authenticated authorization after US1 |
| US3 | T015 group authorization and T016 settings storage, with host model integration in T017 |
| US4 | After T020, T021 review endpoints and the topic and post capability portion of T022, then integrate audit call sites |
| US5 | T023 scheduling, T024 parsing and T025 destination approvals before T026 |
| US6 | T028 observation storage and T030 CSV projection after agreeing on the report interface |

## Implementation strategy

Deliver Setup, Foundation and US1 first for a public-article MVP behind the default-off gate. Validate reader linking, inline comments and same-account forum continuation with third-party cookies blocked. Add US2 before restricted-article rollout, then deliver scoped management, moderation, feed publishing and reporting. Use each story's independent check before moving to partner validation.
