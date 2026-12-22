# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel Feeds adds two independent capabilities to the Zulip server and
web app:

- **Feeds in**: organizations attach RSS/Atom/JSON Feed addresses to a
  channel topic. A per-realm **Feed Bot** (a new `REALM_INTERNAL_BOTS`
  entry) posts new items. A supervisor-run scheduler enqueues due
  feeds onto a new `incoming_feeds` queue; the worker fetches through
  Zulip's existing Smokescreen-backed `OutgoingSession` (or, for
  operator-enabled company-network feeds, a direct adapter with
  pinned-IP blocking of loopback, link-local and Zulip-internal
  addresses). It parses with `defusedxml`, dedupes on a unique
  `(feed, item_key_hash)` row, and posts with a new `silence_mentions`
  rendering option. Credentials are AES-GCM encrypted, bound to the
  feed's origin, and never leave the server. Query-string values are
  redacted everywhere.
- **Feeds out**: any narrow gets a server-signed link
  `/feed/<narrow path>.atom|.json?u=<id>&sig=<hmac>`, signed with a
  new per-user `feed_link_secret`. Each request re-verifies the
  signature and the user and realm state. It parses the narrow with
  the existing `parse_narrow_url`, then selects messages with the same
  `fetch_messages`/`messages_for_ids` path as `GET /messages`, so
  every access rule applies on every request. Responses are cached
  in memcached for 5 minutes, after access checks only. Only channel
  and topic feeds share cache entries, and never across users with
  different muting/history, or across realms.

OPML export/import (GA) reuses the create path. All design decisions
and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python ≥3.10 (server; `pyproject.toml`
`requires-python`), TypeScript + Handlebars (web app), Jinja2 (feed
templates)

