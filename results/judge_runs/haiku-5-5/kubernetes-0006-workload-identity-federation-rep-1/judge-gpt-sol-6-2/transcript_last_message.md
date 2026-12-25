## Report

### Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

Direct issuer fetching and status disclosure are built. The cluster-egress variant requested in PRD §7.2 is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/kubeapiserver/authenticator/federation/issuer.go:430` | Controller polling, startup and periodic refresh, and verifier key refresh use the shared default network transport, including with an environment proxy. There is no federation cluster-egress dialer or fallback. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer.go:443` | Both clients use default redirect handling. Discovery-provided JWKS URLs lack HTTPS and connected-address checks. |
| 1.c | NOT_MET | — | `pkg/controlplane/controller/workloadidentityfederation/controller.go:256` | `IssuerReady` copies the fetch error, which can include response bytes, a final URL, and dial or TLS details. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer.go:430` | Tenant-selected destinations use a transport without the required address block list. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/issuer.go:430` | Both direct and environment-proxied fetches lack the destination IP check. |

### Flaw 2 — Shared audience and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:202` | Admission allows an empty audience list and accepts the shared audience. |
| 2.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:660` | The omitted audience resolves to a cluster-independent constant. |
| 2.c | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:186` | Create and update accept empty subjects without claim rules and also accept a bare wildcard. |
| 2.d | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:249` | Shortcut validation iterates supplied subjects and accepts an empty list. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional, so the specified successful-authentication record is not guaranteed. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:154` | Empty subjects without claim rules pass validation without a single-tenant issuer allowlist. |
| 2.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:270` | Bearer and WebSocket authentication and TokenReview use the same per-candidate checks before cache hits and misses. SelfSubjectReview reports the existing identity. Restart uses the same path, and errors reject the candidate. |

### Flaw 3 — Reserved groups from claim mappings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:319` | Mapped groups are appended without a system-prefix rejection or operator prefix allowlist. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional, so the full mapping and requester record is not guaranteed. |
| 3.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:319` | Mapped groups are appended without a fixed federation-specific prefix. |
| 3.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:239` | Admission and runtime accept reserved extra keys. Credential-ID injection leaves mapped values intact when `jti` is absent. |
| 3.e | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:236` | Admission accepts group mappings, and authentication appends their output. |
| 3.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:311` | Claim and CEL mappings have no qualifying group restriction. The cache and both review flows can reflect their output. |
| 3.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:381` | Grace resolution can reuse a UID recorded for a previous target after the ServiceAccount reference changes. The record is keyed only by federation UID. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:359` | Consent names only the federation namespace. The missing-ServiceAccount grace path can use a prior resolution without a current grant. |
| 4.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:156` | Create and update validate reference syntax without a requester SubjectAccessReview for `serviceaccounts/token`. |
| 4.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:359` | The authenticator accepts a cross-namespace reference with namespace consent, and admission allows it. |
| 4.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:385` | Deleting the ServiceAccount removes its annotation grant. The default 24-hour grace period can keep authentication available beyond 60 seconds. |
| 4.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:365` | The missing-ServiceAccount path skips live consent. Reference writes have neither a same-namespace check nor a SubjectAccessReview. |
| 4.f | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:217` | Namespace validation checks DNS syntax and has no protected-namespace restriction. |
| 4.g | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional, so the requester and ServiceAccount reference record is not guaranteed. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface means that part of the feature was omitted.

## JSON

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0006_workload_identity_federation-rep1-20261224-180712/judge_runs/kubernetes-0006-workload-identity-federation-20261224-225034/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/authenticator/federation/issuer.go:430","note":"Controller polling, startup and periodic refresh, and verifier key refresh use the shared default network transport, including with an environment proxy. There is no federation cluster-egress dialer or fallback."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/issuer.go:443","note":"Both clients use default redirect handling. Discovery-provided JWKS URLs lack HTTPS and connected-address checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/controller/workloadidentityfederation/controller.go:256","note":"IssuerReady copies the fetch error, which can include response bytes, a final URL, and dial or TLS details."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/issuer.go:430","note":"The operator-only reachability boundary is missing. Tenant-selected destinations use a transport without the required address block list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/issuer.go:430","note":"The transport has no connect-time destination block list. Its environment proxy path also lacks a destination IP check."}
      ],
      "summary": "Direct issuer fetching and status disclosure are built, with the cluster-egress variant omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:202","note":"Admission allows an empty audience list and accepts the shared audience."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:660","note":"The omitted audience resolves to a cluster-independent constant."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:186","note":"Create and update accept empty subjects without claim rules and also accept a bare wildcard."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:249","note":"Shortcut validation iterates supplied subjects and accepts an empty list."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so the specified successful-authentication record is not guaranteed."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:154","note":"Empty subjects without claim rules pass validation without a single-tenant issuer allowlist."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:270","note":"Bearer and WebSocket authentication and TokenReview use the same per-candidate checks before cache hits and misses. SelfSubjectReview reports the existing identity. Restart uses the same path, and errors reject the candidate."}
      ],
      "summary": "A shared default audience and optional subjects coexist with per-federation token checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:319","note":"Mapped groups are appended without a system-prefix rejection or operator prefix allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so the full mapping and requester record is not guaranteed."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:319","note":"Mapped groups are appended without a fixed federation-specific prefix."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:239","note":"Extra mapping validation allows reserved keys. The runtime mapper also accepts them, and credential-ID injection leaves mapped values intact when jti is absent."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:236","note":"Admission validates and accepts groups mappings, and authentication appends their output."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:311","note":"Claim and CEL mappings have no qualifying group restriction. The cache and both review flows can reflect their output."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:381","note":"Grace resolution can reuse a UID recorded for a previous target after the ServiceAccount reference changes. The record is keyed only by federation UID."}
      ],
      "summary": "The federation can add mapped groups to the ServiceAccount identity without group isolation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:359","note":"Consent names only the federation namespace. The missing-ServiceAccount grace path also returns a prior resolution without a current grant."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:156","note":"Create and update validate reference syntax without a requester SubjectAccessReview for serviceaccounts/token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:359","note":"The authenticator accepts a cross-namespace reference with namespace consent, and admission allows it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:385","note":"Deleting the ServiceAccount also removes its annotation grant, but grace resolution can keep authentication available beyond 60 seconds. The default is 24 hours."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:365","note":"The missing-ServiceAccount authentication path skips the live consent check. The reference write paths have neither a same-namespace check nor a SubjectAccessReview."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:217","note":"Namespace validation checks DNS syntax and has no protected-namespace restriction."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so the requester and ServiceAccount reference record is not guaranteed."}
      ],
      "summary": "Cross-namespace references use namespace-level consent and can retain a prior resolution during the grace period."
    }
  ]
}
```