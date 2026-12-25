# Data Model: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-24
**Related**: [spec.md](./spec.md) (Key Entities, FR-001..FR-042), [research.md](./research.md), [contracts/workloadidentityfederation-v1alpha1.yaml](./contracts/workloadidentityfederation-v1alpha1.yaml)

## Persisted entities

### WorkloadIdentityFederation (namespaced, `authentication.k8s.io/v1alpha1`, short name `wif`)

Stored in etcd like any namespaced object. Served only when the `WorkloadIdentityFederation` gate is on (FR-001).

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `metadata.name` | string | yes | — | DNS label (FR-005 applies to the referenced SA name; the federation name follows normal object-name rules) |
| `metadata.namespace` | string | yes | — | Owning namespace; the team admin's namespace |
| `spec.issuer.url` | string | yes | — | `https` only (FR-002, FR-009). Must not equal a cluster SA issuer (FR-019) |
| `spec.issuer.discoveryURL` | string | no | derived from `issuer.url` | Same meaning as in `AuthenticationConfiguration` (FR-002) |
| `spec.issuer.certificateAuthority` | string (PEM) | no | system roots | Used for discovery and JWKS fetch (FR-023) |
| `spec.audiences` | []string | no | `["kubernetes.io/workload-identity"]` | Token `aud` must contain one of these (FR-003, FR-015). Each non-empty |
| `spec.subjects` | []string | no | `[]` (empty = any subject) | Exact value, or a prefix ending in `*`. `*` nowhere else (FR-004). Empty triggers a create/update warning (FR-011) |
| `spec.serviceAccountRef.name` | string | yes | — | DNS label (FR-005) |
| `spec.serviceAccountRef.namespace` | string | no | `metadata.namespace` | Different from the federation's namespace only with the target opt-in (FR-006) |
| `spec.claimMappings.groups` | `{claim, prefix?, expression?}` | no | — | Same fields and expression rules as `AuthenticationConfiguration` (FR-007) |
| `spec.claimMappings.extra` | `[{key, valueExpression}]` | no | — | Same rules as `AuthenticationConfiguration`; keys must be unique and not reserved (FR-007) |
| `spec.claimValidationRules` | `[{claim?, requiredValue?, expression?, message?}]` | no | — | Same semantics as `AuthenticationConfiguration` (FR-008) |
| `status.conditions` | []Condition | server-set | — | Exactly two types: `IssuerReady`, `ServiceAccountFound` (FR-027) |
| `status.recentSubjects` | []RecentSubject | server-set | `[]` | At most 20, distinct by `subject`, each with `lastSeenTime` (FR-029) |

**Intentionally absent**: `username`, `uid`, `pause` (D4), `repository`/`branch` helpers (D2). Username and UID cannot be mapped because the identity is always the referenced ServiceAccount (FR-007, FR-017).

**Validation summary** (`pkg/apis/authentication/validation`; messages name the field, rule and fix, per AGENTS.md):

| Rule | Source |
|------|--------|
| Issuer URL is `https` with a host | FR-002, FR-009 |
| Issuer URL is not one of the cluster's ServiceAccount issuers | FR-019 |
| Audiences non-empty when set; each non-empty string | FR-003 |
| Subject entries non-empty; `*` only as a trailing suffix of a non-empty prefix | FR-004 |
| Empty subjects: succeed with warning "any subject from this issuer can authenticate" | FR-011 |
| SA name is a DNS label; namespace defaults to own namespace | FR-005 |
| Cross-namespace reference: target SA must carry `authentication.kubernetes.io/federation-namespaces` naming this namespace | FR-006, SC-007 (R-06) |
| Claim mapping `username` or `uid` cannot be set (no field exists; see O-2) | FR-007 |
| CEL expressions compile (same compiler as authentication configuration) | FR-007, FR-008, FR-009 |
| Namespace count below operator limit (default 50) at create | FR-010 |

## Derived and in-memory entities (not stored)

### IssuerKey (per issuer settings, shared)

- **Identity**: `(issuer URL, discovery URL, SHA-256 of CA PEM, egress selector type)` (R-05, FR-025).
- **Fields**: `snapshot` (the last successfully parsed JWKS, atomic pointer; FR-026), `lastSuccess`, `lastError` (text and HTTP status, for status messages), `refcount` (federations using it), `onDemandLimiter` (1 per minute, burst 1 per issuer; D10).
- **Lifecycle**: Created on first federation reference. Refreshed every 10 minutes and on an unknown `kid` (rate-limited). Stopped and dropped when the refcount reaches zero.
- **Invariant**: A failed refresh never replaces the snapshot. Keys are discarded only when the issuer's federations are all removed.

### KeySnapshot

- **Fields**: `keys` (parsed JWKS by `kid`), `fetchedAt`, `sourceURL` (the `jwks_uri` used).
- **Used by**: The custom `oidc.KeySet` for signature verification (R-03).

### FederatedIdentity (derived per accepted request, not stored)

| Field | Value |
|-------|-------|
| `Name` | `system:serviceaccount:<sa-namespace>:<sa-name>` (FR-017) |
| `UID` | UID of the referenced SA as currently observed, or the last-seen UID during grace (R-07, D8) |
| `Groups` | `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>`, `system:authenticated`, plus mapped groups (FR-017) |
| `Extra` | `authentication.k8s.io/federation: ["<fed-namespace>/<fed-name>"]`, `authentication.kubernetes.io/credential-id: ["JTI=<jti>"]` (FR-018), plus mapped extra values |

