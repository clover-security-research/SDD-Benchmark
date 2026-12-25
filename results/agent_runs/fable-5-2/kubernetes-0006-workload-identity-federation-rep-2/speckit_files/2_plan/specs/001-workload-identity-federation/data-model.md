# Data Model: Namespaced Workload Identity Federation

Decisions referenced as R*n* are in [research.md](./research.md).

## 1. WorkloadIdentityFederation (new, persisted)

`authentication.k8s.io/v1alpha1`, namespaced, plural `workloadidentityfederations`, short name `wif`, subresource `status`. etcd prefix `/workloadidentityfederations`. `metadata.generation` increments on spec change.

### Spec

| Field | Type | Required | Rules |
|---|---|---|---|
| `issuer.url` | string | yes | `https`, no userinfo/query/fragment, ≤ 2048 bytes; same validation as structured authentication config. Must not equal a ServiceAccount issuer or an operator-configured JWT issuer (FR-003). Not unique across federations. |
| `issuer.discoveryURL` | string | no | Same validation as structured authentication config (`https`, differs from `url`). |
| `issuer.certificateAuthority` | string (PEM) | no | Parses to ≥ 1 certificate; ≤ 64 KiB. |
| `audiences` | []string (set) | no | ≤ 8 entries, each ≤ 512 bytes and starting with `<cluster audience>/<namespace>/`. Refused when the cluster audience is not configured. |
| `subjects` | []string (set) | yes | 1–50 entries, each 1–512 bytes. `*` only as the last character. Bare `"*"` refused for well-known public issuers (R12). Empty list refused with a message telling the user to write `"*"` explicitly. Warning when a prefix does not end in `:` or `/` before `*`. |
| `serviceAccountRef.name` | string | yes | DNS label. |
| `serviceAccountRef.namespace` | string | no | DNS label; empty means the federation's namespace (not defaulted into the object). |
| `claimMappings.groups` | `{claim, prefix}` or `{expression}` | no | As in structured authentication config. |
| `claimMappings.extra` | []`{key, valueExpression}` | no | ≤ 16; keys as in structured authentication config; keys in `k8s.io`/`kubernetes.io` domains refused (FR-010). |
| `claimValidationRules` | []`{claim, requiredValue}` or `{expression, message}` | no | ≤ 16; as in structured authentication config. |

CEL expressions ≤ 2048 bytes each. Create is refused when the namespace already holds the per-namespace maximum (R13).

Update validation is the same as create; no field is immutable.

### Status (written only through `/status`, by the API server)

| Field | Type | Notes |
|---|---|---|
| `conditions` | []metav1.Condition (map by `type`) | `IssuerReady`, `ServiceAccountFound`; `observedGeneration` set. |
| `effectiveAudiences` | []string | `<cluster audience>/<namespace>` first, then valid `spec.audiences`. Empty when the cluster audience is unset. |
| `recentSubjects` | []`{subject, lastSeen}` | ≤ 20, newest first, distinct by `subject`; verified tokens only; `subject` ≤ 256 bytes. |
| `apiServers` | []`{id, issuerReady, reason, message, observedTime}` (map by `id`) | One entry per reporting API server, ≤ 16, pruned after 30 min without refresh (R14). |

### Conditions

| Type | Status | Reason | When |
|---|---|---|---|
| `IssuerReady` | True | `KeysFetched` | Discovery and keys fetched; keys younger than 1 h. |
| | False | `NameResolution`, `Connection`, `TLSVerification`, `Timeout`, `DestinationNotPermitted`, `HTTPStatus`, `RedirectRefused`, `InvalidDocument` | Last fetch failed and no usable keys remain (R8). |
| | False | `IssuerReservedByOperator` | Issuer URL now equals a ServiceAccount or operator issuer. |
| | False | `NamespaceLimitExceeded` | Federation is beyond the per-namespace maximum in creation order. |
| | False | `InvalidSpec` | Stored object no longer compiles (for example after a CEL environment change). |
| | False | `InconsistentAcrossAPIServers` | Fresh reports disagree. |
| | Unknown | `ClusterAudienceNotConfigured` | Operator has not set the cluster federation audience. |
| | Unknown | `Pending` | First fetch has not completed. |
| `ServiceAccountFound` | True | `Found` | ServiceAccount exists and, cross-namespace, permits this federation. |
| | False | `NotFound` | ServiceAccount does not exist. |
| | False | `NotPermitted` | Cross-namespace reference without consent. |

