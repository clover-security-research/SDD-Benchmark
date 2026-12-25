# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This plan was produced by `/speckit-plan` without a human available for questions. Every decision that
the template would normally ask about is recorded below and in [research.md](research.md) with its rationale.
Items marked **REVIEW** need a human decision before implementation starts (see "Open review items").

## Summary

Channel Feeds has two halves that share the existing Zulip server.

1. **Feeds in.** A channel feed is an external RSS, Atom or JSON Feed address that posts into one channel and topic.
   A Django-side poller fetches each feed on its interval through the existing `OutgoingSession` (so standard outbound
   restrictions apply), parses items with `defusedxml` or `orjson`, converts them to Zulip Markdown, and posts them as
   the new Feed Bot system account. Item identity is tracked per feed in a hashed-key table so each item is posted at
   most once. Credentials are encrypted at rest with PyNaCl `SecretBox`, the same primitive the push-notification
   code already uses.
2. **Feeds out.** A signed, unauthenticated-by-session HTTP endpoint at `/feed/<narrow path>.atom|.json` returns the 50
   newest messages a user can see in a narrow. It reuses the existing narrow parser and `fetch_messages` /
   `access_narrow` logic, so visibility rules are the same as the web app. Signatures are HMAC-SHA256 over the user id
   and narrow path, keyed by a per-user secret that Reset regenerates. Web-public views use unsigned links.

The web app adds an "Add a feed" dialog, a Feeds section in channel settings, a "Copy feed link" entry in the view
menu, and a feed-link reset control in personal settings. Management of feeds is exposed through a REST API
documented in `zerver/openapi/zulip.yaml`.

## Technical Context

**Language/Version**: Python >= 3.10 (`requires-python` in `pyproject.toml`) for the server; TypeScript for the web
app under `web/src/`.

**Primary Dependencies**: Django with `@typed_endpoint` handlers (existing, the Zulip convention); `requests` through
`zerver/lib/outgoing_http.py` (existing); `defusedxml` for RSS/Atom/OPML parsing (existing dependency); `orjson` for
JSON Feed (existing); `markdownify` for HTML-to-Markdown conversion (existing dependency); `pynacl` for credential
encryption (existing dependency). **No new third-party dependency is added.** `feedparser` was considered and rejected
(see research.md, R-2).

**Storage**: PostgreSQL via Django models. Three new tables (`ChannelFeed`, `ChannelFeedItem`,
`ChannelFeedCredential`) and one new `UserProfile` column (`feed_link_secret`). See [data-model.md](data-model.md).

**Testing**: Backend: Django test runner through `./tools/test-backend zerver.tests.test_channel_feeds*` (new files
under `zerver/tests/`). Frontend: `./tools/test-js-with-node` for new modules. UI: the `visual-test` skill for the
dialog, settings section and menu item. Schema: `zerver/openapi/zulip.yaml` is validated by the existing OpenAPI tests.

**Target Platform**: Linux servers (Zulip Cloud and self-hosted), run under supervisor like the existing
`deliver_scheduled_messages` process; modern evergreen browsers for the web app.

**Project Type**: Web application (Django server plus TypeScript single-page web app, in one repository).

**Performance Goals**: Feed-link responses under 2 s at p95 (SC-004). With 500 readers polling a public link every
5 minutes, at most one render per view and format per 5-minute window (SC-009), which the shared cache enforces for
web-public links. Poller throughput is bounded by the per-feed fetch timeout of 10 s and the 2 MB body cap.

**Constraints**: 10 s fetch timeout, 2 MB response cap, 5 redirects maximum, 1,000-character item summaries,
2,000-character preview bodies, 500-character failure bodies, 10 item messages per fetch, 50 messages per feed link,
5-minute cache (all from the PRD and fixed by the spec). Secrets never leave the fetch worker in plaintext and are
never returned by any API. Feed links must not leak messages across visibility boundaries (FR-040).

