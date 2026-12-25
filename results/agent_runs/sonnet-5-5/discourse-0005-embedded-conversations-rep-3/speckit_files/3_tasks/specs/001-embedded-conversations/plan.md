# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Extend Discourse's existing embedding (`EmbedController`, `EmbeddableHost`, `TopicEmbed`, `public/javascripts/embed.js`) so a host-site reader can comment inside the iframe without cookies. The host signs a short-lived HS256 reader proof. The embed exchanges it for a short-lived embed session token that only the embed's own endpoints accept. Readers are linked to forum accounts per host and reader id. Posting goes through the normal `PostCreator`, with a narrow bypass of the category-posting permission. Restricted topics are never served from a shared cache. Each host gains a host team (a group) that runs a host page, gets category-moderator rights via `CategoryModerationGroup`, and manages a feed poller, an Intranet flag (admin-only), reporting and a privacy-safe commenter CSV. Everything is behind `embed_conversations_enabled` (default off).

Technical approach:

- New models and tables only where the spec needs them: reader links, feed-check state, managed moderation grants.
- Business logic in `Service::Base` services.
- Plain Rails controllers and serializers, using the existing JSON endpoints and the admin `EmbeddableHost` serializers. No JSON:API Kit change (see Constitution Check).
- A small Glimmer host page and user-menu entry in the Ember app.
- A tiny script in the iframe (embed layout) for the proof exchange, reader view and comment box.

## Technical Context

