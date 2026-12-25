# Phase 0 research

These decisions resolve the Alpha design choices against checkout d576041686e.

## Enforcement and migration

**Decision** — Put WorkloadAccess first in the ordered chain, with a second mandatory check in Pod Connect. Use live reads for authority and informer indexes only for discovery. Require configured trusted human identity groups and stable UIDs for reviewers, exclude impersonated and system principals. Use a separate cluster permission for operator review.

**Rationale** — pkg/kubeapiserver/authorizer/reload.go builds the chain. An earlier allow can bypass later authorizers. The bootstrap policy in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go gives edit streaming rights inherited by admin. Connect also performs synthetic create checks in pkg/registry/core/pod/rest/authorize.go.

**Alternatives considered** — Temporary RoleBindings cannot account for streams or close them. Admission alone cannot observe their lifetime.

## Storage and opening

**Decision** — Follow pkg/registry/storagemigration for native API registration. Serialize grant mutations through storage.Interface.GuaranteedUpdate with UID preconditions. Keep compact counters and outstanding reservations on the request. Store long history and evidence separately by UID. Define opening at durable admission of a ready pair of channel endpoints, before releasing the final channel required for command execution.

**Rationale** — Retryable transactions must have no network side effects. A network handshake and etcd cannot commit together. A disconnect after admission is a short opened session, even with zero bytes. Test this boundary explicitly.

**Alternatives considered** — Local locks lose across replicas. Counting HTTP authorization attempts charges failed upgrades. An embedded recording array eventually exceeds object size limits.

## Transport and availability

**Decision** — Terminate both legs of the stream in kube-apiserver using existing remotecommand and portforward codecs. Use bounded synchronous evidence writes and per-stream cancellation. Require a supported protocol or refuse before opening.

**Rationale** — pkg/registry/core/pod/rest/subresources.go can proxy upgrades directly or use staging/src/k8s.io/apiserver/pkg/util/proxy translation and tunneling. A raw byte copy cannot distinguish terminal input from control traffic or port payload.

**Alternatives considered** — Audit metadata lacks channel content. A controller alone cannot close upgraded sockets during a partition. External storage and new node agents exceed Alpha scope.

## Console and node trust

**Decision** — Issue random opaque credentials backed by private digest records. Use a dedicated authentication path and restrict requests before impersonation. Use operator-managed Node metadata and cluster review as the fallback. Require an operator-configured debug image pinned by digest.

**Rationale** — The handler chain in staging/src/k8s.io/apiserver/pkg/server/config.go processes impersonation before authorization. Ordinary user groups would confer unrelated rights. Tenant pod placement alone proves no isolation.

**Alternatives considered** — Cached bearer decisions miss revocation. A namespace-controlled isolation label or blanket privileged admission exception defeats the host trust boundary.

## Operations

**Decision** — Use leader-elected controller-manager reconciliation, durable lifecycle event IDs and a bounded retry queue for optional HTTPS delivery. Keep live checks independent of reconciliation. Use initial approval as the sole time origin and escalate sev1 only to humans.

**Rationale** — Controller delays and webhook outages cannot extend or decide a grant. Native Events may expire before retained history.

**Alternatives considered** — Synchronous notification couples availability to the receiver. Automatic escalation approval conflicts with independent review.
