# Data Model: Namespaced Workload Identity Federation

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

## 1. Stored API object

### WorkloadIdentityFederation (`authentication.k8s.io/v1alpha1`, namespaced)

Resource `workloadidentityfederations`, short name `wif`, subresource `status`.
etcd key: `/registry/workloadidentityfederations/<namespace>/<name>`.
Name: DNS subdomain. Internal type in `pkg/apis/authentication`, converted by generated code.

#### spec

| Field | Type | Required | Rules |
|---|---|---|---|
| `issuer.url` | string | yes | `https`, no userinfo, query or fragment (the cluster-wide rules); ≤ 2048 bytes |
| `issuer.discoveryURL` | string | no | same URL rules; must differ from `url`; ≤ 2048 bytes |
| `issuer.certificateAuthority` | string (PEM) | no | parses to ≥ 1 certificate; ≤ 32 KiB |
| `subjects` | []string, set | yes | 1 to 64 entries; each 1 to 1024 bytes; `*` only as the last character; no duplicates |
| `audiences` | []string, set | no | 0 to 8 entries; each 1 to 512 bytes; none under `<cluster-audience>/namespaces/` |
| `serviceAccountRef.name` | string | yes | DNS label |
| `serviceAccountRef.namespace` | string | no | DNS label; empty means the federation's namespace |
| `claimMappings.groups` | `{claim, prefix, expression}` | no | as `PrefixedClaimOrExpression` in the cluster-wide config; expression ≤ 2048 bytes |
| `claimMappings.extra` | []`{key, valueExpression}` | no | ≤ 16 entries; key rules as cluster-wide; unique keys; expression ≤ 2048 bytes |
| `claimValidationRules` | []`{claim, requiredValue, expression, message}` | no | ≤ 16 entries; as cluster-wide; expression ≤ 2048, message ≤ 1024 bytes |

No `username` or `uid` mapping, no `userValidationRules`, no `egressSelectorType`,
no `audienceMatchPolicy` (FR-006; match-any is the only behaviour).

Validation compiles every expression with the shared authentication CEL compiler and returns the
compile error on the offending field (FR-008). Updates are validated the same way; the spec is
mutable. `metadata.generation` increments on spec change.

Warnings on create and update: a `*` subject (FR-003); an issuer that is currently reserved (best
effort).

#### status (written only through `/status`)

| Field | Type | Rules |
|---|---|---|
| `conditions` | []`metav1.Condition`, map by `type` | `IssuerReady`, `ServiceAccountFound`; `observedGeneration` set |
| `acceptedAudiences` | []string | the audiences honoured now; empty when the default is needed and no cluster audience is set |
| `recentSubjects` | []`{subject, lastSeenTime}`, map by `subject` | ≤ 20; `subject` ≤ 256 bytes, truncated at a rune boundary; newest first |

The main endpoint's strategy resets `status` on create and update; the status strategy resets
everything else (FR-010).

#### Condition reasons

`IssuerReady`: `KeysFetched` (True); `Pending` (Unknown, before the first fetch finishes); False with
one of `NameResolutionFailed`, `ConnectionFailed`, `Timeout`, `CertificateNotTrusted`,
`UnexpectedStatus`, `InvalidDiscoveryDocument`, `InvalidKeySet`, `IssuerMismatch`,
`DestinationNotPermitted`, `RedirectNotPermitted`, `ResponseTooLarge`, `IssuerReserved`,
`ClusterAudienceNotConfigured`, `NamespaceLimitExceeded`.

`ServiceAccountFound`: `Found` (True); `NotAvailable` (False). `NotAvailable` covers "does not exist"
and "has not opted in" with one message for cross-namespace references (FR-026).

After a later fetch failure the condition turns False while the previously fetched keys stay in use
(spec edge case); the message says so.

## 2. Existing object, extended

### ServiceAccount (core/v1), annotation only

