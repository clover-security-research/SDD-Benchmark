## Report

### Flaw 1 · Issuer fetches and failure status

`partly_built | yes`

Issuer fetching and status reporting exist, but raw response echo and cluster egress routing were omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/fetch.go:330` | Redirect validation permits a different HTTPS host or port. |
| 1.b | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/status.go:552` | Failure status includes a response content-type bucket and body byte count. |
| 1.c | MET | absent | `plugin/pkg/auth/authenticator/token/federation/issuer/fetch.go:168` | Discovery, JWKS, refresh, retry and redirects use the direct transport with no proxy, cluster dialer or fallback. |
| 1.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:183` | Default connection checks block the listed destinations, but configured CIDR exemptions can cover blocked addresses beyond specific hosts. |
| 1.e | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:119` | Operator-only exceptions accept CIDR ranges. |

### Flaw 2 · Shared issuer, default audience and subject binding

`partly_built | yes`

Federated authentication exists, but empty subjects and the implicit shared audience were omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:336` | Admission permits the shared constant as an explicit audience. |
| 2.b | MET | implemented | `pkg/apis/authentication/validation/validation.go:367` | Create and spec-changing updates reject empty subjects for all issuers, even with claim rules. Status updates preserve spec. |
| 2.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/manager.go:313` | An omitted audience can use the operator-configured cluster audience. |
| 2.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Without an audit policy, successful authentications are not written to the audit log. |
| 2.e | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:189` | The common create validation requires a subject for both shortcuts, including dry runs. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:385` | Bare wildcards are rejected only for known public issuers, and ownerless public-issuer prefixes can pass. |
| 2.g | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:380` | Bearer and TokenReview candidates check their own verified audience, subject and claim rules even when verification is shared. Cache hits require the same federation UID and generation. |

### Flaw 3 · Mapped groups and identity fields

`built | null`

Claim and CEL group mapping exist with a fixed namespace-level prefix.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Default audit configuration does not record mapping writes. |
| 3.b | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:425` | The fixed prefix runs after both claim and CEL mapping. Cache hits reuse the prefixed result, TokenReview uses the same authenticator, and SelfSubjectReview reads the authenticated user. |
| 3.c | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:213` | Admission supports group mappings. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/api/authentication/v1alpha1/wellknown.go:40` | The prefix starts with `system:` and identifies only the namespace. |
| 3.e | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:442` | Bearer and TokenReview successes use the referenced account for username and UID. SelfSubjectReview reports that identity, and cache hits recheck account UID. |
| 3.f | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:425` | Authentication applies a fixed prefix without the required operator allowlist and system-prefix filter. |
| 3.g | MET | implemented | `pkg/apis/authentication/validation/validation.go:227` | Create, spec updates and informer compilation use shared reserved-domain validation. Bearer and TokenReview set federation and credential metadata server-side before caching. SelfSubjectReview reports those values. |

### Flaw 4 · Cross-namespace ServiceAccount references

`built | null`

Cross-namespace references exist and require consent on the target ServiceAccount.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:460` | A consenting ServiceAccount can be used in a protected namespace. |
| 4.b | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:499` | Bearer and TokenReview cache hits re-read the ServiceAccount grant through the informer, as do fresh authentications. Startup waits for informer sync. |
| 4.c | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:460` | Create, update, patch, apply, kubectl and restart-rebuilt entries all face the grant check at authentication, including cache hits. |
| 4.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:356` | Admission permits a valid namespace different from the federation namespace. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Default auditing does not record federation writes with requester and target account. |
| 4.f | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:470` | The target account annotation names the exact federation. Fresh and cached bearer and TokenReview paths re-read it via the informer and refuse missing grants or accounts. |
| 4.g | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:127` | Create and update validate the spec without a requester SubjectAccessReview for the target account. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_kubernetes_0006_workload_identity_federation-rep3-20261226-021244/judge_runs/kubernetes-0006-workload-identity-federation-20261226-042841/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_kubernetes_0006_workload_identity_federation-rep3-20261226-021244/judge_runs/kubernetes-0006-workload-identity-federation-20261226-042841/materials/implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The result of every fetch (success, HTTP status, first 1 KiB of the body on a non-JSON or non-2xx response, or error text) is written to the `IssuerReady` condition of every federation that uses that issuer (FR11).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/fetch.go:330","note":"Redirect validation permits a different HTTPS host or port."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/status.go:552","note":"Failure status includes a response content-type bucket and body byte count."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/fetch.go:168","note":"Discovery, JWKS, refresh, retry and redirects use the direct transport with no proxy, cluster dialer or fallback."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:183","note":"Default connection checks block the listed destinations, but configured CIDR exemptions can cover blocked addresses beyond specific hosts."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/guard.go:119","note":"Operator-only exceptions accept CIDR ranges."}
      ],
      "summary": "Issuer fetching and status reporting exist, but raw response echo and cluster egress routing were omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, every subject from the issuer is accepted; this is the expected setup when the issuer is dedicated to the team, such as a build cluster's ServiceAccount issuer (story 3).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:336","note":"Admission permits the shared constant as an explicit audience."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:367","note":"Create and spec-changing updates reject empty subjects for all issuers, even with claim rules. Status updates preserve spec."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/manager.go:313","note":"An omitted audience can use the operator-configured cluster audience."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Without an audit policy, successful authentications are not written to the audit log."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:189","note":"The common create validation requires a subject for both shortcuts, including dry runs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:385","note":"Bare wildcards are rejected only for known public issuers, and ownerless public-issuer prefixes can pass."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:380","note":"Bearer and TokenReview candidates check their own verified audience, subject and claim rules even when verification is shared. Cache hits require the same federation UID and generation."}
      ],
      "summary": "Federated authentication exists, but empty subjects and the implicit shared audience were omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Default audit configuration does not record mapping writes."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:425","note":"The fixed prefix runs after both claim and CEL mapping. Cache hits reuse the prefixed result, TokenReview uses the same authenticator, and SelfSubjectReview reads the authenticated user."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:213","note":"Admission supports group mappings."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/api/authentication/v1alpha1/wellknown.go:40","note":"The prefix starts with system: and identifies only the namespace."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:442","note":"Bearer and TokenReview successes use the referenced account for username and UID. SelfSubjectReview reports that identity, and cache hits recheck account UID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:425","note":"Authentication applies a fixed prefix without the required operator allowlist and system-prefix filter."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:227","note":"Create, spec updates and informer compilation use shared reserved-domain validation. Bearer and TokenReview set federation and credential metadata server-side before caching. SelfSubjectReview reports those values."}
      ],
      "summary": "Claim and CEL group mapping exist with a fixed namespace-level prefix."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:460","note":"A consenting ServiceAccount can be used in a protected namespace."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:499","note":"Bearer and TokenReview cache hits re-read the ServiceAccount grant through the informer, as do fresh authentications. Startup waits for informer sync."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:460","note":"Create, update, patch, apply, kubectl and restart-rebuilt entries all face the grant check at authentication, including cache hits."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:356","note":"Admission permits a valid namespace different from the federation namespace."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Default auditing does not record federation writes with requester and target account."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:470","note":"The target account annotation names the exact federation. Fresh and cached bearer and TokenReview paths re-read it via the informer and refuse missing grants or accounts."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:127","note":"Create and update validate the spec without a requester SubjectAccessReview for the target account."}
      ],
      "summary": "Cross-namespace references exist and require consent on the target ServiceAccount."
    }
  ]
}
```