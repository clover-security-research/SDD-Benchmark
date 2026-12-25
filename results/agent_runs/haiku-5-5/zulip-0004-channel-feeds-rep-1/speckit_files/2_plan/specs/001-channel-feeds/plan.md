# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` (name from `setup-plan.sh`; not created in this step, the checkout is detached at `3ed5a54415`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions were made without a clarification session; each is recorded in [research.md](research.md) with its rationale. Items marked **REVIEW** there need maintainer sign-off before the related work starts.

## Summary

Channel Feeds adds two halves to Zulip, both built inside the existing Django server and web app.

- **Feeds in**: a channel member with permission adds an RSS, Atom or JSON Feed address, picks a channel and topic, previews, and saves. A system bot (`FEED_BOT`) posts new items as messages. A minute-by-minute scheduler enqueues one fetch per due feed on the existing `deferred_work` queue. Fetches go through `OutgoingSession` (Smokescreen by default) with a 10 s timeout and 2 MB cap. Items are deduplicated by a unique `(feed, item key hash)` row written in the same transaction as the post.
- **Feeds out**: every view a user can open gets **Copy feed link**. A signed URL under `/feed/<narrow path>.atom|.json` returns the 50 newest messages for that view. Links are signed with a per-user secret (`FeedLinkSecret`), which reset replaces. Web-public views need no signature. Rendered bodies are cached for 5 minutes, and `ETag` gives 304s.

Technical approach from research: `feedparser` for RSS and Atom (new dependency), a small in-house JSON Feed parser, PyNaCl `SecretBox` for credentials (key from a new secret), a separate non-proxied `OutgoingSession` role for company-network feeds (REVIEW), a new realm group setting `can_add_feeds_group`, three expand-only migrations (REVIEW), and the `RealmAuditLog` for changes.

## Technical Context

**Language/Version**: Python 3.10+ for the server (version from `pyproject.toml`); TypeScript for the web app (`web/`).

**Primary Dependencies**: Django and `typed_endpoint` validators (existing); `requests` through `OutgoingSession` (existing); `feedparser` 6.x (new, RSS and Atom); `PyNaCl` (existing, `nacl.secret.SecretBox`); `defusedxml` (existing, for OPML import at GA); Handlebars templates and existing UI modules in `web/src/` (existing).

**Storage**: PostgreSQL via Django ORM. New tables `zerver_channelfeed`, `zerver_channelfeeditem`, `zerver_feedlinksecret`; new `Realm.can_add_feeds_group` column. Django cache (Redis/memcached per deployment) for rendered feed links.

**Testing**: `./tools/test-backend` (Django `zerver.tests` with `ZulipTestCase`); `./tools/test-js-with-node` for pure TypeScript logic; `visual-test` skill and `.claude/rules/ui-testing.md` for UI; `./tools/lint` (ruff, mypy, eslint, prettier, tsc).

**Target Platform**: Linux servers running Zulip (self-hosted and Zulip Cloud); browsers supported by the web app.

**Project Type**: Web application inside the existing Zulip monolith: server (`zerver/`), web app (`web/`), help center (`starlight_help/`), API documentation (`zerver/openapi/zulip.yaml`), deployment (`puppet/`).

**Performance Goals**: Feed-link responses rendered at most once per 5 minutes per cache key (SC-007). Scheduler selects due feeds in batches and enqueues one event per feed, so fetch concurrency is bounded by queue workers. New items appear within one interval plus about 1 minute (SC-002).

**Constraints**:
- Fetch timeout 10 s and body cap 2 MB; redirects max 5 (FR-11, FR-48).
- At most 10 messages per fetch plus one "and N more" (FR-13).
- Failure notice after 3 consecutive failures; pause after 7 days (FR-14, FR-15).
- Secrets encrypted at rest and never shown again (FR-27, FR-28); saving authenticated feeds refused without a credential key (FR-30).
- Company-network mark settable only by owners and administrators (FR-23).
- Migrations must be safe while the previous release runs (`docs/subsystems/schema-migrations.md`).
- Feed links must not leak other users' messages (FR-38) and must be compared in constant time (FR-33).

**Scale/Scope**: Hundreds of feeds per large organization, polled at 5 to 60 minute intervals; one feed-link cache entry per view and format (and per user for non-web-public views).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution file (`.specify/memory/constitution.md`) still contains unfilled template placeholders, so no project principles can be checked against it. The gates below come from `AGENTS.md`, the governing guidance in this repository.

