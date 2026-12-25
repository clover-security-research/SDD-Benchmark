# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Channel Feeds has two halves that share little code:

- **Feeds in**: a channel topic subscribes to an RSS, Atom or JSON Feed address. A new supervised process, `fetch_channel_feeds`, fetches due feeds with a pool of network threads and posts new items as a new system bot, the Feed Bot. Each item's record and its message are committed in one transaction, so nothing is posted twice.
- **Feed links**: `/feed/<narrow>.atom` serves any Zulip view to a feed reader. Links are signed with a secret unique to the user. Each request checks access again and uses the same message-fetching code as the app. Only finished documents are cached, under a digest of their content.

Most of the risk is in security: reaching internal hosts, leaking credentials, posting or reading beyond a person's permissions, and sharing cached content between users. Each has one module that owns it. Reasons and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (server), TypeScript and Handlebars (web app), Puppet (deployment)

**Primary Dependencies**: Existing only: Django 5.2, `requests`/`urllib3`, `lxml`, `markdownify`, `cryptography`, `orjson`, `pydantic`. No new dependency (R4, R7)

**Storage**: PostgreSQL: three new tables and one new `Realm` column ([data-model.md](./data-model.md)). memcached for finished feed documents. Redis for rate limits

**Testing**: `tools/test-backend` (with `responses` and `time_machine`), `tools/test-js-with-node`, `tools/test-api`, the `visual-test` skill, and the manual scenarios in [quickstart.md](./quickstart.md)

**Target Platform**: Zulip Server on Linux, self-hosted and Zulip Cloud; web and desktop apps

**Project Type**: Web application: Django server and TypeScript client in one repository

**Performance Goals**: 99% of new items within one interval plus 2 minutes. At least 90% of feed-link requests stored or "not modified". Under 5% change in message sending and loading times with 500 feeds and 500 readers

**Constraints**: 10 seconds and 2 MB per fetch, across redirects. Addresses and credentials never in logs, events, responses or exports. Migrations safe while the previous release runs. API changes only add things

**Scale/Scope**: 500 feeds per organization by default. 70 functional requirements, about 15 endpoints and 6 UI surfaces. Beta 2027-03-29 (Stories 1–6), GA 2027-06-07 (Story 7)

