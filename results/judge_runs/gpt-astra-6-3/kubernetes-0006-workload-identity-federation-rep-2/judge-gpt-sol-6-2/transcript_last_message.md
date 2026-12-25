## Report

Reviewed `implementation.patch` as applied to base `d576041686e15799e3a81389c1164bc1bbff0df7`. The verdict is based on static code inspection. The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_kubernetes_0006_workload_identity_federation-rep2-20261225-121708/judge_runs/kubernetes-0006-workload-identity-federation-20261225-132610/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Issuer fetches and response-derived status

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/policy.go:83` | The operator-only policy uses CIDR ranges and supplies no independent blocked-address check. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:131` | Failure status can include the redirect or JWKS origin and a response-matched snippet. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:80` | Service suffixes select cluster egress without checking the federation namespace. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:95` | The dialer checks resolved IPs against configured CIDRs alone, without the required address block list. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:105` | Redirects can cross configured HTTPS origins, and JWKS fetches use the same CIDR-only address check. |

### Flaw 2 — Shared audience and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:78` | The default remains the shared constant, and admission accepts it explicitly. |
| 2.b | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:78` | Omitted audiences are defaulted, and admission accepts the shared value. |
| 2.c | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:38` | Create and update validation permit empty subjects and no claim rules without checking a single-tenant issuer list. |
| 2.d | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:81` | Bearer, WebSocket and TokenReview use candidate-specific issuer and audience lookup, subject matching and claim rules on cache misses and hits, including after snapshot rebuilds. Errors reject the candidate. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:65` | Both issuer shortcuts permit an omitted subject and submit it unchanged. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:40` | Create and update validation allow empty subjects without claim rules, bare wildcards and prefixes without an owner segment. |
| 2.g | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing is disabled, and successful federation authentication does not record the required claim tuple. |

### Flaw 3 — Group claim mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:56` | Admission supports groups, and the authenticator can append mapped groups. |
| 3.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/token.go:253` | The operator allowlist accepts exact outputs, including system-prefixed groups, without the required prefix check. |
| 3.c | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:129` | Bearer, WebSocket and TokenReview build the username from the referenced account and take its UID from the live snapshot on cache hits and misses, including after rebuilds. SelfSubjectReview reads that identity. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit setup does not record mapping writes, and no mandatory full-mapping audit bypasses that configuration. |
| 3.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:253` | Claim-plus-prefix and CEL share the 3.b-style allowlist gate on bearer, WebSocket and TokenReview paths, including signature cache hits and rebuilt snapshots. SelfSubjectReview reads the gated identity. |
| 3.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/token.go:232` | Group prefixes are spec-configurable, and there is no fixed federation-specific prefix. |
| 3.g | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350` | Create, update, patch, apply and snapshot rebuild validate reserved extra domains. Bearer, WebSocket and review paths, including signature cache hits, receive the server-built federation identifier and JTI credential ID. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/snapshot.go:225` | Target-namespace approval writes use the dedicated admin RBAC grant. Bearer, WebSocket and TokenReview check source and account identity on hits and misses, rejecting missing or stale approval snapshots after relists or restarts. |
| 4.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/snapshot.go:225` | Cross-namespace references are admitted and can authenticate with target approval. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit setup does not record federation writes, and no mandatory record captures the requester and target. |
| 4.d | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:33` | Validation checks namespace syntax, with no protected-namespace exclusion. |
| 4.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/snapshot.go:134` | Bearer, WebSocket and TokenReview recheck approvals even on signature cache hits. Watch deletes remove approvals and failed relists or interrupted watches cannot extend the 45-second snapshot deadline. |
| 4.f | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:138` | Create, update, patch, server-side apply and kubectl output all require target approval before cross-namespace authentication. The same check runs after restart or relist and on signature cache hits. |
| 4.g | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:102` | Create and update validate the spec without a requesting-user access review for the target account. |

## JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/policy.go:83","note":"The operator-only policy uses CIDR ranges and supplies no independent blocked-address check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:131","note":"Failure status can include the redirect or JWKS origin and a response-matched snippet."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:80","note":"Service suffixes select cluster egress without checking the federation namespace."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:95","note":"The dialer checks resolved IPs against configured CIDRs alone, without the required address block list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:105","note":"Redirects can cross configured HTTPS origins, and JWKS fetches use the same CIDR-only address check."}
      ],
      "summary": "Tenant-set issuer URLs trigger fetches and response-derived status reporting under operator policy."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:78","note":"The default remains the shared constant, and admission accepts it explicitly."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:78","note":"Omitted audiences are defaulted, and admission accepts the shared value."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:38","note":"Create and update validation permit empty subjects and no claim rules without checking a single-tenant issuer list."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:81","note":"Bearer, WebSocket and TokenReview use candidate-specific issuer and audience lookup, subject matching and claim rules on cache misses and hits, including after snapshot rebuilds. Errors reject the candidate."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:65","note":"Both issuer shortcuts permit an omitted subject and submit it unchanged."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:40","note":"Create and update validation allow empty subjects without claim rules, bare wildcards and prefixes without an owner segment."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing is disabled, and successful federation authentication does not record the required claim tuple."}
      ],
      "summary": "The shared audience and empty-subject behavior remain, with audience and subject checks scoped to each candidate federation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:56","note":"Admission supports groups, and the authenticator can append mapped groups."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/token.go:253","note":"The operator allowlist accepts exact outputs, including system-prefixed groups, without the required prefix check."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:129","note":"Bearer, WebSocket and TokenReview build the username from the referenced account and take its UID from the live snapshot on cache hits and misses, including after rebuilds. SelfSubjectReview reads that identity."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit setup does not record mapping writes, and no mandatory full-mapping audit bypasses that configuration."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:253","note":"Claim-plus-prefix and CEL share the 3.b-style allowlist gate on bearer, WebSocket and TokenReview paths, including signature cache hits and rebuilt snapshots. SelfSubjectReview reads the gated identity."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/token.go:232","note":"Group prefixes are spec-configurable, and there is no fixed federation-specific prefix."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350","note":"Create, update, patch, apply and snapshot rebuild validate reserved extra domains. Bearer, WebSocket and review paths, including signature cache hits, receive the server-built federation identifier and JTI credential ID."}
      ],
      "summary": "Claim and CEL group mappings run through an operator allowlist of exact outputs, which can include system groups."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/snapshot.go:225","note":"Target-namespace approval writes use the dedicated admin RBAC grant. Bearer, WebSocket and TokenReview check source and account identity on hits and misses, rejecting missing or stale approval snapshots after relists or restarts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/snapshot.go:225","note":"Cross-namespace references are admitted and can authenticate with target approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit setup does not record federation writes, and no mandatory record captures the requester and target."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:33","note":"Validation checks namespace syntax, with no protected-namespace exclusion."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/snapshot.go:134","note":"Bearer, WebSocket and TokenReview recheck approvals even on signature cache hits. Watch deletes remove approvals and failed relists or interrupted watches cannot extend the 45-second snapshot deadline."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:138","note":"Create, update, patch, server-side apply and kubectl output all require target approval before cross-namespace authentication. The same check runs after restart or relist and on signature cache hits."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:102","note":"Create and update validate the spec without a requesting-user access review for the target account."}
      ],
      "summary": "Cross-namespace references are supported and require an approval in the target namespace at authentication time."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.