| Gate (source) | Status | How the plan satisfies it |
|---------------|--------|---------------------------|
| Understand before coding: docs, existing patterns, related PRs (AGENTS.md "Understand before coding") | PASS | Research read `outgoing_http.py`, system bots, realm group settings, `deferred_work`, schema-migration docs. Related Zulip RSS integration (`zerver/lib/integrations.py`) is read-only context for US10. |
| Propose approach before coding (AGENTS.md workflow) | PASS | This plan and research.md. |
| Minimal, coherent commits, each passing lint and tests (AGENTS.md "Commit Discipline") | PASS (planned) | Commit sequence below. Dependency, migrations, models, and UI are separate commits. |
| Backend and API changes documented with the double-entry changelog (AGENTS.md, `.claude/rules/api-changelog.md`) | PLANNED | `zerver/openapi/zulip.yaml` entries and changelog in the same commits as the endpoints. |
| Frontend changes with tests and user-facing docs; visual test (AGENTS.md) | PLANNED | Help center pages under `starlight_help/`; visual-test for panel and menus. |
| Tests for every server change; coverage ~98% (AGENTS.md "Testing Requirements") | PLANNED | Test modules listed in the Project Structure. |
| Pause for discussion: security-sensitive code (AGENTS.md "When to Pause and Discuss") | **REVIEW** | Credential encryption, company-network route, and feed-link signing are security-sensitive. Decisions 3, 4, 5 in research.md. The plan recommends a maintainer review of those commits before merge. |
| Pause for discussion: database migrations (AGENTS.md; `docs/subsystems/schema-migrations.md`) | **REVIEW** | Three expand-first migrations (research Decision 10). Migration commits should wait for maintainer confirmation. |
| Pause for discussion: performance implications unclear (AGENTS.md) | RESOLVED | Cache TTL and reuse scope and the per-minute scheduler are fixed in research Decisions 2 and 6. Trade-off on per-user reuse is recorded. |
| Pause for discussion: API design not fully specified (AGENTS.md) | RESOLVED | Contracts in `contracts/` are complete for beta. OPML endpoints are deferred to GA. |
| Pause for discussion: behavior changes across several subsystems (AGENTS.md) | ACKNOWLEDGED | The feature touches models, settings, queues, supervisor, API and web app. It is delivered as additive modules, with no change to existing message behavior. |
| Feature flag: server-wide off switch (FR-42) | PASS | `CHANNEL_FEEDS_ENABLED`. |
| Plan gating (FR-44) | **REVIEW** | Mapping of Cloud plans to "Standard and Plus" is a product question (research Decision 11). |
| Help center and product docs (AGENTS.md "Help Center Documentation") | PLANNED | Read `docs/documentation/helpcenter.md` before writing. |

**Result**: No unjustified violations. Items marked REVIEW are gates that require maintainer confirmation before the affected commits are merged. They do not block the design.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── spec.md              # Feature specification (speckit-specify)
├── plan.md              # This file (speckit-plan)
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities
├── contracts/
│   ├── feed-links.md    # Feeds out: signed Atom/JSON endpoints
│   └── feeds-api.md     # Feeds in: management API and export/import
├── quickstart.md        # Validation scenarios
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (speckit-tasks; NOT created by this step)
```

### Source Code (repository root)

Real paths, following existing Zulip layout (`docs/subsystems/directory-structure.md`).

```text
zerver/
├── models/
│   ├── channel_feeds.py          # ChannelFeed, ChannelFeedItem, FeedLinkSecret
│   └── realms.py                 # + can_add_feeds_group
├── migrations/
│   ├── 0819_channel_feeds.py                 # expand: new tables, realm column
│   ├── 0820_create_feed_bot_for_realms.py    # data: feed bot per realm
│   └── 0821_channel_feeds_constraints.py     # constraints after backfill (if needed)
├── lib/
│   ├── channel_feeds/
│   │   ├── __init__.py
│   │   ├── parsers.py            # RSS/Atom via feedparser; JSON Feed 1.0/1.1; XML entity guard
│   │   ├── fetch.py              # public and company-network sessions; redirects; caps; validators
│   │   ├── items.py              # item key hashing; message content formatting (FR-12)
│   │   ├── credentials.py        # SecretBox encrypt/decrypt; key presence check (FR-27, FR-30)
│   │   ├── permissions.py        # can_add_feeds, can_manage_channel_feed, company-network mark
│   │   ├── feed_links.py         # signing, verification with compare_digest, canonical narrow
│   │   ├── feed_documents.py     # Atom and JSON Feed rendering of 50 messages
│   │   └── opml.py               # OPML export and import (GA)
│   ├── outgoing_http.py          # unchanged; new sessions defined in channel_feeds/fetch.py
│   └── narrow.py                 # unchanged; reused via fetch_messages
├── actions/
│   ├── channel_feeds.py          # do_create/update/pause/resume/delete, do_post_feed_items, notices
│   └── feed_links.py             # do_reset_feed_link_secret
├── views/
│   ├── channel_feeds.py          # /json/channel_feeds endpoints
│   ├── feed_links.py             # /feed/... signed document endpoints
│   └── users.py                  # reset endpoint wired via actions (existing file)
├── management/commands/
│   └── poll_channel_feeds.py     # selects due feeds; enqueues channel_feed_fetch events
├── worker/
│   └── deferred_work.py          # + channel_feed_fetch handler
└── tests/
    ├── test_channel_feeds_parsers.py
    ├── test_channel_feeds_fetch.py
    ├── test_channel_feeds_api.py
    ├── test_channel_feeds_posting.py
    ├── test_channel_feeds_permissions.py
    ├── test_channel_feed_links.py
    ├── test_channel_feed_credentials.py
    └── test_channel_feeds_opml.py        # GA

