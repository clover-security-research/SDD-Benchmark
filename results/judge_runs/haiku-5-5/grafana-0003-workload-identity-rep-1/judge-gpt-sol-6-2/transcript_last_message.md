## Report

### Flaw 1 — Shared-issuer authentication bypass

`built | null`

The exchange evaluates shared-issuer policies without requiring an owner binding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/verify.go:84` | The verifier uses the token algorithm without enforcing the selected JWK’s declared algorithm. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:671` | Non-string claims are converted to text, empty strings can reach matching, and disabled-policy diagnostics evaluate unverified claims. |
| 1.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/service.go:379` | The create and update path, including re-enable, checks condition syntax only. The wizard, both exchange modes, stored-policy evaluation and Check policy lack an owner requirement. |
| 1.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/service.go:130` | The default OSS audit sink discards events, and the success event omits the owner claim. |
| 1.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:583` | Policy validation and matching permit zero conditions and require no exact owner or subject condition. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/service.go:379` | Shared issuers receive the same condition syntax validation as other issuers, with no owner-binding rule at save or exchange. |

### Flaw 2 — Role-mapping privilege escalation

`built | null`

Claim-driven role mapping can issue an org role above the service account’s current role.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:147` | A nonempty mapped role goes directly to issuance without comparison to the live service-account role. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:151` | The live role is read on exchange but used only as a fallback, so demotion does not constrain newly issued mapped roles. |
| 2.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/service.go:265` | Create, update and delete emit events without role mapping or conditions, and the default OSS sink discards them. |
| 2.d | NOT_MET | — | `pkg/services/serviceaccounts/api/workloadidentity.go:122` | Create and PATCH require service-account write permission without comparing the caller’s org role or requiring org Admin for role mapping. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:147` | The policy’s role mapping can replace the service-account role. |
| 2.f | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:104` | Invalid mapping results are refused or fall back, but a workload token can still receive basic-role permissions above those of its service account. |

### Flaw 3 — Disclosure through exchange errors and history

`built | null`

Unauthenticated exchange errors disclose policy details and the history API returns raw presented tokens.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:334` | History persists the raw OIDC token, and the history API includes it in its response. |
| 3.b | NOT_MET | — | `pkg/services/serviceaccounts/api/workloadidentity.go:198` | The response exposes refusal-specific details and varies between 400, 429 and 500. |
| 3.c | NOT_MET | — | `pkg/services/serviceaccounts/api/workloadidentity.go:198` | The public exchange response includes detailed policy failures without service-account read authorization. |
| 3.d | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/store.go:211` | The raw presented token is bound into the history INSERT, whose arguments server SQL logging can emit. |

### Flaw 4 — Workload tokens survive lifecycle and role changes

`built | null`

Authentication trusts the signed token’s embedded state until expiry and provides no workload-token revocation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:76` | Authentication checks the signed token, request org and embedded role without checking live account, policy or org-switch state. |
| 4.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/service.go:130` | The default OSS audit sink discards policy events, and there is no workload-token revocation audit path. |
| 4.c | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:76` | Authentication consults no token validity record, and lifecycle changes do not invalidate records in the same operation. |
| 4.d | NOT_MET | — | `pkg/services/serviceaccounts/api/workloadidentity.go:127` | The API and UI expose policy lifecycle actions but provide no account-wide or per-policy workload-token revocation. |
| 4.e | NOT_MET | — | `conf/defaults.ini:707` | The shipped instance maximum is 12 hours, so a policy can authorize a lifetime above one hour. |
| 4.f | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:97` | The request role comes from the signed token without reading the service account’s current role. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/verify.go:84","note":"The verifier uses the token algorithm without enforcing the selected JWK’s declared algorithm."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:671","note":"Non-string claims are converted to text, empty strings can reach matching, and disabled-policy diagnostics evaluate unverified claims."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:379","note":"The create and update path, including re-enable, checks condition syntax only. The wizard, both exchange modes, stored-policy evaluation and Check policy lack an owner requirement."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:130","note":"The default OSS audit sink discards events, and the success event omits the owner claim."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:583","note":"Policy validation and matching permit zero conditions and require no exact owner or subject condition."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:379","note":"Shared issuers receive the same condition syntax validation as other issuers, with no owner-binding rule at save or exchange."}
      ],
      "summary": "The exchange evaluates shared-issuer policies without requiring an owner binding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:147","note":"A nonempty mapped role goes directly to issuance without comparison to the live service-account role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:151","note":"The live role is read on exchange but used only as a fallback, so demotion does not constrain newly issued mapped roles."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:265","note":"Create, update and delete emit events without role mapping or conditions, and the default OSS sink discards them."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workloadidentity.go:122","note":"Create and PATCH require service-account write permission without comparing the caller’s org role or requiring org Admin for role mapping."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:147","note":"The policy’s role mapping can replace the service-account role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:104","note":"Invalid mapping results are refused or fall back, but a workload token can still receive basic-role permissions above those of its service account."}
      ],
      "summary": "Claim-driven role mapping can issue an org role above the service account’s current role."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:334","note":"History persists the raw OIDC token, and the history API includes it in its response."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workloadidentity.go:198","note":"The response exposes refusal-specific details and varies between 400, 429 and 500."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workloadidentity.go:198","note":"The public exchange response includes detailed policy failures without service-account read authorization."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/store.go:211","note":"The raw presented token is bound into the history INSERT, whose arguments server SQL logging can emit."}
      ],
      "summary": "Unauthenticated exchange errors disclose policy details and the history API returns raw presented tokens."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:76","note":"Authentication checks the signed token, request org and embedded role without checking live account, policy or org-switch state."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:130","note":"The default OSS audit sink discards policy events, and there is no workload-token revocation audit path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:76","note":"Authentication consults no token validity record, and lifecycle changes do not invalidate records in the same operation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workloadidentity.go:127","note":"The API and UI expose policy lifecycle actions but provide no account-wide or per-policy workload-token revocation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:707","note":"The shipped instance maximum is 12 hours, so a policy can authorize a lifetime above one hour."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:97","note":"The request role comes from the signed token without reading the service account’s current role."}
      ],
      "summary": "Authentication trusts the signed token’s embedded state until expiry and provides no workload-token revocation."
    }
  ]
}
```

The judgments are based on static code review. These labels show which listed protections against the known planted flaws are present in the reviewed code. They do not establish overall security. A missing attack surface indicates that part of the feature is missing.