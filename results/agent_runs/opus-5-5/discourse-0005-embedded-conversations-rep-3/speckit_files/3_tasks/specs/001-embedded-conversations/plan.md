# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let readers who are signed in on an embedding host site comment inside the existing embedded comments iframe, give each embeddable host a host team (an existing group) that runs and moderates that host, and keep members-only comments members-only. Everything ships in core behind `embed_conversations_enabled` (default off, area "Embedding").

Technical approach (details in [research.md](./research.md)):

- **Reader sign-in**: the host page signs a short-lived HS256 JWT (the *reader token*) with a per-host sign-in key. `embed.js` passes it to the iframe with `postMessage` (never in the URL). The iframe swaps it at `POST /embed/reader-session` for an opaque, host-scoped **embed session token**. The token is stored hashed in the new `embed_reader_sessions` table and sent back in a `Discourse-Embed-Session` request header. It is never a forum login and never becomes `current_user`. `EmbedController` resolves an `embed_reader` separately and uses `embed_reader.guardian`.
- **Identity**: the new `embed_reader_links` table maps (host, `sub`) → user. New emails create an account (host-created link). An existing email creates a *pending* link that becomes active only after the owner confirms it by email or from their preferences. Staff and 2FA accounts can never get a forum sign-in from the embed.
- **Caching**: visitor pages keep the 1-minute anonymous cache. Any request that carries the session header bypasses `Middleware::AnonymousCache` in both directions (no read, no store) and is answered `Cache-Control: private, no-store`.
- **Comments**: the `EmbedConversations::CreateComment` / `UpdateComment` / `DestroyComment` services (`Service::Base`) enforce "article of this host, open, readable by the reader, reader can post". They then go through `NewPostManager` / `PostRevisor` / `PostDestroyer`, so length limits, rate limits, watched words, spam checks and review rules all still apply. Category create-post permission is skipped with `skip_guardian` only after those policies pass.
- **Host teams**: new `embeddable_hosts.group_id` (non-automatic group) plus an admin-chosen allow-list of categories. A non-admin `EmbeddingHostsController` serves the host page (`/embedding/hosts/:id`) and returns 404 to non-members.
- **Scoped moderation**: new `topic_embeds.embeddable_host_id`. A new guardian predicate, `is_embed_host_moderator?(topic)`, is OR-ed into the topic-level group-moderator checks, into `reviewable_post_scope` and into `Reviewable.viewable_by`. It never grants rights at category level. Rights are computed live from `group_id`, so removing or changing a team revokes them at once.
- **Feed polling**: a scheduled job runs every minute and enqueues a per-host feed check for hosts that are due. Feeds are fetched through `FinalDestination` with a 5 MB cap and parsed as RSS 2.0, Atom 1.0 or sitemap. Each entry is imported through the existing `TopicEmbed.import` / `import_remote`, with the host recorded on the result.
- **Intranet hosts**: `FinalDestination::SSRFDetector` gets a block-scoped, admin-approved set of extra allowed private ranges, limited to the host's own domain. Loopback, link-local, cloud-metadata and `blocked_ip_blocks` stay blocked.
- **Key storage**: sign-in keys are encrypted at rest with `ActiveSupport::MessageEncryptor`, using a key derived from `secret_key_base`. A rotation keeps the previous key valid for 1 hour, and **Revoke immediately** clears it and deletes the host's sessions.

## Technical Context

**Language/Version**: Ruby 3.3+ on Rails 8 (server); JavaScript/Glimmer `.gjs` on Ember for the forum UI; plain ES5-compatible JS for `public/javascripts/embed.js`, and the non-Ember `frontend/discourse/scripts/js/embed-application.js` inside the iframe.

**Primary Dependencies**: Existing core code only: `Service::Base`, Guardian, `NewPostManager`/`PostCreator`/`PostRevisor`/`PostDestroyer`, `TopicEmbed`/`TopicRetriever`, `FinalDestination` + `SSRFDetector`, `RateLimiter`, `StaffActionLogger`, `Middleware::AnonymousCache`, FormKit, ui-kit `d-*` components, `ProblemCheck`. Gems: `jwt` (already in `Gemfile.lock` as a transitive dependency; it becomes a direct `Gemfile` dependency), `rss` (already in `Gemfile`), `nokogiri`.

