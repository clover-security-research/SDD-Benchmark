# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

**Note**: This plan was filled in by the `/speckit-plan` command. Decisions made without a human to answer are recorded in [research.md](research.md).

## Summary

Channel Feeds adds two capabilities to the Zulip server:

1. **Feeds in.** Members who are allowed to add feeds point a channel topic at an RSS, Atom or JSON Feed address. A system account, the Feed Bot, polls the address on an interval and posts new items into that topic. Failures are reported in one notice that is updated rather than repeated. This replaces the `zulip_rss` script, which needs a maintained machine, a cron job and a bot key.
2. **Feeds out.** Every Zulip view a user can open (channel, topic, mentions, starred, direct messages, search) can be copied as a feed link, which a feed reader fetches to receive the 50 newest messages in that view. Signed links are per user; web-public views use unsigned links.

The technical approach reuses existing Zulip machinery wherever it exists: the message-fetch path and its access rules for feed links (R7), the queue workers for fetching and posting (R1), the outbound HTTP session and Smokescreen proxy for public feeds (R3), group settings for "Who can add feeds" (R10), internal bot creation for the Feed Bot (R9), and the cache helpers for the five-minute response cache (R8). New code is limited to the feed model, the fetch and render pipeline, the credential store, the feed-link signing, and the UI.

Two parts of the design need review before GA: the company-network egress path (R3) and the topic identity used in feed links (R6). Both are flagged in research.md.

## Technical Context

**Language/Version**: Python 3.10+ (the version range used by the repository; see `pyproject.toml`) on the server; TypeScript for the web app.

**Primary Dependencies**: Django and the existing Zulip stack. New dependency: `feedparser` 6.x for RSS and Atom parsing (R2). Existing dependencies used: `cryptography` (Fernet credential encryption, R4), `markdownify` (HTML to Markdown, R12), `beautifulsoup4` and `lxml` (HTML cleanup), `requests` through `zerver/lib/outgoing_http.py` (R3).

**Storage**: PostgreSQL. New tables: `ChannelFeed`, `ChannelFeedItem`, `ChannelFeedCredential`, `FeedLinkSecret` (see [data-model.md](data-model.md)). Credentials are stored encrypted. Cache: the existing cache backend (`zerver/lib/cache.py`) for feed responses.

**Testing**: Backend tests with `./tools/test-backend` (Django test framework, following `docs/testing/testing-with-django.md`). Frontend unit tests with `./tools/test-js-with-node`. Visual checks with the visual-test skill for web app changes.

**Target Platform**: Linux servers (Zulip Cloud and self-hosted). Web app in modern browsers. Mobile is out of scope for beta (spec Assumptions).

**Project Type**: Web application (Django server plus TypeScript web client), inside the existing Zulip monorepo.

**Performance Goals**: 95% of new items appear within the polling interval plus one minute (SC-002). A view's feed is generated at most once per five minutes for all readers (SC-008). Feed-link responses served from cache for at least 90% of requests (SC-012). Each fetch limited to 10 seconds and 2 MB (FR-016).

**Constraints**:
- Public feeds go through Smokescreen only. Company-network feeds are the only path that bypasses it (FR-023).
- Credential values never appear in responses, exports, notices, logs or the preview (FR-026 to FR-028).
- Feed links return no message the user could not see at request time (FR-034).
- Authenticated feeds cannot be added without the encryption key (FR-029).
- The feature can be turned off per server (FR-045).

**Scale/Scope**: Designed for thousands of feeds per organization and hundreds of readers per busy view. Beta covers User Stories 1 to 4 and FR-048. GA adds OPML (User Story 5).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template, so it contains no ratified principles to check against. In its place, the gates below are taken from the repository's own `AGENTS.md`, which governs all contributions:

