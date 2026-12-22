# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature turns Discourse's read-only embedded comments into a place where readers take part. It ships in core behind `embed_conversations_enabled` (off by default).

**Reader identity**: host pages hand the embed an **ES256-signed reader token**.
- The host team generates the private key. The forum stores only the public key.
- The token travels by `postMessage`, never in a URL.
- It is exchanged for a stateless, header-borne **embed session** that only the `/embed/reader/*` endpoints accept.
- Accounts are created for new emails. Existing accounts are linked only after the owner proves ownership (one-time code, or first-party sign-in). Staff accounts are always refused (D1).

**Commenting**: comments go through `NewPostManager`, using a `ReaderGuardian` subclass that waives only the category post-create check, and only for articles of the token's host (D2).

**Caching**: the visitor view keeps the one-minute anonymous cache. Members-only articles show a count-only teaser. Reader views are `no-store` and bypass the anonymous cache (D3).

**Host teams**: a group named by an admin manages a non-admin host page at `/embedding/hosts/:id`. The page covers keys, commenting, sign-in and feed URLs, category choice from an admin-approved list (D6), feed status, a 30-day activity report, a privacy-safe commenter CSV (D5) and "End all reader sessions".

**Moderation**: teams moderate through host-managed `category_moderation_groups` rows. A sync keeps them in step and never touches hand-made grants.

**Feeds**: a scheduled poller imports RSS, Atom and sitemap entries through the existing `TopicEmbed` import. Fetches use `FinalDestination`, extended with an admin-only, per-host allow-list of private ranges and a never-allowed list (loopback, link-local, metadata) (D4).

**Continue handoff**: "Open full discussion" uses a single-use, 2-minute, topic-bound handoff redeemed in a first-party tab with one confirmation click (D7).

All decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby (version pinned in `.ruby-version` / Gemfile) on Rails (as in `Gemfile.lock`). JavaScript/TypeScript with Ember (Glimmer `.gjs`/`.gts`) for the Ember app. Vanilla ES for `public/javascripts/embed.js` and `frontend/discourse/scripts/js/embed-application.js`. ERB for embed views.

**Primary Dependencies**:
- Existing gems: `jwt` 3.3.1 (ES256), `rss` (already in Gemfile), Nokogiri, `ActiveSupport::MessageVerifier`.
- Discourse internals: `FinalDestination`/`SSRFDetector`, `NewPostManager`/`PostCreator`/`PostRevisor`/`PostDestroyer`, `Guardian`, `CategoryModerationGroup`, `EmailLoginCode`, `StaffActionLogger`, `ProblemCheck`, `Service::Base`, FormKit and ui-kit `d-*` components.

**No new gems or npm packages.**

**Storage**:
- PostgreSQL: columns on `embeddable_hosts`, `topic_embeds` and `category_moderation_groups`; new tables `embeddable_host_approved_categories` and `embed_reader_links`.
- Redis: continue handoffs, connect grants, poll locks, rate limits, activity cache.

**Testing**:
- RSpec: model, service, request, job and system specs with page objects, via `bin/rspec`.
- QUnit, via `bin/qunit`.
- `bin/lint`.

**Target Platform**: Linux server (Discourse standard deployment). Embed must work in current Safari, Firefox, Chrome and Edge with third-party cookies blocked (SC-002).

**Project Type**: Web application, the existing Discourse monolith (Rails backend + Ember frontend, plus a lightweight server-rendered embed).

**Performance Goals**:
- Visitor comment views stay on the anonymous cache: at most 1 render per article per minute at 40k views/min (SC-003).
- p95 < 300 ms for comment views, including identified readers. A reader request costs roughly one `TopicView` plus a link lookup by unique index.

**Constraints**:
- No token in URLs.
- No cookies in the iframe.
- Reader sessions never act as forum sessions.
- No private data to team members.
- SSRF protections cannot be weakened by non-admins.
- With the setting off, behaviour is identical to today.

