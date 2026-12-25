# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Readers signed in on a host site are recognised in the embedded comments and comment under the article; each embeddable host gets a host team (an ordinary group) that runs its key, settings, feed and moderation; members-only articles keep members-only comments. Everything sits behind `embed_conversations_enabled`, off by default.

Technical approach, in one paragraph: the host page hands the forum a short-lived HS256 reader token by **form POST into the iframe**, so the token is never in an address and the per-reader page is never in the shared anonymous cache. The forum verifies the token against the host's encrypted sign-in key, resolves or creates a **reader link** to a forum account (existing accounts need the owner's one-time confirmation; staff are never signed in), and issues an **embed session** held in Redis and sent back in a request header — never a cookie and never a forum sign-in. Comments go through `NewPostManager` with every normal check; the only rule set aside is the category's "who may create posts", and only for the one article topic. "Article of a host" becomes a stored fact (`topic_embeds.embeddable_host_id`), and commenting scope, team moderation, the review queue, feed updates and reports are all defined on it. Team moderation is **computed** in Guardian from current group membership and that stored link; nothing is written to category moderation groups. Feed checks and article imports run through one fetch wrapper that pins requests to the host's own domain at every hop, with an admin-only, per-request allowance for approved intranet hosts.

Details and the alternatives rejected are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby 3.x on Rails (as locked in `Gemfile.lock`); JavaScript/TypeScript with Ember and Glimmer (`.gjs`/`.gts`) in `frontend/discourse`; plain ES5-compatible JavaScript for `public/javascripts/embed.js`, which runs on host pages

**Primary Dependencies**: existing only — `jwt` 3.3.1 (already locked; to be declared in `Gemfile`), bundled `rss` gem, Nokogiri, `ActiveSupport::MessageEncryptor`, `FinalDestination` / `FinalDestination::HTTP`, `NewPostManager`, `PostRevisor`, `PostDestroyer`, `Service::Base`, Sidekiq jobs, `RateLimiter`, `DistributedMutex`, FormKit and ui-kit on the frontend. No new npm or gem versions.

**Storage**: PostgreSQL (new columns on `embeddable_hosts` and `topic_embeds`; new tables `embed_host_keys`, `embed_reader_links`, `embed_feed_checks`); Redis for embed sessions, hand-off codes and rate limits. See [data-model.md](./data-model.md).

**Testing**: RSpec (`bin/rspec`: model, lib, service, job, request and system specs), QUnit (`bin/qunit`), `pnpm lint:types`, `bin/lint`

**Target Platform**: Discourse core server (Linux); evergreen browsers; the embed runs as a third-party iframe, so it must work with third-party cookies blocked and without a storage-access prompt

**Project Type**: Web application — a Rails monolith with an Ember frontend, plus a standalone script served to host pages. The feature is built in core, not as a plugin.

**Performance Goals**: 95% of comment page loads under 300 ms; an article at 40,000 views per minute causes no measurable slowdown for forum users (SC-004). Visitor traffic stays on the existing one-minute anonymous cache; per-reader pages cost one Redis read, a fixed set of indexed lookups and one bounded `TopicView`.

**Constraints**: no reader-specific response in any shared cache (FR-030); no token or key in addresses or logs (FR-018); every outbound request refused for internal addresses at every hop and at connect time (FR-047); per-request re-evaluation of reader standing (FR-016); feed checks bounded to 5 MB, a time limit and 100 new entries (FR-051); additive migrations only; no change to the JSON:API Kit.

**Scale/Scope**: sites with tens to hundreds of hosts and two admins; front-page articles; 8 user stories, 61 functional requirements. Roughly: 3 migrations, 3 new models, about 12 service and lib classes, 3 controllers (1 extended, 2 new), 4 jobs, a guardian module, about 6 frontend routes and components, 4 settings.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The gates below are taken from the repository's own rules in `CLAUDE.md`, which are binding for work in this checkout, and from the two framing properties of the spec.

