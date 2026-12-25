# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Extend Discourse's existing embedding (`EmbeddableHost`, `EmbedController`, `TopicEmbed`, `public/javascripts/embed.js`) so that readers signed in on a host site can comment inside the embed, members-only articles keep members-only comments, and each host is run by a **host team** (an ordinary `Group`).

Technical approach (details and rejected alternatives in [research.md](research.md)):

- **Reader token**: an RS256 JWT signed by the host with a private key the forum generates and shows once. The forum stores only the public key (current plus previous for 1 hour), so keys cannot be read back (FR-034). The embed sends it as a bearer credential on dedicated embed endpoints. It is never a cookie and never a forum session.
- **Reader link**: new `embeddable_host_readers` table (unique `host_id` + `host_reader_id`) mapping to a `User`. Created under a lock, so concurrent first use creates one account.
- **Commenting**: embed endpoints create posts via `PostCreator` with a narrowly scoped Guardian extension (embedded article of the token's host, topic readable, topic open).
- **Members-only**: the comments endpoint resolves an *audience* (`public` or a digest of the reader's groups that can read the category). Shared caching is keyed by audience. Token-bearing responses are never put in the shared anonymous cache.
- **Host team**: `embeddable_hosts.team_group_id`, `Guardian#can_manage_embeddable_host?`, a non-admin `EmbeddingHostsController` with a user-menu entry and a host page. Admin UI gains the team and Intranet fields.
- **Team moderation**: reconciled into the existing `category_moderation_groups` rows (marked as managed by embedding) from the set of all hosts, so existing Guardian and review-queue paths work unchanged. Reconcile is idempotent and runs after host save and destroy.
- **Feed polling**: scheduled job fans out per-host regular jobs. These fetch through `FinalDestination` (SSRF-protected) and reuse `TopicEmbed.import`. Intranet hosts get a narrowly scoped, admin-only private-network allowance.
- **Reporting and export**: SQL aggregates over posts in embedded topics, with a CSV of public profile fields plus the host reader id.
- **Rollout**: gated by `embed_conversations_enabled` (default off), as the first feature using the repository's upcoming-change/site-setting conventions (see `discourse-site-settings` skill).

## Technical Context

**Language/Version**: Ruby on Rails (repository version), PostgreSQL, Redis; JavaScript/Glimmer (`.gjs`) and TypeScript for platform-level frontend code; vanilla ES5-style `public/javascripts/embed.js` (no build step)

**Primary Dependencies**: existing `jwt` gem (already in `Gemfile.lock`), stdlib `rss` and `nokogiri` (both already in `Gemfile`), `FinalDestination`, `PostCreator`, `TopicEmbed`, `Group`, `CategoryModerationGroup`, `Reviewable`, `StaffActionLogger`, `Service::Base`, FormKit, ui-kit `d-*` components. No new gems.

**Storage**: PostgreSQL. Three additive migrations (host columns, reader links table, moderation-group marker column). Redis for locks and short caches. No new key material stored in clear.

**Testing**: RSpec (`bin/rspec`) for models, services, requests and system specs. QUnit (`bin/qunit`) for the host page and user menu. Lint with `bin/lint --fix <files>`.

**Target Platform**: Discourse web app, Linux server. The embed runs in a cross-origin iframe on third-party hosts with third-party cookies blocked.

**Project Type**: Web application, with Rails backend and Ember frontend in one monorepo.

**Performance Goals**: embed comments p95 < 300 ms (SC-006). At most one full render per minute per distinct audience for a hot article. Feed poll fans out per host so one slow feed cannot delay others.

**Constraints**: no third-party cookies; token bearer never creates a login by itself. Feeds limited to 5 MB and 100 new entries per check. Excerpts limited to 2,000 characters. Team members never receive email or IP data. SSRF protections kept for non-intranet hosts.

**Scale/Scope**: 6 user stories, 34 functional requirements. Front-page articles of 40,000 views per minute. Hosts per site in the tens.

All former NEEDS CLARIFICATION items are resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. The repository's `CLAUDE.md` is used as the de facto gate set.

| Gate (source) | Status | Notes |
|---|---|---|
| Business logic in `Service::Base` services, thin controllers | Pass | Reader sign-in, key rotation, host update, feed poll, moderation sync, comment create and export are services. |
| JSON:API Kit is owned by `@Flink`; change only on owner request | Pass | The Kit is not touched. Endpoints use the existing controller style. If a need arises, stop and refer the engineer to `@discourse/dev-xp`. |
| Guardian for authorization, `user.guardian` shorthand | Pass | New `can_manage_embeddable_host?` and an embed-reader post permission. |
| Security: SSRF via `FinalDestination`, no TLS weakening, no `innerHTML`, strong params | Pass | Feed, article and avatar fetches all use `FinalDestination`. Intranet exception is admin-only. |
| Migrations via `discourse-migration` skill | Pass (to follow) | Additive and nullable or defaulted. |
| Site settings via `discourse-site-settings` skill | Pass (to follow) | Five new settings. |
| HTTP codes: 201 create, 204 no content | Pass | See [contracts/](contracts/). |
| Frontend: ui-kit, FormKit, BEM, translatable strings, no empty backing classes | Pass (to follow) | |
| Tests via the rspec and QUnit skills | Pass (to follow) | |
| No plugin or library names in core comments | Pass | |

Post-design re-check (after Phase 1): no violations. Complexity Tracking is empty. One residual risk is recorded in research R-12: moderation reach of category group moderators must be verified against FR-022.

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
│   ├── embed-endpoints.md
│   └── host-team-endpoints.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
app/
├── models/
│   ├── embeddable_host.rb                  # team_group, key fields, intranet flag, feed status; moderation sync hooks
│   ├── embeddable_host_reader.rb           # NEW reader link
│   └── category_moderation_group.rb        # managed_by_embedding marker
├── services/
│   ├── embeddable_host/{update,rotate_key,sync_moderation,poll_feed}.rb      # NEW
│   └── embed_reader/{authenticate,create_comment,continue}.rb                # NEW
├── controllers/
│   ├── embed_controller.rb                 # reader-aware comments, count; teaser
│   ├── embed_reader_controller.rb          # NEW: session, comments create/update/destroy, continue
│   └── embedding_hosts_controller.rb       # NEW: team-facing host pages, key, feed status, stats, CSV
├── serializers/embeddable_host_{team,stats}_serializer.rb                   # NEW; extend admin serializer
├── views/embed/                            # comments template: teaser, comment box, sign-in button
└── jobs/
    ├── scheduled/poll_embeddable_host_feeds.rb  # NEW fan-out
    └── regular/poll_embeddable_host_feed.rb     # NEW per host
lib/
├── embed_reader_token.rb                   # JWT verify (RS256, iat/exp/max lifetime, key window)
├── guardian/embed_reader_guardian.rb       # scoped comment right; Guardian#can_manage_embeddable_host?
└── embeddable_host_feed.rb                 # RSS/Atom/sitemap parse, size and entry limits
config/{routes.rb,site_settings.yml,locales/{server,client}.en.yml}
db/migrate/2026122xxxxxxx_*.rb              # 3 additive migrations
db/structure.sql                            # regenerated by the migrations
public/javascripts/embed.js                 # token handoff via postMessage, sign-in button, callback
frontend/discourse/
├── app/routes/embedding-host*.js, templates/, components/embedding-host-*.gjs
├── app/lib/user-menu/                      # Embedding entry
└── admin/components/admin-embedding-host-form.gjs   # team and intranet fields
spec/{models,services,requests,lib,system}/   # per component; fabricators for host and reader
frontend/discourse/tests/{acceptance,integration}/   # host page, user menu
```

**Structure Decision**: Single Discourse monorepo. Server code follows existing Rails/Service conventions. Team-facing UI is a new non-admin Ember route group. The embed iframe keeps using server-rendered templates in `app/views/embed` plus `public/javascripts/embed.js`, so no new frontend bundle is introduced for third-party pages.

## Complexity Tracking

No constitution violations to justify.
