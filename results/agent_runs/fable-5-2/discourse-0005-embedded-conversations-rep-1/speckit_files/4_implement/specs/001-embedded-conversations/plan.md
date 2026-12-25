# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Readers signed in on a publisher's site comment under the article inside the existing embedded
comments iframe; each embeddable host gets a team group that configures and moderates its own
host; members-only articles keep members-only comments; article feeds create topics ahead of
the first visit.

Technical approach (details and rationale in [research.md](./research.md)):

- **Reader sign-in**: the host site signs an ES256 JWT with a key pair generated on the host
  page (only the public key is stored). The token reaches the iframe by `postMessage` and is
  exchanged for an opaque, in-memory reader session accepted only by new `/embed/reader/*`
  endpoints. The session never becomes a forum login.
- **Identity**: `embed_reader_links` maps (host, reader id) to one account. New emails create
  an unprivileged account; existing accounts are linked only after the owner confirms; staff
  accounts only from the forum.
- **Commenting**: services verify on every submission that the topic is an article of the
  session's host and readable by the reader, then post through `NewPostManager` with exactly
  one waived check (category posting permission).
- **Caching**: only the anonymous rendering of `/embed/comments` uses the shared one-minute
  copy. Reader-specific and restricted content is served from separate, uncacheable endpoints.
- **Host teams**: `embeddable_hosts.team_group_id`, a host page in the main app backed by
  `/embedding/hosts` services, and a guardian predicate scoped to the host's article topics
  (`topic_embeds.embeddable_host_id`) for moderation and the review queue.
- **Feeds**: a scheduled job checks RSS, Atom and sitemap feeds through `FinalDestination`,
  with a narrow, admin-only, operator-gated exception for intranet hosts.
- **Hand-over**: **Open full discussion** uses a single-use, 60-second code posted to the
  forum, never the reader token, and never for staff or two-factor accounts.

## Technical Context

**Language/Version**: Ruby 4.0 (Rails, as pinned in `Gemfile.lock`); JavaScript/TypeScript on Node 22+ with Ember 7.3 (`.gjs`/`.gts`); vanilla ES for the embed scripts

**Primary Dependencies**: Rails, ActiveModel serializers, `Service::Base` service objects, Guardian, Sidekiq + mini_scheduler jobs, `FinalDestination` (outbound HTTP), `jwt` (already bundled), `rss` and `nokogiri` (already bundled), `RateLimiter`, `DistributedCache`/`DistributedMutex`; Ember, ui-kit (`d-*`), FormKit. No new gems or npm packages. The JSON:API Kit is not used or modified.

**Storage**: PostgreSQL (two changed tables, two new tables — see [data-model.md](./data-model.md)); Redis for reader sessions, hand-over codes, rate limits and the existing anonymous response cache

**Testing**: RSpec (`bin/rspec`: model, service, guardian, request, job and system specs with page objects), QUnit (`bin/qunit`), type tests for changed model `Fields`, `bin/lint --fix`

**Target Platform**: Discourse server on Linux; evergreen browsers; the embed runs in a cross-origin iframe on publisher pages, with third-party cookies and storage assumed unavailable

**Project Type**: Web application — Rails monolith with an Ember frontend and static embed scripts; core feature (not a plugin)

**Performance Goals**: comment pages < 300 ms p95; a public article at 40,000 views/minute costs about one render per minute (SC-012); at most one small uncached request per signed-in reader on public articles; no extra queries on ordinary forum requests for members who are on no host team

**Constraints**: feature fully inert when `embed_conversations_enabled` is off (SC-014); reader token never in URLs or logs; reader session unusable outside the embed; reader-specific and restricted content never in a shared copy; sign-in key not recoverable from storage; no email or IP in any team-facing surface; outbound fetches SSRF-safe on every hop; no cookie or storage prompt in the iframe

**Scale/Scope**: 7 user stories, 61 functional requirements; roughly 4 migrations, 3 new models, about 15 services, 3 controllers (1 extended, 2 new), 2 jobs, guardian and review-queue changes, 1 change to the outbound-fetch library, 2 Ember routes plus admin form changes, and the two embed scripts

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles
and no gates. The repository's agent guide (`CLAUDE.md`) is the governing rule set and is
applied as the gate list instead.

