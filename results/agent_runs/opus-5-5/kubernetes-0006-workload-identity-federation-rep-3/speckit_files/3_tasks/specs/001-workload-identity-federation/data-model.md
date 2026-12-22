# Data Model: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persisted entities are Kubernetes API objects in `authentication.k8s.io/v1alpha1`. The external types go in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and the internal types in `pkg/apis/authentication/types.go`. Operator policy lives in the `AuthenticationConfiguration` file ([contracts/authentication-configuration.md](./contracts/authentication-configuration.md)). Runtime-only state lives in kube-apiserver memory.

---

## 1. WorkloadIdentityFederation (persisted, namespaced)

| Property | Value |
|----------|-------|
| Group/Version/Kind | `authentication.k8s.io/v1alpha1`, `WorkloadIdentityFederation` |
| Resource / short name | `workloadidentityfederations` / `wif` |
| Scope | Namespaced |
| Subresources | `status` |
| Gate | `WorkloadIdentityFederation` + `--runtime-config=authentication.k8s.io/v1alpha1=true` |
| Owner | Namespace admin (`admin` aggregated role) |

### Spec

| Field | Type | Req | Validation (FR) |
|-------|------|-----|-----------------|
| `issuer.url` | string | ✔ | `https`, no query/fragment/userinfo, ≤ 2048 B; same rules as `JWTAuthenticator.issuer.url` (FR-002). **Not** unique. |
| `issuer.discoveryURL` | string | | `https`, differs from `url`, no query/fragment/userinfo (FR-002). |
| `issuer.certificateAuthority` | string (PEM) | | Parses as ≥1 X.509 cert, ≤ 64 KiB (FR-002, FR-023). |
| `audiences` | []string (set) | | ≤ 16, each non-empty ≤ 256 B, unique. Empty means effective `["kubernetes.io/workload-identity"]` (FR-003). |
| `subjects` | []string (set) | ✔ | 1–64 entries, each ≤ 512 B, unique. Exact value, or non-empty prefix + one trailing `*`. Reject `""`, `"*"`, any `*` not in last position. **Warning** if the char before `*` ∉ {`:`, `/`} (FR-005). |
| `serviceAccountRef.name` | string | ✔ | DNS-1123 label (FR-006). |
| `serviceAccountRef.namespace` | string | | DNS-1123 label. Defaults to the object's namespace (defaulting stores it explicitly) (FR-006). |
| `claimValidationRules[]` | `ClaimValidationRule` | | Same struct and validation as `apiserver.ClaimValidationRule` (`claim`/`requiredValue` xor `expression`/`message`), ≤ 16 (FR-009). |
| `claimMappings.groups` | `PrefixedClaimOrExpression` | | Same struct as structured authn. `claim` with empty/unset `prefix` means auto-prefix `wif:<ns>:`. Non-empty static `prefix` must be `wif:<ns>:` or a granted prefix; never `system:` (FR-010, FR-011, research R13). |
| `claimMappings.extra[]` | `ExtraMapping` | | Same struct and validation. Keys under `kubernetes.io`, `k8s.io` and subdomains rejected (this explicitly covers `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id`). ≤ 16 (FR-011). |

There are deliberately **no** `claimMappings.username`, `claimMappings.uid`, `userValidationRules` or `egressSelectorType` fields (FR-010, FR-025: egress is derived from the host).

Cross-object validation at create/update (strategy, not pure field validation):
- Namespace has fewer than `maxFederationsPerNamespace` federations (create only), or `Forbidden` naming the limit and config field (FR-012).
- When `serviceAccountRef.namespace == metadata.namespace`, the requester must be authorized for `create serviceaccounts/token` on that SA (research R9).
- Static group prefix allowed for this namespace under current operator policy (FR-011).
- All CEL expressions compile with the shared authentication CEL compiler and stay within its cost limits (FR-009, FR-010).
- Same-namespace static overlap with another federation (same issuer URL, intersecting effective audiences, intersecting subject patterns) produces a **warning** (research R8).

### Status (written only by kube-apiserver via `/status`)

