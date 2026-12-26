# Implementation Plan: Email-In Channel Posting

**Spec Kit branch** `001-email-in-channel-posting` · **Checkout** detached HEAD · **Date** 2026-12-26 · [Feature specification](spec.md)

## Summary

Deliver mail as the verified sender through Zulip's normal channel-message pipeline. New channel addresses identify a realm and channel. Recipient-specific reply addresses follow an existing message. Persist each delivery before asynchronous conversion and make posting and recording its outcome a single database transaction.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Existing Linux Zulip server, Python (project minimum 3.10), Django 5.2, TypeScript and Handlebars web settings |
| Services | PostgreSQL for routing, delivery and outcomes, RabbitMQ workers, Redis-backed rate limiting, configured Zulip file storage and thumbnail workers |
| Dependencies | Existing SMTP gateway, authenticated mailbox-attesting ingress, Python email parser, Zulip HTML-to-Markdown conversion, restricted outgoing HTTP proxy |
| Scope | Cloud pilot for Acme Freight, Helioscale and Larksfield Capital, followed by self-hosted Server 15.0 |
| Performance | Acknowledge after durable intake. Isolate bounded concurrent image imports from send workers. Measure receipt age, pending work, timeouts and final posting latency by realm. |
| Verification | Django backend and API/event tests, node web tests, manual settings and real mail-client walkthroughs. See [quickstart](quickstart.md). |

## Constitution Check

**Before research:** The project constitution under `.specify/memory/constitution.md` is an unratified template. It adds no enforceable principles. Apply the repository's contribution rules for compatibility, test coverage, migrations, API documentation and accessible UI. The feature needs schema changes and a new trust boundary. Record the design assumptions for maintainer review before implementation.

**After design:** The design fits the existing server, queue, upload and web stacks. Schema additions default to disabled, existing API semantics remain available, and the validation guide covers the enabled and disabled paths. Design gates pass. Operational rollout depends on provisioning authenticated ingress and restricted egress and verifying those boundaries for each pilot realm.

## Project Structure

| Repository location | Planned change |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zproject/` | Add routing, policy and receipt records, default-off settings and URL wiring. Use additive migrations and lazy address provisioning. |
| `zerver/lib/email_mirror_server.py`, `zerver/lib/email_mirror_helpers.py`, `zerver/lib/email_mirror.py` | Classify envelope routes and dispatch the new pipeline. Keep legacy address behavior including postmaster and DM replies. |
| `zerver/worker/`, `zerver/management/commands/`, `puppet/` | Configure queue consumers, restricted media egress, periodic retry and raw-data cleanup. |
| `zerver/lib/email_notifications.py`, `zerver/lib/message.py`, `zerver/actions/message_send.py` | Issue reply bindings at notification composition. Resolve and lock the reference at final send and post using normal checks. |
| `zerver/lib/markdown/`, `zerver/lib/upload/`, `zerver/lib/outgoing_http.py` | Convert the selected MIME representation, stage ordinary uploads and apply egress policy. |
| `zerver/views/streams.py`, `zerver/actions/`, `zerver/openapi/zulip.yaml`, `api_docs/` | Add the settings interface, documented errors and events. Follow the repository's double-entry API changelog process. |
| `web/src/stream_edit.ts`, `web/templates/stream_settings/` | Display status, copy address and authorized administrative controls alongside the existing email integration. |
| `zerver/tests/`, `web/tests/`, `docs/production/email-gateway.md`, `starlight_help/src/content/docs/` | Cover transport, permissions, MIME, concurrency, settings and compatibility. Update the gateway guide, message-a-channel-by-email and using-zulip-via-email. |

## Delivery design

1. **Route and accept (FR-001–006, FR-011).** Apply the [interface contract](contracts/email-in.md) to the actual envelope. Keep legacy handlers for valid legacy destinations. On enrolled hosts, defer new-route decisions requiring identity until DATA. Resolve the realm before looking up its active account by delivery email. Check original and current channel enablement for replies after moves.
2. **Process once (FR-007–009, FR-012).** Persist the receipt and private raw object, publish work after commit, and recover pending receipts after worker or publisher failure. Deduplicate before charging the sender limit. Prepare the body and files outside message locks. Bounded media jobs with deadlines allow text-only mail to progress independently.
3. **Post or report (FR-004, FR-010–013).** Re-read policy and permissions after media work. Lock the receipt, referenced message and affected channel settings in consistent order. Call the normal checked send with the realm, matched user, stream ID and resolved topic. Commit the message ID and final disposition together. Enqueue permitted feedback through a durable uniquely keyed outbound job. Sweep expired raw MIME, including terminal failures.
4. **Roll out (FR-014).** Deploy schema and workers first. Enable the switch only with a configured host-to-realm mapping and tested ingress trust. Enroll the three named partners individually. Administrators enable channels explicitly. Disabling the switch stops new-format sends including queued work and restores legacy notification generation. Keep new-format addresses reserved on rollback. Retain schema while old workers drain.
5. **Measure pilot acceptance.** For the first pilot month count distinct eligible receipts, including outstanding and failed deliveries. Exclude duplicate attempts, policy rejections and misaddressed mail. Reconcile receipt-to-message IDs and expected author/channel/topic against the event-time reference in the pilot sample. Target at least 98% correct exactly-once posts. Require all three partners to post, all evidence fixtures to match in-app bytes/access, and each representative mail-client workflow to succeed before self-hosted release.

## Design artifacts

[Research decisions](research.md) · [Data model and transaction boundaries](data-model.md) · [Interface contract](contracts/email-in.md) · [Validation guide](quickstart.md)
