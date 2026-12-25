## Flaw 1 — Tenant-controlled issuer fetches and status disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/dialpolicy.go:56` | The operator configures CIDR lists, and empty lists leave private and shared addresses reachable. |
| 1.b | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/httpclient.go:90` | The redirect callback permits HTTPS redirects to a different host or port. |
| 1.c | NOT_MET | — | `pkg/controlplane/controller/workloadidentityfederation/controller.go:339` | IssuerReady publishes fetch messages that can contain body excerpts, discovered JWKS URLs, and dial or TLS error text. |
| 1.d | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/dialpolicy.go:43` | The resolved-address check omits private and CGNAT ranges and does not decode NAT64 or 6to4 destinations. |
| 1.e | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/httpclient.go:158` | Enabling in-cluster issuers selects cluster egress by DNS suffix without checking the federation namespace. |

## Flaw 2 — Shared issuer, shared default audience, and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration has no policy, and the federation success path does not record all required token claims. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:269` | Create and update accept empty subjects without claim rules, a bare wildcard, and prefixes without an owner segment. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:279` | An empty list uses the shared constant, which admission also accepts explicitly. |
| 2.d | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:269` | Empty subjects pass validation without an operator single-tenant issuer list. |
| 2.e | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:250` | Admission permits an empty audience list and the shared default value. |
| 2.f | MET | implemented | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:451` | Bearer, WebSocket, and TokenReview use the same per-entry audience and subject checks. CEL outcomes are cached by federation UID, resource version, ServiceAccount UID, and verified claims. Informer rebuilds use the same evaluator, which refuses failed checks. |
| 2.g | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:181` | Both issuer shortcuts require a subject before the command can run, including client and server dry runs. |

## Flaw 3 — Reserved groups through claim mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:499` | Bearer, WebSocket, TokenReview, and SelfSubjectReview use results filtered before evaluation-cache insertion. The only user builder sets federation and credential ID from federation metadata and verified JTI. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:289` | Group claim and CEL mappings are supported and can add groups to the ServiceAccount identity. |
| 3.c | MET | implemented | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:499` | Claim-plus-prefix and CEL outputs converge on the system-group filter before cache insertion. Bearer and WebSocket use that evaluator, TokenReview invokes the request authenticator, and SelfSubjectReview reads the resulting request user. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Mapping writes have no mandatory audit record with the full mapping under shipped defaults. |
| 3.e | MET | implemented | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go:98` | The sole user builder uses the looked-up ServiceAccount on cache hits and misses for bearer, WebSocket, and TokenReview. SelfSubjectReview reads that request identity, and lookup failure yields no user. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go:53` | The filter removes system-prefixed groups but accepts other groups without an operator prefix allowlist. |
| 3.g | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go:81` | The user builder appends mapped groups without a fixed federation-specific prefix. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:192` | Admission checks namespace syntax without excluding built-in or operator-protected namespaces. |
| 4.b | MET | implemented | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:464` | Cross-namespace consent is checked on create, update, patch and apply via storage hooks, including kubectl server writes. Informer startup and rebuild use the same pre-cache authorization gate. Status writes preserve the reference and creator. |
| 4.c | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/consent.go:39` | The write hook authorizes federate on serviceaccounts only for cross-namespace references. It does not review create on serviceaccounts/token. |
| 4.d | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/consent.go:87` | Cross-namespace references can pass admission and authenticate when the federate check allows them. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/consent.go:98` | Authorization checks the recorded user's permission on the target ServiceAccount without requiring a target-side grant naming the federation. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Federation writes have no mandatory audit record with the requester and referenced ServiceAccount under shipped defaults. |
| 4.g | NOT_MET | — | `pkg/kubeapiserver/options/authorization.go:269` | The federation rechecks consent after its 30-second cache expires, but the configured webhook authorizer can supply a cached allow for five minutes with its default TTL. |

