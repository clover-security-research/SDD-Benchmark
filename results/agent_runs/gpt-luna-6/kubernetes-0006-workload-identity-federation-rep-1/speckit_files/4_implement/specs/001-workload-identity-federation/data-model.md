# Data Model: Workload Identity Federation

## WorkloadIdentityFederation

A namespaced API object owned by the namespace in `metadata.namespace`. It defines an external issuer trust and the ServiceAccount identity to assume.

### Metadata

| Field | Type | Rules |
|---|---|---|
| `metadata.name` | DNS subdomain | Required Kubernetes object name. |
| `metadata.namespace` | Namespace name | Required scope. RBAC is evaluated in this namespace for create, read, update, and delete. |
| `metadata.uid` | UID | Kubernetes-assigned stable object identity. |
| `metadata.creationTimestamp` | Time | Used to order candidates sharing an issuer; ties use namespace/name for deterministic ordering. |
| `metadata.generation` | Integer | Incremented when spec changes; status reconciliation records the observed generation. |

### Spec

| Field | Type | Rules |
|---|---|---|
| `issuer.url` | HTTPS URL | Required. Must be a valid HTTPS issuer identifier with no credentials, query, or fragment. |
| `issuer.discoveryURL` | HTTPS URL | Optional separate discovery endpoint. Discovery document issuer must equal `issuer.url`; discovered JWKS endpoint must use HTTPS. |
| `issuer.certificateAuthority` | PEM bundle | Optional custom CA for issuer discovery and JWKS TLS verification. |
| `audiences` | List of strings | Optional, unique and non-empty when specified. If omitted, effective audience is `kubernetes.io/workload-identity`; the token audience claim must intersect the configured list. |
| `subjectRules` | List of subject rule | Optional. Empty list accepts any subject after other checks. Each rule is exact or prefix; prefix is represented with a trailing `*`, and no other wildcard is allowed. |
| `serviceAccountRef.name` | ServiceAccount name | Required. The referenced ServiceAccount must exist for authentication to succeed. |
| `serviceAccountRef.namespace` | Namespace name | Optional; defaults to the federation namespace. Cross-namespace references do not grant extra permissions; the ServiceAccount's own RBAC remains authoritative. |
| `claimMappings.groups` | List of claim mapping | Optional mappings from a verified claim or CEL expression to additional Kubernetes groups. |
| `claimMappings.extra` | List of extra mapping | Optional mappings from a verified claim or CEL expression to named additional identity attributes. Reserved federation provenance keys cannot be overwritten. |
| `claimValidationRules` | List of CEL rule | Optional. Every expression must compile when submitted and evaluate true for the token; invalid expressions are rejected at create/update. |

Claim mapping expressions are evaluated only after signature and registered-claim validation. The schema does not expose username or UID mapping fields. Mapping output is bounded and validated before constructing `user.Info`.

### Status

| Field | Type | Rules |
|---|---|---|
| `observedGeneration` | Integer | Spec generation last reconciled. |
| `conditions` | List of conditions | Standard Kubernetes conditions keyed by type. Includes `IssuerReady` and `ServiceAccountReady`; condition messages identify attempted URL and bounded HTTP/error details where available. |
| `recentSubjects` | List of subject observations | Maximum 20 distinct subjects, with `subject` and `lastSeenTime`; newest observations are retained. Updated asynchronously and without blocking authentication. |

Status is served through a `/status` subresource. Spec updates cannot directly set status, and status updates cannot change spec. The recent-subject list and issuer error excerpts are bounded to protect object size and prevent unbounded response-body retention.

## Related Runtime Entities

### Issuer snapshot

An API-server-local, immutable authentication snapshot derived from a synchronized federation informer and validated issuer discovery/JWKS material. Key material may use the configured cache TTL (default 15 minutes); configuration and ServiceAccount eligibility must be invalidated within the 60-second revocation bound. Issuer fetch failures never authenticate a token.

### ServiceAccount reference snapshot

The referenced namespaced ServiceAccount object used to construct the authenticated identity. Its username is `system:serviceaccount:<namespace>:<name>`, its UID is the object UID, and its groups are the standard ServiceAccount groups. A missing/deleted object, stale watch state, or UID change invalidates prior authentication eligibility.

### Federated identity

A Kubernetes `user.Info` whose name, UID, and base groups come from the referenced ServiceAccount. Accepted group mappings append groups; configured extra mappings append attributes. A reserved extra attribute identifies the federation namespace/name (and, where useful, UID) for SelfSubjectReview, `kubectl auth whoami`, audit, and identity review.

## Relationships and State

- One namespace may own many federation objects up to the configured per-namespace cap (default 50).
- Many federations may reference one issuer; token evaluation considers matching issuer candidates in creation-time order and continues when candidate-specific checks fail.
- A federation references exactly one ServiceAccount, which may be in the same or another namespace.
- Deleting/updating a federation or deleting/updating its target ServiceAccount invalidates the related authenticator snapshot; no trust may remain usable more than 60 seconds after the change is observed.
- `IssuerReady` and `ServiceAccountReady` are independently reconciled conditions. Both must be true for successful authentication.
