# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` (spec directory name; this checkout is on a detached HEAD and no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: Filled in by the `/speckit-plan` workflow. Phase 0 is in [research.md](./research.md); Phase 1 is in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Let a reader who is signed in on a host site (newspaper, company blog, course
platform) read and post comments under an article without leaving the page, using
the forum's existing accounts. The host signs a short-lived reader token with a
per-host key; the forum verifies it, links the host reader to exactly one forum
account by email, and lets that account comment in the embed. Restricted-category
articles show only a teaser. Host teams (ordinary forum groups) self-serve their
host: keys, commenting, sign-in address, category, feed, moderation through the
existing category moderator tools, and a commenter export.

Technical approach (details in research.md): build in core Rails and core
Ember, behind one admin setting. Reader tokens are HMAC-SHA256 compact tokens with
keys stored encrypted at rest. The reader identity travels to the iframe via
`postMessage` and a request header, not third-party cookies. "Open full discussion"
uses a single-use, 60-second handoff code. Team moderation is a guardian scope
derived from hosts, not synced group rows. Feeds are polled by a scheduled job and
imported through the existing `TopicEmbed.import`.

## Technical Context

**Language/Version**: Ruby (Rails application, current repository version) for server code; JavaScript and TypeScript (`.js`, `.gjs`, `.ts`, `.gts`) for the frontend, per the repository's rule that platform-level code is TypeScript and business logic is JavaScript.

**Primary Dependencies**: Rails/ActiveRecord and the existing `Service::Base` service pattern; Nokogiri for RSS/Atom/sitemap parsing (already used across the codebase); `ActiveSupport::MessageEncryptor` and `OpenSSL::HMAC` for keys and tokens; `FinalDestination` for outbound fetches; Ember/Glimmer with FormKit and `ui-kit` primitives for the host page; the existing ERB embed layout for the comment box.

**Storage**: PostgreSQL (extend `embeddable_hosts`; add `embeddable_host_keys` and `embeddable_host_readers`). Redis for the 60-second single-use handoff codes.

**Testing**: RSpec for models, requests, services, lib and jobs (`bin/rspec`); QUnit for Ember components and the embed script (`bin/qunit`); `bin/lint --fix` before hand-off.

**Target Platform**: Linux server (Discourse app and Sidekiq jobs); browsers that support `postMessage` and iframes, with no third-party cookie dependency (SC-002).

**Project Type**: Web application (Rails backend, Ember frontend, server-rendered embed).

**Performance Goals**: Comment page under 300 ms for 95% of requests (SC-004); no measurable forum load increase for a front-page article at 40,000 views per minute (SC-005) by keeping visitor responses on the public cache; new article comments open within 15 minutes of publication in 95% of checks (SC-006).

**Constraints**:
- Reader-specific responses must never be anonymously cached (research Decision 6).
- Outbound feed/avatar fetches go through `FinalDestination`; each redirect hop is validated; intranet is the only exception and needs security review (research Decision 9).
- Email and IP addresses are never shown or exported to host teams (FR-036, SC-009).
- Feature is dormant when the setting is off; existing hosts behave as before (FR-024, FR-038).
- Account matching is by email only, no automatic merges (spec Assumptions).
- Trust-level, rate-limit, length and spam rules still apply to embedded comments (FR-010).

**Scale/Scope**: Publisher scale: about 14 desks on one publisher; front pages at 40,000 views/minute; feeds up to 5 MB and 100 new entries per check; 30-day commenter reporting with a 50,000-row export cap.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder
principles such as `[PRINCIPLE_1_NAME]`). It ratifies no principles, so no
constitutional gate can be evaluated against it. Recorded here so the gap is
visible; the plan does not invent principles.

The governing rules in use are the repository's `CLAUDE.md` and its linked
conventions. Gate evaluation against them:

| Rule (CLAUDE.md) | Plan compliance | Notes |
|---|---|---|
| Architect mode: trade-offs and patterns documented | Pass | research.md records 12 decisions with alternatives. |
| JSON:API Kit: no framework change without owner approval | Pass (no change planned) | Endpoints use the existing Rails controllers and serializers. No Kit framework change is planned. If one is found necessary during implementation, stop and contact `@discourse/dev-xp` as the rule requires. |
| Use ui-kit primitives and FormKit for UI | Pass (planned) | Host page built from `d-*` and FormKit. |
| BEM CSS, sentence-case strings, translatable strings | Pass (planned) | |
| Services for business logic, extracted from controllers | Pass (planned) | Create/rotate/feed/export as service objects. |
| Migrations follow `.skills/discourse-migration` | Pass (planned) | Index and default rules in data-model.md. |
| HTTP status conventions (201 create, 204 delete, 200 action with data) | Pass | contracts specify each status. |
| TLS/SSRF: `FinalDestination` with per-hop validation | Pass with flagged exception | Intranet fetch needs an explicit `FinalDestination` option; flagged for security review (research Decision 9). |
| Auth via Guardian; no ambient CSRF surface | Pass | Token header auth, no cookies; handoff code bound to user. |
| XSS: escaped output, sanitized cooked content | Pass (planned) | Comments are Markdown cooked by the existing pipeline; the host name and reader name are escaped in ERB. |
| Site settings in `config/site_settings.yml` | Pass (planned) | Four settings listed in data-model.md. |
| Persist knowledge for all developers | Pass | Decisions are in `specs/`, committed with the feature. |

