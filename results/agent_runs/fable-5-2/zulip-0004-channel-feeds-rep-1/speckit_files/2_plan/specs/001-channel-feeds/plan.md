# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel Feeds has two independent halves:

- **Feeds in**: a channel topic subscribes to an RSS, Atom or JSON Feed
  address. A scheduler command claims due feeds and a queue worker fetches
  them through the server's existing outbound proxy protection, parses them
  with `defusedxml`/`json`, remembers every item, and posts new ones as a
  cross-realm **Feed Bot**. Credentials are write-only, encrypted in their
  own table and bound to the host they were entered for. Company-network
  feeds are an operator opt-in, markable only by administrators, fetched
  through an in-process connection policy that pins the resolved address and
  refuses host-local and metadata addresses at every redirect hop.
- **Feeds out**: `GET /feed/<view path>.(atom|json)?u=&sig=` returns the 50
  newest messages of a view. The link is an HMAC over the user and the
  canonical view with a per-user secret; it only identifies the reader. What
  the reader gets is decided on every request by the same message-fetch and
  message-access code as `GET /messages`, so a link never carries access of
  its own. Responses are reused only between readers entitled to identical
  content.

Technical decisions and their reasons are in [research.md](./research.md);
entities in [data-model.md](./data-model.md); interfaces in
[contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server), TypeScript + Handlebars + CSS (web app)

