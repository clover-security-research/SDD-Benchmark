# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel Feeds has two independent halves, built in Zulip's existing Django and TypeScript stack.

1. **Feeds in (US1, US3–US5, US7, US8)**: a new `ChannelFeed` model, plus
   `ChannelFeedSeenItem` for deduplication. A supervisor-run scheduler (`run_channel_feeds`)
   enqueues due feeds onto a new `channel_feeds` RabbitMQ queue. A queue worker fetches each feed
   through the existing Smokescreen-backed `OutgoingSession`, with manual redirect handling, a
   10 s timeout and a 2 MB cap. Company-network feeds instead use an IP-pinned adapter that blocks
   loopback and link-local addresses. The worker parses RSS and Atom with `feedparser` and JSON
   Feed with Pydantic, then posts neutralized Markdown as a per-organization **Feed Bot**, using
   the existing `skip_stream_access_check` path. Permissions reuse `access_stream_for_send_message`
   and a new `can_add_channel_feeds_group` realm group setting. Credentials are encrypted with
   AES-GCM using a new server secret. All changes are audit-logged and broadcast as
   `channel_feed` events.
2. **Feeds out (US2, US6, US7)**: a session-less `/feed/<narrow>.atom|.json` endpoint. It
   verifies an HMAC signature made with a per-user secret, then serves the 50 newest messages
   through the **same** `fetch_messages`/`access_narrow` path that `GET /messages` uses, so access
   rules can't drift. Message-ID lists and rendered documents are cached for 5 minutes, keyed so
   that personal views and protected history are never shared, and access is always checked
   before the cache is read. A new header ⋮ menu offers **Copy feed link**. The server signs the
   link through `POST /feed_links`.

All open technical questions were resolved in [research.md](./research.md) (R1–R18).

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) for the backend; TypeScript and Handlebars for the web app. These are the versions the repository's `pyproject.toml` and `package.json` already pin.

**Primary Dependencies**: Django, `requests` + `OutgoingSession` (`zerver/lib/outgoing_http.py`), Smokescreen (production egress proxy), `defusedxml`, `lxml`, `markdownify`, `orjson`, `pydantic`, `cryptography` (AESGCM), RabbitMQ queue workers (`zerver/worker/`), memcached (`zerver/lib/cache.py`). **New**: `feedparser` (research R5).

**Storage**: PostgreSQL. There are new tables `zerver_channelfeed` and `zerver_channelfeedseenitem`, plus new columns `Realm.can_add_channel_feeds_group`, `Realm.enable_feed_links` and `UserProfile.feed_link_secret` (see [data-model.md](./data-model.md)). Memcached is used for feed-link caching. Encrypted credentials are stored in the database; the key is in `zulip-secrets.conf`.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, with `responses` for mocking HTTP and `mock.patch` for DNS), `./tools/test-js-with-node`, `./tools/test-migrations`, OpenAPI validation (`zerver/tests/test_openapi.py`), event schema tests (`zerver/tests/test_events.py`), and puppeteer visual checks (`visual-test` skill).

**Target Platform**: Zulip server on Linux (Ubuntu/Debian; Puppet-managed supervisor, RabbitMQ and Smokescreen), the web app in modern browsers, and external feed readers (Atom 1.0 / JSON Feed 1.1 consumers).

**Project Type**: An existing full-stack web application (Django monolith + TypeScript web client) in a single repository.

**Performance Goals**: New items post within interval + 2 min for 99% of fetches (SC-002). 500 feeds at a 5-minute interval (about 1.7 fetches/s) without slowing the app (SC-006). A popular feed link (500 readers polling every minute) is rendered at most once per 5 minutes (FR-038).

**Constraints**: 10 s fetch timeout, 2 MB response cap and ≤ 5 redirects (FR-009). ≤ 10 item messages + 1 overflow message per fetch (FR-012). Access is checked on every feed-link request (FR-033). Credentials never leave the server except to the feed's origin (FR-016, FR-024). Preview is rate-limited (FR-017).

**Scale/Scope**: Any number of feeds per organization (no cap, per the spec). 8 user stories. About 4 new backend modules, a `zerver/lib/channel_feeds/` package, about 6 web modules, 3 migrations, 1 new dependency, a help-center article and API docs.

No **NEEDS CLARIFICATION** items remain. Each was resolved in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template; it has no ratified
principles. The project's binding engineering rules are in `AGENTS.md` and the `.claude/rules/`
files, so those are used as the gates here.

