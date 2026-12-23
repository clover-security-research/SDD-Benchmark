# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Add optional per-channel message review to Zulip. Validate sends through the existing send-permission path, store messages selected for review in dedicated review tables, and keep them out of ordinary message retrieval, search, unread counts, and public history. Build sender and reviewer views over review-specific APIs and events. Approval promotes the latest held version through normal message delivery; rejection, withdrawal, and expiry never deliver it. Add claim and handoff actions, trust groups, email actions, notifications, audit history, and an optional asynchronous classifier integration.

## Technical Context

**Language/Version**: Python 3.10+ server; TypeScript and JavaScript web client

**Primary Dependencies**: Django 5.2, PostgreSQL, Zulip's existing RabbitMQ queue workers and Redis/cache infrastructure; no new runtime dependency planned

**Storage**: PostgreSQL for policy, held items, item history, classifier configuration, and bearer-action token digests; existing upload storage for attachments

**Testing**: Django backend tests, event schema and event application tests, TypeScript/JavaScript Node tests, and browser-based UI verification

**Target Platform**: Zulip server and web application

**Project Type**: Full-stack web application in a Django monolith with a TypeScript/JavaScript client

**Performance Goals**: Keep the normal send path unchanged when review is disabled; use indexed, paginated oldest-first queues; keep classifier responses bounded to 10 seconds; bound bulk resolution to 50 items and pending items per sender to 20.

**Constraints**: Held content must remain visible only to its sender and authorized reviewers until approval. Direct messages and edits to delivered messages are out of scope. Claim lapse is 30 minutes, automatic item expiry is 14 days, rejected content retention is 30 days, sender waiting email is delayed 15 minutes offline, and reviewer digests are throttled to at most once per 10 minutes.

**Scale/Scope**: Per-channel configuration across an organization; a reviewer queue spanning all reviewed channels and handed-off items; shared Zulip server and web application paths. No new service or deployment component is required.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders, so it defines no ratified project principles or gates. This plan follows the repository's contribution rules and subsystem guidance:

- **Privacy boundary**: Pending content uses separate review storage and review-specific authorized endpoints/events. It is not inserted into `Message` until approval. This avoids ordinary search/history paths, including web-public history, that can query `Message` without `UserMessage` access rows.
- **Existing send rules**: Review policy is evaluated only after `check_message` validates the sender and channel's existing posting permissions. Review does not grant posting permission.
- **Normal delivery**: Only approval enters the ordinary `do_send_messages` delivery flow, so normal fanout, unread state, search, notifications, and integrations begin at approval.
- **Concurrency and auditability**: Mutations lock the held-item row in a transaction, enforce one terminal resolution, and append item history. Configuration and trust changes also use the organization audit log where appropriate.
- **Database deployment**: New schema is required. Migrations must follow `docs/subsystems/schema-migrations.md` staged, backwards-compatible deployment rules.
- **Security-sensitive work**: This feature creates new content-access paths and bearer links. Implementation must include server-side authorization on each item operation, one-use/state-checked email actions, and privacy-focused tests before release.

**Gate result**: PASS for planning; no project constitution gate is defined. The implementation must satisfy the repository constraints above. Security review of the new access surface remains an implementation/release gate.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── review-api.md
│   └── classifier.md
└── tasks.md              # Produced by the separate tasks step
```

### Source Code (repository root)

```text
zerver/models/message_review.py       # Review policy, held items, event history, email actions
zerver/actions/message_review.py      # Policy evaluation, state changes, promotion, audit events
zerver/actions/message_send.py        # Branch to review storage after existing send validation
zerver/views/message_review.py        # Authenticated queue and review endpoints; token action page
zerver/views/message_send.py          # Return waiting state for held sends
zerver/worker/message_review.py       # Expiry, delayed notices/digests, and classifier jobs
zerver/lib/message_review.py          # Shared permission, serialization, and classifier helpers
zerver/models/streams.py              # Existing channel configuration integration if policy fields are hosted there
zproject/urls.py                      # Register review API and unauthenticated email-action routes
zerver/migrations/                    # Backwards-compatible schema migrations
templates/zerver/emails/              # Sender waiting and reviewer digest templates
web/src/message_review.ts             # Queue and sender waiting state
web/src/message_review_ui.ts          # Review queue and message actions
web/src/hashchange.ts                 # Review queue navigation
web/src/server_events_dispatch.js     # Scoped review event handling
web/templates/message_review/         # Queue and action UI templates
web/styles/                           # Review UI styles, if needed
zerver/tests/test_message_review.py   # Backend behavior, privacy, and concurrency cases
zerver/tests/test_message_review_events.py # Review event contracts and recipient scope
web/tests/message_review.test.cjs     # Client state and action behavior
web/e2e-tests/                        # Browser coverage for sender/reviewer workflows
```

**Structure Decision**: Follow the existing Django monolith and `web/src` client architecture. Keep review models/actions/views in dedicated message-review modules; integrate with the existing send pipeline only at the validated-send branch and with ordinary delivery only on approval. Use Zulip's existing queue worker, event, email, upload, and group systems rather than introducing services or dependencies.

## Complexity Tracking

No constitution violations or new runtime projects are proposed. The separate held-item model and review-specific API/event surface are required to isolate pending content from ordinary message history and search.

## Phase 0: Research

See [research.md](research.md) for the decisions and alternatives. Key design choice: pending items are not `Message` rows; the existing message pipeline is entered only after approval.

## Phase 1: Design

- [Data model](data-model.md) defines policy, held-item lifecycle, events, classifier state, and email action state.
- [Review API contract](contracts/review-api.md) defines proposed authenticated JSON operations and authorized event behavior.
- [Classifier contract](contracts/classifier.md) defines the outbound request and bounded verdict response.
- [Quickstart](quickstart.md) lists end-to-end validation workflows and repository test commands for implementation.

## Constitution Check (post-design)

The design retains the same PASS result: it adds no extra service or dependency, and the isolated pending-item storage directly addresses the repository's strict privacy and maintainability expectations. The database migration and new review access surface require the staged migration and security test/review gates stated above. The constitution file remains a placeholder and cannot supply additional project-specific gates.