**Primary Dependencies**: Django; `requests` via `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen); `defusedxml`; `markdownify` via `zerver.lib.markdown.from_html`; `cryptography` (AES-GCM); `django.utils.feedgenerator` for Atom output. No new third-party dependency.

**Storage**: PostgreSQL (four new tables, one new `Realm` column); memcached through the Django cache for reusable feed-link responses; RabbitMQ queue `channel_feeds`; Redis through the existing rate limiter

**Testing**: `./tools/test-backend` (Django test classes, `responses` for HTTP), `./tools/test-js-with-node`, `./tools/test-api` (OpenAPI), `./tools/lint` (ruff, mypy, tsc), Puppeteer visual checks via the `/visual-test` skill

**Target Platform**: Zulip server on Linux (self-hosted and Zulip Cloud); web app in supported browsers. Mobile and desktop clients only need to tolerate the new event type.

**Project Type**: Web application (Django backend + TypeScript frontend) in an existing monorepo

**Performance Goals**: 500 feeds per organization fetched within interval + 2 minutes (SC-002); 500 concurrent readers of one channel feed link with ≥ 90% of those requests served from a stored response (SC-008); unchanged feeds cost one conditional request

**Constraints**: fetch limits 10 s / 2 MB decoded / 5 redirects; at most 10 posts per feed per fetch; stored feed-link responses live ≤ 300 s and loss of access is effective on the next request; credentials and feed-link secrets never leave the server; no unfiltered outbound request path in any deployment mode

**Scale/Scope**: about 55 functional requirements; 4 models, about 10 API endpoints, 1 public feed endpoint, 1 event type, 1 management command, 1 queue worker, 1 realm group setting, 3 server settings, 1 secret, web UI in channel settings, organization settings, personal settings and view menus, help center and API documentation

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and defines no
principles (research R-19). The gates below are taken from the repository's
`AGENTS.md` and `.claude/rules/`, which are the binding project rules.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Understand before coding (AGENTS "Understand before coding") | PASS | Existing code read and cited by symbol in research.md: `OutgoingSession`, `fetch_messages`, `access_narrow`, `get_base_query_for_search`, `bulk_access_messages`, `access_stream_for_send_message`, `REALM_PERMISSION_GROUP_SETTINGS`, `INTERNAL_BOTS`, `bulk_add_subscriptions`, `NON_EXPORTED_TABLES`, `parse_narrow_url`, `ZulipMarkdownConverter`. |
| Reuse; no duplicated access-control logic (AGENTS "Code Style") | PASS | Message access, channel access, posting permission, group settings, rate limiting, audit log and outbound protection all call existing functions; one new permission function for feed edits is shared by API and import. |
| Minimal coherent commits; moves separate from changes (AGENTS "Commit Discipline") | PASS | Commit sequence below; prep refactors (`parse_narrow_url` split, mention-free send option) are separate commits. |
| Tests with every server change, ~98% coverage (AGENTS "Testing Requirements") | PASS | Test modules listed in Project Structure; each commit carries its tests. |
| API changes documented with double-entry changelog (`.claude/rules/api-changelog.md`) | PASS | One feature-level bump; `zulip.yaml` and `api_docs/changelog.md` updated in the API commits. |
| UI changes manually and visually verified (`.claude/rules/ui-testing.md`) | PASS (planned) | Visual test pass required per UI commit; listed in quickstart. |
| User-facing docs (AGENTS "Help Center Documentation") | PASS (planned) | Help center pages and RSS integration page in the documentation commit (FR-054). |
| No silent design or UX decisions (AGENTS "What Not To Do") | PASS with flags | Decisions that narrow the spec are marked **REVIEW** in research.md (R-05, R-10, R-18). |
| Pause-and-discuss triggers (AGENTS "When to Pause and Discuss") | FLAGGED | Applies: security-sensitive code, database migrations, several subsystems, new API and data model. Nobody was available; decisions are recorded for review rather than blocking this step. See Complexity Tracking. |

**Post-design re-check (after Phase 1)**: no new violations. The design adds
no dependency, no new service, and no second copy of any access rule. The
one deviation from the spec text (FR-004, research R-05) is recorded and
justified.

## Security design summary

The spec's highest-stakes requirements, and the single place each is
enforced:

| Property | Enforced by |
|---|---|
| A feed link never grants access (FR-036) | Feed-link view calls `fetch_messages` + `bulk_access_messages` for the link's user on every request; no stored response is selected before that request's checks pass. |
| No cross-reader delivery (FR-041) | Stored responses exist only for the `shared-channel` and `web-public` classes; personal views are never stored. |
| Links cannot be forged or probed (FR-034, FR-035, FR-037) | HMAC over realm, user and canonical narrow; constant-time compare; one fixed 404; one generic empty feed. |
| Feeds reach only public addresses (FR-011) | `OutgoingSession` per hop; in-process public-only policy when no proxy is configured. |
| Company-network scope (FR-028 to FR-031) | Operator setting, forced off on Zulip Cloud; administrator-only mark, re-checked at fetch time; pinned-address connection policy per hop; mark dropped on address change by non-administrators. |
| Credentials never disclosed or redirected (FR-024 to FR-027) | Separate non-exported table; AES-GCM with the origin as associated data; attached only to same-origin hops; removed on origin or auth change. |
| Feeds cannot be used to post where the actor could not (FR-003, FR-020) | `access_stream_for_send_message` for the acting user on add, move and import; address/channel/auth edits need the add-feeds permission. |
| Feed content is inert (FR-015) | Mention syntax neutralized and mention processing disabled at send; http/https links only; excerpts in a safe fence or inserted as text. |
| Lists and events respect channel access (FR-022, FR-023) | Recipients from `can_access_stream_metadata_user_ids`; payloads carry `url_host` only. |
| OPML import is safe (FR-047) | Size check before parsing; `defusedxml`; validate-all-then-create in one transaction. |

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
│   └── events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── channel_feeds.py            # NEW ChannelFeed, ChannelFeedCredential, ChannelFeedItem, FeedLinkSecret
│   ├── realms.py                   # can_add_channel_feeds_group
│   └── realm_audit_logs.py         # new AuditLogType values
├── migrations/                     # schema migrations; Feed Bot data migration
├── lib/
│   ├── channel_feeds/              # NEW package
│   │   ├── fetch.py                # redirect loop, limits, address policy, credentials attach
│   │   ├── parse.py                # RSS / Atom / JSON Feed → ParsedFeed
│   │   ├── format.py               # item → message content, topic, notices, redaction
│   │   ├── credentials.py          # AES-GCM encrypt/decrypt bound to origin
│   │   ├── validation.py           # shared validation for add / edit / import
│   │   ├── permissions.py          # who may view, add, edit which fields
│   │   └── opml.py                 # export and import
│   ├── feed_links.py               # NEW signing, path parsing, access decision, Atom/JSON building, reuse
│   ├── url_decoding.py             # split parse_narrow_url so a path can be parsed
│   ├── outgoing_http.py            # unchanged API; reused
│   ├── events.py, event_types.py   # channel_feed state and events
│   ├── export.py, import_realm.py  # export feeds/items; exclude secrets
│   └── rate_limiter.py             # unchanged; new domains via settings
├── actions/
│   ├── channel_feeds.py            # NEW do_create/update/delete, fetch result handling, events, audit
│   ├── feed_links.py               # NEW do_reset_feed_links
│   ├── message_send.py             # mention-free option for internal stream messages
│   └── streams.py                  # pause on archive; feeds sent with channel access gain
├── views/
│   ├── channel_feeds.py            # NEW REST endpoints incl. preview and OPML
│   └── feed_links.py               # NEW POST /feed_links, reset, GET /feed/<path>
├── worker/channel_feeds.py         # NEW queue worker
├── management/commands/fetch_channel_feeds.py   # NEW scheduler loop
├── openapi/zulip.yaml              # endpoints, events, register fields
└── tests/
    ├── test_channel_feeds.py       # API, permissions, events, audit
    ├── test_channel_feed_fetch.py  # limits, redirects, address policy, credentials
    ├── test_channel_feed_parse.py  # formats, identity, hostile content
    ├── test_feed_links.py          # signature, access on each request, reuse, 404 uniformity
    ├── test_channel_feeds_opml.py
    └── fixtures/channel_feeds/     # sample feeds and OPML files

zproject/
├── default_settings.py             # FEED_BOT, CHANNEL_FEEDS_*, rate-limit domains
├── computed_settings.py            # INTERNAL_BOTS, CROSS_REALM_BOT_EMAILS, secret
├── urls.py                         # routes
└── prod_settings_template.py       # documented settings

analytics/lib/counts.py             # LoggingCountStats
scripts/setup/generate_secrets.py   # channel_feeds_credentials_key
scripts/restart-server, scripts/stop-server, tools/run-dev
puppet/zulip/
├── templates/supervisor/zulip-once.conf.template.erb   # fetch_channel_feeds
├── manifests/app_frontend_base.pp                       # channel_feeds queue
└── files/nginx/zulip-include-frontend/app               # /feed/ logging without query string

web/
├── src/
│   ├── channel_feeds.ts            # NEW data store
│   ├── channel_feeds_ui.ts         # NEW add/edit/preview modal, channel Feeds panel
│   ├── settings_channel_feeds.ts   # NEW organization section
│   ├── feed_links.ts               # NEW Copy feed link
│   ├── server_events_dispatch.js, state_data.ts, settings_sections.ts,
│   │   stream_popover.ts, topic_popover.ts,
│   │   left_sidebar_navigation_area_popovers.ts, settings_account.ts   # wiring
├── templates/                      # modal, panel, settings section, popover items
├── styles/                         # panel and modal styles
└── tests/                          # channel_feeds, feed_links, dispatch node tests

starlight_help/src/content/docs/    # channel feeds, feed links, company-network pages
api_docs/                           # changelog, endpoint pages
docs/production/settings.md, docs/production/deployment.md   # operator settings, proxy notes
zerver/lib/integrations.py and the RSS integration doc       # point to the built-in feature
```