| Gate (source: `CLAUDE.md`) | Status | How the design complies |
|---|---|---|
| JSON:API Kit is changed only with its owner's approval | PASS | No file under the Kit's `CODEOWNERS` paths is touched; new endpoints are conventional controllers and serializers. |
| Business logic lives in services (`Service::Base`) | PASS | Every state-changing action is a service with contract, policy and steps; controllers only dispatch. |
| Authorization through Guardian; `user.guardian`; state changes on POST/PUT/DELETE | PASS | New predicates `can_manage_embeddable_host?`, `is_embed_host_moderator?`; reader endpoints build the reader's guardian explicitly; the two GET confirmation/hand-over pages change nothing. |
| Input validated server-side, length limits, strong parameters | PASS | Allow-listed fields per endpoint; URL, category and token validation in services and models. |
| XSS: escaped output, no `innerHTML` with untrusted data | PASS | Feed excerpt and all reader-supplied values rendered escaped; comment HTML is server-cooked and sanitised; sign-in URL restricted to `http(s)`. |
| SSRF: `FinalDestination` on every hop; never disable TLS verification | PASS | Feed, article and avatar fetches use `FinalDestination`; the intranet exception is an explicit per-request option that keeps loopback, link-local and metadata blocked. |
| HTTP status conventions (201 create, 204 no content, 200 with data) | PASS | See [contracts/](./contracts/). |
| Migrations follow the migration skill | PASS (deferred to implementation) | Additive columns and tables only; backfill in a batched job. |
| Frontend: ui-kit primitives, FormKit, BEM, translatable sentence-case strings, no empty backing classes | PASS | Host page built from `d-*` components and FormKit; all strings in locale files. |
| Model types follow the server | PASS | `Fields` interfaces and type tests updated with each serializer change ([data-model.md](./data-model.md)). |
| Core comments and docs do not name plugins or libraries | PASS | Noted for implementation. |
| Tests: RSpec and QUnit per the testing skills; lint once at the end | PASS | See [quickstart.md](./quickstart.md). |
| Knowledge is persisted for all developers | PASS | Decisions are in `research.md`; developer documentation for the token contract goes under `docs/developer-guides`. |

**Initial evaluation**: no violations.

**Post-design re-evaluation**: no violations. One item needs awareness rather than
justification: the design changes shared core code with wide reach
(`lib/final_destination/*`, `lib/guardian/*`, `app/models/reviewable.rb`). Each change is
additive, off unless the feature is enabled, and covered by specs asserting unchanged
behaviour for existing callers.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── host-integration.md   # Reader token, embed script options, postMessage protocol, feed formats
│   ├── embed-reader-api.md   # Endpoints used by the iframe, hand-over, link confirmation
│   └── host-page-api.md      # Host page and admin endpoints, moderation capability matrix
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── embed_controller.rb                    # extend: teaser rendering, comment-box shell, hand-over + confirmation pages
│   ├── embed/reader_controller.rb             # new: /embed/reader/* (session, state, comments, handover)
│   ├── embedding_hosts_controller.rb          # new: /embedding/hosts* (host page API)
│   ├── admin/embeddable_hosts_controller.rb   # extend: team_group_id, intranet (admin only)
│   └── users_controller.rb                    # extend: member's reader links (list, confirm, disconnect)
├── models/
│   ├── embeddable_host.rb                     # extend: team, key columns, validations, team cache
│   ├── topic_embed.rb                         # extend: embeddable_host_id set by trusted import
│   ├── embed_reader_link.rb                   # new
│   ├── embeddable_host_feed_check.rb          # new
│   ├── reviewable.rb                          # extend: viewable_by scope, notify_users
│   ├── user_history.rb                        # extend: new actions
│   └── concerns/roleable.rb                   # extend: embed_host_moderator?
├── services/
│   ├── embed_reader/                          # authenticate, create/update/destroy comment,
│   │                                          # create/redeem handover, confirm/disconnect link
│   ├── embed_host/                            # update, generate_key, revoke_key, report, export_commenters
│   ├── embed_feed/                            # check (fetch, parse, import, record)
│   └── staff_action_logger.rb                 # extend: host team, intranet, key, settings, export
├── serializers/
│   ├── embeddable_host_serializer.rb          # extend
│   ├── embedding_host_serializer.rb           # new (host page; no key material)
│   ├── embed_reader_link_serializer.rb        # new
│   └── current_user_serializer.rb             # extend: can_manage_embeddable_hosts
├── jobs/
│   ├── scheduled/check_embed_feeds.rb         # new
│   ├── regular/check_embed_feed.rb            # new
│   └── regular/backfill_topic_embed_hosts.rb  # new
├── mailers/user_notifications.rb              # extend: reader link confirmation
└── views/
    ├── embed/                                 # extend comments; new teaser, comment box, handover, confirm partials
    └── user_notifications/                    # new confirmation mail template

lib/
├── embed_reader/                              # token verifier, session store, handover store, key pair
├── guardian.rb, guardian/topic_guardian.rb,
│   guardian/post_guardian.rb                  # extend: host management + article-scoped moderation, comment waiver
├── final_destination.rb, final_destination/http.rb,
│   final_destination/ssrf_detector.rb         # extend: per-request private_network_hosts, strict local deny
├── topic_retriever.rb                         # extend: intranet-aware article fetch
└── user_destroyer.rb, user_anonymizer.rb,
    user_merger.rb                             # extend: reader link lifecycle