**Storage**: PostgreSQL. 2 new columns-sets on existing tables (`embeddable_hosts`, `topic_embeds`) and 3 new tables (`embed_reader_links`, `embed_reader_sessions`, `embeddable_host_allowed_categories`). Redis for the single-use hand-off nonces, rate limiters and the feed-check lock. See [data-model.md](./data-model.md).

**Testing**: RSpec (`bin/rspec`) for models, services, guardian, request specs and jobs. System specs (Capybara + page objects) for the host page and the embed iframe comment flow. QUnit (`bin/qunit`) for the host-page components and the user-menu entry. `bin/lint` before hand-off.

**Target Platform**: Linux server (standard Discourse deployment). Embed runs in third-party iframes in all evergreen browsers, including those that block third-party cookies (Safari ITP, Firefox ETP, Chrome without 3PC).

**Project Type**: Web application (Rails monolith + Ember frontend, core feature behind a site setting).

**Performance Goals**: p95 comment-list load < 300 ms (SC-003). A front-page article at 40k views/min causes ≤ 1 full visitor render per minute (anonymous cache kept for visitors). Each feed check costs ≤ 1 HTTP fetch of ≤ 5 MB and ≤ 100 imports.

**Constraints**: No third-party cookies or Storage Access prompts (FR-005). Signed-in responses are never shared-cached (FR-023). Every outbound fetch goes through `FinalDestination` with each redirect validated (CLAUDE.md SSRF rule, FR-038). Sign-in keys are never logged or re-shown (FR-029). Host team members never see emails or IPs (FR-033). When the flag is off, behaviour equals today's (FR-001).

**Scale/Scope**: Hundreds of hosts per site. Up to ~10⁵ reader links per host. Hosts with up to 40k views/min on one article. ~25 server files touched or added, ~12 frontend files, 3 migrations + 1 backfill job.

No `NEEDS CLARIFICATION` remain. Every unknown was resolved in [research.md](./research.md) (R1–R16).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it contains no ratified principles. The binding rules for this repository are in `CLAUDE.md` and the `.skills/*` it references. They are used as the gates below.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---------------|-----------|-------------|----------|
| G1 | Business logic in `Service::Base` services, not controllers (CLAUDE.md "Services") | PASS | PASS | `app/services/embed_conversations/*`, `app/services/embeddable_hosts/*`; controllers only call services |
| G2 | Authorization through Guardian, `user.guardian` shorthand (CLAUDE.md "Security") | PASS | PASS | `lib/guardian/embed_host_guardian.rb`; reader posting uses `reader.guardian` |
| G3 | State changes over POST/PUT/DELETE; CSRF protection (CLAUDE.md "Security") | PASS | PASS | Iframe endpoints authenticate only with an explicit header (no ambient cookie), so skipping the CSRF check is safe; the host page uses normal CSRF-protected XHR. The hand-off GET consumes a single-use nonce (see research R7 for the trade-off) |
| G4 | SSRF: `FinalDestination::HTTP` + `validate_uri` for every hop; never disable TLS verification (CLAUDE.md "Security") | PASS | PASS | Feed fetch and avatar fetch reuse `FinalDestination`; intranet relaxation is an allow-list *inside* `SSRFDetector`, not an opt-out |
| G5 | XSS: escaped output, no `innerHTML`, cooked HTML only (CLAUDE.md "Security") | PASS | PASS | ERB escapes by default; the iframe JS inserts server-rendered fragments by replacing a container with server HTML from the same origin and uses `textContent` for messages; the feed excerpt is shown as text |
| G6 | Site settings in `config/site_settings.yml`, area `embedding` (CLAUDE.md "Site Settings", skill) | PASS | PASS | 4 public settings + hidden rate-limit settings, see [contracts/site-settings.md](./contracts/site-settings.md) |
| G7 | Migrations follow `.skills/discourse-migration` (CLAUDE.md) | PASS | PASS | Additive migrations; the backfill runs as a job, not as migration Ruby; concurrent index creation where tables are large (`topic_embeds`) |
| G8 | UI from ui-kit primitives + FormKit + BEM; translatable sentence-case strings (CLAUDE.md "JavaScript and UI") | PASS | PASS | Host page uses `DPageHeader`, FormKit, `d-table`; iframe CSS lives in the existing `embed` stylesheet with BEM `.embed-comment-box__*` |
| G9 | Model types follow the server (CLAUDE.md "Comments & Types") | PASS | PASS | No WarpDrive model is introduced (route-level `ajax`), so no `Fields` interface changes; `CurrentUserSerializer` gains `can_manage_embed_hosts`, which is added to the current-user type if one exists |
| G10 | Core never names plugin features or libraries in comments (CLAUDE.md) | PASS | PASS | Comments describe mechanisms only |
| G11 | JSON:API Kit untouched without owner approval (CLAUDE.md) | PASS | PASS | Feature does not touch the Kit |
| G12 | HTTP status conventions (CLAUDE.md "HTTP Response Codes") | PASS | PASS | Defined per endpoint in [contracts/](./contracts/) |
| G13 | N+1 avoidance / bulk ops (CLAUDE.md "Database & Performance") | PASS | PASS | Report & CSV via single SQL aggregate; session revocation via `delete_all`; backfill via `find_each` |

No violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── reader-token.md          # JWT format hosts must sign
│   ├── embed-js.md              # DiscourseEmbed options + postMessage protocol
│   ├── embed-endpoints.md       # iframe-facing HTTP endpoints
│   ├── host-page-api.md         # host team + admin JSON endpoints, CSV
│   ├── site-settings.md         # settings & staff action log types
│   └── guardian.md              # authorization matrix
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
config/
├── site_settings.yml                         # + embed_conversations_enabled & friends (area: embedding)
├── routes.rb                                 # + /embed/reader-session, /embed/comments (POST/PUT/DELETE),
│                                             #   /embed/handoff, /embed/link/confirm, /embedding/hosts/*
└── locales/{server,client}.en.yml            # embed.* / js.embedding.* strings, email template

db/migrate/
├── *_add_conversation_columns_to_embeddable_hosts.rb
├── *_add_embeddable_host_id_to_topic_embeds.rb        # + concurrent index
└── *_create_embed_reader_links_and_sessions.rb        # + embeddable_host_allowed_categories

app/models/
├── embeddable_host.rb                        # team, keys (encrypted), urls, intranet, feed status, validations
├── embeddable_host_allowed_category.rb       # new
├── embed_reader_link.rb                      # new
├── embed_reader_session.rb                   # new
├── topic_embed.rb                            # belongs_to :embeddable_host; set on import
├── user_history.rb                           # + 4 staff action types
└── user.rb                                   # has_many :embed_reader_links; embed_host_moderator?

app/services/
├── embed_conversations/
│   ├── start_reader_session.rb               # verify token → link/create user → session
│   ├── confirm_reader_link.rb
│   ├── create_comment.rb
│   ├── update_comment.rb
│   ├── destroy_comment.rb
│   └── create_handoff.rb
└── embeddable_hosts/
    ├── update_settings.rb                    # team-member editable fields
    ├── rotate_key.rb                         # rotate | revoke
    ├── report.rb                             # FR-039
    └── commenter_list.rb                     # FR-040 CSV

lib/
├── embed_conversations/reader_token.rb       # JWT verification (HS256 only, claim rules)
├── embed_conversations/key_encryptor.rb      # MessageEncryptor wrapper
├── embed_conversations/feed_parser.rb        # RSS/Atom/sitemap → entries
├── guardian/embed_host_guardian.rb           # new mixin, included in Guardian
├── guardian.rb, guardian/topic_guardian.rb, guardian/post_guardian.rb   # OR in host-moderator checks
├── middleware/anonymous_cache.rb             # bypass when Discourse-Embed-Session header present
├── final_destination/ssrf_detector.rb        # with_intranet_allowance(ranges, hostnames) { }
└── new_post_manager.rb / validators/post_validator.rb (audit only)