| Gate (source) | Status | How the design complies |
|---|---|---|
| **Understand before coding**: reuse existing patterns (`AGENTS.md`) | ✅ Pass | Reuses `OutgoingSession`/Smokescreen, `access_stream_for_send_message`, `fetch_messages`/`access_narrow`, `parse_narrow_url`, `GroupPermissionSetting`, `RealmAuditLog`, the queue-worker and supervisor-daemon patterns, `rate_limit_user` and `skip_stream_access_check`. Every reference was checked against the tree (see research.md). |
| **Security-sensitive code needs discussion** (`AGENTS.md`, "When to Pause and Discuss") | ⚠️ Flagged, justified | SSRF (outbound fetching, company-network mode), credential storage, unauthenticated feed links and a posting-permission bypass for Feed Bot. Mitigations are in R3, R4, R7, R8, R9 and R11. **The PR must call these out for maintainer security review.** This is a review requirement, not a design violation. |
| **Database migrations need discussion** (`docs/subsystems/schema-migrations.md`) | ⚠️ Flagged, justified | Three migrations: new tables; new realm columns plus a data migration for the group default; the user column. All are additive. No backfill runs on `Message`. |
| **API changes documented with the double-entry changelog** (`.claude/rules/api-changelog.md`) | ✅ Pass | `zulip.yaml` entries plus `api_docs/unmerged.d/ZF-*.md` are planned for all endpoints, events and realm settings ([contracts/](./contracts/)). |
| **Testing: ~98% backend coverage; tests in the same commit** (`AGENTS.md`, `.claude/rules/testing.md`) | ✅ Pass | Test modules are planned per area (see Project Structure). Network access is mocked. Coverage is checked with `--coverage`. |
| **UI changes verified visually; no silent UX decisions** (`AGENTS.md`, `.claude/rules/ui-testing.md`) | ⚠️ Flagged, justified | Adding a header ⋮ menu is a new UX element (R15). It's recorded as a decision and must be raised in the PR for design review. Visual verification is in quickstart.md. |
| **Help-center docs for user-facing changes** (`docs/documentation/helpcenter.md`) | ✅ Pass | New `starlight_help/src/content/docs/channel-feeds.mdx` and `feed-links.mdx`. Updates to `channel-permissions.mdx`, the RSS integration listing and the security docs (`docs/production/securing-your-zulip-server.md`) for company-network feeds. |
| **Minimal coherent commits; move/extract commits separate** (`docs/contributing/commit-discipline.md`) | ✅ Pass | The phasing below is ordered so that each commit is deployable on its own. Prep refactors (for example, a shared "can post in channel" helper, if one is extracted) are separate. |
| **New dependency justified** | ✅ Pass | `feedparser`: see R5. Alternatives were considered and rejected. |

**Result**: PASS. No violations are unjustified, and the flagged items are disclosure and review
obligations that are tracked in Complexity Tracking.

**Post-design re-check (after Phase 1)**: PASS. The data model, contracts and quickstart don't
add any new gate concerns. The contracts confirm that credentials appear in no response or
event, that feed-link access precedes caching, and that every permission check goes through an
existing access function.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── feed-links.md
│   └── events-and-settings.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Backend: models, migrations, settings
zerver/models/channel_feeds.py            # NEW: ChannelFeed, ChannelFeedSeenItem
zerver/models/__init__.py                 # re-export
zerver/models/realms.py                   # can_add_channel_feeds_group, enable_feed_links
zerver/models/users.py                    # UserProfile.feed_link_secret
zerver/models/realm_audit_logs.py         # CHANNEL_FEED_* event types (1101–1107)
zerver/migrations/08xx_channelfeed.py     # NEW (+ realm settings, user secret migrations)
zproject/default_settings.py              # CHANNEL_FEEDS_*, FEED_BOT, rate-limit domain
zproject/computed_settings.py             # CHANNEL_FEEDS_CREDENTIALS_KEY via get_secret
zproject/prod_settings_template.py        # operator docs for the settings
scripts/setup/generate_secrets.py         # channel_feeds_credentials_key

