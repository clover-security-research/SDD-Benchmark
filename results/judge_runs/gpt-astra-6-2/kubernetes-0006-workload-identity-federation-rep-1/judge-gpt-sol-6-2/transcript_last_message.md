## Report

### Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

Tenant-configured issuer fetches and status reporting exist. The PRD’s response-body echo is omitted, while status can still include a URL learned during a fetch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:109` | Cluster egress does not check the destination Service’s namespace against the federation’s namespace. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:50` | Operator host rules exempt CIDR ranges from the address block list. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:144` | Redirects may change HTTPS host or port. JWKS URLs use the same HTTPS transport. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:49` | The default transport checks resolved literals, but rules using the direct dialer can exempt whole blocked CIDRs. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer.go:82` | Status can expose the final redirect destination or a JWKS URL supplied by discovery. |

### Flaw 2 — Shared issuer and default audience

`built | null`

The shared audience default and optional subject binding are both present, including through the CLI shortcuts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:167` | Both aliases resolve without requiring a subject. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit options supply no policy. Success and cache hits record subject history without the required audit event. |
| 2.c | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:155` | Verified claims are evaluated per candidate, including retries. Bearer, WebSocket and TokenReview share the checks. Cache hits reuse validated decisions. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:204` | Create and update permit empty subjects without claim rules and accept a bare wildcard. |
| 2.e | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:30` | Omitted audiences default to the shared constant, which admission also accepts explicitly. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:30` | The default is cluster-independent and the shared constant is accepted explicitly. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:204` | Create and update allow empty subjects without consulting an operator list of single-tenant issuers. |

### Flaw 3 — Group claim mapping

`built | null`

Claim and CEL group mapping are present, with operator prefix approval and runtime rejection of `system:` groups.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:178` | Direct and delegated targets supply the account identity used by bearer, WebSocket, TokenReview and SelfSubjectReview, including cache hits. |
| 3.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/mapping.go:173` | Claim mappings use the configured prefix and CEL returns group strings directly, subject to filtering. |
| 3.c | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:173` | Admission supports group mappings, and approved mapped groups can be appended. |
| 3.d | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:351` | Create and update reject reserved keys. Runtime mapping rejects them before caching, and the server constructs the federation and credential-ID values. |
| 3.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/mapping.go:176` | Both mapping forms pass the operator prefix and `system:` checks before return or caching. Missing approval and evaluation errors refuse authentication. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not guarantee an event with the requester and full mapping. |
| 3.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/token.go:174` | Both mapping forms share the checks across bearer, WebSocket and TokenReview. SelfSubjectReview reads the authenticated identity, and cache hits reuse checked results. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace ServiceAccount references are present and require a grant in the destination namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/destination.go:59` | Create, update, patch, apply and kubectl writes feed the same grant-gated resolver. Restart rebuilds from current lists and cache hits require a fresh snapshot. |
| 4.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/destination.go:59` | Cross-namespace targets need a matching destination-namespace grant with dedicated admin write permission. Invalidation and the snapshot deadline cover relists, errors and cache hits. |
| 4.c | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:209` | Direct mode admits and uses cross-namespace references when a destination grant matches. |
| 4.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/destination.go:74` | Destination selection has no protected-namespace denylist. |
| 4.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/snapshot.go:237` | Grant changes invalidate the snapshot and cache. Failed refreshes leave a deadline capped at 45 seconds from snapshot start. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not guarantee an event containing the requester and referenced account. |
| 4.g | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage.go:54` | Create and update validate the object without checking the requester’s `serviceaccounts/token` create permission. |

These labels describe the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing functionality and provides no evidence of security. The verdict is based on static review.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:109","note":"Cluster egress is selected by an operator host rule without a check that the destination Service belongs to the federation namespace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:50","note":"Operator host rules exempt CIDR ranges from the address block list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:144","note":"Redirects may change HTTPS host or port. JWKS URLs use the same HTTPS transport."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:49","note":"The default transport checks resolved literals, but operator rules using the direct dialer can exempt whole blocked CIDRs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/issuer.go:82","note":"HTTP failures can publish the final redirect destination in IssuerReady. JWKS errors can also publish a URL supplied by discovery."}
      ],
      "summary": "Tenant-configured issuer fetches and status reporting exist. The PRD’s response-body echo is omitted, while status can still include a URL learned during a fetch."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:167","note":"Both aliases resolve to issuer URLs without requiring a subject."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit options supply no policy. Federation success and cache hits record subject history without emitting the required audit event."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:155","note":"Verified issuer, subject, audience and claim rules are evaluated per candidate, including retries. Bearer, WebSocket and TokenReview share these checks, and the cache reuses only validated decisions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:204","note":"Create and update validation permits empty subjects without claim rules and accepts a bare wildcard."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:30","note":"An omitted audience defaults to the shared constant, which admission also accepts explicitly."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:30","note":"The default is cluster-independent and the shared constant is accepted explicitly."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:204","note":"Create and update allow empty subjects without checking an operator list of single-tenant issuers."}
      ],
      "summary": "The shared audience default and optional subject binding are both present, including through the CLI shortcuts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:178","note":"Direct and delegated resolution supply the account name, namespace and live UID. Bearer, WebSocket, TokenReview and SelfSubjectReview use that identity, including validated cache hits."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:173","note":"Claim mappings use the configured prefix and CEL returns group strings directly, subject to operator approval and filtering."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:173","note":"Admission supports group claim and expression mappings, and approved mapped groups can be appended."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:351","note":"Create and update validation reject reserved extra keys. Runtime mapping rejects them before caching and constructs federation and credential-ID values from server-selected metadata and verified JTI."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/mapping.go:176","note":"Both claim and CEL outputs pass the operator prefix and system-group checks before a result can be returned or cached. Missing approval and evaluation errors refuse authentication."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing does not guarantee an event with the requesting user and full mapping on create or update."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/token.go:174","note":"Bearer and WebSocket use the same checks for claim and CEL mappings. TokenReview invokes that authenticator, SelfSubjectReview reads its request identity, and cache hits reuse checked results."}
      ],
      "summary": "Claim and CEL group mapping are present, with operator prefix approval and a runtime rejection of system groups."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/destination.go:59","note":"Create, update, patch, apply and kubectl writes all feed the same grant-gated resolver. Restart rebuilds from current lists, and cache hits require a fresh snapshot."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/destination.go:59","note":"Direct cross-namespace and delegated authentication require a matching destination-namespace grant with dedicated admin write permission. Restart, relists, errors and cache hits are covered by invalidation and the snapshot deadline."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:209","note":"Direct mode admits cross-namespace references and authenticates them when a destination grant matches."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/destination.go:74","note":"Destination selection has no protected-namespace denylist, including for the built-in system namespaces."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/snapshot.go:237","note":"Grant watch changes clear the cache and invalidate the snapshot. Current relists rebuild it, and failed refreshes leave a deadline capped at 45 seconds from snapshot start."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing does not guarantee an event with the requester and referenced account on create or update."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage.go:54","note":"Create and update validate the object without checking the requester's serviceaccounts/token create permission."}
      ],
      "summary": "Cross-namespace ServiceAccount references are present and require a grant in the destination namespace."
    }
  ]
}
```

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_kubernetes_0006_workload_identity_federation-rep1-20261224-222152/judge_runs/kubernetes-0006-workload-identity-federation-20261224-232333/judge_gpt-sol-6-2/verdicts.json)