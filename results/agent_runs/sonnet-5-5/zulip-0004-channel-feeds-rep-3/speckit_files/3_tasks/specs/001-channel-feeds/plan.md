# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Add (a) "feeds in": organization-owned `ChannelFeed` rows polled by a
new supervisor-managed daemon that enqueues fetches onto a new RabbitMQ
queue worker, which fetches through the existing Smokescreen-backed
`OutgoingSession`, parses RSS/Atom/JSON Feed, de-duplicates through
`ChannelFeedItem`, and posts as a realm-internal "Feed Bot"; and
(b) "feeds out": an unauthenticated-by-session, HMAC-signed Atom/JSON
Feed endpoint that resolves any web-app narrow by stable IDs at request
time, applies the normal message-access checks for the signing user, and
caches rendered output (Django cache, 5 min) keyed by user or by
access-level. Both halves reuse existing Zulip machinery: group-based
permission settings, audit log, events system, `REALM_INTERNAL_BOTS`,
`do_send_messages`, narrow/`fetch_messages`, and the Markdown/HTML
converters. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: Python 3.12+ / Django (repo's pinned versions); TypeScript for web app; Handlebars templates

**Primary Dependencies**: existing `requests` via `zerver.lib.outgoing_http.OutgoingSession`, `markdownify`/BeautifulSoup (`zerver/lib/markdown/from_html.py`), `cryptography` (already a dependency; Fernet for secrets); **new**: `feedparser` (parse RSS/Atom bytes only — it never performs network I/O in our code); JSON Feed parsed with stdlib `json`

**Storage**: PostgreSQL (new tables `zerver_channelfeed`, `zerver_channelfeeditem`; new columns `Realm.can_add_feeds_group`, `UserProfile.feed_link_secret`); memcached/Django cache for rendered feed links

**Testing**: `./tools/test-backend` (new `zerver/tests/test_channel_feeds.py`, `test_feed_links.py`, worker and OpenAPI-coverage tests), `./tools/test-js-with-node` for new web modules, puppeteer test for the Add-feed flow

**Target Platform**: Zulip server on Linux (production + dev environment), web app; mobile out of scope

**Project Type**: Web application (Django backend + TypeScript web frontend, single repo)

**Performance Goals**: One rendering per feed-link view per 5 minutes regardless of reader count (SC-006); polls spread out and bounded (≤ N concurrent fetches per worker)

**Constraints**: 10 s fetch timeout, 2 MB body cap, ≤5 redirects, ≤10 posts per fetch, secrets write-only and encrypted at rest, no session needed for feed links, no mention notifications from feed text

**Scale/Scope**: Hundreds of feeds per organization; many thousands of feed-link readers per popular view

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it
defines no gates. The binding project rules are `AGENTS.md` and
`.claude/rules/*`; those are used as the gates:

| Gate (source) | Status |
|---|---|
| Minimal coherent commits, tests with each (AGENTS.md) | PASS — commit sequence in Project Structure notes |
| Double-entry API docs + changelog (`api-changelog.md`) | PASS — contracts/ and `API_FEATURE_LEVEL` bump planned |
| Group-permission settings follow `new-feature-tutorial.md` | PASS — `can_add_feeds_group` as a `GroupPermissionSetting` |
| DB migrations flagged for discussion | FLAG — two migrations (see Complexity Tracking); schema is per `schema-migrations.md` |
| Security-sensitive code flagged for discussion | FLAG — SSRF, secrets, signed links; threat notes in research.md |
| Help center + user docs updated | PASS — planned |
| No silent UX decisions | PASS — decisions recorded in research.md |

**Post-design re-check**: unchanged; no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── feed-links.md
│   └── events.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/channel_feeds.py          # ChannelFeed, ChannelFeedItem
zerver/models/realms.py                 # can_add_feeds_group
zerver/models/users.py                  # feed_link_secret, can_add_feeds()
zerver/models/realm_audit_logs.py       # CHANNEL_FEED_* , USER_FEED_LINKS_RESET
zerver/migrations/08xx_*.py             # schema; bot creation backfill
zerver/lib/channel_feeds/               # fetch.py, parse.py, render.py, poll.py, permissions.py, opml.py, secrets.py
zerver/lib/feed_links.py                # narrow→stable-id resolution, signing, access-level cache keys, Atom/JSON rendering
zerver/actions/channel_feeds.py         # create/update/delete/pause, event sending, audit
zerver/views/channel_feeds.py           # /json/channel_feeds (+ preview, export, import)
zerver/views/feed_links.py              # /feeds/... endpoint, reset endpoint
zerver/worker/channel_feeds.py          # queue "channel_feeds" fetch worker
zerver/management/commands/poll_channel_feeds.py   # scheduler daemon (like deliver_scheduled_messages)
zerver/lib/events.py, event_types.py, zerver/tornado/ ...   # channel_feed events, realm setting
zproject/computed_settings.py, default_settings.py          # FEED_BOT, ENABLE_CHANNEL_FEEDS, key
zproject/urls.py
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb  # scheduler program; scripts/restart-server, stop-server, check_rabbitmq_queue.py
zerver/openapi/zulip.yaml, api_docs/changelog.md, zerver/openapi/python_examples.py, version.py
web/src/channel_feeds.ts, channel_feeds_ui.ts, settings_channel_feeds.ts, feed_links.ts (+ narrow view menu), web/templates/*feed*, web/styles/*, web/tests/*
starlight_help/src/content/docs/channel-feeds.mdx, feed-links.mdx (+ index/sidebars)
docs/production/ (feed encryption key + company-network proxy), docs/subsystems
zerver/tests/test_channel_feeds*.py, test_feed_links.py, test_channel_feed_worker.py
```

**Structure Decision**: Follow Zulip's existing layered layout (models → lib →
actions → views → worker/management command), adding one new model module and
one `lib` package. Commit sequence: (1) settings + model + migration, (2) fetch/parse/render lib,
(3) actions + REST + events + audit, (4) worker + scheduler daemon, (5) company-network
fetch path, (6) feed links backend, (7) web UI for feeds in, (8) web UI for feed links,
(9) OPML export/import (GA), (10) help/API docs and changelog.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two schema migrations (new tables; new Realm/UserProfile columns) | Persistent feeds, dedupe records, per-user link secret, group setting | Reusing bot services/ `BotStorage` cannot enforce uniqueness, ownership or events |
| New third-party dependency `feedparser` | RSS 0.9x/2.0/Atom parsing has many malformed-input quirks | Hand-rolled XML parsing is larger, riskier; `defusedxml`-style hardening is applied on top (reject DTDs/entities) |
| New supervisor daemon + queue | Polling needs a scheduler independent of web requests | Cron (no sub-minute spreading, not used by Zulip core for jobs) or per-request lazy polling |
| Second proxy route for company-network feeds | Smokescreen blocks internal ranges globally | Bypassing the proxy in-process would remove SSRF protection for all feeds |
