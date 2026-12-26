# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel Feeds has two halves. **Feeds in**: the server polls RSS, Atom
and JSON Feed addresses and a system Feed Bot posts each new item to a
channel topic, with organization-owned feeds that any eligible channel
member can maintain, write-only credentials, an operator-gated
"company network" mode, health notices, OPML export/import and a
replacement path for the RSS script bot. **Feeds out**: every view a
user can open has a server-signed feed link (Atom or JSON Feed) usable
without a session, plus unsigned links for web-public channels.

Technical approach (details in [research.md](./research.md)):

- Built inside the existing Django server and TypeScript web app; no new
  service and no new third-party dependency.
- Four new tables (`ChannelFeed`, `ChannelFeedCredential`,
  `ChannelFeedItem`, `UserFeedLinkSecret`), one new realm group setting,
  one new system bot.
- One fetch function used by scheduled fetches, preview, save and
  import, built on `OutgoingSession` (Smokescreen) with per-hop
  validation, origin-bound credentials, a 10-second deadline and a 2 MB
  cap; a separate pinned-address path for company-network feeds limited
  to operator-defined ranges.
- A supervisor-run scheduler that enqueues due feeds to a dedicated
  queue worker, so fetching never shares a process with message
  delivery.
- One access-control module that every view and action calls.
- Feed links served by reusing `fetch_messages` / `messages_for_ids`,
  so a link can never show more than the app would; access is decided
  on every request before any cached content or validator is used.

## Technical Context

**Language/Version**: Python ≥ 3.10 (server; `pyproject.toml`), TypeScript (web app, `web/src/`), Handlebars templates, CSS; Puppet for production process configuration

