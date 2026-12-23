# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Add organization-managed external feeds that poll RSS, Atom, and JSON Feed
sources and post deduplicated updates through Zulip's message actions. Add
revocable, per-view reader links that serialize authorized Zulip views as Atom
or JSON Feed. Use Django models and migrations for feed state, RabbitMQ workers
for fetches, and existing view/message query logic for reader responses. The
web app will expose feed management in channel and organization settings and
reader-link actions in view menus. Beta includes inbound feeds, reader links,
and the legacy RSS replacement path; OPML import/export is a general-availability
milestone.

## Technical Context

**Language/Version**: Python 3.10+ (project minimum), TypeScript/JavaScript,
Handlebars templates, and Puppet.

**Primary Dependencies**: Django, PostgreSQL, RabbitMQ, Zulip's existing
message/narrow and settings infrastructure, `requests` for controlled HTTP
fetches, and `feedparser` for normalizing RSS/Atom/JSON Feed entries. `feedparser`
is not currently listed in `pyproject.toml`; add and pin it only after the
repository's third-party dependency review.

**Storage**: PostgreSQL. Add organization-feed, seen-item, and view-feed-link
models with migrations. Continue to use Zulip `Message` rows as the canonical
content for outbound feeds so edits and deletions are reflected automatically.

**Testing**: Django backend tests for feed parsing, fetch scheduling, access
control, message posting, and response serialization; TypeScript/Node tests for
frontend behavior; browser integration/manual UI validation for settings and
view-menu actions. Add API documentation and changelog coverage for new
endpoints.

**Target Platform**: Zulip's Linux-hosted and self-managed Django application,
its RabbitMQ workers, and desktop web app. Self-managed deployments can disable
the feature through server configuration; hosted availability follows the
Standard and Plus plan policy in addition to realm/server feature gates.

**Performance Goals**: Polling updates appear within the configured interval
plus one minute. For hundreds of readers and hundreds of feeds, feed requests
target p95 under two seconds without slowing ordinary message traffic.

**Constraints**: Intervals are 5, 15, 30, or 60 minutes. The network fetch path
must enforce HTTP(S), a 3-second connect timeout, a 10-second read timeout, a
5 MiB decoded response-body limit, at most five redirects, and destination
checks on every redirect. Only an owner or administrator can enable the
company-network fetch path. Personal feed URLs reveal only their
saved view, are rejected after reset or account deactivation, and must not be
shared-cacheable. Feed passwords and tokens are write-only in APIs and encrypted
at rest using a server-managed encryption key. Public view links are served
only while the saved channel/topic is still web-public. Redact personal URL
credentials from HTTP access logs, application logs, telemetry, and errors.

**Scale/Scope**: One beta feature crossing backend models, settings, routes,
queue/cron operation, channel message sending, frontend settings and view
menus, Atom/JSON Feed rendering, API and user documentation, and a separate GA
OPML import/export milestone. No new service or standalone frontend application
is needed.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the untouched Spec Kit
placeholder template: its principles and governance fields are not ratified
project rules. Therefore it defines no formal gates. The repository's supplied
`AGENTS.md` and Zulip developer documentation remain the applicable guidance.

**Pre-design gate: PASS.** The proposed design follows the existing Django,
PostgreSQL, RabbitMQ, and TypeScript application structure. It calls for
migrations, tests, API documentation/changelog updates, frontend validation,
and explicit access-control and outbound-fetch safeguards. The work is
security-sensitive and requires schema changes; this plan records those
boundaries for implementation review.

**Post-design gate: PASS.** Phase 1 keeps the feature within the existing
application and worker architecture. Security-sensitive behavior is isolated
to feed-fetch and feed-link boundaries, and message creation remains on the
normal action path. No constitution-defined violation or unexplained new
subsystem is introduced.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── channel-feed-management.md
│   └── zulip-view-feeds.md
└── tasks.md                 # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
zerver/
├── actions/channel_feeds.py             # Authorized feed writes and audit events
├── actions/message_edit.py              # Keep saved topic selectors current on rename/move
├── lib/channel_feeds.py                 # URL validation, fetch, parse, rendering
├── lib/view_feeds.py                    # Stable view resolution and feed output
├── management/commands/fetch_channel_feeds.py  # Enqueue feeds that are due
├── migrations/                          # Channel feed and view-link schema
├── models/channel_feeds.py              # Feed, item, and view-link records
├── tests/                               # Backend and HTTP contract coverage
├── views/channel_feeds.py               # Preview/manage/reader endpoints
└── worker/channel_feeds.py              # Poll and post queue processor

web/
├── src/                                 # Feed settings and link actions
├── templates/                           # Settings and popover templates
└── tests/                               # Node tests; browser coverage as needed

puppet/zulip/manifests/
└── app_frontend_once.pp                 # One-minute due-feed enqueue schedule

puppet/zulip/files/nginx/zulip-include-frontend/app  # Redact bearer paths from access logs

zerver/openapi/zulip.yaml                # Management endpoint schemas
api_docs/changelog.md                    # API change log
starlight_help/src/content/docs/          # User/admin help center updates
```

**Structure Decision**: Keep implementation in Zulip's existing Django server
and web app. Models, actions, views, and workers follow
`docs/subsystems/directory-structure.md`; queue operation follows
`docs/subsystems/queuing.md`; message posts go through the message action path.
The exact frontend settings module should be selected during implementation by
following the current stream/organization settings ownership, while channel
and topic reader-link actions extend the existing sidebar popovers.

## Complexity Tracking

The feature has broad scope because the specification combines inbound
integrations, outbound private/public content sharing, organization policy,
and portability. These remain in one existing application and share the
established message, permission, migration, and queue infrastructure. The
separate OPML milestone limits beta scope without dropping a specified
general-availability requirement.
