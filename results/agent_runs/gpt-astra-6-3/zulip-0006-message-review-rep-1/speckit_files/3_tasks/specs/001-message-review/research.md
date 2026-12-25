# Phase 0 — Message review decisions

## Publication boundary and client compatibility

**Decision.** Split validated submission from delivery in `zerver/actions/message_send.py`. Route user-originated channel sends, including bots, integrations and scheduled execution, through a common policy check between `check_message` and `do_send_messages`. Inventory direct callers and preserve explicit internal system notices. Keep approved delivery private to the resolution action. Use an explicit send capability for clients expecting a union response.

**Rationale.** Delivery creates Message rows and claims uploads. As described in `docs/subsystems/sending-messages.md`, message lists and downstream consumers already assume visibility. Web compose also passes the returned ID to local echo reconciliation.

**Alternatives considered.** A hidden Message flag requires every consumer to filter. A substitute numeric ID could target an unrelated message. An unsupported interactive client gets an upgrade error before a required hold, while server-side jobs can track holds directly.

## Authority and storage

**Decision.** Resolve live groups through the Stream permission machinery and `zerver/lib/user_groups.py`. Use the age calculation in `zerver/models/users.py` with Realm.waiting_period_threshold. Serialize quota checks on the sender and decisions on the hold in PostgreSQL. Reserve private uploads with explicit relations.

**Rationale.** Group membership, including nested groups, can change during a claim. Attachment access and unclaimed cleanup have independent paths in `zerver/lib/attachments.py` and `zerver/actions/uploads.py`.

**Alternatives considered.** Cached role snapshots and long-lived object URLs outlast delegation. Copying a link to a previously shared upload cannot undo existing access. Preserve its independent permissions and require existing sender access before reuse.

## Sync and notifications

**Decision.** Follow `zerver/actions/scheduled_messages.py` for targeted on-commit events. Send invalidations and fetch authorized detail. Persist delivery keys for generic alerts and reminder schedules. Use an opaque channel-level conversation link that opens ordinary history without a topic in the URL.

**Rationale.** Registration and replay in `zerver/lib/events.py` must converge even when eligibility changes. A message-specific link has no destination before publication.

**Alternatives considered.** Channel broadcasts expose private metadata. Replaying ordinary mention notifications duplicates alerts. Preserve ordinary publication notifications for recipients and transports that received no corresponding alert.

## Email interaction

**Decision.** Use separate revocable bearer grants. One tap opens a signed-out mobile page with the chosen action selected. Require an explicit user gesture to POST the decision. Show updated content and require fresh confirmation after edits.

**Rationale.** Mail scanners follow GET links. A literal state change on the first link visit cannot reliably distinguish a preview from a person. Possession proves access to the email link only, so forwarding conveys its narrow authority.

**Alternatives considered.** Automatic JavaScript submission also risks preview decisions. Mandatory login defeats the phone workflow.

## External classification

**Decision.** Use RabbitMQ workers and `zerver/lib/outgoing_http.py` OutgoingSession with automatic retries disabled. Apply a total deadline including response reads. Use deployment-approved proxy destinations for internal services on self-hosted installations. Realm admins authorize endpoints, channel admins choose only authorized services. Keep default installations functional without a service.

**Rationale.** OutgoingSession uses the configured proxy and its role alone does not enforce destination restrictions. An explicit delayed retry preserves the specified timing and permits rechecking state.

**Alternatives considered.** Synchronous calls delay sends. Arbitrary internal URLs or bypassing the proxy would extend channel settings authority to server network access.