| # | Gate | Source | Before research | After design |
|---|------|--------|-----------------|--------------|
| G1 | No change to the JSON:API Kit without its owner's approval | `CLAUDE.md`, `CODEOWNERS` | PASS — not needed | PASS — conventional controllers and serializers only (research R14) |
| G2 | Business logic in service objects, not controllers | `CLAUDE.md` Services | PASS | PASS — `app/services/embeddable_host/*`, `lib/embed_conversations/*` |
| G3 | Authorisation through Guardian; state changes by POST/PUT/DELETE; CSRF | `CLAUDE.md` Security | PASS | PASS — new guardian module; embed endpoints carry no ambient credential (header session), forum endpoints keep CSRF; hand-off redeem checks `Origin` |
| G4 | Outbound requests through `FinalDestination`, every hop validated, TLS never weakened | `CLAUDE.md` Security | PASS | PASS — single fetch wrapper (research R11); intranet allowance is scoped to one hostname per call and does not touch TLS |
| G5 | No `innerHTML`, escaped output | `CLAUDE.md` Security | PASS | PASS — reader view is server-rendered; excerpt, names and addresses rendered as escaped text |
| G6 | Input validated on the server, strong parameters, length limits | `CLAUDE.md` Security | PASS | PASS — separate parameter lists for team and admin; limits in data model |
| G7 | Correct response codes (204 for no-content, 201 for creation) | `CLAUDE.md` HTTP | PASS | PASS — see [contracts/http-api.md](./contracts/http-api.md) |
| G8 | Migrations follow the migration skill; queries avoid N+1 | `CLAUDE.md` | PASS | PASS — additive migrations; preload lists in tasks |
| G9 | UI from ui-kit and FormKit, BEM, translatable sentence-case strings; serializer changes update the model `Fields` type and type test | `CLAUDE.md` JavaScript and UI | PASS | PASS — noted against each frontend item and in the contracts |
| G10 | Host teams gain nothing beyond their own host | spec, Overview | PASS | PASS — scope is the stored article link everywhere (research R6, R9, R10) |
| G11 | Readers' email and IP never reach host teams | spec, Overview | PASS | PASS — dedicated serializers and exporter; request specs assert absence |

No violations, so Complexity Tracking is empty.

One point for whoever owns governance: the constitution should be filled in (`/speckit-constitution`) so that later features are checked against stated principles and not against an inference from `CLAUDE.md`.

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
│   └── http-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; the rest are existing files that change.

