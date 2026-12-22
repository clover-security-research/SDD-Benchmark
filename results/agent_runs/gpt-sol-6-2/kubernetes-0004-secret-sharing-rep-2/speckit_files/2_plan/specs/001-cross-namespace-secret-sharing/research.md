# Research

## Built-in API and binding

**Decision:** Use a gated, namespaced built-in `sharing.k8s.io/v1alpha1` API. Bind a local import during API-server create using an authoritative lookup and a server-owned immutable export UID persisted in the same create. Reuse Kubernetes status strategies, typed clients, watches, defaulting and validation. A dry run performs the same checks without persisting a binding.

**Rationale:** GitOps needs native discovery and a synchronous, actionable create rejection. A controller-populated status field alone leaves a name-reuse window before the first reconciliation. The checked-out certificates API provides a local model for feature-gated storage and status registration.

**Alternatives considered:** CRDs with a webhook introduce another deployment and availability dependency. Controller-only binding cannot enforce create-time authorization.

## Authorization

**Decision:** Evaluate local eligibility against fresh namespace identity and labels. Explicit pull names and label selectors form a union. Exclusions suppress selector matches and all pushes. An explicitly named excluded namespace can still pull. Push filters that union by opt-in and excludes the source namespace to prevent self-adoption. Protect the import reference, output kind and target name as immutable. Treat a verified read as the authorization point for an in-flight operation and recheck on retries.

**Rationale:** This follows the distinction between explicit names, selector exclusions and push opt-in in FR-002. A shared evaluator prevents drift among admission, reconciliation and status. Kubernetes resource versions provide per-object concurrency, so independent policy changes and writes have an in-flight window. [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/#updates-to-existing-resources)

**Alternatives considered:** Cached authorization can ship data after an observed revocation. Cross-object transactional authorization would require changes to Kubernetes storage semantics.

## Writes, handover and cleanup

**Decision:** Use a protected controller claim on the target keyed by sharing-object UID, with an optional destination-written handover annotation naming the exact claimant UID. Claim and write complete data in one conditional update. Use an import finalizer and UID/resource-version delete preconditions. Push copies persist when their export disappears. Reject source/target aliasing and use ordinary core API validation.

**Rationale:** Conditional writes preserve target identity and prevent concurrent takeovers. Import cleanup must preserve replacements, and the target must survive an export deletion or a feature shutdown. Cross-namespace owner references are unavailable for push. [Kubernetes garbage collection](https://kubernetes.io/docs/concepts/architecture/garbage-collection/)

**Alternatives considered:** Unconditional apply risks taking over a competing writer's target. Owner references couple cleanup to GC and gate-dependent API discovery. A separate claim resource would need coordination across two writes.

## Peer exchange

**Decision:** Use a dedicated authenticated HTTPS API-server route with operator-configured mutual TLS, exact origins, peer principal and namespace delegations. Pull with bounded timeouts and response sizes, reauthorize every fetch, and pin the export UID before materialization. Send an idempotent receipt only after destination commit, with a monotonically managed receipt sequence per import. Source status reflects confirmed deliveries.

**Rationale:** A narrow exchange avoids granting peers generic Secret read access. A successful HTTP fetch alone gives no assurance that the target was written. Explicit redirect handling validates the next hop before opening an authenticated connection.

**Alternatives considered:** Kubeconfigs granting cross-cluster Secret reads bypass per-export policy. A fetch-only protocol would report downloads as deliveries. Disabling redirects entirely would omit the configured redirect behavior.

## Reconciliation and observability

**Decision:** Use shared informers for discovery and indexed fan-out, rate-limited workqueues, a jittered 60-second default peer poll and bounded concurrency. Use fresh reads for policy and conditional target writes, skip unchanged writes, and retry transient errors. Configure metadata-only auditing for sharing routes and copy writes and classify outcome telemetry with fixed reason codes.

**Rationale:** Existing Kubernetes libraries cover leader election, client throttling, metrics, conditions, and event recording. Rotation latency depends on reducing unnecessary writes and measuring at the workload's local target.

**Alternatives considered:** Polling all local objects increases steady-state API traffic. Logging remote errors verbatim could expose response contents or credentials.