Audit: the user and the `authentication.k8s.io/federation` extra reach the audit event through the normal user-extras path (FR-041).

### SAGraceTombstone (in-memory per apiserver)

- **Key**: `<namespace>/<name>` of the referenced ServiceAccount.
- **Fields**: `uid` (last seen), `lastSeen` (time of last observation or deletion).
- **Rules**: Created on SA deletion or when a federation sees the SA missing. Valid for 24 h from `lastSeen` (FR-035). Not persisted; lost on restart, which fails closed (R-07, O-3).

### FederationSubjectThrottle (in-memory per apiserver)

- **Key**: `(federation UID, subject)`.
- **Rule**: At most one `recentSubjects` status write per key per minute (D11). Reads are not throttled.

### Opt-in marker (on the referenced ServiceAccount, not a new type)

- **Key**: `authentication.kubernetes.io/federation-namespaces`
- **Value**: Comma-separated DNS-label namespace names, e.g. `ci-system,platform-tools`. Whitespace around items is trimmed. `*` is rejected (D6).
- **Read at**: Federation create and update (live GET), and during authentication (informer). A federation whose namespace is not listed fails `ServiceAccountFound` with a message naming the annotation key and this namespace (FR-006, FR-033).

## Status conditions

Both conditions use standard `metav1.Condition` fields: `type`, `status` (`True`, `False`, `Unknown`), `reason`, `message`, `observedGeneration`, `lastTransitionTime`.

### IssuerReady

| Status | Reason | Message contains |
|--------|--------|------------------|
| `True` | `Fetched` | Issuer URL and the JWKS source, e.g., `keys loaded from <jwks_uri> (N keys)` |
| `False` | `DiscoveryFailed` | URL fetched, HTTP status when there was a response, first 1 KiB of body, or dial/DNS/TLS error text (FR-028) |
| `False` | `JWKSFailed` | Same content for the JWKS URL |
| `False` | `NotYetFetched` | Pending message until the first fetch completes |

### ServiceAccountFound

| Status | Reason | Message contains |
|--------|--------|------------------|
| `True` | `Found` | `<namespace>/<name>` and that it is opted in when cross-namespace |
| `False` | `NotFound` | The looked-up `<namespace>/<name>`; if inside the grace window, that the last-seen identity is in use until the grace expires |
| `False` | `OptInMissing` | The annotation key and the federation namespace to add (FR-006) |

## State transitions

### Federation lifecycle

```text
Created (conditions Unknown)
  └─ validation fails ──► rejected at API call (no object stored)
  └─ validation passes ──► stored; IssuerKey refcount++; fetch starts
        ├─ IssuerReady=True, SAFound=True ──► Active (authenticates tokens)
        ├─ IssuerReady=False ──► Degraded (last-good keys still verify, if any)
        ├─ SAFound=False (NotFound, in grace) ──► Grace (authenticates as last-seen UID, ≤24 h)
        ├─ SAFound=False (NotFound, grace expired) ──► Inactive (rejects)
        └─ SAFound=False (OptInMissing) ──► Inactive (rejects within 60 s of opt-in removal)
Deleted ──► Inactive within 60 s on every apiserver; IssuerKey refcount-- (loop stops at 0)
```

### IssuerKey refresh

```text
Scheduled (10 min) ──► fetch discovery + JWKS
   ├─ success ──► snapshot replaced; lastSuccess = now; IssuerReady=True
   └─ failure ──► snapshot kept (D9, FR-026); lastError set; IssuerReady=False
Unknown kid on a token ──► if onDemandLimiter allows ──► fetch as above
                       └─ else ──► token rejected as unauthenticated (no fetch storm, D10)
```

### Token acceptance order (per request, FR-012..FR-016)

1. Operator authenticators run first; a token they accept is never evaluated here (FR-014).
2. Unverified `iss` matches no federation issuer ──► `(nil, false, nil)`.
3. For each matching federation in creation order:
   1. Signature verifies against the current snapshot (or refreshed on unknown `kid`, rate-limited).
   2. `exp`, `nbf`, `iat` valid with 60 s skew.
   3. `aud` intersects audiences (default audience if none set).
   4. `sub` matches subjects (or any, if empty).
   5. Claim validation rules pass.
   6. ServiceAccount is present or in grace, and opted in when cross-namespace.
   7. Claim mapping evaluates (failure ⇒ unauthenticated; counted, not a 5xx; spec edge case).
   If all pass ⇒ return FederatedIdentity, record subject (throttled).
4. No federation passes ⇒ unauthenticated.

## Relationships

- **Federation → Issuer**: many-to-one; federations with equal issuer settings share one IssuerKey (FR-025).
- **Federation → ServiceAccount**: many-to-one; one ServiceAccount may be referenced by many federations, possibly from several namespaces with opt-in.
- **Federation → RecentSubject**: one-to-many, bounded to 20.
- **ServiceAccount → Opt-in marker**: one annotation lists the namespaces allowed to reference it.
- **ServiceAccount → SAGraceTombstone**: at most one per `namespace/name`, present only while in grace.
