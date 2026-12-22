# Data Model: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persisted entities live in etcd through the kube-apiserver registry. In-memory entities live only inside each kube-apiserver process. The Go type contract is in [contracts/workloadidentityfederation-api.md](./contracts/workloadidentityfederation-api.md).

---

## 1. WorkloadIdentityFederation (persisted, namespaced)

`authentication.k8s.io/v1alpha1`, resource `workloadidentityfederations`, short name `wif`, subresource `status`. Storage version `v1alpha1`. Internal type `pkg/apis/authentication.WorkloadIdentityFederation`.

### Spec

| Field | Type | Required | Default | Validation (create & update) | Source |
|---|---|---|---|---|---|
| `issuer.url` | string | yes | — | `https` URL, no fragment/query/userinfo, ≤ 2048 bytes; same rules as `AuthenticationConfiguration` issuer URL; not a reserved issuer (R16) | FR-002, FR-012 |
| `issuer.discoveryURL` | string | no | — | `https` URL; must differ from `issuer.url` (same rule as structured authn) | FR-002 |
| `issuer.certificateAuthority` | string | no | — | PEM, ≥ 1 parseable certificate, ≤ 64 KiB | FR-002 |
| `audiences` | []string (set) | no | `[]` (effective `["kubernetes.io/workload-identity"]`) | ≤ 16 items, each non-empty ≤ 512 bytes, unique | FR-003 |
| `subjects` | []string (set) | **yes** | — | 1-64 items, unique; grammar R13 | FR-004 |
| `serviceAccountRef.name` | string | yes | — | DNS-1123 label | FR-005 |
| `serviceAccountRef.namespace` | string | no | federation namespace (defaulted on create) | DNS-1123 label; authorization/consent R3 | FR-005, FR-006 |
| `claimValidationRules` | []ClaimValidationRule | no | — | ≤ 16; same semantics as `AuthenticationConfiguration.jwt[].claimValidationRules` | FR-010 |
| `claimMappings.groups` | PrefixedClaimOrExpression | no | — | `claim`+`prefix` xor `expression`; requires `allowedGroupPrefixes`; static prefix check (R15) | FR-007, FR-008 |
| `claimMappings.extra` | []ExtraMapping | no | — | ≤ 16; key/expression rules from structured authn; reserved domains rejected | FR-007, FR-009 |

`audiences` is **not** defaulted into the stored object. The empty list means "default audience". Keeping the default out of storage lets a future release change how defaults are presented without rewriting stored objects.

`serviceAccountRef.namespace` **is** defaulted on create, so that a stored object always says explicitly which namespace it targets. That makes `kubectl get -o yaml` and audit unambiguous.

**ClaimValidationRule**: `claim` + `requiredValue`, or `expression` + optional `message`. Mirrors `apiserver.ClaimValidationRule`.

**PrefixedClaimOrExpression**: `claim` + `prefix` (prefix required when claim set), or `expression`.

**ExtraMapping**: `key` (domain-prefixed path, lowercase) + `valueExpression`.

Username and UID mappings are intentionally absent (FR-007).

### Status

| Field | Type | Writer | Notes |
|---|---|---|---|
| `observedGeneration` | int64 | condition controller | |
| `conditions` | []metav1.Condition, listType=map key `type` | see below | |
| `recentSubjects` | []RecentSubject, listType=map key `subject`, ≤ 20 | observation flusher (every API server) | sorted by `lastSeen` desc |

**RecentSubject**: `subject` (string, truncated to 512 bytes), `lastSeen` (metav1.Time).

### Conditions

| Type | Status/Reason values | Writer | Message content |
|---|---|---|---|
| `IssuerReady` | `True`/`KeysFetched`; `False`/`DiscoveryFailed`, `KeySetFailed`, `IssuerMismatch`, `NoUsableKeys`, `DestinationNotAllowed`, `IssuerLimitExceeded`, `IssuerReserved`; `Unknown`/`Pending` | condition controller (leader) | URL fetched, HTTP status, content type, size, categorized reason, or DNS/connection/TLS error text; last successful refresh time. Never the response body (FR-026) |
| `ServiceAccountFound` | `True`/`Found`; `False`/`NotFound`, `ConsentMissing`, `ConsentWithdrawn` | condition controller (leader) | which ServiceAccount, and for consent the annotation to set |
| `Ambiguous` | `True`/`ConflictingFederations`; `False`/`NoConflict` (or absent) | flusher sets True; controller clears after 10 min quiet | count of other conflicting federations + recommendation; no foreign references (R14) |
| `MappingValid` | `True`/`Valid`; `False`/`DisallowedGroup`, `EvaluationError` | flusher sets False; controller resets to True after 10 min quiet or on new generation | the disallowed group (≤ 256 bytes) and why, or CEL error (R15) |

### Lifecycle and state transitions

```text
          create (strategy: validate, authz/consent, limit, reserved issuer)
                    │
                    ▼
   ┌─────────── Pending ───────────┐   IssuerReady=Unknown
   │  (issuer admitted to cache?)  │
   │ no: IssuerLimitExceeded       │ yes: first fetch
   ▼                               ▼
NotReady ◀──fetch fails── Ready ──fetch ok──▶ Ready (IssuerReady=True)
 (IssuerReady=False)        │   ▲                │
   ▲  └──fetch ok──────────▶┘   │                │ SA deleted / consent withdrawn
   │                            │                ▼
   │                     SA recreated     ServiceAccountFound=False
   │                     / consent back   (authentication fails, FR-021)
   │
spec update ─▶ generation++ ─▶ conditions recomputed; evaluation reuse for old resourceVersion unreachable
delete / namespace delete ─▶ removed from index (informer event) ─▶ tokens rejected (≤ 60 s, FR-019)
```