**Language/Version**: Ruby 3.x on Rails (repo's pinned version), TypeScript/JavaScript with Glimmer (`.gjs`) on Ember

**Primary Dependencies**: existing `jwt` gem (already in `Gemfile.lock`; add to `Gemfile` explicitly if not a direct dependency), stdlib `rss` (already in Gemfile), Nokogiri (sitemaps), `FinalDestination` / `FinalDestination::HTTP`, `PostCreator`, `UserAvatar`, `UserCreator`/`User.new` creation rules, `StaffActionLogger`, `DistributedMutex`, Sidekiq scheduled jobs

**Storage**: PostgreSQL. New migrations for new columns on `embeddable_hosts`, and new tables `embeddable_host_reader_links` and `embeddable_host_managed_moderation_grants`. Key material is stored as encrypted/digest values (see research R3).

**Testing**: RSpec (`bin/rspec`: models, services, requests, jobs, system specs with page objects), QUnit (`bin/qunit`: host page, user-menu entry)

**Target Platform**: Linux server (Rails app), modern browsers inside a third-party iframe (Safari/Firefox/Chrome with third-party cookies blocked)

**Project Type**: Web application (Rails backend + Ember frontend in one monorepo)

**Performance Goals**: comment page p95 < 300 ms; 40k views/min on one article with no per-reader work for visitors and unrestricted topics (SC-006); feed topic within poll interval + 2 min (SC-007)

**Constraints**:

- No cookies inside the embed.
- Restricted data is never shared-cacheable.
- Host teams never see email or IP (FR-038).
- Feed fetches go through `FinalDestination` with SSRF checks at every hop.
- Feed body is capped at 5 MB, 100 new entries per check, and a 2,000-character excerpt.
- Per-host failures are isolated.

**Scale/Scope**: tens of hosts per site; up to 100 new entries per host per check; hundreds of thousands of reader links

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it defines no project-specific gates. The binding gates for this plan are the repository's `CLAUDE.md` rules, evaluated here:

| Gate | Status | Notes |
|---|---|---|
| JSON:API Kit is owner-controlled (`CODEOWNERS`: `@Flink`, `/lib/json_api_kit/`, etc.) | PASS | No Kit change planned. New endpoints use ordinary controllers, not the Kit. If implementation finds the Kit is required, stop and escalate to `@discourse/dev-xp`. Do not edit Kit paths. |
| Services for business logic (`Service::Base`) | PASS | Reader sign-in, comment creation, host settings, key rotation, moderation sync, feed check and report export are services. |
| Guardian for authorization | PASS | `Guardian#can_manage_embeddable_host?(host)` for team and admin; existing `can_see_category?` / `can_see?` for read access. |
| Security: SSRF, TLS, secrets, XSS | PASS | See research R3, R6, R7. Avatars and feeds use `FinalDestination`. Intranet bypass is scoped to one host and admin-only. |
| Site settings via `config/site_settings.yml` | PASS | `embed_conversations_enabled`, `embed_proof_max_age_hours`, `embed_feed_poll_minutes`, `embed_comment_box_min_trust_level`. |
| HTTP codes (204/201/200 per CLAUDE.md) | PASS | See contracts. |
| Migrations skill | TO FOLLOW | Load `.skills/discourse-migration` before writing migrations. |
| Frontend: ui-kit, FormKit, BEM, translatable strings, no empty backing classes | TO FOLLOW | Apply in implementation. |
| No plugin or library names in core comments/docs | PASS | Existing feed-polling plugin is not reused. Core owns this feature. |
| Model types follow the server | TO FOLLOW | Update `EmbeddableHost` `Fields` interface and type test if that frontend model is typed. |

**Post-design re-check (after Phase 1)**: PASS. No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── reader-proof.md
│   ├── embed-endpoints.md
│   ├── host-page-api.md
│   └── embed-js-options.md
├── checklists/requirements.md
└── tasks.md          # created later by /speckit-tasks
```

### Source Code (repository root)

```text
config/site_settings.yml                     # 4 new settings (+ client-safe flags)
config/routes.rb                             # embed session/comments/continue; /embedding-hosts API
config/locales/{server,client}.en.yml
db/migrate/*                                 # columns, reader links, managed grants

app/models/embeddable_host.rb                # team, key accessors, flags, callbacks
app/models/embeddable_host_reader_link.rb
app/models/embeddable_host_managed_moderation_grant.rb
app/models/user_history.rb                   # new action types (embed host settings/key/team/export)
lib/embed_reader_proof.rb                    # verify HS256 proof (pure, no I/O)
lib/embed_session_token.rb                   # issue/verify embed session token
lib/embed_feed/{fetcher,parser}.rb           # RSS/Atom/sitemap parsing, size caps
lib/guardian/embeddable_host_guardian.rb     # included in Guardian
app/services/staff_action_logger.rb       # new log_* methods for host events

app/services/embed_conversations/
├── sign_in_reader.rb        # proof -> link -> account (+avatar)
├── create_comment.rb
├── update_host_settings.rb  # team/admin fields, audit
├── rotate_key.rb
├── sync_moderation_grants.rb
├── check_feed.rb            # one host
└── export_commenters.rb
app/jobs/scheduled/embed_feed_poller.rb      # fans out
app/jobs/regular/embed_check_feed.rb         # per-host, isolated
app/jobs/regular/embed_sync_moderation_grants.rb
app/controllers/embed_controller.rb          # session, reader view, comment, continue
app/controllers/embedding_hosts_controller.rb# team-facing host page API + CSV
app/controllers/admin/embeddable_hosts_controller.rb  # team + intranet fields
app/serializers/embedding_host_*_serializer.rb
app/views/embed/comments.html.erb            # teaser, reader hook, comment box mount
public/javascripts/embed.js                  # new options, postMessage proof relay
frontend/discourse/app/components/user-menu/ # Embedding entry
frontend/discourse/app/routes|controllers|templates/embedding-host*  # host page
frontend/discourse/admin/components/admin-embedding-host-form.gjs    # team picker, intranet
frontend/discourse/tests/                    # QUnit

spec/{models,lib,services,jobs,requests,system}/...
spec/fabricators/embeddable_host_*.rb
docs/developer-guides/docs/.../embed-reader-proof.md   # token docs (Node, PHP, Python samples)
```

**Structure Decision**: Single Rails monolith with Ember frontend, following existing core layout. New server logic lives in services and `lib/` value objects; the iframe script stays tiny and framework-free like the current embed layout.

## Complexity Tracking

No constitution violations to justify.
