# Phase 0 decisions

The specification supplies the product defaults. These decisions resolve remaining implementation choices.

## Authentication and authorization

**Decision.** Extend access_user_by_api_key in zerver/decorator.py before legacy format validation. Keep validate_api_key identity, delivery email, active account, realm and webhook bot checks. Bind tusd callbacks to the original realm explicitly. Carry grant and version IDs in RequestNotes. Use a reviewed method and operation registry plus resource checks.

**Rationale.** BasicAuth in zerver/openapi/zulip.yaml and webhook handlers converge here. A user can have concurrent clients with different rights.

**Alternatives considered.** Changing UserProfile permissions would affect other clients. Changing the legacy format helper also affects login flows. A self-contained bearer assertion would still need fresh state for withdrawal.

## Consent and storage

**Decision.** Use PostgreSQL transactions and row locks. Give the app a separate durable connection proof at claim for future upgrades. Keep only digests for authentication. Use cryptography authenticated encryption with a dedicated versioned server key for temporary recoverable values and signing keys.

**Rationale.** Simultaneous claims must serialize. A retry must deliver identical bytes even after worker restart. Poll proof belongs to a single proposal.

**Alternatives considered.** Reusing the scoped token as app proof permits holders to impersonate the app. Plaintext queue payloads expose secrets. Digest-only storage cannot support delayed disclosure.

## Live data

**Decision.** Intersect server-side resource filters with current permissions and revalidate at final delivery in zerver/tornado/event_queue.py and handlers.py. Invalidate queues on reductions and re-register from a fresh snapshot.

**Rationale.** ClientDescriptor can outlive a request. Buffered events and initial state can contain data beyond the requested narrow.

**Alternatives considered.** Registration-only filtering misses changes during long polls. Client library updates cannot enforce isolation.

## Delivery and scheduling

**Decision.** Use a minute management command, durable due rows and RabbitMQ workers. Use zerver/lib/outgoing_http.py OutgoingSession with transport retries disabled and configured Smokescreen egress. Require explicit operator routes for private endpoints and redirect pairs.

**Rationale.** OutgoingSession sets timeouts but its role header alone does not authorize private routes. Persisting attempts supports bounded retries and deduplication.

**Alternatives considered.** In-request delivery blocks consent. Automatic redirects bypass recipient review. Periodic digest jobs miss the ten-minute target.

## Presentation and rollout

**Decision.** Follow web/src/settings_account.ts and settings_bots.ts for dialogs and downloads. Generate zuliprc locally during disclosure. Use realm-bound browser handoff on mobile.

**Rationale.** This preserves existing sign-in and avoids a persistent download endpoint.

**Alternatives considered.** Reusing the legacy key retrieval dialog or emailing a working configuration conflicts with one-time display. Native app changes remain external.
