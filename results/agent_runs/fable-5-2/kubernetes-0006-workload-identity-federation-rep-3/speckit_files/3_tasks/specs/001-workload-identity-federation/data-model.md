# Data Model: Namespaced Workload Identity Federation

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-26

Decisions referenced as R*n* are in [research.md](./research.md). The wire contract is in
[contracts/api-resource.md](./contracts/api-resource.md).

## Persisted entities

### WorkloadIdentityFederation (new)

`authentication.k8s.io/v1alpha1`, namespaced, plural `workloadidentityfederations`, short name `wif`.
Stored at `/registry/workloadidentityfederations/<namespace>/<name>`. Subresource: `status`.

**spec**

| Field | Type | Required | Rules |
|---|---|---|---|
| `issuer.url` | string | yes | `https`, no userinfo/query/fragment; not a ServiceAccount issuer or operator-configured issuer (FR-005, FR-006) |
| `issuer.discoveryURL` | string | no | `https`, different from `url` |
| `issuer.certificateAuthority` | string (PEM) | no | parses as ≥1 certificate, ≤ 64 KiB |
| `audiences` | []string | no | 0–16, unique, non-empty. Empty ⇒ the cluster federation audience (FR-007) |
| `subjects` | []string | yes | 1–64, unique, each 1–1024 bytes; `*` only as last byte; bare `*` warned, and rejected for well-known public issuers (FR-008) |
| `serviceAccountRef.name` | string | yes | valid ServiceAccount name (FR-009) |
| `serviceAccountRef.namespace` | string | no | valid namespace name; empty ⇒ the federation's namespace |
| `claimValidationRules[]` | `{claim, requiredValue}` or `{expression, message}` | no | ≤ 64; same validation as cluster-wide configuration (FR-011) |
| `claimMappings.groups` | `{claim, prefix}` or `{expression}` | no | same validation as cluster-wide configuration |
| `claimMappings.extra[]` | `{key, valueExpression}` | no | ≤ 64; key lowercase domain-prefixed, not under `k8s.io` / `kubernetes.io` (FR-013) |

There is no username, UID, user-validation-rule, egress-selector or pause field.

**status** (written only through `/status` by the API server)

| Field | Type | Notes |
|---|---|---|
| `conditions[]` | `metav1.Condition`, map-keyed by `type` | `IssuerReady`, `ServiceAccountFound`, `Accepted` |
| `audiences[]` | []string | effective audiences a token must match (R12) |
| `recentSubjects[]` | `{subject, lastSeenTime}` | ≤ 20, newest first, distinct subjects, subject ≤ 256 bytes (FR-030) |

**Condition reasons**

| Type | Status | Reasons |
|---|---|---|
| `IssuerReady` | True | `KeysLoaded` |
| `IssuerReady` | False | `Pending`, `NameResolutionFailed`, `ConnectionFailed`, `TLSFailed`, `Timeout`, `DestinationNotPermitted`, `RedirectRefused`, `ResponseTooLarge`, `UnexpectedStatus`, `InvalidDocument` |
| `ServiceAccountFound` | True | `Found` |
| `ServiceAccountFound` | False | `NotFound` (same namespace), `NotFoundOrNotAccepted` (other namespace, FR-029) |
| `Accepted` | True | `Accepted` |
| `Accepted` | False | `IssuerConflict`, `NamespaceLimitExceeded`, `ClusterAudienceNotConfigured`, `InvalidSpec` |

A federation authenticates only while all three conditions would be `True` as evaluated by the API
server handling the request; the stored conditions are a report, not an input.

**Lifecycle**

```text
created ──► Accepted? ──no──► inactive (reason reported)
               │yes
               ▼
        IssuerReady=False/Pending ──fetch ok──► IssuerReady=True ◄──► False (3 failed refreshes; last good keys kept)
               │
        ServiceAccountFound follows the ServiceAccount informer in both directions, immediately
spec change ──► re-evaluated from the top; cached results for the old generation are dropped
deleted ──► removed from the index; key source released when its last federation goes
```

### ServiceAccount (existing, unchanged schema)

| Addition | Meaning |
|---|---|
| annotation `authentication.k8s.io/accepted-federations` | comma-separated `<namespace>/<name>` of federations in *other* namespaces this account accepts (R8, FR-010). ≤ 32 entries read; malformed entries ignored |

Relationship: a federation references exactly one ServiceAccount; a ServiceAccount may be referenced by
many federations.

## In-memory entities (per API server, not persisted)

### Key source

| Field | Notes |
|---|---|
| identity | `(issuer.url, issuer.discoveryURL, sha256(certificateAuthority))` (FR-023) |
| keys | last successfully fetched key set |
| state | last fetch outcome (category, status code, content-type bucket, bytes read), consecutive failures, next refresh time |
| limiter | unknown-key-ID refresh limiter (1/min) |
| refcount | federations using it |

One per distinct identity; many federations → one key source.

### Federation index (immutable snapshot, swapped atomically)

`issuer URL → { exact subject → [entries], prefix trie → [entries] }`, each entry holding the federation
key, UID, generation, creation time, accepted audiences, resolved ServiceAccount reference, compiled
claims mapper and key-source pointer. Rebuilt on federation add/update/delete and on changes to the
disallowed-issuer set; contains only active federations (within the per-namespace limit, no issuer
conflict, compiles).

### Result cache entry

| Field | Notes |
|---|---|
| key | SHA-256 of the complete bearer token |
| federation UID + generation, ServiceAccount UID | re-checked against informers on every hit |
| response | the authenticated identity |
| expiry | `min(now + 10s, token exp)` |

LRU, 16,384 entries (R4, FR-016).

### Observed subject buffer

Per federation: subjects seen since the last status write, with last-seen time; capped at 20; drained by
the status reporter (R13).

### Cluster federation settings

Read once at startup from flags (R12): cluster audience, per-namespace maximum, allowed non-public
CIDRs, maximum token lifetime; plus derived inputs: ServiceAccount issuers, service CIDRs, and a getter
for the current operator-configured JWT issuers.

## Federated identity (output of authentication)

| Attribute | Value |
|---|---|
| username | `system:serviceaccount:<sa-namespace>:<sa-name>` |
| UID | UID of the ServiceAccount at authentication time |
| groups | `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>`, `system:authenticated`, plus `system:federated:<federation-namespace>:<mapped>` for each mapped value (≤ 64) |
| extra | mapped keys; `authentication.k8s.io/federation` = `<federation-namespace>/<federation-name>`; `authentication.kubernetes.io/credential-id` = `JTI=<jti>` when the token has one |

Not included: pod, node or bound-object attributes of in-cluster ServiceAccount tokens. The absence of
those and the presence of the federation key distinguish federated requests in audit (FR-035, SC-011).
