# Phase 0 decisions

## Authentication and authority

**Decision.** Resolve the scoped format in `zerver/decorator.py` at
`access_user_by_api_key`, before legacy format validation. Carry an immutable
grant reference in `RequestNotes`. Route other key consumers through the
same resolver. Require an explicit operation mapping even on webhook routes.

**Rationale.** Basic and webhook authentication share validation. The cached
lookup in `zerver/models/users.py` assumes one full key per account and
cannot establish current grant state. Preserve its behavior for existing clients.

**Alternatives considered.** A second user per app changes attribution.
Self-contained bearer claims cannot reflect immediate edits without a state lookup.
Use PostgreSQL primary reads and indexed digests of high-entropy secrets.

## Conversation boundaries

**Decision.** Use a separate restricted flag and stable Stream IDs. Apply a
mandatory predicate alongside client narrows. Persist token and credential IDs
on event queues and check again at response time.

**Rationale.** An empty restricted set must stay empty. Registration, replay
and already waiting Tornado handlers can each return content independently.

**Alternatives considered.** Client filtering and enqueue-only checks both
leave stale deliveries possible. Invalidate and require registration again
when a snapshot can no longer be reconciled safely.

## Consent

**Decision.** Use opaque, independent browser handles and polling proofs.
The authenticated page binds once. Compare a version of the reviewed terms
under lock. For expansion retain a digest of the original app proof as
continuity evidence and issue a fresh request proof.

**Rationale.** Browser participants and the program collecting a credential
have different privileges. The connection ID alone proves no ownership.

**Alternatives considered.** Passing a key through a browser callback risks
disclosure. Mint at first successful claim, reserving capacity and fixing
issuance time at approval. This avoids storing a recoverable first credential.

## Delivery and operations

**Decision.** Follow `zerver/worker/outgoing_webhooks.py` and
`zerver/lib/outgoing_http.py` with a dedicated worker, durable database
schedule and ID-only jobs. Use installed cryptography AEAD with separately
provisioned versioned keys for signing material and temporary retry payloads.

**Rationale.** OutgoingSession provides proxy integration. Add explicit
recipient checks and a total deadline. Normal webhook retry and diagnostic
behavior cannot guarantee these timing and confidentiality requirements.

**Alternatives considered.** Regeneration on retry shortens overlap.
Plaintext queue payloads extend disclosure beyond the intended recipient.
Reject redirects entirely, including for tests. Require explicit approval
of a new destination. Use manual rotation if secure storage is unavailable.
