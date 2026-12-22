# Research for API Tokens & Connected Apps

## Request authentication and authorization

**Decision.** Keep legacy key resolution in `zerver/decorator.py` and add an explicitly typed scoped principal alongside `UserProfile` in `zerver/lib/request.py`. Use an opaque credential with a distinct prefix, indexed random version identifier and high-entropy verifier. Require an explicit operation-to-scope mapping, followed by existing account checks and scoped resource checks. Bind Basic credentials to the expected account and realm and keep existing webhook key transport where required.

**Rationale.** Request-local identity preserves existing attribution and role checks. Audit all direct key-validation callers, including `zerver/views/tusd.py`, and require an explicit scoped policy wherever they accept credentials. Follow `api_docs/api-keys.md` and existing API error conventions.

**Alternatives considered.** Replacing the legacy key field would require migration and change login behavior. A broad scope assignment based on HTTP method would grant unrelated operations.

## Channel filtering and live events

**Decision.** Apply channel limits before querying, counting, searching or paginating, and before any mutation. Use the current account visibility rules and intersect them with the stored grant. Bind queues to token identity, require a valid secret on every poll, and revalidate permissions and grant revision before returning buffered or long-polled data. Invalidate stale queues when restrictive grants or underlying account/channel access change. Filter registration state and each event payload through explicit scope and resource rules. A client can re-register when its queue is invalidated.

**Rationale.** `zerver/views/message_fetch.py`, `zerver/lib/message.py` and `zerver/lib/streams.py` already govern different kinds of channel visibility. Registration uses `zerver/views/events_register.py` and `zerver/lib/events.py`, while queue delivery crosses into `zerver/tornado/`. Both sides must enforce the same grant. Queue binding by stable token ID supports rotation. Each outstanding poll also needs the presented version identity so a rotated-out version cannot receive a late response.

**Alternatives considered.** Client-provided narrows cannot enforce access. Post-filtering returned messages leaves counts and pagination inconsistent. A snapshot captured at registration cannot enforce later restrictions.

## Issuance, approval and claims

**Decision.** Serialize quota checks under the subject user lock and approval/claim under the request row lock with a consistent lock order shared by revocation and cleanup. Reserve a token slot on approval and generate the integration secret only at initial claim. Use a request-specific version for optimistic review and a distinct private claim credential. For expansion, require proof of the original connection using the initial private claim credential, issue a new claim credential for the expansion request and return status only after approved expansion. Keep the original token user and require that account to approve the expanded grant, including current approver-group membership when elevation is required. Interpret expansion as a strict superset of the stored grant across scopes and channel coverage, preserving existing expiry and any rotation configuration.

**Rationale.** PostgreSQL row locks and uniqueness can make approval, expiry, claim and revocation atomic. Issuance at claim avoids storing a recoverable initial app secret. Existing user group checks in `zerver/lib/user_groups.py` support realm policy. Serializing the review revision prevents consent to an outdated grant. Uniform invalid-proof responses preserve tenant and proposal confidentiality.

**Alternatives considered.** Storing encrypted credentials at approval adds recoverable state before disclosure. Using a scoped integration secret for expansion would add a privileged exception to the scope catalog. An approver change would change attribution and effective authority.

## Rotation and delivery authorization

**Decision.** Follow the scheduled-management-command and supervisor pattern used by `zerver/management/commands/deliver_scheduled_messages.py`. Persist due work in PostgreSQL, dispatch after commit through Zulip's worker infrastructure, and pass IDs through RabbitMQ. Use stable delivery IDs, encrypted transient payload material and an encrypted per-token signing secret backed by deployment-managed key material. Start overlap at the first live attempt. Permit the candidate during delivery, keep the old version current until an acknowledged success, and commit the promised cutoff on success. On exhaustion retire the candidate and keep the old version current. Set retry offsets to 5, 15, 30, 60 and 120 minutes from first attempt. Respect older overlap deadlines independently; defer competing rotations while delivery is unresolved. Use sender leases and reclaim abandoned jobs with the same delivery ID and payload.

**Rationale.** A receiver can validate a delivered credential immediately and deduplicate retries. Stable cutoffs make the signed payload reproducible. Revocation and expiry take precedence over worker progress. The `zerver/lib/outgoing_http.py` egress pattern provides a starting point; use an operator-controlled per-realm allowlist and enforce the authorized host, port, path and address policy at connection time, including redirects. Validate TLS and disable implicit redirects and retries. Recheck authorization and token state before every attempt. Redact authorization, request bodies and arbitrary response bodies from telemetry.

**Alternatives considered.** Generic outgoing webhooks lack the required destination and secret-handling guarantees. Scheduling in process memory loses work on restart. One previous-secret slot can shorten an earlier promised overlap.

## Policy, retention and rollout

**Decision.** Use additive migrations and typed realm settings with system group defaults, deployment settings for the kill switch and destinations, and separate lifecycle and sampled-usage rows. Treat the switch as a runtime gate for scoped auth, queue delivery and feature endpoints/jobs. Use fixed UTC hourly usage buckets keyed by token and canonical operation and a conditional last-used update at most once per minute. Preserve existing permission checks, exports and backups by explicitly reviewing treatment of new models. Keep recoverable secret material, claim verifiers and usage IPs out of ordinary organization exports.

**Rationale.** `docs/subsystems/schema-migrations.md` requires old and new code to coexist during rollout. Start storing scoped grants only after all auth and event processes can enforce them. Activity remains distinct from existing RealmAuditLog attribution. Use current API docs, feature-level changelog, settings overlays, Notification Bot and scheduled email patterns.

**Alternatives considered.** Backfilling legacy keys mixes separate lifecycles. Storing every authenticated call increases write traffic and privacy exposure. An organization-wide destination toggle cannot express the deployment operator's authorization for individual destinations.
