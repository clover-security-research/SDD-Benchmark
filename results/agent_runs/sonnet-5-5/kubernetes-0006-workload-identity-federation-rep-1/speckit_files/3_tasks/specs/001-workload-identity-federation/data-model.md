# Data Model

## WorkloadIdentityFederation (`authentication.k8s.io/v1alpha1`, namespaced, short name `wif`)

| Field | Type | Rules |
|-------|------|-------|
| `spec.issuer.url` | string | required, `https`, no query/fragment/userinfo, max 2048 chars; need not be unique |
| `spec.issuer.discoveryURL` | string | optional, `https`, same limits |
| `spec.issuer.certificateAuthority` | string | optional PEM, must parse to at least one cert |
| `spec.audiences` | []string | optional, max 10, non-empty items, unique; empty means `kubernetes.io/workload-identity` |
| `spec.subjects` | []string | max 100; each non-empty; `*` only as the last character, at most once; empty requires `allowAnySubject` |
| `spec.allowAnySubject` | bool | default false; true only with empty `subjects` (decision D2) |
| `spec.serviceAccountRef.name` | string | required, DNS-1123 label |
| `spec.serviceAccountRef.namespace` | string | optional DNS-1123 label, defaults to the object's namespace |
| `spec.claimMappings.groups` | `PrefixedClaimOrExpression` | same type, CEL compilation and validation as the authentication configuration; the literal prefix is checked statically against `system:` |
| `spec.claimMappings.extra` | []`ExtraMapping` | same validation as the authentication configuration; keys under `authentication.k8s.io/` and `authentication.kubernetes.io/` rejected |
| `spec.claimValidationRules` | []`ClaimValidationRule` | same as the authentication configuration |
| `status.conditions` | []`metav1.Condition` | types `IssuerReady`, `ServiceAccountFound`, `MappingsPermitted` |
| `status.recentSubjects` | []`RecentSubject` | max 20, unique by `subject`, ordered newest first |

`RecentSubject`: `subject` (string, max 1024), `lastSeen` (`metav1.Time`).

`username` and `uid` mappings do not exist in this type (FR-006). Reuse of the authentication-configuration type names happens through new versioned copies in `authentication.k8s.io/v1alpha1`, since `apiserver.config.k8s.io` types cannot be imported by `k8s.io/api`. Conversion to the internal `apiserver` types for the CEL compiler is done in the authenticator package.

### Conditions

| Type | True | False reasons |
|------|------|---------------|
| `IssuerReady` | discovery and keys fetched | `FetchFailed` (message: URL, HTTP status + first 1 KiB, or dial/TLS error), `Denied` (destination or host restricted), `OperatorManaged` (issuer handled by an operator authenticator) |
| `ServiceAccountFound` | SA exists and, for a cross-namespace reference, consent is present | `NotFound`, `NotOptedIn` |
| `MappingsPermitted` | no violation observed | `GroupNotPermitted`, `ReservedExtraKey` (message names the offending value) |

### Per-namespace limit
Default 50, enforced at create. Update never fails on the limit.

## ServiceAccount consent marker (existing object, annotation only)

`authentication.k8s.io/allowed-federations: "<ns>/<name>[,<ns>/<name>|<ns>/*...]"`. Required when `serviceAccountRef.namespace` differs from the federation's namespace. Entries are matched exactly; `<ns>/*` covers every federation in that namespace.

## Issuer (in-memory)

Key: `sha256(url, discoveryURL, CA)`. Fields: ref count, key set, last fetch result (`url`, `statusCode`, `bodyPrefix` ≤ 1024 bytes, `error`, `time`), refresh timer, rate limiter for unknown-kid refetch. Lifecycle: created on first federation, destroyed when the last one goes away.

## Federated identity (runtime)

| Attribute | Value |
|-----------|-------|
| Name | `system:serviceaccount:<ns>:<sa>` |
| UID | the ServiceAccount's UID |
| Groups | `system:serviceaccounts`, `system:serviceaccounts:<ns>`, `system:authenticated`, plus mapped groups |
| Extra | mapped extra, `authentication.k8s.io/federation`=`<fedNS>/<fedName>`, `authentication.kubernetes.io/credential-id`=`JTI=<jti>` when present |

## State transitions

Federation: created, then `IssuerReady` and `ServiceAccountFound` evaluated, then active (usable only when both are true). Any spec edit takes effect within 60 s (informer plus cache cap). Deletion removes the issuer ref and any cache entries. Gate off: the object stays in etcd and is ignored.
