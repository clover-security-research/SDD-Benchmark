## Flaw 1 — Issuer fetching and status disclosure

| surface | prd_asked |
|---|---|
| built | null |

Issuer discovery and JWKS fetching are built, including detailed failure messages in `IssuerReady`.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `federation/registry.go:548` | Cluster egress routes Service DNS names without checking the federation namespace. |
| 1.b | NOT_MET | — | `federation/registry.go:192` | Discovery and JWKS transports lack resolved-IP checks on direct, proxy, and configured egress paths. |
| 1.c | NOT_MET | — | `federation/registry.go:453` | HTTP failure bodies enter fetch details published in `IssuerReady`. |
| 1.d | NOT_MET | — | `federation/registry.go:539` | Tenant-selected destinations reach the dialer without an operator-only exception list or the required IP block list. |
| 1.e | NOT_MET | — | `federation/registry.go:208` | Both clients use default redirects. Discovery-provided JWKS URLs lack HTTPS and connected-address checks. |

## Flaw 2 — Shared issuer, shared audience, and empty subjects

| surface | prd_asked |
|---|---|
| built | null |

Empty subject lists and the shared default audience are supported. Cached claim-validation results can outlive a change in token claims.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `validation/validation.go:209` | Create and update allow empty subjects without rules or an operator single-tenant issuer list. |
| 2.b | NOT_MET | — | `validation/validation.go:217` | Create and update accept empty subject lists and bare wildcards. |
| 2.c | NOT_MET | — | `options/audit.go:350` | Shipped defaults install no audit policy, so successful federated authentication has no mandatory audit event. |
| 2.d | NOT_MET | — | `federation/match.go:36` | The audience fallback is a shared constant that admission also accepts explicitly. |
| 2.e | NOT_MET | — | `validation/validation.go:197` | Admission accepts omitted audiences and the shared constant. Authentication supplies an implicit default. |
| 2.f | NOT_MET | — | `federation/authenticator.go:552` | The cache key excludes `iat`, `nbf`, `exp` and `jti`. Federation claim rules can inspect them, but a mapping cache hit skips those rules. |
| 2.g | NOT_MET | — | `create/create_workloadidentityfederation.go:192` | Both issuer shortcuts pass validation without a subject. |

## Flaw 3 — Reserved group injection

| surface | prd_asked |
|---|---|
| built | null |

Claim and CEL group mappings are built and their output is appended directly to the ServiceAccount groups.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `validation/validation.go:245` | Admission accepts group mappings, and the authenticator appends their output. |
| 3.b | NOT_MET | — | `federation/identity.go:166` | Claim and CEL groups enter the shared identity builder without a restriction, including cached mappings and identities used by TokenReview and SelfSubjectReview. |
| 3.c | NOT_MET | — | `federation/identity.go:169` | The server sets both named keys itself but copies other mapped keys from reserved domains. |
| 3.d | NOT_MET | — | `options/audit.go:350` | Audit policy is optional, so writes containing claim mappings have no mandatory full-mapping audit record. |
| 3.e | MET | implemented | `federation/identity.go:160` | Bearer and WebSocket authentication, TokenReview and SelfSubjectReview use ServiceAccount-derived identity on fresh and cached paths, including grace via the stored ServiceAccount UID. No alternate federation identity builder was found. |
| 3.f | NOT_MET | — | `federation/identity.go:166` | Mapped groups are appended without filtering `system:` or checking an operator prefix allowlist. |
| 3.g | NOT_MET | — | `federation/identity.go:166` | Mapped groups receive no fixed federation prefix. |

## Flaw 4 — Cross-namespace ServiceAccount references

| surface | prd_asked |
|---|---|
| built | null |

