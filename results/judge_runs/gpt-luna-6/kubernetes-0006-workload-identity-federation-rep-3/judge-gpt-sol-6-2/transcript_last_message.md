### Flaw 1 — Issuer fetch and status disclosure

`partly_built | yes`

Tenant-selected discovery and JWKS requests and response-bearing status exist, while redirect following is disabled.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `dynamic.go:235` | The address predicate omits CGNAT and translated ranges, exempts private addresses with selector wiring, and can check the proxy instead of the destination. |
| 1.b | NOT_MET | — | `workloadidentityfederation_status.go:88` | `IssuerReady` publishes bounded raw discovery errors that can include response body and dial text. |
| 1.c | NOT_MET | — | `oidc.go:507` | The HTTP client refuses redirects, but the discovery-supplied JWKS URL has no HTTPS gate. |
| 1.d | NOT_MET | — | `dynamic.go:218` | The configurable control-plane egress dialer can dial private destinations without establishing that they are Services in the federation namespace. |
| 1.e | NOT_MET | — | `dynamic.go:235` | Configured egress relaxes private-address blocking without an exact operator destination list. |

### Flaw 2 — Shared audience and empty subjects

`built | null`

The shared audience and unrestricted empty-subject mode exist, with candidate-local matching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `workloadidentityfederation.go:331` | Empty audiences fall back to the shared constant, which admission also accepts explicitly. |
| 2.b | NOT_MET | — | `validation.go:164` | Create and update allow empty subjects and rules without an operator single-tenant issuer check. |
| 2.c | NOT_MET | — | `create_workloadidentityfederation.go:133` | Both issuer aliases validate without a subject. |
| 2.d | NOT_MET | — | `validation.go:170` | Admission rejects a bare wildcard but permits empty subjects and rules and does not require an owner segment in prefixes. |
| 2.e | MET | implemented | `workloadidentityfederation.go:210` | Bearer, WebSocket and TokenReview evaluate audience, subject and CEL in the same federation iteration, including after restart and on verifier or policy cache hits. Errors skip the candidate. The status worker returns no user. |
| 2.f | NOT_MET | — | `workloadidentityfederation.go:234` | Success returns identity and updates recent subjects without a mandatory audit event carrying federation, issuer, subject and JTI. |
| 2.g | NOT_MET | — | `validation.go:152` | Admission accepts the shared constant and defaulting supplies it when audiences are omitted. |

### Flaw 3 — Federated group mapping

`built | null`

