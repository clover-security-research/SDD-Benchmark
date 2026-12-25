# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel Feeds adds two things to Zulip. **Feeds in**: an organization-owned
subscription of a channel topic to an RSS, Atom or JSON Feed address, fetched
on a schedule and posted by a single system **Feed Bot**. **Feeds out**: a
signed link for any view a user can open, returning its 50 newest messages as
Atom or JSON Feed, plus an unsigned link for web-public channels and topics.

Technical approach, from [research.md](./research.md):

- **Feeds in** are new models (`ChannelFeed`, `ChannelFeedItem`), a scheduler
  management command, and a queue worker. Fetches go through the server's
  existing outbound proxy; company-network feeds, which the proxy cannot
  distinguish, use a direct connection that checks the address actually
  connected to. Feed text is escaped and the rendered result is checked so it
  can never mention or notify anyone. Credentials are encrypted with a
  dedicated server secret and are write-only.
- **Feeds out** reuse the message-fetch code behind `GET /messages`, run as
  the link's user on every request, so a link can never return more than the
  app would. The signature is an HMAC with a per-user secret kept in its own
  non-exported table. Stored copies are keyed by the result of the
  access-checked query, so an access change takes effect on the next request.
- Permissions use an organization group setting ("Who can add feeds") and
  the existing channel content-access and posting checks, enforced in one
  place because the Feed Bot itself bypasses channel posting rules.

The specification's decisions D-1 to D-11 were marked as needing
confirmation. Nobody was available, so they are implemented as written;
further planning choices are listed as P-1 to P-9 at the end of
[research.md](./research.md).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server; `pyproject.toml`), TypeScript and Handlebars (web app)

**Primary Dependencies**: Django 5.2; `requests` through `zerver/lib/outgoing_http.py`; `defusedxml`, `markdownify`, `cryptography`, `orjson` (all already dependencies); RabbitMQ queue workers; memcached; Redis rate limiter. No new Python or JavaScript dependency.

**Storage**: PostgreSQL (three new tables, two new `Realm` columns, migrations after `0818`); memcached for rendered feed copies; `zulip-secrets.conf` for the credentials key

**Testing**: `./tools/test-backend` (Django tests, `responses` mocks for outbound HTTP), `./tools/test-js-with-node`, `./tools/test-migrations`, `./tools/test-api` and OpenAPI validation, `./tools/lint` (includes mypy and TypeScript), Puppeteer screenshots through the `visual-test` skill

**Target Platform**: Zulip server on Linux (self-hosted and Zulip Cloud); web and desktop apps. Mobile is out of scope for **Copy feed link** (spec assumption Q4).

**Project Type**: Web application — Django backend in `zerver/`, TypeScript frontend in `web/`, deployment configuration in `puppet/`

**Performance Goals**: New items posted within one polling interval plus 2 minutes for 99% of items (SC-002). 500 readers polling one feed link every minute and 500 feeds in one organization add no noticeable delay to messaging (SC-011). More than 90% of feed-link requests answered without re-rendering (SC-012).

**Constraints**: 10-second and 2 MB limits on every fetch; at most 5 redirects; at most 10 item messages per feed per fetch; feed-link access checked on every request before any stored copy; zero cross-user stored copies; credentials and link signatures never in responses, events, logs, audit records or exports

**Scale/Scope**: 500 feeds per organization by default; 50 messages per feed link; 70 functional requirements across 8 user stories; beta (Stories 1–6, optionally 8) 2027-03-29, GA (Story 7) 2027-06-07

No item remains marked NEEDS CLARIFICATION. Points that could not be
confirmed in the code are marked **Unverified** in research.md and are
checks to make during implementation, not open design questions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines
no principles, so it sets no gates. The repository's binding rules are in
`AGENTS.md` and `.claude/rules/`, and the gates below are taken from there.

