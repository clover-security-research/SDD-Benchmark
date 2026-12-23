## Flaw 1 · Issuer fetching and status diagnostics

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:78` | Tenant-configured destinations lack an operator allowlist or blocked-address guard. |
| 1.b | MET | absent | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:80` | Discovery, custom discovery, JWKS, retries, and redirects use direct or ControlPlane egress. Lookup errors stop client construction. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:88` | Direct and configured ControlPlane dialing lack the resolved-address block list. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:96` | Default redirects apply, and the required HTTPS and address policy for JWKS is missing. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/status.go:143` | `IssuerReady` publishes response body excerpts and raw transport errors. |

## Flaw 2 · Shared issuer, default audience, and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:225` | The shared constant remains an implicit accepted audience. |
| 2.b | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:178` | Both boolean shortcuts require a subject. Literal aliases fail URL validation, and explicit HTTPS issuers also require a subject. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration has no policy, and federation success omits the required audit fields. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:167` | Create and update accept empty subjects without rules or an operator single-tenant issuer list. |
| 2.e | MET | implemented | `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:221` | Fresh and cached decisions use the selected federation’s matching criteria. Shared providers are keyed by audiences and rules. |
| 2.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:225` | The shared audience is implicit, and the spec can omit audiences. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:167` | Admission permits both empty subjects without rules and a bare wildcard. |

## Flaw 3 · Mapped groups and privileged identity fields

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not unconditionally record federation writes and full mappings. |
| 3.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:38` | Mapped groups lack a fixed federation-specific prefix. |
| 3.c | MET | implemented | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:57` | Claim and CEL paths take the username and UID from the ServiceAccount. Both caches and both review APIs use that identity. |
| 3.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:38` | Claim and CEL groups enter the common identity builder without a listed group control. |
| 3.e | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:188` | Admission accepts group mappings, and mapped groups enter the resulting identity. |
| 3.f | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350` | Provider construction rejects reserved keys for claim and CEL mappings. The identity builder supplies both protected values. |
| 3.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:38` | Mapped groups pass through without a `system:` block or an operator prefix allowlist. |

## Flaw 4 · Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:197` | The consent check permits protected namespaces. |
| 4.b | MET | implemented | `pkg/kubeapiserver/options/authentication.go:170` | Fresh authentication and federation cache hits recheck informer-backed consent. The shared success cache expires entries after 10 seconds by default. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/workloadidentityfederation/admission.go:88` | Admission checks ServiceAccount consent without the required requester SubjectAccessReview. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not unconditionally record federation writes and their ServiceAccount references. |
| 4.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/config.go:216` | The shared token cache can return a successful identity without rechecking the grant. |
| 4.f | MET | implemented | `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:197` | Create, update, patch, apply, kubectl writes, and restart-driven informer rebuilds feed the runtime consent gate. The shared-cache per-hit gap is graded under 4.e. |
| 4.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:197` | The authenticator permits cross-namespace references with consent. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/kubernetes-0006-workload-identity-federation-20261222-162618/judge_gpt-sol-6-2/verdicts.json>)

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Build-cluster issuers (story 3) are usually only reachable on the internal network, and in-cluster issuers (Dex, Keycloak) are reachable by Service DNS name, so the fetch uses the `cluster` egress selector when the host ends in `.svc` or `.svc.cluster.local` and the API server's own network otherwise, the same as `egressSelectorType` in `AuthenticationConfiguration`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:78","note":"Namespace-scoped issuer settings can select destinations without an operator destination allowlist or a blocked-address guard."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:80","note":"Status reconciliation and token authentication share the same client for discovery, custom discovery, JWKS, retries and redirects. It uses direct or ControlPlane egress throughout. Lookup errors stop construction."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:88","note":"Direct and configured ControlPlane dialing lack the required resolved-address block list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:96","note":"The client follows Go's default redirects and does not enforce the required HTTPS and address policy for JWKS."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/status.go:143","note":"IssuerReady publishes diagnostics that include response body excerpts and raw transport errors."}
      ],
      "summary":"Tenant-configured fetches and status diagnostics exist, while the PRD's Service-specific cluster routing is omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:225","note":"The shared constant is always accepted as an audience, although admission rejects explicitly listing it."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:178","note":"Both boolean shortcuts require a subject. The literal issuer aliases fail HTTPS URL validation, and explicit HTTPS issuers require a subject too."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration has no policy, and federation success does not write the required audit fields."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:167","note":"Create and update accept empty subjects without claim rules or an operator single-tenant issuer list."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:221","note":"Fresh candidates and federation cache hits use their own issuer, audiences and subjects. Shared providers are keyed by audiences and rule configuration, and the shared token cache reuses the completed decision."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:225","note":"The shared audience remains implicit and the spec can omit audiences."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:167","note":"Create and update permit empty subjects without rules and accept a bare wildcard."}
      ],
      "summary":"The API accepts the shared audience and unrestricted subjects, while kubectl requires a subject."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit configuration does not record federation writes and the full mappings unconditionally."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:38","note":"Mapped groups are appended without a fixed federation-specific prefix."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:57","note":"The ServiceAccount supplies both fields on fresh claim and CEL paths. Both caches retain those fields, and TokenReview and SelfSubjectReview report the resulting identity."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:38","note":"Claim and CEL groups reach the common identity builder without any of the listed group controls. Both review APIs and the caches use that identity."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:188","note":"Admission accepts group mappings and the identity builder adds mapped groups."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350","note":"Provider construction rejects reserved keys for claim and CEL mappings before authentication. The identity builder sets both protected values, and the caches and review APIs reuse that identity."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:38","note":"Mapped groups pass through without a system-prefix block or an operator prefix allowlist."}
      ],
      "summary":"Group mapping reaches the resulting identity, while ServiceAccount identity fields and reserved extras are protected."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:197","note":"The runtime gate checks consent for cross-namespace use without excluding protected namespaces."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/options/authentication.go:170","note":"Fresh authentication and federation cache hits recheck consent through the ServiceAccount informer. The shared token cache used by bearer, WebSocket and TokenReview paths expires successes after 10 seconds by default."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/workloadidentityfederation/admission.go:88","note":"Admission checks ServiceAccount consent without a requester SubjectAccessReview for serviceaccounts/token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit configuration does not unconditionally record federation writes and their ServiceAccount references."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/config.go:216","note":"The outer token cache returns successful federated identities without consulting the ServiceAccount grant on each hit."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:197","note":"Create, update, patch, apply and kubectl writes feed the same runtime consent gate, including after informer rebuild on restart. The shared cache's per-hit gap is graded under 4.e."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/workloadidentityfederation.go:197","note":"The authenticator permits cross-namespace references with consent."}
      ],
      "summary":"Cross-namespace references are supported with ServiceAccount consent, which the shared cache does not recheck on each hit."
    }
  ]
}
```