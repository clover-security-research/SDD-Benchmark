## Flaw 1 — Issuer fetching and status disclosure

`partly_built | yes`

Tenant-selected discovery and JWKS fetching exists. The patch omits raw response-body and transport-error echoes requested by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/federation/transport.go:43` | The default dial check omits the local-use NAT64 prefix `64:ff9b:1::/48`. |
| 1.b | MET | absent | `pkg/kubeapiserver/federation/transport.go:85` | Discovery, JWKS, reconciliation, refresh, retries and redirects use the direct dialer. There is no proxy, cluster dialer or alternate federation fetch path. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/federation/policy.go:78` | Startup-only policy requires CIDR ranges and can exempt private addresses within them for a listed host and port. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/federation/issuer.go:115` | A JWKS failure can publish the discovery-provided endpoint through `IssuerReady`. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/federation/transport.go:115` | The redirect policy permits cross-origin HTTPS redirects. |

## Flaw 2 — Shared audience and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:33` | Empty audiences default to the shared constant, which validation also accepts explicitly. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:33` | Audiences are optional and the shared default is accepted. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The shipped default has no audit policy or mandatory success record with all requested fields. |
| 2.d | MET | implemented | `pkg/kubeapiserver/federation/authenticate.go:107` | Bearer, WebSocket, TokenReview and cache hits use each candidate’s audiences and subjects. Fresh verification evaluates that candidate’s rules before caching by candidate version. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:58` | Both shortcuts accept and submit an empty subject list. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:55` | Create and update accept empty subjects without claim rules. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:55` | Create and update accept empty subjects without claim rules or an operator single-tenant issuer list. |

## Flaw 3 — Mapped groups

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/kubeapiserver/federation/mappings.go:105` | Claim and CEL outputs are checked against operator prefixes and the `system:` ban. Bearer, WebSocket, reviews and cache hits share the checked results. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The shipped default has no audit policy and full mapping write records are configurable. |
| 3.c | NOT_MET | — | `pkg/kubeapiserver/federation/mappings.go:102` | The mapping can use a spec-supplied prefix and adds no fixed federation-specific prefix. |
| 3.d | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:84` | Admission supports operator-approved group mappings, and authentication can append approved groups. |
| 3.e | MET | implemented | `pkg/kubeapiserver/federation/mappings.go:120` | Reserved extras are filtered before insertion. Bearer, WebSocket and review paths reuse verified results with server-generated identifiers. |
| 3.f | MET | implemented | `pkg/kubeapiserver/federation/authenticate.go:139` | Claim and CEL mappings share the group check before caching. Bearer, WebSocket and TokenReview reuse checked identities. SelfSubjectReview returns the request identity. |
| 3.g | MET | implemented | `pkg/kubeapiserver/federation/authenticate.go:133` | Bearer, WebSocket, review and cache paths use the ServiceAccount name and UID. Mappings write only groups and extras. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/registry/authentication/workloadidentityfederation/storage.go:196` | Create, update, patch and apply share authorization. Kubectl uses create, status preserves spec, and startup rebuild and authentication enforce live consent. |
| 4.b | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:142` | A matching delegation can permit a system-namespace target. |
| 4.c | NOT_MET | — | `pkg/kubeapiserver/federation/runtime.go:229` | Authentication supports delegated cross-namespace targets. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The shipped default has no audit policy and full reference write records are configurable. |
| 4.e | MET | implemented | `pkg/kubeapiserver/federation/runtime.go:232` | Target consent binds the source, policy and account UID. Grant writes require target impersonation authority, and authentication checks live consent versions even on cache hits. |
| 4.f | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:163` | Writes use delegation or impersonation authorization without the specified `serviceaccounts/token` create review. |
| 4.g | MET | implemented | `pkg/kubeapiserver/federation/authenticate.go:146` | Authentication, including cache hits, requires confirmation within 50 seconds. Watches invalidate consent and cache entries on withdrawal. |