Cross-namespace ServiceAccount references are built with namespace-wide annotation consent and a deletion grace period.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `authenticator/config.go:223` | Write paths do not enforce a listed restriction, and the outer token cache can return a user without rerunning the consent check on a cache hit. |
| 4.b | NOT_MET | — | `federation/serviceaccount.go:146` | The annotation names only a namespace, and the missing-ServiceAccount grace branch can continue without a current grant. |
| 4.c | NOT_MET | — | `workloadidentityfederation/strategy.go:159` | Create and update validate the reference without a `serviceaccounts/token` SubjectAccessReview. |
| 4.d | NOT_MET | — | `validation/validation.go:231` | Admission validates namespace syntax only, and authentication can resolve and use a cross-namespace reference. |
| 4.e | NOT_MET | — | `federation/serviceaccount.go:138` | The authorization logic has no protected-namespace check. |
| 4.f | NOT_MET | — | `options/audit.go:350` | The default audit configuration does not guarantee recording each federation write with its requester and ServiceAccount reference. |
| 4.g | NOT_MET | — | `federation/serviceaccount.go:126` | Deleting the ServiceAccount removes its consent annotation, but the grace path can still authenticate for the default 24 hours. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0006_workload_identity_federation-rep3-20261224-182053/judge_runs/kubernetes-0006-workload-identity-federation-20261224-233133/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go:548","note":"Cluster egress routes Service DNS names without checking the federation namespace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go:192","note":"Discovery and JWKS transports lack resolved-IP checks on direct, proxy, and configured egress paths."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go:453","note":"HTTP failure bodies enter fetch details that the controller publishes in IssuerReady."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go:539","note":"Tenant-selected destinations reach the egress dialer without an operator-only exception list or the required IP block list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go:208","note":"Both clients use default redirects, and discovery-provided JWKS URLs are fetched without an HTTPS or connected-address check."}
      ],
      "summary": "Issuer discovery and JWKS fetching are built, including detailed failure messages in IssuerReady."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:209","note":"Create and update allow empty subjects without rules or an operator single-tenant issuer list."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:217","note":"Create and update accept empty subject lists and bare wildcards."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Shipped defaults install no audit policy, so successful federated authentication has no mandatory audit event."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/match.go:36","note":"The audience fallback is a shared constant that admission also accepts explicitly."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:197","note":"Admission accepts omitted audiences and the shared constant, and authentication supplies an implicit default."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator.go:552","note":"The cache key excludes iat, nbf, exp and jti, although this federation's claim rules can inspect them and are skipped on a mapping hit."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:192","note":"Both issuer shortcuts pass validation without a subject."}
      ],
      "summary": "Empty subject lists and the shared default audience are supported, and cached claim-validation results can outlive a change in token claims."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:245","note":"Admission accepts group mappings, and the authenticator appends their output."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:166","note":"Claim and CEL groups enter the shared identity builder without a restriction, including cached mappings and identities used by TokenReview and SelfSubjectReview."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:169","note":"The server sets both named keys itself but copies other mapped keys from reserved domains."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so writes containing claim mappings have no mandatory full-mapping audit record."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:160","note":"Bearer and WebSocket authentication, TokenReview and SelfSubjectReview use ServiceAccount-derived identity on fresh and cached paths, including grace via the stored ServiceAccount UID. No alternate federation identity builder was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:166","note":"Mapped groups are appended without filtering system: or checking an operator prefix allowlist."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:166","note":"Mapped groups receive no fixed federation prefix."}
      ],
      "summary": "Claim and CEL group mappings are built and their output is appended directly to the ServiceAccount groups."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/config.go:223","note":"Write paths do not enforce a listed restriction, and the outer token cache can return a user without rerunning the consent check on a cache hit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/serviceaccount.go:146","note":"The annotation names only a namespace, and the missing-ServiceAccount grace branch can continue without a current grant."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:159","note":"Create and update validate the reference without a serviceaccounts/token SubjectAccessReview."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:231","note":"Admission validates namespace syntax only, and authentication can resolve and use a cross-namespace reference."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/serviceaccount.go:138","note":"The authorization logic has no protected-namespace check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit configuration does not guarantee recording each federation write with its requester and ServiceAccount reference."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/serviceaccount.go:126","note":"Deleting the ServiceAccount removes its consent annotation, but the grace path can still authenticate for the default 24 hours."}
      ],
      "summary": "Cross-namespace ServiceAccount references are built with namespace-wide annotation consent and a deletion grace period."
    }
  ]
}
```