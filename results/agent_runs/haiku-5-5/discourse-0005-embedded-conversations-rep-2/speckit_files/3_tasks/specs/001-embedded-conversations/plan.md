# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` (feature directory name; no git branch is created by this step) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Decisions taken without a human answer are listed in [research.md](./research.md) under "Decisions taken without clarification".

## Summary

Readers who are signed in on a host site can read and post comments under the host's articles inside the Discourse embed. A reader token (HMAC-SHA256 JWT, signed with a per-host sign-in key) links a host reader identifier to one forum account, so comments are posted as that account. Members-only articles (topics in read-restricted categories) show only a count and a teaser to non-members. Each host gets a host team (an ordinary group) that manages the host page, the sign-in key, commenting, category, feed and moderation. Articles are imported from a feed on a schedule. Reporting and a privacy-safe commenter export complete the set.

Technical approach, grounded in the existing code:

- **Reuse** `EmbeddableHost` (host matching and cache), `EmbedController` (embed layout and visitor comment page), `TopicEmbed.import` (feed-to-topic import, content-hash updates, aliases), `PostCreator`/`PostRevisor`/`PostDestroyer` (rate limits, spam, watched words, length rules), `CategoryModerationGroup` (moderation rights), `StaffActionLogger`/`UserHistory` (audit), `FinalDestination` (SSRF-safe fetches), `UserNameSuggester`, `DownloadAvatarFromUrl`, `ExportCsvFile`, `Jobs::Scheduled`, and `ProblemCheck` (admin notice).
- **New** reader-facing JSON endpoints, separate from the visitor HTML page, so reader-specific data never enters the shared anonymous cache. Reader requests carry the token in a request header, so no third-party cookie is needed and no forum login is created.
- **New** host-team API and host page, built from ui-kit primitives and FormKit.
- **Schema additions**: host columns (team, commenting, sign-in URL, feed settings, encrypted keys, last feed result), a host-reader link table, a host event table for team-visible refusals, and `topic_embeds.embeddable_host_id` for per-host reporting.

## Technical Context

**Language/Version**: Ruby (Rails 8.1, `railties` 8.1.4.1) on the backend; JavaScript and TypeScript with Glimmer `.gjs`/`.gts` on the frontend (Ember 7.3, `ember-source ~7.3.0`).

**Primary Dependencies**: Existing core only: `jwt` 3.3.1 (present in `Gemfile.lock` as a transitive dependency; promoted to a direct `Gemfile` entry, see research R1), `rss` 0.3.3 and `nokogiri` (feed parsing, already in `Gemfile`), `ruby-readability` (already used by `TopicEmbed`), `FinalDestination` (SSRF-safe HTTP), Redis via `Discourse.redis` (single-use login tickets).

**Storage**: PostgreSQL. Schema changes are in `embeddable_hosts` and `topic_embeds`, plus two new tables (`embed_host_reader_links`, `embed_host_events`). Sign-in keys are encrypted at rest (research R2).

**Testing**: RSpec via `bin/rspec` (request specs, model specs, service specs, job specs, system specs under `spec/system`). QUnit via `bin/qunit` (components, services, acceptance tests). Lint via `bin/lint --fix`.

**Target Platform**: Linux server (Discourse web app and Sidekiq workers). Embeds run inside an iframe on the host's pages, in desktop and mobile browsers.

**Project Type**: Web application inside the Discourse monorepo (Rails backend, Ember frontend, `frontend/discourse`). No separate deployable.

**Performance Goals**: SC-004: visitor comment page p95 under 300 ms and no more than one forum render per minute per front-page article for visitors (served from the existing one-minute anonymous cache). Reader requests are uncached and must meet the same budget at p95 for the first page of comments.

**Constraints**:
- Visitor responses may use the existing one-minute shared cache. Any view that depends on the reader's account or category access must never be shared (FR-015, SC-005).
- Feed fetch: 5 MB maximum body, 100 new entries per check, 2,000-character response excerpt, SSRF checks on every redirect hop (FR-027, FR-030).
- Sign-in keys: encrypted at rest, shown once, previous key valid exactly one hour (FR-019, FR-041).
- Reader token lifetime: maximum configurable up to 168 hours, default 24 (FR-002, FR-036).
- The feature is off by default behind `embed_conversations_enabled` (FR-035).

