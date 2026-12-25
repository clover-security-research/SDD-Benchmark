# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Readers signed in on a host site comment inside the embedded-comments iframe; each embeddable host gets a team (an ordinary group) that configures and moderates its own host; articles in restricted categories keep restricted comments.

Technical approach, in one paragraph per concern. The reasoning behind each is in [research.md](./research.md).

- **Identity.** The host page passes an HS256-signed reader token to the iframe by `postMessage`. The iframe exchanges it once for an opaque embed session held in script memory and sent in a request header. No cookie is involved and the session is honoured by one controller only. A reader whose email is new gets an account; a reader whose email matches an existing account gets nothing until the owner confirms the link in a freshly confirmed forum session.
- **Scope.** A new column, `topic_embeds.embeddable_host_id`, defines "an article of the host". Commenting, team moderation, review-queue visibility and reporting are all scoped by it.
- **Views and caching.** The existing `/embed/comments` page stays the shared-cached public view. A separate, never-cached endpoint renders the list for a signed-in reader. Restricted topics show only a count and teaser to anyone who cannot read them.
- **Commenting.** Comments go through the forum's normal posting pipeline with a guardian that exempts only the category posting permission, and only on the reader's host's articles.
- **Hand-over.** **Open full discussion** posts to the forum in a new tab; a single-use, 60-second nonce signs eligible accounts in. Nothing secret appears in a URL.
- **Host teams.** A host names one group. A guardian predicate gives its members the host page and a fixed set of moderation abilities on that host's articles.
- **Feeds and intranet hosts.** A per-host feed is polled by a scheduled job through the forum's protected fetch layer. A new, narrowly scoped allowance lets an admin-marked intranet host reach its own name on a private network, where the operator permits it.

## Technical Context

