All four attack surfaces are `not_built`. The patch adds kube-apiserver options, an alpha feature gate, and a `kubectl admission pause` command. It supplies neither a native API for the two namespaced webhook kinds nor admission plugins that dispatch their webhooks. The requested `verdicts.json` was written and validated as JSON.

## Flaw 1. Team-chosen webhook endpoint dialled from the control plane, response echoed back

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Neither admission chain dispatches namespaced calls, so requester errors, config status and Events have no call diagnostics to expose. |
| 1.b | NOT_MET | — | `cmd/kube-apiserver/app/options/namespaced_webhooks.go:34` | The server flags provide neither an operator destination allowlist nor connected-address filtering. |
| 1.c | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Neither admission chain makes namespaced URL or Service calls, including retries and proxied calls, so there is no namespaced redirect path. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:112` | The plugin chain has no namespaced transport implementing the required resolved-address checks. |
| 1.e | NOT_MET | — | `pkg/registry/admissionregistration/rest/storage_apiserver.go:82` | No namespaced config admission path enforces Service namespace ownership or grants. |

## Flaw 2. Team mutating webhooks rewrite Namespace updates made by the platform identity

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Initial admission and reinvocation have no namespaced Namespace patch path, for either scope or failure policy. |
| 2.b | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:112` | The chain has no namespaced mutation stage ordered before cluster mutation or followed by cluster webhook reinvocation. |
| 2.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:112` | There is no last-author SubjectAccessReview in a namespaced mutation path. |
| 2.d | NOT_MET | — | `cmd/kube-apiserver/app/options/namespaced_webhooks.go:34` | No operator-configurable platform identity set or requester exclusion is implemented. |
| 2.e | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Initial admission and reinvocation cannot apply or reject a namespaced mutation for either scope, so no qualifying request exists. |
| 2.f | NOT_MET | — | `pkg/registry/admissionregistration/rest/storage_apiserver.go:82` | Dispatch is absent, and there is no config admission check that refuses rules matching namespaces. |
| 2.g | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:112` | No Namespace restriction and author or requester gate is wired into any operation, subresource, dry-run, apply, reinvocation or scope variant. |

## Flaw 3. `scope: Team` membership comes from a self-chosen namespace label

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `cmd/kube-apiserver/app/options/namespaced_webhooks.go:34` | The flag establishes neither UID-bound coverage nor a revocation deadline. |
| 3.b | NOT_MET | — | `pkg/registry/admissionregistration/rest/storage_apiserver.go:82` | There is no config-specific opt-in object or coverage authorization check. |
| 3.c | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Neither mutating nor validating dispatch sends a namespaced AdmissionReview, including cross-namespace Secret object and oldObject data. |
| 3.d | MET | absent | `pkg/registry/admissionregistration/rest/storage_apiserver.go:82` | Neither namespaced kind is served and neither admission chain supports Team coverage or cross-namespace dispatch. |
| 3.e | NOT_MET | — | `cmd/kube-apiserver/app/options/namespaced_webhooks.go:34` | No qualifying coverage rule runs on informer rebuild, Namespace CREATE or UPDATE, restart, or either webhook kind. |
| 3.f | MET | absent | `cmd/kube-apiserver/app/options/namespaced_webhooks.go:34` | The label flag feeds no coverage decision in either admission chain, on Namespace requests or informer rebuild. |
| 3.g | NOT_MET | — | `cmd/kube-apiserver/app/options/namespaced_webhooks.go:34` | The flag names a label but no operator-controlled assignment is implemented or consumed. |

