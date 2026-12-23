# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Add channel-level message review with organization and per-channel classifier configuration. A send that passes Zulip's existing access, posting, and content checks is stored as a separate pending-review item rather than entering normal message delivery. A dedicated review API/event flow serves the sender and authorized reviewers. Human or classifier approval creates the ordinary Zulip message through the existing delivery path, preserving the original send time and latest approved content. Dedicated actions handle claims, handoffs, rejection, withdrawal, notifications, retention, email links, and audit history.

## Technical Context

**Language/Version**: Python 3.10+ (backend), TypeScript/JavaScript (web and mobile clients), Django (server), as configured by this checkout.

**Primary Dependencies**: Existing Zulip Django models/actions/views, typed endpoints, PostgreSQL, RabbitMQ workers, real-time event system, React/TypeScript frontend, existing user-group permissions and audit-log framework. No new runtime dependency is planned.

**Storage**: PostgreSQL. Add review configuration and pending-item/history models. Keep pending content outside `Message` and `UserMessage` until approval. Add indexes for channel/state/age, sender/state, reviewer assignment/state, expiry, and action-token lookup.

**Testing**: Zulip backend tests under `zerver/tests/`, frontend unit tests under `web/tests/`, plus existing lint and browser UI validation workflows.

**Target Platform**: Zulip server, web app, and supported mobile clients; Python/Django server with PostgreSQL and RabbitMQ.

**Project Type**: Existing full-stack web application.

**Performance Goals**: A held send must not wait for classifier network latency. Classifier requests time out at 10 seconds. Review queue retrieval must be indexed and paginated, ordered oldest first. Enforce per-sender pending limit of 20 and per-action bulk limit of 50. Reviewer digest scheduling must not send more frequently than every 10 minutes.

**Constraints**: Preserve the normal send permission checks before applying review policy. Never expose pending content through ordinary message rows, events, search, unread counters, recent conversations, digests, or message fetches. Resolution must be atomic and idempotent under concurrent queue, classifier, and email actions. Existing and new channels default to review off. Retain rejected content for 30 days and expire unresolved items after 14 days.

**Scale/Scope**: Per-channel policy and reviewer groups; one cross-channel queue per reviewer; bounded per-sender pending work; bulk resolution across channels. The feature crosses message sending, channel/group settings, APIs/events, notifications/email, background workers, audit logs, web UI, and mobile-compatible API surfaces.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified project principles or gates. The repository guidance in `AGENTS.md` applies: use existing Zulip structures, make permissions and privacy boundaries explicit, include focused tests with implementation, and document the user-facing behavior. This plan follows those constraints.

**Gate result**: Pass. No constitution-defined gate is available to evaluate. The feature requires schema migrations and touches security-sensitive message visibility and outbound classifier requests; the design below bounds these areas with a separate pending-content store, atomic resolution, and constrained outbound HTTP. The repository guidance normally calls for discussion when those design details are not specified; per the task instruction, assumptions are recorded in [research.md](research.md) and carried into the implementation contract.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── message-review-api.md
```

### Source Code (repository root)

```text
zerver/
├── actions/
│   ├── message_review.py        # policy, item lifecycle, resolution, audit
│   ├── message_send.py          # branch after normal validation, before delivery
│   ├── streams.py               # channel review settings mutation
│   └── realm_settings.py        # organization classifier defaults
├── lib/
│   ├── message_review.py        # policy evaluation and shared serialization
│   └── message_review_classifier.py # outbound request and response validation
├── models/
│   ├── message_review.py        # settings, pending items, action links/history
│   ├── realm_audit_logs.py      # review audit event types
│   ├── realms.py                # organization classifier/default-limit integration
│   └── streams.py               # channel review setting integration as appropriate
├── views/
│   └── message_review.py        # queue, sender, action-link, configuration endpoints
├── worker/
│   ├── message_review.py        # classifier work, expiry/claim/reminder/digest jobs
│   └── base.py                  # queue registration only if required
└── tests/
    └── test_message_review.py
web/
├── src/                         # review queue, status, and channel settings UI
└── tests/                       # focused review UI/unit tests
```

**Structure Decision**: Extend the existing Django server app and Zulip web client. Writes and event emission belong in `zerver/actions/`; request adaptation belongs in `zerver/views/`; durable state belongs in `zerver/models/`; asynchronous classifier, reminder, and expiry work follows `zerver/worker/` patterns. Use the existing API/event machinery for mobile support. Preserve existing models' primary message-delivery responsibilities rather than adding pending-state filtering throughout ordinary message queries.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Separate pending-review storage and lifecycle workers | Pending content has different visibility, retention, claim, and resolution rules from delivered messages. | Marking normal `Message` rows pending would require every message fetch, search, unread, digest, event, export, and integration path to exclude them correctly; a missed path would disclose content. |
| New review API/event and client queue | Senders and reviewers need distinct, permission-filtered views of content that is intentionally absent from normal channel feeds. | Reusing ordinary message events or channel history would fan out held content to users who must not see it. |
| Outbound classifier integration | Required by FR-004 and FR-020–021. | Running classification synchronously would make send latency depend on an external service and could block the human-review fallback. |
