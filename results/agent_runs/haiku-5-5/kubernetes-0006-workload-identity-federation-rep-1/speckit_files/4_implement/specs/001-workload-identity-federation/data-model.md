# Data Model: Namespaced Workload Identity Federation

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md) | **Contract**: [contracts/workloadidentityfederation-api.md](contracts/workloadidentityfederation-api.md)

## Entities

### WorkloadIdentityFederation (namespaced, `authentication.k8s.io/v1alpha1`, short name `wif`)

Scope: namespaced. Gated by `WorkloadIdentityFederation`.

| Field | Type | Required | Notes |
|---|---|---|---|
| `metadata` | ObjectMeta | yes | `name` is a DNS subdomain. The federation key is `<namespace>/<name>`. |
| `spec.issuer` | Issuer | yes | See Issuer. |
| `spec.audiences` | []string | no | Defaults to `["kubernetes.io/workload-identity"]` when empty (FR-003). Each entry non-empty. |
| `spec.subjects` | []string | no | Exact values or a prefix ending in `*` (FR-004). Empty means every subject from the issuer. Each entry non-empty. |
| `spec.serviceAccountRef` | ServiceAccountRef | yes | See ServiceAccount Reference. |
| `spec.claimMappings.groups` | ClaimOrExpression | no | Same field shape and rules as the authentication configuration groups mapping (FR-006). |
| `spec.claimMappings.extra` | []ExtraMapping | no | Same rules as the authentication configuration extra mapping (FR-006). |
| `spec.claimValidationRules` | []ClaimValidationRule | no | Same rules as the authentication configuration (FR-007). |
| `status.conditions` | []Condition | server-set | Exactly two types: `IssuerReady`, `ServiceAccountFound` (FR-020). |
| `status.recentSubjects` | []RecentSubject | server-set | At most 20 entries, newest first (FR-022). |

**Relationships**
- Many federations may reference one issuer configuration; the shared issuer entry is internal (see Issuer).
- A federation references one ServiceAccount, in its own namespace or in a namespace that the ServiceAccount has consented to.

**Validation rules** (rejected at create and update with a message naming the field, FR-023)
- `spec.issuer.url` must be `https`.
- `spec.issuer.discoveryURL`, if set, must be `https`.
- `spec.issuer.certificateAuthority`, if set, must be PEM that parses.
- Each subject: non-empty; `*` only as the last character.
- `spec.serviceAccountRef.name`: valid DNS label. `namespace`, if set: valid DNS label.
- Expressions (`claimMappings`, `claimValidationRules`): must compile; the error gives the expression location.
- `claimMappings` must not set username or UID. The error names the unsupported field (User Story 4 AS3).
- Namespace federation count must not exceed the operator limit (default 50). The error states the current limit and the flag that changes it.

### Issuer

Embedded in the spec. Same meaning as the issuer entry in the authentication configuration.

| Field | Type | Notes |
|---|---|---|
| `url` | string | Required, `https`. |
| `discoveryURL` | string | Optional, `https`. Overrides `<url>/.well-known/openid-configuration`. |
| `certificateAuthority` | string | Optional PEM. |

**Identity key** (internal, not stored): hash of `(url, discoveryURL, certificateAuthority)`. Federations with the same key share one entry with one key set and one fetch cycle (edge case "same issuer URL").

**Issuer entry state** (in memory, per identity key)
- `keySet`: the most recent parsed key set, or none.
- `lastFetch`: time, and `lastFetchResult`: URL, final HTTP status, body prefix (≤ 1 KiB), or the error text.
- `nextRefresh`: time (10 minutes after `lastFetch`, or earlier on an unknown `kid`).

State transitions
```text
(created) ──fetch ok──▶ Ready ──refresh fails──▶ NotReady (keeps last good keySet until it expires)
    │                     ▲                          │
    └──fetch fails──▶ NotReady ──fetch ok────────────┘
```
`IssuerReady` reflects the current state. A federation whose issuer is `NotReady` with no key set authenticates nothing (edge case "issuer unreachable at creation").

### ServiceAccount Reference

| Field | Type | Notes |
|---|---|---|
| `name` | string | Required. DNS label. |
| `namespace` | string | Optional. Defaults to the federation's namespace. |

**Consent rule** (FR-012): when `namespace` differs from the federation's namespace, the target ServiceAccount must carry the annotation `authentication.k8s.io/allowed-federation-namespaces` whose comma-separated value contains the federation's namespace.

**Resolved state** (in memory, per federation)
- `serviceAccountUID`: UID last seen.
- `lastSeen`: time of the last successful lookup.
- `permitted`: bool, the consent rule result.
- `found`: bool.

Transitions
```text
found ──deleted──▶ missing(lastSeen) ──within grace──▶ still authenticates; ServiceAccountFound=False
                                     └──grace expired──▶ rejects; ServiceAccountFound=False
missing ──recreated──▶ found (new UID used; old tokens bound to old UID are rejected, see edge case GitOps)
```
Grace period: operator setting, default 24h, `0` disables it (FR-019).

### Condition

Standard `metav1.Condition` shape.

| Type | True means | False message content |
|---|---|---|
| `IssuerReady` | Discovery and key set fetched and parsed. | Fetched URL, final HTTP status, first 1 KiB of the body, or the connection or TLS error text (FR-021). |
| `ServiceAccountFound` | The referenced ServiceAccount exists and the consent rule passes. | `not found` with the grace period state, or `not permitted` naming the consent annotation. |

### RecentSubject

| Field | Type | Notes |
|---|---|---|
| `subject` | string | Token `sub`. |
| `lastSeen` | time | Last successful authentication. |

**Rules**: distinct by `subject`; at most 20 entries, ordered by `lastSeen` descending; updates coalesced (research D6).

### Verified Identity Cache Entry (in memory, not stored)

| Field | Notes |
|---|---|
| `key` | Hash of federation UID and generation, ServiceAccount UID and resourceVersion, issuer identity key, `sub`, `aud`, and the raw mapping-input claim values (research D2). |
| `identity` | Username, UID, groups and extra derived from the verified claims. |
| `expiresAt` | Now plus the operator cache lifetime (default 15 minutes). |

**Invalidation**: entries are removed when their federation or ServiceAccount changes or is deleted. The cache never decides whether a token is valid; signature and time checks run on every request (FR-016).

## Derived identity (returned by authentication, not stored)

| Field | Value |
|---|---|
| `Name` | `system:serviceaccount:<ns>:<name>` (from `serviceaccount.MakeUsername`) |
| `UID` | The ServiceAccount UID |
| `Groups` | `system:serviceaccounts`, `system:serviceaccounts:<ns>` (from `serviceaccount.MakeGroupNames`), plus mapped groups with the configured prefix |
| `Extra` | Mapped extras, plus `authentication.kubernetes.io/workload-identity-federation: [<ns>/<name>]` and `authentication.kubernetes.io/credential-id: [jti]` |

## State transitions across the feature

- **Create**: validated; stored; the controller starts the issuer fetch; `IssuerReady` and `ServiceAccountFound` are set once known.
- **Update**: validated; the federation generation changes, so cache entries for it are dropped; the issuer entry is reused or replaced by identity key.
- **Delete**: informer removes the federation; subsequent requests fail within the informer latency (FR-017). The issuer entry is dropped when no federation uses it.
- **Gate off**: the federation authenticator is not built; stored objects are not deleted (FR-030).
