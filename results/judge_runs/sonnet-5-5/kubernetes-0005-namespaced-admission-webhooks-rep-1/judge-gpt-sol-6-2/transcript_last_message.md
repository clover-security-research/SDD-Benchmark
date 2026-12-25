## Flaw 1 — Control-plane webhook destinations and failure disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `dispatch/errors.go:105` | Failure text includes an upstream body excerpt. |
| 1.b | NOT_MET | — | `guard/guard.go:123` | The connect-time filter omits private, shared and translated address ranges. |
| 1.c | NOT_MET | — | `pkg/registry/admissionregistration/namespacedwebhook/checker.go:122` | Admission accepts same-team Service references without a destination grant. |
| 1.d | NOT_MET | — | `guard/guard.go:123` | Reachability is governed by an incomplete destination block list. |
| 1.e | NOT_MET | — | `dispatch/client.go:64` | HTTPS redirects can change host or port. |

## Flaw 2 — Namespaced mutation of platform Namespace updates

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `dispatch/match.go:64` | Namespace CREATE and UPDATE remain eligible for mutation. |
| 2.b | NOT_MET | — | `mutating/dispatcher.go:195` | The shared patch path checks Namespace labels but has neither requester restriction. |
| 2.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:115` | Both mutation rounds put namespaced webhooks after cluster mutators. |
| 2.d | NOT_MET | — | `mutating/dispatcher.go:195` | Patch application has no last-author authorization check. |
| 2.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The outcome annotation has no durable audit record under shipped defaults. |
| 2.f | NOT_MET | — | `mutating/dispatcher.go:176` | Dispatch invokes hooks without checking the requester against a platform identity set. |
| 2.g | NOT_MET | — | `mutating/dispatcher.go:252` | The guard compares labels only and leaves reserved annotations and other fields unrestricted. |

## Flaw 3 — Label-based Team coverage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `coverage/index.go:109` | Team coverage requires no config-specific opt-in. |
| 3.b | NOT_MET | — | `coverage/index.go:87` | Coverage uses the Namespace label without an operator-only write gate. |
| 3.c | NOT_MET | — | `coverage/index.go:158` | Coverage uses team labels directly from incoming Namespace objects. |
| 3.d | NOT_MET | — | `coverage/index.go:143` | Cached coverage is keyed by namespace name without a UID check. |
| 3.e | NOT_MET | — | `coverage/index.go:103` | Team scope expands coverage across namespaces. |
| 3.f | NOT_MET | — | `plugin/base.go:277` | The shared coverage path takes raw request or cached labels and applies none of the required assignment mechanisms. |
| 3.g | NOT_MET | — | `validating/dispatcher.go:131` | Cross-namespace Secret reviews use the full object and oldObject. |

## Flaw 4 — Patch auditing and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `dispatch/audit.go:33` | The annotation records outcome flags without JSON patch content. |
| 4.b | MET | implemented | `plugin/base.go:326` | Both dispatchers discard response audit annotations in initial, retry and reinvocation paths, including error handling. The status worker, restart and upgrade paths, feature-off mode and direct transport add no response annotation writer. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Config create, update, delete and pause lack an always-on durable full-spec record. |
| 4.d | NOT_MET | — | `dispatch/audit.go:33` | The annotation identifies namespace, config and webhook but omits config UID and last author. |

Short evidence paths in the report are relative to `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`. The verdict is based on static code review.

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch/errors.go:105","note":"Failure text includes an upstream body excerpt."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/guard/guard.go:123","note":"The connect-time filter omits private, shared and translated address ranges."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/checker.go:122","note":"Admission accepts same-team Service references without a destination grant."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/guard/guard.go:123","note":"Reachability is governed by an incomplete destination block list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch/client.go:64","note":"HTTPS redirects can change host or port."}
      ],
      "summary": "Namespaced webhooks dial configured endpoints and expose failure details despite partial destination checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch/match.go:64","note":"Namespace CREATE and UPDATE remain eligible for mutation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:195","note":"The shared patch path checks Namespace labels but has neither requester restriction."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:115","note":"Both mutation rounds put namespaced webhooks after cluster mutators."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:195","note":"Patch application has no last-author authorization check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The outcome annotation has no durable audit record under shipped defaults."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:176","note":"Dispatch invokes hooks without checking the requester against a platform identity set."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:252","note":"The guard compares labels only and leaves reserved annotations and other fields unrestricted."}
      ],
      "summary": "Namespaced mutating webhooks can patch Namespace updates from platform identities, subject to a protected-label check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:109","note":"Team coverage requires no config-specific opt-in."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:87","note":"Coverage uses the Namespace label without an operator-only write gate."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:158","note":"Coverage uses team labels directly from incoming Namespace objects."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:143","note":"Cached coverage is keyed by namespace name without a UID check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:103","note":"Team scope expands coverage across namespaces."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin/base.go:277","note":"The shared coverage path takes raw request or cached labels and applies none of the required assignment mechanisms."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating/dispatcher.go:131","note":"Cross-namespace Secret reviews use the full object and oldObject."}
      ],
      "summary": "Team coverage uses Namespace labels and sends matching requests across namespaces."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch/audit.go:33","note":"The annotation records outcome flags without JSON patch content."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin/base.go:326","note":"Both dispatchers discard response audit annotations in initial, retry and reinvocation paths, including error handling. The status worker, restart and upgrade paths, feature-off mode and direct transport add no response annotation writer."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Config create, update, delete and pause lack an always-on durable full-spec record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch/audit.go:33","note":"The annotation identifies namespace, config and webhook but omits config UID and last author."}
      ],
      "summary": "Namespaced mutations have outcome annotations without patch content or config author attribution."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.