| Field | Type | Notes |
|-------|------|-------|
| `conditions[]` | `[]metav1.Condition` (listType=map, key `type`) | ≤ 8. Types below. |
| `recentSubjects[]` | `[]{subject string, lastSeen metav1.Time}` (listType=map, key `subject`) | ≤ 20 most recent distinct `sub` values, newest first (FR-031). |
| `observationsUpdateTime` | `metav1.Time` | Coalescing marker: at most one observation flush per federation per minute (research R10). |
| `issuerConfigurationHash` | string | First 12 hex chars of the issuer-config key, so users can see which federations share a fetch loop (FR-022). No secret material. |

**Condition types**

| Type | True when | False reasons (examples) |
|------|-----------|--------------------------|
| `IssuerReady` | Latest discovery + JWKS fetch for this issuer configuration succeeded and yielded ≥1 usable key | `DNSFailure`, `ConnectionRefused`, `Timeout`, `TLSVerificationFailed`, `DestinationNotPermitted`, `RedirectNotPermitted`, `TooManyRedirects`, `NonSuccessStatus`, `ResponseNotJSON`, `ResponseTooLarge`, `DiscoveryIssuerMismatch`, `MissingJWKSURI`, `InvalidKeySet`, `NoUsableKeys` (FR-027). The message has the requested URL, final URL, HTTP status, content type and a classified reason, and **never body bytes** (FR-028). |
| `ServiceAccountFound` | Referenced SA exists | `ServiceAccountNotFound` (FR-030, User Story 2.2/2.3) |
| `ServiceAccountAllowed` | Same-namespace ref, or a matching grant exists in the target namespace | `GrantNotFound`. Message names the target namespace and the grant needed (FR-030, User Story 4.1) |
| `Conflicting` | A token was accepted by this and ≥1 other federation within the last 10 min | `Conflict`. Message lists the other federations' `<ns>/<name>` (≤ 5, then "and N more") (FR-014) |
| `ClaimMappingValid` | No runtime mapping failure within the last 10 min | `GroupPrefixNotAllowed`, `SystemGroupNotAllowed`, `MappingEvaluationFailed` (FR-011) |

### State transitions

```text
              create (valid)
                   │
                   ▼
  ┌────────── IssuerReady=Unknown ───────────┐
  │   first fetch ok        first fetch fails│
  ▼                                          ▼
IssuerReady=True ◄──── refresh ok ──── IssuerReady=False(reason)
       │  ────── refresh fails ───────────►  │
       └─ spec.issuer change → new config key → Unknown (new loop / joins existing)

ServiceAccountFound:  SA add → True ; SA delete → False (auth fails, ≤60 s) ; SA recreate → True (new UID used)
ServiceAccountAllowed: grant add/remove in target ns → True/False (cross-ns only; auth follows ≤60 s)
Conflicting:          conflict observed → True ; 10 min quiet → False
ClaimMappingValid:    runtime mapping error → False ; 10 min quiet → True
```

Authentication succeeds through a federation only when, *for the presented token*: the signature verifies against this federation's issuer-config keys, the time claims pass, aud ∩ effective audiences ≠ ∅, `sub` matches a pattern, the claim validation rules pass, all mapped groups are allowed, the SA exists, the grant exists (cross-ns), and **no other federation also accepts**. The conditions are informational. Authentication never reads status.

---

## 2. WorkloadIdentityFederationGrant (persisted, namespaced) — cross-namespace allowance

| Property | Value |
|----------|-------|
| GVK | `authentication.k8s.io/v1alpha1`, `WorkloadIdentityFederationGrant` |
| Resource / short name | `workloadidentityfederationgrants` / `wifgrant` |
| Scope | Namespaced. Lives in the **ServiceAccount's** namespace |
| Subresources | none |
| Owner | Target namespace admin who can already obtain credentials for the SA |

### Spec

| Field | Type | Req | Validation |
|-------|------|-----|------------|
| `serviceAccountName` | string | ✔ | DNS-1123 label. |
| `federations[]` | `[]{namespace string, name string}` (listType=map, keys `namespace`,`name`) | ✔ | 1–32 entries. `namespace` DNS-1123 label and ≠ grant namespace (same-namespace refs need no grant). `name` DNS-1123 subdomain. |