| Gate (source: `AGENTS.md`) | Before research | After design |
|----------------------------|-----------------|--------------|
| Understand existing code and docs before designing | Pass: research.md cites the files read | Pass |
| Follow existing patterns; no duplicated access-control code | Pass | Pass: feed links call the same fetch code as `GET /messages` after a no-change extraction; one access module for feeds |
| Minimal, coherent commits; moves separate from changes; each commit passes tests | Pass (planned) | Pass: commit sequence below |
| Server changes come with tests; ~98% coverage kept | Pass (planned) | Pass: test modules listed; "must not happen" lists in contracts |
| API changes documented with the changelog system | Pass (planned) | Pass: contracts/rest-api.md |
| User-facing changes update the help center | Pass (planned) | Pass: FR-067 pages listed |
| No silent design or UX decisions | Pass with note | Pass with note: decisions recorded as D-1…D-11 (spec) and P-1…P-9 (research); one UX placement left open (research R-19) |
| Independently useful fixes go in their own pull request | n/a | Pass: the message-fetch extraction is a prep commit that only makes sense with this feature |

**"When to Pause and Discuss" conditions that this feature meets.**
`AGENTS.md` recommends pausing when work is security-sensitive, needs
migrations, alters several subsystems, or has an API or data model that is
not fully specified. All four apply here. Nobody was available during
planning, so the plan proceeds, and these are the points a maintainer should
review before implementation starts:

1. Outbound fetch destination rules and the direct transport (research R-2).
2. Feed-link authentication, the uniform 404, and stored copies (R-11–R-13).
3. Credential encryption and the new server secret (R-8).
4. The new tables and the group-setting migration (data-model.md).
5. Endpoint names and shapes (contracts/rest-api.md).
6. The spec's D-1…D-11 and this plan's P-1…P-9.

No gate is violated, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md      # REST endpoints, feed object, permissions
│   ├── feed-links.md    # The unauthenticated /feed/ endpoint
│   ├── events.md        # Real-time events
│   └── opml.md          # OPML export/import format (GA)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; the rest are existing files that change.

