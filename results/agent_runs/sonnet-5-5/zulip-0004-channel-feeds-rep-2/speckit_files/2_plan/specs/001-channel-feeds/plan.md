# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Two halves, one Django/TypeScript feature inside the existing Zulip codebase:

- **Feeds in**: a new `ChannelFeed` / `ChannelFeedItem` model pair, a per-realm Feed Bot (a realm-internal system bot), REST endpoints under `/json/channel_feeds` and `/api/v1/channel_feeds`, a scheduler management command plus a `channel_feed_fetch` queue worker that fetch, parse and post items, and a "Feeds" panel in channel settings.
- **Feeds out**: a stateless, unauthenticated-by-session view at `/feed/<narrow path>.atom|.json` whose HMAC signature (per-user `feed_link_secret`) binds the user and a canonicalised view path, rendered from the existing narrow/message-fetch machinery with per-request access checks and a shared cache, plus a "Copy feed link" menu item and a "Reset my feed links" personal setting.
- OPML export/import (GA) is a separate, final slice.

Key technical decisions are in [research.md](research.md); entities in [data-model.md](data-model.md); interfaces in [contracts/](contracts/).

## Technical Context

**Language/Version**: Python 3.12+ / Django (as pinned in `pyproject.toml`); TypeScript (web app) with Handlebars templates and CSS.

**Primary Dependencies**: existing only: `requests` via `zerver/lib/outgoing_http.py` (Smokescreen), `lxml`, `defusedxml`, `markdownify` (`zerver/lib/markdown/from_html.py`), `cryptography` (Fernet for credentials), Django cache (memcached), RabbitMQ queue workers. No new third-party dependency (feedparser is deliberately not added).

**Storage**: PostgreSQL (two new tables, one new column on `zerver_userprofile`, one on `zerver_realm`); memcached for rendered feed-link content.

**Testing**: `./tools/test-backend` (new `zerver/tests/test_channel_feeds*.py`, `test_feed_links.py`, `test_channel_feeds_opml.py`, OpenAPI tests via `zerver/openapi/zulip.yaml` + `test_openapi`), `./tools/test-js-with-node` (new `web/tests/channel_feeds*.test.cjs`), Puppeteer for the settings panel and menu item, `./tools/lint`.

**Target Platform**: Linux Zulip server (self-hosted and Zulip Cloud), modern browsers.

**Project Type**: web application (Django backend + TypeScript web frontend) in the existing monorepo.

**Performance Goals**: hundreds of feeds per realm polled within interval + 2 min (SC-011); ≥90% of feed-link requests served from cache (SC-010).

**Constraints**: fetch timeout 10 s, 2 MB body cap, ≤5 redirects, ≤10 posts per fetch; credentials write-only everywhere; feed-link content cache ≤5 min but access check on every request.

**Scale/Scope**: hundreds of feeds/realm; hundreds of readers per link.

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The binding project rules are therefore taken from `AGENTS.md` and `.claude/rules/`. Gates:

| Gate (source) | Status |
|---|---|
| Follow existing patterns; reuse systems (groups, audit log, events, system bots, Smokescreen) | PASS – see research R1–R8 |
| Tests with every server change; 98% coverage | PASS – test files planned per slice |
| Double-entry API docs + changelog + feature level bump | PASS – contracts/api.md, `zerver/openapi/zulip.yaml`, `api_docs/changelog.md` |
| Help center docs for user-facing change | PASS – `starlight_help` articles planned |
| Migrations require discussion (`docs/subsystems/schema-migrations.md`) | FLAG – additive migrations only (new tables, nullable/defaulted columns); noted for maintainers |
| Security-sensitive code (SSRF, credentials, signed links) requires discussion | FLAG – design recorded in research R3, R4, R6 for review before implementation |
| Don't make silent UX decisions | PASS – UI decisions listed in research R10 |
| Minimal coherent commits | PASS – slice order in research R12 |

No unjustified violations; Complexity Tracking is empty.

**Post-design re-check**: unchanged. The two FLAGs remain intentionally open for human review, not blocking planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── feed-links.md
│   └── events.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/channel_feeds.py            # ChannelFeed, ChannelFeedItem
zerver/models/users.py                    # + feed_link_secret
zerver/models/realms.py                   # + can_add_feeds_group (GroupPermissionSetting)
zerver/models/realm_audit_logs.py         # + CHANNEL_FEED_* / FEED_LINKS_RESET event types
zerver/migrations/08xx_*.py               # schema migrations (additive)
zerver/lib/channel_feeds/
├── __init__.py
├── fetch.py                              # routes (Smokescreen vs company-network), limits, redirects
├── network_guard.py                      # blocklist for company-network fetches
├── parse.py                              # RSS/Atom/JSON Feed -> FeedItem
├── render.py                             # item -> message content (sanitised)
├── credentials.py                        # Fernet encrypt/decrypt, redaction helpers
├── post.py                               # posting, 10-cap, summary, failure notice
└── opml.py                               # GA
zerver/lib/feed_links.py                  # signing, canonical view path, access, cache, Atom/JSON writers
zerver/actions/channel_feeds.py           # create/update/delete/reset, audit + events
zerver/views/channel_feeds.py             # REST endpoints
zerver/views/feeds.py                     # public /feed/... endpoint
zerver/worker/channel_feed_fetch.py       # queue consumer
zerver/management/commands/poll_channel_feeds.py   # scheduler (supervisor/run-dev)
zerver/lib/events.py, zerver/tornado/event_queue.py, zerver/lib/event_schema.py  # channel_feed events
zproject/urls.py, zproject/computed_settings.py, zproject/default_settings.py
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, tools/run-dev, scripts/{restart,stop}-server
zerver/openapi/zulip.yaml, api_docs/changelog.md, version.py (feature level)
web/src/channel_feeds.ts, channel_feeds_ui.ts, feed_links.ts
web/templates/stream_settings/stream_feeds_*.hbs, settings/feed_links_settings.hbs
web/styles/*.css (feeds panel, building icon)
starlight_help/src/content/docs/{add-a-feed-to-a-channel,follow-a-view-in-a-feed-reader,...}.mdx
zerver/tests/test_channel_feeds*.py, test_feed_links.py ; web/tests/channel_feeds*.test.cjs
docs/subsystems/queuing.md, docs/production/*.md (settings, secret, supervisor)
```

**Structure Decision**: single existing monorepo; new backend code lives in a `zerver/lib/channel_feeds/` package (fetch/parse/render separable and unit-testable) with thin actions/views following the repo's `actions → lib → models` layering. Frontend follows the existing `stream_settings` panel pattern.

## Complexity Tracking

No constitution violations to justify.
