# Research for Inbound Webhook Triggers

The constitution file contains the stock template without ratified rules. Phase 0 uses the feature requirements and the repository's build and contribution conventions as planning gates.

## Ingress and preset parsing

**Decision** — Add a Stapler unprotected root action and an exact-route POST crumb exclusion, following `jenkins/security/csp/impl/ReportingAction.java`. Read a bounded byte stream before parsing. Authenticate the original bytes with JCA HmacSHA256 and constant-time comparison, or compare the GitLab token in constant time. Parse and validate the authenticated JSON object with existing json-lib, including the JSON inside the GitHub form field. Take the source IP from the servlet request. Compile restricted selectors and ref globs at configuration time. Keep preset wire metadata and default mappings in a single registry.

**Rationale** — A provider can call the ingress without a Jenkins session. Every management mutation still uses normal Stapler POST, authorization and crumb handling. Strict limits and bounded parser depth keep hostile inputs out of dispatch.

**Alternatives considered** — Build-token endpoints lack these provider contracts. Full JSONPath and additional parser libraries would expand the input language or dependencies.

## Configuration, history and recovery

**Decision** — Attach a JobProperty to each Job, with controller-encrypted `hudson.util.Secret` for the hook credential. Keep a global hook ID index refreshed on load, config updates and item lifecycle events. Use versioned per-hook files under the owning job root, with atomic writes, a small synchronized per-hook admission section, and a bounded worker dispatcher. Store request inputs for replay encrypted separately from diagnostic projections. Persist authenticated admission and the provider ID claim before responding 202. Keep live work outside history pruning until it terminates. Rebuild the index, retained claims and pending work on startup.

**Rationale** — Job XML already supports job configuration automation. The ID index avoids scanning Jenkins jobs during ingress. A durable admission record prevents concurrent retries and restart from bypassing deduplication. Small per-record writes avoid rewriting the history per request.

**Alternatives considered** — In-memory claims lose restart protection. A database adds a dependency. Writing delivery history into config.xml increases ingress cost and exports operational data.

## Scheduling and recovery boundary

**Decision** — Use the standard Queue/ParameterizedJobMixIn scheduling path for supported Job implementations and the current security realm to resolve the owner. Check current visibility and Item/Build for the owner and, on replay, the caller. Persist a trusted internal queue action carrying owner ID and a delivery/target correlation key. Use a scoped branch in Queue.Item.authenticate2() for the trusted marker so plugin authenticators and SYSTEM fallback cannot override the recorded identity. Gate executor admission if the owner is missing or the current realm-backed ACL no longer allows the build. Keep realm resolution and disk writes outside queue-lock callbacks. Match queue items and runs with the correlation key following restart. Write a per-target scheduling intent before attempting the queue submission. If a restart leaves an ambiguous submission and neither queue nor run can establish its outcome, record an indeterminate failure and allow explicit replay. Resume accepted work that never entered submission.

**Rationale** — Call-site ACL impersonation governs permission checks. Queue authentication governs actual build execution. Queue persistence and history persistence are separate, so fencing uncertain targets preserves the at-most-once guarantee while giving operators a diagnosable recovery path.

**Alternatives considered** — A build cause alone provides attribution without execution identity. Blindly resubmitting every unfinished delivery can create multiple builds. Holding the queue lock around history writes increases contention.

## Callback and telemetry

**Decision** — Evaluate a default-deny administrator allowlist of exact HTTP(S) origins with optional path prefixes, including explicitly approved internal origins. Canonicalize URLs, reject embedded credentials, and revalidate each bounded redirect and retry with current policy. Use the Jenkins-proxy-aware `ProxyConfiguration.newHttpClientBuilder()` with automatic redirects disabled, bounded response reads and a separate executor. Use persisted summary/attempt state and a stable idempotency key. Expose controller-local counters, gauges and timing distributions through a JDK management bean.

**Rationale** — Independent work preserves intake and dispatcher capacity. Destination policy governs each outbound request. A stable key lets receivers coalesce physical retries into one logical callback. JMX provides operator access without a new runtime dependency or outbound telemetry.

**Alternatives considered** — Automatic redirects bypass hop validation. A controller-wide auto-submitted telemetry channel serves a different purpose. Per-build callbacks cannot produce the final aggregate.

## Management and validation

**Decision** — Use a Job transient action with Jelly and localized resources, explicit Stapler API export beans, CLICommand extensions, and a Jenkins GlobalConfiguration. Share a single controller service and permission model across UI, CLI and REST. Use core unit tests and JenkinsRule/JenkinsSessionRule in the test module. Use the checkout's Maven reactor and JDK 21 or 25. Verify Pipeline cause compatibility through Run cause APIs and a separate coordination walkthrough with Pipeline UX.

**Rationale** — These seams fit existing Jenkins configuration, CLI, test and API conventions. A projection shared by UI and API centralizes redaction and target visibility.

**Alternatives considered** — An external plugin would miss the core delivery requirement. Serializing the persistence model directly would expose internal fields and couple storage to the public API.