```text
zerver/
├── models/
│   ├── channel_feeds.py                    + ChannelFeed, ChannelFeedItem, UserFeedLinkSecret
│   ├── realms.py                             can_add_channel_feeds_group, enable_signed_feed_links
│   └── realm_audit_logs.py                   new AuditLogEventType values
├── migrations/                             + after 0818: tables, realm fields, Feed Bot
├── lib/
│   ├── channel_feeds/                      +
│   │   ├── access.py                       + every permission check for feeds
│   │   ├── destination.py                  + address policy (always-refused, public, company network)
│   │   ├── fetch.py                        + fetch_feed_url: transports, redirects, limits
│   │   ├── parse.py                        + RSS / Atom / JSON Feed / OPML parsing
│   │   ├── render.py                       + item → message content and topic; escaping
│   │   ├── credentials.py                  + encrypt / decrypt, header validation
│   │   └── opml.py                         + export / import (GA)
│   ├── feed_links.py                       + canonical view, signature, Atom / JSON Feed output
│   ├── narrow.py, url_decoding.py            reused; small helpers if needed
│   ├── rate_limiter.py                       per-link rate-limited object
│   ├── event_types.py, event_schema.py       channel_feed event
│   ├── events.py                             realm_* and server_* fields
│   ├── export.py, import_realm.py            table registration; credentials excluded
│   └── streams.py                            content-access recipient helper if none exists
├── actions/
│   ├── channel_feeds.py                    + do_create/update/delete_channel_feed, do_reset_feed_links
│   └── streams.py                            pause feeds when a channel is archived
├── views/
│   ├── channel_feeds.py                    + REST endpoints
│   ├── feed_links.py                       + POST /feed_links, reset, GET /feed/…
│   └── message_fetch.py                      shared fetch helper extracted (prep commit)
├── worker/
│   └── channel_feed_fetches.py             + queue worker
├── management/commands/
│   └── enqueue_channel_feed_fetches.py     + scheduler
├── openapi/zulip.yaml                        endpoints, events, realm settings
└── tests/
    ├── test_channel_feeds.py               + API and permissions
    ├── test_channel_feed_fetch.py          + fetch, destination, parse, render, health, worker
    ├── test_feed_links.py                  + signature, access, stored copies, formats
    └── test_events.py, test_openapi.py, test_message_fetch.py, test_import_export.py

analytics/lib/counts.py                       LoggingCountStats (FR-069)
zproject/
├── default_settings.py                       CHANNEL_FEEDS_* settings, FEED_BOT, rate-limit rules
├── computed_settings.py                      INTERNAL_BOTS, CROSS_REALM_BOT_EMAILS, secret, shards
├── prod_settings_template.py                 documented operator settings
└── urls.py                                   routes
scripts/setup/generate_secrets.py             channel_feed_credentials_key
puppet/zulip/
├── templates/supervisor/zulip-once.conf.template.erb   scheduler program
└── files/nginx/zulip-include-frontend/app              /feed/ location without query-string logging
api_docs/unmerged.d/ZF-XXXXXX.md            + API changelog entry

web/
├── src/
│   ├── channel_feeds.ts                    + data, API calls, event handling
│   ├── channel_feeds_ui.ts                 + channel feeds panel and add/edit form
│   ├── settings_channel_feeds.ts           + Organization settings → Channel feeds
│   ├── feed_links.ts                       + Copy feed link, warning, public link
│   ├── stream_popover.ts, topic_popover.ts, left_sidebar_navigation_area_popovers.ts,
│   │   message_view_header.ts                menu entries
│   ├── stream_edit.ts, stream_edit_toggler.ts  feeds tab in channel settings
│   ├── settings_account.ts                   Reset my feed links
│   ├── settings_org.ts, settings_sections.ts, admin.ts   organization settings
│   ├── state_data.ts                         new realm_* / server_* fields
│   └── server_events_dispatch.js             channel_feed event
├── templates/                              + feeds panel, form, preview, settings section
├── styles/                                   panel and form styles
└── tests/                                  + channel_feeds.test.cjs, feed_links.test.cjs; dispatch tests

starlight_help/src/content/docs/            + channel-feeds, company-network-feeds, feed-links,
                                              export-and-import-feeds (FR-067)
zerver/lib/integrations.py                    RSS integration page: link to the guided replacement (FR-066; see research R-20)
docs/production/                              operator settings; outbound proxy note for feeds
```

**Structure Decision**: The feature is built inside the existing Zulip
layout: models, actions, views, workers and library code under `zerver/`,
the web app under `web/`, settings under `zproject/`, deployment under
`puppet/`. Feed-specific library code is grouped in a new package
`zerver/lib/channel_feeds/`, because it has several distinct parts (access,
destination policy, fetching, parsing, rendering, credentials) that each
need focused tests. Nothing is added outside the existing top-level
directories.

## Design overview

Details and reasons are in research.md; requirement numbers show coverage.