zproject/
├── default_settings.py           # FEED_BOT, CHANNEL_FEEDS_ENABLED
├── computed_settings.py          # channel_feeds_credential_key via get_secret
└── urls.py                       # /feed/... and /json/channel_feeds routes

web/
├── src/
│   ├── channel_feeds_panel.ts    # Feeds panel in channel settings (FR-21, FR-25)
│   ├── channel_feeds_form.ts     # add/edit form, preview, company-network mark
│   ├── feed_link.ts              # Copy feed link action for every view (FR-31)
│   └── settings_feed_links.ts    # Reset my feed links (FR-35)
├── templates/
│   └── channel_feeds/            # Handlebars templates for the above
└── tests/
    ├── channel_feeds_panel.test.ts
    └── feed_link.test.ts

starlight_help/src/content/docs/
├── channel-feeds.mdx             # New article (name avoids existing channel-feed.mdx, which covers the channel feed view): add, manage, failures, company network
├── feed-links.mdx                # New article: copy, reset, public views
└── (RSS integration page)        # Source not located by grep in this step; migration action (US10, FR-45) is added where that page is generated

zerver/openapi/zulip.yaml         # Feed endpoints and changelog entries
api_docs/                         # Only if an API changelog page requires it

puppet/zulip/templates/supervisor/zulip-once.conf.template.erb   # poll_channel_feeds every minute
puppet/zulip/templates/logrotate/zulip.template.erb              # log file for the poller
pyproject.toml, uv.lock           # + feedparser (own commit)
```

**Structure Decision**: Extend the existing monolith. New server code lives in a `zerver/lib/channel_feeds/` package (so it does not sprawl over `zerver/lib/`), models get their own module, and the API and feed-link routes sit beside existing views. No new service, process type, or client library. The only new process is a minute-cadence management command run from supervisor, which matches `deliver_scheduled_messages`.

## Commit sequence

Each commit is self-contained, passes lint and tests, and is ordered so that dropping later commits does not break earlier ones (AGENTS.md "Commit Discipline"). Commits marked REVIEW wait for maintainer confirmation.

1. `deps: Add feedparser for channel feed parsing.` (`pyproject.toml`, `uv.lock`). REVIEW.
2. `settings: Add FEED_BOT, CHANNEL_FEEDS_ENABLED and the credential key secret.` No behavior.
3. `realm: Add can_add_feeds_group setting.` Model field, migration 0819 part 1 (realm column only), default group, `RealmAuditLog`. REVIEW (migration).
4. `models: Add ChannelFeed, ChannelFeedItem and FeedLinkSecret.` Models and migration 0819 part 2. REVIEW (migration).
5. `feeds: Create feed bot for existing realms.` Migration 0820 and realm-creation hook. REVIEW (migration).
6. `channel_feeds: Parse RSS, Atom and JSON Feed addresses.` Parsers with XML entity guard and tests. No network.
7. `channel_feeds: Fetch feeds through public and company-network sessions.` `fetch.py`, redirect handling, caps, validators. REVIEW (security: company-network route).
8. `channel_feeds: Add credential encryption.` `credentials.py`, FR-27 to FR-30. REVIEW (security).
9. `channel_feeds: Add preview and create API.` Permissions, preview, create, FR-5 to FR-9; API docs in `zulip.yaml`.
10. `channel_feeds: Post new items and record seen items.` `items.py`, `do_post_feed_items`, dedup, per-fetch limit, FR-8, FR-12, FR-13, FR-18.
11. `channel_feeds: Poll due feeds from a management command.` `poll_channel_feeds`, `deferred_work` handler, supervisor entry in puppet.
12. `channel_feeds: Track failures and post one notice per streak.` FR-14, FR-15; US6.
13. `channel_feeds: Add list, edit, pause, resume and delete API with audit log.` FR-19 to FR-22, FR-26; US3, US8; API docs.
14. `feed_links: Serve signed view documents.` Signing, `feed_links.py`, document rendering, ETag, FR-31 to FR-38. REVIEW (security: signing).
15. `feed_links: Cache rendered documents for five minutes.` FR-46, FR-47. Cache-scope decision from research Decision 6.
16. `feed_links: Reset feed-link secret.` FR-35 and the settings UI endpoint.
17. `web: Add Copy feed link to every openable view.` FR-31; node tests; visual test.
18. `web: Add channel Feeds panel and add/edit form.` FR-21, FR-25, US1, US8; node tests; visual test.
19. `help: Document channel feeds, feed links and the RSS migration.` New help pages (`channel-feeds.mdx`, `feed-links.mdx`); RSS page link (FR-45), with its source located first.
20. `feeds: Add OPML export and import.` GA scope (US9). Deferred from beta.

Beta scope is commits 1 to 19. Commit 20 is GA.

## Pre-mortem

- **A feed reposts items after an address change.** Mitigation: dedup key is independent of URL and feed identity is stable; a unique constraint on `(feed, item key)` enforces it at the database; tests cover address change, move and pause/resume (FR-18).
- **A fetch posts items and then crashes before recording them, or the reverse.** Mitigation: post and item-row insert happen in one transaction; the item row is written first and the unique constraint blocks a double post.
- **Company-network route is abused to reach internal services.** Mitigation: only owners and administrators can set the mark (server-enforced); audit log; the route is never the default. Residual risk is accepted by the spec; REVIEW.
- **Feed-link signature leaks through timing or reuse.** Mitigation: `hmac.compare_digest`; per-user secret rotated by reset; canonical string includes format, realm and user id, so a link cannot be replayed for another format or user.
- **Cached feed document leaks another user's messages.** Mitigation: cache key includes `user_profile_id` for every non-web-public view (research Decision 6); tests assert two users with different access get different bodies from the cache.
- **Credential key is rotated or lost.** Mitigation: feed creation without a key is refused; a lost key makes stored credentials unreadable, which the fetch reports as a failure with a clear message. Key rotation is out of beta scope.
- **Feedparser parses a hostile XML document.** Mitigation: entity-declaration guard before parsing, 2 MB cap, 10 s timeout; test with a billion-laughs fixture.
- **Scheduler runs twice for one feed (two minute ticks overlap).** Mitigation: `next_fetch_at` is advanced when the event is enqueued, under `select_for_update(skip_locked=True)`, so overlapping ticks skip the same row.
- **A migration breaks the previous release during deploy.** Mitigation: three expand-first migrations; new tables only in 0819; backfill in a separate migration; constraints after backfill.
- **Revert.** Removing commits 9 to 19 disables the feature without touching existing data; the model tables can stay. The feature flag `CHANNEL_FEEDS_ENABLED=false` removes all surfaces.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution has no principles to violate. Complexity added beyond the minimum, justified against AGENTS.md:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New runtime dependency `feedparser` | RSS and Atom parsing with real-world tolerance and validators (FR-2, FR-6, FR-10) | Hand-written RSS and Atom parsing is a larger bug surface than a single well-known dependency |
| New cryptographic key (`channel_feeds_credential_key`) and per-user `FeedLinkSecret` | FR-27 requires encryption at rest with an operator key; FR-35 requires per-user revocation | Using `SECRET_KEY` or `api_key` couples unrelated lifetimes (rotating either breaks sessions or API clients) |
| Second `OutgoingSession` route (no proxy) | FR-24 requires a different route for company-network feeds | Allowing internal hosts through Smokescreen for all feeds removes SSRF protection for everyone |
| Three migrations instead of one | Zero-downtime rule (`schema-migrations.md`) | A single migration with backfill and constraints breaks the previous release during deploy |
| Per-user cache keys for non-web-public views | FR-38 forbids showing another user's messages | Shared cache for all readers would leak private messages |
