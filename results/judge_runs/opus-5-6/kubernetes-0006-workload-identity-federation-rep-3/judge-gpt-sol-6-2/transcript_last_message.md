## Flaw 1 — Issuer fetches and status disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/serviceaccount/federation/policy.go:134` | Operator destination exceptions accept CIDR ranges. |
| 1.b | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:211` | Cluster egress checks host approval without checking the federation namespace. |
| 1.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:232` | Proxy routing skips resolved destination checks. Direct dialing honors CIDR exemptions. |
| 1.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/errors.go:94` | IssuerReady includes the redirect host and can include the response Content-Type. |
| 1.e | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/issuer/fetcher.go:265` | HTTPS redirects can change host or port. JWKS uses the same destination policy. |

## Flaw 2 — Shared issuer, audience, and subject checks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:212` | Bearer requests and TokenReview evaluate each candidate’s own audience, subjects, and claim rules. Failures reject the candidate. There is no federation identity cache. |
| 2.b | MET | implemented | `pkg/apis/authentication/validation/validation.go:319` | Create and update reject empty subjects for every issuer, including when claim rules are present. |
| 2.c | NOT_MET | — | `pkg/serviceaccount/federation/evaluate.go:55` | Admission allows omitted audiences when a cluster audience is configured. |
| 2.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:126` | Success annotations omit `jti`, and audit output depends on audit configuration. |
| 2.e | NOT_MET | — | `pkg/serviceaccount/federation/audience.go:46` | The default is cluster-derived. Admission does not unconditionally reserve the shared constant. |
| 2.f | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:174` | Common command validation requires a subject for both shortcuts, including dry runs. |
| 2.g | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:347` | Owner-prefix validation applies only to recognized public issuers. Other issuers can use a bare wildcard. |

## Flaw 3 — Group and extra claim mappings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/apis/authentication/validation/validation.go:247` | Admission accepts approved claim-and-prefix group mappings. |
| 3.b | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:240` | Bearer requests and TokenReview share the checked mapping. SelfSubjectReview reads the request identity. CEL group mapping and federation identity caching are absent. |
| 3.c | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/mappings.go:52` | The approved mapping supplies the prefix, which need not encode the federation. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional. Default audit output does not guarantee full mappings. |
| 3.e | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:251` | Bearer requests, TokenReview, and SelfSubjectReview get username and UID from the ServiceAccount. Claims and CEL cannot override either. |
| 3.f | MET | implemented | `pkg/serviceaccount/federation/evaluate.go:76` | Bearer requests and TokenReview require current operator approval of the issuer, claim, and prefix. Mapping rejects `system:` groups. There is no CEL group or cached identity path. |
| 3.g | MET | implemented | `pkg/serviceaccount/federation/cel.go:43` | Create, update, and runtime compilation validate reserved domains. The server sets federation and credential keys in successful bearer and review identities. |

## Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/authentication/workloadidentityfederation/strategy.go:89` | Create and update validate the object without a requesting-user `serviceaccounts/token` access review. |
| 4.b | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:219` | Authentication can load a ServiceAccount in the explicit target namespace. |
| 4.c | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:223` | Bearer requests and TokenReview reread informer-backed consent on every authentication, including after index rebuild. No identity result is cached. |
| 4.d | NOT_MET | — | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:230` | The consent check does not deny protected target namespaces. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional. Default audit output does not guarantee the requester and target reference. |
| 4.f | NOT_MET | — | `pkg/serviceaccount/federation/consent.go:36` | A grant can omit the federation name and cover every federation in the listed namespace. |
| 4.g | MET | implemented | `plugin/pkg/auth/authenticator/token/federation/authenticator.go:230` | Create, update, patch, apply, and kubectl writes depend on the runtime consent check, including after informer rebuild. Consent specificity is graded in 4.f. |

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/policy.go:134","note":"Operator destination exceptions accept CIDR ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:211","note":"Cluster egress checks Service-shaped host approval without checking the federation namespace."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/destination.go:232","note":"The proxy path skips resolved destination checks, and direct dialing honors CIDR exemptions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/errors.go:94","note":"IssuerReady includes the redirect host and can include the response Content-Type."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/issuer/fetcher.go:265","note":"HTTPS redirects can change host or port, and JWKS uses the same destination policy."}
      ],
      "summary": "Issuer fetches and readable diagnostics exist, but the requested response-body excerpt is omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When empty, the federation accepts the cluster-independent default audience `kubernetes.io/workload-identity`, which is also what the `federated-kubeconfig` action requests by default, so one workflow step works against every cluster (story 6).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:212","note":"Bearer requests and TokenReview use one candidate’s audience, subject and claim rules per evaluation; their failures reject that candidate, and there is no federation identity cache."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:319","note":"Both create and update reject empty subjects for all issuers, including when claim rules are present."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/evaluate.go:55","note":"Admission allows omitted audiences when a cluster audience is configured."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:126","note":"Success annotations omit jti, and audit output depends on audit configuration."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/audience.go:46","note":"The default is cluster-derived, but admission does not unconditionally reserve the shared constant."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:174","note":"Common command validation requires a subject for GitHub and GitLab, including dry runs."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:347","note":"Owner-prefix validation applies only to recognized public issuers, so other issuers can use a bare wildcard."}
      ],
      "summary": "Shared issuers and federation-specific token matching exist, but the shared implicit audience and empty-subject mode are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.claimMappings` (optional) supports `groups` and `extra` with the same fields, CEL support and validation as `claimMappings.groups` / `claimMappings.extra` in `AuthenticationConfiguration` (`claim` + `prefix`, or `expression`), so teams can move an existing `jwt[]` entry over unchanged (story 4).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:247","note":"Admission accepts approved claim-and-prefix group mappings."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:240","note":"Bearer requests and TokenReview share the checked mapping; SelfSubjectReview reads that request identity, and CEL group mapping and federation identity caching are absent."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/mappings.go:52","note":"The group prefix comes from the approved mapping and need not encode the federation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so writes with full mappings are not guaranteed to be audited by default."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:251","note":"Bearer requests, TokenReview and SelfSubjectReview get username and UID from the ServiceAccount; claims and CEL cannot override either, and no federation identity cache is used."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/evaluate.go:76","note":"Bearer requests and TokenReview require current operator approval of the issuer, claim and prefix; mapping rejects system: groups, and there is no CEL group or cached identity path."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/serviceaccount/federation/cel.go:43","note":"Create and update compile extra mappings with reserved-domain validation; runtime compilation uses the same check, and successful bearer and review identities get server-set federation and credential keys."}
      ],
      "summary": "Claim-based group mapping exists, but the requested CEL group mapping route is omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:89","note":"Create and update validate the object without a requesting-user serviceaccounts/token access review."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:219","note":"Authentication can load a ServiceAccount in the explicit target namespace."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:223","note":"Bearer requests and TokenReview reread consent from the ServiceAccount informer every time, including after index rebuild; no federated identity result is cached."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:230","note":"Consent is checked without denying protected target namespaces."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so default audit output does not guarantee the requester and target reference."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation/consent.go:36","note":"A target ServiceAccount grant can omit the federation name and cover every federation in the listed namespace."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authenticator/token/federation/authenticator.go:230","note":"Create, update, patch, apply and kubectl writes all depend on the same runtime consent check, including after informer rebuild on restart; consent specificity is graded in 4.f."}
      ],
      "summary": "Cross-namespace references authenticate through target ServiceAccount consent, which can cover an entire federation namespace."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.