**Scale/Scope**:
- Server: ~6 new endpoints for readers, ~7 for the host page, 2 first-party pages, 2 jobs, 2 migrations + 1 post-migration, ~6 services.
- UI: 1 new Ember route with ~4 components, admin form extensions, embed view partials.
- Volume is sized for design partners with up to ~40k views/min on hot articles and thousands of hosts' readers.

No `NEEDS CLARIFICATION` items remain. All were resolved in [research.md](./research.md) (R-1 to R-22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no ratified principles. The gates below come from the project's binding instructions in `CLAUDE.md` and the spec's own non-negotiables (D1–D7). Each gate was evaluated before Phase 0 and re-evaluated after Phase 1.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Business logic in `Service::Base` services, not controllers (CLAUDE.md "Services") | Pass | Pass | `EmbedConversations::*` and `EmbeddingHost::*` services; controllers only call services |
| G2 | Authorization via Guardian; `user.guardian`; POST/PUT/DELETE for state changes; CSRF (CLAUDE.md "Security") | Pass | Pass | `can_manage_embeddable_host?`, `ReaderGuardian`. All mutations are non-GET. First-party pages use CSRF. Reader API is bearer-header only (no cookies), so CSRF does not apply (R-3) |
| G3 | Outbound fetches through `FinalDestination`, validating every hop; never disable TLS verification (CLAUDE.md "TLS", "SSRF") | Pass | Pass | Feed and article fetches use `FinalDestination` + `FinalDestination::HTTP`. The intranet extension only *narrows* an opt-in exception and adds a never-allowed list (R-16) |
| G4 | XSS: escaped output, no `innerHTML` of untrusted data (CLAUDE.md "Security") | Pass | Pass | Fragments are server-rendered ERB with escaping. The iframe swaps a server-produced fragment from the same origin. Feed excerpts are rendered escaped (`{{}}`) |
| G5 | Strings translatable, Sentence case (CLAUDE.md "JavaScript and UI") | Pass | Pass | `server.en.yml` `embed.reader.*`, `embedding_host.*`; `client.en.yml` `js.embedding_host.*`, `js.admin.embedding.*` |
| G6 | UI from ui-kit primitives; FormKit for forms; BEM CSS; no empty backing classes | Pass | Pass | Host page form uses FormKit. Tables use `d-table`. Classes are `.embedding-host__*` |
| G7 | Site settings conventions (`config/site_settings.yml`, area `embedding`) | Pass | Pass | R-18 |
| G8 | Migration conventions (`discourse-migration` skill) | Pass | Pass | Additive columns with defaults. The backfill job is enqueued from `db/post_migrate` |
| G9 | Model types follow the server (CLAUDE.md "Comments & Types") | Pass | Pass | `CurrentUser` `embeddable_hosts_managed`, admin `embeddable-host` model and new team host model `Fields` + type tests in the same change |
| G10 | DB performance: `includes`, `exists?`, batched backfill, indexes | Pass | Pass | Unique index on `(embeddable_host_id, sub)`, `topic_embeds(embeddable_host_id, topic_id)`, `find_each`/`in_batches` backfill, `exists?` for the warning check |
| G11 | No change to JSON:API Kit paths without owner approval (CLAUDE.md "JSON:API Kit") | Pass | Pass | Not used (R-22) |
| G12 | Core comments/docs don't name plugins or specific libraries (CLAUDE.md) | Pass | Pass | Feed polling is a new core implementation. No plugin references |
| G13 | Spec non-negotiables D1–D7 are not reintroduced (spec checklist note) | Pass | Pass | D1→R-4/R-5, D2→R-7, D3→R-9, D4→R-16, D5→R-14, D6→R-13, D7→R-6 |
| G14 | HTTP codes per CLAUDE.md (204 for no-body actions, 200 with data) | Pass | Pass | `end-sessions`, `poll-feed` and `link/code` return 204. Key generation returns 200 with the key |

**Result**: All gates pass, so there are no violations and Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── reader-token.md      # JWT format for publishers
│   ├── embed-script.md      # DiscourseEmbed options + postMessage protocol
│   ├── embed-reader-api.md  # /embed/reader/*, /embed/connect, /embed/continue
│   └── host-page-api.md     # /embedding/hosts/* and admin host API extensions
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
config/
├── site_settings.yml                       # + embed_conversations_enabled, embed_reader_token_max_age_hours,
│                                           #   embed_feed_poll_minutes, embed_comment_box_min_trust_level
├── routes.rb                               # + /embed/reader/*, /embed/connect/:grant, /embed/continue/:token,
│                                           #   /embedding/hosts(/:id)(/key|end-sessions|poll-feed|commenters)
├── locales/server.en.yml                   # + embed.reader.*, embedding_host.*, staff_action_logs, email template
└── locales/client.en.yml                   # + js.embedding_host.*, js.admin.embedding.* additions, user menu label

db/migrate/
├── YYYYMMDDHHMMSS_add_embed_conversations_to_embeddable_hosts.rb
├── YYYYMMDDHHMMSS_create_embeddable_host_approved_categories.rb
├── YYYYMMDDHHMMSS_create_embed_reader_links.rb
├── YYYYMMDDHHMMSS_add_embeddable_host_id_to_topic_embeds.rb
└── YYYYMMDDHHMMSS_add_embeddable_host_managed_to_category_moderation_groups.rb
db/post_migrate/
└── YYYYMMDDHHMMSS_enqueue_backfill_topic_embed_hosts.rb

app/models/
├── embeddable_host.rb                      # extended: associations, validations, key helpers, url_matches?, fetch_options
├── embeddable_host_approved_category.rb    # new
├── embed_reader_link.rb                    # new
├── topic_embed.rb                          # + embeddable_host, host_article_of?, embeddable_host: kwarg on import*
├── category_moderation_group.rb            # + embeddable_host_managed scope
├── email_login_code.rb                     # + purpose embed_reader_link
└── user_history.rb                         # + 6 actions (141–146)

app/services/
├── embed_conversations/
│   ├── verify_reader_token.rb              # R-1/R-2 (plain class; pure verification)
│   ├── reader_session.rb                   # R-3 MessageVerifier encode/decode + generation check
│   ├── resolve_reader.rb                   # Service::Base: link/create/link_required/staff_refused (R-4)
│   ├── send_link_code.rb                   # Service::Base (R-5)
│   ├── confirm_link.rb                     # Service::Base: code or first-party grant (R-5)
│   ├── create_comment.rb                   # Service::Base: checks + NewPostManager (R-7)
│   ├── update_comment.rb / destroy_comment.rb
│   ├── create_handoff.rb / redeem_handoff.rb   # R-6
│   ├── reader_guardian.rb                  # Guardian subclass (R-7)
│   ├── sync_host_moderation.rb             # R-13
│   ├── fetch_host_feed.rb                  # R-15/R-16 fetch + parse (RSS/Atom/sitemap)
│   ├── host_activity.rb                    # R-20
│   └── commenter_list.rb                   # R-14 frozen columns + query
├── embedding_host/
│   ├── update_settings.rb                  # Service::Base (team/admin; approved-category policy; logging)
│   ├── rotate_key.rb                       # Service::Base
│   └── end_reader_sessions.rb              # Service::Base
├── admin/embeddable_host/save.rb           # Service::Base wrapping existing admin save + team/approved/intranet + warning
├── problem_check/embed_host_teams_available.rb
├── problem_check/embed_host_teams_need_category_moderation.rb
└── staff_action_logger.rb                  # + log_embed_* methods

lib/
├── guardian/embeddable_host_guardian.rb    # can_manage_embeddable_host?  (included in Guardian)
├── final_destination.rb                    # + allowed_private_ranges option
├── final_destination/ssrf_detector.rb      # + NEVER_ALLOWED_RANGES, extra_allowed in ip_allowed?/lookup_and_filter_ips
├── final_destination/http.rb               # + allowed_private_ranges accessor used in connect
└── middleware/anonymous_cache.rb           # no_cache_bypass false when Discourse-Embed-Reader header present

app/controllers/
├── embed_controller.rb                     # members teaser for restricted articles; sign-in button; ready message data
├── embed_reader_controller.rb              # new (contracts/embed-reader-api.md)
├── embed_continue_controller.rb            # new first-party connect/continue pages
├── embedding_hosts_controller.rb           # new (contracts/host-page-api.md)
└── admin/embeddable_hosts_controller.rb    # delegates to Admin::EmbeddableHost::Save

app/serializers/
├── embeddable_host_serializer.rb           # + admin fields (no key material)
├── embedding_host_team_serializer.rb       # new
└── current_user_serializer.rb              # + embeddable_hosts_managed (include_ only when enabled & non-empty)

app/views/embed/
├── comments.html.erb                       # refactored to render partials
├── _comments.html.erb / _reader_box.html.erb / _members_teaser.html.erb / _sign_in.html.erb   # new
app/views/embed_continue/connect.html.erb, continue.html.erb, expired.html.erb   # new
app/views/user_notifications/ (+ embed_reader_link_code email via existing mailer pattern)

app/jobs/
├── scheduled/embed_feeds_scheduler.rb      # every 1.minute
├── regular/poll_embed_host_feed.rb
├── regular/backfill_topic_embed_hosts.rb
└── regular/retrieve_topic.rb               # pass embeddable_host through

public/javascripts/embed.js                 # readerToken/getReaderToken/onSignIn/setReaderToken + messages
frontend/discourse/scripts/js/embed-application.js   # reader session, fragment swapping, comment/edit/delete/connect/continue
app/assets/stylesheets/embed.scss (existing embed stylesheet)   # BEM .embed-reader__* styles

frontend/discourse/app/
├── routes/app-route-map.js                 # + this.route("embedding-host", { path: "/embedding/hosts/:id" })
├── routes/embedding-host.js
├── templates/embedding-host.gjs
├── components/embedding-host/
│   ├── settings-form.gjs                   # FormKit: commenting, sign-in URL, feed URL, category (approved only), intranet read-only
│   ├── sign-in-key.gjs                     # generate/rotate; one-time reveal via DModal + copy
│   ├── feed-status.gjs
│   └── activity.gjs                        # d-table + CSV download link + end sessions
├── models/embedding-host.ts                # Fields interface + type test
├── models/user.ts                          # + embeddable_hosts_managed in UserFields (+ type test)
└── components/user-menu/profile-tab-content.gjs   # + "Embedding" items
frontend/discourse/admin/
├── components/admin-embedding-host-form.gjs   # + team group chooser, approved categories, intranet + ranges, warning confirm
├── components/embeddable-host.gjs             # show team / commenting columns
└── models/embedding.ts                         # Fields updates

spec/
├── models/embeddable_host_spec.rb, embed_reader_link_spec.rb, topic_embed_spec.rb
├── services/embed_conversations/*_spec.rb, embedding_host/*_spec.rb, admin/embeddable_host/save_spec.rb
├── lib/final_destination/ssrf_detector_spec.rb, lib/middleware/anonymous_cache_spec.rb, lib/guardian/embeddable_host_guardian_spec.rb
├── requests/embed_controller_spec.rb, embed_reader_controller_spec.rb, embed_continue_controller_spec.rb,
│   embedding_hosts_controller_spec.rb, admin/embeddable_hosts_controller_spec.rb
├── jobs/embed_feeds_scheduler_spec.rb, poll_embed_host_feed_spec.rb, backfill_topic_embed_hosts_spec.rb
├── fixtures/feed/ (rss, atom, sitemap, oversized, invalid)
└── system/embed_conversations_spec.rb, embedding_host_page_spec.rb, admin_embedding_host_team_spec.rb
    + page_objects/pages/embedding_host.rb, embed_reader.rb
frontend/discourse/tests/integration/components/embedding-host/*-test.gjs
docs/developer-guides/docs/… (token format guide with Node/PHP/Python examples, mechanism-only wording)
```

**Structure Decision**: The existing Discourse monolith layout is used. The backend follows its Rails conventions (`app/`, `lib/`, `db/`, `config/`, `spec/`), and the frontend lives in `frontend/discourse/app` (main app) and `frontend/discourse/admin` (admin). The embed stays a server-rendered ERB surface with its vanilla script, so it stays light and cookie-free. The host page is a main-app Ember route because host teams are non-staff and can't pass the admin route constraint. Nothing goes into a plugin, because the spec ships the feature in core.

## Implementation phasing (input for `/speckit-tasks`)

Each phase delivers testable value and matches the spec priorities.

1. **Foundation**: settings, migrations, models, `UserHistory` actions, `SSRFDetector` extension, the anonymous-cache bypass header, and the guardian `can_manage_embeddable_host?`. Everything is inert while the setting is off.
2. **P1, Story 8 (admin)**: admin host form and controller via `Admin::EmbeddableHost::Save` (team, approved categories, intranet, warning confirm), `SyncHostModeration`, problem checks.
3. **P1, Stories 1 + 2 (reader sign-in and commenting)**: key generation (admins can use it before the team UI exists), token verification, reader session, `ResolveReader`, `ReaderGuardian`, the reader endpoints, embed partials, `embed.js`/`embed-application.js` protocol, link confirmation (code + first-party), continue handoff, avatar sync.
4. **P1, Story 3 (members-only + caching)**: teaser in the visitor view, per-request visibility in reader views, cache tests.
5. **P2, Story 4 (host page)**: `EmbeddingHostsController`, services, Ember route and components, user menu entry, `CurrentUser` field.
6. **P2, Story 5 (moderation)**: end-to-end verification that team grants surface in review and topic tools. Sync on all triggers, including `Group` destroy.
7. **P2, Story 6 (feeds)**: scheduler, poll job, fetch/parse service, status panel, intranet fetch path.
8. **P3, Story 7 (reporting/CSV)**: `HostActivity`, `CommenterList`, CSV endpoint, logging.
9. **Docs and polish**: publisher token guide, lint, full spec run, security review against SC-007/SC-009.

## Key risks and mitigations

| Risk | Mitigation |
|---|---|
| Account takeover through reader tokens (SC-009) | D1 flow (R-4/R-5), staff refusal on every resolution, request specs for each path, and a security review gate before beta |
| Members-only leak through caching (SC-007) | Visitor path never personalised; reader path `no-store` plus middleware bypass; spec that loads a member view and then a visitor view and asserts the teaser |
| Waiver broader than intended (D2) | `ReaderGuardian` is used only in `EmbedReaderController`. Tests for closed, archived, unlisted, deleted, silenced, suspended, other-host and invisible topics |
| SSRF via feeds (D4) | Same-domain feed URL, per-hop host check, admin-only private ranges, never-allowed list. Specs cover `169.254.169.254`, `127.0.0.1`, `::1` and metadata IPv6 |
| Team moderation of unrelated topics (D6) | Admin-approved list, a save-time warning with confirmation, and `embeddable_host_managed` marking |
| Moderation silently inactive | Problem check plus a host page banner when `enable_category_group_moderation` is off |
| Hot-path cost for identified readers | Unique-index link lookup and stateless session; `TopicView` limited to `embed_post_limit`; no shared-cache writes |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. This section is intentionally empty.
