# Phase 0 decisions

The specification fixes behavior. The following alpha interface and deployment choices resolve the remaining design questions.

## API and authorization

**Decision** — Use a native sharing.k8s.io/v1alpha1 group with status strategies and request-context authorization in REST storage. Follow pkg/controlplane/instance.go and pkg/registry/core/serviceaccount/storage/token.go. Check the final mutated object on create and update, including apply and dry run.

**Rationale** — Persist admission-time approval with the object and isolate privileged operations using existing Kubernetes authentication and RBAC.
**Alternatives considered** — A CRD and external webhook add deployment dependencies. Controller-only checks cannot reject local creates synchronously.

## Grants and disclosure

**Decision** — Use explicit bootstrap namespace names, operator-reserved selector labels and publication-specific adoption annotations. Pin approval to namespace and export UIDs. Freeze identity and rendering choices. Require an explicit key list for public output and renew consent on changes.

**Rationale** — Namespace age, user-controlled labels and matching names alone cannot establish authority. Future Secret keys must stay private by default.
**Alternatives considered** — Automatic adoption risks replacing unrelated objects. Rechecking local eligibility on each refresh would break retained grants.

## Reconciliation and scale

**Decision** — Follow pkg/controller/certificates/rootcacertpublisher/publisher.go for synchronized informers and typed retry queues. Store recipient state separately under each export UID and page it through the export. Use controller-protected target metadata and conditional writes.

**Rationale** — Independent records prevent contention and unbounded export size. An atomic ownership marker survives a crash between target and status writes.
**Alternatives considered** — One status array rewrites thousands of entries per rotation. Cross-namespace owner references are invalid and garbage collection would break retention.

## Peer transport

**Decision** — Use Go net/http with operator-pinned HTTPS origins and dedicated client certificates mapped through API server client authentication. Use a POST subresource with an asserted consumer identity and separate authorization. Record successful responses as peer deliveries.

**Rationale** — Operators control trust and the calling controller vouches for its local namespaces. No peer call is needed for admission.
**Alternatives considered** — Import-provided arbitrary trust, automatic redirects and forwarding user credentials violate the peer boundary. Polling avoids a distributed watch protocol.
