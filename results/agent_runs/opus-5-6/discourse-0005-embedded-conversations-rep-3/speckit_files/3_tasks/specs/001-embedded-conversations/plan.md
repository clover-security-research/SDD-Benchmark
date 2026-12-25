# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Readers signed in on a host site can comment inside the embed, and each host gets a team that configures and moderates it.

- **Sign-in**: the host's server signs a short JWT. The embed exchanges it for a host-limited session held in memory and sent as a header, so no cookies are involved.
- **Reading**: visitors keep the cached `/embed/comments` page. Reader content uses separate, never-cached endpoints.
- **Permissions**: a reduced guardian lets readers comment only on that host's articles. A narrow guardian predicate gives teams moderation of those same articles.
- **Existing accounts**: a member confirms once, on an unframeable forum page or by emailed link, before a host can sign them in.
- **Feeds**: each host is checked in its own job, under an address policy that permits only approved internal addresses.

Reasons and rejected options are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby on Rails 8.1; JavaScript and TypeScript (`.gjs`, `.ts`) on Ember 7.3; Node 22.22 or later

**Primary Dependencies**: Existing Discourse stack. `jwt` 3.3 becomes a direct dependency (already in the lockfile). No new npm packages

**Storage**: PostgreSQL (five new tables, new columns on `embeddable_hosts` and `topic_embeds`); Redis for the visitor fragment, one-time links, rate limits and jobs

**Testing**: RSpec (unit, request, service, system) and QUnit

**Target Platform**: Linux server; current Safari, Firefox and Chrome with third-party cookies blocked

**Project Type**: Web application, in core (not a plugin)

**Performance Goals**: 95% of comment pages under 300 ms at 40,000 views per minute of one article; about one fresh preparation per minute per variant

**Constraints**: Zero-downtime migrations; unchanged behaviour when off; reader content never in a shared cache; tokens and keys never in addresses or logs

**Scale/Scope**: 51 requirements, 8 stories; about 4 controllers, 12 services, 3 jobs, 3 Ember areas

No NEEDS CLARIFICATION items remain.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `CLAUDE.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Business logic in services, thin controllers | Pass | Pass: `app/services/embed_conversations/`; rate limits in controllers |
| Authorization through Guardian | Pass | Pass: every rule is a guardian method |
| Outbound requests validated at every hop, TLS checks kept | Pass | Pass: policy applies per hop and at connection (R14) |
| No unsafe HTML | Pass | Pass: escaped templates; `DOMParser`, not `innerHTML` |
| Zero-downtime migrations | Pass | Pass: additions only; backfill in a job |
| ui-kit, FormKit, BEM, translatable strings | Pass | Pass |
| Model types follow the server | Pass | Pass: update `embedding.ts` and `user.ts` with the serializers |
| JSON:API Kit unchanged without owner approval | Pass | Pass: not used |
| Core does not name plugins | Pass | Pass: applies to code, comments and docs |

No violations, so no gate needs justifying.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── reader-token.md
│   ├── embed-messages.md
│   └── http-api.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

`*` marks an existing file to change.

```text
app/
├── controllers/
│   ├── embed_controller.rb *                   # teaser, visitor fragment
│   ├── embed_conversations_controller.rb       # /embed/session, /embed/conversation
│   ├── embed_accounts_controller.rb            # confirm and continue pages
│   ├── embedding_hosts_controller.rb           # host pages
│   ├── embed_reader_links_controller.rb        # preferences
│   ├── concerns/email_login_checks.rb          # extracted from session_controller.rb *
│   └── admin/embeddable_hosts_controller.rb *
├── models/
│   ├── embeddable_host.rb *, topic_embed.rb *, group.rb *, user.rb *
│   ├── reviewable.rb *, reviewable_queued_post.rb *, email_token.rb *, user_history.rb *
│   └── embeddable_host_key.rb, embed_reader_link.rb, embed_created_account.rb,
│       embed_comment.rb, embeddable_host_feed_entry.rb
├── services/
│   ├── embed_conversations/                    # see "Services" below
│   ├── problem_check/embed_host_teams.rb
│   └── staff_action_logger.rb *, user_merger.rb *, user_anonymizer.rb *
├── jobs/
│   ├── scheduled/poll_embed_feeds.rb
│   ├── regular/{poll_embed_host_feed,import_embed_feed_entry,assign_topic_embed_hosts}.rb
│   ├── regular/{notify_reviewable,pull_hotlinked_images,download_avatar_from_url}.rb *
│   └── onceoff/assign_all_topic_embed_hosts.rb
├── serializers/                                # host, key status, link, report
├── mailers/user_notifications.rb *             # confirmation email
├── views/embed/{comments.html.erb *,_comments,_teaser,_comment_box}.html.erb
└── assets/stylesheets/embed.scss *

lib/
├── embed_conversations/
│   ├── reader_token.rb                         # verification
│   ├── session.rb                              # issue and read
│   ├── ticket.rb                               # confirm and continue
│   ├── article.rb                              # find the article, check its host
│   ├── visitor_fragment.rb                     # single-flight cache
│   ├── address_policy.rb                       # internal addresses
│   ├── feed_parser.rb                          # RSS, Atom, sitemap
│   └── spreadsheet_safe.rb
├── embed_reader_guardian.rb
├── guardian/embed_guardian.rb                  # host team predicates
├── guardian/{topic,post,user}_guardian.rb *
├── final_destination.rb *, final_destination/{http,ssrf_detector}.rb *
├── auth/default_current_user_provider.rb *     # ownership proven on login
├── new_post_manager.rb *, topic_view.rb *, post_creator.rb *, post_action_creator.rb *, post_destroyer.rb *
└── validators/embed_approved_internal_addresses_validator.rb