**Structure Decision**: Extend the existing monorepo layout — Django app
`zerver` (models / lib / actions / views / worker / management / tests),
settings in `zproject`, web app in `web`, operations in `puppet` and
`scripts`, documentation in `starlight_help`, `api_docs` and `docs`. Feed
logic that has no Django view dependency is grouped in the new package
`zerver/lib/channel_feeds/`; everything else follows the one-file-per-area
convention already used for features such as channel folders and saved
snippets.

## Implementation sequence

Ordered so each commit passes tests and is safe to deploy alone. Detailed
tasks are produced by `/speckit-tasks`.

1. **Prep (no behavior change)**: split `parse_narrow_url`; mention-free
   option on internal stream messages; server settings and secret generation.
2. **Feed Bot**: settings, internal-realm creation, data migration.
3. **Models and group setting**: tables, `can_add_channel_feeds_group`,
   audit types, export/import handling.
4. **Fetch, parse, format library** with the address policy and credentials
   (no user-reachable entry point yet).
5. **Actions, REST API, events** for feeds, preview, permissions, rate
   limits, OpenAPI and changelog (Stories 1 and 3 backend).
6. **Scheduler and worker**, failure notices, auto-pause, supervisor/puppet,
   analytics.
7. **Company-network mark** end to end (Story 4 backend).
8. **Feed links backend**: secret, signing, `POST /feed_links`, reset,
   `GET /feed/…`, reuse, nginx logging (Story 2 backend).
