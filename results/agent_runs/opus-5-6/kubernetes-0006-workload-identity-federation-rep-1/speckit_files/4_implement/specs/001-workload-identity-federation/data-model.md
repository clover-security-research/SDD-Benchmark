# Data Model: Namespaced Workload Identity Federation

Decision numbers (R1 and so on) refer to [research.md](./research.md). The user-facing form is in [contracts/api.md](./contracts/api.md).

## WorkloadIdentityFederation (stored)

Namespaced, `authentication.k8s.io/v1alpha1`, with a `/status` subresource. `metadata.generation` increases on spec changes only.

### Spec

| Field | Type | Rules |
|---|---|---|
| `issuer.url` | string, required | `https`; no user info, query or fragment. Not one of the cluster's own ServiceAccount issuers. |
| `issuer.discoveryURL` | string | Same URL rules; differs from `url`. |
| `issuer.certificateAuthority` | string | PEM bundle. |
| `audiences` | []string, max 8 | Non-empty, unique. Not `kubernetes.io/workload-identity`, not another federation's default audience, not one the operator's authenticator accepts for this issuer. Required if no cluster audience is set. |
| `subjects` | []string, 1 to 64 | Non-empty, unique, max 1,024 characters. `*` only as the last character. For shared issuers, must pin an organisation (R15). |
| `serviceAccountRef.name` | string, required | ServiceAccount name rules (dots allowed). |
| `serviceAccountRef.namespace` | string | DNS label. Empty means the federation's namespace. |
| `claimMappings.groups` | `claim` + `prefix`, or `expression` | As `AuthenticationConfiguration`; optional. |
| `claimMappings.extra[]` | `key`, `valueExpression`; max 8 | As `AuthenticationConfiguration`; `k8s.io` and `kubernetes.io` keys refused. |
| `claimValidationRules[]` | `claim` + `requiredValue`, or `expression` + `message`; max 16 | As `AuthenticationConfiguration`. |

Expressions are limited to 4,096 characters. Validation does not look up the ServiceAccount: a missing or non-consenting target is reported in status, not on create.

### Status

| Field | Type | Written by |
|---|---|---|
| `observedGeneration` | int64 | Leader |
| `audiences` | []string, the effective audiences | Leader |
| `conditions` | map list by `type` | See below |
| `recentSubjects[]` | `subject` (truncated to 512 characters), `lastSeenTime`; max 20, newest first | Every API server, merged |

Status in an ordinary create or update is dropped by the strategy.

### Conditions

| Type | Status and reason | Writer |
|---|---|---|
| `IssuerReady` | `True`: `KeysFetched`. `False`: `HostNotAllowed`, `ConnectionFailed`, `TLSError`, `UnexpectedStatus`, `UnexpectedContent`, `IssuerMismatch`, `NoUsableKeys`, `IssuerConflict`. `Unknown`: `Pending`. | Leader |
| `ServiceAccountFound` | `True`: `Found`. `False`, same namespace: `NotFound`. `False`, other namespace: `NotFoundOrNotPermitted`, with one fixed message. | Leader |
| `ClaimMappingsPermitted` | `False`: `ClaimsDropped`, once a mapped group or extra key is dropped. Returns to `True` after 10 minutes of successful logins with nothing dropped, or at once on a new generation. | Every API server |

A cross-namespace target that changes from missing to not opted in changes nothing in status, including `lastTransitionTime` (FR-034).

## ServiceAccount opt-in

Annotation on the target ServiceAccount: `authentication.k8s.io/allow-federations-from`. A comma-separated list of `<namespace>` or `<namespace>/<name>`. Spaces around entries are ignored. Malformed entries and those containing `*` match nothing. Not needed within one namespace.

## Operator federation settings (file and flags)

An immutable snapshot, replaced as a whole on reload. Schema in [contracts/operator-config.md](./contracts/operator-config.md).

## Issuer state (in memory, per API server)

| Field | Notes |
|---|---|
| key | Hash of URL, discovery URL and CA bundle, each length-prefixed |
| keys | Usable signing keys by `kid` |
| allowed hosts used | Allowlist entries the current keys relied on (R7) |
| last result | Typed error or success, with time |
| limiter | Shared by all fetch triggers |

```text
              fetch ok                      fetch ok (keys replaced)
  Pending ----------------> Ready <-------------------------------+
     |                       |  fetch fails                       |
     | fetch fails           +-------------> Degraded (old keys used)
     v                                          |
  Failed (no keys, tokens refused)              | allowlist entry withdrawn
     ^                                          v (also from Ready)
     +------------------------------------------+
```

The state is dropped when no federation uses it.

## Federation index (in memory)

Issuer URL to bucket. A bucket holds a version (R4) and its federations, sorted by creation time, namespace, name. Each entry holds compiled expressions, subject matchers and effective audiences. A federation that breaks an operator-dependent rule stays in the index but does not match.

## Token cache entry (in memory)

HMAC of the token to: identity, audit values, expiry, insertion time, bucket version, issuer state key, signing-key thumbprint, federation UID, ServiceAccount UID. Validity rules are in R4.

## Freshness table (in memory)

`(kind, namespace, name, UID)` to the start time of the last confirming read, and last use. Entries unused for 10 minutes are dropped (R5).
