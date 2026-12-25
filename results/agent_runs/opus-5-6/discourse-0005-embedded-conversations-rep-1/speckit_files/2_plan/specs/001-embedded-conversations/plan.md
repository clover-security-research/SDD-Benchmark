# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Readers signed in on a host site can comment in the classic Discourse embed. Each host can be run and moderated by a group of non-staff members.

- **Sign-in**: the host page passes a signed token to the iframe by `postMessage`. The iframe exchanges it for an encrypted session held in memory. No cookies are used.
- **Reading**: everyone shares one page rendered for an anonymous visitor. Personal elements and members-only comments arrive in separate, uncacheable requests.
- **Accounts**: a new email gets a new account. An existing account is linked only after its holder approves on the forum.
- **Host teams**: rights attach to article topics through a stored article-to-host link, never to categories.
- **Feeds and private networks**: core gains a bounded feed importer and a strict outbound address policy.

The work is in Discourse core, behind one setting that is off by default. [research.md](./research.md) explains each decision.

## Needs confirmation

Work can start without these answers, but they should be settled before the phase shown.

| Question | Why it matters | Before |
|---|---|---|
| Do the PM and engineering lead accept the spec's eight departures from the PRD? | The first three change what design partners were promised | Phase 2 |
| What exact names does the PRD give for token claims, embed options, settings and log entries? | The PRD is not in this repository, so [R16](./research.md#r16-names-the-prd-fixes) uses provisional names. Hosts will code against them. | First host integration |
| On login-required forums, is it right to show visitors the teaser? | The spec does not cover this. Today the embed redirects to login. | Phase 3 |
| Is 5,000 new accounts per host per hour enough? | Too low blocks a launch, too high weakens protection against a leaked key | Release |

## Technical Context

**Language/Version**: Ruby 4.0 and Rails (server); JavaScript and Glimmer `.gjs`, with TypeScript for existing typed models (client); plain JavaScript in the iframe and host page

**Primary Dependencies**: Existing: Rails, Sidekiq, Ember, FormKit, ui-kit, Nokogiri, MessageBus. `jwt` becomes a direct `Gemfile` dependency; it is already locked at 3.3.1. Nothing else is added.

**Storage**: PostgreSQL (six new tables, nine new columns on two tables); Redis for cached list HTML, rate limits and single-use references

**Testing**: RSpec (requests, services, models, guardians, jobs, system specs), QUnit for host pages, one load test

**Target Platform**: Linux server; current Safari, Firefox and Chrome with third-party cookies blocked

**Project Type**: Web application: existing Rails server and Ember client

**Performance Goals**: 95% of embed pages and session calls under 300 ms; at 40,000 views a minute of one article, about one list render per minute per locale

**Constraints**: No third-party cookies; no reader-specific or restricted content in any shared cache; no token in an address or log; no change while the setting is off; zero-downtime migrations

**Scale/Scope**: 9 user stories, 60 requirements, 4 new controllers, 1 new Ember page, additions to the guardians, review queue, anonymous cache and outbound fetching

No NEEDS CLARIFICATION items remain. The questions above have working answers.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's `CLAUDE.md` and skills were used as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Business logic in `Service::Base` services, thin controllers | Pass | Pass. Rate limits stay in controllers. |
| Authorisation through Guardian | Pass | Pass. One new predicate, applied method by method ([permissions](./contracts/permissions.md)). |
| POST, PUT or DELETE for state changes, with CSRF protection | Exception | Justified below |
| Outbound requests through `FinalDestination`; every hop validated; TLS never weakened | Pass | Pass. Stricter than today for host-chosen addresses. |
| Safe migrations, generated timestamps, no application code or rows | Pass | Pass. Article ownership is filled by a job. |
| ui-kit, FormKit, BEM and translatable strings | Exception | Justified below for the iframe only |
| Model types follow serializer changes | Pass | Pass. `User` gains `embed_hosts`. |
| No N+1 queries; indexes for new lookups | Pass | Pass. Adds the missing `topic_embeds.topic_id` index. |
| JSON:API Kit not modified | Pass | Pass. Not used. |
| Specs for each behaviour; lint before hand-off | Pass | Pass. See [quickstart](./quickstart.md). |

No unjustified violations.

## Design Overview

### Reading and commenting

```text
host page              iframe (forum origin)              forum
   │                         │  GET /embed/comments         │
   │                         │─────────────────────────────►│ shared copy: anonymous view only
   │◄── ready ───────────────│                              │
   │─── token ──────────────►│  POST /embed/reader/session  │
   │    (origin checked)     │─────────────────────────────►│ article → its host → that host's keys
   │                         │◄── account, session, list ───│ link → user state → can see topic?
   │                         │  POST /embed/reader/comments │
   │                         │─────────────────────────────►│ every check again, then NewPostManager
   │                         │◄── refreshed list ───────────│
```

### Rules the implementation must keep

1. **The article decides the host.** The server goes from topic to `topic_embeds.embeddable_host_id` to that host's keys. The request never names the host to use. Null ownership grants nothing.
2. **`GET /embed/comments` never contains anything personal.** For commenting hosts it is rendered as an anonymous visitor, even when a forum cookie is present.
3. **Every reader call checks everything again**, including account state and category access.
4. **A token never leads to a forum session**, a link to an existing account, or a change to an existing account.
5. **Team rights are added one guardian method at a time.** `is_category_group_moderator?` and the shared group-moderator alias are not touched.
6. **Addresses chosen by a host team are fetched only under the strict address policy.**
7. **Nothing works while the setting is off**, including links, sessions, team rights and jobs.

### Security specs that must exist before release

- Restricted content: every order of member, non-member and visitor, with the anonymous cache on, asserting on the full response body (SC-005).
- A valid key with any email: no link, no use, no username and no session without approval (SC-006).
- Every guardian method in the permissions contract, granted and not granted, for own article, other host's article, ordinary topic in the same category, moved topic and private message (SC-012).
- Every host team response, the CSV and the staff log, searched for member emails and IP addresses (SC-011).
- Address policy: redirect, DNS change between checks, IPv6, IPv4-mapped IPv6, other port, forum hostname, metadata addresses.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── embed-script.md      # token, page options, messages
│   ├── reader-api.md        # iframe endpoints, connecting, continuing
│   ├── host-api.md          # host page, commenter list, admin
│   └── permissions.md       # host team rights
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

`+` is new, `~` is changed.

```text
app/
├── controllers/
│   ├── ~ embed_controller.rb                     # shared page, teaser, status
│   ├── + embed_readers_controller.rb             # /embed/reader/*
│   ├── + embed_connections_controller.rb         # approval page and preferences
│   ├── + embed_continuations_controller.rb       # /embed-continue/*
│   ├── + embed_hosts_controller.rb               # host page JSON and CSV
│   └── ~ admin/embeddable_hosts_controller.rb    # team, intranet
├── models/
│   ├── ~ embeddable_host.rb, topic_embed.rb, reviewable.rb, reviewable_queued_post.rb,
│   │     user.rb, user_history.rb, group.rb, category.rb
│   └── + embeddable_host_key.rb, embed_reader_link.rb, embed_connection_request.rb,
│         embed_comment.rb, embeddable_host_feed_check.rb,
│         embed_host_daily_stat.rb
├── services/
│   ├── + embedded_conversations/                 # reader/sign_in, comment/{create,update,destroy},
│   │                                             # connection/{request,approve,remove}
│   ├── + embed_hosts/                            # update_settings, generate_key, revoke_keys, change_team
│   └── ~ staff_action_logger.rb, user_merger.rb, user_anonymizer.rb, user_destroyer.rb
├── jobs/
│   ├── regular/   + assign_embed_article_hosts.rb, check_embed_feed.rb, download_embed_reader_avatar.rb
│   │              ~ notify_reviewable.rb, pull_hotlinked_images.rb
│   └── scheduled/ + enqueue_embed_feed_checks.rb, clean_up_embed_connection_requests.rb
├── serializers/   + embed_host_serializer.rb   ~ embedding, embeddable_host, current_user
├── views/embed/   ~ comments.html.erb   + _comment_list, _comment_box, teaser
└── assets/stylesheets/  ~ embed.scss   + embed host page styles
lib/
├── + embedded_conversations.rb
├── + embedded_conversations/     # reader_token, session, secret_box, comment_list, comment_guardian,
│                                 # article_host, access_epoch, address_policy, feed_document, commenter_report
├── + guardian/embed_host_guardian.rb
└── ~ guardian/{topic,post,user}_guardian.rb, new_post_manager.rb, post_action_creator.rb, post_merger.rb,
      topic_retriever.rb, middleware/anonymous_cache.rb, content_security_policy/default.rb,
      final_destination.rb, final_destination/ssrf_detector.rb
frontend/discourse/
├── scripts/js/          ~ embed-application.js
├── app/routes, templates, components/embed-host/   + host page, connect page, continue prompt
├── app/components/      ~ user-menu/profile-tab-content.gjs, modal/flag.gjs
├── app/templates/preferences/  ~ apps.gjs              # connected hosts
├── app/models/          ~ user.ts
└── admin/               ~ embedding host form and list
public/javascripts/      ~ embed.js
config/                  ~ routes.rb, site_settings.yml, global_settings.yml, locales/{server,client}.en.yml
db/migrate/              + new tables, new columns, concurrent indexes
docs/developer-guides/docs/06-general-guides/   + 06-embedded-conversations.md   # host integration guide
spec/, frontend/discourse/tests/   # mirror the paths above; system specs in spec/system/embedded_conversations/
```

**Structure Decision**: Extend the existing Rails and Ember application in core. Server logic that is not a service lives in `lib/embedded_conversations/`, so other files need only small, named calls to it. The classic embed stays free of Ember.

## Delivery Phases

Each phase can be merged with the setting off. Phases 2 to 4 are the first releasable version and **must ship together**: the specification requires safe linking and restricted reading before any host goes live.

| Phase | Contents | Stories |
|---|---|---|
| 1. Foundations | Settings, tables, article ownership and its job, keys, `can_manage_embed_host?`, access epoch in the page cache, admin team field | none |
| 2. Sign-in | Token, messages between page and iframe, session, account creation and limits, avatar, connection approval, preferences | 2, part of 1 |
| 3. Reading | Shared list, teaser, restricted list, login-required forums | 3 |
| 4. Commenting | Comment box, create, edit, delete, held comments, reply-rule waiver | 1 |
| 5. Host page | User menu, settings, key controls, category rule, team changes | 4 |
| 6. Moderation | Guardian methods, review queue, notifications, flag dialog | 5 |
| 7. Feeds | Address policy, importer, status. The strict policy also covers articles, images and avatars. | 6 |
| 8. Continue, intranet, reports | These three are independent of each other | 7, 8, 9 |
| 9. Release | Integration guide, admin notice, load test, accessibility check, name check | none |

Until phase 5, an admin sets up a host through the JSON endpoints or console. Avatar download in phase 2 needs the strict address policy, so that part of phase 7 is built with it.

## Requirement Coverage

| Requirements | Where designed |
|---|---|
| FR-001 to FR-003, FR-013 to FR-016 | [embed-script](./contracts/embed-script.md), [reader-api](./contracts/reader-api.md), R3 to R6 |
| FR-004 to FR-012 | R9, R10, R19, [reader links](./data-model.md#embed_reader_links-reader-link) |
| FR-017 to FR-022 | R11, [comments](./contracts/reader-api.md#comments) |
| FR-023 to FR-028 | R6 to R8 |
| FR-029 to FR-032 | R13 |
| FR-033 to FR-041 | [host-api](./contracts/host-api.md), R4, [state changes](./data-model.md#state-changes) |
| FR-042 to FR-045 | [permissions](./contracts/permissions.md), R12 |
| FR-046 to FR-051 | R14, R15 |
| FR-052 to FR-056 | [host-api](./contracts/host-api.md), R18, [staff log](./data-model.md#staff-action-log) |
| FR-057 to FR-060 | R2, [settings](./data-model.md#settings), phase 9 |

SC-001 and SC-010 can be measured only after release. SC-001 needs to know how often people start to join a conversation, so first use of the comment box or sign-in button is [counted per host and day](./data-model.md#embed_host_daily_stats-daily-totals), without identifying anyone.

## Main Risks

| Risk | Response |
|---|---|
| Restricted comments reach a shared cache | Personal calls are never GET. The shared page is always rendered as anonymous. Order-of-access specs run with the cache on. |
| A guardian change grants too much | Named method list with granted and not-granted specs. Shared aliases are left alone. |
| A host's key leaks | Immediate revocation, account limit, no linking without approval, no forum session |
| Stored article ownership goes out of date | Cleared in the same transaction as the change. Null grants nothing. |
| Changes to core posting and fetching affect other features | New behaviour applies only when a guardian or address policy is passed in. Existing specs must pass unedited. |
| Host pages cached with a token inside | Stated first in the integration guide. Short token lifetimes are recommended. |

## Complexity Tracking

| Exception | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `/embed/reader/*` skips Rails CSRF checks | The iframe has no usable session cookie to hold a CSRF token | These calls use no ambient credential, ignore cookies and check `Origin`. Requiring a CSRF token would bring back the third-party cookie problem. |
| Iframe comment box does not use ui-kit or FormKit | The classic embed is server-rendered and has no Ember | Loading the Ember app for every article view would endanger the 300 ms goal and the shared page |
| Stored `embeddable_host_id` duplicates what the address implies | Review queue, reports and feeds must filter by host in SQL | Path rules are Ruby regular expressions and cannot be matched safely in PostgreSQL |
| Two caches for the public list | The page cache varies by full `Referer`, so campaign links cause repeated renders | The page cache alone misses SC-004; the list cache alone sends every view to Rails |
