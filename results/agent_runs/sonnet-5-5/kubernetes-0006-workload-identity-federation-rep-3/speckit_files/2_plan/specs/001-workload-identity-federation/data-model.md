# Data Model: Namespaced Workload Identity Federation

Public type: `k8s.io/api/authentication/v1alpha1` (`authentication.k8s.io/v1alpha1`, kind
`WorkloadIdentityFederation`, resource `workloadidentityfederations`, short name `wif`, namespaced).
Field-level contract: [contracts/api-v1alpha1.md](contracts/api-v1alpha1.md).

## Entities

### WorkloadIdentityFederation

| Field | Type | Req | Rules (spec ref) |
|---|---|---|---|
| `spec.issuer.url` | string | yes | `https` URL, no userinfo/fragment, not equal to a local SA issuer or operator JWT issuer (R4). Need not be unique (FR-002) |
| `spec.issuer.discoveryURL` | string | no | `https` URL; default `{url}/.well-known/openid-configuration` |
| `spec.issuer.certificateAuthority` | string | no | PEM bundle; must parse (FR-002) |
| `spec.audiences` | []string | no | non-empty entries, unique, ≤ 10; empty ⇒ `kubernetes.io/workload-identity` (FR-003) |
| `spec.subjects` | []string | no | each non-empty, exact or ending in single trailing `*`; `*` only last; ≤ 50 entries, ≤ 512 chars; empty ⇒ any subject with an API warning (FR-004, A3) |
| `spec.serviceAccountRef.name` | string | yes | DNS label (FR-005) |
| `spec.serviceAccountRef.namespace` | string | no | defaults to the federation's namespace; defaulting is applied on write so storage always has it |
| `spec.claimMappings.groups` | `{claim,prefix,expression}` | no | same validation as authn config groups mapping (FR-006) |
| `spec.claimMappings.extra` | []`{key,valueExpression}` | no | key must be domain-prefixed path, not in `*.k8s.io`/`*.kubernetes.io` reserved namespaces (FR-013), unique; ≤ 32 |
| `spec.claimValidationRules` | []`{expression,message}` | no | CEL compile-checked; ≤ 64 (FR-006) |
| `status.conditions` | []metav1.Condition | — | `IssuerReady`, `ServiceAccountFound` (FR-019) |
| `status.recentSubjects` | []`{subject,lastSeen}` | — | ≤ 20 distinct, newest first (FR-020) |
| `status.federationCreator` | `{username,uid,groups,extra}` | — | system-set only (A11, R7); immutable by clients |

No `username`/`uid` mapping fields exist (FR-006). `spec.paused` is not added (A8).

**Validation beyond field rules**
- Update of `spec` re-runs all validation including consent (cross-namespace) and re-stamps
  `status.federationCreator` with the updating user.
- Static reserved-value detection (A5): a `claim`+`prefix` groups mapping with prefix starting
  `system:` is rejected; expression mappings are checked at request time and dropped (never
  rejected statically, because the result is data-dependent).
- Cap: creation rejected when namespace already holds the operator-configured number (FR-007).
- Cross-namespace consent: `federate` on target SA (R7).

**State transitions** (per-object lifecycle as seen by the engine)

```text
Created ──► Indexed (informer synced) ──► Active (IssuerReady=True ∧ ServiceAccountFound=True ∧ consent ok)
   │                   │                         │
   │                   └── IssuerReady=False ────┤ (tokens rejected: no verified keys)
   │                   └── ServiceAccountFound=False ─┤ (tokens rejected, FR-012)
   └── Updated ──► purge cache for federation UID, re-index, re-consent
   └── Deleted ──► removed from index, cache purged, issuer entry ref-count−1
```

### Issuer (in-memory, not persisted)

Key: `(url, discoveryURL, sha256(ca))`. Holds: JWKS key set, last fetch result
(`ok | message ≤ ~1 KiB + URL`), last fetch time, reference count, fetch-loop cancel func, unknown-kid
rate limiter. Shared by all federations with the same key (FR-016); a change to one federation's other
fields never touches it (edge case "changes do not affect the other's results").

### Verified-identity cache entry (in-memory)

| Field | Notes |
|---|---|
| key | `(federation UID, federation resourceVersion, SA UID, claimsHash)`; `claimsHash` = SHA-256 of canonical JSON of verified claims minus `exp`,`nbf`,`iat`,`jti` |
| value | evaluated groups, extra (post reserved-value filtering), pass/fail of validation rules |
| expiry | `min(now+operator TTL, token exp)`; evaluated against the **current** token's `exp` at insert |
| invalidation | federation update/delete (by UID), SA delete (by SA UID), TTL, capacity eviction (LRU, 10 000 entries) |

Entries are only created/read after signature and time-claim verification of the presented token.

### Consent cache entry (in-memory)

`(federation UID, resourceVersion, SA UID) → allowed`, TTL 30 s (< 60 s revocation SLO).

### Subject seen

`{subject (≤256 chars), lastSeen}`; in-memory LRU 20 per federation per API server, flushed to
`status.recentSubjects` at most every 60 s, merged by newest `lastSeen`.

### Resulting user (derived, FR-011)

`name=system:serviceaccount:<ns>:<sa>`, `uid=<SA UID>`,
`groups=[system:serviceaccounts, system:serviceaccounts:<ns>, system:authenticated] ∪ mapped(non-system:)`,
`extra = mapped(non-reserved) ∪ {authentication.k8s.io/federation: [<fedNS>/<fedName>],
authentication.kubernetes.io/credential-id: [JTI=<jti>] (only if jti present)}`.
Reserved keys cannot be set by mappings (FR-013). Audit shows user plus these extras (FR-015).

## Relationships

- Federation → ServiceAccount: by name reference, resolved per request through the lister, not an owner
  reference (cross-namespace allowed).
- Federation ⇄ Issuer: many-to-one via the key triple.
- Federation → creator: system-recorded identity used for use-time consent.