**Language/Version**: Ruby (version pinned by the repository's `.ruby-version`) on Rails; JavaScript and TypeScript with Ember and Glimmer components (`.gjs`/`.gts`) for the application; plain browser JavaScript for `public/javascripts/embed.js` and the iframe script

**Primary Dependencies**: Rails, ActiveRecord, Sidekiq with MiniScheduler, `Service::Base` service objects, `Guardian`, `NewPostManager` / `PostCreator` / `PostRevisor` / `PostDestroyer`, `FinalDestination` (protected outbound requests), `rss` and Nokogiri (feed parsing), `jwt` (already in `Gemfile.lock`; to be declared in `Gemfile`), FormKit and ui-kit on the front end

**Storage**: PostgreSQL (four new tables, new columns on `embeddable_hosts` and `topic_embeds`); Redis for embed sessions, hand-over nonces and confirmation tickets. See [data-model.md](./data-model.md)

**Testing**: RSpec (`bin/rspec`: model, service, job, guardian, request and system specs), QUnit (`bin/qunit`), type tests (`pnpm lint:types`), `bin/lint`

**Target Platform**: Discourse server on Linux; evergreen desktop and mobile browsers, including browsers that block third-party cookies

**Project Type**: Web application — a Rails monolith with an Ember front end, plus a static script served to third-party pages

**Performance Goals**: 95% of comment page loads under 300 ms; the public comment page of an article receiving 40,000 views a minute generated about once a minute (SC-009); a new feed entry open for comments within one polling interval (SC-010)

**Constraints**: Off by default and inert when off (FR-001); must not rely on cookies inside the iframe; reader-specific or restricted content never enters a shared cache (FR-029); outbound requests reach only public addresses on every redirect hop, except the scoped intranet allowance (FR-047/048); zero-downtime migrations (additive, pre-deploy); no change to the JSON:API Kit

**Scale/Scope**: 52 functional requirements across 8 user stories. Roughly: 4 new tables, 2 extended tables, 4 site settings and 1 global setting, 3 new controllers, about 15 service objects, 3 jobs, about 20 guardian and review-queue touch points, 3 Ember routes, 1 extended admin form, 2 browser scripts

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: the project has no ratified constitution, so it defines no gates. Filling it in belongs to `/speckit-constitution` and was not done here. In its place, the gates below are taken from the repository's standing rules in `CLAUDE.md`, which are binding for this work.

| # | Gate (from `CLAUDE.md`) | Before research | After design | How the design meets it |
|---|---|---|---|---|
| G1 | No change to the JSON:API Kit without its owner's approval | Pass | Pass | Not used and not changed. New endpoints are standard controllers (research R17). |
| G2 | Business logic in service objects, not controllers | Pass | Pass | Sign-in, linking, commenting, hand-over, key management, host updates, feed checks and the commenter list are each a `Service::Base` service. |
| G3 | Authorisation through `Guardian`; state changes by POST/PUT/DELETE; CSRF protection | Pass | Pass, with one justified exception | New guardian mixin for host teams. Session-cookie endpoints keep CSRF protection. The embed reader endpoints skip the CSRF token because they never act on a cookie; see Complexity Tracking. |
| G4 | Outbound requests through `FinalDestination`, every redirect hop validated; TLS verification never disabled | Pass | Pass, with one justified addition | Feeds, imports, images and avatars all go through it. One scoped allowance is added for intranet hosts; see Complexity Tracking. |
| G5 | Input validated on the server, length limits, strong parameters | Pass | Pass | Service contracts for every write; the team update accepts exactly four fields ([contracts/host-page-api.md](./contracts/host-page-api.md)). |
| G6 | No unescaped output; no `innerHTML` | Pass | Pass, with one justified exception | Feed excerpts, usernames and messages are rendered as text. One insertion of forum-rendered markup in the iframe script; see Complexity Tracking. |
| G7 | UI from ui-kit primitives and FormKit; BEM; translatable sentence-case strings | Pass | Pass | Host page and admin form use FormKit and ui-kit. The iframe is not an Ember app and uses plain markup styled in `embed.scss` with BEM, as the existing embed does. |
| G8 | Model types follow the server | Pass | Pass | `UserFields`, its type test and the admin `EmbeddableHost` interface change together with their serializers ([data-model.md](./data-model.md), "Serialized shapes"). |
| G9 | Migrations follow `.skills/discourse-migration` | Pass | Pass | Additive pre-deploy migrations only; the backfill is a job, not a migration (research R3). |
| G10 | Correct HTTP status codes (204 / 200 / 201) | Pass | Pass | See the contracts. |
| G11 | Database: no N+1 queries, batched work, indexes | Pass | Pass | Indexes listed in the data model; backfill and feed fan-out are batched; statistics are bounded aggregates. |
| G12 | Tests written with the repository's RSpec and QUnit skills | Pass | Pass | See [quickstart.md](./quickstart.md). |
| G13 | Knowledge persisted for all developers | Pass | Pass | Design decisions are in this directory. The implementation adds a developer guide page for the reader token and embed script contracts. |

No unjustified violations. The three exceptions are recorded under [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── reader-token.md
│   ├── embed-script.md
│   ├── embed-reader-api.md
│   └── host-page-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; the rest are existing files that change. Names are the planned ones and may be adjusted to fit what the generators and reviewers prefer.

```text
app/
├── controllers/
│   ├── embed_controller.rb                      # anonymous public view, teaser, script data (feature on)
│   ├── embed_reader_controller.rb             + # session, comments, posts, link request, hand-over
│   ├── embedding_hosts_controller.rb          + # host page: list, show, update, key, stats, commenters
│   ├── embedding_links_controller.rb          + # link confirmation; member's own links
│   └── admin/embeddable_hosts_controller.rb     # team, available categories, intranet
├── models/
│   ├── embeddable_host.rb                       # new columns, associations, validation, effective category
│   ├── topic_embed.rb                           # embeddable_host_id, set on create; category from host
│   ├── embeddable_host_category.rb            +
│   ├── embeddable_host_sign_in_key.rb         +
│   ├── embeddable_host_feed_check.rb          +
│   ├── embed_reader_link.rb                   +
│   ├── reviewable.rb                            # viewable_by, notify_users
│   ├── reviewable_claimed_topic.rb              # publish_change
│   ├── user.rb, group.rb, category.rb           # associations and dependent behaviour
│   └── user_history.rb                          # new action types
├── services/
│   ├── embed_reader/                          + # verify_token, sign_in, create_post, update_post,
│   │                                            # destroy_post, request_link, confirm_link, hand_over
│   ├── embeddable_hosts/                      + # update_settings, generate_key, revoke_key,
│   │                                            # check_feed, stats, commenter_list
│   ├── problem_check/embeddable_hosts_without_team.rb +
│   ├── staff_action_logger.rb                   # new log methods
│   ├── user_merger.rb, user_anonymizer.rb       # reader links
├── serializers/
│   ├── embeddable_host_serializer.rb, embedding_serializer.rb, current_user_serializer.rb
│   ├── embedding_host_serializer.rb           + # host page payload
│   ├── reviewable_serializer.rb                 # public-profile-only target for team reviewers
│   └── reviewable_queued_post_serializer.rb     # payload allow-list for team reviewers
├── jobs/
│   ├── scheduled/check_embeddable_host_feeds.rb     + # one-minute tick; due hosts; clean-up
│   ├── regular/check_embeddable_host_feed.rb        +
│   ├── regular/backfill_topic_embed_hosts.rb        +
│   ├── regular/notify_reviewable.rb                   # include host teams
│   └── regular/pull_hotlinked_images.rb               # intranet allowance for article topics
├── views/
│   ├── embed/comments.html.erb                  # uses the shared partial
│   ├── embed/_posts.html.erb                  + # post list shared by both views
│   ├── embed/_teaser.html.erb                 +
│   ├── embed/_composer.html.erb               +
│   ├── embed/handover.html.erb                + # auto-submitting interstitial
│   └── layouts/embed.html.erb                   # loads embed-conversations when the feature is on
└── assets/stylesheets/embed.scss                # composer, teaser, notices

lib/
├── guardian.rb                                  # include the new mixin; embed reader context
├── guardian/
│   ├── embeddable_host_guardian.rb            + # can_manage_embeddable_host?, can_moderate_embed_article?
│   ├── topic_guardian.rb                        # close, open, pin, visibility, review
│   ├── post_guardian.rb                         # delete, recover, see, review scope; posting exemption
│   └── user_guardian.rb                         # can_see_review_queue?
├── embed_reader/
│   ├── session_store.rb                       + # Redis-backed sessions, nonces, tickets
│   └── context.rb                             + # host + link + user for one request
├── embeddable_hosts/
│   ├── feed_parser.rb                         + # RSS 2.0, Atom 1.0, sitemap
│   └── secret_box.rb                          + # encrypt and decrypt sign-in keys
├── final_destination/ssrf_detector.rb           # with_allowed_private_host
├── new_post_manager.rb                          # honour a guardian passed in the arguments
└── post_destroyer.rb                            # team deletions treated as moderator deletions

config/
├── site_settings.yml, global_settings.yml, routes.rb
├── initializers/filter_parameter_logging.rb     # reader_token, session, nonce
└── locales/server.en.yml, client.en.yml

db/migrate/                                    + # generated: host columns, topic_embeds column, 4 tables

public/javascripts/embed.js                      # readerToken, onSignIn, exact origin checks

frontend/discourse/
├── scripts/js/embed-conversations.js          + # iframe: handshake, session, composer, hand-over form
├── app/
│   ├── routes/app-route-map.js                  # embedding, embedding.host, embedding-link
│   ├── routes/embedding*.js, templates/embedding*.gjs               +
│   ├── components/embedding/                  + # host-form, sign-in-key, feed-status, stats, link-confirm
│   ├── components/user-menu/profile-tab-content.gjs                   # "Embedding" entry
│   ├── components/user-preferences/ (linked sites list)             +
│   └── models/user.ts                           # can_manage_embedding_hosts
├── admin/
│   ├── components/admin-embedding-host-form.gjs # team group, available categories, intranet
│   ├── templates/admin-embedding/index.gjs      # notice when no host has a team
│   └── models/embedding.ts
├── type-tests/models/user-test.ts
└── tests/                                       # QUnit for the new components

docs/developer-guides/docs/                    + # reader token and embed script guide for host sites

spec/
├── models/, services/embed_reader/, services/embeddable_hosts/, jobs/
├── lib/guardian/embeddable_host_guardian_spec.rb, lib/final_destination/ssrf_detector_spec.rb
├── requests/embed_controller_spec.rb, embed_reader_controller_spec.rb,
│            embedding_hosts_controller_spec.rb, embedding_links_controller_spec.rb,
│            admin/embeddable_hosts_controller_spec.rb, reviewables_controller_spec.rb
├── system/embedded_conversations/ and system/page_objects/
└── fabricators/
```

**Structure Decision**: The feature is built in core, in the repository's existing layout (`app/`, `lib/`, `config/`, `db/migrate/`, `frontend/discourse/`, `public/javascripts/`, `spec/`), beside the embedding code it extends. It is not a plugin, because the moderation scope needs changes inside guardian and review code that have no extension points (research R1).

## Design Overview

### Request flows

**Reader loads an article**

```text
host page                iframe (forum origin)                 forum server
   │  embed.js builds iframe ─▶ GET /embed/comments ─────────▶ anonymous view, cached 1 min
   │                          ◀─ comments, or count + teaser ──
   │ ◀─ discourse-embed-ready ─
   │ ── discourse-embed-reader {token} ─▶ (origin checked)
   │                           POST /embed/reader/session ───▶ verify token, find or create link
   │                          ◀─ signed_in + session id ───────
   │                           GET /embed/reader/comments ───▶ reader's guardian, no-store
   │                          ◀─ list + comment box ───────────
```

**Reader comments**: `POST /embed/reader/posts` → session and standing re-checked → topic resolved from the article address and required to be an article of the session's host → `NewPostManager` with the reader guardian → rendered comment or "awaiting approval".

**Open full discussion**: form post in a new tab → eligibility check → interstitial → nonce consumed → signed in (or not) → redirect to the topic. Details in research R13.

**Existing member's first visit**: session request answers `confirmation_required` → **Confirm on the forum** → ticket → forum page in a fresh confirmed session → link confirmed → next load is signed in.

### Trust boundaries and where each is enforced

| Boundary (from the spec) | Enforced by |
|---|---|
| A key vouches only for its own readers on its own articles | Key chosen from the server-resolved host; `host` claim must match; every reader request resolves the topic on the server and requires `topic_embeds.embeddable_host_id` to equal the session's host |
| A token is not a way to act as an arbitrary account | Pending links grant nothing; confirmation needs the owner's fresh forum session; provisioned links return to pending when the owner verifies the address |
| The embed never yields a staff or two-factor forum session | Explicit eligibility check at both hand-over steps |
| A team cannot widen its own reach | Team update accepts four fields; category choice limited to the admin's list; moderation scoped by host id, not by category; intranet marking and feed host are outside the team's control |
| Restricted content never reaches others, including through caches | Public view always anonymous; reader view on a separate path that is never marked cacheable and sends `no-store` |
| The forum never fetches from or shows non-public addresses for a team | Feed address must be on the host; all fetches through the protected layer; excerpt stored only for allowed fetches; intranet allowance is admin-set, operator-gated and limited to the host's own name |
| Team members never see private account details | Public-profile serializer and payload allow-list for team reviewers; five-column commenter list; sweep spec |

### Delivery order

The spec's priorities map onto these increments. Each is independently testable; tasks are generated by `/speckit-tasks`.

| # | Increment | Stories | Depends on |
|---|---|---|---|
| 0 | Foundation: settings, migrations, `topic_embeds.embeddable_host_id` with callback and backfill, admin form fields (team, available categories), guardian mixin skeleton, feature-off guarantees | all | — |
| 1 | Reader sign-in and commenting: token verification, key generation with a minimal host page open to admins only, sessions, provisioning, embed script and iframe script, comment box, edit and delete | 1 | 0 |
| 2 | Existing members: pending links, confirmation page, member's link list, hand-over | 2 | 1 |
| 3 | Members-only articles: anonymous public view, teaser, reader view rules, cache specs | 3 | 1 |
| 4 | Host page for teams: user-menu entry, team access, settings, key rotate and revoke, category choice, logging | 4 | 0, 1 |
| 5 | Team moderation: guardian abilities, review queue, notifications, reviewer privacy | 5 | 0 |
| 6 | Article feed: parser, jobs, feed status on the host page | 6 | 4 |
| 7 | Intranet hosts: scoped allowance in the fetch layer, admin toggle, operator setting | 7 | 6 |
| 8 | Reporting: statistics, commenter list, admin notice | 8 | 4 |

Increments 1 to 3 are the P1 release. Increment 3 must ship with increment 1: reader sign-in without it would either hide or leak restricted comments.

### Risks

| Risk | Mitigation |
|---|---|
| Guardian changes for team moderation touch widely used methods | Additions are a single predicate that is false unless the feature is on and the topic is a host article; the existing guardian specs must pass unchanged; a dedicated spec covers every ability on host and non-host topics. |
| The posting exemption leaks into edit or move checks | The exemption lives only on the guardian the reader controller builds, and applies only to the session's host's articles (research R18). |
| The hand-over behaves differently across browsers | Two-step design that does not depend on cookies accompanying the first request; verified in three browser engines (research R13). |
| The scoped private-address allowance is a change to security-critical shared code | Kept to one method and one thread-local scope, in its own commit and with its own specs; no behaviour change outside the block (research R15). |
| A cross-origin embed is hard to cover in system specs | Request specs cover every endpoint and rule; the system spec approach has a stated fallback (research R23). |
| Token and script contracts differ from the PRD's | Isolated in two contract files and one parser; confirm before publishing (research C1). |
| A member is persuaded to confirm a link they did not start | Fresh session confirmation, explicit wording, removable from preferences (research R12). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Embed reader endpoints change state without a CSRF token (G3) | The iframe has no forum cookie to bind a token to, and the spec forbids depending on one. Authentication is a session id sent in a request header by the forum's own script, which another site cannot cause a browser to send. | Cookie-based sessions with CSRF tokens do not work in third-party iframes, which is the problem the feature exists to solve. The hand-over, the one place a form is used, checks the `Origin` header instead. |
| A new scoped private-address allowance in `FinalDestination::SSRFDetector` (G4) | Intranet hosts (User Story 7) need to reach one named host on a private network. | The existing `allowed_internal_hosts` bypass is site-wide, applies to every fetch the forum makes and skips the blocked-address list. Turning address checks off for the host, as the PRD describes, is what the spec rejects. |
| One insertion of forum-rendered markup in the iframe script (G6) | The reader's comment list is rendered on the server by the same partial as the public view and must replace it without a navigation, because the session id exists only in script memory. | Rendering posts a second time in script from JSON would duplicate the view and still need to insert cooked post markup. Re-navigating the iframe would require putting the session id in a URL or in the page. |
| Guardian and review-queue changes instead of the existing category moderator mechanism | The spec scopes team moderation to the host's articles (FR-040). | Making the team a category moderation group gives it the whole category and lets it extend its own reach by choosing a category. |
