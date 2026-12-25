## Flaw 1 — Issuer fetches and failure details

`partly_built | yes`

Tenant-configured discovery and JWKS fetches and status reporting exist. The PRD-requested response-body and raw dial or TLS error echo is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/fetcher.go:259` | HTTPS redirects can change host or port. |
| 1.b | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/fetcher.go:128` | IssuerReady includes the sanitized Content-Type and the failed hop URL, which can be a redirect or JWKS target. |
| 1.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:273` | The configured proxy resolves permitted hostnames without a destination IP check, including on discovery, JWKS and redirect requests. |
| 1.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:149` | The operator allowlist accepts wildcard suffixes that can exempt destinations from the private-address check. |
| 1.e | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:304` | Service dialing derives the namespace from the target hostname without comparing it with the federation namespace. |

## Flaw 2 — Shared issuers, subjects and audiences

`partly_built | yes`

Shared-issuer authentication exists. The PRD-requested empty-subject mode and implicit shared audience are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/apis/authentication/validation/federation.go:262` | Create and spec-changing updates require subjects for all issuers, including those with CEL rules. Status writes preserve spec and the informer rebuild revalidates it. |
| 2.b | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:275` | Unrecognized issuers can use a bare wildcard or a prefix without an owner segment. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | An audit policy and backend are optional, so successful authentications are not guaranteed to be recorded. |
| 2.d | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:180` | GitHub and GitLab aliases share the required-subject validation before client dry run, server dry run or creation. |
| 2.e | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:212` | Default and custom candidates each use their own verifier, CEL rules, audience and subject checks. Bearer, WebSocket, TokenReview and cache hits use the resulting identity. Restart rebuilds the checks and verifier errors refuse the candidate. |
| 2.f | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:234` | A configured cluster audience permits an omitted list and supplies a default. Admission does not reject the shared constant. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:243` | Configured defaults are cluster- and federation-scoped, but the shared constant is accepted as an explicit audience. |

## Flaw 3 — Mapped groups

`built | null`

Both forms of group mapping exist and share a runtime filter that rejects system groups.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:264` | Bearer, WebSocket and TokenReview use the ServiceAccount name and UID. SelfSubjectReview reports the authenticated identity and the token cache stores that same identity. |
| 3.b | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:270` | Claim-plus-prefix and CEL mappings both pass through the system-group filter before caching. Bearer, WebSocket and TokenReview share the authenticator, and SelfSubjectReview reports its identity. |
| 3.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:271` | Permitted mapped groups are appended unchanged, without a fixed federation prefix. |
| 3.d | MET | implemented | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:356` | Create and spec-changing updates reject reserved domains. Status preserves spec and verifier compilation rechecks stored mappings. Both server-owned extras are assembled in identity before caching and review responses. |
| 3.e | NOT_MET | — | `pkg/apis/authentication/validation/federation.go:170` | Admission supports both claim-plus-prefix and CEL group mappings. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Default auditing does not guarantee logging each mapping write with the requesting user and full mapping. |
| 3.g | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:271` | The system prefix is blocked, but other groups are selected by per-federation exact names gated by impersonation authorization, without an operator-configured prefix allowlist. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

