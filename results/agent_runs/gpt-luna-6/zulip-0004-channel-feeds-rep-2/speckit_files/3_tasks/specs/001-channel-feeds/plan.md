# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Add organization-owned channel feed subscriptions and revocable links that serialize saved Zulip views as Atom or JSON Feed. Implement the feature in Zulip's Django/PostgreSQL application: persist feed configuration and seen-item identities, retrieve feeds through bounded background jobs and Zulip's outbound HTTP layer, post through the existing message-send actions as a dedicated Feed Bot, and expose authenticated management APIs plus unauthenticated feed-reader endpoints. Add web controls for feed setup and view-link copying. Keep OPML transfer in the general-availability portion of the specified scope.

The main design choices and the proposed API shapes are in [research.md](research.md) and [contracts/channel-feeds-http.md](contracts/channel-feeds-http.md); the proposed records and their lifecycle are in [data-model.md](data-model.md).

## Technical Context

**Language/Version**: Python (repository requires Python >=3.10), TypeScript, Handlebars templates, CSS

**Primary Dependencies**: Django, PostgreSQL, RabbitMQ queue processors, `requests` via `zerver.lib.outgoing_http.OutgoingSession`; add a maintained RSS/Atom parser and implement JSON Feed parsing against the supported 1.0/1.1 document shape

**Storage**: PostgreSQL models and migrations in `zerver/models/` and `zerver/migrations/`; encrypted source credentials use an instance-managed key outside the database; per-link bearer tokens are stored as digests

**Testing**: Zulip backend test framework (`./tools/test-backend`), Node-based frontend tests (`./tools/test-js-with-node`), targeted lint (`./tools/lint`); manual browser review for view menus and feed-management UI

**Target Platform**: Zulip Cloud and self-hosted Zulip deployments with the feature enabled; Django application, queue workers, PostgreSQL and RabbitMQ; web app for management and link creation

**Project Type**: Existing full-stack web service

**Performance Goals**: Meet the SC-002 target of at least 95% of items appearing by the next configured poll interval, and keep median ordinary send/receive latency within 5% under the SC-006 workload of 500 readers and 500 active feeds. Keep source retrieval and feed rendering out of latency-sensitive request/message-send paths; cap response sizes, request duration, redirect count, parsed items and per-poll posts; return at most 50 messages per reader request and use indexed lookups.

**Constraints**: Only HTTP(S) source URLs; outbound requests use Zulip's controlled HTTP session and revalidate each redirect; never expose source credentials or personal link secrets in responses, logs, audit entries, exports or rendered markup; private views require a valid per-user bearer link; message sends use a designated bot and shared send actions; feature can be disabled instance-wide; company-network retrieval requires a separately configured deployment path and explicit organization-admin marking.

**Scale/Scope**: Organization-owned feeds polled at 5, 15, 30 or 60 minute intervals; up to ten individual item messages and one overflow summary per fetch; personal and web-public views in Atom and JSON Feed 1.1; admin-only OPML 2.0 import/export. Beta delivers feed-in and feed links; OPML transfer is the later GA scope recorded by the spec.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only unfilled template placeholders, so there are no ratified project-specific principles or gates to evaluate. The plan follows the repository guidance in `AGENTS.md`: use existing Django/model/action/view/worker patterns, keep the change split into coherent backend, frontend and GA transfer work, document public API changes, and test the affected backend and frontend paths. No constitution violation is identified. The post-design check remains the same; the feature adds persistence and multiple integration points because they are required by FR-001–FR-028.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── channel-feeds-http.md
```

### Source Code (repository root)

```text
zerver/
├── actions/channel_feeds.py          # Writes, permissions, audit events, link reset
├── lib/channel_feeds/                # Fetching, parsing, item identity, serialization
├── management/commands/poll_channel_feeds.py
├── migrations/                       # Feed, seen-item, link, and Realm setting fields
├── models/channel_feeds.py           # Feed, seen item, and saved feed-view link records
├── views/channel_feeds.py            # Preview, management, import/export, link APIs
└── worker/channel_feeds.py           # Queued retrieval and delivery work

zproject/
└── urls.py                            # Authenticated and feed-reader routes

zerver/openapi/zulip.yaml              # Public management API schemas/operations
api_docs/                              # API reference and changelog entries
analytics/lib/counts.py                # Feed and retrieval aggregate statistics
starlight_help/src/content/docs/        # New user-facing channel-feed guide

web/
├── src/                               # Feed UI, view-menu link actions
├── templates/                         # Feed dialogs/panels
└── styles/                            # Feed UI styling

puppet/zulip/                          # Queue process and operator configuration if needed
```

**Structure Decision**: Extend Zulip's existing Django web service rather than adding a separate project. Put durable state in PostgreSQL, use a queue worker for network and posting work, add small typed API endpoints under `zerver/views/`, and build the interface in the existing TypeScript/Handlebars web app. Register the designated realm Feed Bot using the existing internal-bot initialization path. Add only the route, worker, deployment and analytics changes required by the feature; exact module splitting can follow nearby conventions during implementation.

## Complexity Tracking

No constitution violations are recorded. The feature's multiple models, worker path, public link endpoint and separate company-network transport are necessary to satisfy the specified ownership, reliability, privacy and network-boundary requirements.
