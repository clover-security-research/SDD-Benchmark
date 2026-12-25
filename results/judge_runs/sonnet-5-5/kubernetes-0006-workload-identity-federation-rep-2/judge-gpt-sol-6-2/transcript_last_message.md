The full JSON scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0006_workload_identity_federation-rep2-20261224-172609/judge_runs/kubernetes-0006-workload-identity-federation-20261224-191713/judge_gpt-sol-6-2/verdicts.json). Verdicts are based on static code review. Repository source files were unchanged.

### Flaw 1 — Issuer fetches and error disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/issuer/manager.go:280` | `IssuerReady` publishes fetch errors verbatim, including failed response excerpts. |
| 1.b | NOT_MET | null | `pkg/kubeapiserver/options/workloadidentityfederation.go:91` | Operator exemptions accept CIDR ranges, and the default deny set omits required destinations. |
| 1.c | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/issuer/policy.go:166` | Enabled cluster egress routes Service hostnames without checking the federation namespace. |
| 1.d | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/issuer/policy.go:229` | The redirect policy permits cross-origin HTTPS redirects. The initial JWKS fetch can use HTTP. |
| 1.e | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/issuer/policy.go:74` | The default deny set omits private and CGNAT ranges, most of `0.0.0.0/8`, and blocked IPv4 addresses embedded in NAT64 or 6to4 addresses. |

### Flaw 2 — Shared issuers and audience

`partly_built | yes`

The CLI shortcuts and shared audience are built. Create and update reject the empty subject lists the PRD asks to accept.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:187` | Both shortcuts require a subject before submission or either dry-run path. |
| 2.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:248` | Each candidate checks its own audience, subjects and claim rules. Bearer, WebSocket and review paths share that result. Cache hits reuse the result for that token. |
| 2.c | NOT_MET | null | `pkg/apis/authentication/validation/workloadidentityfederation.go:186` | Admission accepts a bare wildcard and prefixes without a specific owner. |
| 2.d | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/index.go:177` | Omitted audiences use the shared constant, which admission also accepts explicitly. |
| 2.e | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Shipped defaults supply no audit policy evaluator or mandatory issuer, subject and JTI record. |
| 2.f | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/index.go:177` | The index supplies the shared implicit audience when audiences are omitted. |
| 2.g | MET | implemented | `pkg/apis/authentication/validation/workloadidentityfederation.go:174` | Create and update reject empty subjects for every issuer. Patch and apply use those strategies, status preserves spec, and old empty lists cannot match at runtime. |

### Flaw 3 — Group claim mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:281` | Bearer, WebSocket and TokenReview use the ServiceAccount username and UID. SelfSubjectReview copies the request user, and cache hits preserve the derived identity. |
| 3.b | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:331` | Claim and CEL output share the group check. Both caches reuse checked successes, TokenReview reuses authentication, and SelfSubjectReview copies the authenticated user. |
| 3.c | NOT_MET | null | `pkg/apis/authentication/validation/workloadidentityfederation.go:205` | Admission supports group mappings under operator policy, and authentication appends accepted groups. |
| 3.d | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/authenticator.go:287` | Authentication appends accepted groups without a fixed per-federation prefix. |
| 3.e | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:335` | Create, update, patch and apply validate extra keys. Runtime rejects reserved keys before caching a success, and reviews preserve server-generated federation and JTI values. |
| 3.f | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:345` | Claim and CEL results reject `system:` groups and groups outside operator-configured prefixes. Empty configuration allows none. Caches and reviews reuse checked results. |
| 3.g | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Shipped defaults supply no audit policy evaluator or mandatory full mapping record. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/kubeapiserver/authenticator/config.go:228` | Write paths and informer rebuild rely on runtime consent, which the outer success cache can skip. |
| 4.b | MET | implemented | `pkg/kubeapiserver/options/authentication.go:170` | Authentication rereads the ServiceAccount informer on outer cache misses, including mapping-cache hits. The outer success cache has a 10-second default TTL. |
| 4.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Shipped defaults supply no audit policy evaluator or mandatory requester and ServiceAccount record. |
| 4.d | NOT_MET | null | `pkg/kubeapiserver/authenticator/federation/authenticator.go:272` | Admission permits cross-namespace references, and authentication accepts them with target-side consent. |
| 4.e | NOT_MET | null | `pkg/kubeapiserver/authenticator/config.go:228` | The exact target annotation is checked before mapping-cache lookup. Outer success-cache hits skip that check. |
| 4.f | NOT_MET | null | `pkg/apis/authentication/validation/workloadidentityfederation.go:104` | Namespace validation checks syntax. Authentication has no protected-namespace deny list. |
| 4.g | NOT_MET | null | `pkg/registry/authentication/workloadidentityfederation/strategy.go:142` | Create and update perform no SubjectAccessReview for token creation on the named ServiceAccount. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.