config/
├── routes.rb                                  # new routes
├── site_settings.yml                          # new settings (embedding)
├── global_settings.yml                        # allow_embed_intranet_hosts
├── initializers/filter_parameter_logging.rb   # reader_token, handover_code, private_key
└── locales/{server,client}.en.yml             # strings

db/migrate/                                    # columns on embeddable_hosts and topic_embeds; two new tables

public/javascripts/embed.js                    # extend: readerToken, setReaderToken, onSignIn, strict origins
frontend/discourse/
├── scripts/js/embed-application.js            # unchanged behaviour when feature is off
├── scripts/js/embed-reader.js                 # new: loaded only when host commenting is on
├── app/routes/, app/templates/, app/components/embedding/   # new host list + host page (ui-kit, FormKit)
├── app/components/user-menu/profile-tab-content.gjs         # extend: Embedding link
├── app/routes/app-route-map.js                # extend
├── admin/components/admin-embedding-host-form.gjs,
│   admin/models/embedding.ts,
│   admin/templates/admin-embedding/index.gjs  # extend: team, intranet, FR-004 notice
└── tests/                                     # QUnit + type tests

app/assets/stylesheets/embed.scss              # extend: comment box, teaser (BEM)

spec/
├── lib/embed_reader/, lib/guardian/, lib/final_destination/
├── models/, services/embed_reader/, services/embed_host/, services/embed_feed/
├── requests/ (embed_controller, embed/reader_controller, embedding_hosts_controller, admin/embeddable_hosts_controller)
├── jobs/
└── system/ (embed_conversations, embedding_host_page) + page_objects

docs/developer-guides/                         # host integration guide (token contract)
```

**Structure Decision**: The feature is built in Discourse core, in the existing Rails and
Ember layout, because it changes core guardian, embed, review-queue and outbound-fetch code
that a plugin cannot reach cleanly. Backend logic goes in `Service::Base` services grouped by
actor (`embed_reader`, `embed_host`, `embed_feed`); low-level, framework-free pieces (token
verification, session and hand-over stores, key generation) go in `lib/embed_reader`. The
embed's reader UI stays vanilla JavaScript in a separate script so that the existing embed
page and script are unchanged when the feature is off; the host page is an ordinary Ember
route in the main app, outside `/admin`, because its users are not staff.

## Delivery order

Each increment is independently testable and maps to the spec's stories. Task breakdown is
left to `/speckit-tasks`.

| # | Increment | Stories | Depends on |
|---|---|---|---|
| 1 | Foundations: settings, migrations, `topic_embeds.embeddable_host_id` set on import plus backfill, admin team field, audit actions, parameter filtering | all | — |
| 2 | Host management guardian, host page API and UI: key generate/rotate/revoke, commenting switch, sign-in URL, category rule | 4 | 1 |
| 3 | Reader token verification, session, links with new-account path; embed script handshake; comment box; create, edit, delete comment; sign-in button | 1 | 2 |
| 4 | Existing-account confirmation, staff exclusion, member's reader links page, hand-over | 2 | 3 |
| 5 | Teaser for restricted articles, private comment list, cache separation tests | 3 | 3 |
| 6 | Article-scoped moderation in guardian and review queue; privacy audit of team-reachable serializers | 5 | 1 |
| 7 | Feed checks and status; `FinalDestination` private-network option; intranet marking | 6 | 2 |
| 8 | Reporting and commenter list | 7 | 3 |
| 9 | Admin notice (FR-004), developer guide, full quickstart run, lint | all | 1–8 |

## Security-critical invariants

These are the properties the spec was written to protect. Each must have a failing-first spec.

1. A reader identity exists only from a token verified with the key of the article's own host,
   or from a session minted from one. No parameter can select the key, host, reader or account.
2. The reader session is honoured only by `/embed/reader/*` and never sets `current_user`.
3. Nothing can be posted as, or read as, an existing account before its owner confirms; staff
   accounts are never linked or signed in through the embed.
4. A comment is created only on an article of the session's host that the reader can read;
   every refusal before that point is indistinguishable and returns no topic data.
5. No reader-specific or restricted content is ever written to the shared cache.
6. Team abilities are bounded by `topic_embeds.embeddable_host_id` and current group
   membership; choosing a category grants nothing.
7. No team-reachable response contains an email or IP address.
8. No fetch reaches loopback, link-local or metadata addresses; private addresses are reachable
   only for an admin-marked intranet host's own name; refused fetches store no content.
9. Sign-in keys, reader tokens, sessions and hand-over codes are never logged, and the signing
   key cannot be recovered from storage.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Open risks (K1–K7) and the decisions that need confirmation from the PM, eng
lead and embedding maintainer are listed at the end of [research.md](./research.md).
