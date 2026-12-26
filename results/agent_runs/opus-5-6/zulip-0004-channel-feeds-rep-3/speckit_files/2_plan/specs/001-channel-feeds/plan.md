# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Channel Feeds has two halves that share little code:

- **Feeds in**: an organization-owned `ChannelFeed` is claimed by a scheduler, fetched by a new queue worker, and posted by a new system bot, Feed Bot. Public fetches use the existing Smokescreen proxy; company-network fetches use a separate session that checks the address it connects to.
- **Feed links**: a signed URL for any message view. Each request runs Zulip's normal message query as the link's owner, then answers from a cache keyed by the result.

Three design choices carry most of the safety:

1. **Permissions are always checked on the person.** Feed Bot can post anywhere, so its own access proves nothing.
2. **Links never cache an access decision.** Only rendered documents are cached, and only after the server has worked out what this reader may see.
3. **A unique database constraint prevents duplicates**, in the same transaction that sends the messages.

## Technical Context

**Language/Version**: Python 3.10+; TypeScript and Handlebars for the web app; Puppet for deployment

**Primary Dependencies**: Django 5.2, `requests`/`urllib3`, `markdownify`, BeautifulSoup, `lxml`, `defusedxml` and `cryptography`, all present. One new dependency: `feedparser`

**Storage**: PostgreSQL (three new tables and one `Realm` column), memcached (documents), Redis (rate limits), RabbitMQ (one new queue)

**Testing**: `tools/test-backend` with `responses`, `time_machine` and fixtures; `tools/test-js-with-node`; `visual-test` skill; `tools/test-migrations`

**Target Platform**: Zulip server on Linux (self-hosted and Zulip Cloud), and the web app. Mobile is out of scope

**Project Type**: Web application, in the existing Django and web app codebase

**Performance Goals**: 95% of new items posted within the interval plus 2 minutes; more than 90% of feed-link requests answered without a rebuild

**Constraints**: 10 seconds and 2 MB decompressed per fetch; at most 5 redirects; links reflect access changes on the next request; no secret in any output or log

**Scale/Scope**: 500 feeds per organization, 500 readers per feed polling every 5 minutes; 10 API operations, 1 feed route, about 6 new interface surfaces