| Gate (from AGENTS.md) | Status before research | Status after design |
|-----------------------|------------------------|---------------------|
| Read the relevant docs and similar code before designing | Done for queuing, outbound HTTP, narrow handling, group settings, realms and internal bots | Done |
| Security-sensitive code is flagged for discussion | Flagged: company-network egress, credential storage, feed-link signing, mention escaping | Flagged in research.md; security review required before GA (spec requirement) |
| Database migrations need discussion | Needed: four new tables, a group setting, and a Feed Bot backfill | Flagged; follow `docs/subsystems/schema-migrations.md` |
| Behavior changes across several subsystems need discussion | Yes: realms, messages, queues, API, web app, help center | Flagged; this plan is the discussion document |
| API changes must be compatible and documented | New endpoints only, no changes to existing ones; `API_FEATURE_LEVEL` bump and changelog required | Planned (see contracts/feeds-api.md) |
| Each commit is coherent and tested | Commit plan to be set in tasks | Planned in the tasks step |
| Pre-mortem for reverts and regressions | Partly done (R3, R6, R12) | Done in research.md summary table |
| Don't reference line numbers in comments or commits | Applies to implementation | Applies to implementation |

**Result**: No gate blocks planning. Four items need review before implementation starts (see Summary); they are recorded, not hidden.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R1 to R15
├── data-model.md            # Phase 1 output: entities, constraints, transitions
├── quickstart.md            # Phase 1 output: end-to-end validation guide
├── contracts/
│   ├── feeds-api.md         # Management API (feeds in) and GA OPML contract
│   └── feed-links.md        # Feed link HTTP endpoint (feeds out)
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The layout follows the existing Zulip directories. Each entry is a new file unless marked *(modify)*.

```text
zerver/
├── models/
│   ├── channel_feeds.py                 # ChannelFeed, ChannelFeedItem, ChannelFeedCredential, FeedLinkSecret
│   ├── realms.py                        # (modify) can_add_feeds_group in REALM_PERMISSION_GROUP_SETTINGS
│   └── realm_audit_logs.py              # (modify) FEED_* AuditLogEventType values
├── migrations/
│   ├── NNNN_channel_feeds.py            # Four tables and indexes
│   ├── NNNN_realm_can_add_feeds_group.py
│   └── NNNN_feed_bot_for_existing_realms.py   # Backfill of the Feed Bot
├── lib/
│   ├── channel_feeds/
│   │   ├── __init__.py
│   │   ├── fetch.py                     # Outbound fetch: public and company-network sessions, size and time limits, redirects (R3)
│   │   ├── parse.py                     # feedparser for RSS and Atom; JSON Feed adapter; item keys (R2, R17)
│   │   ├── render.py                    # Item to Zulip Markdown; HTML conversion; mention escaping; truncation (R12)
│   │   ├── credentials.py               # Fernet encrypt and decrypt; key check (R4)
│   │   ├── feed_links.py                # HMAC signing; narrow resolution for topic anchors; response cache keys (R5, R6, R8)
│   │   └── permissions.py               # Permission helper for mark, address and maintenance rules (R10)
│   ├── outgoing_http.py                 # (modify) none expected; reuse OutgoingSession
│   └── events.py                        # (modify) channel_feeds event type
├── actions/
│   ├── channel_feeds.py                 # do_create/update/delete/pause/resume feed; preview; record failures; notices (R13, R14)
│   ├── create_realm.py                  # (modify) add Feed Bot to setup_realm_internal_bots (R9)
│   └── message_edit.py                  # (existing) used to update the failure notice (R13)
├── worker/
│   └── channel_feeds.py                 # QueueProcessingWorker for channel_feed_fetch queue (R1)
├── management/commands/
│   └── fetch_channel_feeds.py           # Scheduler: enqueues due feeds (R1)
├── views/
│   ├── channel_feeds.py                 # /channel_feeds endpoints and the reset endpoint
│   └── feed_links.py                    # /feed/<narrow>.<format> endpoint (feed links, R7, R8)
├── tests/
│   ├── test_channel_feeds_models.py
│   ├── test_channel_feeds_fetch.py      # Parsing fixtures, redirects, size and time limits, validators, failure counting
│   ├── test_channel_feeds_api.py        # Permissions, field allow-list, credential redaction, errors
│   ├── test_channel_feed_links.py       # Signatures, access, renames, reset, deactivation, caching, ETag
│   ├── test_channel_feeds_company_network.py
│   ├── test_realm_group_settings_feeds.py
│   └── fixtures/channel_feeds/          # RSS, Atom, JSON Feed and malformed samples
zproject/
├── urls.py                              # (modify) routes for /feed/, /json/channel_feeds, /api/v1/channel_feeds
└── computed_settings.py                 # (modify) queue and logging entries for the new worker and command
scripts/setup/generate_secrets.py        # (modify) channel_feeds_encryption_key
version.py                               # (modify) API_FEATURE_LEVEL bump
zerver/openapi/zulip.yaml                # (modify) new endpoints
api_docs/                                # (modify) changelog entries (double entry, .claude/rules/api-changelog.md)
pyproject.toml, uv.lock                  # (modify) feedparser
puppet/zulip/templates/supervisor/       # (modify) supervisor program for the scheduler
web/src/
├── channel_feeds/                       # New: feeds panel, add and edit dialog, preview, company-network mark
│                                        # (exact module names to match existing web/src conventions)
├── (existing view menu)                 # (modify) Copy feed link entry (locate with git grep)
└── (existing channel settings)          # (modify) Feeds tab (locate with git grep)
starlight_help/src/content/docs/         # (modify) feed help pages; RSS integration page one-click migration (FR-048)
```