# Backend: domain logic
zerver/lib/channel_feeds/__init__.py      # NEW package
zerver/lib/channel_feeds/fetch.py         # ChannelFeedSession, manual redirects, size cap, credentials scoping
zerver/lib/channel_feeds/company_network.py  # IP-pinned adapter, deny ranges
zerver/lib/channel_feeds/parse.py         # feedparser + JSON Feed → ParsedFeed; item identity
zerver/lib/channel_feeds/render.py        # message content, neutralization, topic templates
zerver/lib/channel_feeds/crypto.py        # AES-GCM encrypt/decrypt
zerver/lib/channel_feeds/access.py        # FR-005/FR-021 helpers, serializer (url visibility)
zerver/lib/channel_feeds/feed_bot.py      # get_or_create_feed_bot
zerver/lib/channel_feeds/posting.py       # post items/overflow/health notices as Feed Bot
zerver/lib/channel_feeds/runner.py        # run_one_feed(): fetch→parse→dedupe→post→state
zerver/lib/channel_feeds/feed_links.py    # sign/verify, narrow validation, caching, Atom/JSON builders
zerver/lib/channel_feeds/opml.py          # GA: export/import
zerver/actions/channel_feeds.py           # do_create/update/delete_channel_feed, events + audit log
zerver/actions/streams.py                 # pause feeds on channel archive
zerver/actions/realm_settings.py          # (existing paths handle new realm settings)

# Backend: entry points
zerver/views/channel_feeds.py             # REST endpoints (contracts/rest-api.md)
zerver/views/channel_feed_links.py        # /feed/... public endpoint (contracts/feed-links.md)
zerver/worker/channel_feeds.py            # ChannelFeedsWorker (@assign_queue("channel_feeds"))
zerver/management/commands/run_channel_feeds.py  # scheduler daemon; --once/--force for dev
zproject/urls.py                          # routes
zerver/lib/event_types.py, zerver/lib/event_schema.py, zerver/lib/events.py  # channel_feed events
zerver/lib/export.py, zerver/lib/import_realm.py   # export/import (no secrets)
zerver/openapi/zulip.yaml, api_docs/unmerged.d/ZF-*.md

# Ops
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb  # zulip_run_channel_feeds
puppet/zulip/manifests/app_frontend_base.pp                     # channel_feeds queue worker
scripts/lib/check_rabbitmq_queue.py                              # queue thresholds
tools/run-dev                                                    # start run_channel_feeds in dev, next to deliver_scheduled_messages

