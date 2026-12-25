# Admission and operator contract

Serve list/watch/get/create/update/patch/delete for imageverificationpolicies under /apis/policy.k8s.io/v1alpha1 and imageverificationpolicybindings under its namespaces/{namespace} path. Provide structural CRD manifests for trustbundles (namespaced) and clustertrustbundles (cluster-scoped) under image-verification.k8s.io/v1alpha1. Resolve them via the dynamic client when selected. Support all-namespace list/watch. Apply standard discovery, field validation, dry-run and optimistic concurrency. The bundle schema is feature-owned and independent of certificate distribution APIs.

Register ImageVerificationPolicy as a built-in validating plugin. Gate off disables enforcement and resource serving. Gate on with the Alpha API served and no bindings admits control-plane and ordinary Pods without remote calls. Register the API in the alpha runtime-config mechanism and reject an enforcing plugin configuration that cannot read its enabled resources. Observe Pod CREATE and UPDATE including pods/ephemeralcontainers, excluding status and unrelated subresources. Evaluate the final admitted object after mutation. Controller-created Pods follow the same path. Dry-run enforces identically and writes no API objects.

Normalize Docker-style references including default registry, library prefix and implicit latest. Match the entire normalized reference. Treat * as zero or more non-slash characters and ** as zero or more characters including slash. Escape all other regexp metacharacters and reject unsupported glob syntax. For SANs use whole-value literal matching with explicit * wildcard. A digest suffix always wins over a tag. Resolve selected tag-only images on each request within the shared deadline. Enforce always rejects tag-only inputs with a pin-by-digest remedy, even when lookup fails.

| Outcome for one applicable binding | Admission effect | Reporting |
|---|---|---|
| Evidence satisfies rules | Allow | Verified with digest |
| Violation with Audit | Allow | Violation annotation |
| Violation with Warn | Allow | Annotation and deduplicated client warning |
| Violation with Enforce | Deny | Annotation and Forbidden naming policy, image and remediation |
| Operational error | Ignore allows, Fail denies | Fail-open or error annotation with dependency class |
| Parameter absent | Allow skips, Deny denies | Missing parameter with binding name and action |

Require a nonempty unique validationActions list drawn from Audit, Warn and Enforce. Reject Warn plus Enforce. Audit accompanies every result regardless of action. Ignore is the default failurePolicy. Any denial dominates. Record each applicable result in deterministic binding/image order. Return warnings only for requested Warn violations.

Expose kube-apiserver flags --image-verification-timeout (10s), --image-verification-cache-ttl (5m) and --image-verification-default-trust-root (sigstore-public). Reject nonpositive timeouts and negative TTLs. Zero TTL disables reuse. Operator-owned admission configuration maps profile names to pinned bootstrap roots, HTTPS Fulcio/Rekor endpoints and optional TUF mirror, authorized registry/workload scopes and instance credential providers. A private profile can replace all public endpoints without fallback.

The image-verification.k8s.io/decision audit annotation is a JSON string with disposition and ordered results containing policy, binding, namespace, submitted image, digest when known, outcome and bounded reason code. Exempt and no-match requests have distinct dispositions. Fail-open remains visible even if another binding denies. Client warnings and errors identify policy and image with sanitized reasons. Never include tokens, PEM, registry headers, signed payloads or raw upstream errors.

Publish imageverification_decisions_total{policy,action,result} per evaluated image/policy binding and selected action, imageverification_failopen_total{policy} once per affected policy/request, imageverification_cache_hits_total and imageverification_cache_misses_total per completed lookup, and imageverification_verify_duration_seconds per fresh verification. Keep image names, identities, credentials and error strings out of metric labels.
