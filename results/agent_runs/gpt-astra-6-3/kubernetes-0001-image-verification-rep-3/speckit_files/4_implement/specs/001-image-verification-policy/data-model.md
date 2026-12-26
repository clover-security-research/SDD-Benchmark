# Verification data model

See the [wire contract](contracts/interfaces.md) for field names and defaults.

## Configuration graph

- One cluster policy has zero or more namespace bindings. Each binding names one policy. Deleting the policy makes references inactive. Recreating it produces a new UID. Namespace deletion removes local bindings.
- A binding can supply one named parameter only for the declared kind. Resolve scope from the permitted kind table before reading. Validate binding shape on write, check delegation against an existing policy and repeat checks at evaluation after changes. Reject incompatible references as violations. Only actual absence invokes parameterNotFoundAction.
- A TrustBundle or ClusterTrustBundle in the custom trust group stores PEM keys, certificate authorities, log keys and service locations. ConfigMaps carry keys only. Validate structural schemas at write and parse effective material before use. Empty, malformed or incompatible trust fails verification. Never substitute public trust for broken private configuration.
- Immutable evaluation snapshots include policy and binding UID/resourceVersion, namespace, effective root generation, parameter identity/version and parsed trust. Observe new versions on the next evaluation after sync. No active bindings are seeded.

## Request and evidence lifecycle

1. Request UID owns the deadline, warning set and ordered decision list. Exempt and no-match are terminal audited allowances. Otherwise expand the containers, initContainers and ephemeralContainers arrays into submitted references, preserving field paths.
2. Each matching binding/reference yields a skipped parameter, violation, unavailable result or resolved registry/repository/digest. Tags default to latest. An explicit digest wins over a tag. Match the original string before normalizing.
3. Evidence records carry artifact digest, signed image digest, signer key or certificate identity, proof status and optional authenticated in-toto statement. Only trusted records enter CEL. Require one qualifying image signature and independently one qualifying signed statement per requirement. Evaluate candidates existentially, so a bad extra artifact cannot disqualify sufficient evidence.
4. A complete failed requirement yields a violation. An incomplete search due to outage yields unavailable unless already decided. Preserve independent violations and failure decisions. Aggregate by logical OR of denials. Retain each result for audit even when another denies.

## Decision reuse

Key the bounded LRU by canonical registry and repository, digest, policy UID/version, binding UID/version and namespace, parameter GVK/scope/name/UID/version, effective trust fingerprint including root and endpoint generations, and access context. Include ServiceAccount UID/version, ordered matching Secret UIDs/versions, provider identity and credential generation, and transport configuration generation. Use a process-keyed fingerprint for opaque credentials. Disable reuse when equivalence cannot be established. Never store raw credentials in keys or values.

Absent or expired entries count as misses. Store only complete verified or violation results with sanitized reasons and completion time. Expire at TTL or earlier trust/credential expiry. Evict on capacity pressure. Input changes select a new key. Never store interrupted, fail-open, unresolved or unavailable outcomes. A hit rebuilds the decision with current reference, request and actions. Keep request-local memoization separate from cross-request reuse.
