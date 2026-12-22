# Research — Inbound Webhook Triggers

## Jenkins integration

**Decision:** Use a native JobProperty for hook settings, a transient action on Job for navigation and management, an UnprotectedRootAction for ingress, and a narrowly scoped CrumbExclusion for its exact POST route. Use Secret, the existing XStream job configuration, Stapler/Jelly, CLICommand and GlobalConfiguration. Use explicit permission-filtered export objects shared by Jelly and the API.

**Rationale:** These seams keep the feature available on Freestyle and Pipeline through the common Job model. Separate inbound and management routes keep ordinary CSRF checks and session authentication on management requests. Explicit exports avoid traversing Secret, user or Run models.

**Alternatives considered:** A trigger subclass alone would leave gaps in common management and history. A new plugin or runtime library conflicts with FR-030.

## Durable acceptance and queue handoff

**Decision:** Store a controller-local append journal with checksummed transactions, bounded group commit, restart recovery and atomic checkpoint replacement. Commit claim, attempt and pending reservation together. Use a unique internal delivery/target token on the Jenkins queue and run. Persist a target's dispatch intent before calling the scheduler. On restart, reconcile an in-flight intent with queue and run evidence. If the outcome is ambiguous, finalize the target as interrupted with an explicit reason and reserve explicit replay for operator recovery. Undispatched targets resume automatically.

**Rationale:** Queue.Saver runs asynchronously and Queue.save serializes under the queue lock. The intent protocol prioritizes the at-most-once guarantee even if a crash interrupts the call before it actually enqueues. Pending delivery claims and dispatch outcomes survive restart. Validate that the resulting interruption handling meets FR-008 and SC-002 at each crash point.

**Alternatives considered:** Reissuing every unresolved intent can schedule twice when queue or run evidence is missing. Forcing Queue.save in the ingress path conflicts with FR-030. An atomic transaction spanning Jenkins queue and webhook storage would require a broader queue persistence redesign.

## Parsing and execution identity

**Decision:** Use JCA HmacSHA256, constant-time credential comparisons, a bounded retained body and existing JSON support. Define a small strict selector parser for the documented JSONPath subset. Use current Jenkins user resolution and impersonation, parameter definitions and normal build scheduling. Store the owner and replay requester IDs with dispatch context, map queue authentication to the owner and check current identities, build permission and job enablement before execution.

**Rationale:** Raw bytes are needed before form decoding or JSON parsing. Hooks and replay must follow the same parameter/default rules and ACLs as normal builds. Parameter conversion failures should be recorded per target since job definitions can differ.

**Alternatives considered:** Expression evaluation and third-party JSONPath libraries add complexity and exceed the specified selector grammar. Queue task defaults alone can yield a different identity from the owner.

## Callback transport and storage limits

**Decision:** Use administrator-approved HTTP(S) destinations and Jenkins proxy selection, credentials and exclusions. Use explicit hop handling and enforce policy against the connection destination. Direct connections must bind to a validated address while preserving hostname verification. For proxy-resolved destinations, require equivalent destination enforcement on the configured proxy path or block that delivery. Approve private destinations explicitly. Retry using persisted callback state and a stable delivery key. Encrypt replay data with a controller-owned confidential key and export only a redacted projection.

**Rationale:** ProxyConfiguration provides proxy-aware helpers, but HTTP redirect and DNS handling must remain within the approval boundary. Retry is at-least-once at the transport layer if the receiver processed a request before a failure was observed. Retaining 500 attempts across many hooks makes encrypted payload lifecycle and compaction important.

**Alternatives considered:** Automatic redirects and a DNS check followed by an independent connection cannot guarantee the approved peer. Plaintext stored payloads increase credential exposure. A distributed broker adds infrastructure outside this feature's scope.

## Operational defaults and open choices resolved

**Decision:** Interpret 5 MB as 5 MiB and 4 KB as 4 KiB in bytes. For signed oversized requests, keep only a bounded prefix and stream the authentication calculation to EOF under request time limits. Use last-value-wins query decoding and strict UTF-8. Assign replay suffixes atomically per original and skip any occupied ID. Count retention separately for reader history and original claims so retry floods cannot evict claims. Reserve intake slots for deliveries needing processing and release them when target dispatch resolves. Track live builds and callbacks separately.

**Rationale:** These choices bound ingress memory, retain the original retry horizon and keep slow builds or destinations from monopolizing intake. Rejected and duplicate attempts still participate in the visible history limit.

**Alternatives considered:** Trusting Content-Length or verifying a signature over a truncated body would give incorrect authentication results. Expiring claims whenever history rows are trimmed would let duplicates shorten their own retention horizon.
