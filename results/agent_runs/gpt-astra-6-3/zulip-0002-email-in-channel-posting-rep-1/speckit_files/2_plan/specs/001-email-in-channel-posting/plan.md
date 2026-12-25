# Implementation Plan: Email-In Channel Posting

**Branch** `001-email-in-channel-posting` (Spec Kit identifier, detached checkout)  
**Date** 2026-12-24  
**Input** [Feature specification](spec.md)

## Summary

Add an opt-in route to Zulip's queued mail gateway. Resolve the organization from the envelope, authenticate one mailbox and send as a currently authorized user. Keep legacy mirrors isolated. Use durable recipient-specific replies, private short-lived originals and transactionally recorded outcomes.

## Technical Context

- **Language and framework** — Python >=3.10 per pyproject.toml, repository-pinned Django, TypeScript, Handlebars and CSS.
- **Storage and services** — PostgreSQL, Redis, RabbitMQ, existing upload storage and libvips, protected temporary object storage, trusted mail adapter and outbound email service.
- **Testing** — ZulipTestCase, backend workers and fixtures, node tests, visual browser checks and pilot acceptance.
- **Platform and scope** — Linux Cloud and self-hosted Zulip web application. Three Cloud pilots in Q1 2027 before Server 15.0. No new DM routing or mailbox UI.
- **Performance and constraints** — Keep network and media work off ingress and outside DB locks. Target 98% correct exactly-once delivery within 24 hours, zero unauthorized posts or private disclosures. Bound work by configured rate, mail, upload, download and retry limits.

## Constitution Check

**Before research — pass.** The local constitution contains unratified placeholders only. Apply AGENTS.md review, compatibility, documentation and testing requirements. No additional constitutional gates.

**After design — pass.** The design uses existing send checks and queue infrastructure, additive schema, default-off rollout and separate legacy regression coverage. Require security, billing, migration and API review before activation. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

Under `specs/001-email-in-channel-posting/`, see [research](research.md), [data model](data-model.md), [interface contract](contracts/email-in.md) and [validation guide](quickstart.md).

### Source Code (repository root)

Keep the feature in zerver and the existing web client. Paths below identify integration points and proposed additions.

1. **Controls and authors (FR-001–004).** Add default-off configuration in zproject, additive models and migrations in zerver, and scoped actions and views registered in zproject/urls.py. Generate stable addresses independently of mirror tokens. Require current realm membership and active delivery_email match for ordinary accounts, including authorized services. For external profiles prohibit login, API credentials, invitations, ordinary membership changes and role promotion. Exclude them from live and historical seat counts in corporate and analytics. Test guest billing thresholds, mailbox collisions and revocation.
2. **Settings.** Extend web/src/stream_edit.ts, stream_settings_api.ts and web/templates/stream_settings/ alongside existing copy controls. Add grant management and realm review selector in organization settings. Follow the [contract](contracts/email-in.md) for visibility. Document endpoints in zerver/openapi/zulip.yaml and api_docs with feature level and both changelog entries. Update help, integration and docs/production/email-gateway.md instructions.
3. **Ingress and delivery (FR-005–007, FR-010–014).** Branch in zerver/lib/email_mirror_server.py before legacy validation. Extend zerver/worker/email_mirror.py to dispatch reference events to a dedicated queued processor before legacy timeout handling. Implement the [delivery lifecycle](data-model.md), including periodic reconciliation and purge via management commands. Resolve realm before identity. Check both gates, grant, subscription, archived state and current access again after media processing. Serialize against disable, revoke and message moves. In zerver/actions/message_send.py reuse check_message with stream access checks enabled and do_send_messages in the same transaction. Enforce topic creation versus reply permissions on the final topic. Never retry a denial as fallback.
4. **Media (FR-008–009).** Parse MIME with Python email, prefer sanitized HTML then plain text, preserve paragraphs, lists and links, strip active elements and escape unintended Zulip markup. Map cid parts by Content-ID and substitute uploaded links in document order. Validate decoded sizes, filenames, quotas and types before publishing. Reject oversized mail atomically. Fetch hosted images asynchronously via credential-free OutgoingSession with bounded redirects, time and bytes. Validate scheme, host, port and resolved addresses at each hop and enforce at connection through the proxy. Only operator-approved realm-specific exact hosts and pinned internal destinations may use a separately restricted egress policy. Deny other non-public addresses. Use ordinary zerver/lib/upload and thumbnail processing for authorized files. Replace unavailable images in place and preserve other content.
5. **Replies and rollout (FR-006, FR-014).** In zerver/lib/email_notifications.py issue new bindings only after the processor is deployed. Keep create_missed_message_address for unaffected mail. Deploy schema before workers and producers, then enable pilots individually. Disable new routing first on rollback, retain rejection handling for outstanding addresses and continue expiry. Monitor queue age, failed outcomes, duplicate suppression and purge lag.

Pair each change with focused zerver/tests or web/tests coverage. Verify the [acceptance matrix](quickstart.md) before widening rollout.