**Scale/Scope**: Not stated in the spec. Assumption for planning: tens of embeddable hosts per site, each with a team of up to a few dozen people, and up to tens of thousands of reader links per site. The feed scheduler and the commenter export are sized for this and should be re-checked against real beta numbers.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles, sections or version. There are therefore no constitution gates to evaluate. The gates below come from `CLAUDE.md` and are the repository's enforced rules. The constitution is still a placeholder, so this is recorded as a gap in the Complexity Tracking section.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Framework changes go to the JSON:API Kit owner (`CODEOWNERS`, `CLAUDE.md`) | PASS | No change to `lib/json_api_kit/`, `app/controllers/json_api_kit/` or `config/initializers/json_api_kit.rb`. New endpoints use standard controllers and serializers. |
| Business logic outside controllers (`CLAUDE.md` Services) | PASS | Token verification, reader linking, team authorization, host settings and feed checks live in `Service::Base` services (`app/services/embed_*`) and models, not controllers. |
| Use ui-kit primitives and FormKit (`CLAUDE.md`) | PASS | Host page built from `d-page-header`, `d-page-subheader`, `d-table`, `d-empty-state`, `d-button`, `d-modal`; settings forms in FormKit. |
| Use BEM for CSS; sentence case; translatable strings (`CLAUDE.md`) | PASS | New stylesheets under `frontend/discourse/app/...` follow BEM; all strings go through `i18n`. |
| Migrations follow `.skills/discourse-migration` (`CLAUDE.md`) | PASS (to execute) | Migration skill must be loaded before writing migrations; the backfill of `topic_embeds.embeddable_host_id` runs as a post-deploy migration. |
| Site settings live in `config/site_settings.yml` (`CLAUDE.md`) | PASS | Five new settings in the `embedding` area (see data-model). |
| Use `FinalDestination` for outbound fetches and validate each redirect hop (`CLAUDE.md` Security) | PASS | Feed fetch and avatar download go through `FinalDestination` with `validate_uri` and redirect following. Intranet opt-in is an explicit, narrowly scoped option (research R5). |
| TLS not weakened; timeouts passed to `Net::HTTP.start` (`CLAUDE.md` Security) | PASS | No TLS change. Timeouts set by `FinalDestination::HTTP`. |
| Keys and secrets not logged; no XSS sinks (`CLAUDE.md` Security) | PASS | Keys are never written to `UserHistory` or events; comment bodies are cooked server-side; no `{{{ }}}` or `innerHTML`. |
| `create` returns 201; `update`/`delete` return 204 or 200 with a body (`CLAUDE.md` HTTP) | PASS | Comment and key creation return 201. Settings update returns 200 with the host. Delete returns 204. |
| Query performance: `includes`/`preload`, `exists?`, `find_each` (`CLAUDE.md` Database) | PASS (to verify in review) | Commenter export and per-host reporting use indexed joins on `topic_embeds.embeddable_host_id` and `embed_host_reader_links`; the feed scheduler uses `find_each`. |
| Spec Kit documents keep their Spec Kit names and Markdown format (task instruction) | PASS | Files are `plan.md`, `research.md`, `data-model.md`, `quickstart.md`, `contracts/*.md`. |

**Result**: No gate fails. Items marked "to execute" or "to verify" are carried into `tasks.md`.

