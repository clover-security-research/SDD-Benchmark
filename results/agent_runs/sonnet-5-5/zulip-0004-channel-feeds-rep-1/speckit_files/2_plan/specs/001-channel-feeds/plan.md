# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` (detached HEAD; no git branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Two halves, both built into the existing Zulip Django server and web app:

1. **Feeds in**: a new `ChannelFeed` model (organization-owned, encrypted write-only credentials), a
   `feed_fetch` queue plus a once-a-minute scheduler command that enqueues due feeds, a fetcher
   (RSS/Atom/JSON Feed parsing via `lxml`/`defusedxml`/`json`, conditional requests, 10 s / 2 MB /
   5-redirect limits), and a per-realm **Feed Bot** that posts through `internal_send_stream_message`.
   Outgoing requests go through the existing `OutgoingSession` (Smokescreen) by default; the
   "company network" mark selects a session without the SSRF-filtering proxy.
2. **Feeds out**: a signed, unauthenticated-by-session `/feeds/...` endpoint family that reuses the
   narrow/`get_messages_backend` machinery with the signing user as the viewer, renders Atom 1.0 or
   JSON Feed 1.1, and caches through memcached with a 5-minute freshness window keyed by the audience
   (shared only when content is provably identical for all readers).

Management uses a REST API (`/json/channel_feeds`, documented in OpenAPI), a channel-settings
"Feeds" tab, an organization-settings "Channel feeds" panel, a "Who can add feeds" group setting,
a personal-settings "Feeds" section (reset links), "Copy feed link" in every view's menu, realtime
events, audit-log entries, and help-center articles. OPML export/import (GA) and the RSS-bot
migration helper are separate, later phases of the same plan.

## Technical Context

**Language/Version**: Python 3.12+ (Django, per `pyproject.toml`) for the server; TypeScript + Handlebars for the web app.

**Primary Dependencies**: Existing only — Django, `requests` via `zerver.lib.outgoing_http.OutgoingSession`, `lxml`, `defusedxml`, `markdownify` (HTML→Markdown), `cryptography` (AES-GCM-style `Fernet`/`MultiFernet` for credentials), RabbitMQ queue workers, memcached. No new third-party package (a feed-parsing library such as `feedparser` is *not* currently a dependency; see research.md R2).

**Storage**: PostgreSQL via new models `ChannelFeed`, `ChannelFeedItem`, a `Realm.can_add_feeds_group` FK, a `UserProfile.feed_link_secret` field (or small `UserFeedLinkSecret` table; see research.md R7), new `AuditLogEventType` values; memcached for feed-link output; secrets file `zulip-secrets.conf` for the credentials key.

**Testing**: `./tools/test-backend` (new `zerver/tests/test_channel_feeds*.py`, OpenAPI validation, events tests via `EventsRegisterTest`), `./tools/test-js-with-node` for web modules, `/visual-test` skill for UI, `./tools/lint`.

**Target Platform**: Zulip server on Linux (production: Smokescreen present; development: no proxy); modern browsers and the desktop app.

**Project Type**: Web application (Django backend + TypeScript frontend) — existing monorepo.

**Performance Goals**: Hundreds of feeds per organization without affecting message delivery (SC-009): fetches only in dedicated queue workers; feed-link cache hit rate ≥ 90% (SC-008); at most one regeneration per 5-minute window per distinct audience key.

**Constraints**: 10 s fetch timeout, 2 MB body cap, ≤5 redirects, ≤10 posts per fetch, summary ≤ 1,000 chars, preview error excerpt ≤ 2,000 chars, notice excerpt ≤ 500 chars (never for authenticated/company-network feeds), feed-link freshness ≤ 5 min, no secret ever in responses/events/logs/audit/exports.

**Scale/Scope**: ~45 functional requirements; per-organization feeds in the hundreds; one new realm bot per organization; touches models, migrations, queue/worker, cron, views, OpenAPI, events, web settings UI, help center.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template: it defines no principles or
gates. The repository's own binding standard, `AGENTS.md` and `.claude/rules/*`, is therefore used
as the de facto constitution. Gates derived from it:

| Gate | Pre-research | Post-design |
|------|--------------|-------------|
| Reuse existing patterns (group settings, realm bots, queue workers, outgoing HTTP, audit log, events, rate limiter) | PASS | PASS — every subsystem above is reused, nothing parallel invented |
| Tests for all server changes, ~100% coverage, tests that follow `testing.md` | PASS (planned in quickstart/tasks) | PASS |
| API changes documented in OpenAPI + double-entry changelog (`api-changelog.md`, bump `API_FEATURE_LEVEL`) | PASS | PASS — contracts/ lists every endpoint/event/field |
| Minimal coherent commits; migrations isolated | PASS | PASS — commit sequence in "Delivery Sequence" |
| User-facing change ⇒ help-center updates (FR-045) | PASS | PASS |
| UI changes ⇒ UI testing checklist + visual test | PASS | PASS |
| Security-sensitive & migration work ⇒ pause for discussion (AGENTS.md "When to Pause") | **FLAG** | **FLAG** — see Complexity Tracking; nobody is available, so decisions are recorded in research.md for reviewer sign-off |
| No silent UX/design decisions | PASS | PASS — every judgment call is listed in research.md with alternatives |