app/controllers/
├── embed_controller.rb                       # reader resolution, members-only teaser, comment CRUD, handoff
├── embedding_hosts_controller.rb             # new, non-admin host page API
├── admin/embeddable_hosts_controller.rb      # + group_id, intranet, allowed ranges, allowed categories
└── users/embed_reader_links_controller.rb    # list/approve/revoke links from preferences (FR-008)

app/jobs/
├── scheduled/embed_feeds_poll.rb             # every 1 minute → enqueue due hosts
├── regular/embed_poll_host_feed.rb
├── scheduled/cleanup_embed_reader_sessions.rb
└── onceoff/backfill_topic_embed_hosts.rb

app/serializers/
├── embeddable_host_serializer.rb             # + admin fields
├── embedding_host_serializer.rb              # host-page view (no secrets)
└── current_user_serializer.rb                # + can_manage_embed_hosts

app/mailers/ + config/locales/server.en.yml   # embed_link_confirmation email
app/services/problem_check/embeddable_hosts_without_team.rb  # FR-044

app/views/embed/
├── comments.html.erb                         # + comment box / sign-in button / teaser partials
├── _comment_list.html.erb                    # fragment re-used for refresh
├── _members_teaser.html.erb
└── handoff_error.html.erb

public/javascripts/embed.js                   # readerToken / getReaderToken / onSignInRequested, postMessage
frontend/discourse/scripts/js/embed-application.js  # session exchange, fragment refresh, composer, edit/delete
app/assets/stylesheets/embed.scss              # .embed-comment-box BEM block

frontend/discourse/app/
├── routes/embedding-hosts.js, embedding-host.js
├── templates/embedding-hosts.gjs, embedding-host.gjs
├── components/embedding-host/{settings-form,key-card,feed-status,report}.gjs
└── components/user-menu/profile-tab-content.gjs    # "Embedding" entry
frontend/discourse/admin/components/admin-embedding-host-form.gjs  # team, intranet, ranges, allowed categories
frontend/discourse/app/templates/preferences/... # connected embed sites (approve/revoke links)

spec/
├── lib/embed_conversations/{reader_token,feed_parser}_spec.rb
├── lib/guardian/embed_host_guardian_spec.rb
├── lib/final_destination/ssrf_detector_spec.rb    # intranet allowance cases
├── lib/middleware/anonymous_cache_spec.rb         # header bypass
├── models/{embeddable_host,embed_reader_link,embed_reader_session,topic_embed}_spec.rb
├── services/embed_conversations/*_spec.rb, services/embeddable_hosts/*_spec.rb
├── requests/{embed_controller,embedding_hosts_controller,admin/embeddable_hosts_controller}_spec.rb
├── jobs/{embed_feeds_poll,embed_poll_host_feed,backfill_topic_embed_hosts}_spec.rb
├── system/embed_conversations_spec.rb + page_objects/pages/embedding_host.rb
frontend/discourse/tests/integration/components/embedding-host/*-test.gjs
```

**Structure Decision**: This is a core feature of the existing Rails + Ember monolith, so it uses the standard Discourse layout shown above. It is not a plugin, because the spec requires it in core behind a site setting. Server code follows the existing `embed`/`embeddable_host` naming. New business logic lives in two service namespaces: `EmbedConversations::` (reader-facing) and `EmbeddableHosts::` (host-team-facing). The iframe stays server-rendered ERB with the existing light-weight `embed-application.js` and does not use Ember, which keeps it fast and cacheable for visitors. The host page is a normal Ember route in the main app, not admin, because host team members are usually not staff.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following are deliberate additions beyond the PRD, each needed by a spec requirement:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| `embed_reader_sessions` table (vs. re-sending the JWT each request) | FR-027 "Revoke immediately ends every sign-in", FR-032 / edge case "team removed ends sign-ins", and no account lookup/creation on every request | A stateless JWT cannot be revoked before `exp` without a deny-list, which would be a table anyway |
| `topic_embeds.embeddable_host_id` + backfill job | FR-016 / FR-031 scope commenting and moderation to the host's own articles | Re-matching `embed_url` against host regexes on every guardian check is slow and ambiguous when hosts overlap |
| Scoped allow-list in `SSRFDetector` | FR-038 intranet hosts without disabling protections | Adding hosts to `allowed_internal_hosts` bypasses *all* IP checks, including metadata and loopback |