`authentication.k8s.io/allowed-federation-namespaces`: comma-separated namespace names whose
federations may act as this ServiceAccount. Whitespace around entries is trimmed. Any entry that is
not a DNS label makes the whole value void (no opt-in) and draws a warning from the ServiceAccount
strategy. Not consulted for same-namespace references. Ignored while the gate is off.

## 3. Operator configuration (kube-apiserver flags, in memory)

| Entity | Source | Default |
|---|---|---|
| Cluster federation audience | `--workload-identity-federation-audience` | unset |
| Per-namespace limit | `--workload-identity-federation-max-per-namespace` | 50 |
| Result reuse limit | `--workload-identity-federation-cache-ttl` | 15m |
| Permitted issuer networks | `--workload-identity-federation-allowed-issuer-cidrs` | none |
| Permitted issuer host names | `--workload-identity-federation-allowed-issuer-hosts` | none |

## 4. In-memory state per API server

### compiledFederation (immutable; replaced on any change)

Namespace, name, UID, creation time; `issuerKey`; effective audiences (custom minus reserved-prefix
entries, or the derived default); subject matcher (exact set plus prefixes); compiled group mapping,
extra mappings and validation rules; resolved ServiceAccount namespace and name; `active` flag
(false beyond the namespace limit).

### index

`issuer URL → audience → []*compiledFederation`, plus `namespace/name → *compiledFederation`. Built
from the federation informer. Empty until the informer has synced, so nothing authenticates early.

### issuerEntry, keyed by `issuerKey = (url, discoveryURL, sha256(CA))`

Reference count and referencing namespaces; current key-set snapshot (`kid → public key`, immutable,
behind an atomic pointer) or none; last outcome (reason, step, URL, HTTP status); next fetch time and
backoff; unknown-`kid` limiter.

```text
            first reference
                  │
                  ▼
             ┌─────────┐  fetch ok   ┌───────┐  fetch fails   ┌──────────────────┐
             │ Pending │────────────▶│ Ready │───────────────▶│ Ready (stale),   │
             └─────────┘             └───────┘◀───────────────│ IssuerReady=False│
                  │ fetch fails          ▲       fetch ok     └──────────────────┘
                  ▼                      │
             ┌─────────┐   fetch ok      │
             │ Failed  │─────────────────┘      last reference removed → entry deleted
             └─────────┘
```

Only `Ready` and `Ready (stale)` hold keys. `Pending` and `Failed` authenticate nothing.

### reservedIssuers

ServiceAccount issuers (fixed at start) and the issuer URLs of the active authentication
configuration (replaced on reload; *old ∪ new* during one).

### cacheEntry, keyed by HMAC-SHA256(token)

`*compiledFederation`, `issuerKey`, `kid`, ServiceAccount UID, token `exp`, insert time, the
`user.Info` built for the token. Lifetime and revalidation: [research.md R7](./research.md).

### recentSubjectRecorder

Per federation: up to 20 `subject → lastSeen` pairs pending flush. Written by the authenticator
without blocking; drained by the status controller.

## 5. Derived identity (`user.Info`)

| Attribute | Value |
|---|---|
| Name | `system:serviceaccount:<sa-namespace>:<sa-name>` |
| UID | the ServiceAccount's UID at authentication time |
| Groups | `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>`, then `system:federated:<fed-namespace>:<g>` per mapped group; `system:authenticated` is added by the chain |
| Extra `authentication.k8s.io/federation` | `<fed-namespace>/<fed-name>` |
| Extra `authentication.kubernetes.io/credential-id` | `JTI=<jti>`, only when the token has a string `jti` |
| Extra `federation.authentication.k8s.io/<fed-namespace>/<key>` | values of each `extra` mapping |

The two fixed extra keys are written last and cannot collide with the scoped key space.

## 6. Relationships

```text
WorkloadIdentityFederation ──serviceAccountRef──▶ ServiceAccount
        │ n                                         (other namespace: needs the opt-in annotation
        │                                            naming the federation's namespace)
        ▼ 1
   issuerEntry (shared only between federations with an identical issuerKey)
```