**Primary Dependencies**: Django 5.2; existing `requests` via `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen proxy); `defusedxml` (feed and OPML parsing); `cryptography` AES-GCM (credential encryption); `markdownify` via `zerver.lib.markdown.from_html`; `django.utils.feedgenerator` (Atom output); RabbitMQ queue workers (`zerver/worker/`); memcached (`zerver/lib/cache.py`); Redis rate limiter (`zerver/lib/rate_limiter.py`). No new dependencies.

**Storage**: PostgreSQL through the Django ORM (new tables and one new `Realm` column; one schema migration with a backfill); memcached for prepared feed-link responses; `zulip-secrets.conf` for the credentials key

**Testing**: `./tools/test-backend` (Django test suite, complete coverage expected for new server code, `responses` for outbound HTTP), `./tools/test-js-with-node`, `./tools/test-api` / OpenAPI validation, `./tools/lint` (includes mypy and TypeScript checks), Puppeteer visual checks via the visual-test skill

**Target Platform**: Linux server (self-hosted Zulip and Zulip Cloud); Zulip web app in current browsers. Mobile apps are out of scope (spec assumptions).

**Project Type**: Web application — existing monorepo with a Django backend (`zerver/`, `zproject/`, `analytics/`) and a TypeScript frontend (`web/`)

**Performance Goals**: New items posted within one polling interval plus 2 minutes in 99% of cases (SC-002); 500 feeds per organization and 500 readers polling one public channel link each minute with no measurable effect on message send and delivery, and more than 90% of those link requests served from prepared content (SC-009)

**Constraints**: Fetch limits of 10 seconds, 2 MB after decompression and 5 redirects; at most 10 item messages per feed per fetch; prepared feed-link content at most 5 minutes old while access decisions are never delayed; credentials never leave the server or the origin they were entered for; ordinary feeds reach only public addresses; identical 404 for every feed-link failure

**Scale/Scope**: Default 500 feeds per organization (operator-adjustable); intervals of 5–60 minutes; feed links for every narrow the server can parse from a web app address; about 12 REST endpoints, 1 public route, 1 event type, 4 tables, 1 scheduler command, 1 queue worker, 5 web UI surfaces (add/edit form, channel feeds panel, copy-feed-link menu entries, organization settings section, personal settings section), help center, API and production documentation

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit
template, so it defines no principles and no gates. The repository's
binding contribution rules are in `AGENTS.md` (loaded as project
instructions) and `.claude/rules/`; the gates below are taken from
there and were applied to this plan. The constitution file was not
modified (that is a separate Spec Kit step).

| Gate (source: `AGENTS.md`) | Status before research | Status after design |
|---|---|---|
| Understand existing code and documentation before designing | Pass — outbound HTTP, narrow and channel access, system bots, group settings, audit log, events, export, rate limiter, queue workers and web settings code were read; findings cited by symbol in research.md | Pass |
| Be consistent with existing patterns; no duplicated access-control logic | Pass | Pass — single access module (R11), single fetch function (R4), single credential-origin setter (R6); feed links reuse `fetch_messages` (R15) |
| Minimal, coherent commits; moves and prep refactors separate | Pass (planned) | Pass — commit sequence in "Delivery order" below |
| Server changes ship with tests at the project's coverage standard | Pass (planned) | Pass — test modules named in R21 and Project Structure |
| API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | Pass (planned) | Pass — contracts map to OpenAPI plus `api_docs/unmerged.d/` entry; `API_FEATURE_LEVEL` is not edited by hand |
| User-facing changes update help center documentation | Pass (planned) | Pass — articles listed in Project Structure |
| UI changes verified manually and visually (`.claude/rules/ui-testing.md`) | Pass (planned) | Pass — quickstart "Visual checks" |
| No silent design or UX decisions | Pass with recorded decisions | Pass with recorded decisions — see "Decisions needing confirmation" |
| "When to pause and discuss": security-sensitive code, schema migrations, unspecified API or data model design, changes across several subsystems | **Applies.** Nobody was available, as stated in the request, so decisions were made and recorded instead of pausing | **Applies.** The same items are listed under "Decisions needing confirmation" for maintainers to review before or during implementation |

No gate is violated without justification; the last row is recorded in
Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md      # Feed management and feed-link issuing endpoints, register additions
│   ├── feed-links.md    # Public /feed/… interface
│   └── events.md        # channel_feed events and Feed Bot message formats
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `(new)`; all others are existing files to modify.

```text
zerver/
├── models/
│   ├── channel_feeds.py                 (new) ChannelFeed, ChannelFeedCredential, ChannelFeedItem, UserFeedLinkSecret
│   ├── __init__.py                      export new models
│   ├── realms.py                        can_add_channel_feeds_group + REALM_PERMISSION_GROUP_SETTINGS
│   └── realm_audit_logs.py              new event types, modified_channel_feed
├── migrations/
│   └── 0819_channel_feeds.py            (new; number assigned at implementation time)
├── lib/
│   ├── channel_feeds/                   (new package)
│   │   ├── access.py                    every permission decision (R11)
│   │   ├── url_validation.py            address, header-name and network-range rules (R4–R6)
│   │   ├── fetch.py                     fetch_feed_document: sessions, redirects, limits (R4, R5)
│   │   ├── credentials.py               encrypt/decrypt, origin binding (R6)
│   │   ├── parser.py                    RSS / Atom / JSON Feed parsing (R2)
│   │   ├── render.py                    item → message content, topic templates (R3)
│   │   ├── health.py                    failure categories, notices (R10)
│   │   └── opml.py                      export and import parsing (R18)
│   ├── feed_links.py                    (new) canonical views, signing, verification, Atom/JSON output, caching (R14–R16)
│   ├── rate_limiter.py                  new RateLimitedObject subclasses (R17)
│   ├── event_types.py, event_schema.py  channel_feed event
│   ├── events.py                        register fields; realm setting
│   ├── export.py                        NON_EXPORTED_TABLES additions (R20)
│   └── streams.py                       no behaviour change expected; reused helpers only
├── actions/
│   ├── channel_feeds.py                 (new) create/update/delete/pause, process fetch result, events, audit rows
│   ├── feed_links.py                    (new) reset secret
│   └── streams.py                       pause feeds when a channel is archived
├── views/
│   ├── channel_feeds.py                 (new) REST endpoints incl. preview, export, import, rss_bot_suggestion
│   ├── feed_links.py                    (new) issue/reset endpoints and the public /feed/ view
│   └── realm.py                         accept can_add_channel_feeds_group
├── worker/
│   └── channel_feeds.py                 (new) @assign_queue("channel_feed_fetches")
├── management/commands/
│   └── deliver_channel_feed_fetches.py  (new) scheduler loop
├── openapi/zulip.yaml                   endpoints, event, register fields
└── tests/
    ├── test_channel_feeds.py            (new) API, permissions, credentials, audit, OPML
    ├── test_channel_feed_fetch.py       (new) fetcher, parser, renderer, health, scheduler/worker
    ├── test_feed_links.py               (new) signing, access, caching, web-public, rate limits
    ├── fixtures/channel_feeds/          (new) sample and hostile feed and OPML documents
    └── test_events.py, test_import_export.py, test_realm.py, test_audit_log.py …  additions