public/javascripts/embed.js *
frontend/discourse/
├── scripts/js/embed-application.js *, embed-conversation.js
├── admin/components/admin-embedding-host-form.gjs *, admin/models/embedding.ts *
└── app/
    ├── routes/app-route-map.js *, routes/{embedding,embed-account}/
    ├── templates/{embedding,embed-account}/, templates/preferences/security.gjs *
    ├── components/embedding/, components/modal/flag.gjs *, components/topic-admin-menu.gjs *
    ├── components/user-menu/profile-tab-content.gjs *
    └── models/user.ts *

config/{routes.rb,site_settings.yml,locales/{client,server}.en.yml} *
db/migrate/, db/structure.sql *
docs/developer-guides/docs/06-general-guides/   # token examples and embed options
spec/, frontend/discourse/tests/                # mirrors the above
```

**Structure Decision**: Core web application, following the existing layout. Domain code sits under one `EmbedConversations` namespace; changes to shared classes are kept to small hooks.

## Design

### Services

| Service | Responsibility |
|---|---|
| `SignInReader` | Token to status: find the link, create an account, or require confirmation |
| `ApproveHost`, `RemoveLink` | Owner decisions, including "all hosts" |
| `SendConfirmation`, `RedeemConfirmation` | Emailed links |
| `CreateComment`, `UpdateComment`, `DeleteComment` | Re-check the article, access, topic state and trust level, then use the normal posting classes |
| `UpdateHostSettings` | Team-editable fields only |
| `RotateKey`, `RevokeKeys` | Key lifecycle |
| `CheckFeed` | Fetch, parse, record status, enqueue entries |

### Request flow

1. `embed.js` loads `/embed/comments`, the visitor page. It contains public host details only.
2. The embed announces readiness; the host page replies with the token.
3. `POST /embed/session` verifies the token and returns a session or `confirmation_required`.
4. `GET /embed/conversation` re-checks access and returns the list and comment box, which replace the visitor content.
5. Each write repeats step 4's checks on the server, then returns the refreshed list.

### Host team permissions

`can_moderate_embed_article?(topic)` is added to exactly these:

| Capability | Where |
|---|---|
| Close and open, pin, unlist | Explicit methods replacing the shared alias (R12) |
| Delete and recover comments | `can_delete_post?`, `can_recover_post?`, `PostDestroyer#can_moderate_this_topic?` |
| Hide comments | Flag with "take action" in `PostActionCreator`; "hide" in the review queue |
| See hidden and deleted comments | `can_see_post?`, `filter_visible_posts`, `reviewable_post_scope` |
| Review queue | `can_see_review_queue?`, `Reviewable.viewable_by`, `can_review_topic?`, reviewer notifications |

It is **not** added to archive, split/merge, move, edit, change owner, staff notes, topic deletion, user suspension, silencing or deletion. `can_review_topic?` also feeds the category-review exemption in `NewPostManager` and `PostDestroyer`; specs must cover both.

The member's host ids load once per guardian, and nothing is queried when the feature is off.

### Highest risks

| Risk | Control | Proof |
|---|---|---|
| Restricted comments reach a visitor | Separate uncached endpoints; access checked before choosing a fragment | Order-and-timing matrix with the anonymous cache enabled |
| Key holder acts as a member | Confirmation, `DENY` framing, exact account match | Tokens for staff, staged, inactive and secondary emails |
| Unproven email gains trust | `EmbedCreatedAccount` checked in `email_confirmed?` | Domain groups, both on creation and through the group job |
| Embed session gains staff powers | `EmbedReaderGuardian` | Admin, moderator and TL4 accounts with watched words and closed topics |
| Requests to internal services | Policy at each hop and on the resolved IP | Redirect, rebinding, IPv6 and metadata addresses |
| Team powers spread | Named permissions only | Test every row above, and every exclusion |

## Delivery Order

Each phase can be released with the setting off.

| Phase | Contents | Stories |
|---|---|---|
| 0. Foundations | Settings, tables, article-to-host assignment, address policy, guardian hooks | |
| 1. First release | Tokens, sessions, commenting, confirmation, teaser. Admins can generate a key and turn on commenting | US1, US2, US3 |
| 2. Teams | Team assignment, host page, moderation, logging | US4, US5 |
| 3. Feeds | Checking, import, status, intranet hosts | US6, US7 |
| 4. Reporting and rollout | Report, commenter list, admin notice, token examples, load check | US8 |

US1, US2 and US3 must be enabled together: commenting without confirmation or the teaser would be unsafe.

The token examples (FR-051) are needed by beta partners, so write them in phase 1 even though they are published in phase 4.

## Before Implementation

- Sofia Lindqvist and Arjun Mehta should confirm decisions D1 to D4 in the spec.
- Partners on DiscourseConnect should know that readers sign in on the forum before their first comment (R9).

## Complexity Tracking

No gate violations. The two largest additions are listed because reviewers will ask about them.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `EmbedReaderGuardian` | One posting rule is waived and staff powers are removed | `skip_guardian` waives every check |
| `embed_created_accounts` separate from links | Unproven ownership must outlast the link and host | A flag on the link disappears with it, and the email would then count as confirmed |
