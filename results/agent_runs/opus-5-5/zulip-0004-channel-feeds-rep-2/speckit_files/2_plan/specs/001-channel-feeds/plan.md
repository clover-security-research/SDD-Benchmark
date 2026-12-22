# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel Feeds adds two independent capabilities to the Zulip server and web app:

1. **Feeds in**: an organization-owned subscription that polls an RSS, Atom or JSON Feed
   address and posts new items into a channel topic as a per-organization **Feed Bot**.
   Users in a new `can_add_feeds_group` realm setting add feeds. Channel subscribers
   (non-guests), the creator and admins maintain them. Credentials are encrypted and
   write-only. Normal feeds are fetched through the existing Smokescreen outbound path, and
   only admins can mark a feed as on the company network so it bypasses Smokescreen. A
   failing feed posts one health notice after 3 failures and pauses itself after 7 days.
2. **Feeds out**: signed `/feed/<narrow path>.atom|.json?u=&sig=` links for any narrow. They
   are served without a session, by running the same `fetch_messages` access path as
   `GET /messages` for the linked user on every request, with a 5-minute memcached layer
   whose keys never share content across access levels.

Technical approach (details in [research.md](./research.md)): new models
`ChannelFeed` / `ChannelFeedItem` / `UserFeedLinkKey`. A supervisor-run scheduler command
enqueues due feeds onto a new `channel_feeds` queue worker. The worker fetches with a
hardened `OutgoingSession` subclass (manual redirects, 2 MB cap, 10 s timeout, same-host
credentials), parses with `feedparser`, converts HTML with the existing
`convert_html_to_markdown`, and posts with `internal_send_stream_message`. REST endpoints
live under `/channel_feeds` and `/users/me/feed_links`, with `channel_feed` real-time events
and OpenAPI/API changelog entries. The web UI adds a feed modal, a channel settings Feeds
tab, an org settings section, a personal "Reset my feed links" action, and "Copy feed link"
menu items.

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) for the server; TypeScript plus Handlebars
templates for the web app. These are the versions already pinned by the repository
(`pyproject.toml`, `package.json`).

**Primary Dependencies**: Existing: Django, `requests` via `zerver/lib/outgoing_http.py`
(Smokescreen), `cryptography` (AESGCM), `defusedxml`, `orjson`, `beautifulsoup4` /
`zerver/lib/markdown/from_html.py`, RabbitMQ queue workers, memcached. **New**: `feedparser`
6.x (research R3).

**Storage**: PostgreSQL: new tables `zerver_channelfeed`, `zerver_channelfeeditem`,
`zerver_userfeedlinkkey`, and a new FK column `zerver_realm.can_add_feeds_group_id`. Memcached
for rendered feed-link bodies (TTL 300 s). A new secret `channel_feed_secrets_key` in
`zulip-secrets.conf`.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, with `responses` / `mock` for
HTTP, and `test_events.py` schema checks for events), `./tools/test-js-with-node` (node
tests for new TS modules), `./tools/lint` (ruff, mypy, eslint, tsc, OpenAPI validation),
`visual-test` skill screenshots for UI.

**Target Platform**: Linux server (Ubuntu/Debian Zulip installs and Zulip Cloud). Web and
desktop app clients. Mobile is out of scope (spec Assumptions).

**Project Type**: Web service and web application, inside the existing Zulip monorepo
(`zerver/`, `zproject/`, `web/`, `puppet/`, `starlight_help/`, `api_docs/`).

**Performance Goals**: New items posted within one interval + 2 min for 99% of successful
fetches (SC-002). 300 active feeds at 5 min (≈1 fetch/s) per organization with no effect on
message send/load latency (SC-009). A feed link with 500 readers polling every minute
renders ≤1×/5 min per audience, and >90% of requests are cache hits (SC-008).

