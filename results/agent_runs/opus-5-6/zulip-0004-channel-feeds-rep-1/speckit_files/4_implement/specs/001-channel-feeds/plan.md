# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Organizations subscribe channel topics to RSS, Atom and JSON feeds, posted by a built-in Feed Bot, and users can follow any Zulip view in a feed reader.

- **Feeds in**: a new supervised process claims due feeds, fetches them in a thread pool, and records items and messages in one transaction. Public feeds go through the existing Smokescreen proxy. Company-network feeds use a direct connection that checks the actual address against an operator's list.
- **Feeds out**: a signed URL identifies the user. Every request runs the same query as the message view, as that user; finished documents are reused only when the visible content is identical.

[research.md](research.md) has the reasons and alternatives, [data-model.md](data-model.md) the tables and state rules, and [contracts/](contracts/) the interfaces.

## Technical Context

**Language/Version**: Python ≥ 3.10; TypeScript and Handlebars for the web app; Puppet/ERB for deployment

**Primary Dependencies**: Django 5.2, `requests`/`urllib3` 2, `lxml`, `cryptography`, `markdownify`, `orjson`. All are already production dependencies; none is added

**Storage**: PostgreSQL (three new tables, one `Realm` column); memcached for finished feed documents; Redis for rate limits and the preview limit; one new secret in `zulip-secrets.conf`

**Testing**: `tools/test-backend` with `responses`, `time_machine` and local sockets; `tools/test-js-with-node`; `visual-test` skill; manual checks in [quickstart.md](quickstart.md)

**Target Platform**: Self-hosted Zulip servers on Linux, and Zulip Cloud

**Project Type**: Web application in an existing monorepo (Django server and web client)

**Performance Goals**: 99% of items within the interval plus 2 minutes (SC-002); over 90% of feed-link requests served from reused content (SC-008)

**Constraints**: 10 s and 2 MB per fetch; 5 redirects; no network or parsing work in message sending; access checked on every feed-link request

**Scale/Scope**: 1,000 feeds per organization by default; 500 readers per channel feed; 57 functional requirements in 7 stories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. As the specification assumes, the gates below come from `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass. Access control, message sending, group settings, audit log, analytics and outgoing requests are reused. New mechanisms are justified below |
| Minimal, coherent commits | Pass | Pass. See [Commit sequence](#commit-sequence) |
| Tests for all server changes, working offline | Pass | Pass. See [Testing](#testing) |
| API changes documented with the double-entry changelog | Pass | Pass. Listed per phase |
| Help center updated with user-facing changes | Pass | Pass. Listed per phase |
| Pause for discussion on security-sensitive code, migrations and unclear design | Noted | **Needs human review**; nobody was available. See [Review before merging](#review-before-merging) |

No unjustified violations.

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
│   └── messages-and-opml.md
└── tasks.md              # Created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; others are edited.

```text
zerver/
├── models/
│   ├── channel_feeds.py                 + ChannelFeed, ChannelFeedItem, FeedLinkSecret
│   ├── realms.py, realm_audit_logs.py, users.py (can_admin_user)
├── migrations/                          + four migrations
├── lib/
│   ├── channel_feeds/                   +
│   │   ├── access.py                      who can list, add, maintain; destination checks
│   │   ├── crypto.py                      encryption, redacted value class, site comparison
│   │   ├── fetch.py                       redirects, deadline, size limit, error codes
│   │   ├── internal_network.py            address rules and checked connection
│   │   ├── parse.py                       RSS, Atom, JSON Feed → items
│   │   ├── format.py                      items → safe message and topic text
│   │   └── opml.py                        export and import (GA)
│   ├── feed_links.py                    + path grammar, signing, fingerprint
│   ├── feed_documents.py                + Atom and JSON Feed output
│   ├── message_html.py                  + helpers moved from email_notifications.py
│   ├── feed_bot.py                      + creation and identification
│   ├── narrow.py                          shared fetch function, moved from the view
│   ├── streams.py, users.py, avatar.py, email_validation.py    Feed Bot rules
│   ├── events.py, event_types.py, event_schema.py, export.py, rate_limiter.py, integrations.py
├── actions/channel_feeds.py             + create, edit, delete, record check, send events
├── views/channel_feeds.py, feed_links.py  +
├── management/commands/
│   ├── process_channel_feeds.py         +
│   └── channel_feed_stats.py            +
├── filters.py, forms.py, checks.py, middleware.py, openapi/
└── tests/
    ├── test_channel_feeds.py, test_channel_feeds_fetch.py      +
    ├── test_channel_feeds_opml.py, test_feed_links.py          +
    └── fixtures/channel_feeds/          +
