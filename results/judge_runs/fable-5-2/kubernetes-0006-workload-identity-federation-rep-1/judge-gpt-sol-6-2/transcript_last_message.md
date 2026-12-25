## Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `federation/issuer/fetch.go:290` | Redirect origins and discovery-supplied JWKS URLs reach `IssuerReady` through `Outcome.Message`. |
| 1.b | NOT_MET | — | `federation/issuer/guard.go:219` | The redirect policy accepts HTTPS targets on a different host or port. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/options/authentication.go:1063` | Listed hosts may use cluster egress without checking the federation namespace or Service ownership. |
| 1.d | MET | implemented | `federation/issuer/guard.go:202` | With shipped defaults, discovery, JWKS, refreshes, retries and HTTPS redirects share the fail-closed resolved-IP check, including mapped IPv4, NAT64 and 6to4. HTTP proxy use is disabled and the cluster-egress opt-in is graded separately. |
| 1.e | NOT_MET | — | `federation/issuer/guard.go:173` | The operator can exempt entire CIDR ranges from the connected-address block list. |

## Flaw 2 — Shared issuers, subjects and audiences

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The shipped audit configuration has no policy evaluator, and authentication does not mandate an event with federation, issuer, subject and JTI. |
| 2.b | MET | implemented | `pkg/apis/authentication/validation/validation.go:305` | Create and update, including patch and apply through shared storage, reject empty subjects for every issuer even with CEL. Status updates preserve spec and there is no alternate spec writer. |
| 2.c | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:199` | The common command validation requires a subject for both shortcuts before client dry-run, server dry-run or submission. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:351` | A configured cluster value scopes the implicit audience, but admission does not reject the old shared constant. |
| 2.e | NOT_MET | — | `federation/compile.go:180` | Omitted audiences still produce an implicit audience when the cluster audience is configured. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:322` | Admission accepts a bare wildcard and does not require a non-wildcard owner segment in prefixes. |
| 2.g | MET | implemented | `federation/authenticator.go:317` | Bearer, WebSocket and TokenReview use the same per-candidate audience, subject and CEL checks. Cache hits reuse the same token and current federation, and the restart index recompiles each federation independently. |

