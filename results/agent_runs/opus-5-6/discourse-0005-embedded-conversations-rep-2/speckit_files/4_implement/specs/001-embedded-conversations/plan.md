# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Design artifacts**: [research.md](./research.md) (decisions R1–R20) · [data-model.md](./data-model.md) · [contracts/](./contracts/) · [quickstart.md](./quickstart.md)

## Summary

Readers signed in on a host site comment under its articles, the host's own team runs and moderates that host, and members-only articles keep their comments private.

The feature is built in Discourse core, on the existing standard embed (`EmbedController`, `embed.js`, `embed-application.js`). Five decisions shape the rest:

1. **Reader identity never uses cookies.** The host page passes an HS256 token to the iframe with `postMessage`. The iframe exchanges it for an opaque embed session held in page memory and sent in a request header (R1–R3).
2. **Visitor and reader responses have separate routes.** Visitors keep the cached `GET /embed/comments`. Reader routes are never written to or served from the shared cache (R4).
3. **"This host's article" is a stored fact.** `topic_embeds.embeddable_host_id` is the single source for sign-in, commenting, moderation, reports and feeds (R5).
4. **Host moderation is a separate, narrow Guardian rule.** It does not reuse category moderation, so it cannot reach other topics (R10).
5. **Per-host network rules are passed explicitly to every fetch.** They are never added to the site-wide allowlist (R14).

## Technical Context

**Language/Version**: Ruby ~> 4.0 with Rails 8.1; JavaScript/Glimmer (`.gjs`) on Ember 7.3; dependency-free browser JavaScript for `public/javascripts/embed.js` and the iframe script

**Primary Dependencies**: Existing only: `jwt` (already locked at 3.3.1 as a transitive gem; add it to `Gemfile` as a direct dependency), `rss`, `nokogiri`, `ruby-readability`, Service::Base, FormKit, ui-kit. No new packages

**Storage**: PostgreSQL (four new tables, new columns on `embeddable_hosts` and `topic_embeds`); Redis for embed sessions, hand-off codes, rate limits and mutexes

**Testing**: RSpec (model, service, request, job, system with Playwright), QUnit, through `bin/rspec` and `bin/qunit`

**Target Platform**: Discourse server on Linux, single-site and multisite; current Chrome, Safari and Firefox with default privacy settings

**Project Type**: Web application: Rails backend, Ember frontend, plus a script served to third-party pages

**Performance Goals**: 95% of comment views prepared in under 300 ms (SC-003); visitor views of one article cause about one preparation per minute per variant at 40,000 views per minute (SC-004)

**Constraints**: No third-party cookies or storage prompts; no reader token in a URL, request parameter or log; off by default with today's behavior unchanged; zero-downtime migrations; no change to the JSON:API Kit or service framework

**Scale/Scope**: Hosts with hundreds of thousands of readers; feeds of up to 5 MB with 100 new entries per check; 55 functional requirements, 6 user stories beyond the core one

