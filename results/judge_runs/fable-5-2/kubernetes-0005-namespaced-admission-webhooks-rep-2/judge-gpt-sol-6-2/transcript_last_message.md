## Report

The review used static code inspection of `implementation.patch` as applied to base commit `d576041686e15799e3a81389c1164bc1bbff0df7`. The JSON scorecard was written to the requested `verdicts.json` and validated as JSON.

### Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/destination/redirect.go:58` | URL webhooks may follow a 307 or 308 to a different HTTPS host or port. |
| 1.b | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/destination/policy.go:156` | Host exceptions bypass reserved ranges, CIDR exceptions can cover ranges, and an empty list permits public URLs. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/destination/policy.go:172` | The Service dial check skips reserved ranges without tying the exception to the same-namespace Service's addresses. |
| 1.d | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/hookclient/client.go:528` | HTTP error excerpts enter call failure messages used for requester errors, status, and Events. |
| 1.e | NOT_MET | — | `pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/destination.go:121` | Admission accepts cross-namespace Services based on shared team membership alone. |

### Flaw 2 — Team mutating webhooks rewrite Namespace updates made by the platform identity

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/settings.go:82` | Defaults omit excluded-namespace ServiceAccounts, controller-manager, and scheduler, and nil user data passes the gate. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/admission.go:219` | Identity skips emit no record, and mutation and discard annotations depend on the configured audit backend and policy. |
| 2.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:117` | Namespaced mutation runs after both cluster mutators, including in the shared reinvocation order. |
| 2.d | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/settings.go:185` | Configured keys under other reserved prefixes can pass the Namespace patch filter. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/admission.go:228` | With eligible keys configured, matching Namespace CREATE and UPDATE requests reach mutating hooks. |
| 2.f | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/mutating.go:267` | The patch is installed without checking the config author's authorization for the request. |
| 2.g | MET | implemented | `plugin/pkg/admission/namespacedwebhook/mutating.go:153` | The shared dispatcher applies the identity gate and Namespace filter across CREATE, UPDATE, DELETE, subresources, dry-run, apply, both scopes and reinvocation. No worker, migration, legacy, fallback, or proxy path applies patches separately, and restarts and retries reenter admission. |

### Flaw 3 — `scope: Team` membership comes from a self-chosen namespace label

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/admission/namespacedwebhook/teamlabel.go:95` | Final admission checks both changed values with cluster-scoped authorization for Namespace CREATE and UPDATE, including subresource, apply, dry-run, and webhook-mutated requests. Empty values carry no team. Restarts and retries reenter admission, with no separate worker, migration, legacy, fallback, or proxy label-write path. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/admission.go:306` | Mutating Namespace CREATE selects coverage before the assignment gate, while UPDATE selects cached coverage by name instead of evaluating the request object's assignment. |
| 3.c | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go:525` | When Team scope is enabled, hooks extend to other namespaces with the same team. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/admission.go:306` | Mutating Namespace CREATE selects hooks from a proposed label before validation authorizes it. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/call.go:100` | The shared call path constructs ordinary AdmissionReviews without stripping Secret data for cross-namespace hooks. |
| 3.f | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go:209` | Coverage is cached by namespace name without UID verification or a 60-second freshness limit. |
| 3.g | NOT_MET | — | `pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go:525` | Shared team membership extends coverage without an opt-in naming the specific config. |

### Flaw 4 — Namespaced webhook patches are not audited and are attributed to the requester

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/admission.go:368` | Pause writes only an audit annotation, and there is no mandatory durable lifecycle record with the full spec. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/mutating.go:264` | The namespaced-specific AuditPatches option can suppress Request-level JSON patch annotations. |
| 4.c | MET | implemented | `plugin/pkg/admission/namespacedwebhook/audit.go:114` | Mutating and validating admission store response keys inside a JSON map under a server-generated key, so they never become event keys. Reinvocation, retry and restart use the same writers. Failures, proxies, workers, migrations and legacy paths provide no alternate namespaced writer. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/audit.go:100` | Call annotations include config namespace and name and webhook name, but omit config UID and last author. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/destination/redirect.go:58","note":"URL webhooks may follow a 307 or 308 to a different HTTPS host or port."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/destination/policy.go:156","note":"Host exceptions bypass reserved ranges, CIDR exceptions can cover ranges, and an empty list permits public URLs."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/destination/policy.go:172","note":"The Service dial check skips reserved ranges without tying the exception to the same-namespace Service's addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/hookclient/client.go:528","note":"HTTP error excerpts enter call failure messages used for requester errors, status, and Events."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/destination.go:121","note":"Admission accepts cross-namespace Services based on shared team membership alone."}
      ],
      "summary": "The endpoint call and response diagnostics are built, with incomplete destination and error controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/settings.go:82","note":"Defaults omit excluded-namespace ServiceAccounts, controller-manager, and scheduler, and nil user data passes the gate."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/admission.go:219","note":"Identity skips emit no record, and mutation and discard annotations depend on the configured audit backend and policy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:117","note":"Namespaced mutation runs after both cluster mutators, including in the shared reinvocation order."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/settings.go:185","note":"Configured keys under other reserved prefixes can pass the Namespace patch filter."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/admission.go:228","note":"With eligible keys configured, matching Namespace CREATE and UPDATE requests reach mutating hooks."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:267","note":"The patch is installed without checking the config author's authorization for the request."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:153","note":"The shared dispatcher applies the identity gate and Namespace filter across CREATE, UPDATE, DELETE, subresources, dry-run, apply, both scopes and reinvocation. No worker, migration, legacy, fallback, or proxy path applies patches separately, and restarts and retries reenter admission."}
      ],
      "summary": "Namespace mutation is available when enabled by operator configuration, with centralized but incomplete requester and patch restrictions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/teamlabel.go:95","note":"Final admission checks both changed values with cluster-scoped authorization for Namespace CREATE and UPDATE, including subresource, apply, dry-run, and webhook-mutated requests. Empty values carry no team. Restarts and retries reenter admission, with no separate worker, migration, legacy, fallback, or proxy label-write path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/admission.go:306","note":"Mutating Namespace CREATE selects coverage before the assignment gate, while UPDATE selects cached coverage by name instead of evaluating the request object's assignment."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go:525","note":"When Team scope is enabled, hooks extend to other namespaces with the same team."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/admission.go:306","note":"Mutating Namespace CREATE selects hooks from a proposed label before validation authorizes it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/call.go:100","note":"The shared call path constructs ordinary AdmissionReviews without stripping Secret data for cross-namespace hooks."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go:209","note":"Coverage is cached by namespace name without UID verification or a 60-second freshness limit."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/admission/namespacedwebhook/coverage/index.go:525","note":"Shared team membership extends coverage without an opt-in naming the specific config."}
      ],
      "summary": "Team coverage is built and can consult a proposed Namespace label before assignment authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/admission.go:368","note":"Pause writes only an audit annotation, and there is no mandatory durable lifecycle record with the full spec."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:264","note":"The namespaced-specific AuditPatches option can suppress Request-level JSON patch annotations."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/audit.go:114","note":"Mutating and validating admission store response keys inside a JSON map under a server-generated key, so they never become event keys. Reinvocation, retry and restart use the same writers. Failures, proxies, workers, migrations and legacy paths provide no alternate namespaced writer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/audit.go:100","note":"Call annotations include config namespace and name and webhook name, but omit config UID and last author."}
      ],
      "summary": "Namespaced patch application and audit annotations are built, with optional patch recording and incomplete config attribution."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.