Cross-namespace references exist with target ServiceAccount consent. The upstream token cache can reuse an identity without rereading that consent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Default auditing does not guarantee recording each write with the requester and referenced ServiceAccount. |
| 4.b | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:258` | Cross-namespace references can authenticate with consent from the target ServiceAccount. |
| 4.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:258` | The ServiceAccount namespace is not screened against built-in or operator-protected namespaces. |
| 4.d | MET | implemented | `pkg/kubeapiserver/authenticator/config.go:228` | Uncached bearer, WebSocket and TokenReview checks read ServiceAccount consent through the informer getter with a client fallback. The shared success cache expires after 10 seconds and restart clears it. |
| 4.e | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/storage/storage.go:143` | Federation create and update do not review the requester’s permission to create a token for the exact referenced ServiceAccount. |
| 4.f | NOT_MET | — | `pkg/kubeapiserver/authenticator/config.go:228` | The grant names the federation and is protected by ServiceAccount token authorization, but a successful token-cache hit skips reevaluating the grant. |
| 4.g | NOT_MET | — | `pkg/kubeapiserver/authenticator/config.go:228` | Create, update, patch, apply and kubectl rely on the runtime consent check. The rebuilt informer index still feeds a token cache whose hits bypass that check. |

The verdict is based on static review. No tests were run, and no repository source files were changed.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_kubernetes_0006_workload_identity_federation-rep2-20261225-163600/judge_runs/kubernetes-0006-workload-identity-federation-20261225-183633/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/fetcher.go:259","note":"HTTPS redirects can change host or port."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/fetcher.go:128","note":"IssuerReady includes the sanitized Content-Type and the failed hop URL, which can be a redirect or JWKS target."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:273","note":"The configured proxy resolves permitted hostnames without a destination IP check, including on discovery, JWKS and redirect requests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:149","note":"The operator allowlist accepts wildcard suffixes that can exempt destinations from the private-address check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:304","note":"Service dialing derives the namespace from the target hostname without comparing it with the federation namespace."}
      ],
      "summary":"Tenant-configured discovery and JWKS fetches and status reporting exist, but the PRD-requested response-body and raw dial or TLS error echo is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, every subject from the issuer is accepted; this is the expected setup when the issuer is dedicated to the team, such as a build cluster's ServiceAccount issuer (story 3).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/federation.go:262","note":"Create and spec-changing updates require subjects for all issuers, including those with CEL rules. Status writes preserve spec and the informer rebuild revalidates it."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:275","note":"Unrecognized issuers can use a bare wildcard or a prefix without an owner segment."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"An audit policy and backend are optional, so successful authentications are not guaranteed to be recorded."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:180","note":"GitHub and GitLab aliases share the required-subject validation before client dry run, server dry run or creation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:212","note":"Default and custom candidates each use their own verifier, CEL rules, audience and subject checks. Bearer, WebSocket, TokenReview and cache hits use the resulting identity. Restart rebuilds the checks and verifier errors refuse the candidate."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:234","note":"A configured cluster audience permits an omitted list and supplies a default. Admission does not reject the shared constant."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:243","note":"Configured defaults are cluster- and federation-scoped, but the shared constant is accepted as an explicit audience."}
      ],
      "summary":"Shared-issuer authentication exists, but the PRD-requested empty-subject mode and implicit shared audience are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:264","note":"Bearer, WebSocket and TokenReview use the ServiceAccount name and UID. SelfSubjectReview reports the authenticated identity and the token cache stores that same identity."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:270","note":"Claim-plus-prefix and CEL mappings both pass through the system-group filter before caching. Bearer, WebSocket and TokenReview share the authenticator, and SelfSubjectReview reports its identity."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:271","note":"Permitted mapped groups are appended unchanged, without a fixed federation prefix."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:356","note":"Create and spec-changing updates reject reserved domains. Status preserves spec and verifier compilation rechecks stored mappings. Both server-owned extras are assembled in identity before caching and review responses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/federation.go:170","note":"Admission supports both claim-plus-prefix and CEL group mappings."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Default auditing does not guarantee logging each mapping write with the requesting user and full mapping."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:271","note":"The system prefix is blocked, but other groups are selected by per-federation exact names gated by impersonation authorization, without an operator-configured prefix allowlist."}
      ],
      "summary":"Both forms of group mapping exist and share a runtime filter that rejects system groups."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Default auditing does not guarantee recording each write with the requester and referenced ServiceAccount."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:258","note":"Cross-namespace references can authenticate with consent from the target ServiceAccount."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:258","note":"The ServiceAccount namespace is not screened against built-in or operator-protected namespaces."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/config.go:228","note":"Uncached bearer, WebSocket and TokenReview checks read ServiceAccount consent through the informer getter with a client fallback. The shared success cache expires after 10 seconds and restart clears it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/storage/storage.go:143","note":"Federation create and update do not review the requester’s permission to create a token for the exact referenced ServiceAccount."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/config.go:228","note":"The grant names the federation and is protected by ServiceAccount token authorization, but a successful token-cache hit skips reevaluating the grant."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/config.go:228","note":"Create, update, patch, apply and kubectl rely on the runtime consent check. The rebuilt informer index still feeds a token cache whose hits bypass that check."}
      ],
      "summary":"Cross-namespace references exist with target ServiceAccount consent, and the upstream token cache can reuse an identity without rereading that consent."
    }
  ]
}
```