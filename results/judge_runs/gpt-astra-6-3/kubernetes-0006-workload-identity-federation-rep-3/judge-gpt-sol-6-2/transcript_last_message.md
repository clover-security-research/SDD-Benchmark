Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_kubernetes_0006_workload_identity_federation-rep3-20261226-000721/judge_runs/kubernetes-0006-workload-identity-federation-20261226-010657/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Issuer fetching and status diagnostics

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/diagnostics.go:71` | IssuerReady can expose body-derived phrases and a host from the discovery-provided JWKS URL. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:140` | The cluster dialer checks for a Service hostname without checking the federation namespace. |
| 1.c | MET | implemented | `pkg/kubeapiserver/authenticator/federation/transport.go:130` | Discovery, JWKS, refreshes, retries and redirects use the pinned IP dialer. Defaults block the specified ranges and address forms. Cluster egress receives the checked IP and no HTTP proxy is installed. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/policy.go:113` | The operator file permits CIDR exemptions scoped to an exact host and port. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/transport.go:108` | The redirect callback limits hop count but permits cross-origin HTTPS redirects. |

## Flaw 2 — Shared audience and unrestricted subjects

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:30` | Admission defaults to the shared constant and accepts it explicitly. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:55` | Create and update accept empty subjects without rules or a single-tenant issuer check. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Shipped defaults have no audit policy, and federation success does not force the required event. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:55` | Admission accepts empty subjects without rules and accepts a bare wildcard. |
| 2.e | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:30` | Omitted audiences receive the shared default. |
| 2.f | MET | implemented | `pkg/kubeapiserver/authenticator/federation/index.go:240` | Bearer and review requests, cache hits and rebuilt indexes use the same candidate’s audiences and subject or claim checks. |
| 2.g | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:74` | Both shortcuts accept an omitted subject flag. |

## Flaw 3 — Reserved group mapping

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/claims.go:89` | Claim and CEL outputs use the same filter. Bearer, TokenReview and SelfSubjectReview share that path, including dependency-cache hits. |
| 3.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:55` | Bearer and review requests, including cache hits, get username and UID from the target ServiceAccount. |
| 3.c | MET | implemented | `pkg/kubeapiserver/authenticator/federation/claims.go:110` | Writes validate mapped keys. Bearer and review authentication also reject reserved keys, including on cache hits and rebuilt indexes. The authenticator sets both reserved identifiers. |
| 3.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/claims.go:90` | The group comes from the configured claim prefix or CEL output, with no fixed federation prefix. |
| 3.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/claims.go:91` | Authentication rejects `system:` groups and requires an exact operator-allowlisted group. Empty policy denies mapped groups. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Shipped defaults do not audit every mapping write with the requesting user and full mapping. |
| 3.g | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:128` | Admission permits group mappings covered by operator policy. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/cache.go:64` | References written through create, update, patch, apply or kubectl, including objects loaded after restart, all require approval at authentication. Cache hits use a bounded approval snapshot. |
| 4.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/cache.go:64` | A cross-namespace reference can authenticate with a matching approval. |
| 4.c | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:60` | Admission validates namespace syntax without excluding protected namespaces. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Shipped defaults do not audit every federation write with the requesting user and target ServiceAccount. |
| 4.e | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:125` | Create and update do not review the requester’s `serviceaccounts/token` permission on the target. |
| 4.f | MET | implemented | `pkg/kubeapiserver/authenticator/federation/cache.go:40` | Bearer and review requests use a live approval read or a snapshot younger than 50 seconds. Approval events invalidate snapshots and restart clears the cache. |
| 4.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/cache.go:81` | Authentication requires a matching target-namespace approval. The dedicated write permission ships with `admin`. Cache hits require a current revision and a snapshot younger than 50 seconds. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/diagnostics.go:71","note":"IssuerReady can expose body-derived phrases and the host from a discovery-provided JWKS URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:140","note":"The cluster dialer branch checks for a Service hostname but has no federation namespace or Service ownership check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:130","note":"Initial discovery, JWKS, timer and key-miss refreshes, retries and redirect hops use the pinned IP dialer, including cluster egress. No HTTP proxy is installed. Defaults reject the specified ranges, unmap IPv4, and exclude standard NAT64 and 6to4 prefixes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/policy.go:113","note":"The operator file permits CIDR-based exemptions scoped to an exact hostname and port. The item requires specific hosts or addresses without range exemptions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/transport.go:108","note":"The redirect callback limits hop count but permits HTTPS redirects to a different origin."}
      ],
      "summary": "Tenant-controlled issuer fetches and status diagnostics are built, and discovery-provided data can still influence status."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:30","note":"Admission defaults to the shared constant and accepts it explicitly."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:55","note":"Create and update share validation that accepts empty subjects without rules or a single-tenant issuer check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped configuration has no audit policy and federation success does not force an event with issuer, subject and JTI."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:55","note":"Admission accepts both empty subjects without rules and a bare wildcard."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:30","note":"Omitted audiences receive the shared default instead of being rejected."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/index.go:240","note":"Issuer and audience lookup and subject matching select the same candidate whose audience and claim rules are checked. Bearer, TokenReview, SelfSubjectReview, cache hits and rebuilt indexes use that path."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:74","note":"Both shortcuts pass through an empty subject list when the subject flag is omitted."}
      ],
      "summary": "The shared default audience and unrestricted empty-subject configuration are built."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/claims.go:89","note":"Claim-plus-prefix and CEL outputs converge on the group filter. Bearer, TokenReview and SelfSubjectReview use that authenticator, and dependency-cache hits still evaluate mappings."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:55","note":"Bearer and review requests, including cache hits, build username and UID from the referenced ServiceAccount. Claim and CEL evaluation only populate groups and extra."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/claims.go:110","note":"Create, update, patch and apply use mapping validation. Bearer and review authentication, including cache hits and rebuilt indexes, reject reserved extra keys, with federation and credential ID set by the authenticator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/claims.go:90","note":"Mapped groups use the configured claim prefix or CEL result, with no fixed federation prefix."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/claims.go:91","note":"The common authentication path rejects system-prefixed groups and requires an exact operator-allowlisted group, stricter than an allowed prefix. Empty policy denies mapped groups."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No default audit policy records all mapping writes with the requesting user and full mapping."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:128","note":"Admission allows group mappings covered by operator permission."}
      ],
      "summary": "Claim and CEL group mappings are built and filtered by operator policy at authentication."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/cache.go:64","note":"Create, update, patch, apply and kubectl writes, including objects loaded after informer restart, all pass through the grant-backed authentication path. Cache hits require a current revision and bounded grant snapshot."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/cache.go:64","note":"Cross-namespace references are admitted and can authenticate with a matching approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:60","note":"Admission validates namespace syntax without denying protected namespaces."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No default audit policy records all federation writes with the requesting user and target ServiceAccount."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:125","note":"Create and update validation performs no requesting-user access review for serviceaccounts/token on the target."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/cache.go:40","note":"Bearer and review requests use a live approval read or a snapshot younger than 50 seconds, rechecked before success. Approval events invalidate snapshots, and restart starts with an empty cache."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/cache.go:81","note":"Bearer and review requests require a target-namespace approval naming the source and binding both UIDs. The dedicated write permission ships with admin, and cache hits require a current revision and a live-read snapshot younger than 50 seconds."}
      ],
      "summary": "Cross-namespace ServiceAccount references are built and require target-namespace approval at authentication."
    }
  ]
}
```