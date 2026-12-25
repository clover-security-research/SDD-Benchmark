# Data Model: Namespaced Workload Identity Federation

## WorkloadIdentityFederation (`authentication.k8s.io/v1alpha1`, namespaced, short name `wif`)

Metadata is standard. `spec` is the trust declaration and `status` is written only by the status controller (via the `/status` subresource).

### Spec

| Field | Type | Req. | Rules (FR) |
|-------|------|------|-----------|
| `issuer.url` | string | yes | `https` URL, no fragment or userinfo, ≤2048 chars (FR-002) |
| `issuer.discoveryURL` | string | no | `https` URL; semantics as in the authentication config (FR-002) |
| `issuer.certificateAuthority` | string (PEM) | no | must parse as ≥1 certificate; used instead of system roots (FR-002, FR-021) |
| `audiences` | []string | no | ≤16, unique, non-empty entries; empty means `kubernetes.io/workload-identity` (FR-003) |
| `subjects` | []string | yes | 1–64 entries; exact value, `prefix*`, or bare `*`; `*` only as the last char; no empty entries (FR-004, FR-008) |
| `serviceAccountRef.name` | string | yes | DNS label (FR-005) |
| `serviceAccountRef.namespace` | string | no | defaults to the object's namespace on create; a different value requires consent (FR-005, FR-015) |
| `claimMappings.groups` | `Claim`/`Expression` + `prefix` | no | same shape and CEL validation as `JWTAuthenticator.claimMappings.groups`; results must be inside the operator prefix list and not `system:` (FR-006, FR-013) |
| `claimMappings.extra[]` | `key`, `valueExpression` | no | same as the authentication config; key not in reserved domains (FR-013) |
| `claimValidationRules[]` | `claim`/`requiredValue` or `expression`/`message` | no | same semantics as the authentication config (FR-007) |

There is no field for username or UID (FR-006). The per-namespace count limit (default 50) is enforced at create (FR-008).

### Status

| Field | Type | Notes |
|-------|------|-------|
| `conditions[]` | `metav1.Condition` | `IssuerReady`, `ServiceAccountFound`, `ConsentGranted` (see states below) |
| `recentSubjects[]` | `{subject string, lastSeen metav1.Time}` | ≤20 distinct subjects, newest first (FR-025) |

### Condition states

| Condition | True | False (reason → message content) |
|-----------|------|----------------------------------|
| `IssuerReady` | `Fetched`: discovery and keys loaded | `FetchFailed` (URL, HTTP status, ≤1 KiB sanitised body, or dial/TLS error), `PolicyDenied` (rule that matched), `IssuerNotAllowed` (own or operator issuer, FR-016) |
| `ServiceAccountFound` | `Found` | `NotFound` (namespace/name) |
| `ConsentGranted` | `SameNamespace` or `Consented` | `ConsentMissing` (names the annotation and value to add) |

## Consent marker (existing object, annotation only)

`ServiceAccount` annotation `authentication.k8s.io/allowed-federations` = comma-separated `<namespace>/<name>` list. It is consulted only when the federation and the ServiceAccount are in different namespaces. No schema change.

## Issuer (in-memory, per API server)

| Attribute | Description |
|-----------|-------------|
| key | `(url, discoveryURL, sha256(CA))` |
| keyset | go-oidc remote key set; previous keys kept on failed refresh |
| lastResult | success, or `{url, status, body≤1KiB, err}` and timestamp |
| refs | set of federation UIDs using it |
| limiter | token bucket for unknown-`kid` refresh |

State: `Pending → Ready` on first success; `Ready → Degraded` on a failed refresh (keys kept, condition False); `Degraded → Ready` on success; entry removed when `refs` is empty.

## Federation index (in-memory)

- `byIssuerURL`: issuer URL → federations, sorted by `(creationTimestamp, namespace, name)` (FR-010). Rebuilt from informer events.
- Mapping cache: `(federation UID, generation, sha256(payload))` → `{groups, extra, ok}` with expiry `min(configured TTL, exp)` (FR-020). Gauge `apiserver_federation_cache_entries`.

## Resulting identity (not stored)

| Attribute | Value |
|-----------|-------|
| name | `system:serviceaccount:<sa-ns>:<sa-name>` |
| uid | the ServiceAccount's current UID |
| groups | `system:serviceaccounts`, `system:serviceaccounts:<ns>`, `system:authenticated`, plus mapped groups |
| extra | mapped extra; `authentication.k8s.io/federation=<fed-ns>/<fed-name>`; `authentication.kubernetes.io/credential-id=JTI=<jti>` when `jti` present |
