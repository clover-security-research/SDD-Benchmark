# Research — API Tokens & Connected Apps

## Credential transport and authority

- **Decision.** Extend existing API-key validation in `zerver/decorator.py` with a distinct scoped credential format and request-local grant context. Match the realm and existing user or bot identity before accepting a generation. Use indexed random selectors and constant-time verification of keyed digests under a deployment secret. Declare allowed operations explicitly and deny scoped access to unclassified routes, credential management, and session bootstrap.
- **Rationale.** Existing clients already send an email and key or use an incoming webhook key field. Existing permission checks and audit attribution depend on UserProfile. The scoped context adds constraints without changing that identity.
- **Alternatives considered.** OAuth introduces a second client protocol. Reusing or replacing the user's existing key prevents independent revocation.

## Resource and event filtering

- **Decision.** Apply grant predicates before query pagination, aggregation, or serialization. Reuse stream, message, and upload access checks and explicitly classify channel-derived metadata. Bind event queues to token and generation IDs, filter registration snapshots and queued or immediate delivery against current access, and invalidate queues on grant or generation changes as needed.
- **Rationale.** Django responses, Tornado queues and upload backends are distinct data paths. A client narrow is advisory. Queue metadata must retain sufficient resource attribution for later authorization, even for events referencing deleted or moved resources.
- **Alternatives considered.** Client-side filtering exposes data. A registration-only check misses permission changes during an existing queue's lifetime.

## Connection approval and claims

- **Decision.** Separate browser session review from app proposal and claim authentication. Bind the review to a monotonic version and, for grant changes, the connection's current grant revision. Lock state transitions. Reserve capacity when approving initial access, then generate and activate the secret atomically on claim. Use a separate high-entropy app-control credential issued on initial claim and stored as a digest for subsequent expansion proposals.
- **Rationale.** Approval can precede claim by hours. Delayed issuance avoids storing a recoverable unclaimed API secret. Dedicated proof preserves app control without granting the token authority over its own administration.
- **Alternatives considered.** Persisting an encrypted initial secret adds exposure and cleanup. Treating a connection ID or review link as app proof makes disclosure of that identifier sufficient to propose a change.

## Rotation and jobs

- **Decision.** Use PostgreSQL due rows, a periodic scheduler and existing queue-worker patterns. Start overlap when the new generation is first activated for delivery, preserving the same replacement and cutoff across retries. Encrypt the retry payload and signing key using deployment-managed key material, discard payloads on terminal state, and recheck authorization and destination revision before every attempt. Use five retries at 5, 15, 30, 60 and 120 minutes after initial failure. Block redirects in beta. Use the same HTTPS and egress checks for test and live delivery, including address validation at connection time, TLS verification, and realm-specific operator allowlists for self-hosted private destinations.
- **Rationale.** The destination may receive a request even when the sender times out. Retrying with the same delivery ID and replacement supports safe deduplication. Starting overlap at activation gives healthy receivers nearly the full window and lets replacement authentication work as soon as the request arrives.
- **Alternatives considered.** Inline delivery ties credential state to network latency. Generating a secret per retry invalidates a credential a receiver may already have installed. Allowing redirects expands the set of destinations requiring authorization.

## Governance, notifications and telemetry

- **Decision.** Use Realm group settings and existing settings propagation conventions. Send Notification Bot messages and email after committed transitions with durable deduplication for scheduled notices. Store token Activity separately from ordinary realm audit logs. Use throttled last-use writes, unique hourly activity buckets and aggregate metrics with bounded labels.
- **Rationale.** Existing settings and messaging workflows already handle realm policy and identity. FR-016 and SC-007 require token lifecycle retention without flooding the realm audit log.
- **Alternatives considered.** Writing a realm audit row per rotation or a database row per call conflicts with churn and retention requirements.

## UI and compatibility

- **Decision.** Extend existing settings, bot management and profile patterns. Use a transient one-time disclosure modal, build the existing INI format in memory, and use browser login for app review on mobile. Document additive API changes with Zulip's double-entry changelog and coordinate grant discovery with the external Python and JavaScript clients.
- **Rationale.** This preserves current key consumers and keeps user authority visible on existing settings surfaces.
- **Alternatives considered.** Migrating legacy keys or adding a native mobile flow is outside beta scope.