**Gate result**: PASS for the repository rules, with two flagged items that are
risks rather than violations: the `FinalDestination` intranet exception and the
`PostCreator` permission exception (research Decision 7). Both are called out in
Complexity Tracking.

**Re-check after Phase 1 design**: PASS. The data model, contracts and quickstart
introduce no rule violations beyond those already listed.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── spec.md                  # Feature specification (/speckit-specify)
├── plan.md                  # This file (/speckit-plan)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── reader-token.md      # Host-issued reader token
│   ├── embed-endpoints.md   # Iframe and host-script endpoints
│   └── host-endpoints.md    # Host page and admin JSON endpoints
├── checklists/
│   └── requirements.md      # From /speckit-specify
└── tasks.md                 # Created by /speckit-tasks (not by this step)
```

### Source Code (repository root)

The feature is a core change in the existing structure. New or changed paths:

```text
config/
├── site_settings.yml                       # embedded_conversations_* settings (new group)
├── routes.rb                               # embed/handoff, embed comments POST/PUT/DELETE,
│                                           #   /embedding/hosts/:id/* JSON routes
└── locales/server.en.yml, client.en.yml    # English strings only; others come from translation tooling

db/migrate/
└── <timestamp>_extend_embeddable_hosts_for_embedded_conversations.rb
└── <timestamp>_create_embeddable_host_keys.rb
└── <timestamp>_create_embeddable_host_readers.rb

app/models/
├── embeddable_host.rb                      # group, feed and comment fields; validations
├── embeddable_host_key.rb                  # key rows; current/grace validity; encryption
└── embeddable_host_reader.rb               # reader link (no contact data)

lib/
├── embedded_conversations/
│   ├── reader_token.rb                     # parse + verify compact HMAC token
│   ├── key_encryption.rb                   # MessageEncryptor from key_generator
│   └── feed_parser.rb                      # RSS/Atom/sitemap → entries; no I/O (added, tasks.md T076)
├── guardian/embeddable_host_guardian.rb    # can_manage_embeddable_host?, host-derived moderation scope
└── guardian.rb                             # category_group_moderator_scope includes host categories

app/services/
├── embedded_conversations/                 # Service::Base objects (.skills/discourse-service-authoring)
│   ├── resolve_reader.rb                   # token -> host reader -> forum account (find/create)
│   ├── create_comment.rb                   # EmbeddedComments::Create (research Decision 7)
│   ├── edit_comment.rb
│   ├── delete_comment.rb
│   ├── start_handoff.rb                    # single-use code (Redis, 60 s)
│   ├── generate_sign_in_key.rb             # generate + rotate, secret shown once
│   ├── update_host_settings.rb             # team/admin rules, staff log
│   ├── export_commenters.rb                # CSV rows without email/IP
│   ├── host_activity.rb                    # 30-day comment counts and active commenters (added, tasks.md T086)
│   ├── consume_handoff.rb                  # single-use code take, with login checks (added alongside start_handoff.rb)
│   └── poll_feed.rb                        # fetch, parse, import via TopicEmbed.import
└── staff_action_logger.rb                  # extended log fields for host changes

app/controllers/
├── embed_controller.rb                     # comments: restricted view, box, no-store
├── embed_handoff_controller.rb             # POST /embed/handoff, GET /embed/handoff/:code
├── embedding_hosts_controller.rb           # /embedding/hosts/:id JSON (team + admin)
└── admin/embeddable_hosts_controller.rb    # accepts group_id; logs team changes

app/jobs/scheduled/
└── poll_embeddable_host_feeds.rb           # 5-minute tick; checks due feeds
app/jobs/scheduled/
└── clean_up_embeddable_host_keys.rb        # removes expired keys

app/views/embed/
└── comments.html.erb                       # restricted view, comment box, sign-in action

public/javascripts/
└── embed.js                                # postMessage handshake, comment post/edit/delete, handoff

frontend/discourse/app/
├── routes/embedding-host.js                # /embedding/:id (new)
├── controllers/embedding-host.js
├── templates/embedding-host.gjs            # host page, built from ui-kit + FormKit
├── components/embedding-host/              # keys, settings, feed status, activity, export
└── lib/embedded-conversations/             # client helpers (typed where platform-level)

frontend/discourse/admin/components/
└── admin-embedding-host-form.gjs           # adds team (group) chooser

frontend/discourse/app/components/user-menu/ # "Embedding" entry for team members (new item)

