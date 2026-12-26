# Phase 0 research

## Native resources and rollout

**Decision** Use access.k8s.io/v1alpha1 REST storage following pkg/registry/admissionregistration/rest/storage_apiserver.go and register through pkg/controlplane/instance.go. Require explicit runtime API opt-in alongside the alpha gate. Require a fresh controller-manager readiness Lease before grants can open.

**Rationale** Built-in strategies can derive identity from context and isolate writes. The Lease detects an absent controller without assuming matching configuration across binaries.

**Alternatives considered** CRDs alone cannot mediate existing Pod connections. A controller issuing temporary RoleBindings leaves propagation delays and cannot terminate streams.

## Authorization and identity

**Decision** Configure WorkloadAccess as a mandatory wrapper around the completed authorizer chain in pkg/kubeapiserver/authorizer, including reload. Require an operator-configured human group from a trusted authenticator with stable UID mapping. Exclude impersonated reviews, nodes and service accounts. Use opaque random terminal tokens with server-side digest records and a dedicated authentication path.

**Rationale** An earlier allow can short-circuit a union. Group membership is only trustworthy when operators reserve that mapping. Server-side scope survives replica changes and supports withdrawal.

**Alternatives considered** A trailing authorizer misses overlapping permissions. General user impersonation grants the console excess rights.

## Transport and consistency

**Decision** Follow pkg/registry/core/pod/rest/subresources.go and staging/src/k8s.io/apiserver/pkg/util/proxy. Terminate both legs for enrolled connections and use kubelet UID routes in pkg/kubelet/server/server.go. Serialize decisions and session admission through conditional updates of one request. Use bounded immutable chunks in existing API storage.

**Rationale** GET, POST, secondary create checks, translation and tunneling must agree. Only a protocol-aware relay can distinguish terminal channels and count forwarding bytes. A durable admission commit defines the logical open boundary after negotiation.

**Alternatives considered** Raw proxy copying cannot separate channels. Local counters lose races. Inline transcripts exceed object limits. Separate storage services are outside alpha scope.

## Operations

**Decision** Run reconciliation under controller-manager leader election. Persist event identifiers with transitions. Use a dedicated operator-controlled namespace for debug Pods and enforce binding in API authorization and admission.

**Rationale** Tenant administrators must have no generic path to modify host-capable Pods. Reconciliation must survive restarts and notification failures.

**Alternatives considered** Tenant-owned helpers expose host privileges. Synchronous webhooks put delivery failures on the decision path. No unresolved planning questions remain.