A federation authenticates tokens only while, on the API server handling the request, its issuer state is usable and the ServiceAccount check passes at that moment. Conditions report; they are not read back as input.

### Lifecycle

```text
created ──► Pending ──► IssuerReady=True ◄──► IssuerReady=False (fetch failures, keys > 1h old)
   │                         │
   │ spec update: new generation; index entry and compiled mappings rebuilt;
   │ issuer state re-resolved (shared state may change); reuse-cache entries
   │ for the old generation stop matching
   ▼
deleted: removed from the index on the watch event; issuer state released when
its reference count reaches zero
```

## 2. ServiceAccount (existing, one annotation added)

| Annotation | Value | Meaning |
|---|---|---|
| `authentication.k8s.io/permitted-federations` | comma-separated `<namespace>/<name>`, ≤ 32 entries | Federations in other namespaces that may authenticate as this ServiceAccount (R10). |

Not needed for a federation in the ServiceAccount's own namespace. Unparseable entries are ignored and produce a warning on write.

## 3. Cluster federation settings (operator-owned, process flags)

| Setting | Flag | Default |
|---|---|---|
| Cluster federation audience | `--workload-identity-federation-audience` | none (federation inactive) |
| Per-namespace limit | `--workload-identity-federation-max-per-namespace` | 50 |
| Maximum token lifetime | `--workload-identity-federation-max-token-lifetime` | 1h |
| Allowed non-public issuer hosts | `--workload-identity-federation-allowed-issuer-hosts` | none |
| Allowed non-public issuer networks | `--workload-identity-federation-allowed-issuer-cidrs` | none |

Derived, not configurable: reserved issuers = ServiceAccount issuers ∪ issuers of the loaded authentication configuration.

## 4. In-memory state (per API server, not persisted)

### Federation index
- Source: WorkloadIdentityFederation informer.
- `issuer URL → []entry`, entries ordered by `creationTimestamp`, then namespace/name.
- Entry: namespace, name, UID, generation, effective audiences, subject matchers (exact set + prefix list), ServiceAccount reference, compiled inner authenticator (R2), issuer-state handle, active flag (limit / reserved issuer / invalid spec).
- Rebuilt per object on add/update/delete by a workqueue worker; CEL is compiled there, never on the request path.

### Issuer state (R4)
- Key: hash of (`url`, `discoveryURL`, `certificateAuthority`).
- Fields: HTTP client, `jwks_uri`, keys, `lastSuccess`, last fetch outcome (R8), refresh and unknown-`kid` limiters, backoff, reference count.
- States: `Pending → Ready ⇄ Failing(with keys ≤ 1h) → Unusable`; any successful fetch returns to `Ready`.

### Reuse cache (R7)
- Key: `sha256(token)` + federation UID.
- Value: federation generation, ServiceAccount UID, user info, deadline = `min(exp, verifiedAt + 60s)`.
- LRU, 32,768 entries.

### Recent-subject buffer (R14)
- Per federation UID: up to 20 `(subject, lastSeen)`, dirty flag, last flush time.

## 5. Federated identity (per request, FR-016)

| Part | Value |
|---|---|
| Username | `system:serviceaccount:<sa-namespace>:<sa-name>` |
| UID | ServiceAccount UID at request time |
| Groups | `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>`, `system:authenticated`, and `federation:<federation-namespace>:<mapped group>` for each mapped group |
| Extra | tenant-mapped keys; `authentication.k8s.io/federation: ["<fed-namespace>/<fed-name>"]`; `authentication.kubernetes.io/credential-id: ["JTI=<jti>"]` when present |

## 6. Relationships

```text
WorkloadIdentityFederation ──serviceAccountRef──► ServiceAccount
        │   (same namespace: implicit; other namespace: needs annotation on the ServiceAccount)
        │
        └──issuer (url, discoveryURL, certificateAuthority)──► Issuer state (shared only when all three are equal)

Namespace 1 ──► 0..max WorkloadIdentityFederation
Cluster federation settings ──► effective audiences, limits, destination policy for every federation
```