No item remains marked NEEDS CLARIFICATION; see [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template and sets no gates. As the specification says, the rules in `AGENTS.md` apply instead.

| Gate                                                                      | Before research | After design                                                                              |
| ------------------------------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------- |
| Understand existing code and reuse it                                     | Pass            | Pass. Reuses the narrow query, `with` operator, posting checks, HTML conversion and proxy |
| Small, coherent commits; refactoring separate                             | Pass            | Pass. See the phases below                                                                |
| Tests with every change, offline                                          | Pass            | Pass. Test files listed below                                                             |
| API changes documented and additive                                       | Pass            | Pass. `ZF-` changelog entries; no existing behavior changes                               |
| Migrations safe with the previous release running                         | Pass            | Pass, if the non-null step on `Realm` is deferred as documented (research R21)            |
| No silent design decisions                                                | Pass            | Pass. Listed under "Decisions to confirm"                                                 |
| Pause for security-sensitive code, migrations and multi-subsystem changes | Attention       | Attention. Nobody was available, so this plan names the reviews needed before merging     |

No violations need justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1–R27
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── permissions.md
│   ├── rest-api.md            # Endpoints, events and register changes
│   ├── feed-output.md         # Feed links, headers and documents
│   └── posted-messages.md     # What Feed Bot posts
├── checklists/requirements.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/channel_feeds.py                 # ChannelFeed, ChannelFeedItem, FeedLinkSecret
├── models/realms.py                        # can_add_feeds_group, can_use_channel_feeds()
├── models/realm_audit_logs.py
├── migrations/                             # Group setting (3), new tables (1)
├── lib/channel_feeds/
│   ├── permissions.py                      # Every authorization rule
│   ├── secrets.py                          # Encryption, address classification, redaction
│   ├── fetch.py                            # Limits, redirects, status reasons
│   ├── company_network.py                  # Connect-time address checks
│   ├── parser.py                           # RSS, Atom, JSON Feed → ParsedFeed
│   ├── render.py                           # Items and notices → safe Markdown
│   └── opml.py
├── lib/feed_links.py                       # Signing, resolving, fingerprint, cache
├── lib/feed_output.py                      # Atom and JSON Feed documents
├── lib/{narrow,url_decoding,event_types,events,export,rate_limiter,server_initialization}.py
├── actions/channel_feeds.py                # Create, update, delete, pause, apply fetch result
├── actions/feed_links.py                   # Reset
├── actions/streams.py                      # Allow system bot subscriptions
├── views/channel_feeds.py
├── views/feed_links.py                     # Copy, reset and serve
├── worker/channel_feeds.py
├── management/commands/{schedule_channel_feeds,create_internal_bots}.py
├── filters.py, middleware.py               # Redaction
├── openapi/zulip.yaml
└── tests/test_channel_feed{s,_fetch,_parser,_render,_worker,_opml}.py, test_feed_links.py,
    fixtures/channel_feeds/

web/
├── src/channel_feeds{,_data,_ui}.ts        # API and events, state, panels and form
├── src/feed_links_ui.ts                    # Copy dialog and reset
├── src/{stream_popover,topic_popover,left_sidebar_navigation_area_popovers,message_view_header,
│       stream_edit_toggler,stream_edit,settings_sections,settings_org,server_events_dispatch}.*
├── templates/channel_feeds/                # Form, preview, list, row, import summary
├── templates/{popovers/left_sidebar,settings,stream_settings}/, message_view_header.hbs
├── styles/channel_feeds.css
└── tests/channel_feeds*.test.cjs, feed_links_ui.test.cjs

zproject/{urls,computed_settings,default_settings,prod_settings_template,sentry}.py
scripts/setup/generate_secrets.py, scripts/lib/{check_rabbitmq_queue.py,upgrade-zulip-stage-3}
puppet/zulip/                               # Queue, scheduler, nginx /feed/ location and log format
analytics/lib/counts.py
static/images/static_avatars/feed-bot{,-medium}.png
api_docs/, starlight_help/src/content/docs/, docs/production/, docs/subsystems/
```

**Structure Decision**: Follow the existing layers: views validate, `actions/` change state and send events, `lib/` holds logic. Incoming feeds get a `lib/` package because they have seven distinct responsibilities and two of them (`permissions.py`, `company_network.py`) should be reviewable alone. Feed links are separate modules because they share only the feature switch with incoming feeds.

## How It Works

### Feeds in

```text
schedule_channel_feeds ──claim due feeds, publish IDs──► channel_feeds queue
                                                              │
                 network only, 8 threads, no database  ◄──────┤
                 fetch → parse                                │
                                                              ▼
              one transaction per feed: lock row → check lease and config_version
              → insert unseen items → send messages → update health → events on commit
```

Preview runs the same fetch, parse and render code inside the web request, and skips the transaction.

### Feed links

```text
GET /feed/… → feature on? user active? signature valid?   ── no ──► identical 404
            → reactivate a soft-deactivated owner
            → run the message query as the owner           ── no access ──► empty feed, 200
            → fingerprint the 50 results
            → ETag matches: 304 │ cached: 200 │ otherwise build, cache, 200
```

## Delivery Phases

Each phase leaves `main` releasable. `CHANNEL_FEEDS_ENABLED` hides unfinished work: keep its default `False` until phase 6, then set it to `True` as FR-050 requires.

**Phase 0: Preparation** (no behavior change; may be separate pull requests)

- Allow system bots in channel subscriptions.
- Move `relative_to_full_url` to a shared module; let `parse_narrow_url` logic accept a path.
- Extract the repeatable-read message query from `get_messages_backend` so that feed links share it.

**Phase 1: Foundation**

- Settings, secret, plan check, Feed Bot, `can_add_feeds_group`, models, audit types, export exclusions.
- `permissions.py` and `secrets.py`, with a test for every row of the permission matrix.

**Phase 2: Feeds in, backend** (stories 1 and 2)

- Parser, renderer, public fetcher, scheduler, worker, notices, API, events, analytics, Puppet.

**Phase 3: Feeds in, interface** (stories 1 and 4)

- Add form with preview, channel "Feeds" tab, organization section, help articles.

**Phase 4: Feed links** (stories 3 and 6)

- Signing, serving, documents, caching, log redaction, copy dialog, reset, unsigned links. Independent of phases 2 and 3 once phase 1 is done, so it can proceed in parallel.

**Phase 5: Company network** (story 5)

- Connect-time checks, operator permission, interface option, documentation. Last in the beta so that its security review does not hold up the rest.

**Phase 6: Beta readiness** (beta 2027-03-29)

- Load test, staging checks from the quickstart, security review, switch the default on.

**Phase 7: GA** (story 7 and FR-054; GA 2027-06-07)

- OPML export and import, and the `zulip_rss` replacement helper.

## Main Risks

| Risk                                                               | Mitigation                                                                                                                                            |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Company-network fetching reaches an internal service               | Check the connected address, on every hop; three separate conditions to enable it; dedicated review and tests for rebinding, IPv6 forms and redirects |
| A link shows messages after access is lost                         | One query path shared with the app; tests for every view type before and after each access change, including requests with an ETag                    |
| A secret leaks through a log or error report                       | Sanitize errors at the fetch boundary; IDs only in queue events; a test that searches all captured output for known secrets                           |
| Feed text pings people or breaks layout                            | One neutralizing function used by every field; assertions on rendered HTML and message flags                                                          |
| Slow sites delay everything                                        | Separate queue, hard deadline, 8 concurrent fetches                                                                                                   |
| Readers who never open Zulip miss messages                         | Reactivate soft-deactivated owners; explicit test                                                                                                     |
| Subscribing a system bot breaks code that assumes one organization | Separate preparatory commit with subscriber list, count, export and deletion tests                                                                    |
| Upgrade adds a bot that connected clients do not know              | Create it during the upgrade, before the server restarts, not on first use                                                                            |

## Requirement Coverage

| Requirements     | Design                                                                                                |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| FR-001 to FR-010 | R1, R2, R5, R8, R18, R21; [rest-api](./contracts/rest-api.md)                                         |
| FR-011 to FR-019 | R3, R6, R8 to R10; [posted-messages](./contracts/posted-messages.md)                                  |
| FR-020 to FR-024 | R5, R22; [permissions](./contracts/permissions.md); [data-model](./data-model.md#changing-an-address) |
| FR-025 to FR-028 | R7, R23; the `http` warning is in the form (R25)                                                      |
| FR-029 to FR-033 | R3, R4, R20                                                                                           |
| FR-034 to FR-045 | R11 to R19, R25; [feed-output](./contracts/feed-output.md)                                            |
| FR-046 to FR-049 | R23; [rest-api](./contracts/rest-api.md#opml)                                                         |
| FR-050 to FR-055 | R20, R24, R26, R27; [data-model](./data-model.md#changes-to-existing-models)                          |

SC-009 and SC-010 are measured after release, using R24 and support data.

## Decisions to Confirm

Made without a reviewer. None blocks starting phases 0 and 1.

1. The nine points where the specification overrides the PRD (its Assumptions section) still need product approval.
2. **Company-network fetching bypasses Smokescreen** in favor of an in-process check (R4). Needs a security review.
3. **System bots may be channel subscribers** (R1), a new exception in the data model.
4. **`feedparser` is a new dependency** (R2).
5. **Changing a feed's address without entering credentials removes its authentication**, instead of refusing the change. This follows story 4, scenario 2.
6. **A new button in the message view header** gives mentions, direct messages and search a place for "Copy feed link" (R25). Inbox and Recent conversations have none, because they do not list messages (R11).
7. **Creating a feed does not wait for a fetch**: a bad address saved through the API shows up as a failing feed, not as an error. The interface requires a successful preview.
8. **Search terms and topic names are also removed from logs** for feed requests, beyond the signatures FR-045 requires (R19).
9. The numeric defaults for rate limits, feeds per organization and 180-day item history (R9, R18, R20).

## Complexity Tracking

No constitution violations to justify.
