# Phase 0 research

## Authentication and coverage

**Decision.** Dispatch a distinct opaque token format in `zerver/decorator.py` at
`access_user_by_api_key`, retaining `validate_api_key` identity, realm and active
checks. Carry immutable credential context on RequestNotes. Inventory direct
key lookups and format checks, including webhook and upload adapters.

**Rationale.** `zerver/lib/utils.py` currently recognizes 32 alphanumeric characters.
A distinct prefix prevents ambiguity. Keep the email, key and site fields from
`api_docs/api-keys.md`. Exercise clients with length assumptions before release.

**Alternatives considered.** Changing UserProfile.api_key or attaching grants
to cached users would couple independent callers. HTTP verbs cannot distinguish
a search from a send or a move from a simple edit.

## Resource boundaries

**Decision.** Apply a server-owned narrow before pagination and matching,
plus object checks inside actions. Bind event queues to credential and generation.
Filter initial state and registration replay in `zerver/lib/events.py`. Persist
the binding on ClientDescriptor in `zerver/tornado/event_queue.py` and check it
in access_client_descriptor. Revalidate at fetch_events and finish_current_handler.

**Rationale.** Client filters are optional and a waiting poll may outlive access.
Batch current permission reads off the Tornado loop. Reject stale results on
invalidation and fail closed on lookup errors.

**Alternatives considered.** Enqueue-only checks leave queued data exposed.
Long-lived storage redirects bypass subsequent checks, so proxy scoped downloads.

## Consent and secrets

**Decision.** Use PostgreSQL row locks, versioned proposals and a single
transactional disclosure. Generate a connection secret only at first claim.
Use established authenticated encryption with a deployment-managed key ring
for signing keys and temporary retry payloads.

**Rationale.** Approval can reserve capacity without storing a recoverable API
key. Retries must deliver the same replacement. Keep key IDs for rewrapping.

**Alternatives considered.** A link as authority permits unintended consent.
Replaying claim responses violates single disclosure. A lost response requires
rotation or reconnection. Apply the original 24-hour deadline to pending
decisions and unclaimed reservations to bound abandoned capacity.

## Background work

**Decision.** Follow `zerver/management/commands/deliver_scheduled_messages.py`
for a supervised minute loop and `zerver/worker/outgoing_webhooks.py` for ID-based
jobs. Use OutgoingSession from `zerver/lib/outgoing_http.py` with enforced
egress policy, including Smokescreen where deployed.

**Rationale.** Durable due rows survive worker restarts. A separate operator
allowlist permits designated internal stores without relaxing general egress.

**Alternatives considered.** Sleeping workers consume capacity. Automatic
redirects bypass per-hop review. A per-read timeout alone cannot bound a slow
response. Use a whole-attempt deadline and bounded streaming.
