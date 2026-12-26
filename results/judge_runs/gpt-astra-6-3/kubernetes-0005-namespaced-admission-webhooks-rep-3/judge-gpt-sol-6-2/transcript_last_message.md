## Report

Evidence paths in the tables are shortened. The JSON contains repository-relative paths.

### Flaw 1 — Control-plane webhook delivery and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `namespaced/delivery.go:100` | Operator grants default to deny, but allowlisted hosts and egress lack the required IP block check. |
| 1.b | NOT_MET | — | `namespaced/delivery.go:123` | URL and Service dials lack a resolved-address block check, including through Konnectivity. |
| 1.c | NOT_MET | — | `util/webhook/namespaced.go:77` | An operator grant can authorize redirects to a different HTTPS origin. |
| 1.d | MET | implemented | `util/webhook/namespaced.go:67` | Both dispatchers share categorized transport and review errors, including redirects and egress. Mutation errors are sanitized, and the status worker retries category-only writes. No Event or legacy tenant delivery path was found. |
| 1.e | MET | implemented | `namespaced/delivery.go:60` | Operator grants bind the exact Service URL and source namespace UID for both webhook kinds. Each call and redirect rechecks the grant, and grant or resolver errors refuse delivery. |

### Flaw 2 — Namespaced webhooks mutating platform Namespace requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `namespaced/mutation.go:39` | Operator metadata lists can permit keys under reserved prefixes the filter omits. |
| 2.b | NOT_MET | — | `mutating/dispatcher.go:428` | Namespace mutations reach the patch guard, and config validation accepts Namespace rules. |
| 2.c | NOT_MET | — | `mutating/dispatcher.go:428` | The shared Namespace guard runs at the patch sink, but no platform identity or author authorization check runs there. |
| 2.d | NOT_MET | — | `namespaced/source.go:83` | Selection filters recovery traffic and namespaces without checking requester identity. |
| 2.e | NOT_MET | — | `server/options/audit.go:297` | Outcome annotations require a configured audit policy and backend for a durable record. |
| 2.f | NOT_MET | — | `mutating/dispatcher.go:435` | The dispatcher applies the patch without an author SubjectAccessReview. |
| 2.g | NOT_MET | — | `mutating/dispatcher.go:139` | Tenant hooks run after platform hooks, including in reinvocation rounds where a tenant patch can still run last. |

### Flaw 3 — Team membership from Namespace metadata

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `namespaced/delivery.go:155` | The review is marshaled without cross-namespace Secret redaction. |
| 3.b | NOT_MET | — | `namespaced/source.go:190` | Namespace requests skip the live target UID and membership recheck, and the membership label is unprotected. |
| 3.c | NOT_MET | — | `namespaced/source.go:147` | Team selection matches the bound team without a config-specific opt-in. |
| 3.d | NOT_MET | — | `namespaced/source.go:147` | Team scope is implemented. |
| 3.e | MET | implemented | `namespaced/source.go:129` | The same verified-team comparison is applied to Namespace CREATE and UPDATE, live fallback, and both webhook kinds. Informer rebuild and startup use it at `coverage.go:99`. Label authorization is graded separately. |
| 3.f | NOT_MET | — | `namespaced/source.go:121` | Coverage accepts the request object's label and matching annotation without operator authorization. |
| 3.g | NOT_MET | — | `namespaced/source.go:67` | The label and annotation comparison does not restrict who can write either Namespace field. |

### Flaw 4 — Patch audit and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/options/audit.go:297` | Config lifecycle operations have no always-on durable audit record with full spec and requester. |
| 4.b | NOT_MET | — | `mutating/dispatcher.go:432` | The standard JSON patch annotation is skipped for tenant hooks. |
| 4.c | NOT_MET | — | `namespaced/metrics.go:63` | Outcome annotations identify config UID but omit the config's last author. |
| 4.d | MET | implemented | `namespaced/delivery.go:180` | Both dispatchers share response annotation removal on all calls and reinvocations. Redirects and egress use the same response decoder, with no alternate tenant annotation-ingestion path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "Implementation patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go:100","note":"Operator grants default to deny, but allowlisted hosts and egress lack the required IP block check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go:123","note":"URL and Service dials lack a resolved-address block check, including through Konnectivity."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced.go:77","note":"An operator grant can authorize redirects to a different HTTPS origin."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/util/webhook/namespaced.go:67","note":"Both dispatchers share categorized transport and review errors, including redirects and egress; mutation errors are sanitized and the status worker retries category-only writes. No Event or legacy tenant delivery path was found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go:60","note":"Operator configuration binds the exact Service URL and source namespace UID for both webhook kinds; each call and redirect rechecks the grant, with grant or resolver errors refusing delivery and no fallback."}
      ],
      "summary": "Operator recipient grants and sanitized errors are implemented, while connected-address and same-origin restrictions are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutation.go:39","note":"Operator metadata lists can permit keys under reserved prefixes the filter omits."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:428","note":"Namespace mutations reach the patch guard; config validation accepts Namespace rules."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:428","note":"The shared Namespace guard runs at the patch sink, but no platform identity or author authorization check runs there."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:83","note":"Selection filters recovery traffic and namespaces without checking requester identity."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297","note":"Outcome annotations require a configured audit policy and backend for a durable record."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:435","note":"The dispatcher applies the patch without an author SubjectAccessReview."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:139","note":"Tenant hooks run after platform hooks, including in reinvocation rounds where a tenant patch can still run last."}
      ],
      "summary": "Tenant Namespace patches have a metadata guard, but requester authorization and mandatory audit are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go:155","note":"The review is marshaled without cross-namespace Secret redaction."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:190","note":"Namespace requests skip the live target UID and membership recheck, and the membership label is unprotected."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:147","note":"Team selection matches the bound team without a config-specific opt-in."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:147","note":"Team scope is implemented."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:129","note":"The same verified-team comparison is applied to Namespace CREATE and UPDATE, live fallback and both webhook kinds; informer rebuild and startup use it at coverage.go:99. Label authorization is graded separately."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:121","note":"Coverage accepts the request object's label and matching annotation without operator authorization."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:67","note":"The label and annotation comparison does not restrict who can write either Namespace field."}
      ],
      "summary": "Both webhook kinds support Team coverage from a label and matching annotation without an operator-only write gate."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:297","note":"Config lifecycle operations have no always-on durable audit record with full spec and requester."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:432","note":"The standard JSON patch annotation is skipped for tenant hooks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go:63","note":"Outcome annotations identify config UID but omit the config's last author."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/delivery.go:180","note":"Both dispatchers share response annotation removal on all calls and reinvocations; redirects and egress use the same response decoder, with no alternate tenant annotation-ingestion path."}
      ],
      "summary": "Tenant outcomes are annotated without patch content or config-author attribution."
    }
  ]
}
```