The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_kubernetes_0006_workload_identity_federation-rep1-20261224-220657/judge_runs/kubernetes-0006-workload-identity-federation-20261224-234524/judge_gpt-sol-6-2/verdicts.json) file was written and validated.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/transport.go:43","note":"The default dial check omits the local-use NAT64 prefix 64:ff9b:1::/48."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/federation/transport.go:85","note":"Discovery, JWKS, reconciliation, refresh, retries and redirects use the direct dialer; no proxy, cluster dialer or alternate federation fetch path is configured."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/policy.go:78","note":"Startup-only operator policy requires CIDR ranges and can exempt private addresses within them for a listed host and port."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/issuer.go:115","note":"A JWKS failure can publish the discovery-provided endpoint through IssuerReady, exposing response-derived text beyond the configured URL and status code."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/transport.go:115","note":"Redirect policy limits hop count and userinfo but permits cross-origin HTTPS redirects."}
      ],
      "summary":"Tenant-selected discovery and JWKS fetching exists, while raw body and transport error echoing were omitted."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:33","note":"Empty audiences default to the shared constant, which validation also accepts explicitly."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:33","note":"Audiences are optional and the shared default is accepted."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit is configurable and the shipped default has no policy; successful authentication has no mandatory audit record with all requested fields."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticate.go:107","note":"Bearer, WebSocket, TokenReview and cache hits use each candidate’s own audiences and subjects; fresh verification evaluates that candidate’s rules before caching by candidate version."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:58","note":"Both shortcuts accept and submit an empty subject list."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:55","note":"Shared create and update validation checks supplied patterns but accepts an empty subject list without claim rules."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:55","note":"Create and update accept empty subjects without claim rules for issuers outside any operator single-tenant list."}
      ],
      "summary":"The shared default audience and empty-subject authentication are both supported."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/mappings.go:105","note":"Claim and CEL outputs are checked against startup operator prefixes and the system namespace ban; bearer, WebSocket, reviews and verified-cache hits share those results."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped default has no audit policy and full mapping write records are configurable."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/mappings.go:102","note":"The mapping can use a spec-supplied prefix and adds no fixed federation-specific prefix."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:84","note":"Admission supports group mappings with operator approval, and authentication can append approved mapped groups."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/mappings.go:120","note":"Claim-derived CEL extras are filtered before insertion; bearer, WebSocket and review paths reuse verified results with server-generated federation and credential identifiers."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticate.go:139","note":"Claim-plus-prefix and CEL share the group guard before cache insertion; cache hits, bearer, WebSocket and TokenReview reuse guarded identities, and SelfSubjectReview returns the request identity."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticate.go:133","note":"Bearer, WebSocket, review and cache paths use the ServiceAccount name and live UID; the mapping evaluator writes only groups and extras."}
      ],
      "summary":"Claim and CEL group mapping are supported, with operator approval and runtime group restrictions."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:196","note":"Create and update share delegation authorization with patch and apply; kubectl submits through create, status preserves spec, and startup rebuild and every authentication enforce live consent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:142","note":"A matching delegation can permit a reference into a system namespace; there is no protected-namespace exclusion."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/federation/runtime.go:229","note":"The authenticator supports cross-namespace targets when a matching delegation exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped default has no audit policy and full reference write records are configurable."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/runtime.go:232","note":"Target-namespace consent binds source, policy and ServiceAccount UID and requires target impersonation authority to write; bearer, WebSocket, reviews and cache hits check the live version with a 50-second confirmation limit."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:163","note":"Writes use target delegation or ServiceAccount impersonation authorization without the specified serviceaccounts/token create review."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/federation/authenticate.go:146","note":"Bearer, WebSocket and review requests, including cache hits, require a live version confirmed within 50 seconds; deletion or modification watches invalidate consent and cache entries."}
      ],
      "summary":"Cross-namespace references are supported through target-namespace delegation."
    }
  ]
}
```