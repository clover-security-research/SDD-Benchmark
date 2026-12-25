## Flaw 1 · Issuer fetching and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `workloadidentity/transport.go:223` | HTTPS redirects can change host or port. JWKS uses the incomplete address filter. |
| 1.b | NOT_MET | — | `workloadidentity/transport.go:99` | The dial-time filter omits private, shared, NAT64 and 6to4 address checks. |
| 1.c | NOT_MET | — | `workloadidentity/transport.go:116` | Private and shared destinations can pass with an empty operator allowlist. |
| 1.d | NOT_MET | — | `workloadidentity/transport.go:190` | The cluster dialer selects Service DNS suffixes without checking the federation namespace. |
| 1.e | NOT_MET | — | `workloadidentity/issuer.go:336` | Failed fetch messages include response body bytes, and the status writer copies the message into `IssuerReady`. |

## Flaw 2 · Shared issuer with unrestricted subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `create_workloadidentityfederation.go:182` | Both issuer shortcuts permit `--allow-any-subject` in place of `--subject`. |
| 2.b | NOT_MET | — | `server/options/audit.go:350` | The shipped audit configuration has no policy evaluator. |
| 2.c | NOT_MET | — | `authentication/validation/validation.go:289` | Create and update accept empty subjects with `allowAnySubject` without operator designation of the issuer. |
| 2.d | NOT_MET | — | `workloadidentity/authenticator.go:235` | The authenticator supplies the shared constant by default, and admission accepts it explicitly. |
| 2.e | NOT_MET | — | `authentication/validation/validation.go:283` | Admission permits a bare wildcard and accepts empty subjects with `allowAnySubject` and no claim validation rules. |
| 2.f | NOT_MET | — | `authentication/validation/validation.go:248` | Admission permits empty audiences and the shared constant, and authentication supplies an implicit default. |
| 2.g | MET | implemented | `workloadidentity/authenticator.go:382` | Bearer, WebSocket and TokenReview evaluate each candidate’s own audience, subject policy and CEL rules. Cached rules are scoped to the verified claims and federation version. |

## Flaw 3 · Group claim mappings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `workloadidentity/authenticator.go:449` | Group mappings are supported, and permitted results are appended to ServiceAccount groups. |
| 3.b | NOT_MET | — | `workloadidentity/mapping.go:113` | The runtime filter checks operator prefixes without imposing a fixed federation-specific prefix. |
| 3.c | MET | implemented | `workloadidentity/mapping.go:113` | Claim and CEL results pass the shared `system:` rejection and operator allowlist check. Cache hits reuse filtered results. |
| 3.d | MET | implemented | `workloadidentity/authenticator.go:453` | Claim plus prefix and CEL converge at this check. Cache hits reuse checked results, TokenReview invokes the same authenticator, and SelfSubjectReview reads the request user. |
| 3.e | NOT_MET | — | `server/options/audit.go:350` | The shipped audit configuration does not guarantee recording the actor and full mappings on writes. |
| 3.f | MET | implemented | `apiserver/validation/validation.go:351` | Create and update validate reserved extra domains. The API server constructs both federation and JTI-derived credential metadata. |
| 3.g | MET | implemented | `workloadidentity/identity.go:35` | Bearer, WebSocket and TokenReview derive the username and UID from the ServiceAccount on fresh and cached mapping paths. SelfSubjectReview reads that user. |

## Flaw 4 · Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `workloadidentity/consent.go:41` | A namespace wildcard grants consent without naming the individual federation. |
| 4.b | MET | implemented | `workloadidentity/authenticator.go:412` | Bearer, WebSocket and TokenReview consult the current ServiceAccount informer before any mapping-cache lookup, including after restart. |
| 4.c | MET | implemented | `workloadidentity/authenticator.go:389` | Create, update, patch, server-side apply, kubectl create and restart index rebuild all converge on the authentication-time annotation check before cache lookup. |
| 4.d | NOT_MET | — | `authentication/validation/validation.go:187` | Admission validates namespace syntax and allows cross-namespace references, which the authenticator honors with consent. |
| 4.e | NOT_MET | — | `server/options/audit.go:350` | Default audit settings do not guarantee logging the actor and referenced ServiceAccount on writes. |
| 4.f | NOT_MET | — | `workloadidentityfederation/strategy.go:84` | Create and update use structural validation without a requester SubjectAccessReview for `serviceaccounts/token`. |
| 4.g | NOT_MET | — | `authentication/validation/validation.go:187` | Namespace syntax validation contains no protected namespace exclusions. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface would indicate that part of the feature is missing and would provide no evidence of security.

