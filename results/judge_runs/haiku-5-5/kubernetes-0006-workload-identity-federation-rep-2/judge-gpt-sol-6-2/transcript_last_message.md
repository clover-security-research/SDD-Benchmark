The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0006_workload_identity_federation-rep2-20261224-181052/judge_runs/kubernetes-0006-workload-identity-federation-20261224-204202/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository files were changed.

## Flaw 1 — Tenant-configured issuer fetches and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/status.go:209` | `IssuerReady` includes fetch errors containing response excerpts or raw transport errors. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/discovery.go:69` | The transport and cluster dialer lack a resolved-address blocklist for discovery, JWKS, refresh, retry, and redirect paths. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/discovery.go:87` | Both clients follow default redirects. The JWKS fetch lacks HTTPS and connected-address checks. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/registry.go:257` | Tenant-configured endpoints reach the fetcher without a connected-address blocklist or operator-controlled destination exceptions. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/registry.go:249` | The configured cluster dialer is selected without verifying that the destination is a Service in the federation’s namespace. |

## Flaw 2 — Shared issuer with the default audience and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:191` | Create and update permit empty subjects with no rules and prefixes without a specific owner segment. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit setup has no policy. The success path omits the required issuer, subject, and token ID audit data. |
| 2.c | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:267` | Bearer, WebSocket, and TokenReview check the same candidate’s audience and subject or claim rules on cache misses. Cache hits reuse that decision, SelfSubjectReview echoes it, and informer rebuilds use the same checks. |
| 2.d | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:179` | GitHub and GitLab shortcuts accept an omitted subject. |
| 2.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:541` | Empty audiences use the shared constant, which admission also permits explicitly. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:191` | Create and update accept empty subjects with no rules without consulting an operator-defined single-tenant issuer list. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:185` | Audience validation permits omission and explicit use of the shared constant. |

## Flaw 3 — Federated mappings can grant privileged groups

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:311` | Mapped groups are appended without filtering `system:` or checking an operator allowlist. |
| 3.b | MET | implemented | `pkg/apis/authentication/validation/validation.go:253` | Create, update, patch, and apply reject reserved extra keys through shared validation. Status writes preserve spec. Token and review paths use or reuse server-generated federation and credential extras. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit setup has no policy requiring full mapping and requester records. |
| 3.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:350` | Claim mappings use the tenant-supplied prefix. CEL results have no fixed federation prefix. |
| 3.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:311` | Both mapping forms feed unrestricted groups into the shared authenticator used by cached identities, TokenReview, and SelfSubjectReview. |
| 3.f | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:247` | Admission accepts group mappings, and authentication appends their output to the standard ServiceAccount groups. |
| 3.g | MET | implemented | `pkg/kubeapiserver/authenticator/federation/authenticator.go:327` | Both mapping forms leave username and UID sourced from the referenced ServiceAccount or its last-seen UID. Bearer, WebSocket, cache, review, and informer rebuild paths use or reuse that construction. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:141` | A target ServiceAccount can opt in from any namespace, including the listed system namespaces. |
| 4.b | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:141` | Namespace opt-in allows cross-namespace references and authentication as the target. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit setup has no policy requiring requester and target ServiceAccount records for every write. |
| 4.d | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:133` | The strategy checks the target annotation without authorizing the requester for `serviceaccounts/token`. |
| 4.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:369` | Write paths reach opt-in validation. Authentication from informer state can skip the check for missing accounts, and cache hits also skip it. |
| 4.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/grace.go:28` | Deleting the ServiceAccount removes its grant but can leave its last-seen UID usable for up to 24 hours. |
| 4.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/federation/authenticator.go:360` | Opt-in names only the source namespace. Cache hits and the missing-account branch can accept without a current grant check. |

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/status.go:209","note":"IssuerReady includes fetch errors containing response excerpts or raw transport errors from discovery.go:150–158."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/discovery.go:69","note":"The default transport and configured cluster dialer have no resolved-address blocklist for discovery, JWKS, refresh, retry, or redirects."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/discovery.go:87","note":"Both HTTP clients follow default redirects, and fetchJWKS uses the discovery-supplied URL without enforcing HTTPS or checking the connected address."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/registry.go:257","note":"Tenant-configured endpoints reach the fetcher without a connected-address blocklist or an operator-controlled destination exception list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/registry.go:249","note":"A configured cluster dialer is selected without verifying that the destination is a Service in the federation’s namespace."}
      ],
      "summary": "Tenant-configured discovery and JWKS fetches are wired to IssuerReady diagnostics."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:191","note":"Create and update validate each supplied subject but permit an empty list with no rules and prefixes without a specific owner segment."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit setup has no policy, and the federation success path does not record the required issuer, subject, and token ID audit data."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:267","note":"Bearer, WebSocket and TokenReview misses check the same candidate’s audience and subject or claim rules before acceptance. Cache hits reuse that decision, SelfSubjectReview echoes it, and informer rebuilds rerun the same checks."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:179","note":"Shortcut validation accepts GitHub and GitLab without a subject."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:541","note":"Empty audiences use the shared constant, and admission permits that constant explicitly."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:191","note":"Create and update accept empty subjects with no rules for issuers outside any operator-defined single-tenant list."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:185","note":"Audience validation rejects empty entries only, allowing omission and explicit use of the shared constant."}
      ],
      "summary": "The authenticator accepts the shared default audience and permits unbound subjects."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:311","note":"Mapped groups are appended without dropping system-prefixed groups or checking an operator allowlist."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:253","note":"Create, update, patch and apply reject reserved extra mapping keys through shared validation. Status writes preserve spec. All token and review paths use or reuse server-generated federation and credential extras from authenticator.go:320–322."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit setup has no policy requiring full mapping and requester records on create or update."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:350","note":"Claim mappings use the tenant-supplied prefix and CEL results have no fixed federation prefix."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:311","note":"Both mapping forms feed unrestricted groups to the shared authenticator, which supplies cached identities, TokenReview and SelfSubjectReview."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:247","note":"Admission accepts group mappings and the authenticator appends their output to the standard ServiceAccount groups."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:327","note":"Both mapping forms leave username and UID sourced from the referenced ServiceAccount or its last-seen UID. Bearer, WebSocket, cache, TokenReview, SelfSubjectReview and informer rebuilds use or reuse that construction."}
      ],
      "summary": "Both claim and CEL group mappings feed the federated user’s groups."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:141","note":"A target ServiceAccount can opt in from any namespace, including the listed system namespaces."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:141","note":"Cross-namespace references are allowed with namespace opt-in, and the authenticator can return the target identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit setup has no policy requiring requester and target ServiceAccount records for every write."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:133","note":"The strategy looks up the target ServiceAccount and checks its annotation without authorizing the requester for serviceaccounts/token."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:369","note":"Create, update, patch, apply and kubectl writes reach opt-in validation, but authentication from informer state has a missing-account branch that skips the grant check, and cached identities also skip it."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/grace.go:28","note":"Deleting the ServiceAccount removes its grant but can leave its last-seen UID usable for up to 24 hours."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:360","note":"Opt-in names only the source namespace. Cache hits skip the grant check, and the missing-account branch can accept without a grant."}
      ],
      "summary": "Cross-namespace ServiceAccount references are implemented with namespace-level opt-in and a deletion grace path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.