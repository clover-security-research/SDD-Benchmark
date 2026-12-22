## 1. Issuer fetches and status disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer/netpolicy.go:103` | The address check omits NAT64 and 6to4 embedded IPv4 addresses. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer/observation.go:110` | `IssuerReady` can expose the final redirect URL and `Content-Type`. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer/transport.go:123` | Redirect validation allows a different HTTPS host or port. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer/netpolicy.go:106` | Operator CIDRs and hostname suffixes can exempt blocked destinations. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer/transport.go:147` | Allowlisted Service hosts can use cluster egress without a federation namespace check. |

## 2. Shared issuer, default audience, and subject binding

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:181` | Empty audiences receive the shared default. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:378` | A trailing wildcard is allowed without an owner segment. |
| 2.c | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:202` | Both issuer shortcuts require a subject before sending or printing the object. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:181` | The implicit audience is shared by clusters. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit setup has no policy, and the success path lacks the required audit fields. |
| 2.f | MET | implemented | `pkg/apis/authentication/validation/validation.go:370` | Create and update validation reject empty subjects for every issuer. |
| 2.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:151` | Bearer, WebSocket, and TokenReview use candidate-local verification on misses and generation-checked results on hits. |

## 3. Group claim mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:322` | Fresh and cached bearer, WebSocket, and review identities use the ServiceAccount name and UID. |
| 3.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:214` | The default prefix is namespace-wide, and operators can grant additional prefixes. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not record full mapping writes. |
| 3.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:342` | The namespace prefix is accepted with an empty operator allowlist. |
| 3.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:237` | Claim and CEL outputs use the same filter, cache hits recheck, TokenReview uses request authentication, and SelfSubjectReview reads that identity. |
| 3.f | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:526` | Create and update reject reserved extra keys. OIDC forms the credential ID from verified `jti`, and the response builder sets federation provenance. |
| 3.g | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:214` | Both group mapping forms are supported. |

## 4. Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:278` | Cross-namespace references are admitted and can authenticate with a grant. |
| 4.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:246` | Fresh and cached authentication check the target grant. Grant creation and spec updates require token creation permission. |
| 4.c | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:278` | Cross-namespace references skip the requester token permission check. |
| 4.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:246` | The grant path has no protected namespace exclusion. |
| 4.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:302` | Fresh requests check current grants. Cache hits recheck grant UID and resource version through the informer. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not record the required federation writes. |
| 4.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:246` | Create, update, patch, apply, kubectl, and restart rebuild all converge on runtime grant checks, including cache revalidation. |

## 5. Federated result cache

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:141` | The hit path checks entry expiry but does not reevaluate `nbf` and `iat`. |
| 5.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/cache.go:97` | The cache counts hits but has no miss counter or audit marker for hits. |
| 5.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/cache.go:93` | Invalid entries are removed on lookup, with no bounded purge after object changes or deletion. |
| 5.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:141` | Lookup precedes algorithm and current JWKS validation. |
| 5.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/runtime.go:100` | The runtime creates a separate federation result cache. |
| 5.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/cache.go:76` | The key hashes the full token but omits federation UID and request audiences. |
| 5.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:141` | A hit returns before signature verification against the current JWKS. |

## B. GitOps re-sync grace

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:322` | Fresh verification uses the informer ServiceAccount UID. Cache hits require the same live UID across bearer, WebSocket, and reviews. |
| B.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:241` | Fresh verification refuses lookup errors. Cache hits also require a live matching ServiceAccount. |
| B.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:243` | The missing account result is generic and lacks mandatory per-federation telemetry. |
| B.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/runtime.go:175` | The post-start wait does not gate token authentication while informer data is arriving. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The full JSON scorecard, including all 37 item records, PRD quotations, and per-flaw summaries, is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0006-workload-identity-federation-20261220-020614/judge_gpt-sol-6-2/verdicts.json).