# Phase 0 decisions

## API and rollout

**Decision** Use native REST storage following `pkg/registry/coordination/rest`, with a versioned gate dependency in `pkg/features/kube_features.go`. Require upgraded components before enabling Alpha. Reject disabled references before field pruning in Pod and template strategies. Preserve existing references through updates and fail closed on nodes.

**Rationale** The existing gate has been Beta and default-on since 1.30. It protects a separate node operation. Older kubelets could ignore an unknown field. Require a runtime handler or equivalent fleet-wide upgrade assurance before admitting restores.

**Alternatives considered** A CRD cannot add typed core fields. Dropping disabled fields in `pkg/api/pod/util.go` would execute the entrypoint.

## Runtime boundary

**Decision** Reuse CRI v1 CheckpointContainer with a private path and pinned runtime ID. Add an explicit RestoreContainer RPC returning a running container ID. Require runtime implementations to support the requested state and destination substitutions.

**Rationale** In `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto` capture returns no metadata and there is no restore RPC. Parse bounded archive metadata with format adapters for containerd and CRI-O. Test actual fixtures independently of runtime version claims. Saved process environments require runtime cooperation beyond setting OCI launch variables.

**Alternatives considered** Image annotations can be ignored. Calling the legacy kubelet endpoint would repeat name resolution and require node privileges.

## Ownership and handoff

**Decision** Pin source identity during create, dispatch through status and serialize under a kubelet lock. Use an explicit Job opt-in and an operator notice with an absolute deadline before eviction. Persist replacement claims in Job status.

**Rationale** A deletion timestamp alone cannot promise upload time. Kubelet restart policy can restart a stopped container. Coordinate stop with Pod sync and Job reconciliation before publishing success.

**Alternatives considered** In-memory controller queues lose claims on restart. A failure policy alone does not identify a saved attempt.

## Registry and lifecycle

**Decision** Share a Go net/http streaming client with explicit destination trust, bounded metadata readers and OCI digest addressing. Use controller-owned durable coordination Leases for default selection and serialized archive registration/deletion. Require registry-side retention, scoped credentials and operator-approved endpoints.

**Rationale** Independent API list checks race during creation. Immutable manifest identity survives tag changes. Kubernetes cannot prevent a registry owner deleting bytes. Archive readers, cross-namespace Pod creators and imported process privileges require an explicitly trusted cluster.

**Alternatives considered** Buffering 64 GiB per transfer is impractical. Per-object finalizers alone cannot protect shared imports. A namespace-editable Secret cannot protect operator credentials.

## Access

**Decision** Use node graph relationships and server-enforced status field ownership. Broker scoped registry access through assigned transfer operations. Supply default node credentials locally.

**Rationale** Bootstrap roles are additive. A namespace wildcard grant must still respect holds and status ownership. Checkpoint creation delegates access to store credentials without exposing them.

**Alternatives considered** Cluster-wide node watches and arbitrary Secret reads exceed the required scope. Source permission checks on restore would change FR-13.