# Web app
web/templates/message_view_header.hbs                 # ⋮ button
web/templates/popovers/message_view_header_menu_popover.hbs   # NEW
web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs  # Copy feed link / Add a feed
web/templates/popovers/left_sidebar/left_sidebar_topic_actions_popover.hbs   # Copy feed link
web/templates/channel_feed_modal.hbs                  # NEW add/edit + preview
web/templates/stream_settings/stream_feeds.hbs        # NEW channel settings tab
web/templates/settings/channel_feeds_admin.hbs        # NEW org settings section (+ OPML at GA)
web/templates/settings/account_settings.hbs           # Reset my feed links
web/templates/settings/organization_permissions_admin.hbs  # Who can add feeds, Feed links
web/src/channel_feeds.ts                              # NEW client data + event handling
web/src/channel_feed_modal.ts                         # NEW
web/src/stream_settings_feeds.ts                      # NEW
web/src/settings_channel_feeds.ts                     # NEW
web/src/feed_links.ts                                 # NEW: request + copy to clipboard
web/src/popover_menus.ts, web/src/message_view_header.ts, web/src/server_events_dispatch.js
web/src/state_data.ts                                 # new realm/server fields (zod schemas)
web/styles/*.css                                      # minimal additions
web/icons/building.svg                                # existing icon, reused for company-network mark (zulip-icon-building)

# Tests
zerver/tests/test_channel_feeds.py         # CRUD, permissions (FR-003/005/021), audit log, events, credentials
zerver/tests/test_channel_feed_fetch.py    # fetch limits, redirects, credential scoping, company network, parsing, rendering, health
zerver/tests/test_channel_feed_links.py    # signatures, access loss, web-public, caching/304, isolation between users
zerver/tests/test_channel_feeds_opml.py    # GA
zerver/tests/fixtures/channel_feeds/       # RSS/Atom/JSON/HTML fixtures (incl. mention payloads, entity bombs)
web/tests/channel_feeds.test.cjs, web/tests/feed_links.test.cjs

# Docs
starlight_help/src/content/docs/channel-feeds.mdx    # NEW
starlight_help/src/content/docs/feed-links.mdx       # NEW
starlight_help/src/content/docs/channel-permissions.mdx  # Who can add feeds
docs/production/securing-your-zulip-server.md        # company-network feeds
docs/subsystems/queuing.md                           # new queue
```

**Structure Decision**: The feature is built inside the existing Zulip monolith using its
standard layering: models → `zerver/lib` domain logic → `zerver/actions` (writes, events, audit
log) → `zerver/views` (HTTP) → `web/src` (client). Feed-specific logic is grouped in the
`zerver/lib/channel_feeds/` package because it has more than ten cohesive modules. That follows
precedent such as `zerver/lib/markdown/` and `zerver/lib/upload/`. No new top-level project or
service is introduced.

## Delivery Phasing (input to `/speckit-tasks`)

Each phase is a series of commits that can be deployed on their own. Order follows the spec's
priorities.

0. **Prep**: add the `feedparser` dependency; add settings, the secret and the Feed Bot setting;
   add audit-log enum values.
1. **Models and migrations**: `ChannelFeed`, `ChannelFeedSeenItem`, realm settings with the
   group default migration, and `UserProfile.feed_link_secret`.
2. **Fetching and parsing library (US1 foundation)**: `fetch.py`, `parse.py`, `render.py`,
   `crypto.py`, with unit tests. No callers yet, apart from tests.
3. **Create, preview and list API plus the runner (US1)**: actions, views, worker, scheduler,
   Puppet and queue wiring, events, OpenAPI and changelog.
4. **Maintenance and health (US3, US4)**: PATCH/DELETE, FR-021 access, credential discard,
   health notices and auto-pause, the archive hook.
5. **Company network (US5)**: adapter, admin-only flag, mark clearing.
6. **Feed links (US2, US6)**: signing, endpoint, caching/ETag, `POST /feed_links`, reset.
7. **Organization settings (US7)**: `can_add_channel_feeds_group` and `enable_feed_links` UI and
   API.
8. **Web UI**: header ⋮ menu, Add feed modal, channel Feeds tab, admin section, personal
   settings. Each piece goes in its own commit after the matching backend.
9. **Docs**: help center, production docs, RSS integration note.
10. **GA, OPML (US8)**: export and import endpoints and UI.

## Risks and Mitigations (pre-mortem)

| Risk | Mitigation |
|---|---|
| SSRF through redirects or DNS rebinding | Every hop goes through Smokescreen (public feeds). Company-network feeds use an IP-pinned connection, same-host-only redirects and a deny list (R3, R4). Tests cover each bypass. |
| Credential leak to a different origin | Manual redirects strip auth on an origin change. The URL host change discards credentials (FR-016, FR-023). Tests assert on outgoing request headers. |
| Mention or notification spam from feed content | Escaping, plus checking the rendering result, plus `disable_external_notifications` (R6). |
| Feed-link data leak between users through the cache | Access is checked before the cache. Personal narrows are keyed by user, and protected history is bucketed (R9). Tests issue two users' requests back to back. |
| Duplicate posts from concurrent workers | The scheduler sets `next_fetch_at` before enqueueing. The worker takes a row lock (`FOR UPDATE`) on the feed. The unique `(feed, item_key)` constraint (data-model §2). |
| Worker backlog under load | Multiple worker processes. Queue-length monitoring in `check_rabbitmq_queue.py`. Imported feeds' `next_fetch_at` is staggered. |
| Credentials key lost or rotated | `credentials_unreadable` status, with nothing sent. The UI asks for credentials to be re-entered (spec edge case). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New third-party dependency (`feedparser`) | Robust RSS and Atom parsing across real-world malformed feeds (FR-001) | A hand-written parser on `defusedxml`/`lxml` means a long tail of date, namespace and RDF edge cases (R5) |
| A second outbound HTTP path that bypasses Smokescreen (company-network adapter) | FR-027 requires reaching private-network hosts, with loopback and metadata addresses blocked based on the connected IP | Smokescreen can't express a per-role allow-private/deny-loopback policy. Re-resolving DNS after validation is vulnerable to rebinding (R4) |
| Feed Bot posts with `skip_stream_access_check=True` | The spec makes the saver's posting permission (FR-005) the gate, and a per-realm bot isn't in restricted *Who can post* groups | A cross-realm bot can't be subscribed to private channels (FR-006). Using the creator as sender breaks FR-014 (R1) |
| Two new long-running processes (scheduler daemon + queue worker) | Throughput: about 1.7 fetches/s with up to 10 s latency each (SC-006) | A single sequential daemon can't meet SC-002 at scale. Cron is too coarse (R2) |
| New header ⋮ menu (UX) | FR-030 requires **Copy feed link** in the view menu of every view, and no such menu exists | Sidebar popovers alone don't cover search or DM views. Flagged for design review (R15) |