| Area | Design | Requirements |
|------|--------|--------------|
| Sender | System bot `FEED_BOT`, cross-realm, like Notification Bot | FR-005, FR-021 |
| Permissions | `zerver/lib/channel_feeds/access.py`; `can_add_channel_feeds_group`; channel content access and posting checks | FR-001, FR-004, FR-023 – FR-025, FR-033, FR-061, FR-064 |
| Fetching | `fetch_feed_url` for scheduled fetch and preview; proxy or checked direct connection; manual redirects; deadline and size cap | FR-006, FR-011 – FR-013, FR-017, FR-022, FR-031, FR-035 – FR-037 |
| Parsing | `defusedxml` and `orjson`; depth and element limits | FR-002, FR-017, FR-060 |
| Posting | Escaped content; rendered result checked for mentions and widgets; record-then-send | FR-008, FR-014 – FR-016, SC-003 |
| Health | Counters and notice ID on the feed row | FR-018 – FR-020 |
| Credentials | Fernet with `channel_feed_credentials_key`; one opaque column | FR-009, FR-029, FR-030, FR-032, FR-063 |
| Company network | Operator setting, self-hosted plan only, mark bound to host | FR-034 – FR-039 |
| Scheduling | Supervisor-run scheduler command and `channel_feed_fetches` queue | FR-011, FR-062 |
| Feed links | `/feed/<view>.atom|.json`; HMAC with per-user secret; shared fetch code; uniform 404; empty feed when access is lost | FR-040 – FR-050, FR-054, FR-055 |
| Stored copies | Keyed by user and by fingerprint of the access-checked result; ETag / 304 | FR-049, FR-051, FR-052 |
| Rate limits | Per user for preview; per address and per link for feed links | FR-010, FR-053 |
| API and events | REST endpoints; `channel_feed` event in two variants | FR-026, FR-028, FR-065 |
| OPML (GA) | Safe parser; same validation as manual add; one transaction | FR-056 – FR-060 |
| Audit, metrics, logs | New audit event types; `LoggingCountStat`s; nginx location without query string | FR-068 – FR-070 |
| Docs and migration aid | Help center pages; RSS integration page link | FR-066, FR-067 |

## Delivery sequence

Each line is one or more commits that pass lint and tests on their own.
Backend and API come before the UI that uses them. `/speckit-tasks` turns
this into tasks.

**Foundation**

1. Prep: extract the shared part of `get_messages_backend` into a function;
   no behaviour change; existing tests unchanged.
2. Server settings, the credentials secret, and the Feed Bot.
3. `can_add_channel_feeds_group` and `enable_signed_feed_links` on `Realm`,
   with API, events, and settings UI.
4. Models and migrations for feeds, items and link secrets; export
   registration.

**Feeds in (beta)**

5. Destination policy and `fetch_feed_url`, with tests for every refused
   address class, redirects, deadline and size cap.
6. Parser and item rendering, with hostile-input and mention tests.
7. Access module, actions, REST endpoints for create, list, update, delete
   and preview; `channel_feed` events; audit records; OpenAPI and changelog.
8. Scheduler, queue worker, health notices, pause on archive; analytics;
   supervisor configuration.
9. Company-network feeds end to end.
10. Web app: add/edit form with preview, channel feeds panel, organization
    settings section; help center pages.

**Feeds out (beta)**

11. Canonical view, signature, secret, `POST /feed_links` and reset; audit.
12. `GET /feed/…`: signed and public; Atom and JSON Feed; uniform 404; empty
    feed; rate limits; nginx logging rule.
13. Stored copies, ETag and 304; metrics.
14. Web app: **Copy feed link** in each view menu, the warning, the public
    link, **Reset my feed links**; help center pages.

**Later**

15. RSS bot replacement link and flow (Story 8).
16. OPML export and import (Story 7, GA).

## Risks

| Risk | Mitigation |
|------|------------|
| A feed link returns something the app would not | Same fetch function as the app; contract lists each access change as a required test; no stored copy without a fresh access-checked query |
| A fetch reaches an internal address | Proxy for public feeds; address-checked direct connection otherwise; always-refused list; per-hop checks; residual operator-configuration case documented (R-2) |
| Feed Bot used to post where a user may not | All feed writes go through one access function; tests per channel type and role |
| Feed text notifies users | Escaping plus a check of the rendered result before sending |
| Credentials or signatures leak | Single opaque column; serialisers have no credential fields; nginx rule; tests that search responses, events, audit rows, exports and logs |
| Slow feeds delay others | Overall deadline per fetch; shardable queue; spread schedule |
| Preview ties up a web worker | Per-user rate limit; fallback design recorded (R-5) |
| One ID query per feed-link request is too costly | Rate limits; measured in beta; option recorded (R-13) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