**Post-design re-check**: Performed after Phase 1. The design still passes every gate above. The one new cross-cutting dependency is the requirement that `enable_category_group_moderation` be on (research R3); it is recorded as a validated precondition, not a violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md                         # This file (/speckit-plan output)
├── research.md                     # Phase 0 output: decisions, alternatives, verified code facts
├── data-model.md                   # Phase 1 output: schema, entities, state, validation
├── quickstart.md                   # Phase 1 output: how to run and validate end-to-end
├── contracts/
│   ├── reader-token.md             # Reader token claims, verification, key rotation
│   ├── embed-reader-endpoints.md   # Reader-facing JSON endpoints used inside the embed
│   └── host-team-endpoints.md      # Host team API, feed status, commenter export
├── checklists/
│   └── requirements.md             # Existing from /speckit-specify
└── tasks.md                        # Created later by /speckit-tasks (NOT created here)
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── embed_controller.rb                       # MODIFY: visitor comments page shows teaser for members-only topics
│   ├── embed_reader_controller.rb                # NEW: reader JSON endpoints (comments, create, edit, delete, handoff)
│   └── embedding_hosts_controller.rb             # NEW: host team API (list, show, update, sign-in keys, export)
├── models/
│   ├── embeddable_host.rb                        # MODIFY: team, commenting, sign-in key, feed columns; encrypts; team moderation sync
│   ├── embed_host_reader_link.rb                 # NEW
│   ├── embed_host_event.rb                       # NEW: team-visible activity (refused links, feed notes)
│   ├── topic_embed.rb                            # MODIFY: set embeddable_host_id on import
│   ├── user_history.rb                           # MODIFY: new action ids for team and key actions
│   └── problem_check/                            # NEW: admin notice for hosts without a team
├── services/
│   ├── embed_reader_token/                       # NEW: verify token, resolve host, enforce exp/iat/grace (Service::Base)
│   ├── embed_reader_link/                        # NEW: link or refuse per FR-003/FR-004; avatar update per FR-005
│   ├── embed_reader_comment/                     # NEW: create/edit/delete via PostCreator/PostRevisor/PostDestroyer
│   ├── embedding_host_update/                    # NEW: team/settings change with StaffActionLogger and moderation sync
│   ├── embedding_host_sign_in_key/               # NEW: generate/rotate with 1-hour previous key
│   └── embedding_host_export_commenters/         # NEW: CSV export job helper (no email, no IP)
├── jobs/
│   ├── scheduled/check_embed_feeds.rb            # NEW: every 5 minutes, selects hosts due per interval
│   ├── regular/check_embed_feed.rb               # NEW: fetch, parse, import up to 100 new entries
│   └── regular/import_embed_feed_entry.rb        # NEW: per-entry import for sitemap entries without body
├── serializers/
│   ├── embeddable_host_serializer.rb             # MODIFY: team-only fields gated
│   └── embed_reader_comment_serializer.rb        # NEW: username, name, avatar, badges, trust level, cooked body only
└── mailers/ (none)

config/
├── site_settings.yml                             # MODIFY: 5 settings in `embedding` area
├── routes.rb                                     # MODIFY: /embed/reader/*, /embedding/hosts/*
└── locales/client.en.yml, server.en.yml          # MODIFY: new strings

db/migrate/                                       # NEW: columns, tables, indexes, topic_embeds backfill (post-deploy)

lib/
├── guardian/embedding_host_guardian.rb          # NEW: can_manage_embeddable_host?, can_see_embedding_host? (team or admin)
├── final_destination/ssrf_detector.rb            # MODIFY (narrow): opt-in private-network allowance for intranet hosts
├── embed_reader_handoff.rb                       # NEW: single-use login ticket in Redis, GETDEL on exchange
└── middleware/anonymous_cache.rb                 # MODIFY (narrow): never cache responses to embed reader header requests

frontend/discourse/app/
├── components/embed-reader/                      # NEW: reader comment list, comment box, sign-in control, teaser
├── components/embedding-host/                    # NEW: host page sections (key, commenting, category, feed, reporting)
├── components/user-menu/embedding-section.gjs    # NEW: "Embedding" section listing hosts the user can manage
├── controllers/ and routes/ (embedding-hosts)    # NEW: /embedding and /embedding/:id
├── services/embed-reader-session.js              # NEW: holds the reader token in memory; attaches header to requests
├── instance-initializers/embed-reader-token.js   # NEW: receives token from host page via postMessage at load
├── lib/embed-mode.js                             # MODIFY: gate reader surface on embed_conversations_enabled
└── components/post/embedded.gjs                  # MODIFY: reader view path; visitor path unchanged

frontend/discourse/app/components/modal/
└── embed-auth-flow.gjs                           # EXISTING: unchanged (used by embed_full_app sign-in)