spec/
├── requests/embed_controller_spec.rb       # restricted view, box, no-store, cache isolation (V11, V12)
├── requests/embed_handoff_controller_spec.rb
├── requests/embedding_hosts_controller_spec.rb
├── requests/admin/embeddable_hosts_controller_spec.rb
├── models/embeddable_host_spec.rb          # validations, team, feed fields, key rules
├── models/embeddable_host_key_spec.rb
├── lib/embedded_conversations/reader_token_spec.rb   # every rejection case in reader-token.md
├── lib/guardian_spec.rb                    # host-derived moderation scope, no N+1
├── services/embedded_conversations/*_spec.rb
└── jobs/scheduled/poll_embeddable_host_feeds_spec.rb # RSS/Atom/sitemap, 5 MB, 100 cap, updates

frontend/discourse/tests/integration/components/embedding-host-test.gjs   # host page (QUnit)
frontend/discourse/tests/unit/lib/embedded-conversations/embed-script-test.js  # postMessage origin checks
```

**Structure Decision**: Core only, no plugin. The existing `EmbedController`,
`EmbeddableHost`, `TopicEmbed` and admin embedding screens are core, and the
feature changes guardian scopes and the anonymous-cache path, which are core
concerns. The host page is an Ember route; the embed stays server-rendered ERB
with a small script, so third-party page weight does not grow (SC-004/005).
Service objects hold the business rules; controllers stay thin.

## Delivery Slices

Each slice is independently testable and shippable behind the same setting, in
spec priority order. Tasks are generated later by `/speckit-tasks`.

1. **Reader sign-in and commenting (US1, US2, US3; P1)**: token verification,
   key storage, reader linking, comment box and create/edit/delete, restricted
   view, handoff, cache isolation. Host page is minimal: generate key, commenting
   on/off, sign-in URL.
2. **Host teams and self-service (US4; P2)**: team field, team-visible host page,
   category rule, staff log, key rotation grace period.
3. **Moderation (US5; P2)**: host-derived moderation scope, team/category change
   behaviour, review-queue verification.
4. **Article feed (US6; P2)**: feed fields, scheduled poll, RSS/Atom/sitemap,
   intranet exception after security review, status on host page.
5. **Reporting and export (US7; P3)**: activity queries, commenter CSV, export
   log.

Slice 1 contains the P1 scope. Slice 4's intranet option waits for security
review; the rest of slice 4 can ship without it, with intranet hidden behind the
flag `feed_intranet` left unavailable.

## Complexity Tracking

> Violations of the repository's rules and deliberate risks, each with the
> simpler option rejected.

| Violation / risk | Why needed | Simpler alternative rejected because |
|---|---|---|
| Intranet fetches need a private-network allowance in `FinalDestination` (shared SSRF guard) | Spec FR-033 and US6 scenario 5 require importing from private networks for self-hosted orgs | Direct `Net::HTTP` for intranet hosts bypasses all SSRF checks entirely. Rejected. Mitigation: admin-only flag, explicit opt-in per host, per-hop validation retained for everything else, security review gate before merge. |
| Embedded comment path bypasses the category create-permission check (FR-009) | The spec's single permission exception: signed host readers can comment on any host article | `skip_guardian` in `PostCreator` also skips trust-level and other checks. Rejected in favour of a narrow service check; verification step in research Decision 7. |
| Guardian scope change on a hot path (`category_group_moderator_scope`) | Team moderation must follow team/category changes (FR-026) with the same tools as category moderators | Syncing `CategoryModerationGroup` rows needs ownership tracking and risks deleting admin-made rows. Rejected (research Decision 8). Mitigation: memoised scope, N+1 spec. |
| A new Ember route for the host page, separate from the server-rendered embed | Host teams need an authenticated, interactive app page with FormKit and ui-kit | Putting the host page in the ERB embed would bloat third-party pages and break SC-004. Rejected. |
| Symmetric (HMAC) host keys stored encrypted at rest | Spec's "shown once, rotate with 1-hour grace" model fits a shared secret | Asymmetric keys avoid server-side secrets but change the host-side integration model. Deferred to a later version; recorded in research Decision 2. |
| Key encryption derived from `secret_key_base` | No ActiveRecord encryption is configured; no new operational secret wanted | Plaintext storage rejected. Trade-off: rotating `secret_key_base` invalidates keys (documented in quickstart). |

## Post-Design Constitution Re-check

Repeated against the repository rules above: PASS. No new rule violations were
introduced by the Phase 1 artifacts. The two flagged risks stay as described in
Complexity Tracking and need human review at merge time.

## Decisions Taken Without Clarification

No clarification was asked, because the run was non-interactive. Decisions made
on the team's behalf are recorded in research.md (Decisions 1–12) and in
contracts/host-endpoints.md (the admin-only `feed_intranet` narrowing). The
reviewer should confirm these before `/speckit-tasks`, especially Decisions 4,
5, 7, 8 and 9.