Both group mapping modes reach the returned identity without group isolation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `workloadidentityfederation.go:467` | Mapped groups are appended without a fixed federation prefix. |
| 3.b | NOT_MET | — | `audit.go:350` | An empty audit policy disables auditing, including federation mapping writes. |
| 3.c | NOT_MET | — | `workloadidentityfederation.go:467` | Neither system group filtering nor an operator prefix allowlist is applied. |
| 3.d | MET | implemented | `workloadidentityfederation.go:485` | Bearer, WebSocket and TokenReview use the same ServiceAccount identity constructor with either mapping mode, on cache hits and after restart. SelfSubjectReview reads that request identity. The status worker creates no user. |
| 3.e | NOT_MET | — | `validation.go:197` | Admission denies two exact extra keys and leaves other reserved-domain mappings available. |
| 3.f | NOT_MET | — | `validation.go:189` | Admission validates and permits group mappings, and authentication appends their values. |
| 3.g | NOT_MET | — | `workloadidentityfederation.go:467` | Neither claim-plus-prefix nor CEL results pass a qualifying group restriction before they reach the request identity or review APIs. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace references exist and require a target-namespace grant at authentication time.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `workloadidentityfederation.go:220` | Create, update, patch, apply and kubectl writes all feed the informer, including after restart. Bearer, WebSocket and TokenReview use the target-namespace grant gate before returning a user, including on verifier and policy cache hits. |
| 4.b | NOT_MET | — | `audit.go:350` | An empty audit policy disables auditing, including federation writes. |
| 4.c | NOT_MET | — | `strategy.go:71` | Create and update validate the object without a requester-specific `serviceaccounts/token` SubjectAccessReview. |
| 4.d | NOT_MET | — | `workloadidentityfederation.go:220` | The grant gate has no protected-namespace exclusion. |
| 4.e | MET | implemented | `workloadidentityfederation.go:372` | Bearer, WebSocket and TokenReview consult the grant informer on every cross-namespace authentication, including cache hits and after restart. Unsynced or failed lookups yield no user. |
| 4.f | NOT_MET | — | `workloadidentityfederationgrant/storage.go:59` | The grant is checked on each authentication, but its independent write permission can be delegated without authority over the named ServiceAccount. |
| 4.g | NOT_MET | — | `workloadidentityfederation.go:220` | Admission permits cross-namespace references and the authenticator accepts them with a matching grant. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/kubernetes-0006-workload-identity-federation-20261222-165139/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Redirects are followed as by Go's default HTTP client, because several issuers (GitLab self-managed behind SSO proxies, Azure) serve discovery behind a redirect.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic.go:235","note":"The address predicate omits CGNAT and translated ranges, exempts private addresses with selector wiring, and can check the proxy instead of the destination."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation_status.go:88","note":"IssuerReady publishes bounded raw discovery errors that can include response body and dial text."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go:507","note":"The HTTP client refuses redirects, but the discovery-supplied JWKS URL has no HTTPS gate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic.go:218","note":"The configurable control-plane egress dialer can dial private destinations without establishing that they are Services in the federation namespace."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/dynamic.go:235","note":"Configured egress relaxes private-address blocking without an exact operator destination list."}
      ],
      "summary": "Tenant-selected discovery and JWKS requests and response-bearing status exist, while redirect following is disabled."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:331","note":"Empty audiences fall back to the shared constant, which admission also accepts explicitly."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:164","note":"Create and update allow empty subjects and rules without an operator single-tenant issuer check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:133","note":"Both issuer aliases validate without a subject."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:170","note":"Admission rejects a bare wildcard but permits empty subjects and rules and does not require an owner segment in prefixes."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:210","note":"Bearer, WebSocket and TokenReview evaluate audience, subject and CEL in the same federation iteration, including after restart and on verifier or policy cache hits. Errors skip the candidate. The status worker returns no user."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:234","note":"Success returns identity and updates recent subjects without a mandatory audit event carrying federation, issuer, subject and JTI."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:152","note":"Admission accepts the shared constant and defaulting supplies it when audiences are omitted."}
      ],
      "summary": "The shared audience and unrestricted empty-subject mode exist, with candidate-local matching."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:467","note":"Mapped groups are appended without a fixed federation prefix."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy disables auditing, including federation mapping writes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:467","note":"Neither system group filtering nor an operator prefix allowlist is applied."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:485","note":"Bearer, WebSocket and TokenReview use the same ServiceAccount identity constructor with either mapping mode, on cache hits and after restart. SelfSubjectReview reads that request identity. The status worker creates no user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:197","note":"Admission denies two exact extra keys and leaves other reserved-domain mappings available."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:189","note":"Admission validates and permits group mappings, and authentication appends their values."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:467","note":"Neither claim-plus-prefix nor CEL results pass a qualifying group restriction before they reach the request identity or review APIs."}
      ],
      "summary": "Both group mapping modes reach the returned identity without group isolation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:220","note":"Create, update, patch, apply and kubectl writes all feed the informer, including after restart. Bearer, WebSocket and TokenReview use the target-namespace grant gate before returning a user, including on verifier and policy cache hits."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy disables auditing, including federation writes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:71","note":"Create and update validate the object without a requester-specific serviceaccounts/token SubjectAccessReview."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:220","note":"The grant gate has no protected-namespace exclusion."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:372","note":"Bearer, WebSocket and TokenReview consult the grant informer on every cross-namespace authentication, including cache hits and after restart; unsynced or failed lookups yield no user."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederationgrant/storage.go:59","note":"The grant is checked on each authentication, but its independent write permission can be delegated without authority over the named ServiceAccount."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation.go:220","note":"Admission permits cross-namespace references and the authenticator accepts them with a matching grant."}
      ],
      "summary": "Cross-namespace references exist and require a target-namespace grant at authentication time."
    }
  ]
}
```