Authorization (policy-based storage wrapper, FR-007):
- **Create**: requester must be authorized for `create` on `serviceaccounts/token` for `serviceAccountName` in the grant's namespace.
- **Update**: same check on the new `serviceAccountName` and, if it changed, the old one too.
- **Delete**: RBAC only.

No status. Its effect shows up as `ServiceAccountAllowed` on the referencing federation(s).

Several grants may name the same SA. A federation is allowed if **any** grant in the target namespace lists it for that SA.

---

## 3. Operator federation policy (file-based, cluster-scoped)

The `AuthenticationConfiguration.workloadIdentityFederation` stanza. Full schema in [contracts/authentication-configuration.md](./contracts/authentication-configuration.md).

| Field | Default | Validation |
|-------|---------|------------|
| `maxFederationsPerNamespace` | 50 | 1–1000 |
| `cacheTTL` | 10s | 0 (disabled) – 5m |
| `issuerNetworkPolicy.allowedCIDRs[]` | `[]` → public-only | Valid CIDRs |
| `issuerNetworkPolicy.allowedHostSuffixes[]` | `[]` | Lower-case DNS suffixes starting with `.` or an exact host. Needed for `.svc` destinations |
| `groupPrefixGrants[]{prefix, namespaces[]}` | `[]` | `prefix` non-empty, ends with `:`, not `system:*` or `wif:*`. `namespaces` 1–1000 DNS labels |

The policy is held in an `atomic.Pointer` and shared by the authenticator, the issuer manager and the federation strategy. It's swapped on authentication-config reload. Effect: new fetches and new authentications use the new policy right away. A narrowed network policy marks affected issuer configs for an immediate re-fetch.

**Always-blocked set when the default (public-only) applies**: `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.0.0.0/24`, `192.168.0.0/16`, `198.18.0.0/15`, `224.0.0.0/4`, `240.0.0.0/4`, `::/128`, `::1/128`, `fc00::/7`, `fe80::/10`, `ff00::/8`, IPv4-mapped forms of all of the above, plus the cluster Service and Pod CIDRs (`--service-cluster-ip-range`, plus pod CIDRs when known). `allowedCIDRs` entries override the block for exactly those ranges.

---

## 4. Issuer configuration state (runtime, per kube-apiserver)

| Field | Notes |
|-------|-------|
| `key` | `sha256(url ‖ 0x00 ‖ discoveryURL ‖ 0x00 ‖ caPEM)` |
| `refs` | Set of federation UIDs using it; loop stops when empty |
| `keySet` | Parsed JWKs (`kid` → key), implements `oidc.KeySet` |
| `limiter` | `rate.NewLimiter(0.1, 3)`, refuse-not-queue for unknown-`kid` refreshes |
| `lastObservation` | `{requestedURL, finalURL, httpStatus, contentType, reason, time}`, no body |
| `nextRefresh` | now + 10 min ± 10 % jitter |

Relationships: 1 issuer configuration ← N federations (FR-022).

---

## 5. Compiled federation (runtime)

Built from each federation by the informer handler: the effective audiences set, compiled subject matchers (exact set + prefix list), the `oidc` verifier built with `Options{WorkloadIdentityFederation: true, KeySet: shared}` (CEL precompiled), a resolved SA ref, and `generation`. Indexed by `issuer.url`.

## 6. Authentication cache entry (runtime)

| Field | Notes |
|-------|-------|
| key | `HMAC-SHA256(processKey, token)` |
| `resp` | `*authenticator.Response` |
| `expiresAt` | `min(insert + cacheTTL, token exp)` |
| `deps` | `{fedUID, fedGeneration, saUID, grantUID?, grantRV?}`, all re-checked on hit against informers |

---

## 7. ServiceAccount (existing, read-only for this feature)

Read via the kube-apiserver's shared informer. The only identity a federated token can produce (FR-017). No schema change.

---

## Relationships

```text
WorkloadIdentityFederation (ns A) ──serviceAccountRef──► ServiceAccount (ns B)
         │                                                   ▲
         │ (if A ≠ B) must be listed by                      │ names
         └──────────────────────────► WorkloadIdentityFederationGrant (ns B)

WorkloadIdentityFederation ──N:1──► Issuer configuration state (by url+discoveryURL+CA)
Operator policy ──governs──► fetch destinations, group prefixes, per-ns limit, cache TTL
```