analytics/lib/counts.py
zproject/   urls.py, default_settings.py, computed_settings.py, prod_settings_template.py, sentry.py
web/
├── src/
│   ├── channel_feeds.ts                 + data and API calls
│   ├── channel_feeds_ui.ts              + panel, add/edit form, preview
│   ├── settings_channel_feeds.ts        + organization page, import/export, migration helper
│   ├── feed_links.ts                    + copy and reset
│   ├── stream_edit*.ts, stream_popover.ts, topic_popover.ts, message_view_header.ts,
│   │   left_sidebar_navigation_area_popovers.ts, settings_*.ts, state_data.ts,
│   │   server_event_types.ts, server_events_dispatch.js, hash_util.ts, hashchange.ts
├── templates/, styles/, tests/
puppet/zulip/   supervisor/zulip-once.conf.template.erb, nginx (app, nginx.conf), uwsgi.ini, logrotate
scripts/        setup/generate_secrets.py, restart-server, stop-server
tools/run-dev
starlight_help/src/content/docs/   + channel-feeds.mdx, follow-views-in-a-feed-reader.mdx
docs/production/, docs/subsystems/, api_docs/, templates/zerver/integrations/rss.md (+)
```

**Structure Decision**: Existing `models` / `lib` / `actions` / `views` layout. `lib/channel_feeds/` is a package so that the parts handling untrusted input (`fetch`, `parse`, `format`) stay separate from permissions, and so that threads import nothing that uses the database.

## Design rules

Each protects a requirement that would be easy to break by accident.

1. **One fetch function.** Preview and scheduled checks call the same `fetch_feed`; only the caller decides what to reveal. (FR-006)
2. **Credentials are checked at the point of sending**, against the site stored inside the encrypted value. (FR-027)
3. **One serializer** produces feed objects, and it has no access to decrypted values. (FR-026, FR-028)
4. **One access module**; the list endpoint and the event audience share a function. (FR-025, FR-051, FR-052)
5. **Permission checks use the acting person**, never the Feed Bot, which can post anywhere. (FR-004)
6. **No access logic in feed links.** They call the message view's own query. (FR-039)
7. **Nothing is returned before access checks**, including 304. (FR-044)
8. **One module turns feed text into Markdown**, and the rendered result is checked before sending. (FR-014)
9. **The Feed Bot cannot be administered** by anyone. (FR-005)

## Requirement coverage

| Requirements | Where designed |
|---|---|
| FR-001 to FR-010 (adding) | R6, R7, R14; [rest-api.md](contracts/rest-api.md) |
| FR-011 to FR-020 (running) | R2, R3, R4, R7; [data-model.md](data-model.md) state rules; [messages-and-opml.md](contracts/messages-and-opml.md) |
| FR-021 to FR-025 (maintaining) | Permission table in [rest-api.md](contracts/rest-api.md); address rules in [data-model.md](data-model.md) |
| FR-026 to FR-031 (secrets) | R8, R9; header rules in [rest-api.md](contracts/rest-api.md) |
| FR-032 to FR-036 (company network) | R4, R5; address rules in [data-model.md](data-model.md) |
| FR-037 to FR-045 (feed links) | R9 to R12, R17; [feed-links.md](contracts/feed-links.md) |
| FR-046 to FR-050 (export, import) | R15; [messages-and-opml.md](contracts/messages-and-opml.md) |
| FR-051 to FR-057 (API, administration, documentation) | R13, R16, R18; phases below |

## Phases

Stories 1–6 are for beta and story 7 for GA. Each phase can be merged alone. `CHANNEL_FEEDS_ENABLED` stays `False` in `default_settings.py` until phase D is complete, so no release exposes a partial feature.

| Phase | Content | Stories |
|---|---|---|
| A. Foundation | Shared message fetch, moved HTML helpers, models and migrations, permission setting, Feed Bot, encryption | — |
| B. Feeds in | Fetch, parse, format, worker, API, failure handling, form, channel tab, organization page | 1, 2, 5 |
| C. Company networks | Address rules, connection, mark, settings, operator documentation | 4 |
| D. Feeds out | Signing, view, documents, reuse, logging changes, menus, reset, web-public links | 3, 6 |
| E. GA | OPML, RSS page and migration helper | 7 |

D depends only on A, so B and D can proceed in parallel. Metrics, API documentation and help pages are part of the phase that adds the behavior.

### Commit sequence

1. `narrow`: move message fetching out of `get_messages_backend` (no change in behavior).
2. `email_notifications`: move URL and spoiler helpers to a shared module (move only).
3. Settings, secret and availability check.
4. `can_add_channel_feeds_group`: three migrations, API, web setting.
5. Feed Bot: creation, posting exemption, protection from administration.
6. Models and audit log types.
7. Fetcher; 8. parser; 9. formatter — each with tests, not yet used.
10. Actions, permissions, events and API for feeds.
11. `process_channel_feeds`, then failure notices and pausing, then deployment files.
12. Web: channel tab and form, organization page, channel menu.
13. Company-network connection, then the mark in API and web.
14. nginx, uWSGI, Sentry and filter changes. **Must come before 15.**
15. Signing and feed view, then documents and reuse, then unsigned links.
16. Web: Copy feed link and reset.
17. Metrics and `channel_feed_stats`.
18. Enable by default; help pages.
19. OPML; 20. RSS page and migration helper.

Commits 1 and 2 could be separate pull requests.

## Testing

Beyond ordinary coverage, these tests target the most serious failures:

- **Feed links match Zulip** (SC-004): for every view type × role × channel type, compare the feed's message IDs with `GET /messages` as the same user, then change access and compare again, including with `If-None-Match`.
- **Shared content**: two users with different mentions, and two subscribers with different protected history, loading alternately. A guest and a member loading the same channel when the guest cannot see a sender.
- **Idle user**: a soft-deactivated user's search feed includes messages sent while idle.
- **Destinations** (SC-006): a table of addresses, including IPv4-mapped IPv6 and this host's address inside an approved network; a name whose answer changes between lookups; redirects to each.
- **Slow and large responses**: a local server sending headers and body one byte at a time ends at 10 s; a small gzip that expands to 1 GB stops at 2 MB.
- **Credentials**: recording servers confirm which hosts receive them, across redirects, edits, previews and permanent moves.
- **Secrets** (SC-005): one test exercises the full life of a feed with distinctive secrets and searches responses, events, audit rows, messages, logs and an export for them.
- **At most once**: concurrent checks (`TransactionTestCase`), a crash between insert and send, an edit during a fetch.
- **Feed Bot**: an administrator cannot read its key, regenerate it, change it or deactivate it.
- **Hostile text**: fixtures asserting on rendered HTML, notification flags and message type.

UI work follows `.claude/rules/ui-testing.md`, including dark theme, narrow windows, long names and translated text.

## Review before merging

Decisions that `AGENTS.md` says should be discussed. Work can proceed on the stated choice.

| Topic | Choice made | Reviewer |
|---|---|---|
| Direct connections that bypass Smokescreen for marked feeds | R5. Off unless the operator approves networks | Security |
| Signed links work outside single sign-on, with no organization-wide switch | As specified; the spec suggests raising it with Copperleaf Health | Product, security |
| New button in the message view header | R17. Mentions, direct message and search views have no menu today | Design |
| Events that say "refetch" instead of carrying data | R13 | API maintainers |
| Organization data export leaves feeds out entirely | R15. OPML moves them | Product |
| Muted users' messages are omitted from feed links | R11. Matches what the web app shows | Product |

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate process with a thread pool | Slow feeds must not delay others or other work (FR-020) | An existing queue handles one slow fetch at a time |
| Own connection class for internal addresses | Rules must apply to the address actually connected to (FR-034) | Smokescreen's allow rules override its deny rules, and a check before connecting is defeated by changing DNS answers |
| Per-organization bot with special posting rules | Must be subscribable (FR-005) and able to post anywhere | Cross-realm bots cannot properly be subscribed |
| Feed parser on `lxml` | Three formats, malformed input, strict limits (FR-001, FR-012) | `feedparser` is a new dependency and lacks JSON Feed in its stable release |
