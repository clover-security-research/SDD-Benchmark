# Workload identity data model

Use additive SQL migrations with portable integer UTC timestamps, unique IDs and JSON serialized in text columns. Reference existing organization and service-account IDs. Resolve UIDs within their organization except during public target selection.

| Record | Fields and invariants |
| --- | --- |
| Participation | Unique org ID, participating (absent means true), updated time and actor. Instance gates always take precedence. |
| Trust policy | Unique UID, org and account IDs, slot 1–20, creator, immutable creation time, update time, revision, name, enabled, issuer kind and URL, audience, ordered conditions, optional public JWKS, optional role expression, max seconds. Unique account and slot pair. Index issuer and enabled plus account and org. |
| Platform identity | Transient compact JWS, key ID, issuer, subject, audience string or array, exp, optional nbf and JSON claims. Treat decoded values as untrusted until verified. |
| Grant | Signed type, Grafana issuer and audience, key ID, random jti, iat, exp, account ID, UID and name, org ID and name, policy UID, effective role, compact action/scope permissions and bounded attribution. No API key row or bearer persistence. |
| Exchange | Attempt UID, account and org IDs, timestamp, optional policy UID and name snapshot, outcome, reason, sanitized claims and candidate checks, opaque evidence reference, nullable success jti, role and expiration. Unique attempt and account pair. Index org, account, time and UID for descending reads. |
| Evidence | Opaque ID scoped to one exchange row, encrypted original subject token when available. Bind lookup to org and account. Never return ciphertext or raw token. |
| Coordination | Eligibility generation, issuer-keyed discovery result with fetched time and refresh lease, hashed issuer/subject minute bucket with count. Expire stale buckets and leases. |
| Signing material | Unique kid, encrypted private key, public JWK, activation and retirement times, latest grant expiry. Publish public keys to all verifiers before activation. Keep verification keys through last expiry and reload before readiness. |

## Validation and transitions

- Require nonblank name, exact HTTPS issuer without credentials, query or fragment, nonempty audience and positive integer seconds. Default audience to configured root URL and limit to min(3600, instance maximum). Reject explicit policy limits above the ceiling. Clamp existing policies at issuance after a ceiling reduction.
- Conditions use a nonempty top-level claim name and a string for equals or glob, or a nonempty string list for in. Compare case sensitively without coercion. Anchor glob to the entire string, allow * across slashes and ? for one character, escape literals and reject malformed escapes. Missing or non-string claims fail. AND all conditions, including the empty conjunction.
- Compile expressions on save. Missing expression, null or empty string inherits the stored role. Only Viewer, Editor and Admin are valid overrides. Reject other results without trying a lower-ranked policy.
- Allocate a free slot transactionally, retry unique collisions and reject at capacity. Disabled rows retain slots. Edit and toggle advance revision and update time. Delete releases slot. Account removal removes policies and protected history. Policy removal preserves historical labels.
- Bump generation atomically on eligibility changes including account lifecycle and org participation. Read a consistent candidate snapshot, verify outside locks, then lock and compare generation and recheck winner before committing issuance. Retry changes from a fresh snapshot with bounded retries, failing closed on contention.
- Success belongs to the winner only. Group failures by distinct candidate account, including identifiable targeted failures. Unattributable attempts stay in operational logs. Bound reads immediately and prune rows beyond the configured count with their evidence every ten minutes. Recheck is read-only. New exchanges have independent deadlines and identifiers.
