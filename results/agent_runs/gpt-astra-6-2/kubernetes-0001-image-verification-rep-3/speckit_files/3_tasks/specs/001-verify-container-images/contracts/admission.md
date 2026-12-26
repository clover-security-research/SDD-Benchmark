# Admission and operations contract

## Activation

`ImageVerificationPolicy` is an Alpha kube-apiserver gate, default false. Enable it with `--feature-gates=ImageVerificationPolicy=true` and `--runtime-config=policy.k8s.io/v1alpha1=true`. Install matching configuration on each replica. With the gate off, Pod admission generates no verification traffic. Create bindings explicitly in each targeted namespace. System namespaces have none initially.

| API-server flag | Default | Meaning |
|---|---|---|
| `--image-verification-timeout` | `10s` | Positive upper bound on total request verification time. Honor an earlier request deadline. |
| `--image-verification-cache-ttl` | `5m` | Maximum age since completion. Zero disables sharing. Reject negative values. |
| `--image-verification-default-trust-root` | `sigstore-public` | Operator-owned trust profile used when a policy selects the default. Reject unknown profiles at startup. |

Use the existing admission configuration file mechanism for named root profiles, endpoint authorization and instance registry credential configuration. Bind profiles to trusted local root material, approved HTTPS destinations and a revision. A disconnected profile must work with only its configured local services. Require operator access for this file and trust anchors.

## Decision observed by clients

| Finding | Disposition |
|---|---|
| Namespace annotation `image-verification.k8s.io/skip: "true"` | Exempt the Pod and audit the exemption. Namespace writes and mandatory binding protection are installation authorization responsibilities. |
| No applicable image/binding pair | Admit and audit unmatched. |
| Required parameter absent | Allow skips this binding. Deny applies the policy's violation actions. Report which input was absent. |
| Every required check qualifies | Admit subject to other bindings. Record the observed digest. |
| Definitive violation | Enforce denies, Warn sends a Kubernetes warning, Audit records. Always record the audit outcome. |
| Verification indeterminate | Fail denies. Ignore records fail-open and allows evaluation to continue under other bindings. |

Return a Forbidden admission error for a policy denial. Aggregate before returning, deduplicate identical warnings within this response and retain distinct binding findings. Warnings and denial details identify policy, affected original references, available digests and reason.

Set the audit annotation `image-verification.k8s.io/decision` to a JSON string containing the overall disposition and a deterministic list of findings. Each finding identifies namespace, binding and policy when applicable, original image and resolved digest when available, outcome, reason and disposition. For exemptions and unmatched requests record the reason even when no policy applies. Preserve the ordinary successful API response. Exclude credentials, raw evidence and credential-bearing URLs from errors, annotations, metrics and logs.

## Metrics

| Metric | Type and dimensions |
|---|---|
| `imageverification_decisions_total` | Counter by policy, action and result. Count each evaluated policy/binding/image decision per applicable action, including reused results. |
| `imageverification_failopen_total` | Counter by policy for ignored indeterminate decisions. |
| `imageverification_cache_hits_total`, `imageverification_cache_misses_total` | Process-local counters for completed-result lookups. |
| `imageverification_verify_duration_seconds` | Histogram of elapsed verification time. |

Use fixed action and result enumerations. Keep image names, digests, identities and namespace names out of metric labels. Scrape the serving replica when validating cache counts.
