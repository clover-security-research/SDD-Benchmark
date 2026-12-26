# Phase 0 decisions

## API and binding

**Decision** Use a built-in sharing.k8s.io/v1alpha1 group. Follow pkg/registry/storagemigration for storage and status isolation. Use a custom import REST create wrapper with live local lookups after mutation, including apply-create and dry run. Reject caller bindings and derive both UIDs server-side. Validate the final object on every create path including upsert. Disable create-on-update where it bypasses resolution.

**Rationale** A cached admission decision can miss a just-added recipient. The storage boundary can guarantee binding even with optional admission plugins disabled. A controller rechecks identity before delivery.

**Alternatives considered** A runtimeclass-style mutating plugin alone cannot enforce the invariant if disabled. Asynchronous binding would accept ineligible imports.

## Delivery and ownership

**Decision** Extend the root CA publisher pattern in pkg/controller/certificates/rootcacertpublisher with per-target work and durable claim records. Use a controller-only internal ledger backed by protected kube-system ConfigMaps, one per hashed destination, containing identifiers only. Persist intent before mutation and reconcile interrupted writes by unique operation ID. Protect reserved provenance against user changes through gated admission.

**Rationale** Mutable labels alone cannot authorize deletion. UID preconditions and durable adoption records distinguish retries from replacements. Avoid cross-namespace owner references and automatic garbage collection on export deletion.

**Alternatives considered** Import finalizers alone miss push claims and may block namespace deletion when disabled. Ledger reconciliation can finish cleanup after restart without finalizers.

## Peer transport

**Decision** Model peer POSTs on pkg/registry/core/serviceaccount/storage/token.go named subresource creation. Use dedicated operator-provisioned client certificates, Go net/http and crypto/tls with separate trust per peer. Require a receipt after successful persistence.

**Rationale** A fetch cannot establish delivery. Kubernetes authentication plus an operator identity map and separate authorization distinguish peers from ordinary resource readers.

**Alternatives considered** A generic proxy or caller-selected trust anchor expands credential scope. Admission-time network requests couple API availability to the peer.

## Scale and release

**Decision** Use generated client-go informers, metadata-only Secret watches, bounded workers and coalesced status writes. Treat v1.39 as the release target and use the checkout's supported development version for local gate tests until the version advances.

**Rationale** Two simultaneous 4,100-target rotations require more than 68.3 destination writes/s alone. Full recipient rewrites per delivery would amplify load quadratically.

**Alternatives considered** Serial fan-out and independent source reads on each local write waste the two-minute budget. A new replication service adds another deployment and trust boundary.
