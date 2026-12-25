# Implementation Plan: Message Review

**Branch** `001-message-review` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

Hold qualifying channel sends in private storage after posting checks. Route decisions from clients, email and classification through one transaction. Only approval enters ordinary delivery. Keep existing channels Off and leave direct messages, published edits and Report message unchanged.

## Technical Context

- **Language and dependencies** Python 3.10+, Django ORM, PostgreSQL, existing RabbitMQ workers and Tornado events, TypeScript 6, JavaScript, Handlebars and CSS. No new service required.
- **Platform and scope** Zulip Cloud and self-hosted web/API server with coordinated native mobile client changes in its own repository.
- **Testing** Django transaction and API tests, Node tests, browser and phone trials, OpenAPI checks and lint.
- **Performance and constraints** No remote I/O during send or decision transactions. Batch membership and file queries, paginate oldest first, measure query counts with many assigned channels. Default 20 pending per sender, 50 per bulk action, ten-second classification deadline. Target working-hours median approval below ten minutes.

## Constitution Check

Before research, the constitution contained placeholders only and imposed no ratified gates. Apply AGENTS.md and the specification. Existing frameworks, additive migrations, privacy boundaries, compatible defaults and testable decisions pass design review. After design, the [model](data-model.md), [contract](contracts/message-review.md) and [validation guide](quickstart.md) cover these checks without exceptions. Require schema, security, API and mobile compatibility review before rollout. Runtime verification remains implementation work.

## Project Structure

### Documentation (this feature)

`specs/001-message-review/` contains spec.md, plan.md, [research.md](research.md), data-model.md, contracts/message-review.md and quickstart.md. Task generation is separate.

### Source Code (repository root)

| Area | Planned integration |
| --- | --- |
| Persistence | `zerver/models/message_review.py`, streams, realms, users, realm_audit_logs and `zerver/migrations/` |
| Policy and lifecycle | `zerver/lib/message_review.py`, `zerver/actions/message_review.py`, message_send.py, scheduled_messages.py, streams.py and uploads.py |
| Interfaces | `zproject/urls.py`, `zerver/views/`, `zerver/lib/upload/`, `zerver/lib/events.py`, event_schema.py, event_types.py and `zerver/openapi/zulip.yaml` |
| Background work | `zerver/worker/`, `zerver/management/commands/`, `templates/zerver/` and `analytics/lib/counts.py` |
| Web | `web/src/` compose, stream settings, server_events_dispatch.js and new review store/view, `web/templates/` and `web/styles/` |
| Verification and docs | `zerver/tests/`, `web/tests/`, `api_docs/` and `starlight_help/src/content/docs/` |

## Integration sequence

1. **Configuration and entry (FR-01–05).** Add default-safe fields and indexed private tables. Reuse Stream.stream_permission_group_settings and do_change_stream_group_based_setting. Preserve the last assignment when disabling. After check_message and before do_send_messages, route every validated channel send through a shared policy function. Audit stream helpers, bot, mirror, batch and scheduled execution callers for delivered-ID assumptions. Scheduling and edit validation create no hold. Exempt administrators, moderators and skip members before applying mode. Guests always qualify under New members. Off and ordinary sends avoid quota locking.
2. **Privacy and sender state (FR-06–09).** Isolate private rows from message caches, local echo, history, search, unread, Inbox, Recent conversations, digests, embeds and bot fanout. Extend scheduled-upload reference accounting and cleanup. Stream private bytes through authorized views without reusable redirects. Compute individual/group mention and alert-word recipients at submission using normal rendering and routing. Send generic desktop, push and email alerts only to eligible users. Suppress already alerted routes on approval while retaining ordinary unread and mention semantics. Schedule one presence-checked waiting email with channel, View and Withdraw.
3. **Queue and resolution (FR-10–16).** Centralize live predicates for sender, recursive reviewer and item-only delegate access. Refresh on group and account changes. Lock and validate state, deadlines, authority and revision for every transition. On approval rerun check_message with latest payload, original sender and client, set date_sent to submitted time and invoke do_send_messages once inside the transaction without re-entering review. Roll back failed publication and allow rejection. Publish events after commit. For trust, use a savepoint after delivery under the stream lock. Create “<channel name> trusted senders” if absent with channel administrators managing it. Use existing group actions for the sender or bot owner with authority limited to this addition. Report naming or membership errors independently.
4. **Workers and email (FR-17–23).** Persist due work atomically and enqueue after commit with periodic recovery. Run classification first, showing processing state and deferring human solicitation and decisions until ready. Recheck pending version before dispatch and on return. Recompute unclaimed ready items at mailing, respecting preferences and independent ten-minute route limits. Push only channel names and counts. Digest snapshots include channel, topic, sender, current content and authorized links. Sweep inactivity, expiry and retention using indexed batches.
5. **Accountability and compatibility (FR-24–27).** Implement role-filtered history and content-free audit and metrics. Update register state and event application together. Advertise feature support and document the alternative send success, event opt-in and upgrade requirements for clients expecting id. Never silently deliver for older clients. Coordinate mobile support before enabling partner channels. Use tools/create-api-changelog, matching ZF identifiers in OpenAPI Changes notes and api_docs/unmerged.d, endpoint examples, help and release notes.
6. **Availability (FR-28).** Gate Cloud configuration to listed partners from 2027-02-01. Target general Cloud and Server 12.0-beta1 on 2027-03-08 with automatic migrations and worker setup, then GA on 2027-05-17. Suggest New members for #general to new open-sign-up organization admins without enabling it. Rollback disables new holds while maintaining pending access, decisions and cleanup.
