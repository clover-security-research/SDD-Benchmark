# Data Model: Namespaced Workload Identity Federation

## WorkloadIdentityFederation

A namespaced alpha API object in `authentication.k8s.io/v1alpha1`. It connects one external OIDC issuer and claim policy to an existing ServiceAccount. Short name: `wif`.

### Metadata

- `metadata.name`, `metadata.namespace`, `metadata.uid`, `metadata.generation`, and `metadata.creationTimestamp` use Kubernetes object metadata conventions.
- `creationTimestamp`, then name as a deterministic tie-breaker, defines candidate order for federations sharing an issuer.
- Disabling the feature gate makes the API unavailable and skips WIF authentication; it does not alter operator-configured authenticators.

### Spec

| Field | Shape | Validation and behavior |
|---|---|---|
| `issuer.url` | HTTPS URL | Required; compared to the verified token `iss`; cannot contain user info or fragment. Multiple federation objects may use the same URL. |
| `issuer.discoveryURL` | HTTPS URL | Optional override for OpenID discovery. Must pass the same destination checks as the issuer URL. |
| `issuer.caBundle` | PEM byte/string bundle | Optional additional trust roots for issuer discovery and JWKS fetches. Invalid bundles are rejected. |
| `audiences` | string list | Empty or omitted means `kubernetes.io/workload-identity`; otherwise at least one token audience must match. Values are unique and non-empty. |
| `subjects` | string list | Empty means any subject from this issuer. Entries are exact subjects or prefixes with one final `*`; empty entries and other wildcard placement are invalid. |
| `serviceAccountRef.name` | DNS-subdomain name | Required; must resolve to an existing ServiceAccount before authentication succeeds. |
| `serviceAccountRef.namespace` | namespace name | Optional; defaults to the federation namespace. A different namespace requires a matching target-owned grant. |
| `claimMappings.groups[]` | claim or expression plus optional prefix | Each mapping contributes one or more group strings. Expressions are CEL and compile at create/update. Values are validated and deduplicated. |
| `claimMappings.extra[]` | key plus claim or expression and optional prefix | Adds string extra values. Reserved federation and credential identifier keys cannot be replaced. |
| `claimValidationRules[]` | CEL expression and message | Expression must compile at create/update and evaluate to true for a token to match. It receives verified claims only. |

The schema has no username or UID mapping fields. Username and UID are always constructed from the current referenced ServiceAccount. CEL rules and mappings cannot access unverified JWT contents.

### Status

| Field | Shape | Validation and behavior |
|---|---|---|
| `observedGeneration` | integer | Generation from which the current conditions were derived. |
| `conditions[]` | Kubernetes condition list | Includes issuer/discovery/key readiness and target ServiceAccount readiness, with reason, message, observed generation, and transition time. |
| `recentSubjects[]` | up to 20 `{subject, lastSeenTime}` records | Distinct subjects accepted by this federation, newest last-seen time first. Updates are aggregated and rate-limited; status is not written synchronously for each request. |

Issuer failure messages identify the attempted URL and available HTTP status, or a connection/TLS error. Response excerpts are sanitized and truncated to 1 KiB. Authentication fails closed while issuer verification is not ready. Status update conflicts are retried and merged by subject and timestamp.

### State transitions

- Create/update validates URLs, subjects, references, CEL, and mapping keys. Invalid configuration is rejected before it can authenticate.
- Issuer readiness moves to ready after discovery and usable signing keys are available; fetch errors set a not-ready condition with bounded diagnostics.
- ServiceAccount readiness is true only while the referenced account exists. A new UID after delete/recreate is used for subsequent identities.
- Delete, disable, spec change, or feature-gate disablement makes the previous trust unusable within 60 seconds maximum.

## WorkloadIdentityFederationGrant

A namespaced alpha API object in `authentication.k8s.io/v1alpha1`, stored in the target ServiceAccount's namespace. It is the target namespace's consent to one federation using one local ServiceAccount. It has no short name requirement.

### Spec

| Field | Shape | Validation and behavior |
|---|---|---|
| `federationRef.namespace` | namespace name | Required source federation namespace. |
| `federationRef.name` | DNS-subdomain name | Required source federation name. |
| `serviceAccountRef.name` | DNS-subdomain name | Required ServiceAccount in the grant's namespace. |

A grant does not create or modify the referenced federation or ServiceAccount. A cross-namespace reference is valid only if the matching federation, grant, and target ServiceAccount all exist. The source federation administrator cannot create or update a grant in the target namespace unless independently authorized there. Deletion/revocation of the grant denies new authentication within 60 seconds.

### Status

No status is required for alpha. Readiness of the grant is reflected in the federation's ServiceAccount condition and authentication result metrics.

## ServiceAccount target

The existing `core/v1` object remains the identity authority. Each successful result uses:

- Username: `system:serviceaccount:<namespace>:<name>`.
- UID: the current `metadata.uid` from the target ServiceAccount.
- Standard groups: `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, and `system:authenticated`.
- Federation-specific groups and extras: appended from validated mappings.
- Reserved extra: federation identifier `<namespace>/<name>`; a credential identifier derived from `jti` is added when that claim is present.

If the ServiceAccount is absent, deleted, or a required cross-namespace grant is absent, authentication is denied. A name-only stale reference never fabricates an identity or carries a former UID across recreation.

## Verified external token

The token is not a Kubernetes-issued ServiceAccount token. Before claim rules are evaluated it must have a valid signature for the issuer's current signing keys, matching issuer, accepted audience, matching subject policy, valid `exp`/`nbf`/`iat` with no more than 60 seconds of skew, and valid claim data. A failed federation candidate does not prevent evaluation of later candidates. The `jti`, if used as a credential identifier, is an identifier only and is not a token cache key label or exposed metric dimension.

## Namespace capacity

The operator-configured maximum applies to `WorkloadIdentityFederation` objects in each namespace; default is 50. Grant objects do not consume the federation count. Admission must use cross-API-server quota reservation/accounting, not an eventually consistent informer count. The configured maximum is a server-side ceiling and cannot be raised by namespace-level quota configuration.