spec/
├── requests/embed_reader_controller_spec.rb      # NEW
├── requests/embedding_hosts_controller_spec.rb   # NEW
├── requests/embed_controller_spec.rb             # MODIFY: teaser for members-only, visitor cache unchanged
├── services/embed_reader_token/*_spec.rb         # NEW
├── services/embed_reader_link/*_spec.rb          # NEW
├── services/embedding_host_update/*_spec.rb      # NEW
├── jobs/scheduled/check_embed_feeds_spec.rb      # NEW
├── jobs/regular/check_embed_feed_spec.rb         # NEW
├── models/embeddable_host_spec.rb                # MODIFY
├── models/embed_host_reader_link_spec.rb         # NEW
├── lib/guardian/embedding_host_guardian_spec.rb   # NEW: includes restricted-category read audit (SC-005)
├── system/embed_reader_comments_spec.rb          # NEW
└── system/embedding_hosts_spec.rb                # NEW

frontend/discourse/tests/
├── integration/components/embed-reader/*-test.gjs # NEW
├── integration/components/embedding-host/*-test.gjs # NEW
└── acceptance/embedding-hosts-test.js             # NEW
```

**Structure Decision**: Extend the existing Discourse core structures rather than adding a plugin. The embed, embeddable host, topic embed, moderation and audit code already live in core. Reader and host-team surfaces are new controllers and components alongside their existing neighbours (`embed_controller.rb`, `admin/embeddable_hosts_controller.rb`, `components/post/embedded.gjs`). Gating is done by the `embed_conversations_enabled` site setting, so the feature ships in core without changing behaviour when it is off.

## Design Summary

### 1. Reader sign-in: token in the request, no forum login
- The host page sends the token to the embed iframe at load time through `postMessage` (FR-001). The embed keeps it in memory and attaches it to each reader request as a custom header. No cookie is set, so the cookie prompt in US1 does not arise.
- Every reader request verifies the token from scratch (`EmbedReaderToken` service): signature against the current key or the previous key within its one-hour window, `exp`, `iat`, `exp - iat <= max age`, and `host` matching the embeddable host the request is for. A rejected token returns a 401 with a reason the embed can show.
- Reader endpoints never set `current_user`. They act through `user.guardian` for the linked account, so a forum login cookie cannot override the reader identity and the embed never creates or extends a forum session (FR-007).
- Reader requests authenticate only with the custom header, never with cookies. A cross-site page cannot add that header without a CORS preflight that the forum does not allow, and a forged form post carries no reader token, so reader state changes need no separate CSRF token.

### 2. Identity linking
- `EmbedReaderLink` service: look up by `(embeddable_host_id, reader_identifier)`. If found, use that user (FR-003, FR-004). If not found, look for an account with the token's email (case-insensitive, unique index on `user_emails`). If one exists and has no link for this host, link it. If that account already has a different reader identifier on this host, refuse and write an `embed_host_events` row (FR-004, US2-6, edge case "second link refused"). Otherwise create the account with `UserNameSuggester` and the token's email marked verified.
- Avatar: when the token's `avatar` differs from the link's stored `last_avatar_url`, download through `DownloadAvatarFromUrl` with `FinalDestination` validation (FR-005).

### 3. Members-only articles
- Visitor HTML (`EmbedController#comments`) keeps the one-minute shared cache. When the topic is in a category that the visitor cannot see, it renders the count and the teaser "Members can join this conversation" instead of the TopicView (FR-014). Because it is rendered by the visitor guardian, a cached copy is already restricted (FR-015, SC-005).
- Reader JSON (`EmbedReaderController#comments`) is built with `Guardian.new(linked_user)`. It is never cached: it does not call `discourse_expires_in`, sets `Cache-Control: private, no-store`, and the anonymous-cache middleware does not store responses for requests carrying the reader header (research R4). A reader who is removed from a group sees the change on the next request (FR-016).

### 4. Host teams and moderation
- `EmbeddableHost` gains `team_group_id`. `EmbeddingHostGuardian` allows host-page access to admins and team members only (FR-018).
- Moderation: when a host has a team and a category, `EmbeddingHostUpdate` ensures a `CategoryModerationGroup` row exists for (host.category, team). It removes that row when the host loses its team or category, unless another host with the same team and category remains (FR-022). This relies on `enable_category_group_moderation`, which defaults to off; enabling `embed_conversations_enabled` requires it (research R3).
- Read access is not widened: `category_group_moderator_scope` is used by visibility filters. The planning audit found one path, `filter_visible_posts_without_topic_check` in `lib/guardian/post_guardian.rb`, that does not check topic read access for moderated topics. The design therefore requires either a fix in that path or a test proving the leak cannot occur (research R3, Risk 1).

### 5. Feed import
- A scheduled job runs every five minutes and enqueues `CheckEmbedFeed` for each host whose `feed_checked_at + feed_check_interval` has passed (FR-026, minimum 5 minutes).
- `CheckEmbedFeed` fetches with `FinalDestination` (max 5 redirects, 5 MB body cap enforced while streaming, private networks refused unless the host is intranet and the site setting allows it, FR-030). It parses RSS 2.0 and Atom 1.0 with the `rss` gem, and sitemap XML with Nokogiri (`lastmod`).
- Entries whose link does not belong to the host are dropped with `EmbeddableHost.record_for_url` (FR-026). Up to 100 new entries are imported with `TopicEmbed.import`, which already updates changed content by SHA-1 and avoids duplicates through aliases (FR-028, US5-3). Entries that are already imported are no-ops and do not count as new, so the next check continues where the last one stopped (edge case, 100-entry limit).
- Sitemap entries have no body, so each new entry is queued as `ImportEmbedFeedEntry`, which uses `TopicEmbed.import_remote` (the existing article fetch path) to keep the check itself bounded.
- The result (time, HTTP status or failure, entry count, first 2,000 characters, truncation flag) is written to the host row (FR-029).

### 6. Reporting and commenter export
- `topic_embeds.embeddable_host_id` is set on import and backfilled once, so "articles of this host" is an indexed join and does not depend on category sharing (research R6).
- Host page: comments per article and active commenters for the last 30 days, in the site time zone (FR-031).
- Commenter CSV: an async export through `ExportCsvFile`, one row per reader in the chosen period (maximum one year), with the identity and activity columns of the admin user export minus email and IP (FR-032, FR-033). The download is logged to `UserHistory` (FR-034).

### 7. Audit and admin
- New `UserHistory` action ids cover host team changes, sign-in key generation and rotation (no key values), setting changes and exports (FR-037).
- `ProblemCheck` shows an admin notice on sites with embeddable hosts but no team once the feature is on (FR-039).

## Risks

1. **Moderation scope may widen read access** (high). `filter_visible_posts_without_topic_check` ORs `moderated_topics` without a topic read check. A team member moderating a host category could see restricted posts through a path that skips the topic scope. Mitigation: a specific guardian audit test (SC-005, spec assumption on moderation) plus a fix or proof before enabling team moderation.
2. **`enable_category_group_moderation` is off by default** (medium). Team moderation depends on it, and enabling it changes moderation for the whole site. Mitigation: the feature enable path checks it and tells the admin what it changes (research R3).
3. **Encryption key derivation** (medium). Sign-in keys are encrypted with a key derived from `secret_key_base`. Rotating `secret_key_base` makes stored keys unreadable, so every host would need a new key. Mitigation: documented in the admin help and the rotation runbook; a recovery path regenerates keys through the team (research R2).
4. **Visitor cache and reader header** (medium). A visitor-cached HTML page could be served to a reader and the reverse. Mitigation: reader data never appears in HTML served with `discourse_expires_in`, and the reader header bypasses the anonymous cache (research R4).
5. **Spec gaps** (low, handled in plan). The spec refers to a "Reader Token section" that does not exist; claim names are pinned in `contracts/reader-token.md`. Open-question resolutions in the spec are followed as written.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution gate is violated. The constitution is an unfilled placeholder, so there are no constitution principles to justify against. The table records the design choices that add complexity beyond the minimum and why the simpler option was rejected.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two reader-facing endpoints (`embed/comments` HTML for visitors, `embed/reader/*` JSON for readers) | Reader data must never sit in a cache shared with visitors (FR-015, SC-005) | One HTML endpoint that varies by reader would either bypass the cache for everyone (breaks SC-004) or risk serving a reader's view to a visitor |
| Token in a request header, held in iframe memory | Avoids third-party cookies (no cookie prompt, US1) and avoids creating a forum session (FR-007) | A reader cookie or embed session table adds storage-access handling and state to revoke; the token is already short-lived and re-verified on every request |
| New `embed_host_events` table | Team must see refused links and feed notes, but `UserHistory` is staff-only (FR-004, edge case) | Showing staff history to team members would expose other staff actions (FR-018) |
| `topic_embeds.embeddable_host_id` column with backfill | Per-host reporting and export must not depend on category sharing (spec assumption: two hosts may share a category) | Joining on category would count articles of a second host sharing the category |
| Single-use login ticket for "Open full discussion" | US2-4 requires a forum login in a top-level tab, which FR-007 forbids inside the embed (research R7) | A forum login from the embed would violate FR-007; a shared URL with the token would leak the credential |
| Intranet opt-in added to `FinalDestination` | FR-030 requires per-host intranet access; the existing `allowed_internal_hosts` is site-wide | Adding every intranet host to the site-wide allowlist would open the whole site to fetches from those hosts |