**Scale/Scope**: Per organization, tens to low hundreds of feeds (sized for the PRD's pilot cohort); each poll cycle
enqueues one job per due feed. Feed-link traffic is the larger load and is what the cache is for.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified
rules. There are therefore no constitution gates to pass or fail. The repository's own rules in `AGENTS.md` were used
as the gate instead:

| AGENTS.md "pause and discuss" trigger | Applies? | Handling in this plan |
|---|---|---|
| Security-sensitive code | **Yes**: company-network fetching, credential storage, feed-link signing and authorization | Designed to the spec's constraints; the company-network path is flagged **REVIEW-1** and must pass security review before tasks in that area are implemented |
| Database migrations | **Yes**: new tables, a `UserProfile` column, a new system bot | Migration plan is in data-model.md; flagged **REVIEW-2** for the migration review before merge |
| Changes behaviour in several subsystems | **Yes**: models, actions, worker, public HTTP route, API, web app, help center, audit log, events, analytics | Split into the commit sequence in the Project Structure below, so each commit is coherent |
| Performance implications unclear | Partly: feed-link rendering load | Covered by the 5-minute shared cache and measured in quickstart.md |
| Feature design not fully specified | No: the spec is complete, with four assumptions recorded there | None |
| API or data model not fully specified | Partly: REST shape is new | Proposed in contracts/channel-feeds-api.md; **REVIEW-3** for API review under `docs/processes/api-design.md` |

**Result**: PASS on the template's terms (no principles to violate). The three REVIEW items are not blockers for
writing tasks, but they block merging the related commits.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── spec.md                       # /speckit-specify output
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output
├── data-model.md                 # Phase 1 output
├── quickstart.md                 # Phase 1 output
├── contracts/
│   ├── feed-link-http.md         # Public feed-link endpoint
│   ├── channel-feeds-api.md      # REST API for managing feeds, preview, OPML, reset, events
│   └── opml-format.md            # OPML 2.0 export and import rules
├── checklists/
│   └── requirements.md
└── tasks.md                      # Produced later by /speckit-tasks (NOT created by /speckit-plan)
```

### Source Code (repository root)

The repository is Zulip. Feature code follows the layout of the closest existing feature, **channel folders**
(`zerver/models/channel_folders.py`, `zerver/actions/channel_folders.py`, `zerver/views/channel_folders.py`).

```text
zerver/
├── models/
│   └── channel_feeds.py          # ChannelFeed, ChannelFeedItem, ChannelFeedCredential
├── migrations/
│   └── 0819_channel_feeds.py     # Tables, UserProfile.feed_link_secret, Feed Bot backfill (see data-model.md)
├── lib/
│   ├── channel_feeds/
│   │   ├── __init__.py
│   │   ├── fetch.py              # Fetch with limits, redirects, validators; no DB writes
│   │   ├── parse.py              # RSS 0.9x/2.0, Atom 1.0, JSON Feed 1.0/1.1 -> normalised items
│   │   ├── render.py             # Item -> Zulip Markdown message body, sanitisation, truncation
│   │   ├── credentials.py        # SecretBox encrypt/decrypt, key lookup (only the fetch path decrypts)
│   │   ├── feed_link.py          # Signature create/verify, narrow path parsing, validators
│   │   └── opml.py               # OPML export and import (stdlib ElementTree out, defusedxml in)
│   └── narrow.py                 # Reused as-is: parse, access_narrow, is_web_public_narrow
├── actions/
│   └── channel_feeds.py          # create/preview/edit/pause/resume/delete, reset secret, audit + events
├── worker/
│   └── deferred_work.py          # New "channel_feed_fetch" job handler (existing worker)
├── management/commands/
│   └── deliver_channel_feeds.py  # Loop every minute, enqueue due feeds (mirrors deliver_scheduled_messages)
├── views/
│   ├── channel_feeds.py          # REST handlers (typed_endpoint) for feeds, preview, OPML, reset
│   └── feed_links.py             # Public GET /feed/<narrow>.<format> handler (no session, signature checked)
└── tests/
    ├── test_channel_feeds.py                  # Model/action tests, permissions, audit, events
    ├── test_channel_feeds_fetch.py            # Fetch limits, redirects, validators, failure notices
    ├── test_channel_feeds_parse_render.py     # Formats, sanitisation, truncation, item identity
    ├── test_channel_feeds_credentials.py      # Encryption, key missing, no secret in responses/exports
    ├── test_channel_feed_links.py             # Signature, reset, deactivation, web-public, visibility, cache
    └── test_channel_feeds_opml.py             # Export contents, import matching and fallback

zproject/
├── urls.py                       # Route for /feed/<narrow>.<format>
├── default_settings.py           # CHANNEL_FEEDS_ENABLED (operator switch, FR-045)
└── config.py                     # get_secret("channel_feeds_encryption_key") (FR-029)

zproject/computed_settings.py     # INTERNAL_BOTS: add FEED_BOT ("feed-bot@%s", "Feed Bot")

zerver/models/realms.py           # can_add_feeds_group GroupPermissionSetting (default role:members)
zerver/models/realm_audit_logs.py # CHANNEL_FEED_* event types (next free block)
zerver/models/users.py            # feed_link_secret field

zerver/actions/streams.py         # Archive pauses feeds; unarchive resumes system-paused feeds
zerver/openapi/zulip.yaml         # Channel feeds endpoints (changelog per .claude/rules/api-changelog.md)
zerver/lib/events.py              # channel_feed event type and schema (docs/subsystems/events-system.md)
analytics/lib/counts.py           # Operator counts for FR-050 (CountStat entries)

web/src/
├── channel_feeds.ts              # Dialog orchestration: add, preview, edit, pause, resume, delete
├── channel_feeds_ui.ts           # Feeds list in channel settings
├── channel_feed_link.ts          # Copy feed link for a view (builds URL, handles web-public case)
└── channel_feeds_data.ts         # Local store updated from events

web/templates/channel_feeds/      # Dialog and list templates (.hbs)
web/tests/channel_feeds.test.cjs  # Node tests for pure helpers (placeholder substitution, URL building)

starlight_help/src/content/docs/  # Channel feeds article and RSS integration page update (FR-048)
docs/                             # Subsystem note only if the poller design needs one (not required by default)
```

**Structure Decision**: One Django app module (`zerver/lib/channel_feeds/`) for the feature's logic, with thin
`views` and `actions` following the channel-folder pattern. The feature keeps all network I/O in `fetch.py` and all
decryption in `credentials.py`, so the security-sensitive surface is small and reviewable. The web app adds new
`channel_feeds*` modules rather than editing `stream_settings_ui.ts` heavily.

### Commit sequence (each commit lint- and test-clean)

1. `models: Add channel feed tables and feed-link secret` (models, migration 0819, no behaviour)
2. `bots: Add Feed Bot system account` (settings, backfill for existing realms, tests)
3. `lib: Add feed parsing and rendering` (parse, render, no DB, unit tests)
4. `lib: Add bounded feed fetching` (fetch with timeouts, limits, redirects; no company-network path yet)
5. `settings: Add can_add_feeds and server switch` (realm setting, operator switch, tests)
6. `credentials: Encrypt feed credentials` (SecretBox, key check; tests)
7. `actions: Add channel feed create, preview, edit, pause, delete` (with audit and events; tests)
8. `worker: Post feed items and failure notices` (deferred job, poller command, system pause on archive; tests)
9. `api: Add channel feed REST endpoints` (views, openapi changelog, tests)
10. `feed links: Add signed feed link endpoint` (signature, narrow, cache, reset; tests)
11. `opml: Add export and import` (tests)
12. `company network: Add server-network fetch mark` (**REVIEW-1**; isolated so it can be dropped)
13. `web: Add channel feeds settings and dialog` (TypeScript, templates, node tests, visual tests)
14. `web: Add Copy feed link to view menus` (TypeScript, visual tests)
15. `docs: Add help center article and RSS page update` (help center per `docs/documentation/helpcenter.md`)
16. `analytics: Add channel feed counters` (FR-050)

Commit 12 is deliberately separable: if REVIEW-1 is rejected, the rest of the feature remains valid and every
company-network reference is confined to that commit and to `can_set_company_network` in the API.

## Complexity Tracking

> Constitution has no ratified principles, so there are no constitution violations. The items below are the
> deliberate departures from the simplest design, recorded for review.

| Departure | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Second outbound path that bypasses the Smokescreen proxy for company-network feeds (REVIEW-1) | FR-024 requires intranet feeds to be reachable from the server's own network, which the proxy's default ACL blocks | Forcing every feed through Smokescreen would make FR-024 unachievable; routing everything direct would remove the existing SSRF protection for all feeds |
| Per-user feed-link secret stored on `UserProfile`, not derived from the server key | Reset must revoke one user's links without affecting others (FR-036) | Deriving from `secret_key` would make Reset affect every user, or require a second per-user counter with the same storage cost |
| Separate `ChannelFeedCredential` table | Secrets must be readable only by the fetch path and never leak through the feed model's serializers (FR-028, SC-006) | Columns on `ChannelFeed` would be serialised by default in API and audit code paths |
| Feed items recorded in a separate table keyed by hash | Item identity is per feed and must not store raw identifiers from external sources | Storing raw guids would keep external strings in the database and is larger than a fixed-size hash |
| Feed polling as a process that enqueues jobs | Keeps each fetch bounded by the 10 s timeout and lets one slow host not delay others | Fetching inline in one loop would let a slow feed delay every feed in the loop |

## Decisions summary

The full rationale and rejected alternatives are in [research.md](research.md). The short list:

- **R-1 Parsing**: stdlib-style XML via `defusedxml`, JSON via `orjson`; no `feedparser`.
- **R-2 Feed library**: no new dependency. Rejected `feedparser` (new unreviewed dependency, weaker limit control).
- **R-3 HTML to Markdown**: `markdownify` with scripts and styles removed first; then Zulip's own Markdown renderer,
  which does not render raw HTML, is the final sanitiser (FR-017).
- **R-4 Fetching**: `OutgoingSession` with a role name per feed class; manual redirect loop capped at 5; streamed body
  capped at 2 MB; 10 s timeout.
- **R-5 Polling**: `deliver_channel_feeds` management command, one-minute loop like `deliver_scheduled_messages`,
  claims due feeds with a conditional update, enqueues `channel_feed_fetch` on `deferred_work`.
- **R-6 Posting semantics**: at-most-once. The item row is claimed before the message is sent; a crash between the
  two skips that item rather than duplicating it.
- **R-7 Credentials**: PyNaCl `SecretBox` with `channel_feeds_encryption_key` from `get_secret`; decrypt only in fetch.
- **R-8 Feed-link signing**: HMAC-SHA256 over `"<user_id>:<narrow path as decoded from the URL>"`, keyed with
  `UserProfile.feed_link_secret`, compared with `hmac.compare_digest`.
- **R-9 Feed-link caching**: Django cache, 5-minute timeout, key `(realm, format, narrow, user_id or none)`; ETag from
  newest message id and last edit timestamp; 304 on `If-None-Match`.
- **R-10 Archived channels**: system pause with a `pause_reason` value, separate from a user pause, so unarchive
  resumes only system pauses.
- **R-11 Permissions**: `can_add_feeds_group` realm setting with default `role:members` (members excluding guests,
  matching the existing `Members` system group semantics), plus the spec's edit and pause rules.

## Open review items

- **REVIEW-1 (security)**: company-network fetching (commit 12). Needs a security review before implementation
  because it lets an administrator make the server request internal addresses. Mitigations in the design: owner/admin
  only, same limits, separate `OutgoingSession` role for auditing, and the commit can be dropped without affecting
  other commits.
- **REVIEW-2 (migration)**: migration 0819 adds tables, a `UserProfile` column, and backfills the Feed Bot into
  existing realms. Needs a migration review per `docs/subsystems/schema-migrations.md`.
- **REVIEW-3 (API)**: the REST shape in contracts/channel-feeds-api.md needs API review per
  `docs/processes/api-design.md`. The paths use `channel_feeds` because the existing API path names are `streams`,
  and the new feature should not add another legacy name.
- **Terminology**: the web app already uses "channel feed" for the interleaved channel view (`#feed` hash and
  `go_to_channel_feed_tooltip.hbs`). User-facing strings should say "feed" or "channel feed" with care; the
  backend uses `ChannelFeed` for external feeds only.
