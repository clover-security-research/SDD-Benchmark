# Implementation Plan: Email-In Channel Posting

**Feature** `001-email-in-channel-posting` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Deliver channel email as the active Zulip account controlling the From mailbox. Bind the receiving host, channel address and notification reply address to a single organization. Make the final send through Zulip’s normal channel authorization and message transaction. Preserve existing mirror addresses, direct-message replies and notification selection during selective rollout.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Existing Linux Zulip server, Python (project minimum 3.10), Django 5.2, TypeScript and Handlebars web app. |
| Dependencies | Python email parser, existing quotation stripping and HTML-to-Markdown conversion, RabbitMQ work queues, Redis rate limiting, Zulip upload backend, libvips thumbnail worker, outbound HTTP proxy. |
| Storage | PostgreSQL for routing, settings, delivery outcomes and idempotency. Restricted temporary raw-mail storage, separate from message attachments on the configured local or S3 backend. |
| Testing | Django integration and concurrency tests, node tests, browser verification of settings, queued delivery against a test gateway and capture mailbox. See [validation guide](quickstart.md). |
| Performance and scope | Three Cloud design partners in the first month, then opt-in for Server 15.0. At least 98% of eligible distinct submissions posted exactly once in the intended location. Keep network retrieval and thumbnail generation outside the posting transaction. |
| Constraints | Recheck site, realm and channel gates at delivery. Preserve mailbox privacy, tenant boundaries, upload access, policy changes while queued and seven-day default raw retention. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no operative principles. Apply the repository contribution rules and the specification as the review criteria. Post-design review passes for planning scope. The design reuses the production queue, checked message send, uploads and events. Additive migrations, access-control review, API double-entry changelog, help updates and regression tests belong with the implementation that introduces each change. No exception to a ratified principle is required.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `zerver/lib/email_mirror*.py`, `zerver/management/commands/`, `zerver/worker/email_mirror.py` | Trusted receipt, separate address namespace, queued routing, processing and retention operations. |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/` | Realm and channel configuration, credential lifecycle, submission ledger, transactional send and outcome. |
| `zerver/lib/email_notifications.py`, `zerver/worker/missedmessage_emails.py` | Create channel Reply-To for the notification’s invited reply context. |
| `zerver/lib/markdown/`, `zerver/lib/upload/`, `zerver/lib/outgoing_http.py`, `zerver/worker/thumbnail.py` | Convert MIME content, claim uploaded files and asynchronously prepare authorized previews. |
| `zerver/views/`, `zerver/openapi/zulip.yaml`, `web/src/`, `web/templates/` | Channel administration and address retrieval, organization settings, API and event contracts. |
| `zerver/tests/`, `web/tests/`, `docs/production/email-gateway.md`, `starlight_help/src/content/docs/message-a-channel-by-email.mdx` | Integration and UI coverage, deployment instructions, mailbox verification and sender-facing guidance. |

### Design documents

[Research decisions](research.md) · [Data model](data-model.md) · [Delivery contract](contracts/email-in.md) · [Settings contract](contracts/settings.md) · [Quickstart and acceptance checks](quickstart.md)

## Delivery design

1. **Introduce disabled-by-default configuration and durable routing.** Deploy additive schema before producers. Existing channels and organizations remain inactive until selected. Scope the catch-all and authorized image sources to the receiving realm. Reserve both new address prefixes before considering a mailbox unknown. Give legacy formats an explicit dispatch path.
2. **Persist before acknowledging ingress.** The trusted adapter records envelope, verification result and stable submission identity, retains raw bytes under restricted access, and enqueues a reference on the existing queue. Recover committed pending records if broker publication fails. Deduplicate retries before charging the per-sender budget. Distinguish a rejected message from a transient storage or worker failure.
3. **Resolve and authorize at send time.** Resolve exactly one realm-local active account, using its delivery mailbox. For new mail, decode the subject and pass it through the same topic policies as compose. For replies, resolve the recipient-bound token and read the referenced message’s current channel and topic. Coordinate with message moves, channel disablement and concurrent deliveries so ordering is determined by committed database state. Use `check_send_stream_message_by_id` as the actual user. Commit the message ID and delivery disposition together. Only an unrecognized mailbox may enter the catch-all path.
4. **Prepare a complete body and files.** Walk the MIME structure with attachment disposition and multipart/related scope. Select one supported body, preferring HTML when it preserves inline structure, strip quotations and convert via `convert_html_to_markdown`. Resolve CID references within their related part, preserving author order. Decode each required file once, validate all sizes and quota before sending, then use `upload_message_attachment` under the resolved account. Claim through ordinary message links. Clean staged, unclaimed uploads after failures and retries. Reject oversize submissions as a unit.
5. **Complete images outside the send path.** Preserve each remote image position with descriptive fallback text and a submission-owned slot. Fetch only a resource covered by a realm-approved channel-sharing policy through bounded HTTPS egress. An enterprise source must expose an explicitly shareable collection via a configured connector with scoped credentials. Revalidate redirects and source authorization, cap decoded dimensions and bytes, and handle unavailable or unauthorized media as a terminal placeholder. Feed successful files through ordinary attachment claims, access checks and thumbnails. Provide a deferred-only option for this upload path because existing uploads can thumbnail small files synchronously. Lock and re-read the posted message before resolving a slot, preserve user edits, and discard the result if the slot vanished or its destination is no longer authorized. Retry by slot ID without inserting another file or message.
6. **Expose controls and feedback.** Show the address and administrative enable switch through the existing channel settings surface. Publish setting changes through ordinary events, keeping routing secrets out of bulk subscription data. Add per-notification replies for channel mail in participating realms. Send a bounded, sanitized failure or catch-all notice only to a verified sender. Suppress automatic loops. Record feedback separately so a mailer retry cannot duplicate a post. Provide a staff-only Django management command to filter by time, mailbox, account or destination and show the outcome and feedback state. Restrict raw-mail retrieval to separately authorized troubleshooting staff.
7. **Operate the pilot.** Install consumers and cleanup before enabling producers. Validate each partner’s host, verification adapter, catch-all membership and enterprise sharing policy. Enable the site gate, enroll the three realms, then enable individual channels. Compare eligible distinct receipts against correctly attributed posts, including processing failures in the denominator. Count rejections and catch-all separately. Disable rollout at the site or realm gate to stop queued sends while preserving operator records. Validate legacy and DM behavior before offering the documented self-hosted configuration.

## Complexity Tracking

No constitution exceptions. The durable receipt and reply mapping cover independent lifetimes. Expiring raw mail after seven days must preserve deduplication and older notification replies.