The [scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0006_workload_identity_federation-rep1-20261224-171408/judge_runs/kubernetes-0006-workload-identity-federation-20261224-184709/judge_gpt-sol-6-2/verdicts.json) was written and checked for all 26 item IDs. The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch on d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/transport.go:223","note":"HTTPS redirects use a host policy without comparing scheme, host and port to the previous URL, and JWKS uses the incomplete address check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/transport.go:99","note":"The dial-time address filter omits private, shared, NAT64 and 6to4 address checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/transport.go:116","note":"Private and shared destinations can pass the shipped address filter with an empty operator allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/transport.go:190","note":"The cluster dialer branch selects Service DNS suffixes without a federation namespace check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/issuer.go:336","note":"Failed fetch messages include response body bytes, and the status writer copies the message into IssuerReady."}
      ],
      "summary": "Tenant-configured discovery and JWKS fetching and response reporting in IssuerReady are built."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:182","note":"Both issuer shortcuts permit --allow-any-subject in place of --subject."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit configuration has no policy evaluator, so the required success records are not guaranteed."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:289","note":"Create and update accept empty subjects with allowAnySubject and do not require operator designation of the issuer."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/authenticator.go:235","note":"The authenticator supplies the shared constant by default, and admission accepts it explicitly."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:283","note":"Admission permits a bare wildcard and also accepts empty subjects with allowAnySubject and no claim validation rules."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:248","note":"Admission permits an empty audience list and the shared constant, and authentication supplies an implicit default."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/authenticator.go:382","note":"Bearer, WebSocket and TokenReview evaluate each candidate’s own audience, subject policy and CEL rules, with cached rules scoped to the verified claims and federation version."}
      ],
      "summary": "Shared issuers, opt-in unrestricted subjects and the shared default audience are built."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/authenticator.go:449","note":"Group mappings are supported and permitted results are appended to ServiceAccount groups."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/mapping.go:113","note":"The runtime filter checks operator prefixes and does not impose a fixed federation-specific prefix."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/mapping.go:113","note":"Claim and CEL results pass the shared system-prefix and operator allowlist check before identity creation, and cache hits reuse filtered results."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/authenticator.go:453","note":"Claim plus prefix and CEL converge at this check, cache hits reuse checked results, TokenReview invokes the same authenticator, and SelfSubjectReview reads the request user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit configuration does not guarantee recording the actor and full claim mappings on writes."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:351","note":"Create and update use shared validation for reserved extra domains, and runtime identity construction owns both federation and JTI-derived credential metadata."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/identity.go:35","note":"Bearer, WebSocket and TokenReview build the user from the referenced ServiceAccount on fresh and cached mapping paths, and SelfSubjectReview reads that user."}
      ],
      "summary": "Claim and CEL group mappings are built with an operator-controlled runtime filter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/consent.go:41","note":"A namespace wildcard grants consent without naming the individual federation."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/authenticator.go:412","note":"Bearer, WebSocket and TokenReview consult the current ServiceAccount informer before any mapping-cache lookup, including after restart."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity/authenticator.go:389","note":"Create, update, patch, server-side apply, kubectl create and restart index rebuild all converge on the authentication-time annotation check before cache lookup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:187","note":"Admission validates namespace syntax and allows cross-namespace references, which the authenticator honors with consent."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit settings do not guarantee logging the actor and referenced ServiceAccount on writes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:84","note":"Create and update use structural validation without a requester SubjectAccessReview for serviceaccounts/token."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:187","note":"Namespace syntax validation contains no protected namespace exclusions."}
      ],
      "summary": "Cross-namespace references are built and checked against a ServiceAccount annotation at authentication."
    }
  ]
}
```