```text
Gemfile                                             # declare gem "jwt" (version already locked)
config/site_settings.yml                            # 4 settings, embedding area
config/routes.rb                                    # embed reader, hand-off, embed-hosts, embed-links
config/locales/server.en.yml, client.en.yml         # strings, setting descriptions, log action names

db/migrate/
├── + ..._add_conversation_fields_to_embeddable_hosts.rb
├── + ..._add_embeddable_host_id_to_topic_embeds.rb
└── + ..._create_embed_host_keys_reader_links_feed_checks.rb

app/models/
├── embeddable_host.rb                              # team, validations, manageable_by, own_url?
├── topic_embed.rb                                  # sets embeddable_host_id on import
├── + embed_host_key.rb
├── + embed_reader_link.rb
├── + embed_feed_check.rb
├── reviewable.rb                                   # viewable_by and notify_users: team branch
├── user.rb                                         # embed_host_team_member?
└── user_history.rb                                 # new actions

lib/embed_conversations/                            # +
├── key_vault.rb                                    # encrypt/decrypt sign-in keys
├── reader_token.rb                                 # HS256 verification and claim rules
├── reader_resolver.rb                              # token -> link/user, creation, pending links
├── embed_session.rb                                # Redis record, issue/find/expiry
├── reader_context.rb                               # per-request standing checks + guardian
├── handoff.rb                                      # one-time codes, eligibility
├── host_fetcher.rb                                 # pinned-domain, size- and time-bounded fetch
├── feed_parser.rb                                  # RSS, Atom, sitemap; rejects DOCTYPE
├── commenter_list.rb                               # CSV rows, formula-safe
└── stats.rb

lib/guardian.rb                                     # includes the new module; embed_comment_topic_id
lib/guardian/+ embed_host_guardian.rb               # team membership, host management, team moderation
lib/guardian/topic_guardian.rb, post_guardian.rb    # explicit team branches (research R10); post-create exception
lib/final_destination/ssrf_detector.rb              # with_allowed_internal_host (thread-scoped)

app/services/embeddable_host/                       # + Service::Base objects
├── update_settings.rb
├── set_team.rb
├── rotate_key.rb
├── revoke_keys.rb
└── check_feed.rb
app/services/embed_conversations/                   # +
├── create_comment.rb
├── update_comment.rb
├── destroy_comment.rb
└── confirm_reader_link.rb
app/services/staff_action_logger.rb                 # log_embed_host_* (explicit field lists)
app/services/user_merger.rb, user_anonymizer.rb, user_destroyer.rb   # reader link clean-up

app/controllers/
├── embed_controller.rb                             # POST comments, create/update/destroy, hand-off, teaser
├── + embed_hosts_controller.rb
├── + embed_reader_links_controller.rb
└── admin/embeddable_hosts_controller.rb            # team_group_id, intranet_approved; filtered logging

app/serializers/
├── embeddable_host_serializer.rb                   # admin fields
├── + embed_host_serializer.rb                      # team view
├── + embed_feed_check_serializer.rb
└── current_user_serializer.rb                      # embed_host_count

app/views/embed/
├── comments.html.erb                               # shared by GET and POST; partials below
├── + _comment_list.html.erb, _comment_box.html.erb, _teaser.html.erb, _reader_notice.html.erb
app/views/embed_reader_links/+ confirm.html.erb
app/mailers/user_notifications.rb                   # confirm_embed_reader_link
app/assets/stylesheets/embed.scss                   # comment box, teaser, notices (BEM)

app/jobs/
├── scheduled/+ poll_embed_feeds.rb
├── scheduled/+ purge_embed_conversations.rb        # expired previous keys, stale pending links
├── regular/+ check_embed_feed.rb
├── regular/+ backfill_topic_embed_hosts.rb
└── regular/+ update_embed_reader_avatar.rb

public/javascripts/embed.js                         # readerToken, onSignIn, setReaderToken, strict origin checks
frontend/discourse/scripts/js/embed-application.js  # comment box, edit/delete, sign-in button, hand-off form

frontend/discourse/app/
├── routes/+ embed-hosts.js, embed-hosts/index.js, embed-hosts/show.js
├── templates/+ embed-hosts/index.gjs, embed-hosts/show.gjs
├── components/embed-host/+ settings-form.gjs, key-panel.gjs, feed-status.gjs, stats.gjs
├── components/user-menu/profile-tab-content.gjs    # Embedding link
└── components/user-preferences/+ embed-reader-links.gjs   # pending links on the account page
frontend/discourse/admin/
├── components/admin-embedding-host-form.gjs        # team group, intranet approval
├── models/embedding.ts                             # Fields type
└── templates/admin-embedding/index.gjs             # notice for hosts without a team (FR-004)

spec/
├── fabricators/+ embed_host_key, embed_reader_link, embed_feed_check
├── models/, lib/embed_conversations/, lib/guardian/, lib/final_destination/
├── services/embeddable_host/, services/embed_conversations/
├── jobs/
├── requests/embed_controller_spec.rb, + embed_hosts_controller_spec.rb, + embed_reader_links_controller_spec.rb,
│            admin/embeddable_hosts_controller_spec.rb, reviewables_controller_spec.rb
└── system/+ embed_conversations_spec.rb, + embed_host_page_spec.rb, admin_embeddable_hosts_spec.rb
frontend/discourse/tests/                           # QUnit for host page components, type tests
```

**Structure Decision**: The feature is built into core following the layout already used by embedding (`EmbedController`, `EmbeddableHost`, `TopicEmbed`, `public/javascripts/embed.js`, Admin > Embedding), because the spec says it ships in core and because it has to change core's Guardian, review queue and outbound-request layer. New domain code that is not a model, controller or service lives under `lib/embed_conversations/`; operations with validation and permissions are `Service::Base` objects under `app/services/`. The embed stays server-rendered ERB with a small script, as today; the host page for teams is an ordinary Ember route in `frontend/discourse/app`. The full-app embed mode and the RSS polling plugin are left untouched.

## Design Overview

### Phasing by user story

| Order | Scope | Stories | Depends on |
|-------|-------|---------|------------|
| 0 | Foundations: settings, migrations, models, `topic_embeds.embeddable_host_id` and its backfill, key vault, team assignment in admin, `EmbeddableHost.manageable_by` | all | — |
| 1 | Reader token, resolver (new accounts), embed session, reader context, `POST /embed/comments`, comment create/edit/delete, `embed.js` changes, sign-in button | US1 | 0 |
| 2 | Existing-account links and confirmation, staff exclusion, email-privilege handling, avatar job, merge/anonymise/destroy hooks | US2 | 1 |
| 3 | Teaser on the cached GET, restricted rendering on the reader POST, cache tests | US3 | 1 |
| 4 | Host page for teams: list, settings, key generate/rotate/revoke, category choice, logging, user-menu link | US4 | 0 |
| 5 | Team moderation in Guardian and the review queue | US5 | 0 |
| 6 | Fetch wrapper, intranet allowance, feed parser, feed jobs, feed status on the host page | US6 | 4 |
| 7 | Hand-off | US7 | 1, 2 |
| 8 | Stats and commenter list | US8 | 4 |

