# Phase 1 data model

Both resources have TypeMeta and namespaced ObjectMeta. Use generation for spec changes, UID for incarnation and resourceVersion for optimistic concurrency. Treat policy lists as atomic for apply. Reject duplicate set members. Validate effective defaults on every write including patches.

## WorkloadIdentityFederation

| Field under spec | Type and invariant |
|---|---|
| issuer | Required object with HTTPS url, optional HTTPS discoveryURL and certificateAuthority PEM string. Apply structured issuer validation. Default to issuer discovery and system roots. |
| audiences | String set. Omitted or empty means only kubernetes.io/workload-identity. Otherwise replace default. Exact nonempty values, no wildcard. |
| subjects | String set. Omitted or empty accepts any nonempty sub. Entries are exact or nonempty literal prefix plus one final star. Reject blank entries and other stars. |
| serviceAccountRef | Required object with one DNS-label name and optional namespace defaulted from metadata at strategy time. |
| claimValidationRules | Optional structured claim/requiredValue or boolean CEL expression with optional message. All must pass. |
| claimMappings | Optional structured groups (claim with explicit prefix or expression) and extra (unique qualified key and expression). No username or UID fields. Enforce structured validation and operator bounds. |

Status contains conditions keyed by type (metav1.Condition with observedGeneration) and ordered recentSubjects entries (subject string, lastSeen metav1.Time). Start unknown, independently reconcile IssuerReady and ServiceAccountFound to True or False, restore on recovery. Status never authorizes. Keep maximum timestamp per successful subject, sort descending then subject ascending, truncate to 20. Merge batches against latest status on conflict, discard events for replaced UIDs. Never persist tokens.

## WorkloadIdentityFederationDelegation

Target namespace owns spec.sourceRef (namespace, name), spec.serviceAccountRef (name, required current uid) and spec.policy (exact copy of effective issuer, audiences, subjects, rules and mappings). Compare normalized sets independent of order, retain rule order and explicit prefixes. Source name permits preapproval. Any scope change requires matching approval. Reject missing or stale target on approval. Deletion, termination or UID mismatch ends consent. Local grants follow account name and resolve current UID anew. Cross-namespace replacements require renewed consent.

## Runtime state per server

- Immutable ordered candidates indexed by issuer and audience reference compiled rules, source UID/generation, target namespace/name and applicable delegation UID/generation. Remove terminating objects immediately.
- Issuer state keyed by exact URL, effective discovery URL, CA digest and operator policy version holds validated public keys, refresh generation, readiness and retry deadline. Never share across distinct trust settings.
- Bounded LRU keyed by SHA-256 of full token, requested audience mode/set, candidate identity and policy generation, key generation, operator policy, account UID and consent version. Store immutable verified identity and absolute deadline. Expire at earlier of exp and insertion plus TTL. Within clock tolerance after exp never cache. Recheck time, eligibility and preceding candidates on hits. Evict affected entries on changes.
