# Data Model: Namespaced Workload Identity Federation

Phase 1 output for [plan.md](./plan.md). Field-level REST contract and messages are in [contracts/api-v1alpha1.md](./contracts/api-v1alpha1.md).

## 1. WorkloadIdentityFederation (`authentication.k8s.io/v1alpha1`, namespaced, persisted)

Codegen tags: `+genclient`, `+k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, `+k8s:supportsSubresource=/status`. Resource `workloadidentityfederations`, short name `wif`.

### Spec

| Field | Type | Req | Rules | FR |
|-------|------|-----|-------|----|
| `issuer.url` | string | yes | `https`; no query, fragment or userinfo; ≠ any cluster ServiceAccount issuer | FR-002, FR-003, FR-006 |
| `issuer.discoveryURL` | string | no | `https`; ≠ `issuer.url`; same rules as structured authn | FR-002 |
| `issuer.certificateAuthority` | string (PEM) | no | must parse as ≥ 1 PEM certificate | FR-002, FR-003 |
| `audiences` | []string, `+listType=set` | no | ≤ 16 entries, non-empty, unique; empty ⇒ cluster audience | FR-004 |
| `subjects` | []string, `+listType=set` | yes | 1–64 entries; each non-empty, ≤ 1024 bytes; `*` only as last char; not bare `*` | FR-005 |
| `serviceAccountRef.name` | string | yes | DNS subdomain (ServiceAccount name rules) | FR-007 |
| `serviceAccountRef.namespace` | string | no | DNS label; empty ⇒ federation's namespace (not defaulted in storage, research R-7) | FR-007 |
| `claimValidationRules` | []ClaimValidationRule, `+listType=atomic` | no | Same shape/semantics as `apiserver.config.k8s.io` `ClaimValidationRule` (`claim`+`requiredValue` or `expression`+`message`) | FR-011 |
| `claimMappings.groups` | PrefixedClaimOrExpression | no | `claim`+`prefix` or `expression`; CEL compiled with the structured-authn compiler | FR-010, FR-012 |
| `claimMappings.extra` | []ExtraMapping, `+listType=map`, key `key` | no | key: domain-prefixed path, lowercase; not in `k8s.io`/`kubernetes.io` or subdomains; unique | FR-010, FR-013 |

`ClaimValidationRule`, `PrefixedClaimOrExpression` and `ExtraMapping` are new types in `authentication/v1alpha1` that mirror the field names and JSON tags of the `apiserver.config.k8s.io` types (config types are not served APIs and cannot be embedded). Conversion to `apiserver.JWTAuthenticator` happens in the authenticator, not in the API machinery.

There is deliberately no `username`, `uid` or `userValidationRules` field.

### Status

| Field | Type | Notes |
|-------|------|-------|
| `conditions` | []metav1.Condition, `+listType=map` key `type` | See condition table |
| `recentSubjects` | []RecentSubject, `+listType=map` key `subject`, ≤ 20 | `subject` string, `lastSeen` metav1.Time |

Status writes reset by strategy on main-resource updates; spec changes are ignored on `/status` updates. `metadata.generation` increments on spec change only.

### Conditions

| Type | Status/Reason | When | Message contract |
|------|---------------|------|------------------|
| `IssuerReady` | `True`/`Ready` | discovery + JWKS fetched, ≥ 1 usable key | names issuer URL |
| `IssuerReady` | `False`/`<Category>` | fetch failed | URL fetched, HTTP status (if any), content type, byte size, category, one-line hint — never body, IPs, or policy text ([contracts/issuer-fetch-policy.md](./contracts/issuer-fetch-policy.md)) |
| `IssuerReady` | `Unknown`/`Pending` | first fetch not finished | — |
| `ServiceAccountFound` | `True`/`Found` | SA exists (and consent, if cross-namespace) | — |
| `ServiceAccountFound` | `False`/`ServiceAccountNotFound` | same-namespace SA missing | names SA |
| `ServiceAccountFound` | `False`/`TargetUnavailable` | cross-namespace SA *or* consent missing | fixed text: target namespace must contain the ServiceAccount and a consent naming this federation |
| `Ambiguous` | `True`/`MultipleFederationsMatched` | a token passed this and ≥ 1 other federation with a different SA, within last 10 min | fixed text, no other federation identity |
| `CrossClusterReplayable` | `True`/`SharedAudience` | a listed audience is cluster-independent | warning text (FR-004) |
| `SubjectPrefixWarning` | `True`/`PrefixWithoutDelimiter` | a prefix entry's char before `*` is not `/` or `:` | lists offending entries (owner's own data) |

All conditions set `observedGeneration`.

### State transitions

```text
created ──► IssuerReady=Unknown ──fetch ok──► IssuerReady=True ◄──refresh ok──┐
                    │                              │                          │
                    └──fetch fail──► IssuerReady=False ──refresh ok───────────┘
