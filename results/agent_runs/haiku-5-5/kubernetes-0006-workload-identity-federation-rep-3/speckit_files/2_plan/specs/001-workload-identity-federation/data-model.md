# Data Model: Namespaced Workload Identity Federation

Entities come from the spec's Key Entities. Field names are the v1alpha1 JSON names. The full wire contract is in [contracts/api.md](contracts/api.md).

## Federation (`WorkloadIdentityFederation`)

Namespaced. Short name `wif`. Status subresource `status`.

### Spec

| Field | Type | Required | Rules |
|---|---|---|---|
| `issuer.url` | string | yes | Must be `https`. Must not equal a configured `--service-account-issuer` (R5). |
| `issuer.discoveryURL` | string | no | Same meaning as `AuthenticationConfiguration` `issuer.discoveryURL`. |
| `issuer.certificateAuthority` | string | no | PEM. Same meaning as `AuthenticationConfiguration`. |
| `audiences` | []string | no | Empty means `kubernetes.io/workload-identity` only (FR-004). |
| `subjects` | []string | no | Exact or `prefix*`. Empty means any subject (FR-005). Empty entries rejected. |
| `serviceAccountRef.name` | string | yes | DNS label (FR-010). |
| `serviceAccountRef.namespace` | string | no | Defaults to the federation's namespace (FR-006). |
| `claimMappings.groups` | PrefixedClaimOrExpression | no | Same semantics as `AuthenticationConfiguration`. |
| `claimMappings.extra` | []ExtraMapping | no | Same semantics as `AuthenticationConfiguration`. |
| `claimMappings.username`, `claimMappings.uid` | — | — | Rejected. Identity comes from the ServiceAccount (FR-008). |
| `claimValidationRules` | []ClaimValidationRule | no | Same semantics as `AuthenticationConfiguration` (FR-009). CEL must compile. |

**Invariants**

- `metadata.namespace` is the federation namespace. Namespace-scoped name uniqueness applies.
- Federations in one namespace are capped by `--workload-identity-federation-max-per-namespace` (default 50). The cap is best-effort under concurrency (R11).
- Multiple federations may share an issuer definition (FR-003).

### Status

| Field | Type | Written by | Notes |
|---|---|---|---|
| `conditions[type=IssuerReady]` | Condition | controller | `True` after a successful discovery and key fetch. `False` otherwise, with the message format in [contracts/api.md](contracts/api.md#issuerready). |
| `conditions[type=ServiceAccountFound]` | Condition | controller | `True` when the SA exists, is consented if cross-namespace, and is within grace. |
| `recentSubjects[]` | `{subject, lastSeenTime}` | controller (coalesced) | Last 20 distinct subjects that authenticated. Refused subjects are excluded (FR-034). |
| `serviceAccountLastSeenUID` | string | controller | UID of the SA last observed. Used for FR-026. |
| `serviceAccountLastSeenTime` | timestamp | controller | Start of the grace window (R12). |
| `issuerLastRefreshTime` | timestamp | controller | Shown in `IssuerReady` message on success (User Story 2). |

## Issuer definition (derived)

Not a stored object. The triple `(issuer.url, issuer.discoveryURL, issuer.certificateAuthority)`, hashed into a key.

| Attribute | Notes |
|---|---|
| `key` | SHA-256 over the triple. Shared by every federation with the same triple (FR-030). |
| `keySet` | One `oidc.RemoteKeySet`. |
| `discovery` | Resolved `jwks_uri` and issuer string. |
| `lastFetch` | Time, status, and error text for `IssuerReady`. |
| `state` | `Unfetched` → `Ready` ↔ `Failing`. Previously fetched keys stay usable while `Failing` until they expire from the refresh policy (Edge Cases). |

**Refresh policy**: every 10 minutes, and on unknown `kid` subject to the rate limiter (R7).

## ServiceAccount reference (derived)

| Attribute | Notes |
|---|---|
| `namespace`, `name` | From `serviceAccountRef`, defaulted as above. |
| `uid` | Current SA UID. A new object with the same name gets a new UID, and tokens are checked against the current UID (FR-026). |
| `consented` | Same namespace: always true. Cross-namespace: the SA's consent annotation lists the federation's namespace (FR-020). |
| `withinGrace` | Current SA exists, or `now - serviceAccountLastSeenTime < grace` (FR-022). |

**State machine for `ServiceAccountFound`**

```text
            SA exists, consented          SA missing, within grace
Found ─────────────────────────────▶ Grace ───────────────────────▶ Expired
  ▲                                   │                              │
  │  SA recreated (same UID as seen)  │  SA recreated                │  SA recreated
  └───────────────────────────────────┘◀─────────────────────────────┘
  (new UID: state Found; old-UID identities rejected)

Any state ── consent removed (cross-namespace) ──▶ NotConsented (condition False, tokens refused)
```

- `Found` and `Grace` are authenticating. `Expired` and `NotConsented` refuse all tokens.
- `Grace` ends at `serviceAccountLastSeenTime + grace`. With grace `0`, the transition from `Found` to `Expired` is immediate on deletion (FR-022).

## Verified identity (cache entry, in memory)

| Attribute | Notes |
|---|---|
| Key | `(federation UID, federation generation, issuer key, subject, audience, SHA-256 of payload minus iat/nbf/exp/jti)`. |
| Value | Mapped groups and extra values, plus the SA reference resolved at mapping time. |
| Lifetime | `--workload-identity-federation-identity-cache-ttl` (default 15m). |
| Invalidation | Federation update or delete drops entries by UID (FR-025). Expiry of the presented token is checked on every hit. |

Signature verification is not part of this cache. See R6 in [research.md](research.md#r6-verified-identity-cache-conflicts-with-signature-verification).

## Consent annotation (on ServiceAccount)

| Attribute | Notes |
|---|---|
| Key | `authentication.kubernetes.io/workload-identity-federation-namespaces` |
| Value | Comma-separated namespace names. No `*`. Whitespace trimmed. |
| Owner | Owner of the ServiceAccount's namespace (FR-021). |

## Relationships

- Federation → issuer definition: many-to-one.
- Federation → ServiceAccount: many-to-one (a ServiceAccount may be referenced by several federations).
- Federation → verified identities: one-to-many, cache only.
- Federation → recent subjects: one-to-many, bounded to 20.

## Validation summary

Validation errors name the field and state the accepted form (FR-011). Full list in [contracts/api.md](contracts/api.md#validation). Examples:

- `spec.subjects[2]: '*' is allowed only as the last character`
- `spec.claimMappings.username: claim mapping for username is not supported on WorkloadIdentityFederation; the username always comes from the referenced ServiceAccount`