US1 and US2 are both P1. US1 on its own never links a token to an existing account (it reports `link_pending`), so shipping phase 1 before phase 2 is safe.

### Request flow for a signed-in reader

```text
host page (embed.js)
  └─ form POST reader_token + embed_url ──► EmbedController#reader_comments
        1. feature on? host from Origin/Referer and embed_url
        2. ReaderToken.verify (HS256, current or previous key, claims, lifetime)
        3. ReaderResolver → link + user | link_pending | not_allowed
        4. EmbedSession.issue (Redis, TTL = token remainder)
        5. ReaderContext → Guardian(user) → TopicView or teaser
        6. render HTML, Cache-Control: no-store, private
iframe script
  ├─ create/edit/delete comment  ── header Discourse-Embed-Session ──► JSON endpoints → services
  ├─ re-render after a change    ── form POST embed_session ─────────► same action as above
  └─ Open full discussion        ── code via header, redeem by form POST (new tab) ──► forum session
```

### Where each cross-cutting rule is enforced

| Rule | Single place it lives |
|------|-----------------------|
| Feature switch (FR-001) | `before_action` in the three controllers; early return in jobs; guardian module returns empty sets |
| Token validity (FR-006) | `EmbedConversations::ReaderToken` |
| Host binding (FR-007) | `EmbedController` (origin and URL) + `ReaderContext#article_topic!` (stored host link) |
| Reader standing per request (FR-016) | `EmbedConversations::ReaderContext` |
| Comment acceptance (FR-023) | `EmbedConversations::CreateComment` policies, then Guardian |
| No shared cache for reader output (FR-030) | reader output only on POST and JSON endpoints, each setting `no-store`; a request spec runs with the anonymous cache on |
| Host page access (FR-035) | `EmbeddableHost.manageable_by(guardian)`; misses raise `Discourse::NotFound` |
| Team eligibility (FR-032, FR-033) | `Guardian#embed_team_host_ids` (current membership, group still closed) |
| Moderation scope (FR-043) | `Guardian#is_embed_host_team_moderator?(topic)` + the team branch of `Reviewable.viewable_by` |
| Outbound safety (FR-047, FR-048) | `EmbedConversations::HostFetcher` |
| No secrets in logs (FR-018, FR-060) | keys in their own table; logging from explicit field lists; `reader_token`, `embed_session`, `code`, `key` added to filtered parameters |
| No email or IP to teams (FR-055) | `EmbedHostSerializer`, `EmbedConversations::CommenterList`, specs on the review queue payload |

### Decisions made here on points the spec left to planning

Each is recorded with its reasoning in [research.md](./research.md).

1. Token delivery by form POST into the iframe (R1).
2. HS256 JWT; `host` claim is the host id (R2).
3. Keys encrypted in their own table (R3).
4. Embed session in Redis, sent in a header; revocation by a per-host epoch (R4).
5. Stored host link on `topic_embeds` as the definition of "article of a host" (R6).
6. Token-created accounts get an unconfirmed email token so email-based privileges wait for real verification; developer emails never get an account this way (R7).
7. One "account exists" message for ordinary, staff and staged accounts, so the embed does not reveal which emails are staff (R7).
8. Team moderation is computed, not granted; team "delete" covers comments, not the article topic or its first post; split/merge/move, editing others' posts and global pinning are excluded (R10).
9. Intranet approval is a thread-scoped allowance for one hostname, not an entry in the global internal-hosts setting (R11).
10. Hand-off in three steps with an `Origin` check and a decision made on a GET (R13).
11. FR-004 is an informational notice on Admin > Embedding (R17).

### Testing approach

- **Request specs** carry the security properties: token rejection matrix, host binding, comment scope, 404-equivalence for the host page, no email or IP in team-visible payloads, cache isolation with the anonymous cache enabled, hand-off replay and origin.
- **Lib and service specs** cover the token verifier, resolver (including concurrent first use), fetch wrapper (redirect to internal address, size cap, timeout, intranet allowance limited to one hostname), feed parser (DOCTYPE, malformed input) and the CSV writer.
- **Guardian and `Reviewable` specs** enumerate allowed and denied actions for a team member on an article of their host, another topic in the same category, and another host's article.
- **System specs** cover the embed in a real cross-origin iframe, the host page, and the admin form.
- The relevant skills are to be used when writing them: `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-service-authoring`, `discourse-migration`, `discourse-site-settings`, `discourse-frontend-conventions`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
