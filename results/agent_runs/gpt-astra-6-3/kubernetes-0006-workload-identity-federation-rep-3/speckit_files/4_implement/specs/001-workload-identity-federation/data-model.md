# Federation data model

## Persisted resources

Both resources use TypeMeta and ObjectMeta with namespace, name, UID, creationTimestamp, generation and resourceVersion. Use versioned Go structs, internal conversions and structural OpenAPI schemas. Reject unknown identity override fields even under permissive field decoding by explicitly validating forbidden mapping fields before pruning.

| WorkloadIdentityFederation field | Shape and invariant |
|---|---|
| spec.issuer | Required url, optional discoveryURL and certificateAuthority PEM. Apply AuthenticationConfiguration HTTPS, URL and root validation per object. No issuer uniqueness constraint. |
| spec.audiences | Atomic string list. Empty resolves to only kubernetes.io/workload-identity. Explicit nonempty entries replace it. |
| spec.subjects | Atomic string list. Empty permits any nonempty subject. Each entry is nonempty and literal except for one optional terminal star, including star alone. Match case-sensitive prefixes. |
| spec.serviceAccountRef | One required DNS label name and optional DNS label namespace defaulting to metadata.namespace. Missing destination is a runtime state. |
| spec.claimValidationRules | Optional atomic list of claim and requiredValue pairs or boolean CEL expression with optional message, following AuthenticationConfiguration validation. |
| spec.claimMappings | Optional groups by claim with explicit prefix or expression, and extra list by unique qualified key and expression. Compile with authentication CEL types and cost limits. Forbid username, uid and reserved outputs. |
| status.conditions | Map list keyed by type using metav1.Condition, including observedGeneration, reason, message and lastTransitionTime. IssuerReady and ServiceAccountFound independently start Unknown and become True or False. |
| status.recentSubjects | Atomic list of subject and lastSeenTime (metav1.MicroTime). Merge by maximum time per exact subject, sort descending then subject ascending, retain 20. |

WorkloadIdentityFederationApproval.spec contains sourceRef {namespace, name, uid, generation} and serviceAccountRef {name, uid} in the approval namespace. Require valid names, nonempty UIDs and positive generation. Immutable spec. Any exact live approval suffices. Deletion of the last matching approval withdraws consent. Local grants need none.

Clear status on create, preserve it on main updates, protect spec on status writes. Increment generation only on spec changes. Reset dependency observations on generation changes and retain history for the grant UID. Ignore terminating dependencies. Discard queued observations for obsolete UIDs or generations.

## In-memory relationships

- Index grants by literal issuer and effective audience, target namespace/name and full issuer configuration. Deduplicate candidates by UID. Precompile matchers and CEL on spec change. Status writes do not restart discovery.
- Key discovery state by exact issuer, effective discovery URL, CA digest and network policy revision. Reference count consumers. Pending becomes ready on complete verified publication. Failure marks degraded immediately. Retain prior keys only within their hard lifetime and the same configuration. Release unused workers on deletion.
- Cache ordered candidate references by issuer and audience with bounded LRU, expiry and dependency revisions. Never retain bearer strings or successful identities. Zero TTL disables candidate reuse. Require synchronized grant, approval and account views before use. Invalidate on watch changes and expire trust evidence independently of cache hits.
- A transient verified token carries iss, aud (string or array), sub, exp, optional nbf, iat, jti and claims. Build a fresh user.Info from the current account UID and successful policy on every request. No local token issuance or bound-object claims.