No unjustified violations; the flag is recorded, not a blocker.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md              # This file
├── research.md          # Phase 0: decisions, rationale, alternatives
├── data-model.md        # Phase 1: models, fields, state machine, validation
├── quickstart.md        # Phase 1: runnable validation scenarios
├── contracts/
│   ├── rest-api.md      # /json/channel_feeds* and realm/user setting changes
│   ├── feed-links.md    # public /feeds/... endpoints
│   └── events.md        # channel_feed event, register/state fields
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

Existing Zulip layout; new files marked `+`, modified files `~`.

```text
zerver/
├── models/
│   + channel_feeds.py            # ChannelFeed, ChannelFeedItem
│   ~ realms.py                   # can_add_feeds_group (GroupPermissionSetting), channel_feeds_enabled helper
│   ~ users.py                    # feed_link_secret
│   ~ realm_audit_logs.py          # CHANNEL_FEED_* , FEED_LINKS_RESET event types
├── migrations/                   # 3 migrations: models; realm/user fields; Feed Bot for existing realms (separate commits)
├── lib/
│   + channel_feeds/
│   │   + fetch.py                # safe fetch (sessions, limits, validators, redirects)
│   │   + parse.py                # RSS/Atom/JSON Feed → normalized items
│   │   + render.py               # item → Zulip Markdown (mention-neutralising, truncation)
│   │   + credentials.py          # encrypt/decrypt, redacted URL helpers
│   │   + poll.py                 # due-feed selection, failure state machine, posting, dedup
│   │   + actions.py              # do_create/update/delete_channel_feed, audit + events
│   │   + opml.py                 # GA: export/import
│   + feed_links.py               # signing, narrow→feed, Atom/JSON renderers, cache keys
│   ~ events.py / event_schema.py # channel_feed events + register state
│   ~ exceptions.py               # ErrorCode additions
├── actions/                      # (feed hooks on message edit/delete only if needed for cache; see R9)
├── views/
│   + channel_feeds.py            # REST handlers + preview
│   + feed_links.py               # public /feeds/ handlers
├── worker/
│   + channel_feed_fetch.py       # @assign_queue("channel_feed_fetch")
├── management/commands/
│   + enqueue_channel_feed_fetches.py   # run each minute by cron
├── openapi/ (zulip.yaml, python_examples, curl_examples), tests/
│   + test_channel_feeds.py, test_channel_feed_fetch.py, test_channel_feed_credentials.py,
│     test_feed_links.py, test_channel_feed_opml.py
zproject/
├── ~ computed_settings.py        # CHANNEL_FEEDS_ENABLED, REALM_INTERNAL_BOTS += Feed Bot, credentials key
├── ~ default_settings.py, prod_settings_template.py, urls.py
puppet/zulip/…                    # cron entry, supervisor queue worker, rate-limit/queue lists
scripts/setup/generate_secrets.py # generate channel_feed_credentials_key
web/
├── src/ + channel_feeds_ui.ts, channel_feeds_data.ts, feed_links.ts (+ ~ stream settings, org settings, personal settings, popovers, server_events_dispatch, state_data)
├── templates/ + stream_settings/stream_feeds.hbs, settings/channel_feeds_admin.hbs, feed_edit_modal.hbs, …
└── tests/ + channel_feeds_*.test.cjs
starlight_help/src/content/docs/  # add-a-feed, manage-feeds, feed-links, company-network-feeds, opml (FR-045)
api_docs/changelog.md, zerver/openapi/zulip.yaml, version.py (API_FEATURE_LEVEL)
```

**Structure Decision**: Use Zulip's existing single Django project plus `web/` layout; put all new
backend logic in a `zerver/lib/channel_feeds/` package and a model file `zerver/models/channel_feeds.py`
(Zulip puts models in `zerver/models/` and domain logic in `zerver/lib/`). No new Django app, service or
process type beyond one queue worker and one cron command, matching how scheduled messages and
digest emails work.

## Delivery Sequence (maps to Scope and Phasing)

1. Prep: Feed Bot as realm internal bot (+ data migration for existing realms); credentials key setting/secret generation.
2. Models, migrations, audit event types, realm `can_add_feeds_group`.
3. Fetch/parse/render library with unit tests (no I/O side effects).
4. Poller, worker, cron command, failure/pause state machine, notices.
5. REST API + preview + OpenAPI + events (Stories 1–4 backend).
6. Web UI: channel Feeds tab, org panel, add/edit modal (Stories 1–4 frontend).
7. Feed links: signing, endpoints, caching, rate limits, copy-link menu items, reset (Stories 5–6).
8. Help center and changelog.
9. GA: OPML export/import (Story 7). Story 8 helper (help-center link + post-save deactivate offer) may ship with step 6.

## Complexity Tracking

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| New queue + cron command | FR-017: isolation of slow feeds, no double fetch | Fetching in a single cron loop lets one slow feed delay all others |
| Second HTTP session type that bypasses Smokescreen | FR-025 company-network feeds | No other way to reach internal hosts; limited to admin-set flag, same limits |
| Encrypted credential column | FR-028 | Plain storage violates write-only requirement; reuses `cryptography` already a dependency |
| Realm-internal Feed Bot + migration | FR-009 sender not tied to any person | Using creator's or Notification Bot identity violates FR-013 / hides ownership |
| Security-sensitive scope (SSRF, secrets, bearer links) and migrations | Inherent in spec | AGENTS.md says to pause; nobody is available, so each decision is recorded in research.md for reviewer sign-off |