A federation **authenticates** only when it's in the index, its issuer is admitted and has a key set, its ServiceAccount exists and (cross-namespace) consent holds. Conditions *report* this state but aren't consulted at authentication time: the authenticator reads the same underlying facts directly, so a stale status can't grant access.

### Update rules

- Every spec update goes through the same authz/consent check as create (R3). Otherwise a user granted only `update` on federations could widen `subjects` or change mappings for a ServiceAccount they can't obtain tokens for. Metadata-only updates (labels, annotations, finalizers) and status updates skip it.
- The main resource ignores status changes. The `/status` subresource ignores spec changes. This is the standard `PrepareForUpdate` split.
- `metadata.generation` increments on spec changes only.

---

## 2. ServiceAccount consent (existing resource, new annotation)

| Item | Value |
|---|---|
| Annotation key | `authentication.k8s.io/workload-identity-federation-allowed-namespaces` |
| Value | comma-separated namespace names; whitespace trimmed; invalid entries ignored (reported in the federation's `ServiceAccountFound` message) |
| Who can set it | anyone with `update`/`patch` on the ServiceAccount (`admin`, `edit` by default) |
| Read by | registry strategy (create/update), authenticator (every authentication, through the informer cache with the parsed set memoized per ServiceAccount resourceVersion), condition controller |

Same-namespace federations don't need the annotation when the creator can create tokens for the ServiceAccount (R3).

---

## 3. Issuer (in-memory, per API server)

Identity: `IssuerKey{URL, DiscoveryURL, CAHash [32]byte}`.

| Field | Description |
|---|---|
| `refCount` | number of admitted federations using the key |
| `admittedAt`, `orderKey` | oldest federation creationTimestamp + ns/name; used for the cap (R11) |
| `keys` | `atomic.Pointer[jose.JSONWebKeySet]`; nil until the first successful fetch |
| `lastRefresh` | time of the last successful JWKS fetch |
| `lastResult` | `FetchResult{URL, Document, HTTPStatus, ContentType, Size, Reason, ErrText, At}` |
| `refreshLimiter` | `rate.Limiter(0.1/s, burst 3)` for unknown-`kid` refresh; refuses when empty |
| `sf` | `singleflight.Group` collapsing concurrent refreshes |
| `client` | destination-policy `http.Client` (R7) bound to the CA |

States: `Pending → Ready ⇄ Stale (last fetch failed, keys still served) → Closed (refCount 0)`. With no keys ever fetched, tokens for the issuer are rejected with result `unavailable`.

---

## 4. Federation index (in-memory)

`atomic.Pointer[index]`, rebuilt on informer events (debounced 100 ms, coalesced):

- `byIssuer map[string][]*compiledFederation`, keyed by `spec.issuer.url` exactly.
- `compiledFederation{uid, resourceVersion, namespace, name, creationTimestamp, issuerKey, audiences set, exactSubjects set, prefixSubjects []string, saNamespace, saName, crossNamespace bool, celMapper, reusable bool, referencedClaims []string}`.

Federations whose CEL fails to compile at index time can't happen for objects that passed validation in this version. After a downgrade or version skew they could, so such federations are skipped and get `MappingValid=False`/`EvaluationError`.

---

## 5. Evaluation reuse entry (in-memory)

Key: sha256 over `federation UID, federation RV, SA UID, SA RV, canonical JSON of referencedClaims` (R8).
Value: `{groups []string, extra map[string][]string, rulesPassed bool, failureMessage string, expiresAt time.Time}`.
Bounded LRU, default 10 000 entries. `expiresAt = min(now + maxResultReuseLifetime, token exp)`.

---

## 6. Recent-subject observation buffer (in-memory, per API server)

`map[federationUID]{nsName, subjects map[string]time.Time (cap 20, evict oldest), ambiguousCount int, ambiguousAt time, disallowedGroup string, disallowedAt time, dirty bool}`. Flushed every 30 s ± 10 % jitter (R12). Dropped for federations no longer in the index.

---

## 7. Operator settings (config file)

`apiserver.config.k8s.io/v1alpha1`, kind `WorkloadIdentityFederationConfiguration`. Schema in [contracts/operator-configuration.md](./contracts/operator-configuration.md). Loaded once at startup. Validation as in research R10.

---

## Relationships

```text
Namespace 1 ──< WorkloadIdentityFederation >── 1 ServiceAccount (by ns/name, may be in another namespace with consent)
WorkloadIdentityFederation >── 1 Issuer (shared by IssuerKey)
WorkloadIdentityFederation 1 ──< RecentSubject (≤ 20, in status)
WorkloadIdentityFederationConfiguration (cluster, file) ── constrains ── all federations
```

## Requirement traceability

| Requirement | Entity/field |
|---|---|
| FR-001 | resource registration, gate |
| FR-002 – FR-005 | spec fields above |
| FR-006 | ServiceAccount consent annotation + strategy authz |
| FR-007 – FR-010 | `claimMappings`, `claimValidationRules` |
| FR-011, FR-012, FR-025, FR-031 | operator settings |
| FR-013 – FR-021 | federation index, issuer, evaluation reuse |
| FR-022 – FR-024 | issuer |
| FR-026 – FR-028 | status conditions, recent subjects |
