# Data Model: Namespaced Workload Identity Federation

Wire formats are in [contracts/api.md](./contracts/api.md) and [contracts/operator-config.md](./contracts/operator-config.md). Limits marked † are chosen here; the spec does not set them.

## WorkloadIdentityFederation (stored, namespaced)

### Spec

| Field | Type | Rules |
|---|---|---|
| `issuer.url` | string, required | `https`; no user info, query or fragment; not one of the cluster's ServiceAccount issuers, including the legacy one; at most 2048 bytes† |
| `issuer.discoveryURL` | string | Same URL rules; differs from `url` |
| `issuer.certificateAuthority` | string | Valid PEM bundle; at most 64 KiB† |
| `audiences` | []string, set | 0 to 8† unique, non-empty values of at most 1024 bytes†; see audience rules |
| `subjects` | []string, set | 1 to 100† entries of at most 1024 bytes†; see subject rules |
| `serviceAccountRef.name` | string, required | Valid ServiceAccount name |
| `serviceAccountRef.namespace` | string | Valid namespace name; omitted means the federation's own |
| `claimValidationRules[]` | `claim`+`requiredValue`, or `expression`+`message` | As in `AuthenticationConfiguration`; at most 16† |
| `claimMappings.groups` | `claim`, `prefix` | Both required and non-empty; must match a group approval; there is no `expression` field |
| `claimMappings.extra[]` | `key`, `valueExpression` | As in `AuthenticationConfiguration`; at most 16†; key must be approved; `k8s.io` and `kubernetes.io` domains refused |

`serviceAccountRef.namespace` is not defaulted in storage. Every field is mutable. A spec change increments `metadata.generation`.

**Subject rules**

- An entry is an exact value, or a prefix if it ends in `*`. A `*` anywhere else is refused.
- The entry `*` matches everything and is refused for recognised public multi-tenant issuers.
- For those issuers, a prefix must fix the complete owner and its separator ([R15](./research.md#r15-recognised-public-multi-tenant-issuers)).
- Matching is byte-wise and case-sensitive.

**Audience rules**

- Empty list: the effective audience is the derived one. Refused if the policy has no `clusterAudience`; the message names both remedies.
- Non-empty list: replaces the derived audience.
- A value equal to `clusterAudience`, or beginning with it plus `/`, is refused unless it is this federation's own derived audience.
- A value accepted by the API server or any operator JWT authenticator is refused.

### Validation timing

| Check | Create | Spec changed | Metadata or status only | Authentication |
|---|---|---|---|---|
| Structure, URLs, subjects, CEL | yes | yes | no | compiled once per generation |
| Audience and issuer reservations | yes | yes | no | yes |
| Group and extra approvals | yes | yes | no | yes |
| Namespace limit | yes | no | no | no |
| Consent and ServiceAccount existence | no | no | no | yes |

Skipping policy checks when the spec is unchanged lets metadata updates and finalizer removal work after a policy change. Authentication still fails closed.

### Status

| Field | Rules |
|---|---|
| `effectiveAudiences` | Derived or listed audiences |
| `conditions[]` | Map keyed by `type`; each has `observedGeneration` |
| `recentSubjects[]` | `subject`, `lastSeenTime`; newest first, at most 20; subjects over 1024 bytes are cut and end in `...` |

Writes to the main resource ignore status, and writes to `/status` ignore spec.

**Conditions**

| Type | Meaning | False reasons |
|---|---|---|
| `Accepted` | The spec is allowed under the current operator policy | `ClusterAudienceNotConfigured`, `AudienceReserved`, `IssuerReserved`, `GroupMappingNotApproved`, `ExtraKeyNotApproved`, `InvalidSpec` |
| `IssuerReady` | Keys were fetched on the last attempt | `DestinationNotPermitted`, `DNSFailure`, `ConnectionFailure`, `TLSFailure`, `HTTPFailure`, `ResponseTooLarge`, `InvalidJSON`, `IssuerMismatch`, `NoUsableKeys`, `TooManyRedirects`, `Timeout` |
| `ServiceAccountFound` | The target can be used | Own namespace: `ServiceAccountNotFound`. Other namespace: `ServiceAccountUnavailable` only, with one message covering both "missing" and "not consented" |

`IssuerReady` is `Unknown` with reason `Pending` before the first attempt.

## ServiceAccount (existing, one new field)

| Field | Type | Rules |
|---|---|---|
| `allowedFederations[]` | `namespace` (required), `name` (optional) | Atomic list, at most 100†, no duplicates. Omitted `name` means all federations in the namespace. No wildcards. |

Not needed when the federation is in the ServiceAccount's own namespace. Dropped on write when the gate is off, unless the stored object already has it.

## WorkloadIdentityFederationConfiguration (operator file)

| Field | Type | Rules |
|---|---|---|
| `clusterAudience` | string | Optional; at most 512 bytes; no trailing `/` or whitespace |
| `maxFederationsPerNamespace` | int32 | Default 50; at least 1 |
| `permittedDestinations[]` | exactly one of `host`, `cidr`; `ports` | `host` is an exact DNS name or IP, no wildcard. `ports` defaults to `[443]`. A CIDR overlapping an always-refused range is accepted, but that range stays refused. |
| `groupApprovals[]` | `issuer{url, discoveryURL, certificateAuthority}`, `claim`, `prefix`, `namespaces[]` | `prefix` is non-empty and does not begin with `system:`; empty `namespaces` means all |
| `extraApprovals[]` | `key`, `namespaces[]` | Same key rules as extra mappings; empty `namespaces` means all |

`namespaces` refers to the federation's namespace, not the ServiceAccount's.

## In-memory entities (per API server)

| Entity | Key | Contents |
|---|---|---|
| Policy snapshot | none | Parsed, immutable policy; replaced atomically |
| Operator credentials | none | Live operator JWT (issuer, audiences) pairs, API audiences, own issuers |
| Compiled federation | UID + generation | Effective audiences, subject matcher, CEL programs, trust key |
| Candidate index | (issuer, audience) | Compiled federations |
| Issuer trust | hash(URL, discovery URL, CA certificates) | Key set, last success, last failure, owners, limiter, policy version used for the fetch |
| Pending subjects | federation UID | At most 20 most recent, waiting for a status write |

The CA is compared by parsed certificates, so PEM whitespace and order do not matter.

## Relationships

```text
WorkloadIdentityFederation  n ── 1  Issuer trust          (identical URL, discovery URL and CA)
WorkloadIdentityFederation  n ── 1  ServiceAccount        (by name, no UID stored)
ServiceAccount              1 ── n  allowed federations   (by namespace and optional name)
Group approval              1 ── n  WorkloadIdentityFederation
```

## State transitions

**Federation**

```text
created ─► inactive ──(Accepted, keys usable, ServiceAccount usable)──► active
              ▲                                                            │
              └──── any of these stops being true, or spec changes ────────┘
deletionTimestamp set, or object gone ─► inactive permanently
```

"Active" is computed for each request and is not stored. A federation held by a finalizer is already inactive.

**Issuer trust keys**

```text
none ──success──► fresh ──refresh fails──► stale ──1 h since last success──► none
                    ▲                        │
                    └────────success─────────┘
fresh or stale ──destination not permitted──► none
policy destinations changed ─► unusable until fetched again under the new policy
```

**ServiceAccount being deleted**: usable until 60 seconds after `deletionTimestamp`, as for bound tokens today. An absent ServiceAccount is unusable at once.
