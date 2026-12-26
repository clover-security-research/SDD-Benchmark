# Phase 0 research — Namespaced admission webhooks

## Delegation and membership

**Decision.** Supply an operator-owned, versioned admission plugin configuration through kube-apiserver's admission configuration file. Both plugins consume the same immutable policy snapshot. Use explicit grants described in [the platform contract](contracts/platform.md). Boot fails for inconsistent settings. Operators synchronize policy across serving replicas and drain stale replicas before revocation or ownership transfer.

**Rationale.** Creating a namespaced object grants considerable control over traffic, including the ability to receive objects written by more privileged callers. The submitter's authorization does not establish a team's entitlement to that traffic. The specification leaves the format of the platform delegation open.

**Alternatives considered.** A label alone is self-assertable. A Secret read check on the author prevents vendor credential delegation. Creating another tenant-writable API would require its own trust model.

## Cache consistency and performance

**Decision.** Maintain indexes by configuration owner and trusted team, with an entry-level local/team discriminator. Use ordered, revision-fenced membership/configuration snapshots. Instrument the cold path and the no-candidate path separately. Use an authoritative revision barrier for reads that might cross a configuration or membership change, amortized over concurrently pending requests. Require a proven current snapshot even for a negative lookup. A delayed informer is insufficient proof. Treat an unverified transition as a retryable admission error independently of failurePolicy.

**Rationale.** A transfer must revoke the former team's access and the first write after assignment must see the new policy. Benchmark the cost of the fence before accepting the design.

**Alternatives considered.** Listing all configurations for each admission scales with cluster size. Independent informer HasSynced checks establish initial readiness only.

## Storage limits

**Decision.** Keep one storage key per public object and a private counter per namespace shared by both resources. Extend the etcd3 write path narrowly to compare and update the counter revision in the same transaction as object creation or physical deletion. All writers share the same backend and transaction domain, or startup rejects the configuration. A missing counter starts at zero for a fresh namespace. Before enabling writes against existing data with missing accounting, reconcile from a consistent revision with a write fence.

**Rationale.** Two API servers can both observe the last free slot. ResourceQuota admission is optional and ordinary storage GuaranteedUpdate acts on one key.

**Alternatives considered.** A process lock cannot serialize replicas. A separate reservation write needs crash recovery and can strand capacity.

## Integration with admission

**Decision.** Extend the existing webhook matcher, review codec, patch applier and reinvocation machinery with a scoped source, transport and outcome recorder. Use separate mutating and validating plugin names. Keep a per-plugin reinvocation state key and per-hook UID identity. Use an authenticated membership decision for proposed Namespace changes. Compare decoded pre/post objects on every team mutation.

**Rationale.** The existing order in pkg/kubeapiserver/options/plugins.go puts MutatingAdmissionPolicy before MutatingAdmissionWebhook. The mutating dispatcher tracks prior output, and the validation chain receives the completed mutation result.

**Alternatives considered.** A standalone controller cannot reject a synchronous write. Treating a team webhook as a cluster configuration would inherit inappropriate matching, credentials and audit behavior.

## Outbound authentication and diagnostics

**Decision.** Build a purpose-specific HTTPS client on Kubernetes service resolution, TLS and egress dialing. Construct each outbound POST under a single deadline after authorization. Obtain only the selected Secret key through a scoped reader, with a maximum cache lifetime of five minutes. Use structured diagnostic classes with trusted message policy and append-only per-request audit outcomes.

**Rationale.** The cluster webhook client can inherit credentials from its authentication resolver. Transport reuse must distinguish trust roots, destination and credential settings. Arbitrary endpoint text can contain admission data or credentials.

**Alternatives considered.** Default HTTP redirects can change method or replay headers. Blind body truncation and overwriting an audit annotation both lose required guarantees.
