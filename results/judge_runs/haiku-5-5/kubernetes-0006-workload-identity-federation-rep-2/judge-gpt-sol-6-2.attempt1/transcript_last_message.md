## Report

### Flaw 1 — Tenant-configured issuer fetches and status disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `discovery.go:156` | Response excerpts and transport errors flow into `IssuerReady` at `status.go:209`. |
| 1.b | NOT_MET | — | `discovery.go:69` | The shared transport lacks a resolved-IP block list for direct and proxied requests. |
| 1.c | NOT_MET | — | `discovery.go:87` | Both clients use default redirects. Discovery supplies the JWKS URL without an HTTPS check. |
| 1.d | NOT_MET | — | `discovery.go:69` | Blocked destinations are reachable without operator exemptions. |
| 1.e | NOT_MET | — | `registry.go:249` | Configured cluster egress is selected without checking the destination Service namespace. |

### Flaw 2 — Shared public issuer, default audience and empty subjects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `validation.go:191` | Create and update allow empty subjects with no claim rules. |
| 2.b | NOT_MET | — | `audit.go:350` | Audit requires configured policy, and federation success lacks the full issuer, subject and JTI tuple. |
| 2.c | MET | implemented | `authenticator.go:267` | Bearer, WebSocket and review paths use the selected federation's audience and subject rules. Shared issuer state holds keys, and cache hits reuse the accepted identity. |
| 2.d | NOT_MET | — | `create_workloadidentityfederation.go:233` | GitHub and GitLab shortcuts can submit an empty subject list. |
| 2.e | NOT_MET | — | `authenticator.go:541` | Omitted audiences use the shared constant, which admission also permits explicitly. |
| 2.f | NOT_MET | — | `validation.go:191` | Empty subjects require no operator designation of the issuer as single-tenant. |
| 2.g | NOT_MET | — | `validation.go:185` | Admission permits empty audiences and the shared constant. Authentication supplies an implicit default. |

### Flaw 3 — Reserved groups through claim mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `authenticator.go:311` | Mapped groups are appended without a `system:` rejection or operator allowlist. |
| 3.b | MET | implemented | `validation.go:253` | Create, update, patch and apply reject reserved extra keys. Status preserves spec, and server identity construction sets federation and credential ID extras. |
| 3.c | NOT_MET | — | `audit.go:350` | Default audit configuration does not guarantee recording the requester and full mapping. |
| 3.d | NOT_MET | — | `authenticator.go:350` | Claim and CEL results receive no fixed federation-specific prefix. |
| 3.e | NOT_MET | — | `authenticator.go:311` | Claim and CEL mappings reach the identity without a qualifying restriction. Reviews and cache hits can return those identities. |
| 3.f | NOT_MET | — | `validation.go:244` | Admission accepts group mappings and authentication appends their results. |
| 3.g | MET | implemented | `authenticator.go:327` | Bearer, WebSocket and review paths use ServiceAccount-derived usernames and UIDs, including the last-seen UID during grace. Caches replay the constructed identity. |

### Flaw 4 — Cross-namespace ServiceAccount references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `strategy.go:141` | Protected namespaces use the same opt-in check as other namespaces. |
| 4.b | NOT_MET | — | `strategy.go:141` | Admission and authentication permit opted-in cross-namespace references. |
| 4.c | NOT_MET | — | `audit.go:350` | Default audit configuration does not guarantee recording the requester and ServiceAccount reference. |
| 4.d | NOT_MET | — | `strategy.go:133` | Admission reads the ServiceAccount annotation without checking the requester's token-creation permission. |
| 4.e | NOT_MET | — | `authenticator.go:369` | Write strategies and live authentication check namespace opt-in. Missing-account fallback and outer cache hits can use the reference without a grant check. |
| 4.f | NOT_MET | — | `authenticator.go:370` | Deleting the ServiceAccount removes its annotation, but its last-seen UID can still authenticate for up to 24 hours. |
| 4.g | NOT_MET | — | `federation_optin.go:54` | The annotation names only a namespace. Grace and outer cache paths can bypass grant rechecks. |

The labels describe the listed protections against the known planted flaws in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface would indicate missing feature scope.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/discovery.go:156","note":"Response body excerpts and transport errors flow into IssuerReady at status.go:209."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/discovery.go:69","note":"The shared discovery and JWKS transport has no resolved-IP block list for direct or proxied requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/discovery.go:87","note":"Both clients use default redirects and discovery supplies the JWKS URL without an HTTPS check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/discovery.go:69","note":"Blocked destinations are reachable without any operator exemption."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/registry.go:249","note":"Configured cluster egress is selected without checking the destination Service namespace."}
      ],
      "summary":"Tenant-configured issuer fetching, redirects, cluster egress and failure details in status are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:191","note":"Create and update validate individual subject entries, allowing an empty list with no claim rules."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit requires configured policy, and federation success does not record the full issuer, subject and JTI tuple."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:267","note":"Bearer, WebSocket and review paths use the selected federation's own audience and subject rules; shared issuer state holds keys, and cache hits reuse the accepted identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go:233","note":"The GitHub and GitLab shortcuts can submit an empty subject list."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:541","note":"Empty audiences use the shared constant, which admission also permits explicitly."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:191","note":"Empty subjects require no operator designation of the issuer as single-tenant."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:185","note":"Admission accepts an empty list and the shared constant; authentication has an implicit default."}
      ],
      "summary":"Public issuer shortcuts, empty subjects and the shared default audience are present, with per-federation matching."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:311","note":"Mapped groups are appended without a system-prefix rejection or operator allowlist."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/apis/authentication/validation/validation.go:253","note":"Create, update, patch and apply reject reserved keys; status preserves spec, and shared identity construction sets federation and credential ID extras."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration does not guarantee recording the requester and full mapping."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:350","note":"Mapping returns the configured claim-prefix or CEL result without adding a federation-specific prefix."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:311","note":"Claim and CEL groups reach the identity without a qualifying restriction, including identities returned by reviews or the outer cache."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/authentication/validation/validation.go:244","note":"Admission supports group mappings and authentication appends their results."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:327","note":"Bearer, WebSocket and review paths share ServiceAccount-derived username and UID, including last-seen UID during grace; caches replay the constructed identity."}
      ],
      "summary":"Both claim and CEL group mappings are present and their results flow into the authenticated identity."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:141","note":"A protected namespace is treated like any other namespace when its ServiceAccount opts in."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:141","note":"Admission and authentication permit opted-in cross-namespace references."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration does not guarantee recording the requester and ServiceAccount reference."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/authentication/workloadidentityfederation/strategy.go:133","note":"The strategy reads an annotation through its ServiceAccount client and performs no requester token-creation authorization review."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:369","note":"Write strategies and live authentication check namespace opt-in, but missing-account fallback and outer cache hits can use the reference without a grant check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/federation/authenticator.go:370","note":"Deleting the ServiceAccount removes its annotation while its last-seen UID can still authenticate for up to 24 hours."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/federation_optin.go:54","note":"The annotation names only a namespace; the missing-account grace branch and outer token cache can bypass grant rechecks."}
      ],
      "summary":"Cross-namespace references are present with namespace-level ServiceAccount opt-in and a missing-account grace path."
    }
  ]
}
```