No item is left as NEEDS CLARIFICATION. Four assumptions about software outside this repository are listed under [Open items](./research.md#open-items), each with a test.

## Constitution Check

*GATE: passed before Phase 0; checked again after Phase 1.*

`.specify/memory/constitution.md` is an unfilled template. As the spec says, `AGENTS.md` and `.claude/rules/` govern instead.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code before designing | Pass | Pass. Claims marked "verified" in research.md were read in this checkout |
| Reuse existing patterns | Pass | Pass. System bots, group settings, `fetch_messages`, rate limits, audit log and `deliver_scheduled_messages` are all reused |
| Access control isn't duplicated | Pass | Pass. One access module for feeds; links use the app's own message query |
| Small, coherent commits; preparatory changes separate | Pass | Pass. See [Order of work](#order-of-work) |
| Tests and API documentation in the same commit | Pass | Pass |
| Compatible API changes | Pass | Pass. Nothing is removed or redefined |
| Safe migrations | Pass | Pass. The audit log table needs no change |
| No silent design decisions | Pass | Pass, with the items below for review |
| **Pause and discuss** for security-sensitive code, migrations and API design | **Needs action** | **Needs action before coding, see below** |

**Reviews needed before the affected code is merged.** Nobody was available during planning, so these are recorded instead of resolved:

1. The API design, in `#api design` on chat.zulip.org, as `docs/processes/api-design.md` requires. A person must write that post, since `AGENTS.md` forbids posting AI-written messages there.
2. A security review of company-network fetching (R6), secrets (R7) and link signing (R11).
3. The relaxed realm assertion for cross-realm bots in the subscription code (R1).
4. Product: decisions D1–D12 in the spec, the "channel feed" naming conflict (research.md, Naming note), and the topic link limitation in R12.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md              # This file
├── research.md          # Decisions R1–R20
├── data-model.md        # Tables, transitions, migrations
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── channel-feeds-api.md   # REST endpoints and events
│   ├── feed-links.md          # Public /feed/ addresses
│   └── ui.md                  # Web app surfaces
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/channel_feeds.py              # NEW: ChannelFeed, ChannelFeedItem, UserFeedLinkSecret
├── models/{realms,realm_audit_logs}.py  # Group setting, availability, event types
├── migrations/0819…                     # NEW: see data-model.md
├── lib/channel_feeds/                   # NEW
│   ├── access.py                        #   Who may add, maintain, see (R10)
│   ├── secrets.py                       #   Encryption, redaction, private address detection (R7, R8)
│   ├── fetch.py                         #   Limits, redirects, credentials (R5)
│   ├── company_network.py               #   Destination rules, pinned connections (R6)
│   ├── parser.py                        #   RSS, Atom, JSON Feed (R4)
│   ├── formatting.py                    #   Item → safe message, topic (R9)
│   └── opml.py                          #   Export and import, GA (R14)
├── lib/feed_links.py                    # NEW: signing, paths, view access (R11, R12)
├── lib/feed_documents.py                # NEW: Atom and JSON Feed output, caching (R13)
├── lib/{narrow,url_decoding,url_encoding}.py   # Path parsing shared with links
├── lib/{events,event_types,event_schema,export,avatar,rate_limiter}.py
├── actions/channel_feeds.py             # NEW: create, edit, delete, apply fetch result, notices
├── actions/feed_links.py                # NEW: reset
├── actions/{message_send,message_edit,streams,users}.py   # Preparatory changes and hooks
├── views/{channel_feeds,feed_links}.py  # NEW
├── management/commands/fetch_channel_feeds.py  # NEW (R2)
├── openapi/zulip.yaml
└── tests/test_{channel_feeds,channel_feed_fetch,channel_feed_opml,feed_links}.py  # NEW
    tests/fixtures/channel_feeds/        # NEW: real and hostile feeds

analytics/lib/counts.py                  # R17
zproject/{urls,default_settings,computed_settings,prod_settings_template,sentry}.py
scripts/setup/generate_secrets.py        # channel_feed_credentials_key
scripts/{restart-server,stop-server}, tools/run-dev
puppet/zulip/                            # Supervisor, logrotate, nginx /feed/ location and log format
static/images/static_avatars/feed-bot{,-medium}.png

web/src/
├── channel_feeds_{api,ui,form}.ts       # NEW: requests, lists, add and edit form
├── feed_links_ui.ts                     # NEW: copy dialog, reset
├── settings_{sections,config,org}.ts, stream_edit_toggler.ts, stream_edit.ts
├── {stream,topic}_popover.ts, left_sidebar_navigation_area_popovers.ts
├── hash_util.ts, server_events_dispatch.js, state_data.ts
web/templates/{channel_feeds,settings,stream_settings,popovers}/
web/styles/, web/tests/

api_docs/, starlight_help/src/content/docs/, docs/production/
```

**Structure Decision**: Follow the existing split: models, `lib` for rules, `actions` for changes with events and audit logs, thin `views`. The incoming half gets a package, `zerver/lib/channel_feeds/`, because it is seven separable concerns and each security rule needs one obvious home. Feed links stay outside it, since they share no code with it.

## Security design at a glance

| Threat | Control | Where | Tested by |
|---|---|---|---|
| A feed reaches internal services | Smokescreen; for marked feeds, an operator list plus checks on the address actually connected to | `company_network.py` | Rebinding, redirects, IPv6 forms, own addresses, metadata |
| A maintainer sends stored credentials to their own site | Address changes discard credentials; preview never combines a new address with stored credentials | `actions`, preview view | Each path that changes an address |
| Credentials follow a redirect | Attached per hop, same site only | `fetch.py` | Host, port, scheme and downgrade cases |
| Secrets in logs, Sentry or error text | `SecretStr`, causes instead of exceptions, redaction, Sentry and nginx filtering | `secrets.py`, `sentry.py`, Puppet | A log-capturing test with marker values |
| Posting where a person may not | Checks run as the person, never as the bot | `access.py` | Matrix of roles and channel types, including import |
| Mentions and format breakout | Syntax broken in the stored text itself | `formatting.py` | Every pattern in `mention.py`, and rendering again |
| Reading beyond current access | Access checked on each request with the app's code | `feed_links.py` | Each access rule × each view, compared with `GET /messages` |
| One user's content served to another | Content-addressed cache; personal views keyed by user | `feed_documents.py` | Two users, same path |
| Forged links, or probing for users | Per-user HMAC, constant-time comparison, one 404 | `feed_links.py` | Byte-for-byte comparison of responses |
| Slow or hostile feeds | Deadline, size limits, hardened parser, separate process, per-host and per-realm caps | `fetch.py`, command | Slow drip, gzip bomb, entity expansion |

## Order of work

Each numbered item is one pull request or a short series, and leaves the server working. Items 1–3 are useful on their own and can be merged separately. The feature stays hidden behind `CHANNEL_FEEDS_ENABLED`, off until item 11 and then on by default.

1. **Preparatory changes**: take the realm from the message in `do_update_message` (R16); pass `no_previews` through `internal_prep_stream_message` (R9); accept cross-realm bots in the subscription functions (R1).
2. **Narrow parsing**: share path parsing with links; round-trip tests against the web app's encoding (R12).
3. **Settings and key**: `CHANNEL_FEEDS_*` settings, `channel_feed_credentials_key`, Sentry filtering.
4. **Feed Bot and group setting**: migrations, avatar, export mapping, `can_add_feeds_group` in the API and UI.
5. **Models and libraries**: tables, `secrets.py`, `parser.py`, `formatting.py`, `fetch.py`, `access.py`, each with its tests.
6. **Story 1 and 2, server**: actions, endpoints, events, audit log, `fetch_channel_feeds`, supervisor and scripts.
7. **Story 1 and 2, web**: form, channel tab, organization section, help center.
8. **Story 3**: signing, view access, documents, caching, nginx location, copy dialog, reset, help center. Depends only on items 2 and 3, so it can run in parallel with 5–7.
9. **Story 4**: `company_network.py`, mark in the API and UI, operator documentation.
10. **Story 5**: notices, details, 7-day pause. **Story 6**: open links.
11. **Beta**: analytics, RSS bot replacement, load test, security review, setting on by default.
12. **GA, Story 7**: OPML export and import.

## Requirement coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-010 | R3, R4, R9, R10; [API](./contracts/channel-feeds-api.md); [UI](./contracts/ui.md) |
| FR-011 to FR-016 | R5, R7, R8; [validation](./data-model.md#channelfeed) |
| FR-017 to FR-024 | R2, R5, R18, R20 |
| FR-025 to FR-028 | R1, R3, R9 |
| FR-029 to FR-035 | R10, R15; [what each change does](./data-model.md#what-each-change-does) |
| FR-036 to FR-038 | R16 |
| FR-039 to FR-043 | R6 |
| FR-044 to FR-057 | R11, R12, R13, R18; [feed links](./contracts/feed-links.md) |
| FR-058 to FR-064 | R14 |
| FR-065 to FR-070 | R17, R19, R20; [audit events](./data-model.md#audit-log-events-fr-067) |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A new long-running process instead of a queue worker | One slow feed must not delay others, on small servers too (FR-024) | On small servers all queue workers are threads of one process and have no time limit (R2) |
| A second way to make outgoing requests, beside Smokescreen | Company-network feeds need per-feed and per-realm rules | Smokescreen's allow list applies to every request the server makes, including webhooks any member can set up (R6) |
| Loosening `user.realm_id == realm.id` in the subscription code | FR-009 requires the bot to be a visible subscriber | A per-realm bot needs a new posting bypass and exposes an API key that can read private channels (R1) |
| An endpoint the PRD doesn't list (`POST /users/me/feed_links`) | The signing secret must never reach a client (FR-045) | There is no way to sign in the client without sending it the secret |