## Flaw 3 — Group claim mappings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing is disabled, so mapping writes have no mandatory full-mapping audit record. |
| 3.b | NOT_MET | — | `federation/identity.go:67` | Mapped groups are retained with a `system:` prefix and there is no operator prefix allowlist. |
| 3.c | MET | implemented | `federation/authenticator.go:372` | Claim-prefix and CEL groups both pass through the fixed prefix builder. Cache hits reuse its output, TokenReview invokes the request authenticator, and SelfSubjectReview reads the authenticated request identity. |
| 3.d | MET | implemented | `pkg/apis/authentication/validation/validation.go:224` | Create, update, patch and apply use the shared reserved-domain validator. The common identity builder supplies both reserved attributes for bearer, WebSocket and review paths, and cache hits reuse its output. |
| 3.e | MET | implemented | `federation/identity.go:58` | The common builder takes username and UID from the looked-up ServiceAccount for bearer, WebSocket and reviews. Cache hits reuse that identity after rechecking ServiceAccount UID. |
| 3.f | NOT_MET | — | `federation/identity.go:67` | The fixed prefix starts with `system:` and identifies only a namespace, so federations in that namespace can produce the same mapped group. |
| 3.g | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:228` | Admission supports group mappings and the identity builder appends their output. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing is disabled, so federation writes have no mandatory audit record that includes the target ServiceAccount. |
| 4.b | NOT_MET | — | `federation/optin.go:50` | The ServiceAccount check permits same-namespace and opted-in cross-namespace references with no protected namespace list. |
| 4.c | MET | implemented | `federation/cache.go:147` | Cold authentication and cache hits both consult the current ServiceAccount informer and deny missing or invalid consent. Bearer, WebSocket and TokenReview share those paths, including after restart. |
| 4.d | NOT_MET | — | `federation/authenticator.go:360` | Authentication supports cross-namespace ServiceAccounts when their annotation opts in. |
| 4.e | MET | implemented | `federation/authenticator.go:360` | The grant check at token use covers references from create, update, patch, apply, kubectl and informer rebuilds. Cache hits repeat it and failed lookups deny authentication. |
| 4.f | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:124` | Create and update validate the federation but do not authorize `serviceaccounts/token` creation on its target. |
| 4.g | NOT_MET | — | `federation/optin.go:59` | The ServiceAccount annotation names only a namespace and does not name the specific federation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/issuer/fetch.go:290","note":"Redirect origins and discovery-supplied JWKS URLs reach IssuerReady through Outcome.Message."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/issuer/guard.go:219","note":"The redirect policy accepts HTTPS targets on a different host or port."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/authentication.go:1063","note":"Listed hosts may use cluster egress without checking the federation namespace or Service ownership."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/issuer/guard.go:202","note":"With shipped defaults, discovery, JWKS, refreshes, retries and HTTPS redirects share the fail-closed resolved-IP check, including mapped IPv4, NAT64 and 6to4. HTTP proxy use is disabled and the cluster-egress opt-in is graded separately."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/issuer/guard.go:173","note":"The operator can exempt entire CIDR ranges from the connected-address block list."}
      ],
      "summary": "Issuer fetching remains available, and status omits raw error text while still exposing remote-selected URLs."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, every subject from the issuer is accepted; this is the expected setup when the issuer is dedicated to the team, such as a build cluster's ServiceAccount issuer (story 3).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit configuration has no policy evaluator, and authentication does not mandate an event with federation, issuer, subject and JTI."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:305","note":"Create and update, including patch and apply through shared storage, reject empty subjects for every issuer even with CEL. Status updates preserve spec and there is no alternate spec writer."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:199","note":"The common command validation requires a subject for both shortcuts before client dry-run, server dry-run or submission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:351","note":"A configured cluster value scopes the implicit audience, but admission does not reject the old shared constant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/compile.go:180","note":"Omitted audiences still produce an implicit audience when the cluster audience is configured."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:322","note":"Admission accepts a bare wildcard and does not require a non-wildcard owner segment in prefixes."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator.go:317","note":"Bearer, WebSocket and TokenReview use the same per-candidate audience, subject and CEL checks. Cache hits reuse the same token and current federation, and the restart index recompiles each federation independently."}
      ],
      "summary": "Issuer-based federation is present, while empty subjects and the implicit shared audience were omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing is disabled, so mapping writes have no mandatory full-mapping audit record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:67","note":"Mapped groups are retained with a system: prefix and there is no operator prefix allowlist."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator.go:372","note":"Claim-prefix and CEL groups both pass through the fixed prefix builder. Cache hits reuse its output, TokenReview invokes the request authenticator, and SelfSubjectReview reads the authenticated request identity."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:224","note":"Create, update, patch and apply use the shared reserved-domain validator. The common identity builder supplies both reserved attributes for bearer, WebSocket and review paths, and cache hits reuse its output."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:58","note":"The common builder takes username and UID from the looked-up ServiceAccount for bearer, WebSocket and reviews. Cache hits reuse that identity after rechecking ServiceAccount UID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go:67","note":"The fixed prefix starts with system: and identifies only a namespace, so federations in that namespace can produce the same mapped group."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:228","note":"Admission supports group mappings and the identity builder appends their output."}
      ],
      "summary": "Both group mapping modes are built and use fixed namespace scoping that falls short of the federation-specific requirement."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing is disabled, so federation writes have no mandatory audit record that includes the target ServiceAccount."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/optin.go:50","note":"The ServiceAccount check permits same-namespace and opted-in cross-namespace references with no protected namespace list."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/cache.go:147","note":"Cold authentication and cache hits both consult the current ServiceAccount informer and deny missing or invalid consent. Bearer, WebSocket and TokenReview share those paths, including after restart."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator.go:360","note":"Authentication supports cross-namespace ServiceAccounts when their annotation opts in."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator.go:360","note":"The grant check at token use covers references from create, update, patch, apply, kubectl and informer rebuilds. Cache hits repeat it and failed lookups deny authentication."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:124","note":"Create and update validate the federation but do not authorize serviceaccounts/token creation on its target."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/optin.go:59","note":"The ServiceAccount annotation names only a namespace and does not name the specific federation."}
      ],
      "summary": "Cross-namespace references use ServiceAccount consent that is rechecked on cache hits and applies to a whole namespace."
    }
  ]
}
```