**Structure Decision**: Single Django application with a TypeScript web client, following the directory structure in `docs/subsystems/directory-structure.md`. Models, actions, workers, views and library code go in their usual directories. Feed-specific code is grouped in `zerver/lib/channel_feeds/` so that the parsing, rendering and signing logic can be tested without the HTTP layer. Nothing is added as a separate service. The scheduler and the fetch worker are separate so that the queue, not the scheduler, carries the slow work.

**Commit plan (for the tasks step)**: Each commit is coherent and passes tests on its own. Prep refactors go in their own commits. Suggested order:
1. Group setting `can_add_feeds_group` and its migration, with tests.
2. Encryption key secret and `credentials.py`, with tests.
3. Models and migration for the four tables, with tests.
4. Feed Bot creation and backfill, with tests.
5. Parsing and rendering, with fixtures and tests.
6. Fetch path and worker, with the scheduler and supervisor entry.
7. Feed management API and audit log entries, with API docs and changelog.
8. Feed links endpoint, caching and signing, with tests.
9. Web app: feeds panel, add and edit dialog, Copy feed link, with visual checks.
10. Help center pages and the RSS integration migration path.
11. Dependency addition (`feedparser`) in its own commit before the parser commit.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations of AGENTS.md gates require justification. The added complexity is inherent in the spec and is listed below so that reviewers can judge it.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|------------|------------|-------------------------------------|
| Second egress path for company-network feeds (R3) | The spec requires intranet feeds and also requires that public feeds cannot reach intranet hosts | A single path with a relaxed policy would let public feeds reach internal hosts, which the spec forbids |
| Anchor-message topic identity (R6) | FR-035 requires links to survive topic renames, and Zulip has no topic id | Storing the topic name would break on rename; a new topic-identity table would need writes on every rename and move |
| Separate scheduler and fetch worker (R1) | A slow or hung source must not delay other feeds | A single sequential loop would be simpler but would let one feed delay all others |
| New dependency `feedparser` (R2) | RSS and Atom in the wild are often malformed, and a mature parser is safer than a new one | Hand-written parsing duplicates a mature library and widens the attack surface |
| Four new tables (data-model.md) | Feed state, items, credentials and link secrets have different lifetimes and access rules | Putting credentials on the feed row would make them easy to leak through ordinary serialization |

## Re-check after Phase 1 design

Design artifacts are complete. The gates above still hold: no gate was violated, and the four review items are recorded in research.md (summary table). No new gate failure was found during design.
