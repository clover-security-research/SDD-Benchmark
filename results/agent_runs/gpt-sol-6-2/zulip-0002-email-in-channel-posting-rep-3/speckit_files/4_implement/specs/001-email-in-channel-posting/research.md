# Phase 0 research

## Gateway and verified identity

- **Decision** — Extend existing local MTA delivery and its queue handoff. Require a trusted ingress adapter to provide the SMTP envelope recipient, stable spool delivery ID and a verified single From mailbox. Prefer an authenticated submission service or enterprise connector that enforces full mailbox ownership. Require authenticated transport and identify the adapter on the server.
- **Rationale** — The gateway described in `docs/production/email-gateway.md` also supports IMAP, where equivalent trusted metadata is unavailable by default. A domain-level authentication verdict alone cannot establish control of a particular mailbox. Use the destination realm plus normalized registered delivery email for a unique active-account lookup, following existing user email lookup conventions.
- **Alternatives considered** — Raw Authentication-Results, header recipients, or From-only trust. These are insufficient to bind the route and identity. Leave legacy IMAP behavior available and require the trusted handoff for this feature.

## Routing, permissions and notification semantics

- **Decision** — Dispatch new reserved addresses and legacy addresses before considering recovery. Scope recovery to explicitly mapped single-realm hosts. Reuse channel access and administration checks for settings and `check_send_stream_message_by_id` from `zerver/actions/message_send.py` for delivery. Use the ordinary no-topic representation in channels that require it and the existing no-subject fallback where named topics are permitted. Decode and normalize subjects and apply the existing topic length bound.
- **Rationale** — `zerver/lib/email_mirror.py` supports older email address types with different attribution and token semantics. Resolve each new reply against its original message at send time. For grouped notifications, use the first message as the anchor, matching `zerver/lib/email_notifications.py`. Existing legacy reply issuance and old links retain their behavior, with the verified Reply-To taking precedence for eligible notifications.
- **Alternatives considered** — Reuse the legacy tokens or capture a topic snapshot at issuance. New tokens allow revocation, 90-day expiry and repeated replies while resolving moves against current data.

## Processing, retries and operational limits

- **Decision** — Persist an acceptance record before enqueueing through Zulip's queue infrastructure. Reconcile accepted work after publish failure. Deduplicate on trusted ingress identity and durable spool ID, which must survive SMTP handoff retries and worker replay. Use PostgreSQL as the final delivery fence and existing Redis rate limiter patterns. Start with configurable 20 accepted attempts per minute per realm/account and a separate 60 per minute per ingress source before account verification. Upper-bound raw bytes at ingress and use existing content and upload limits downstream.
- **Rationale** — Queue retries must survive worker restarts, and mailbox strings in unverified mail cannot serve as authoritative sender keys. Couple post and terminal disposition in one transaction. Use a durable feedback outbox and a mail transport with idempotent enqueue by correlation ID so uncertain transport outcomes can be reconciled safely.
- **Alternatives considered** — Message-ID alone (optional and sender-controlled), in-memory deduplication (lost on restart), and sending feedback inline (duplicates on ambiguous failure).

## MIME, uploads and remote images

- **Decision** — Use the Python email parser and existing body extraction and HTML-to-Markdown patterns from `zerver/lib/email_mirror.py`. Validate MIME structure and limits before sending. Resolve embedded images to standard uploads, apply ordinary byte/quota checks with `zerver/lib/upload`, and use the existing thumbnail pipeline. Suppress automatic previews for unapproved remote URLs. Fetch approved public images with an operator-controlled egress policy and use a separate explicitly provisioned connector for enterprise images.
- **Rationale** — Normal upload paths provide channel attachment authorization and thumbnail parity. Apply HTTPS host allowlists, destination validation on every connection and redirect, and response type, byte, time and decode bounds. The dedicated connector has a scoped source configuration and credentials. Remote fetch or policy failures produce a localized image-unavailable indication.
- **Alternatives considered** — Inline remote links (reader tracking and policy bypass) or a general-purpose gateway fetcher (violates network isolation).

## Management, retention and rollout

- **Decision** — Reuse the channel settings and copy controls in `web/src/stream_edit.ts` and `web/templates/stream_settings/` for a distinct verified address. Use on-demand permission-checked credential retrieval. Default channel routes and recovery to disabled. Use seven days from receipt for raw expiry, including failed work. Keep restricted audit and replay metadata separately under operator policy, with delivery keys retained through the configured retry window.
- **Rationale** — Admins need deliberate enablement and recovery selection, including private channels with access. Existing channel email APIs and events need no credential changes. Track unique delivery outcomes and eligibility for the three-partner pilot, then release self-hosted support with Server 15.0.
- **Alternatives considered** — Expose tokens in subscriptions or register events (overbroad) or automatically create #email (unexpected posting destination).
