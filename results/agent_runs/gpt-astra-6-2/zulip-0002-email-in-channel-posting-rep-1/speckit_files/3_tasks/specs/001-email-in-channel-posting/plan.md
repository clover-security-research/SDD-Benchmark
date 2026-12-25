# Implementation Plan: Email-In Channel Posting

**Feature** `001-email-in-channel-posting` · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add participant-authored email posting on organization-specific gateway hosts. A trusted relay attests the sender mailbox. A durable receipt follows each delivery through MIME import, permission checks, ordinary message send and feedback. Existing channel integrations and notification reply addresses continue through their existing handlers.

## Technical context

Use the checkout's Python (project minimum 3.10), Django ORM, PostgreSQL, RabbitMQ workers, Zulip upload storage and thumbnail service. Extend the TypeScript/Handlebars channel settings UI. Deploy on the existing Linux Cloud and self-hosted server stack. Use the Django backend suite, node suite and visual tests. Scope the Cloud Q1 2027 pilot to three independently enabled realms before Server 15.0. Track the specification's 98% delivery and 100% file acceptance targets. Keep network I/O outside the message transaction and queue only receipt identifiers.

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no operative gates. Apply the repository's review, migration, API documentation and testing conventions. After design, all changes fit existing app and worker boundaries. Additive migrations, disabled defaults, separate legacy routing, explicit permissions and validation below address the repository gates at design time. Implementation requires migration review and security review of the intake trust boundary and image egress.

## Project structure

| Area | Integration points and intended changes |
|---|---|
| Deployment and persistence | `zproject/` settings and URL routing, `zerver/models/`, `zerver/migrations/`. Add disabled-by-default settings, realm routing and receipt tables. No legacy token backfill. |
| Intake and delivery | Extend `zerver/lib/email_mirror_server.py` dispatch and add a new handler alongside `zerver/lib/email_mirror.py`. Use `zerver/worker/` for durable processing and scheduled reconciliation. Preserve old queue event decoding across rolling deploys. |
| Send and import | Use `zerver/actions/message_send.py`, `zerver/lib/markdown/from_html.py`, `zerver/lib/upload/` and `zerver/worker/thumbnail.py`. Keep import bookkeeping in the inbound handler. |
| Outbound mail | Centralize Reply-To selection for channel-message notification producers in `zerver/lib/email_notifications.py`. Retain original addressing for DMs, ineligible channels and notifications without a unique reply context. |
| Settings | Extend `zerver/views/streams.py`, channel actions/events, initial state, `web/src/stream_edit.ts` and `web/templates/stream_settings/`. Expose enablement via normal channel update and offer a separate copy control. |
| Documentation and tests | Update `zerver/openapi/zulip.yaml`, paired `api_docs/unmerged.d/` entry, `docs/production/email-gateway.md` and `starlight_help/src/content/docs/message-a-channel-by-email.mdx`. Cover backend, node and visual behavior in existing suites. |

## Delivery sequence

1. Land additive schema, relay configuration, capacity limits and receipt retention. Provision distinct hosts, private raw storage and egress policy before enabling any realm.
2. Implement direct delivery and recovery with one authorization and idempotency path. Implement HTML/file import and verified failure feedback there. Exercise worker interruption before and after message commit.
3. Integrate notification reply creation and settings/API discovery with the same rollout gates. Release server support before enabling the web controls. Review translations, keyboard interaction, narrow layouts and both themes.
4. Enable one pilot realm at a time. Reconcile outcomes against [validation criteria](quickstart.md) before expanding. Withdraw a realm or the deployment switch to stop queued and future posts. Keep receipt inspection, cleanup and legacy workers running during rollback.

## Design artifacts

[Research decisions](research.md) · [Data model and lifecycle](data-model.md) · [Interface contracts](contracts/email-in.md) · [Validation guide](quickstart.md)
