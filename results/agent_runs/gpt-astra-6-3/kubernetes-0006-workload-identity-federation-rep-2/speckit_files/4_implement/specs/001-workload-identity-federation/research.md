# Phase 0 research

## Authentication boundary

**Decision** — In pkg/kubeapiserver/authenticator/config.go keep the existing cached token union intact and append a separate fallback before bearer and websocket adaptation. Preserve request-header and certificate order, authenticated group addition and anonymous fail-on-error. Handle an empty operator union. Exclude local ServiceAccount issuers from federation.

**Rationale** — A shared positive cache could mask deletion. Rechecking local bound tokens through generic JWT validation would lose binding checks. pkg/registry/authentication/tokenreview/storage.go substitutes API audiences for omitted audiences. Carry the original explicit request separately via an internal context helper. For implicit requests check federation audiences independently and return the API audiences as the accepted server context. Explicit reviews require a three-way intersection and return only that intersection.

**Alternatives considered** — Prepending federation changes existing identities. Adding the workload audience globally widens other authenticators.

## Consent and privileges

**Decision** — Use a target-namespace approval resource writable by target admins, bound to both object UIDs. Use a static operator policy for network destinations and exact permitted mapping outputs bound to issuer trust settings and source. See [contract](contracts/interfaces.md).

**Rationale** — Ordinary ServiceAccount editors can change annotations. A distinct permission protects consent. A tenant-supplied CA alone cannot establish entitlement to an operator-approved group.

**Alternatives considered** — RoleBindings authorize actions without expressing who may assume an account. Name-only consent survives recreation.

## Admission and freshness

**Decision** — Serialize slot allocation with an etcd transaction at the storage layer. Require periodic consistent collection snapshots alongside watches. Cache only successful signature verification for the identical credential and key set.

**Rationale** — Generic registry validation and informer counts cannot enforce a hard cap across replicas. A quiet watch cannot prove freshness. Use bounded snapshots per collection shared across requests.

**Alternatives considered** — A process mutex misses other servers. A separately updated quota counter needs crash recovery. Per-request storage reads jeopardize the latency goal.

## Provider integration

**Decision** — Reuse vendored go-jose, apiserver CEL compilation and structured issuer validation helpers. Own the refresh schedule and transport using Go HTTP and egress selection.

**Rationale** — The existing OIDC plugin maps usernames and uses its own key lifecycle. Federation needs account identity, controlled redirects and shared health reporting.

**Alternatives considered** — One plugin per object duplicates fetches. A global issuer-only key cache mixes CA policies. No new modules required.
