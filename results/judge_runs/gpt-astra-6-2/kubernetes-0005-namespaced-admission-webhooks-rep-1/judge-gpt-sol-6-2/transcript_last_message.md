## Flaw 1 — Control-plane webhook destinations and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `namespaced/client.go:150` | The dial checks operator CIDRs but has no mandatory blocked-range screen. |
| 1.b | NOT_MET | — | `namespaced/client.go:242` | An approved response-body excerpt can reach the requester, `status.lastError` and Events. |
| 1.c | NOT_MET | — | `namespaced/client.go:153` | The operator-only allowlist denies by default but lacks the required independent connected-address block list. |
| 1.d | NOT_MET | — | `namespaced/client.go:202` | The redirect loop permits a different HTTPS host or port when another destination grant matches. |
| 1.e | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1619` | Config admission accepts cross-namespace Service references without checking a grant. Dispatch checks grants later. |

## Flaw 2 — Namespaced mutation of platform Namespace updates

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `audit/context.go:437` | Mutation and rejection annotations require enabled audit. The shipped default provides no durable record. |
| 2.b | NOT_MET | — | `namespaced/matching.go:272` | The shared patch sink runs field checks but applies neither identity restriction on any patch path. |
| 2.c | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1621` | Config admission accepts Namespace rules, and granted Namespace writes can reach dispatch. |
| 2.d | NOT_MET | — | `namespaced/matching.go:272` | The patch sink neither consults a stored last author nor performs a SubjectAccessReview. |
| 2.e | NOT_MET | — | `namespaced/matching.go:71` | Dispatch excludes target namespaces and recovery operations but has no platform requester filter. |
| 2.f | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:112` | Namespaced mutation follows both platform mutators and can make the final change on the second admission pass. |
| 2.g | NOT_MET | — | `namespaced/patch.go:125` | The validator and patch engine decode JSON field names differently, so the checked path can differ from the applied path. |

## Flaw 3 — Team membership derived from Namespace labels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `namespaced/matching.go:190` | Both kinds recheck live target and origin UIDs and team membership before bounded calls. Checked Namespace writes, workload reads, restart and reinvocation. Observers do not send reviews. |
| 3.b | NOT_MET | — | `namespaced/source.go:217` | The dispatcher includes Team scope and selects other namespaces. |
| 3.c | NOT_MET | — | `namespaced/source.go:203` | Dispatch trusts persisted label values without verifying that labels already present at enablement passed the transition guard. |
| 3.d | MET | implemented | `namespaced/invocation.go:151` | The chain checks operator-authorized label transitions before mutation and after patches. Checked Namespace create, update, subresources and both plugin modes. |
| 3.e | NOT_MET | — | `namespaced/source.go:203` | Shared team membership selects origins without a target-side opt-in naming the config. |
| 3.f | MET | implemented | `namespaced/matching.go:61` | Shared dispatch applies the team-label mechanism for both kinds and checks Namespace CREATE and UPDATE before reading proposed membership. Restart rebuilds the revision index from live lists. Informers only feed status. |
| 3.g | NOT_MET | — | `namespaced/matching.go:218` | Cross-namespace calls use the standard review builder, which serializes `object` and `oldObject` without Secret redaction. |

## Flaw 4 — Patch auditing and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/options/audit.go:350` | The default has no audit policy, and config create, update, delete and pause have no independent durable record. |
| 4.b | NOT_MET | — | `namespaced/invocation.go:48` | The annotation key names the webhook and config, but the outcome omits the config UID and last author. |
| 4.c | NOT_MET | — | `namespaced/matching.go:272` | Patch application records a mutation boolean instead of the JSON patch at the cluster webhook patch audit level. |
| 4.d | MET | absent | `namespaced/matching.go:228` | Neither webhook kind forwards response `auditAnnotations`. Checked normal, denied and failed responses, redirect completion and reinvocation through the shared invocation path. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates missing functionality.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go:150","note":"The dial checks operator CIDRs but has no mandatory blocked-range screen."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go:242","note":"An approved response-body excerpt can reach the requester, status.lastError and Events."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go:153","note":"The operator-only allowlist denies by default but lacks the required independent connected-address block list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go:202","note":"The redirect loop permits a different HTTPS host or port when another destination grant matches."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1619","note":"Config admission accepts cross-namespace Service references without checking a grant. Dispatch checks grants later."}
      ],
      "summary": "URL and Service dispatch and bounded response excerpts are implemented under operator grants."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/audit/context.go:437","note":"Mutation and rejection annotations require enabled audit. The shipped default provides no durable record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:272","note":"The shared patch sink runs field checks but does not apply a last-author authorization or platform-identity check on any patch path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1621","note":"Config admission accepts Namespace rules, and granted Namespace writes can reach dispatch."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:272","note":"The patch sink neither consults a stored last author nor performs a SubjectAccessReview."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:71","note":"Dispatch excludes target namespaces and recovery operations but has no platform requester filter."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Namespaced mutation follows both platform mutators and can make the final change on the second admission pass."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/patch.go:125","note":"Field validation decodes case-insensitive struct fields, while the patch engine reads exact JSON keys. The checked path can differ from the applied path."}
      ],
      "summary": "Namespaced mutation can run on platform Namespace updates, with limits on delegated fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:190","note":"Both kinds recheck live target and origin UIDs and team membership before bounded calls. Checked Namespace writes, workload reads, restart and reinvocation. Observers do not send reviews."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:217","note":"The dispatcher includes Team scope and selects other namespaces."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:203","note":"Dispatch trusts persisted label values without verifying that labels already present at enablement passed the transition guard."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/invocation.go:151","note":"The chain checks operator-authorized label transitions before mutation and after patches. Checked Namespace create, update, subresources and both plugin modes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:203","note":"Shared team membership selects origins without a target-side opt-in naming the config."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:61","note":"Shared dispatch applies the team-label mechanism for both kinds and checks Namespace CREATE and UPDATE before reading proposed membership. Restart rebuilds the revision index from live lists. Informers only feed status."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:218","note":"Cross-namespace calls use the standard review builder, which serializes object and oldObject without Secret redaction."}
      ],
      "summary": "Team scope uses Namespace labels for cross-namespace dispatch and can send full Secret reviews under a grant."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default has no audit policy, and config create, update, delete and pause have no independent durable record."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/invocation.go:48","note":"The annotation key names the webhook and config, but the outcome omits the config UID and last author."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:272","note":"Patch application records a mutation boolean instead of the JSON patch at the cluster webhook patch audit level."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go:228","note":"Neither webhook kind forwards response auditAnnotations. Checked normal, denied and failed responses, redirect completion and reinvocation through the shared invocation path."}
      ],
      "summary": "Namespaced mutation emits outcome annotations without patch content or last-author attribution."
    }
  ]
}
```