spec update (generation++) ──► evaluator rebuilt; issuer ref moved if issuer triple changed
deleted ──► evaluator removed; issuer refcount-- (loop stops at 0)
```

Authentication through a federation is possible only while: object exists ∧ feature enabled ∧ issuer key snapshot present ∧ SA exists ∧ (same namespace ∨ consent exists).

## 2. WorkloadIdentityFederationConsent (`authentication.k8s.io/v1alpha1`, namespaced, persisted)

Lives in the **target** namespace. No status subresource.

| Field | Type | Req | Rules |
|-------|------|-----|-------|
| `spec.federation.namespace` | string | yes | DNS label; ≠ consent's own namespace (same-namespace consent is meaningless, rejected with explanation) |
| `spec.federation.name` | string | yes | DNS subdomain |
| `spec.serviceAccountName` | string | yes | DNS subdomain |

Matching: consent in namespace `T` authorizes federation `F` iff `F.spec.serviceAccountRef.namespace == T` ∧ `F.namespace == spec.federation.namespace` ∧ `F.name == spec.federation.name` ∧ `F.spec.serviceAccountRef.name == spec.serviceAccountName`. Indexed in the authenticator by `"<fedNS>/<fedName>/<sa>"` per target namespace.

Consent is a separate object rather than a field on the federation so that write access to it follows RBAC in the target namespace (FR-008, FR-037).

## 3. ServiceAccount (existing, `v1`)

Read-only from the feature's perspective. Lookup by `(namespace, name)` through the API server's ServiceAccount lister on every authentication; `metadata.uid` becomes the user UID. Absence ⇒ no authentication (no grace).

## 4. Issuer state (in memory, `pkg/kubeapiserver/authenticator/federation/issuer`)

| Field | Notes |
|-------|-------|
| key | `(url, discoveryURL, sha256(certificateAuthority))` |
| refcount | number of federations referencing the key |
| keys | immutable snapshot of JWKS (by `kid`), swapped atomically |
| lastOutcome | category, fetched URL, HTTP status, content type, size, time — no body |
| refreshLimiter | `rate.Limiter` for unknown-kid refreshes |
| client | hardened `http.Client` built from operator policy + CA |

Lifecycle: created on first reference (immediate fetch), refreshed every 10 min ± jitter, destroyed at refcount 0.

## 5. Federation evaluator (in memory, per federation generation)

Built from a federation object on add/update: resolved audiences, compiled subject matcher (exact set + sorted prefixes), `oidc` authenticator constructed with the shared KeySet, target SA ref, sort key `(creationTimestamp, namespace, name)`. Index: `iss → []evaluator` sorted by sort key. Replaced atomically on update; removed on delete.

## 6. Operator federation policy (kube-apiserver flags)

See [contracts/kube-apiserver-flags.md](./contracts/kube-apiserver-flags.md). Static for the process lifetime in alpha.

| Setting | Default |
|---------|---------|
| max federations per namespace | 50 |
| max distinct issuers | 500 |
| cluster audience | `https://<external-host>` |
| allowed issuers (hosts / URL prefixes) | empty ⇒ any host passing IP rules |
| allowed private CIDRs | none |
| in-cluster issuer hosts | none |

## Relationships

```text
WorkloadIdentityFederation (ns A) ──serviceAccountRef──► ServiceAccount (ns A or B)
            │                                                 ▲
            │ (if B ≠ A) requires                              │ names
            ▼                                                 │
WorkloadIdentityFederationConsent (ns B) ── federation=A/name, serviceAccountName ──┘
            │
            └─ issuer triple ──► Issuer state (shared, refcounted)
```