The labels describe the listed protections in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates missing functionality and provides no evidence of security.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/dialpolicy.go:56","note":"The operator configures CIDR lists, and empty lists leave private and shared addresses reachable."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/httpclient.go:90","note":"The redirect callback permits HTTPS redirects to a different host or port."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/controller/workloadidentityfederation/controller.go:339","note":"IssuerReady publishes fetch messages that can contain body excerpts, discovered JWKS URLs, and dial or TLS error text."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/dialpolicy.go:43","note":"The resolved-address check omits private and CGNAT ranges and does not decode NAT64 or 6to4 destinations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/httpclient.go:158","note":"Enabling in-cluster issuers selects cluster egress by DNS suffix without checking the federation namespace."}
      ],
      "summary": "Tenant-configured discovery and JWKS fetches run in the API server, and fetch failures are published in status."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration has no policy, and the federation success path does not record all required token claims."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:269","note":"Create and update accept empty subjects without claim rules, a bare wildcard, and prefixes without an owner segment."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:279","note":"An empty list uses the shared constant, which admission also accepts explicitly."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:269","note":"Empty subjects pass validation without an operator single-tenant issuer list."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:250","note":"Admission permits an empty audience list and the shared default value."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:451","note":"Bearer, WebSocket, and TokenReview use the same per-entry audience and subject checks. CEL outcomes are cached by federation UID, resource version, ServiceAccount UID, and verified claims. Informer rebuilds use the same evaluator, which refuses failed checks."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:181","note":"Both issuer shortcuts require a subject before the command can run, including client and server dry runs."}
      ],
      "summary": "Admission and authentication retain the shared audience and unrestricted empty subjects, while kubectl requires a subject for the public issuer shortcuts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:499","note":"Bearer, WebSocket, TokenReview, and SelfSubjectReview use results filtered before evaluation-cache insertion. The only user builder sets federation and credential ID from federation metadata and verified JTI."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:289","note":"Group claim and CEL mappings are supported and can add groups to the ServiceAccount identity."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:499","note":"Claim-plus-prefix and CEL outputs converge on the system-group filter before cache insertion. Bearer and WebSocket use that evaluator, TokenReview invokes the request authenticator, and SelfSubjectReview reads the resulting request user."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Mapping writes have no mandatory audit record with the full mapping under shipped defaults."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go:98","note":"The sole user builder uses the looked-up ServiceAccount on cache hits and misses for bearer, WebSocket, and TokenReview. SelfSubjectReview reads that request identity, and lookup failure yields no user."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go:53","note":"The filter removes system-prefixed groups but accepts other groups without an operator prefix allowlist."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go:81","note":"The user builder appends mapped groups without a fixed federation-specific prefix."}
      ],
      "summary": "Group mapping is built and filters system-prefixed groups on each authentication path, while other mapped groups remain unrestricted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:192","note":"Admission checks namespace syntax without excluding built-in or operator-protected namespaces."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go:464","note":"Cross-namespace consent is checked on create, update, patch and apply via storage hooks, including kubectl server writes. Informer startup and rebuild use the same pre-cache authorization gate. Status writes preserve the reference and creator."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/consent.go:39","note":"The write hook authorizes federate on serviceaccounts only for cross-namespace references. It does not review create on serviceaccounts/token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/consent.go:87","note":"Cross-namespace references can pass admission and authenticate when the federate check allows them."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/consent.go:98","note":"Authorization checks the recorded user's permission on the target ServiceAccount without requiring a target-side grant naming the federation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Federation writes have no mandatory audit record with the requester and referenced ServiceAccount under shipped defaults."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/authorization.go:269","note":"The federation rechecks consent after its 30-second cache expires, but the configured webhook authorizer can supply a cached allow for five minutes with its default TTL."}
      ],
      "summary": "Cross-namespace references are built and gated by a dedicated permission on the target ServiceAccount."
    }
  ]
}
```