No NEEDS CLARIFICATION items remain. Values the spec left to planning are set in [research.md](./research.md) and listed under [Decisions to review](#decisions-to-review).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. As the spec directs, the repository's `CLAUDE.md` is used instead.

| Gate (from `CLAUDE.md`) | Before research | After design |
|---|---|---|
| Business logic in `Service::Base` services, not controllers; rate limits stay in controllers | Pass | Pass. See the service list below |
| JSON:API Kit and service framework unchanged without owner approval | Pass | Pass. Ordinary Rails endpoints; neither is touched |
| Guardian for authorization; POST/PUT/DELETE for changes; strong parameters | Pass | Pass. [moderation-permissions.md](./contracts/moderation-permissions.md) |
| CSRF protection on state changes | Pass | Pass, with one justified exemption (see Complexity Tracking) |
| SSRF: every URL and redirect hop validated; TLS verification kept | Pass | Pass. The per-host exception is narrower than the existing global one (R14) |
| XSS: escape output, sanitize imported HTML | Pass | Pass. Feed HTML is sanitized before it is stored (R13) |
| Migrations use the generators, are safe to deploy live and call no application code | Pass | Pass. Backfill runs in a job (R5) |
| ui-kit, FormKit, BEM, translatable sentence-case strings | Pass | Pass |
| Avoid N+1 queries; index for new lookups | Pass | Pass. Indexes in data-model.md |
| Correct HTTP status codes | Pass | Pass. Listed per endpoint in contracts |
| Tests for each layer; `bin/lint --fix` before hand-off | Pass | Pass. Quickstart lists the suites |

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── reader-token.md            # Token format and acceptance rules
│   ├── embed-js.md                # Host page options and postMessage protocol
│   ├── embed-http.md              # Visitor and reader embed endpoints
│   ├── forum-pages.md             # Link confirmation, hand-off, linked sites
│   ├── host-management.md         # Host page and admin endpoints, commenter CSV
│   └── moderation-permissions.md  # What a host team may do, and where it is enforced
└── tasks.md                       # Created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; the rest are changed.

```text
app/controllers/
├── embed_controller.rb                       # Teaser, uniform "not found", ready flag
├── + embed_reader_controller.rb              # Shell, session, thread, comments, hand-off code
├── + embed_continue_controller.rb            # Forum hand-off (top-level page)
├── + embed_links_controller.rb               # Confirm a link; list and disconnect linked sites
├── + embedding_hosts_controller.rb           # Host page API
├── concerns/ + login_checks.rb               # Suspension/approval/IP checks shared with SessionController
└── admin/embeddable_hosts_controller.rb      # Team and intranet names

app/models/
├── embeddable_host.rb, topic_embed.rb, group.rb, user.rb, reviewable*.rb, user_history.rb
├── + embeddable_host_key.rb
├── + embeddable_host_reader_link.rb
├── + embeddable_host_feed_check.rb
└── + embeddable_host_feed_entry.rb

app/services/
├── + embed_reader/{sign_in,create_comment,update_comment,destroy_comment,
│                    request_link_confirmation,confirm_link,disconnect_link,issue_hand_off}.rb
├── + embeddable_host/{save,update_settings,generate_key,revoke_access}.rb
└── staff_action_logger.rb, user_merger.rb, user_anonymizer.rb

lib/
├── + embed_conversations/
│   ├── reader_token.rb        # Verify only
│   ├── reader_session.rb      # Redis-backed; revalidated on every use
│   ├── hand_off.rb            # Single-use code
│   ├── article.rb             # URL or topic id -> article and owning host
│   ├── thread.rb              # Visible comments, count, shared fragment
│   ├── comment_guardian.rb    # Waives only the category reply permission
│   ├── fetch_policy.rb        # Per-host internal names and never-allowed ranges
│   ├── feed_parser.rb         # RSS 2.0, Atom 1.0, sitemap
│   ├── report.rb              # 30-day numbers
│   └── commenter_list.rb      # CSV rows
├── guardian/ + embed_host_guardian.rb
├── guardian.rb, guardian/{post,topic,user}_guardian.rb
├── new_post_manager.rb, post_action_creator.rb, post_destroyer.rb
└── final_destination.rb, final_destination/{http,ssrf_detector}.rb, file_helper.rb,
    hotlinked_media*.rb

app/jobs/
├── scheduled/ + poll_embed_feeds.rb, activation_reminder_emails.rb
├── regular/ + poll_embed_feed.rb, + import_embed_feed_entry.rb,
│             + download_embed_reader_avatar.rb, + assign_embed_articles.rb,
│             notify_reviewable.rb, pull_hotlinked_images.rb, retrieve_topic.rb
└── onceoff/ + backfill_embed_article_hosts.rb

app/views/
├── embed/comments.html.erb, + _thread.html.erb, + _comment_box.html.erb,
│         + _members_only.html.erb, + reader.html.erb
├── + embed_continue/, + embed_links/         # no_ember layout
└── user_notifications/ + embed_link_confirmation

public/javascripts/embed.js                   # Token hand-over and sign-in handler
frontend/discourse/scripts/js/embed-application.js   # Entrypoint; reader code in + embed-reader.js beside it

frontend/discourse/app/
├── routes/, templates/, components/ + embedding/   # /embedding and /embedding/:id
├── components/user-menu/profile-tab-content.gjs    # "Embedding" entry
├── components/modal/flag.gjs                       # Hide action for host teams
└── templates/preferences/apps.gjs                  # Linked sites
frontend/discourse/admin/components/admin-embedding-host-form.gjs

app/assets/stylesheets/embed.scss, common/base/ + embedding.scss
config/{routes.rb,site_settings.yml,global_settings.yml,locales/{client,server}.en.yml}
config/initializers/filter_parameter_logging.rb
db/migrate/, db/structure.sql
docs/developer-guides/docs/06-general-guides/ + 06-embedded-conversations.md

spec/{models,services,requests,jobs,lib,system}/, frontend/discourse/tests/
```

**Structure Decision**: Build in core, not a plugin. The change extends core embed, Guardian, Reviewable and FinalDestination behavior, which a plugin could only patch from outside. Framework-free logic lives in `lib/embed_conversations/`; every state change is a service. The host page is in the main Ember bundle, because most team members are not staff and cannot load the admin bundle.

## Delivery Order

Each phase can be merged on its own while `embedded_conversations_enabled` is off.

| Phase | Contents | Stories | Requires |
|---|---|---|---|
| 1. Foundation | Setting and `EmbeddableHost.conversations_enabled?`; migrations and models; article ownership with backfill; `Article`, `FetchPolicy`, `ReaderToken`, `ReaderSession` | – | – |
| 2. Private reading | Visitor teaser, uniform not-found response, `Thread`, reader shell, session and thread routes, cache isolation | US2 | 1 |
| 3. Commenting | Account creation, link confirmation, comment box, create/edit/delete, limits, linked-sites preferences. Admins generate keys and turn commenting on through a first version of the host page | US1 | 2 |
| 4. Host teams | Team assignment, group restrictions, full host page, revocation, user menu | US3 | 1; extends the page from 3 |
| 5. Moderation | Host Guardian rules, review queue, notifications, hide action, logs | US4 | 4 |
| 6. Hand-off | One-time code, continue page, second factor, email confirmation on the way | US5 | 3 |
| 7. Feeds | Polling, parsing, import, intranet approval, status | US6 | 4 |
| 8. Reporting | Report and commenter list | US7 | 4 |
| 9. General availability | Developer guide with Node, PHP and Python examples, admin notice, accessibility and load checks | – | all |

Phases 2 and 3 must be enabled together: US1 must not reach a site without US2.

## Cross-Cutting Rules

These apply to every task and should be checked in every review.

1. **Every entry point checks the setting.** Controllers, Guardian rules, jobs and serializers all call `EmbeddableHost.conversations_enabled?`. With it off, Guardian adds no queries and embeds take today's code path.
2. **Reader routes ignore forum cookies.** They authenticate only by the embed session header and never read `current_user`.
3. **Sessions are revalidated on every request**: host exists, revocation counter matches, link is usable, and the account is not staff, suspended, deactivated or awaiting approval.
4. **The server decides the article.** A topic id or address from the page is only a lookup key. The owning host comes from `topic_embeds.embeddable_host_id`.
5. **Tokens and session secrets travel in headers or `postMessage`**, never in URLs or request parameters. The logging libraries record parameters.
6. **Refusals look alike.** "Does not exist", "not yours" and "not this host's article" return the same status and body.
7. **Host team output is built from allowlisted fields**, never from an admin serializer.

## Test Strategy

| Layer | Must cover |
|---|---|
| Token and session | Every rejection in reader-token.md, including `alg: none`, other algorithms, another host's key and a revoked host; rotation at 59 and 61 minutes |
| Cache isolation | Member, non-member and visitor in all six orders within one minute, with the anonymous cache enabled in the test |
| Account safety | No act-as before confirmation; staff excluded before and after linking; no domain group, auto-approval or developer rights from an unconfirmed email; activation by another route stops the link |
| Permission matrix | Each row of moderation-permissions.md, on an own article, a same-category topic, another host's article and an unreadable article |
| Data exposure | Scan every host team response for the email and IP addresses of the fabricated users |
| Fetch safety | Redirect to internal, rebinding, metadata and loopback with an approved name, another host's approved name, comment images |
| Feature off | Existing embed, guardian and reviewable specs pass unmodified, plus a test that new routes return 404 |
| Browser | System specs with a cross-origin host page for US1, US2 and US5; manual Safari and Firefox checks in quickstart.md |

## Decisions to review

None of these block task generation. The first three change what someone may expect, so they need an owner's agreement before the beta.

| Item | Decision | Who should confirm |
|---|---|---|
| Spec deviations D1–D10 | Planned as the spec states them | Product, engineering, embedding maintainer |
| Sites using DiscourseConnect (SSO) | The forum treats sign-up as closed there, so the embed links existing members but creates no accounts (R7) | Product: this affects publishers who use SSO |
| Global `allowed_internal_hosts` | Still honored for visit-triggered imports, so existing hosts keep working (FR-002). Feeds and avatars ignore it (R14) | Embedding maintainer |
| Account creation limit | 1,000 per host per hour, adjustable. Readers over it see the visitor view and are retried on later visits (R8) | Product, using launch partners' subscriber numbers |
| Article author tag on visit-triggered import | A page's `discourse-username` tag still picks the author, as today. FR-048 covers feeds only | Security: a host team that controls its pages can use this today |
| Backup restored without the original `secret_key_base` | Sign-in keys cannot be read, sign-in stops, and the host page asks for a new key (R3) | Operations |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Reader endpoints skip the CSRF token check | The iframe has no usable cookie session when third-party cookies are blocked. A custom header holding a secret is required, which another site cannot send, and cookies are ignored on these routes | Rails CSRF tokens need the session cookie that browsers block here |
| A second moderation path beside category moderation | FR-041 and FR-042 need rights over individual topics, independent of `enable_category_group_moderation` | Adding the team to the category's moderation groups grants every topic in the category (deviation D4) |
| Four new tables | Keys, links, feed status and feed entries have different lifetimes and readers. Keeping keys apart also stops them leaking through host serializers | Columns on `embeddable_hosts` cannot hold many readers or entries, and would place secrets next to serialized fields |
