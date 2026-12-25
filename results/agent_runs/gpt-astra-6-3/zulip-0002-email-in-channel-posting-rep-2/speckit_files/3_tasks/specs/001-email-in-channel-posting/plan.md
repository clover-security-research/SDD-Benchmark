# Implementation Plan: Email-In Channel Posting

**Branch** `001-email-in-channel-posting` (feature identifier, detached checkout) | **Date** 2026-12-25 | **Spec** [Email-In Channel Posting](spec.md)

## Summary

Add opt-in channel posting to Zulip’s existing email gateway. Trusted routing selects the organization. A verified mailbox identifies the author, and current Zulip permissions decide delivery. Keep routing, notification references and delivery outcomes independent of the seven-day raw mail window.

## Technical Context

- **Language/version** Python 3.10+ per pyproject.toml, TypeScript 6, Handlebars and Markdown.
- **Primary dependencies** Existing Django ORM, Python email parser, Zulip Markdown renderer, RabbitMQ workers, Redis rate limiter and outbound mail queue.
- **Storage** PostgreSQL, private raw mail storage and existing local or object-backed Zulip uploads.
- **Testing** Django backend suites, Node tests, browser checks and controlled relay fixtures in [quickstart](quickstart.md).
- **Target platform and project type** Zulip Linux server and web client, Cloud pilot Q1 2027 followed by Server 15.0.
- **Performance and scale** Index route and receipt lookups, bound MIME and network work, enqueue IDs only and keep image fetches off the posting path. Measure 98% correct exactly-once delivery across eligible pilot mail over 30 days.
- **Constraints** Default off, no seatless posting, no new DM behavior or notification schedule, no raw content in logs. Require trusted relay integration and operator review of network, retention and migration settings before rollout.

## Constitution Check

**Before Phase 0 — pass.** The constitution in `.specify/memory/constitution.md` contains only template placeholders. No ratified gates apply. Use the feature requirements and Zulip contribution rules for scope, permission reuse, tests and documentation.

**After Phase 1 — pass.** [Research](research.md) resolves integration choices. The [model](data-model.md) and [contracts](contracts/email-in.md) separate trusted inputs, public settings and restricted data. Validation covers isolation, retries, rollback and pilot measurements. No constitutional exceptions or unresolved design questions.

## Project Structure

### Documentation (this feature)

`specs/001-email-in-channel-posting/` contains spec.md, plan.md, research.md, data-model.md, contracts/email-in.md and quickstart.md.

### Source code (repository root)

| Area | Existing integration points and proposed changes |
| --- | --- |
| Configuration and persistence | Add defaults in zproject/default_settings.py, models under zerver/models/ and additive migrations under zerver/migrations/. Add operator configuration and cleanup commands under zerver/management/commands/. |
| Gateway | Extend zerver/lib/email_mirror_server.py and zerver/worker/email_mirror.py. Isolate new policy in zerver/lib/email_in.py. Share pure helpers from zerver/lib/email_mirror.py. |
| Publishing | Reuse zerver/actions/message_send.py, zerver/lib/upload/ and zerver/worker/thumbnail.py. Add an independent remote image worker under zerver/worker/. |
| Notifications | Branch at Reply-To creation in zerver/lib/email_notifications.py. Audit other channel notification builders for the same selection rule. |
| Management | Register routes in zproject/urls.py with views in zerver/views/streams.py. Extend web/src/stream_edit.ts and web/templates/stream_settings/ with a translated manager panel. |
| Documentation and tests | Update zerver/openapi/zulip.yaml, API changelog and feature level, api_docs/, docs/production/email-gateway.md and starlight_help/src/content/docs/message-a-channel-by-email.mdx. Cover zerver/tests/ and web/tests/. |

### Implementation sequence

1. **Foundation and P1 controls (FR-001–005, 014–016).** Deploy additive schema and disabled settings first. Backfill routes in batches and provision on channel creation. Implement management, trusted intake, audit, expiry and rate accounting before accepting traffic. Recheck manager rights server-side on each request.
2. **P1 publication (FR-004–006, 009–010).** Resolve a unique active account by normalized delivery_email within the trusted realm. Reuse strip_from_subject, ordinary topic validation and empty-topic policy. Preflight channel access, new-topic rights, rendered message length, upload policy, per-file limits and aggregate quota. Stage files privately. Lock delivery and route, reload author and destination, then use check_send_stream_message_by_id with the actual author and gateway client. Commit its message ID and success event together. Clean up unused uploads on any failure.
3. **P2 conversations and media (FR-007–011).** Issue persistent references for eligible channel mail. At delivery lock and reload the referenced message, check history access and derive its live destination before final authorization. Render one sanitized alternative, preferring usable HTML converted to Markdown with plain text fallback. Preserve structure, remove active content, resolve scoped CID parts once and append remaining files. Permit file-only posts. Use inert placeholders for remote images. After commit fetch through restricted egress, validate and upload as the sender, then replace only matching placeholders through normal message editing and thumbnail processing. Skip stale edits, moves, deletion or lost rights.
4. **P3 recovery (FR-012–016).** Apply the same publishing path to eligible unknown aliases. Add feedback dispatch, suppression, restricted operator inspection and outcome reports. Include tests and applicable docs with each change. Complete all stages before enabling a realm.

### Rollout and rollback

Exercise both flag states in staging. Deploy compatible workers before routing traffic. Confirm trusted relay, purge schedule and sender limits for Acme Freight, Helioscale and Larksfield Capital. Communicate legacy address retirement. Monitor backlog, retries, suppressions and orphan cleanup. On disclosure or misattribution disable the new host and flag, reject queued new-format work safely, preserve audit and purge jobs, and restore legacy routing without replaying new mail through it.

## Complexity Tracking

No gate violations.