**Constraints**: 10 s fetch timeout, 2 MB body cap, ≤5 redirects (FR-010). Preview rate
limit is 10/min and 60/h per user (R19). Secrets are never in any response, event, export,
or log (SC-005). No non-admin path reaches internal addresses (SC-010). Feed-link responses
are identical across all 404 causes (FR-038). Network I/O happens outside DB transactions.

**Scale/Scope**: Zulip Cloud has many thousands of realms. We expect 25% of paid realms to
have ≥1 feed (SC-011), with tens to hundreds of feeds each. Item records grow by about
18k rows per feed per year at 50 items/day. The work covers 7 user stories, 52 FRs, about 3
models, about 9 endpoints, 1 event type, 1 queue, 1 supervisor program, and 4 UI surfaces.

All Technical Context unknowns were resolved in [research.md](./research.md). No
`NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: no principles have
been ratified. As a reasonable substitute, the gates below come from the repository's
binding contributor rules (`AGENTS.md`, `docs/contributing/*`, `.claude/rules/*`). Those
rules are what reviewers will enforce. This substitution is recorded here, so it can be
revisited if a constitution is ratified later.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | **Understand before coding**: reuse existing patterns (AGENTS.md "Understand before coding", "Be consistent with existing code") | PASS | PASS | Reuses `OutgoingSession`/Smokescreen, `fetch_messages`/`access_narrow`, `parse_narrow_url`, `GroupPermissionSetting`, `convert_html_to_markdown`, `internal_send_stream_message`, `deliver_scheduled_messages` loop pattern, `assign_queue`, `RealmAuditLog`, `send_event_on_commit`, `ChannelFolder` export/import pattern (research R1–R21) |
| G2 | **Avoid duplicating access control** (AGENTS.md "Keep everything well factored… especially where access control… is involved") | PASS | PASS | Feed-link access goes only through `fetch_messages` (R11). Feed maintainer rules live in one function, `access_channel_feed_for_update` / `is_feed_maintainer` (R17), and the serializer uses the same predicate |
| G3 | **Testing**: ~98% backend coverage, tests in the same commit (AGENTS.md "Testing Requirements") | PASS | PASS | Test modules are planned per area (see Project Structure). New modules are kept at full coverage. Security SCs (SC-003/005/006/010) are mapped to tests in quickstart |
| G4 | **API changes documented with double-entry changelog** (`.claude/rules/api-changelog.md`) | PASS | PASS | [contracts/rest-api.md](./contracts/rest-api.md) and [contracts/events.md](./contracts/events.md) go into `zulip.yaml` with `ZF-` changelog entries. Version label is 14.0 (R22) |
| G5 | **Pause for discussion when: security-sensitive code, DB migrations, multi-subsystem changes, API design** (AGENTS.md "When to Pause and Discuss") | FLAG | FLAG (justified) | All four apply. Nobody is available to discuss, so each decision is recorded in research.md (marked "spec interpretation" where it reads the spec) and in Complexity Tracking below, for maintainer review before implementation merges |
| G6 | **Commit discipline**: minimal coherent commits, separate refactors/moves (AGENTS.md "Commit Discipline") | PASS | PASS | Phased commit plan below. Prep refactors are separate (e.g., exposing a send-permission dry-run helper, the Feed Bot `can_send_message_group` exemption) |
| G7 | **No silent UX decisions** (AGENTS.md "What Not To Do") | FLAG | PASS (recorded) | Copy feed link placement (R23), naming (R24) and message formats ([contracts/ui-and-messages.md](./contracts/ui-and-messages.md)) are listed as items for design review. Nothing existing is removed or hidden |
| G8 | **User-facing docs** (AGENTS.md "Help Center Documentation") | PASS | PASS | New help center articles planned (R24), following `docs/documentation/helpcenter.md` |
| G9 | **Migrations follow schema-migration guide** (`docs/subsystems/schema-migrations.md`) | PASS | PASS | The group setting uses a 3-step migration. New tables are additive. No backfill on large tables (no `UserProfile` column, R12) |

**Gate result**: PASS with the G5 flags justified. No unjustified violations, so planning
continues.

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
│   ├── events.md
│   ├── feed-links.md
│   ├── opml.md
│   └── ui-and-messages.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── channel_feeds.py              # NEW: ChannelFeed, ChannelFeedItem, UserFeedLinkKey
│   ├── realms.py                     # + can_add_feeds_group (GroupPermissionSetting)
│   ├── realm_audit_logs.py           # + CHANNEL_FEED_* (1101–1104), USER_FEED_LINKS_RESET (1110)
│   └── __init__.py                   # re-export new models
├── migrations/
│   ├── 0819_channelfeed_channelfeeditem_userfeedlinkkey.py   # NEW (numbers assigned at implementation)
│   ├── 0820_realm_can_add_feeds_group.py                     # NEW: add nullable FK
│   ├── 0821_set_default_value_for_can_add_feeds_group.py     # NEW: backfill role:members
│   └── 0822_alter_realm_can_add_feeds_group.py               # NEW: non-null
├── lib/
│   ├── channel_feeds/                # NEW package
│   │   ├── __init__.py
│   │   ├── access.py                 # channel_feeds_available, check_can_add_feeds, is_feed_maintainer,
│   │   │                             # access_channel_feed_for_update, channel_feed_dict (redaction)
│   │   ├── fetch.py                  # ChannelFeedSession, fetch_feed() → FetchResult (redirects, caps, auth)
│   │   ├── parse.py                  # feedparser + JSON Feed → ParsedFeed/ParsedItem, identity hashing
│   │   ├── render.py                 # item/overflow/notice Markdown, mention escaping, truncation
│   │   ├── secrets.py                # AESGCM encrypt/decrypt with CHANNEL_FEED_SECRETS_KEY
│   │   ├── feed_bot.py               # get_or_create_feed_bot(realm)
│   │   └── opml.py                   # export/import (GA)
│   ├── narrow_feeds.py               # NEW: link signing/verification, feed-link rendering (Atom/JSON), cache keys
│   ├── streams.py                    # Feed Bot exemption in check_stream_access_based_on_can_send_message_group
│   ├── rate_limiter.py               # + RateLimitedChannelFeedPreview
│   ├── event_types.py                # + EventChannelFeedAdd/Update/Remove
│   ├── events.py                     # + register keys (realm setting, server flags)
│   ├── export.py / import_realm.py   # + channel feed tables (no secrets)
├── actions/
│   ├── channel_feeds.py              # NEW: do_create/update/delete_channel_feed, do_process_channel_feed_fetch,
│   │                                 # do_reset_user_feed_links; audit logs + events
│   └── streams.py                    # on channel unarchive → set first_fetch_pending
├── views/
│   ├── channel_feeds.py              # NEW: REST endpoints (list/preview/create/update/delete/opml)
│   └── narrow_feeds.py               # NEW: serve_narrow_feed (no session), POST users/me/feed_links(+reset)
├── worker/
│   └── channel_feeds.py              # NEW: @assign_queue("channel_feeds")
├── management/commands/
│   ├── schedule_channel_feeds.py     # NEW: supervisor loop, enqueues due feeds
│   └── fetch_channel_feed.py         # NEW: run one feed's fetch synchronously (ops/debugging)
├── openapi/zulip.yaml                # endpoints, event, register keys
└── tests/
    ├── test_channel_feeds.py         # CRUD, permissions, redaction, events, audit logs
    ├── test_channel_feed_fetch.py    # fetch rules, SSRF/proxy, redirects, parsing, posting, health
    ├── test_narrow_feeds.py          # signing, access matrix, durability, cache/ETag, web-public
    ├── test_channel_feeds_opml.py    # export/import (GA)
    └── fixtures/channel_feeds/       # RSS/Atom/JSON/HTML fixtures

zproject/
├── urls.py                           # rest_path routes + /feed/… route
├── default_settings.py               # CHANNEL_FEEDS_ENABLED, CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK, rate-limit rule
└── computed_settings.py              # CHANNEL_FEED_SECRETS_KEY = get_secret("channel_feed_secrets_key")

scripts/setup/generate_secrets.py     # generate channel_feed_secrets_key
puppet/zulip/
├── manifests/app_frontend_base.pp    # + 'channel_feeds' in $base_queues
└── templates/supervisor/zulip-once.conf.template.erb   # + zulip_schedule_channel_feeds program
scripts/lib/check_rabbitmq_queue.py   # + channel_feeds queue thresholds
tools/run-dev                         # start scheduler in dev (queue worker auto-started)
pyproject.toml / uv.lock              # + feedparser

web/
├── src/
│   ├── channel_feeds_ui.ts           # NEW: add/edit modal, preview, Feeds panel, handle_event
│   ├── channel_feeds_data.ts         # NEW: client-side feed store for open panels
│   ├── settings_channel_feeds.ts     # NEW: org settings section (+ OPML in GA)
│   ├── feed_links.ts                 # NEW: Copy feed link (calls POST /json/users/me/feed_links)
│   ├── stream_popover.ts, topic_popover.ts, left_sidebar_navigation_area_popovers.ts,
│   │   message_view_header.ts        # menu items
│   ├── stream_settings_ui.ts         # Feeds tab
│   ├── settings_org.ts, settings_config.ts, settings_sections.ts, settings_panel_menu.ts
│   ├── settings_account.ts           # Reset my feed links
│   ├── server_events_dispatch.js     # channel_feed events
│   └── state_data.ts                 # zod schema for new register keys
├── templates/
│   ├── channel_feeds/channel_feed_modal.hbs, channel_feed_preview.hbs     # NEW
│   ├── stream_settings/channel_feeds_panel.hbs                            # NEW
│   ├── settings/channel_feeds_admin.hbs                                   # NEW
│   └── popovers/left_sidebar/*.hbs                                        # menu items
├── styles/channel_feeds.css          # NEW (if existing settings/modal styles are insufficient)
└── tests/channel_feeds_ui.test.cjs, feed_links.test.cjs                   # NEW

starlight_help/src/content/docs/
├── add-a-feed-to-a-channel.mdx       # NEW
├── manage-channel-feeds.mdx          # NEW (incl. company-network security note)
├── follow-zulip-in-a-feed-reader.mdx # NEW
└── rss.mdx (integration) + permissions articles   # updated
api_docs/unmerged.d/ZF-xxxxxx.md       # NEW changelog entry
```

**Structure Decision**: The existing Zulip monorepo layout is used as is. The server code
follows the `models → lib → actions → views` layering used by comparable recent features
(e.g., channel folders: `zerver/models/channel_folders.py`, `zerver/actions/channel_folders.py`,
`zerver/views/channel_folders.py`). The feed-fetching logic gets its own
`zerver/lib/channel_feeds/` package because it has several separately testable parts
(fetch, parse, render, secrets). Feed links are a separate `narrow_feeds` module, because
they're independent of feeds in (spec Story 2) and can ship or be reverted separately.

### Delivery phases and commit plan

Each item below is one or a few minimal commits that pass lint and tests on their own
(AGENTS.md Commit Discipline). Prep refactors come first.

**Phase A: Feeds out (Story 2, P1, independent)**
1. `models`: `UserFeedLinkKey` + migration; `USER_FEED_LINKS_RESET` audit type.
2. `narrow_feeds`: signing/verification, `serve_narrow_feed` with Atom/JSON output, cache,
   ETag, the 404 matrix; `POST /users/me/feed_links`, `/reset`; OpenAPI and changelog; tests
   (access matrix for SC-006, durability for SC-007).
3. Web: Copy feed link items, Personal settings → Reset; node tests; help center article.

**Phase B: Feeds in, core (Stories 1, 7, P1/P3)**
4. Prep: `feedparser` dependency; `channel_feed_secrets_key` secret and settings.
5. Realm `can_add_feeds_group` (3-step migration, API docs, settings UI picker).
6. Prep: Feed Bot helper + the narrowly scoped `can_send_message_group` exemption, with tests.
7. Models `ChannelFeed`, `ChannelFeedItem` + audit types.
8. `lib/channel_feeds` fetch/parse/render/secrets with unit tests (SSRF/proxy assertions,
   redirect classes, size/time caps, cross-host credential stripping, escaping).
9. Actions + REST CRUD + preview + rate limit + events + OpenAPI.
10. Scheduler command, `channel_feeds` worker, puppet/supervisor/run-dev wiring,
    `fetch_channel_feed` command.
11. Web: add/edit modal with preview, "Add a feed" entry points, org settings list.

**Phase C: Maintenance and health (Stories 3, 4, P2)**
12. Maintainer permissions on PATCH/DELETE, cross-channel moves, Feeds tab with live events.
13. Failure tracking, notices, 7-day auto-pause, archive/unarchive handling.

**Phase D: Company network (Story 5, P2)**
14. `on_company_network` with `trust_env=False` session, admin-only fields, server setting,
    audit entry, building icon, help center security notes.

**Phase E: GA (Story 6, P3)**
15. OPML export/import endpoints and UI.
16. Realm export/import support (no secrets; credentials-needed feeds come in paused).

### Pre-mortem (risks and mitigations)

| Risk | Mitigation |
|---|---|
| SSRF through redirects, or a company-network bypass that silently uses the proxy | Manual redirect loop through the same session. Tests assert proxy config per hop. `trust_env=False` is tested explicitly (R1, R2) |
| Secret leaks through events, logs, audit logs, exports or error messages | One serializer. `encrypted_secret` is never in `channel_feed_dict`. Tests grep every response/event/export/audit-log payload for a sentinel secret (SC-005) |
| A feed link leaks content across users through the cache | Audience-scoped cache keys, and the access check runs before every cache read (R13). Tests where two users share a narrow path but have different access |
| A duplicate post storm after edits, or concurrent workers | Unique `(feed, identity_hash)`, a row lock while posting, `first_fetch_pending` on address change (R8). SC-003 tests per edited field |
| Queue backlog delays all feeds | Jittered scheduling, a per-fetch hard timeout, `check_rabbitmq_queue` alerting thresholds |
| The Feed Bot posting exemption gets misused | The exemption covers `can_send_message_group` only, matches the exact realm Feed Bot id, and is covered by tests. Private-channel subscription is still required |
| Mention or wildcard injection from feed content | Escaping helper plus tests with `@**all**`, `@*group*`, `@_**x**`, and HTML containing them |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G5: security-sensitive design, migrations, API design and multi-subsystem change done without live maintainer discussion | Nobody was available, and the task requires completing the plan | Waiting for discussion would block the Spec Kit step. Every decision is recorded with rationale in research.md for review before merge |
| New third-party dependency (`feedparser`) | Robust parsing of real-world RSS/Atom (FR-002) | A hand-written `defusedxml` parser would be fragile on malformed feeds, which are common (R3) |
| Per-organization Feed Bot instead of the spec's "one per server" | Cross-realm bots can't be subscribed to a realm's private channels (FR-007) | A cross-realm bot breaks FR-007 and the "unsubscribed Feed Bot" edge case (R6) |
| An exemption in `check_stream_access_based_on_can_send_message_group` for Feed Bot | Feed Bot has no owner, so it would otherwise be blocked by restricted posting groups even after a permitted human configured the feed | Making Feed Bot `can_forge_sender` grants far broader rights. Per-feed impersonation of the creator contradicts FR-017/FR-018 |
| A new supervisor program and queue | Fetches are slow network I/O and must not block requests or other workers (SC-009) | Cron adds up to a minute of latency and causes overlapping runs. Running fetches in-request breaks SC-002/SC-009 (R7) |
