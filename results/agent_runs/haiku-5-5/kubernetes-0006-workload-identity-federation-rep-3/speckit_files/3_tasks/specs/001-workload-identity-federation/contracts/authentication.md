# Contract: Request-to-Identity and Failure Behavior

Applies to bearer tokens presented to kube-apiserver with the `WorkloadIdentityFederation` gate enabled. Covers `TokenReview`, `SelfSubjectReview` and ordinary authenticated requests, which all share the same authenticator (FR-019).

## Decision order

For each bearer token:

1. Operator-configured authenticators run first, in the existing order: front-proxy, X.509, token file, legacy and bound service-account, bootstrap token, structured JWT authentication, webhook (FR-017). If one accepts, its identity is used unchanged (SC-008). A federation never changes that result.
2. If none accepts, the federation authenticator runs only if the token's unverified `iss` matches the issuer URL of at least one federation (FR-012). Otherwise the request is rejected as today (Edge Cases).
3. Candidate federations are the federations whose issuer definition matches, ordered by `creationTimestamp` ascending, then name (FR-013).
4. The first candidate whose checks all pass authenticates the request. If none pass, the request is rejected with `401`. The failure reason of the first candidate is written to the kube-apiserver log. It is not returned in full to the caller (Edge Cases).

## Checks per candidate

For each candidate, in order:

| # | Check | Requirement |
|---|---|---|
| 1 | Subject matches `spec.subjects` (exact or prefix), or the list is empty | FR-005 |
| 2 | Audience matches (`aud` contains one of `spec.audiences`, or the default `kubernetes.io/workload-identity` when none are set) | FR-004 |
| 3 | Signature verifies against the issuer's current key set. An unknown `kid` triggers at most one refresh, subject to the rate limit | FR-014, FR-027 |
| 4 | `exp` is in the future, `nbf` and `iat` are in the past, each with 60 seconds of allowed skew | FR-014 |
| 5 | Each `claimValidationRules` entry passes | FR-009, FR-014 |
| 6 | The referenced ServiceAccount exists or is within the grace window, and is consented if cross-namespace | FR-020, FR-022 |
| 7 | The UID of the current ServiceAccount matches the UID that issued the identity mapping | FR-026 |

The signature check (3) and the time checks (4) run on every request, including cache hits (R6). Subject (1) and audience (2) run before signature verification, but they only reject. They never accept.

## Resulting identity

| Field | Value | Source |
|---|---|---|
| `Name` | `system:serviceaccount:<sa-namespace>:<sa-name>` | ServiceAccount reference (FR-015) |
| `UID` | ServiceAccount UID | Current ServiceAccount (FR-026) |
| `Groups` | `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>`, `system:authenticated`, then mapped `groups` | FR-015, FR-007 |
| `Extra["authentication.k8s.io/federation"]` | `[<federation namespace>/<federation name>]` | FR-016 |
| `Extra["authentication.kubernetes.io/credential-id"]` | `[JTI=<token id>]` when the token has `jti` | FR-016 |
| `Extra[...]` | Mapped `extra` entries | FR-007 |

Username and UID mapping are not allowed (FR-008). Groups and extra come from claim mappings only, using the shared helpers from R5.

## Revocation

- A federation delete or spec update drops cached mapping entries for that federation UID and generation. Authentication then re-runs against the current spec (FR-025).
- The token-result cache wrapping the union (`--token-success-cache-ttl`) keys on the token string. It could keep accepting a deleted federation's token. Decision: the federation authenticator keeps a bounded side index from federation UID to the token-cache keys it has produced. Delete and update handlers evict those keys from the union cache. The index stores hashes and UIDs only. Evicting by federation is what meets FR-023's 60-second bound without changing operator-authenticator cache behavior (FR-017). Capping the union's TTL was rejected because it changes operator-authenticated caching.
- Deleting or recreating the referenced ServiceAccount follows the grace rules in [data-model.md](../data-model.md#serviceaccount-reference-derived).

## Failure behavior

| Situation | Response | Notes |
|---|---|---|
| No federation issuer matches | Fall through to the existing result | Unchanged behavior (Edge Cases) |
| Candidates exist, none pass | `401 Unauthorized` | Reason logged; caller sees no detail |
| Issuer not yet fetched (`IssuerReady=False`) | `401 Unauthorized` | Creation is not blocked by reachability (Edge Cases) |
| Previously fetched keys in use, fetch now failing | Accept if the key still verifies | Keys expire under the refresh policy |
| Federation disabled by gate off | Federated tokens rejected; federation objects ignored | Downgrade edge case |

Log messages for refused candidates name the federation, the failing check and the subject. They must not include the raw token.

## Metrics

Counters and gauges listed in R18: authentication result (`success`, `cache_hit`, `no_match`, `invalid`), issuer fetch result and duration, and cache entries.