9. **Web app**: data + events; add/edit/preview modal; channel Feeds panel;
   organization section; Copy feed link; personal settings reset.
10. **OPML** export/import, backend then UI (Story 5; GA phase).
11. **Documentation**: help center, API docs, production docs, RSS
    integration page.

Beta scope is steps 1 to 9 and 11; step 10 follows for GA, per the spec's
phasing.

## Pre-mortem

| What could go wrong | Prevention in this plan |
|---|---|
| A later change adds a cache or shortcut in the feed-link view that skips the access check | Tests assert, for each view type, that revoking access changes the very next response while a stored response exists; the reuse function takes the already-verified access decision as a required argument. |
| A new serializer or `values()` call exposes credentials | Secrets are not columns of `ChannelFeed`; a sentinel-secret test scans API, event, audit, notice, OPML and export output. |
| New Markdown syntax makes escaped feed text mention someone | Send-side mention switch plus an assertion on the prepared message; not only escaping. |
| DNS rebinding or a redirect reaches an internal address | Policy is applied to the address actually connected to, on every hop; tests cover IPv4-mapped IPv6, decimal/octal host forms and redirect chains. |
| Operator disables Smokescreen and feeds become an open request path | In-process public-only policy whenever no proxy is configured. |
| Feed worker stalls on slow hosts | Wall-clock deadline, size cap, queue isolation from web workers, at most one in-flight fetch per feed. |
| Duplicate posts after a crash or concurrent workers | Row lock per feed, unique (feed, item key), record and send in one transaction. |
| Existing servers lack the Feed Bot or the secret after upgrade | Data migration; `generate_secrets.py` runs on upgrade; missing key degrades to "authenticated feeds unavailable". |
| Feature must be turned off quickly | `CHANNEL_FEEDS_ENABLED = False` stops fetching, management and links without deleting data. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Pause-and-discuss triggers not paused on (security-sensitive code, migrations, multi-subsystem, new API/data model) | The step was run with nobody available; the instruction was to decide, record and continue | Stopping would produce no plan. Every such decision is recorded in research.md, and the **REVIEW** items (R-05, R-10, R-18) plus spec assumptions A-01 to A-13 must be confirmed before `/speckit-implement`. |
| FR-004 not implemented as written: Feed Bot is not subscribed to private channels (R-05) | FR-013 requires a single cross-realm sender, and subscriptions are realm-scoped by an asserted invariant; a cross-realm subscription would also give one server-wide account message rows in every organization's private channels | Per-realm bot satisfies FR-004 but contradicts FR-013; relaxing the realm invariant weakens a safety assertion for no functional gain, since posting works without a subscription. |
| Second outbound path that bypasses Smokescreen (company-network adapter) | Smokescreen denies private ranges by design; FR-029 requires reaching them for marked feeds only | Opening ranges in Smokescreen would apply server-wide to webhooks and link previews and make the per-feed mark meaningless. |
| Mention-free option added to the shared message-send path | FR-015 must hold structurally | Escaping alone depends on every current and future mention syntax being covered. |
