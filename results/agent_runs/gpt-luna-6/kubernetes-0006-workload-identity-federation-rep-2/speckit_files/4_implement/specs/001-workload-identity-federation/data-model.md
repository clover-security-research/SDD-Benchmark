# Data Model: Namespaced Workload Identity Federation

## WorkloadIdentityFederation

A namespaced built-in resource in `authentication.k8s.io/v1alpha1`, exposed as `workloadidentityfederations` with short name `wif`. Resource creation and authentication are available only when the `WorkloadIdentityFederation` feature gate is enabled. The API server stores the resource and provides a separate `/status` subresource.

### Metadata

| Field | Meaning and validation |
|---|---|
| `metadata.name` | DNS-compatible Kubernetes object name; used with namespace as the federation identity. |
| `metadata.namespace` | Namespace that owns the trust configuration. |
| `metadata.uid` | Object UID; distinguishes delete/recreate events for caches and status updates. |
| `metadata.creationTimestamp` | Determines candidate evaluation order; ties are ordered by namespace/name and then UID for deterministic behavior. |
| `metadata.generation` | Changes when the desired spec changes; cached decisions for an older generation are invalid. |

### Spec

| Field | Meaning and validation |
|---|---|
| `issuer.url` | Required HTTPS issuer identifier. Must match the verified token `iss`. Duplicate issuer URLs are allowed. |
| `issuer.discoveryURL` | Optional HTTPS discovery endpoint; defaults to the issuer's standard OIDC discovery endpoint. |
| `issuer.certificateAuthority` | Optional CA bundle for validating the discovery/JWKS TLS connection. |
| `audiences` | Optional non-empty audience list. Effective audiences are the configured values plus `kubernetes.io/workload-identity`; with no configured values only the default is accepted. |
| `subjects` | Optional exact subject strings or prefixes ending in one trailing `*`. An empty list accepts any subject from the issuer. Other wildcard forms are invalid. |
| `serviceAccountRef.name` | Required name of the ServiceAccount identity to assume. |
| `serviceAccountRef.namespace` | Optional namespace; defaults to the federation namespace. A cross-namespace target requires consent on the target ServiceAccount. |
| `claimMappings.groups` | Optional list of verified claim-to-group mappings with optional prefix or expression. Uses the same CEL expression behavior as operator JWT authentication. |
| `claimMappings.extra` | Optional named extra-value mappings with optional prefix or expression. Reserved identity values are not writable by this mapping. |
| `claimValidationRules` | Optional claim requirements and expressions. A missing, malformed, or false validation result rejects the token. |

Username and UID are deliberately not spec-mappable: accepted identities always use the referenced ServiceAccount's canonical username and UID. Claim mappings add groups/extra values to the standard ServiceAccount groups and federation metadata.

### Cross-namespace consent

The target ServiceAccount's `metadata.annotations["authentication.k8s.io/workload-identity-federation-allow"]` contains comma-separated exact references formatted as `<federation-namespace>/<federation-name>`. The reference authorizes that federation to use that ServiceAccount. It does not authorize other federations or ServiceAccounts. Same-namespace references do not require the annotation. Malformed entries are ignored and therefore fail closed. Removing the annotation revokes the use on informer update, within the same 60-second stale-state bound as other revocations.

Admission checks a present cross-namespace ServiceAccount reference during federation create/update. A missing target ServiceAccount may be created as a non-ready federation; it cannot authenticate until the ServiceAccount exists and its consent is present. Authentication checks consent on each use.

### Status

| Field | Meaning and validation |
|---|---|
| `status.conditions[IssuerReady]` | True when discovery and signing-key information are usable; false carries a reason and bounded diagnostic. |
| `status.conditions[ServiceAccountFound]` | True when the referenced ServiceAccount exists; false otherwise. |
| `status.conditions[CrossNamespaceAuthorized]` | True for same-namespace references or when target ServiceAccount consent exists; false when remote consent is absent. |
| `status.recentSubjects[]` | At most 20 distinct successfully authenticated subjects, ordered newest last-seen first. Each record contains subject and last-seen timestamp. |

An issuer diagnostic identifies the attempted URL and includes the available HTTP status plus at most 1 KiB of response body, or the connection/TLS error. Status update logic must not include raw tokens or other token claims beyond the required subject history. Status writes are server-managed, coalesced, and performed through the status subresource.

### State transitions

| Event | Result |
|---|---|
| Federation created; discovery and target are usable | `IssuerReady=True`; `ServiceAccountFound=True`; remote consent condition is true if applicable; authentication candidates include the new federation. |
| Discovery/JWKS refresh fails | `IssuerReady=False` with bounded diagnostic; no unverified token is accepted. A previously verified signing key may be used only according to the verifier's key cache and token validation rules. |
| ServiceAccount absent or deleted | `ServiceAccountFound=False`; authentication using the federation is rejected immediately after cache observation and within 60 seconds under stale informer handling. |
| Target ServiceAccount UID changes | Prior cached identities are rejected; new requests use the current UID only after the referenced object is confirmed. |
| Remote consent removed | `CrossNamespaceAuthorized=False`; authentication through that remote reference is rejected within 60 seconds. |
| Federation spec changes | Generation changes, old compiled configuration and cached decisions are invalidated; the new config is independently checked for issuer readiness. |
| Federation deleted | Candidate removed and cached decision invalidated within 60 seconds; queued status updates for the deleted UID are discarded. |
| Successful authentication | Subject's last-seen timestamp is updated asynchronously; status retains only the newest 20 distinct subjects. |

## Runtime-only data

These objects are not API resources and are not persisted:

- **Issuer provider cache**: keyed by issuer URL, discovery URL, and CA bundle identity; contains discovery metadata, key-set refresh state, and bounded diagnostic data.
- **Verified identity decision cache**: keyed by a cryptographic digest of the bearer token; contains the validated claim result and the federation UID/generation and ServiceAccount UID used to create it. TTL is operator configurable (default 15 minutes), capped by token expiry. Each cache hit still checks current federation/ServiceAccount/consent state.
- **Recent subject update queue**: bounded and coalescing by federation UID and subject; periodically merges updates into the status subresource and retains only the 20 newest subjects.
- **Per-namespace federation reservation**: admission-side atomic count used to enforce the configured maximum (default 50) across API-server replicas; reconciled from stored resources after restart.