zproject/
├── default_settings.py                  CHANNEL_FEEDS_* settings, FEED_BOT, MAX_CHANNEL_FEEDS_PER_REALM, rate-limit rules
├── computed_settings.py                 INTERNAL_BOTS entry, credentials key secret
├── prod_settings_template.py            documented operator settings
└── urls.py                              REST routes and feed/<path>.<format>

analytics/lib/counts.py                  new count stats (R20)
scripts/setup/generate_secrets.py        development credentials key
tools/run-dev                            start the scheduler in development
puppet/zulip/
├── manifests/app_frontend_base.pp       new queue worker
└── templates/supervisor/zulip-once.conf.template.erb   scheduler process

web/
├── src/
│   ├── channel_feeds.ts                 (new) data store, permission helpers, event handling
│   ├── channel_feeds_ui.ts              (new) add/edit form, preview, channel feeds panel
│   ├── settings_channel_feeds.ts        (new) Organization settings → Channel feeds, OPML export/import
│   ├── feed_links.ts                    (new) Copy feed link (calls POST /users/me/feed_links)
│   ├── stream_popover.ts, topic_popover.ts, message_view_header.ts,
│   │   left_sidebar_navigation_area_popovers.ts        menu entries
│   ├── settings_sections.ts, settings_panel_menu.ts, admin.ts, settings_account.ts or a new personal "Feeds" section
│   ├── settings_org.ts, settings_components.ts, settings_data.ts, state_data.ts   new group setting and server fields
│   ├── server_events_dispatch.js, server_event_types.ts  channel_feed events
│   └── hashchange.ts / hash_parser.ts   #channel-feeds/replace-rss-bot route
├── templates/                           (new) channel_feeds/*.hbs, settings/channel_feeds_admin.hbs, …; edits to popover and settings templates
├── styles/                              styles for the new panel and form
├── icons/                               building icon if no suitable icon exists
└── tests/                               (new) channel_feeds.test.cjs, feed_links.test.cjs; additions to dispatch and settings tests

starlight_help/src/content/docs/         (new) channel-feeds.mdx, feed-links.mdx; update integrations and permissions articles
api_docs/unmerged.d/ZF-XXXXXX.md         (new, via tools/create-api-changelog)
docs/production/                         operator documentation for the new settings and secret
```

**Structure Decision**: Extend the existing monorepo in place, following
`docs/subsystems/directory-structure.md`: models in `zerver/models/`,
permission and domain logic in `zerver/lib/` (a `channel_feeds/` package
because the fetch, parse, render and credential code are separately
testable units), state changes in `zerver/actions/`, endpoints in
`zerver/views/`, background work in `zerver/worker/` and
`zerver/management/commands/`, and web app code in `web/src/` with
Handlebars templates. No new top-level directory or service.

## Delivery order

Ordered so that each commit is coherent, tested and safe to deploy, and
so beta scope (Stories 1–8) precedes GA scope (Stories 9–10).
`/speckit-tasks` breaks these into tasks.

1. **Foundations**: server settings and Feed Bot; realm group setting
   (model, migration, API, events, web setting); models and migration;
   audit event types; export exclusions.
2. **Fetching core** (no user-visible surface): address validation,
   fetch function, parser, renderer, credentials module — each with
   unit tests including hostile inputs.
3. **Feeds in, P1** (Story 1): access module; create, preview, list,
   detail endpoints; events; scheduler and worker; web add form and
   menu entry.
4. **Feed links, P1** (Stories 2, 7): secret, signing, issue and reset
   endpoints; public route with access-first ordering, caching and rate
   limits; web menu entries and personal settings section.
5. **Maintenance and health, P2** (Stories 3, 4): update, pause,
   delete; channel feeds panel; failure tracking, notice, auto-pause;
   channel archive handling.
6. **Credentials, P2** (Story 5): authentication in forms and API,
   origin binding, missing-key behaviour.
7. **Company network, P3** (Story 6): operator settings, pinned fetch
   path, administrator-only checks, icon.
8. **Administration, P3** (Story 8): organization settings section,
   counts, server-wide disable behaviour, documentation.
9. **GA** (Stories 9, 10): OPML export/import; RSS bot suggestion and
   route.

## Decisions needing confirmation

Made without a reviewer, as the request required; each is recorded in
[research.md](./research.md) and should be confirmed by maintainers
because `AGENTS.md` asks to pause on these categories.

1. **Company-network fetches bypass Smokescreen** and rely on an
   in-process pinned-address check against operator ranges (R5).
   Security-sensitive; the alternative is a deployment change to the
   proxy.
2. **Availability on hosted services** is tied to an existing
   server-level switch (R5); the exact switch must be verified.
3. **Credentials key is not auto-generated in production** (R6), so
   authenticated feeds need an operator step.
4. **Feed tables are excluded from organization export** in this
   release (R20); OPML is the migration path.
5. **Feeds are not part of `/register`** (R13); clients load them on
   demand and receive events.
6. **Feed-link response caching is limited to channel and topic
   views** (R16); personal views run their access query on every
   request.
7. **Imported feeds do not post an initial three items** (R18).
8. **Seen-item records are never pruned** in this release (R9).
9. **RSS integration page lives in `python-zulip-api`**, so FR-051's
   link needs a change in that repository; this plan delivers the link
   target and a help center link (R19).
10. **Wording**: "channel feed" already names a channel's message view
    in the web app; UI strings for this feature avoid that phrase where
    possible (R20). Whether to rename the settings section is a product
    question.
11. **Schema migration** adds four tables and a `Realm` column with a
    backfill; it follows the pattern of earlier group-setting
    migrations and needs the usual migration review.
12. The spec's own nine **Deviations** from the PRD are carried into
    this design unchanged and still await product confirmation.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Proceeding without the pause for discussion that `AGENTS.md` recommends for security-sensitive code, migrations and new API/data model design | The request states that nobody is available and that decisions must be made and recorded | Stopping would leave the planning step incomplete; decisions are instead listed under "Decisions needing confirmation" for review before implementation |
| A second outbound path that does not use the Smokescreen proxy (company-network feeds only) | The proxy's ACL is global; allowing private ranges there would expose them to every proxied feature | Adding ranges to the proxy's allow list was rejected because it would widen access for link previews and outgoing webhooks for all users |
| Separate scheduler process plus dedicated queue | Network fetches must not share a process or queue with message delivery (FR-058, SC-009) | Fetching in an existing worker queue or in the scheduler loop lets one slow site delay unrelated work or all feeds |
