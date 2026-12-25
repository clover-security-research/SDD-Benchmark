# Implementation Plan: Message Review

**Feature** `001-message-review` · **Date** 2026-12-24 · **Input** [Message Review specification](spec.md)

## Summary

Hold eligible channel submissions after normal send validation and before publication. A sender can revise or withdraw a held submission. A reviewer can decide the current revision from the queue or an authorized email action. Approval is the sole transition that creates an ordinary Zulip message. Separate storage lets ordinary search, history, digests and unread queries continue to operate on delivered messages.

## Technical Context

| Area | Implementation context |
| --- | --- |
| Languages and dependencies | Repository-pinned Python (project minimum 3.10), Django ORM, PostgreSQL, RabbitMQ queue workers, Tornado event queues, TypeScript, Handlebars and CSS |
| Storage | PostgreSQL for policy, held revisions, leases, outcome and due work. Existing local or S3 upload backend for files and thumbnails |
| Platforms | Zulip Cloud and self-hosted server, web including narrow screens, signed-out mobile browser and the separately released native mobile app |
| Tests | Zulip Django test harness with transaction/concurrency coverage, OpenAPI and event schema checks, Node and browser tests, local and S3 upload suites |
| Bounds | Default 20 pending per sender, 50 decisions per bulk request, cursor-paginated oldest-first queue. Index realm/channel/status/time and delegate lookup. Fetch group rights and summaries in batches |
| Operational targets | 10-second classifier deadline, one 30-second deferred retry for connection/5xx failures. Review leases last 30 idle minutes; expiry at 14 days, rejection material retained for 30 more days |
| Product measures | Partner working-hours median hold-to-approval under 10 minutes and moderator deletion below 1% of approvals through GA. Privacy and single publication are acceptance gates |

## Constitution Check

**Before research.** The repository constitution at `.specify/memory/constitution.md` contains an unratified template with no adopted principles. The applicable repository gates are the supplied AGENTS.md conventions for understanding existing behavior, coherent migrations, independently tested changes, client compatibility and double-entry API documentation.

**After design.** The design passes those planning gates. Policy defaults are additive, publication reuses the existing pipeline, and the contracts define legacy-client behavior, current access checks and competing-decision outcomes. The [validation guide](quickstart.md) maps them to implementation checks. Schema, file access, email authority and cross-subsystem delivery should receive focused maintainer review before deployment. There are no constitution exceptions.

## Project Structure

### Documentation (this feature)

- [Research and design decisions](research.md)
- [Data model and state transitions](data-model.md)
- [Client API and synchronization contract](contracts/client-api.md)
- [Email and classifier interfaces](contracts/email-and-classifier.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

| Area | Integration points |
| --- | --- |
| Domain and migrations | `zerver/models/`, `zerver/migrations/`, `zerver/actions/`, `zerver/lib/attachments.py`, `zerver/lib/upload/` |
| HTTP and events | `zproject/urls.py`, `zerver/views/`, `zerver/lib/events.py`, `zerver/lib/event_schema.py`, `zerver/tornado/` |
| Worker and email | `zerver/worker/`, `zerver/management/commands/`, `confirmation/`, `templates/`, `zerver/lib/outgoing_http.py` |
| Clients | `web/src/`, `web/templates/`, `web/styles/`; share the API and acceptance fixtures with native mobile maintainers |
| Reporting and operations | `analytics/lib/counts.py`, `analytics/views/`, `zproject/default_settings.py`, `puppet/` |
| Verification and docs | `zerver/tests/`, `web/tests/`, `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` |

## Delivery sequence

1. **Policy and private holding (FR-001–006, FR-020).** Add realm-gated models and indexes through additive migrations. Missing settings resolve to review off for every existing channel. Stream permission updates validate policy and groups together and audit old/new values. Offer the opt-in suggestion during open-sign-up realm onboarding for #general. Centralize access checks, including upload, thumbnail, cached media and historical revisions, before enabling holds. At ingress, run posting restrictions first, evaluate policy and exemptions, then reserve sender capacity and save privately. A sender over quota can still make an ordinary permitted send.
2. **Lifecycle and publication (FR-008–012, FR-018).** Introduce one transactional decision action shared by API, bulk, email, classifier and expiry. Lock one item at a time, enforce the current version, rights, lease and deadline, then commit history and outcome together. Failed delivery checks leave the item pending with an actionable error. Trust uses the narrowly scoped decision action even for a reviewer lacking general membership management. Serialize first-use group creation on channel settings and distinguish a name collision from an already configured group. Keep per-item bulk transactions independent.
3. **Web queue, sender feed and client synchronization (FR-004–005, FR-007–010, FR-017).** Integrate separate held-item state with compose local echo and sender feed ordering. Build queue count, oldest-first worklist, ownership, revision-aware decisions, hand-off note and history. Support optional restore to compose on withdrawal. Coordinate initial state, permission-change invalidation and terminal events with the API feature level. Update channel settings, reviewer notification preferences, translations and help for both roles. Deliver mobile parity against the same contract.
4. **Alerts, reminders, email and classifier (FR-006, FR-013–016).** Queue generic attention alerts at hold time and deduplicate against final delivery. Add durable, permission-checked reviewer notifications throttled separately by transport, one offline sender reminder, signed-out decision pages and bounded, version-aware classifier jobs. Keep pending work actionable for human reviewers during provider outages. Exercise due-time and permission changes using controlled clocks.
5. **Reporting and release (FR-019–020, SC-001–005).** Report daily held volume by submission day and outcomes by decision day. Show median resolved duration, approval/rejection counts and ratio, and email/classifier shares of decisions; label withdrawals separately and count expirations as rejections. Return an unavailable ratio for a zero denominator. For partners, filter submission instants using declared local schedules and track subsequent moderator deletions through the GA cutoff.

The specification targets gated server hold on 2026-12-15, web queue on 2027-01-12, staging email/classification on 2027-01-26, partner access behind `message_review` on 2027-02-01, native mobile on 2027-02-22, Cloud and Server beta availability on 2027-03-08, and GA on 2027-05-17. These are target dates. Verify the effective release version against the checkout when generating the API changelog. At beta, human review needs no external service. Keep channel policies off until explicitly enabled. For rollback, suspend new holds and classifier dispatch while keeping pending items private and available for human completion, expiry and purge.
