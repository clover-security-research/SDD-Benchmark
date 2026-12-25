# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` (feature directory name; no git branch was created by this step) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This plan was produced by the `/speckit-plan` workflow without a human to answer questions. Every choice the spec left open is recorded in [research.md](./research.md) with its rationale and rejected alternatives. Items marked **Review** there need a reviewer's confirmation before implementation.

## Summary

Readers signed in on a host site comment under the host's article inside the classic Discourse embed, as their own forum account. The forum links each host reader to an account by the host's stable reader identifier, creates accounts when needed, and keeps reader-specific views out of shared caches. Host teams (ordinary forum groups) manage their host without admin help: sign-in key, commenting, sign-in address, feed, category, and a commenter export. Moderation rights follow the host's category through the existing category-moderator mechanism. A scheduled poller imports new articles from RSS, Atom or sitemap feeds through the existing topic-embed import path.

The approach is a core change behind `embed_conversations_enabled`, built on existing pieces: `EmbedController`, `EmbeddableHost`, `TopicEmbed.import`, `PostCreator` (with `skip_guardian` for the create-permission exception), `CategoryModerationGroup`, `FinalDestination`, the bundled `rss` gem, and the already-locked `jwt` gem for HS256 reader tokens.

## Technical Context

**Language/Version**: Ruby on Rails (version pinned by the repository's Ruby toolchain) for the server; JavaScript and TypeScript for the Ember app (`.gjs`/`.gts` under `frontend/discourse/app`); plain ES2019-style JavaScript for the classic embed loader (`public/javascripts/`), which runs without the Ember bundle.

**Primary Dependencies**: Rails and ActiveRecord; `Discourse.redis` for short-lived state; `jwt` 3.3.1 (already locked, promoted to a direct `Gemfile` entry); `rss` (bundled); `nokogiri`; `FinalDestination` for outbound fetches; Ember/Glimmer with ui-kit (`d-*`) and FormKit on the frontend.

**Storage**: PostgreSQL: new columns on `embeddable_hosts`, new tables `embed_reader_links` and `embeddable_host_moderation_grants`. Redis: embed reader sessions (TTL bounded by token expiry), continue nonces (60 seconds), comment idempotency keys (60 seconds), feed-poll locks. No new storage technology.

**Testing**: RSpec (`bin/rspec`) for models, services, lib, request specs, jobs and system specs; QUnit (`bin/qunit`) for Glimmer components and acceptance flows. Test-writing rules are in `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: The Discourse web application (Linux server), its embed iframe in modern browsers (including Safari with third-party cookie blocking), and the host article page that loads the embed script.

**Project Type**: Web application feature inside the existing Discourse monolith (backend and Ember frontend in the same repository).

**Performance Goals**: SC-004: comment page under 300 ms at p95, including signed-in readers. SC-002: a new comment visible to its author within 2 seconds, 95% of the time. SC-005: at 40,000 views per minute on one article, at most one full render per minute and no measurable increase in forum load. SC-008: new feed articles have an open topic within 15 minutes, 95% of the time.

**Constraints**: No cookies or forum logins created by the embed session (FR-007). No email or IP address in any host-team view or export (FR-034, SC-009). Restricted-topic responses never shared through caches (FR-018, SC-006). Feed fetches obey the SSRF rules except for admin-enabled intranet hosts (FR-026, FR-031). Feed size at most 5 MB, at most 100 new entries per check (FR-029). Reader token lifetime at most 168 hours (FR-002). Everything off by default (FR-037).

**Scale/Scope**: Partner sites with up to about 14 editorial desks per host. Front-page articles up to 40,000 views per minute. Reader-linked accounts grow with commenters; one link row per reader per host.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status of the constitution**: `.specify/memory/constitution.md` still contains the unfilled template placeholders (`[PRINCIPLE_1_NAME]` and so on). It ratifies no principles, so it yields no gates of its own. The repository's `CLAUDE.md` is the effective rule set, so those rules are evaluated below. This is recorded here so the gap is visible; it is not treated as a pass of an unfilled constitution.

| Rule (CLAUDE.md unless noted) | Evaluation | Status |
|---|---|---|
| Understand context before changing core; build in core where the existing embed lives | Core, behind one flag (D1) | PASS |
| Use `pnpm` and `bundle`; `bin/rspec`, `bin/qunit`, `bin/lint` | Commands listed in quickstart | PASS |
| Extract business logic into `Service::Base` services | Services listed under Project Structure | PASS |
| Authorization through Guardian classes; `user.guardian` shorthand | `Guardian#can_manage_embeddable_host?` and existing `can_see?` (D10) | PASS |
| POST/PUT/DELETE for state changes; CSRF | Embed endpoints use the session header and skip the form-CSRF check the embed already skips; host-page endpoints use the normal CSRF path | PASS (see note) |
| HTTP codes: 201 for creates, 204 for deletes, 200 with body for actions | Contracts follow this | PASS |
| XSS: escaped output, no `innerHTML` with user data | Embed JS uses `textContent`; Ember templates use `{{}}` | PASS |
| TLS and SSRF: outbound fetches through `FinalDestination`, validated per hop | Feed fetch and avatar fetch (D12, D8) | PASS |
| Migrations via `.skills/discourse-migration` | Three migrations planned; `db/structure.sql` to be regenerated if the repo keeps it | PASS (in tasks) |
| Site settings via `config/site_settings.yml` with area and defaults | Five settings (D15) | PASS |
| Ember UI from ui-kit primitives; FormKit for forms | Host page (D17) | PASS |
| Classic embed page is plain JavaScript, not Ember | Deviation (D16) | JUSTIFIED: see Complexity Tracking |
| Core comments and docs never name plugins | Rule applied to all new comments | PASS |
| JSON:API Kit ownership (CODEOWNERS) | Not touched | PASS |
| Staff action log for every privileged change | `UserHistory` entries listed in data-model.md (FR-025, FR-036, FR-041) | PASS |
| Secrets never logged or serialised (FR-041) | Key ciphertext excluded from serializers; logs carry names only | PASS |

Note on CSRF: the embed controller already skips `verify_authenticity_token` because it is an iframe endpoint with no form session. The embed reader session header is the credential for those routes and is never read from a cookie, so there is no ambient authority for CSRF to exploit. Host-page routes use cookies and keep the normal CSRF protection.

**Gate result**: PASS, with one justified deviation recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions D1 to D19
├── data-model.md            # Phase 1 output: tables, records, state
├── quickstart.md            # Phase 1 output: validation and run guide
├── contracts/
│   ├── reader-token.md      # Host-facing token contract
│   ├── embed-api.md         # Embed HTTP endpoints
│   ├── host-api.md          # Host team and admin endpoints
│   └── embed-messages.md    # postMessage protocol between host page and iframe
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

Option: web application inside the existing monolith (backend in `app/` and `lib/`, Ember frontend in `frontend/discourse/app/`). No new top-level directories.

```text
# Backend: models and migrations
app/models/
├── embeddable_host.rb                          # changed: associations, validations, feed/key helpers
├── embed_reader_link.rb                        # new
└── embeddable_host_moderation_grant.rb         # new
db/migrate/
├── <ts>_add_conversation_fields_to_embeddable_hosts.rb   # new
├── <ts>_create_embed_reader_links.rb                     # new
└── <ts>_create_embeddable_host_moderation_grants.rb      # new

# Backend: lib
lib/embed_conversations/
├── reader_token.rb                 # HS256 JWT verification (D2)
├── feed_fetcher.rb                 # size-limited fetch through FinalDestination (D12)
└── feed_parser.rb                  # RSS 2.0, Atom 1.0, sitemap (D12)
lib/guardian/
└── embeddable_host_guardian.rb     # new: can_manage_embeddable_host?
lib/guardian.rb                     # changed: include the new guardian module

# Backend: services (Service::Base)
app/services/embed_conversations/
├── create_reader_session.rb        # token -> link -> Redis session (D4, D8)
├── link_reader.rb                  # find or create linked account, avatar (D8)
├── create_comment.rb               # visibility, trust, PostCreator skip_guardian (D7)
├── update_comment.rb               # edit within the forum's window
├── delete_comment.rb               # delete within the forum's window
├── continue_to_forum.rb            # single-use nonce for Open full discussion (D9)
└── commenter_export.rb             # CSV rows with public profile columns only (D14)
app/services/embeddable_hosts/
├── rotate_signin_key.rb            # generate or rotate, 1-hour previous key (D3)
├── sync_moderation_rights.rb       # CategoryModerationGroup and grants (D11)
└── poll_feed.rb                    # fetch, parse, import, record check (D12)

# Backend: controllers
app/controllers/
├── embed_controller.rb             # changed: visibility per session, no-store headers (D6)
├── embed_reader_sessions_controller.rb   # new: POST and DELETE /embed/reader-session
├── embed_comments_controller.rb          # new: POST, PUT, DELETE /embed/comments
├── embeddable_hosts_controller.rb        # new: team host page, settings, keys, exports
└── admin/embeddable_hosts_controller.rb  # changed: team_group_id, sync and audit

app/serializers/
└── embeddable_host_serializer.rb   # changed: allowlist fields only (no key ciphertext)

# Backend: jobs
app/jobs/scheduled/
└── poll_embeddable_host_feeds.rb   # new: every minute, enqueues due hosts (D12)
app/jobs/regular/
└── poll_embeddable_host_feed.rb    # new: per-host lock, runs PollFeed

# Backend: configuration and routes
config/site_settings.yml            # changed: five settings (D15)
config/routes.rb                    # changed: embed sub-routes, /embeddable-hosts routes
config/locales/server.en.yml        # changed: error messages, audit labels
config/locales/client.en.yml        # changed: UI strings
Gemfile, Gemfile.lock               # changed: jwt as a direct dependency (locked version)

# Embed views and scripts
app/views/embed/comments.html.erb   # changed: data attributes and loader for the comment box
public/javascripts/embed.js         # changed: postMessage token handoff and sign-in event
public/javascripts/embed-conversations.js   # new: comment box (plain JS, D16)

# Frontend (Ember, ui-kit)
frontend/discourse/app/routes/
└── embeddable-hosts/…              # new: list and host page routes (D17)
frontend/discourse/app/components/embeddable-hosts/
├── host-page.gjs                   # new
├── settings-form.gjs               # new: FormKit
├── signin-key-dialog.gjs           # new: d-modal, key shown once
├── feed-status.gjs                 # new
└── commenter-export.gjs            # new
frontend/discourse/app/lib/… or user-menu registration   # changed: Embedding entry (D17)
frontend/discourse/admin/…          # changed: team picker on the admin embedding page

# Tests
spec/lib/embed_conversations/
├── reader_token_spec.rb
├── feed_fetcher_spec.rb
└── feed_parser_spec.rb
spec/services/embed_conversations/   # one spec per service
spec/services/embeddable_hosts/
├── sync_moderation_rights_spec.rb
├── rotate_signin_key_spec.rb
└── poll_feed_spec.rb
spec/requests/
├── embed_reader_sessions_controller_spec.rb
├── embed_comments_controller_spec.rb
├── embed_controller_spec.rb            # extended: cache headers, restricted visibility
├── embeddable_hosts_controller_spec.rb
└── admin/embeddable_hosts_controller_spec.rb   # extended
spec/models/
├── embed_reader_link_spec.rb
└── embeddable_host_spec.rb             # extended
spec/jobs/scheduled/poll_embeddable_host_feeds_spec.rb
spec/system/embed_conversations_spec.rb     # end-to-end reader comment and host page flows
frontend/discourse/tests/integration/components/embeddable-hosts/*-test.gjs
frontend/discourse/tests/acceptance/embeddable-hosts-test.js
```

**Structure Decision**: Feature code is added to the existing core locations that already own the embed (`EmbedController`, `EmbeddableHost`, `TopicEmbed`, `Admin::EmbeddableHostsController`, `public/javascripts/embed.js`, `app/views/embed/`), with new services grouped under `app/services/embed_conversations/` and `app/services/embeddable_hosts/`. Nothing goes into a plugin, and no new top-level directory is created. Existing code is reused rather than copied: `TopicEmbed.import` for feed articles, `PostCreator` for comments, `CategoryModerationGroup` for moderation, `FinalDestination` for fetches, `UserHistory` for the audit trail.

## Phase 0: Research

Output: [research.md](./research.md). Every NEEDS CLARIFICATION in the Technical Context was resolved, so there are none left. The decisions are:

- D1 Core, behind one flag. D2 HS256 JWT via the locked `jwt` gem with an algorithm allowlist. D3 Keys encrypted at rest with a `secret_key_base`-derived encryptor. D4 Redis-backed embed sessions, no cookies, no forum login. D5 Token handed over by `postMessage`. D6 No shared caching for reader-specific responses. D7 Commenting through `PostCreator` with `skip_guardian`, after our own read and state checks. D8 Linking by host and reader identifier. D9 Single-use continue handoff (**Review**). D10 Team group and Guardian. D11 Moderation through `CategoryModerationGroup` with grants. D12 Scheduled feed poller reusing `TopicEmbed.import`. D13 Intranet gate (**Review**). D14 Privacy-allowlisted reporting. D15 Settings. D16 Plain JavaScript comment box (**Review**). D17 Ember host page. D18 Idempotency and races. D19 Performance.

The codebase research was done directly in the repository (embed controller, models, views, caching, feed helpers, guardians, moderation model, migrations) rather than through separate research agents, because the questions were narrow and needed the same context.

## Phase 1: Design and Contracts

Outputs:
- [data-model.md](./data-model.md): changes to `embeddable_hosts` (13 columns, 2 indexes), new `embed_reader_links` and `embeddable_host_moderation_grants`, the Redis records, and the state transitions for keys, feed checks and visibility.
- [contracts/reader-token.md](./contracts/reader-token.md): claims, acceptance order, rotation, clock rules.
- [contracts/embed-api.md](./contracts/embed-api.md): session, comment create, edit and delete endpoints, and the changed comment endpoint with its caching rules.
- [contracts/host-api.md](./contracts/host-api.md): team host page, settings, key generation and rotation, per-article stats, commenter CSV, and the admin endpoint changes.
- [contracts/embed-messages.md](./contracts/embed-messages.md): postMessage events and the `onSignInRequested` option.
- [quickstart.md](./quickstart.md): validation scenarios for each user story and the test commands.

### Re-evaluation of the Constitution Check after design

Design did not introduce any new gate failure. Two points to note for the reviewer:

1. The continue handoff (D9) creates a forum login on an explicit top-level click. This is a reading of FR-007 ("the embed session MUST NOT create or extend a forum login") that keeps FR-014 achievable. It needs confirmation.
2. The embed comment box is plain JavaScript in a server-rendered page (D16). This is recorded below.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution has no ratified principles, so the table records the CLAUDE.md deviations and the design choices that add machinery beyond the simplest option.

| Violation or addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Plain JavaScript comment box in the classic embed page, not Ember (D16) | The classic embed is server-rendered ERB with no Ember bundle. Loading the Ember app into the iframe would add weight to every comment page and risk SC-004 (300 ms p95) and SC-005 (front-page load). | Ember app in the embed: heavier iframe, a second app bundle on every host, and it would break the "no change for sites without the flag" rule (SC-010). |
| Redis-backed embed reader sessions (D4) | Edge Cases require that a rotation does not end sessions in progress, and that a session ends at token expiry. Only stored state can express both. | Stateless re-verification of the token on each request: a previous-key token would be refused after one hour, which contradicts the in-progress edge case. |
| Encrypted key storage with a `secret_key_base`-derived encryptor (D3) | HMAC verification needs the secret, so a one-way hash is not an option. The repository has no ActiveRecord encryption configured. | Plaintext columns (unacceptable). Storing keys in site settings (client-visible metadata, cached). |
| New `embeddable_host_moderation_grants` table (D11) | FR-023 requires removing rights on change while keeping rights shared with another host, and never deleting manually configured moderators. The grant table records which rows this feature owns. | Deleting `CategoryModerationGroup` rows by category and team: would remove rights that other hosts or manual setup still need. |
| Forum login created on explicit "Open full discussion" (D9) | FR-014 requires signed-in arrival in a new tab with no cookie prompt. A single-use top-level handoff is the only way to set first-party forum cookies. | Popup sign-in (the existing `embed_full_app_signin_flow`) requires a second sign-in, which FR-014 forbids. |
| Intranet feed fetching behind an admin switch (D13) | FR-031 requires reaching private hosts for intranet sites, and the spec flags the SSRF risk for review. | Letting team members enable it alone: an SSRF path the spec does not accept. |

## Open items for the reviewer

These are carried from research.md and need confirmation before tasks are generated:

1. D9: continue handoff as the reading of FR-007 and FR-014.
2. D16: plain JavaScript exception for the classic embed page.
3. D13: admin gate for intranet hosts.
4. D3: stability of `secret_key_base` across deployments.
5. D7: confirm that `PostCreator`'s `skip_guardian` leaves slow-mode and rate checks intact. If it does not, the service adds them explicitly.
6. D17: user-menu registration point for the Embedding entry.
