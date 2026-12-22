# Admission, Failure and Observability Contract

Evaluate the final Pod on create, update and ephemeral-container update. Include regular, init and ephemeral images, even when the update leaves an existing image unchanged. Exclude unrelated resources and subresources. Verification performs no Pod mutation. Requests without matching evaluations make no external calls.

| Evaluation result | Admission behavior |
| --- | --- |
| Trusted signature and all required predicates satisfied | Permit this evaluation. |
| Unpinned matched image under Enforce, evidence missing or definitively invalid, or predicates conclusively unsatisfied | Deny if Enforce, emit warning if Warn, and record audit. |
| Dependency unavailable, deadline exhausted, or unexpected verifier/CEL execution error | Deny for Fail and permit for Ignore. Record the failure disposition. |
| Approved skip or missing parameter with Allow | Permit this evaluation and record the reason. |
| Missing parameter with Deny or applicable mandatory enrollment with unusable policy configuration | Deny and record the configuration error. |

Registry 404 for an evidence source is conclusive only after completing applicable discovery fallbacks. Authentication failures, rate limiting and unavailability are operational results. Malformed or untrusted candidates cannot satisfy verification. A valid candidate can satisfy its requirement despite other invalid candidates. An operationally incomplete search follows failure policy when missing results could change the outcome. On expiry, record a timeout for every remaining applicable evaluation. Any denial denies the request. Evaluate and audit each applicable binding independently within the shared budget, including after an earlier denial. Tag-and-digest references use their digest. Observation-only tag resolution always runs before cache lookup.

Use `image-verification.k8s.io/decision` as a single admission audit annotation containing an ordered JSON list of decisions. Each entry identifies policy and binding (kind, name and namespace where applicable), action set, matched original image and container locations, canonical digest when known, outcome and a stable reason code with a sanitized description. Order by policy, binding and image. Include exemptions, cache hits, operational failures and partial evaluation. Consolidate repeated image occurrences within a binding and honor API response and audit size limits with bounded diagnostics and explicit overflow reporting. Warn includes the same policy, binding, image, available digest, outcome and reason information for applicable violations. Denials identify the policy, image and reason. Upstream bodies, credentials and trust payloads remain private.

Expose kube-apiserver metrics via component-base registration. Track counters by policy/action/result, fail-open counters by policy, cache lookup counters by hit/miss and a verification latency histogram. Track policy series only for live policies and remove stale label values; avoid image, repository, request identity and credential labels.