**Primary Dependencies**: Django + Zulip's own frameworks
(`typed_endpoint`, `GroupPermissionSetting`, `send_event_on_commit`,
`QueueProcessingWorker`, `RateLimitedObject`, `RealmAuditLog`),
`requests` via `zerver/lib/outgoing_http.OutgoingSession`
(Smokescreen), `defusedxml`, `orjson`, `markdownify` (via
`convert_html_to_markdown`), `cryptography` (AESGCM),
`python-dateutil` (already in `uv.lock`; declared as a direct
dependency). No new third-party packages
([R5](./research.md#r5-parsing-rss--atom--json-feed-safely)).

**Storage**: PostgreSQL: new `zerver_incomingfeed` and
`zerver_incomingfeeditem` tables, new `UserProfile.feed_link_secret`
and `Realm.can_add_incoming_feeds_group` columns, and a data migration
that creates Feed Bot. memcached for feed-link responses. RabbitMQ for
the `incoming_feeds` queue.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, `responses`
for HTTP mocking, `test_events.py` schema checks, `test_openapi.py`,
`test_import_export.py`, `test-migrations`), `./tools/test-js-with-node`,
`./tools/lint` (incl. mypy, OpenAPI checks), `/visual-test` Puppeteer
screenshots.

**Target Platform**: Linux server (self-hosted Zulip and Zulip Cloud),
web/desktop app. Mobile is out of scope (spec Assumptions).

**Project Type**: Web service + web app inside the existing Zulip
monorepo (`zerver/`, `zproject/`, `web/`, `templates/`, `puppet/`,
`starlight_help/`, `api_docs/`).

**Performance Goals**: SC-002: items posted within interval + 1 minute
for 99% of cycles. SC-005: 500 feeds per org and 500 readers polling one
channel feed every minute, with no measurable change in message-send
or page-load latency, and ≥90% cache hits for shared channel feeds.

**Constraints**: Fetch ≤10 s wall clock, ≤2 MB decoded, ≤5 redirects
(FR-010). Mention-free feed-derived content (FR-013). Write-only
secrets (FR-024). Feed-link content must equal current access
(FR-036). 404s must be indistinguishable (FR-038). No cache sharing
across users or realms (FR-041). Edits and deletes must show within
5 minutes (FR-042).

**Scale/Scope**: Zulip Cloud scale (thousands of realms). Hundreds of
feeds per realm. Item table grows by roughly items × feeds (pruning
policy in [data-model.md §2](./data-model.md#2-incomingfeeditem-new-table-zerver_incomingfeeditem)).
About 7 user stories, 50 FRs, 4 new API endpoints groups, and 1 new
public URL family.

All former NEEDS CLARIFICATION items (bot identity, scheduling,
parsing library, SSRF approach, encryption, signing, caching, naming)
are resolved in research.md R1–R20.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates
come from the project's binding rules in `AGENTS.md` and
`.claude/rules/*` ([research.md R20](./research.md#r20-constitution-source)).

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| G1 | **Understand before coding**: existing code, docs, patterns read; reuse rather than duplicate (AGENTS.md "Understand before coding", "Be consistent") | PASS: research cites the existing helpers reused (`OutgoingSession`, `parse_narrow_url`, `fetch_messages`, `REALM_INTERNAL_BOTS`, `GroupPermissionSetting`, `convert_html_to_markdown`, `wrap_in_code_block`, rate limiter, audit log) | PASS: no parallel implementations; permission checks centralised in `zerver/lib/incoming_feeds/permissions.py`; message access is *only* via `fetch_messages` |
| G2 | **Access control not duplicated / security-sensitive changes flagged** ("Avoid duplicating code, especially where access control…", "When to Pause") | FLAG: security-sensitive (SSRF, secrets, unauthenticated endpoint) | PASS with flag: every access decision reuses `access_stream_*` / `fetch_messages`; security review requested in PR (see Complexity Tracking) |
| G3 | **Migrations need discussion** (AGENTS.md "When to Pause") | FLAG: 4 schema changes + Feed Bot data migration | PASS with flag: migrations listed in data-model.md, follow add-nullable → backfill → non-null pattern; to be discussed before merge |
| G4 | **API changes documented** with changelog + feature level (`.claude/rules/api-changelog.md`) | PASS: planned | PASS: contracts/ define every endpoint/event/register key; `zulip.yaml` + `api_docs/changelog` via `ZF-` placeholder; feature level bumped by `tools/merge-api-changelogs` |
| G5 | **Tests with every change; ~98% coverage** (AGENTS.md "Testing Requirements") | PASS: planned | PASS: quickstart lists test modules; HTTP via `responses` mocks; events/OpenAPI/import-export tests extended |
| G6 | **Minimal coherent commits**; moves separate from changes; prep refactors separate (Commit Discipline) | PASS | PASS: phased commit plan below; prep commits (e.g., `silence_mentions` option, Feed Bot) independently useful/reviewable; feeds-out independent of feeds-in |
| G7 | **Help center + user docs for user-facing change** (FR-049, `docs/documentation/helpcenter.md`) | PASS: planned | PASS: articles listed in Project Structure; RSS integration page updated |
| G8 | **No silent UX/design decisions** (What Not To Do) | FLAG: naming clash with "Channel feed" view; menu placement | PASS with flag: decisions recorded in research R1/R19 and to be surfaced in the PR description for product review |
| G9 | **Visual verification of UI** (`.claude/rules/ui-testing.md`, `/visual-test`) | PASS: planned | PASS: quickstart "Visual verification" |
| G10 | **Performance implications clear** (When to Pause) | FLAG | PASS: queue-based fetching, partial index for due feeds, cache with TTL, status-change-only events; no work added to the message-send hot path |

No unjustified violations. The flagged gates (G2, G3, G8, G10) are
"pause and discuss" items, not violations. They are recorded so the
implementer raises them with maintainers before opening the PR.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: models, migrations, settings
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── incoming-feeds-api.md     # REST endpoints, register keys
│   ├── events.md                 # incoming_feed events
│   ├── feed-links.md             # /feed/… URL, signing, Atom/JSON bodies
│   ├── feed-bot-messages.md      # Item / summary / notice formats
│   ├── opml.md                   # OPML export/import (GA)
│   └── server-configuration.md   # Operator settings, secrets, supervisor
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── incoming_feeds.py            # NEW IncomingFeed, IncomingFeedItem (+ enums)
│   ├── __init__.py                  # re-export
│   ├── realms.py                    # can_add_incoming_feeds_group; incoming_feeds_available()
│   ├── users.py                     # feed_link_secret
│   └── realm_audit_logs.py          # 5 new AuditLogEventType values
├── migrations/                      # NNNN_incomingfeed…, feed_link_secret, realm group setting, Feed Bot
├── lib/
│   ├── incoming_feeds/              # NEW package
│   │   ├── fetch.py                 # IncomingFeedSession, redirects, size cap, company-network adapter
│   │   ├── parse.py                 # RSS/Atom/JSON Feed → ParsedFeed
│   │   ├── format.py                # Appendix B messages, topic template, notices
│   │   ├── credentials.py           # AESGCM encrypt/decrypt bound to origin
│   │   ├── urls.py                  # validate_feed_url, redact_feed_url, origin()
│   │   ├── permissions.py           # add / maintain / see / edit-field checks
│   │   └── serialize.py             # API/event dicts (single redaction point)
│   ├── feed_links.py                # NEW signing, narrow → messages, Atom/JSON rendering, cache keys
│   ├── markdown/__init__.py         # silence_mentions option
│   ├── message.py / actions/message_send.py  # thread silence_mentions, no_previews
│   ├── event_types.py, events.py    # incoming_feed events, register keys
│   ├── export.py, import_realm.py   # new tables; exclude secrets
│   └── onboarding.py                # (unchanged API) Feed Bot via REALM_INTERNAL_BOTS
├── actions/
│   ├── incoming_feeds.py            # NEW do_create/update/delete/pause, process_fetch_result, notices
│   ├── feed_links.py                # NEW do_reset_feed_link_secret
│   ├── users.py                     # rotate secret on deactivate
│   ├── realm_settings.py            # pause on plan downgrade; rotate on realm reactivation
│   └── streams.py                   # pause feeds on archive
├── views/
│   ├── incoming_feeds.py            # NEW REST endpoints incl. preview, OPML
│   └── feed_links.py                # NEW /feed/… serving + link generation + reset
├── worker/incoming_feeds.py         # NEW queue worker
├── management/commands/schedule_incoming_feed_fetches.py   # NEW supervisor loop
├── openapi/zulip.yaml               # endpoints, events, register keys
└── tests/
    ├── test_incoming_feeds.py       # CRUD, permissions, events, audit
    ├── test_incoming_feeds_fetch.py # fetch rules, SSRF, redirects, credentials, notices, worker, scheduler
    ├── test_incoming_feeds_parse.py # formats, item keys, hostile XML
    ├── test_incoming_feeds_opml.py  # GA
    ├── test_feed_links.py           # signing, access, cache isolation, 404 parity, formats
    └── fixtures/incoming_feeds/     # feed fixture files
templates/zerver/feed_links/feed.atom.xml   # NEW Jinja2 Atom template
zproject/
├── default_settings.py              # INCOMING_FEEDS_*, FEED_BOT, rate-limit domains
├── computed_settings.py             # REALM_INTERNAL_BOTS += Feed Bot; Cloud forces company-network off; credentials key
├── prod_settings_template.py        # documented settings
└── urls.py                          # /incoming_feeds…, /feed_links, /feed/<path>
scripts/setup/generate_secrets.py    # incoming_feeds_credentials_key
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb  # scheduler program
puppet/zulip/…/logrotate             # new log
scripts/stop-server, scripts/restart-server, tools/run-dev      # new processes
web/
├── src/
│   ├── incoming_feeds.ts            # NEW state + event handling
│   ├── incoming_feeds_ui.ts         # NEW add/edit modal with Preview
│   ├── settings_incoming_feeds.ts   # NEW Organization settings → Channel feeds
│   ├── stream_settings_*            # Feeds tab in channel settings
│   ├── feed_links.ts                # NEW Copy feed link flow
│   ├── settings_account.ts (or new settings_feeds section)  # Reset my feed links
│   ├── stream_popover.ts, topic_popover.ts, left_sidebar_navigation_area_popovers.ts, message_view_header.ts
│   ├── server_events_dispatch.js, state_data.ts, server_event_types.ts, settings_config.ts
├── templates/                       # modal, panels, popover items
├── styles/                          # minimal additions (settings.css / subscriptions.css)
└── tests/incoming_feeds.test.cjs, feed_links.test.cjs, dispatch.test.cjs (extended)
starlight_help/src/content/docs/
├── add-a-feed-to-a-channel.mdx      # NEW (adding, preview, maintaining, troubleshooting, company network)
├── feed-links.mdx                   # NEW (copy/reset feed links, web-public links)
└── (sidebar + cross-links from channel-feed.mdx disambiguation, bots-overview.mdx)
templates/zerver/integrations/ / zerver/lib/integrations.py  # RSS integration doc points to Channel Feeds
api_docs/                            # changelog entry; any new narrative page if needed
docs/production/                     # operator settings, secrets, Smokescreen note
```

**Structure Decision**: The feature lives in the existing Zulip
monorepo layout: models in `zerver/models/`, business logic in
`zerver/actions/` and `zerver/lib/`, HTTP in `zerver/views/`, and
background work in `zerver/worker/` plus a supervisor management
command. Web UI is in `web/src` and `web/templates`. Feeds-in code is
grouped in a `zerver/lib/incoming_feeds/` package because it has
several distinct concerns (fetch, parse, format, crypto, permissions).
Feeds-out is small enough for one `zerver/lib/feed_links.py`.

## Implementation phasing (commit-level outline for `/speckit-tasks`)

Each item is one or more minimal coherent commits that passes lint and
tests on its own.

0. **Prep (independently useful, could be separate PRs)**:
   - `markdown: Add silence_mentions rendering option.` (+ tests)
   - `settings: Add Feed Bot as a realm internal bot.` (+ migration)
1. **Feeds out (US2 → US6)**, with no dependency on feeds in:
   - `feed_link_secret` field + migration; rotation on deactivate/realm reactivate.
   - Signing + `/feed/` view + Atom/JSON rendering + rate limit + cache; API docs.
   - Reset endpoint + audit log + Personal settings UI.
   - Web: **Copy feed link** in menus; anonymous links.
   - Help center `feed-links.mdx`.
2. **Feeds in core (US1)**: models + realm group setting migration →
   parse → fetch (ordinary) → credentials → actions + REST + events +
   audit → scheduler + worker + puppet/run-dev → web add-feed modal and
   preview → help center.
3. **Maintenance (US3)**: PATCH/DELETE rules, Feeds tab, Org panel.
4. **Health notices (US4)**.
5. **Company-network (US5)**: settings, adapter, admin UI, audit.
6. **Gating**: plan downgrade pause, server switch, channel archive pause.
7. **OPML (US7, GA)**.

## Risks and pre-mortem

| Risk | Mitigation |
|---|---|
| SSRF via preview, redirect or DNS rebinding | All fetches through one `fetch.py` entry point. Ordinary feeds use Smokescreen. Company-network feeds use a resolve-validate-pin adapter applied on every hop. Tests mock DNS to return internal IPs. |
| Secret leakage via serializer/log/export | A single `serialize.py` builds every output dict. A test asserts that the secret string appears in no API response, event, audit log row, log capture, or export for a seeded feed. |
| Cross-user leakage from feed-link cache | Cache keys always include the realm, and the user for personal views. Shared keys are used only after access checks and only when muting and history allow. Tests cover two users with the same `is/mentioned` path. |
| Duplicate posts under races | The unique constraint plus insert-before-send in a transaction, and a per-feed row lock. Tests run the worker twice concurrently on the same payload. |
| Load from 1-minute pollers | `ETag`/304 responses, a 5-minute cache, and an IP rate limit. A `fetch_messages` call happens at most once per 5 minutes per key. |
| Feed Bot deactivated or edited by admins | Its fetch status becomes `cannot_post` and shows in the panel. Hiding Feed Bot from the bot-admin UI is listed as an open product question. |
| "Channel feed" term confusion | Code uses `incoming_feed`. The UI label is flagged for the product owner (R1). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The items below are deliberate complexity
that reviewers should weigh:

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|------------|------------|-------------------------------------|
| Direct-connection adapter with IP pinning for company-network feeds | FR-029/FR-030: these feeds must bypass Smokescreen yet still never reach loopback, metadata or Zulip-internal services, including via DNS rebinding | Smokescreen roles aren't consumed (see `OutgoingSession` docstring). Validate-then-let-urllib3-resolve is vulnerable to rebinding. |
| New per-realm internal bot instead of a cross-realm one | FR-007 and the edge cases require subscribing Feed Bot to private channels and normal send-permission checks | Cross-realm bots bypass channel permission checks and can't be subscribed (`access_stream_for_send_message`) |
| Separate scheduler process + queue worker | SC-002/SC-005 at Cloud scale; a slow feed must not delay others | A single loop doing HTTP inline lets one 10 s fetch delay every feed. Cron gives no parallelism and allows overlapping runs. |
| In-house feed parser | Bounded, entity-safe parsing using existing deps | `feedparser` adds a dependency with loose SGML fallback and its own sanitizer |
| `silence_mentions` renderer option | FR-013 must hold for untrusted text; Zulip Markdown has no escape syntax | Regex escaping of `@` syntax is error-prone and corrupts text |