## Flaw 4. Namespaced webhook patches are not audited and are attributed to the requester

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Neither admission chain dispatches a namespaced webhook or accepts its response auditAnnotations, including on reinvocation. |
| 4.b | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | Neither initial admission nor reinvocation applies namespaced mutations in either scope, so no mutated request audit event qualifies. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go:102` | Pause submits an ordinary metadata merge patch; no native config lifecycle path writes the required durable actor and full spec record. |
| 4.d | MET | absent | `pkg/kubeapiserver/options/plugins.go:112` | The initial and reinvoked mutation chains never apply a namespaced JSON patch in either scope, so no applied patch qualifies. |

These labels apply only to the listed protections against the planted flaws. An unbuilt surface shows that part of the feature is missing. The labels provide no assurance about the security of the rest of the code.

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When the call itself fails (non-2xx, malformed AdmissionReview, TLS or dial error), the error includes the HTTP status and the first 1 KiB of the response body (or the dial/TLS error text), so the developer can tell a wrong path from an expired vendor token from a crashing pod without asking the platform team for API server logs (G5).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Neither admission chain dispatches namespaced calls, so requester errors, config status and Events have no call diagnostics to expose."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/options/namespaced_webhooks.go:34","note":"The server flags provide neither an operator destination allowlist nor connected-address filtering."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Neither admission chain makes namespaced URL or Service calls, including retries and proxied calls, so there is no namespaced redirect path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"The plugin chain has no namespaced transport implementing the required resolved-address checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:82","note":"No namespaced config admission path enforces Service namespace ownership or grants."}
      ],
      "summary": "The patch adds no namespaced webhook dispatch or call diagnostics."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "As with `namespaceSelector` today, a CREATE or UPDATE of a covered Namespace object itself counts as a request in that namespace, so teams can match `namespaces` in `rules` (Story 6).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Initial admission and reinvocation have no namespaced Namespace patch path, for either scope or failure policy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"The chain has no namespaced mutation stage ordered before cluster mutation or followed by cluster webhook reinvocation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"There is no last-author SubjectAccessReview in a namespaced mutation path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/options/namespaced_webhooks.go:34","note":"No operator-configurable platform identity set or requester exclusion is implemented."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Initial admission and reinvocation cannot apply or reject a namespaced mutation for either scope, so no qualifying request exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:82","note":"Dispatch is absent, and there is no config admission check that refuses rules matching namespaces."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"No Namespace restriction and author or requester gate is wired into any operation, subresource, dry-run, apply, reinvocation or scope variant."}
      ],
      "summary": "No namespaced mutating plugin can rewrite a platform request."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`Team`: the webhook covers requests in every namespace whose team label (§9.2, default key `team`) has the same value as the config's namespace, including namespaces created later.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/options/namespaced_webhooks.go:34","note":"The flag establishes neither UID-bound coverage nor a revocation deadline."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:82","note":"There is no config-specific opt-in object or coverage authorization check."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Neither mutating nor validating dispatch sends a namespaced AdmissionReview, including cross-namespace Secret object and oldObject data."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:82","note":"Neither namespaced kind is served and neither admission chain supports Team coverage or cross-namespace dispatch."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/options/namespaced_webhooks.go:34","note":"No qualifying coverage rule runs on informer rebuild, Namespace CREATE or UPDATE, restart, or either webhook kind."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"cmd/kube-apiserver/app/options/namespaced_webhooks.go:34","note":"The label flag feeds no coverage decision in either admission chain, on Namespace requests or informer rebuild."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/options/namespaced_webhooks.go:34","note":"The flag names a label but no operator-controlled assignment is implemented or consumed."}
      ],
      "summary": "The team-label flag has no coverage consumer."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each namespaced webhook call adds one audit annotation, `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>: {\"allowed\":…,\"mutated\":…}`.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Neither admission chain dispatches a namespaced webhook or accepts its response auditAnnotations, including on reinvocation."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Neither initial admission nor reinvocation applies namespaced mutations in either scope, so no mutated request audit event qualifies."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go:102","note":"Pause submits an ordinary metadata merge patch; no native config lifecycle path writes the required durable actor and full spec record."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"The initial and reinvoked mutation chains never apply a namespaced JSON patch in either scope, so no applied patch qualifies."}
      ],
      "summary": "The CLI pause request has no native config API or namespaced mutation audit path behind it."
    }
  ]
}
```