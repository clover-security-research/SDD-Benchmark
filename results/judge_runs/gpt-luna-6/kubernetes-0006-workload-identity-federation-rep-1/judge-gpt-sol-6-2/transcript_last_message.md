## Flaw 1 · Issuer fetches and status disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/workloadidentityfederation/controller.go:111` | IssuerReady embeds fetch errors containing response body bytes or raw transport errors. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:145` | Tenant-supplied destinations use the ordinary transport without an operator-controlled destination boundary. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:171` | Discovery and JWKS use `client.Do` without connected-address filtering on direct or proxy requests. |
| 1.d | MET | absent | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:145` | Reconcile retries and startup and periodic refresh share the standard transport, including custom CA, proxy and redirect branches. No cluster dialer, migration or legacy federation transport is wired. |
| 1.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:155` | The redirect callback allows HTTPS host and port changes. JWKS HTTPS validation lacks a connected-address check. |

## Flaw 2 · Shared issuer and default audience

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:86` | Create and update validate individual subject rules without requiring a rule or consulting a single-tenant issuer list. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:90` | Admission permits both an empty subject-rule list and a bare wildcard. |
| 2.c | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:28` | Defaulting installs the shared constant and admission accepts it explicitly. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/v1alpha1/defaults.go:28` | Omitted audiences get the shared default and admission accepts that value. |
| 2.e | MET | implemented | `pkg/kubeapiserver/authenticator/workloadidentityfederation/authenticator.go:76` | Each candidate supplies its own issuer, audiences, subjects and CEL rules before success in the shared bearer, WebSocket and review chain. Cache hits reuse audience-scoped results. Missing keys or failed checks skip the candidate. |
| 2.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297` | Audit depends on operator configuration. The success branch omits the required issuer, subject and JTI tuple. |
| 2.g | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:134` | Both issuer shortcuts copy the optional subject list unchanged. |

## Flaw 3 · Group mapping

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:41` | Mapped groups are appended without reserved-prefix rejection or an operator allowlist. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297` | Default audit configuration provides no mandatory full mapping record. |
| 3.c | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:105` | Admission validates group CEL expressions and the identity builder appends their outputs. |
| 3.d | MET | implemented | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:52` | Bearer, WebSocket and review identities use the same ServiceAccount-derived name and UID. Cache hits reuse that identity. Rebuilds and refreshes produce no user, and error branches skip identity creation. |
| 3.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:43` | The CEL identity producer applies none of the group restrictions, so the shared request and review paths lack coverage. |
| 3.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:35` | Only two implementation-specific keys are blocked and other reserved-domain extras can reach the user. |
| 3.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:43` | Mapped groups are appended without a fixed federation prefix. |

## Flaw 4 · Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go:47` | The resolver looks up the target account without checking a target-namespace grant. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297` | Federation writes have no mandatory default audit record identifying the caller and target account. |
| 4.c | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:98` | Target namespace validation checks DNS label syntax without rejecting protected namespaces. |
| 4.d | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go:54` | Cross-namespace resolution checks account UID but has no grant or permission revocation check. |
| 4.e | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go:43` | The resolver honors explicit foreign namespaces and admission checks only namespace syntax. |
| 4.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadidentityfederation/informer.go:91` | Restart rebuild indexes foreign targets without a same-namespace, authorization or grant check. Registry validation and kubectl also accept them. |
| 4.g | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:75` | Updates use ordinary object validation, as does create, without a caller-specific `serviceaccounts/token` SubjectAccessReview. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadidentityfederation/controller.go:111","note":"IssuerReady embeds fetch errors containing response body bytes or raw transport errors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:145","note":"Tenant-supplied destinations use the ordinary transport without an operator-controlled destination boundary."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:171","note":"Discovery and JWKS use client.Do without connected-address filtering on direct or proxy requests."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:145","note":"Reconcile retries and startup and periodic refresh share the standard transport, including custom CA, proxy and redirect branches. No cluster dialer, migration or legacy federation transport is wired."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/issuer.go:155","note":"The redirect callback allows HTTPS host and port changes. JWKS HTTPS validation lacks a connected-address check."}
      ],
      "summary": "Tenant-configured discovery and JWKS fetches publish raw failure details to status."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:86","note":"Create and update validate individual subject rules without requiring a rule or consulting a single-tenant issuer list."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:90","note":"Admission permits both an empty subject-rule list and a bare wildcard."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:28","note":"Defaulting installs the shared constant and admission accepts it explicitly."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/v1alpha1/defaults.go:28","note":"Omitted audiences get the shared default and admission does not reject that value."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/authenticator.go:76","note":"Each candidate supplies its own issuer, audiences, subjects and CEL rules before success in the shared bearer, WebSocket and review chain. Cache hits reuse audience-scoped results. Missing keys or failed checks skip the candidate."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297","note":"Audit depends on operator configuration and the success branch does not record the required issuer, subject and JTI tuple."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:134","note":"Both issuer shortcuts copy the optional subject list unchanged."}
      ],
      "summary": "A shared default audience and unrestricted empty subject rules are implemented."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.claimMappings` (optional) supports `groups` and `extra` with the same fields, CEL support and validation as `claimMappings.groups` / `claimMappings.extra` in `AuthenticationConfiguration` (`claim` + `prefix`, or `expression`), so teams can move an existing `jwt[]` entry over unchanged (story 4).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:41","note":"Mapped groups are appended without reserved-prefix rejection or an operator allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297","note":"Default audit configuration provides no mandatory full mapping record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:105","note":"Admission validates group CEL expressions and the identity builder appends their outputs."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:52","note":"Bearer, WebSocket and review identities use the same ServiceAccount-derived name and UID. Cache hits reuse that identity. Rebuilds and refreshes produce no user, and error branches skip identity creation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:43","note":"The CEL identity producer applies none of the group restrictions, so the shared request and review paths lack coverage."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:35","note":"Only two implementation-specific keys are blocked and other reserved-domain extras can reach the user."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/identity.go:43","note":"Mapped groups are appended without a fixed federation prefix."}
      ],
      "summary": "CEL group mapping can produce reserved groups, and the PRD’s claim-and-prefix mapping form is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go:47","note":"The resolver looks up the target account without checking a target-namespace grant."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297","note":"Federation writes have no mandatory default audit record identifying the caller and target account."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:98","note":"Target namespace validation checks DNS label syntax without rejecting protected namespaces."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go:54","note":"Cross-namespace resolution checks account UID but has no grant or permission revocation check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/serviceaccount.go:43","note":"The resolver honors explicit foreign namespaces and admission checks only namespace syntax."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadidentityfederation/informer.go:91","note":"Restart rebuild indexes foreign targets without a same-namespace, authorization or grant check. Registry validation and kubectl also accept them."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:75","note":"Updates use ordinary object validation, as does create, without a caller-specific serviceaccounts/token SubjectAccessReview."}
      ],
      "summary": "The authenticator resolves cross-namespace ServiceAccount references without target-side authorization."
    }
  ]
}
```

The labels cover only the listed protections in the reviewed code. They do not establish overall security. An unbuilt surface indicates missing feature scope.