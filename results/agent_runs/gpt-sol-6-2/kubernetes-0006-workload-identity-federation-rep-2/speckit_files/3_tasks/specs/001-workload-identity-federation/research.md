# Research

## API, approval and rebinding

**Decision.** Add a native alpha resource to the existing authentication group. Store foreign approval on the target as a server-managed ServiceAccount annotation keyed by federation UID, writable only through a dedicated `serviceaccounts/federationapproval` subresource. Protect the reserved annotation from ordinary ServiceAccount writes even with the gate disabled. Give namespace admins explicit subresource permissions. Persist the resolved target UID in federation status. Use an explicit federation `rebind` subresource to clear a local binding under resourceVersion preconditions. Foreign rebinding also requires approval on the replacement target.

**Rationale.** The target namespace controls consent. ServiceAccount deletion removes consent, federation recreation changes the approval key, and restart preserves the previous local UID. A target change increments generation and explicitly starts a new resolution. Existing generic API machinery, status strategies and RBAC bootstrap policy cover the native resource lifecycle.

**Alternatives considered.** Mutable annotation through ordinary ServiceAccount patch would confer consent authority on existing writers. Name-only reference and in-memory UID tracking lose instance identity.

## Cap under concurrent writes

**Decision.** Keep normal object keys and use an etcd range comparison in the create transaction. Count the exact namespace object prefix at a linearizable revision R. Below the cap, insert using the ordinary absent-key precondition plus a prefix comparison requiring every current object's CreateRevision to be less than R+1. Retry on compare failure, using the existing bounded request context. Include creates via apply and generated names, and preserve existing codecs, encryption and admission behavior. Require consistent cap settings across serving instances.

**Rationale.** A concurrent create that still exists forces a retry. The vendored etcd transaction implementation applies the comparison to each key in the range and compares against zero for an empty range. Concurrent deletes can only make a count conservative, so their normal storage path can be retained. A failed transaction leaves neither a new object nor a quota reservation. Dry-run checks the current count without mutation. Lowering the cap preserves existing objects.

**Alternatives considered.** A pre-create list races across API servers. ResourceQuota provides useful admission patterns but requires quota configuration and uses separately reconciled accounting. [Kubernetes resource quotas](https://kubernetes.io/docs/concepts/policy/resource-quotas/)

## Verification, ordering and freshness

**Decision.** Preserve the existing bearer token authenticator chain and its cache, then append federation outside that cache. Use unverified routing hints to identify candidates, order by creation timestamp then namespace/name, and evaluate ready candidates through the first success. Reuse existing OIDC signature and structured claim evaluation primitives. Use a bounded verification cache keyed by a digest of the exact token and issuer trust revision. Reevaluate federation rules, ordering and live binding each time. Separately intersect configured API audiences with request-context audiences using the existing structured JWT audience adapter. Report only the accepted API audiences in TokenReview.

**Rationale.** Changes in candidate availability, policy or binding can change the winner even when the token is unchanged. A verification-only cache saves signature work while preserving claim provenance and ordering. Federation authentication requires a consistent trust snapshot, backed by watches with authoritative progress watermarks and a 30-second freshness lease. Use an authoritative range/read barrier when progress cannot be confirmed and publish the lease only after relevant events through the barrier have been applied. Anchor freshness to the start of the authoritative operation and discard late or superseded results. Expired leases fail closed. Recheck epochs and lease at return after slow work.

**Alternatives considered.** A cache keyed on subject aliases different credentials. A cache keyed on token alone can retain stale authorization. A periodic resync with no proof of freshness cannot bound revocation during a partition. Per-request storage reads add latency at the target throughput.

## Issuer networking and operator policy

**Decision.** Use a gate-scoped apiserver configuration file with rules scoped by namespace/federation name, approved DNS names and IP CIDRs, disclosure permission and exact mapped group/extra-key allowlists. Load and validate it at process startup. Require consistent configuration across serving instances. Share fetch and key state by issuer URL, discovery URL and CA, with effective egress policy and its revision as isolation keys. Reuse structured authentication URL, claim and CEL validation and kube-apiserver egress selection. Pin an approved resolved IP at dial time while retaining TLS server name and HTTP host verification. Reject proxy or tunnel paths that cannot enforce the checked destination. Restrict any supported distributed-claim fetch to the same outbound policy and request time budget.

**Rationale.** Issuer readiness and cached keys must respect each federation's operator-approved boundary. A maintained cache can share the prior trusted snapshot on transient fetch failures while it remains authorized. A successful key refresh invalidates old verification cache entries. Start discovery on activation and refresh discovery and keys every ten minutes, with single-flight, rate-limited unknown-key refresh.

**Alternatives considered.** Namespace-provided network rules would let tenant objects expand API server reach. A shared transport keyed by URL alone can cross policy boundaries. [Kubernetes authentication configuration](https://kubernetes.io/docs/reference/access-authn-authz/authentication/)

## Status and audit

**Decision.** Use status conditions with observed generation and an optimistic-concurrency merge of bounded local subject buffers into the stored top 20. Suppress stale work with federation UID, generation and trust checks. Flush at most every 30 seconds under healthy conditions, retry conflicts within the 60-second goal, and use deterministic tie ordering.

**Rationale.** Regular status reads and generic API audit behavior fit existing Kubernetes clients. Per-request status writes would put etcd on the hot path. A cache hit can contribute history only after the candidate passes all current checks and wins.

**Alternatives considered.** A separate history resource increases API surface for a bounded diagnostic. A single instance's last-writer-wins status drops accepted usage from other replicas.
