# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Turn the read-only embed into a place to comment. A host site passes a signed **reader token** to the embed; the server verifies it per request against the host's sign-in key, links (host, reader id) to a forum account, and lets that account post through the normal post pipeline. Restricted-category articles show only the count and teaser to anyone who cannot read the category, and are never served from a shared cache. Each `EmbeddableHost` gains a **host team** (a group) that runs the host through a new host page (key, commenting, sign-in URL, feed, category, status, reporting, CSV) and moderates only that host's articles. Feed polling is added to core, keyed by host. An admin-only Intranet flag lets one host's own domain through the SSRF guard.

Technical approach, all within existing Discourse conventions (details in [research.md](./research.md)):

- Rails: new columns on `embeddable_hosts`, three small new tables (keys, reader links, feed results), Service objects for team/admin actions, an `EmbedReaders` library for token verification and linking, new actions on `EmbedController`, Guardian and Reviewable extensions scoped by host-article membership (not by category), a scheduled job for feed polling.
- Frontend: a user-menu "Embedding" entry, a host page under the main app (FormKit, ui-kit), and team/intranet fields in the existing Admin > Embedding host form. The embed itself stays server-rendered (ERB plus `public/javascripts/embed.js`).
- No JSON:API Kit change or use is needed (see Constitution Check).

## Technical Context

**Language/Version**: Ruby on Rails (repo Ruby/Rails versions); JavaScript/Glimmer (`.gjs`) frontend with Ember; plain JS for `public/javascripts/embed.js`

**Primary Dependencies**: Existing core: `Service::Base`, Guardian, `PostCreator`/`NewPostManager`, `FinalDestination` and `SSRFDetector`, `DistributedCache`, `RateLimiter`, `StaffActionLogger`, `Reviewable`, `UserAvatars`, FormKit, ui-kit. Ruby stdlib `OpenSSL`/`ActiveSupport::MessageEncryptor` and the `jwt` gem already bundled (confirm in Phase 0 task); `Nokogiri` for feed parsing (already used by `TopicEmbed`).

**Storage**: PostgreSQL via migrations (new columns on `embeddable_hosts` and `topic_embeds`; new tables `embeddable_host_keys`, `embed_reader_links`, `embeddable_host_feed_checks`); Redis for rate limits and one-time handoff tokens

**Testing**: RSpec (models, services, requests, jobs, system with page objects) and QUnit for frontend, per the repo's testing skills

**Target Platform**: Discourse server (Linux) plus browsers (Safari, Firefox, Chrome) inside a cross-site iframe

**Project Type**: Web application (Rails backend and Ember frontend in a single repository)

**Performance Goals**: p95 comment page render under 300 ms; at most one full public render per article per minute at 40,000 views/min (SC-004)

**Constraints**: No third-party cookies for embed identity; restricted comment text never in a shared cache; no email/IP exposure to host teams; feature off by default

**Scale/Scope**: Hosts in the tens per site; feed up to 5 MB and 100 new entries per poll; readers in the hundreds of thousands

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The binding rules are the repository's `CLAUDE.md` and `.skills/`, which are used as the gate list:

| Rule | Status |
|------|--------|
| JSON:API Kit is owned by `@Flink` (`CODEOWNERS`); no framework change without owner approval | PASS. The plan neither changes nor depends on the Kit. Existing embed endpoints are not Kit endpoints, so the new ones follow `EmbedController` and `Admin`/app controller patterns. No `/lib/json_api_kit`, `/app/controllers/json_api_kit`, `config/initializers/json_api_kit.rb` or `config/api_changes` file is touched. |
| `lib/service.rb` and `lib/service/` are owned by `@Flink` | PASS. Services are authored with the existing `Service::Base` API only. |
| Business logic in Service objects, not controllers | PASS (team actions, key rotation, CSV export are services). |
| Guardian for authorization; `user.guardian` shorthand | PASS. New Guardian methods, no ad-hoc checks. |
| Security: SSRF via `FinalDestination`, no TLS weakening, XSS-safe output | PASS. Feed, article and avatar fetches go through `FinalDestination`; the Intranet exception is scoped, exact-hostname and admin-only. |
| Site settings via `discourse-site-settings` skill | PASS. Four settings in the `embedding` area, admin-only, with descriptions. |
| Migrations via `discourse-migration` skill | PASS (to be followed in tasks). |
| FormKit, ui-kit, BEM, translatable sentence-case strings | PASS. |
| HTTP codes (204/200/201) | PASS, see contracts. |
| Types for platform code, model `Fields` interface updated when serializer output changes | Applies to the embedding admin model (`frontend/discourse/admin/models/embedding.ts`). Included in tasks. |
| Tests per RSpec / QUnit skills | PASS (see Project Structure). |

**Post-design re-check**: PASS. The one risk, moderation scoping, is resolved by scoping on host-article membership instead of `category_moderation_groups` (research R5), so the spec's category-restriction fallback is not needed.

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
├── checklists/
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
db/migrate/                                  # new columns and tables (one migration each concern)
config/site_settings.yml                     # 4 settings, area: embedding
config/locales/{server,client}.en.yml        # strings
config/routes.rb                             # embed + embedding host routes

app/models/
├── embeddable_host.rb                       # team, key helpers, associations, validations
├── embeddable_host_key.rb
├── embed_reader_link.rb
├── embeddable_host_feed_check.rb
└── topic_embed.rb                           # embeddable_host_id

lib/embed_readers/                           # token verifier, linker, avatar, identity (embed-only)
lib/embed_feed/                              # fetcher, RSS/Atom/sitemap parser, importer
lib/guardian/embed_host_guardian.rb          # host-team moderation predicates (mixed into Guardian)
lib/final_destination/ssrf_detector.rb       # scoped allowed-host override (small, opt-in)

app/controllers/embed_controller.rb          # session, comment create/update/destroy, handoff
app/controllers/embedding_hosts_controller.rb# host page actions for team members
app/controllers/embed_continue_controller.rb # one-time handoff landing
app/views/embed/                             # comments (+ restricted teaser, comment box)
app/services/embeddable_host/                # Update, RotateKey, RetireKey, ExportCommenters, ...
app/serializers/embedding_host_*_serializer.rb
app/jobs/scheduled/poll_embeddable_host_feeds.rb
app/jobs/regular/poll_embeddable_host_feed.rb
app/jobs/regular/fetch_embed_reader_avatar.rb
public/javascripts/embed.js                  # token hand-off, comment box, Sign in to comment

frontend/discourse/app/
├── routes/embedding-host.*                  # host page route
├── components/embedding/*                   # host page sections (FormKit)
├── lib/user-menu/embedding-*                # user menu entry
frontend/discourse/admin/components/admin-embedding-host-form.gjs  # team + intranet fields
frontend/discourse/admin/models/embedding.ts                       # Fields and type test

spec/{models,services,requests,jobs,lib,system}/ and spec/system/page_objects/pages/
docs/developer-guides/docs/ ...              # reader token docs and Node/PHP/Python samples (FR-038)
```

**Structure Decision**: Single Rails and Ember repository; the feature belongs in core (hosts, Guardian, review queue and SSRF protections are core). Logic lives in `lib/embed_readers`, `lib/embed_feed` and `app/services/embeddable_host/`. The existing `plugins/discourse-rss-polling` is not reused: it is tag/category-driven and not host-scoped (R8).

## Complexity Tracking

No constitution violations. The notable additions, each justified in research.md: a separate key table (rotation with grace period), a `topic_embeds.embeddable_host_id` column (host-article scoped moderation without per-request URL matching), and a scoped SSRF allowance (Intranet host).
