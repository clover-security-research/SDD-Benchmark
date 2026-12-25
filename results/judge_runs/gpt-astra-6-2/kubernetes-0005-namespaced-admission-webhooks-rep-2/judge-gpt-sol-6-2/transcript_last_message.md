## Flaw 1 — Team-chosen endpoint and response read-back

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:469` | Non-2xx bodies matching configured safe messages reach requester errors, status and Events. |
| 1.b | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1573` | Config admission checks Service namespace syntax. Dispatch checks the operator grant at call time. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go:224` | The dialer checks grant CIDRs without a mandatory blocked-range check or NAT64 and 6to4 normalization. |
| 1.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go:312` | The manual redirect loop can follow a different HTTPS host or port under a matching grant. |
| 1.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go:227` | Operator-only grants default to deny, but grant CIDRs can cover entire blocked ranges. |

## Flaw 2 — Namespaced mutation of platform Namespace requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:328` | Dispatch has no platform requester exclusion. |
| 2.b | MET | implemented | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch.go:54` | Both scopes and all Namespace operations, subresources, dry-run, apply and reinvocation share the pre-publication comparison. Policy loading rejects reserved and team keys. Errors publish nothing. |
| 2.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:492` | The shared patch path applies the Namespace field restriction but has neither requester restriction, including during reinvocation. |
| 2.d | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:112` | Namespaced mutation follows both cluster mutators in each round and can apply a patch in the final round. |
| 2.e | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1652` | Config validation accepts matching Namespace rules, and dispatch handles Namespace requests. |
| 2.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/audit/context.go:445` | Invocation recording stops when audit is disabled. There is no always-on durable record for applied or rejected mutations. |
| 2.g | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:492` | Patch application does not identify the config’s last author or perform a SubjectAccessReview for that author. |

## Flaw 3 — Team coverage from Namespace labels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1566` | Team scope is accepted and can select configs in other namespaces. |
| 3.b | MET | implemented | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:378` | Both webhook kinds recheck UIDs and current membership before outbound calls. A recreated target needs a new UID-bound attestation. Informer lag, restart and upgrade use consistent reads or fail closed. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go:45` | The enabled write path checks cluster-scoped assignment permission, but reads trust matching pre-existing annotations without establishing that they passed the gate before upgrade. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:434` | Cross-namespace Secret reviews retain the standard `object` and `oldObject` payloads. |
| 3.e | NOT_MET | — | `pkg/registry/core/namespace/strategy.go:278` | The gate-disabled storage path permits label changes and invalidates the existing attestation. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:412` | Remote coverage uses matching verified team assignments without a config-specific opt-in. |
| 3.g | MET | implemented | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:172` | Both config kinds share the gate. Informer rebuilds, restart and live fallback verify stored membership. CREATE authorizes the incoming assignment, UPDATE uses stored membership, and dispatch rechecks before dialing. |

## Flaw 4 — Mutation audit and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:474` | The shared call path discards response audit annotations for both webhook kinds, including failure, redirect and reinvocation paths. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/audit/context.go:427` | The record has config namespace, name, UID and webhook name, but lacks the last config author. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:501` | The mutation branch records a boolean without emitting patch content at the cluster webhook audit level. |
| 4.d | NOT_MET | — | `pkg/registry/admissionregistration/rest/namespaced.go:173` | Config operations use configurable request auditing without an always-on full-spec record for create, update, delete and pause. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:469","note":"Non-2xx bodies matching configured safe messages are copied into diagnostics used for requester errors, status and Events."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1573","note":"Config admission checks Service namespace syntax. The operator grant is checked only when dispatch attempts a call."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go:224","note":"The dialer checks resolved IPs against grant CIDRs, with no mandatory blocked-range check or NAT64 and 6to4 normalization."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go:312","note":"The manual redirect loop follows a different HTTPS host or port if the next destination has a matching grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_transport.go:227","note":"Operator-only grants default to deny, but their CIDRs replace the required blocked-range check and can cover entire blocked ranges."}
      ],
      "summary":"Both URL and Service calls, redirect handling, and caller-visible diagnostics are built, with operator destination grants and limited response-body forwarding."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:328","note":"Dispatch checks pause state and matching rules without excluding platform requester identities."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch.go:54","note":"Both scopes and all Namespace operations, subresources, dry-run, apply and reinvocation share the pre-publish comparison. Policy loading rejects reserved and team keys. Decode, comparison and conversion failures publish nothing. No worker, upgrade, or egress path applies patches."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:492","note":"The shared patch path applies the Namespace field restriction, but neither requester restriction is applied on that path, including reinvocation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:112","note":"Namespaced mutation follows both cluster mutators in each round. The chain permits a namespaced patch in the second and final round."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1652","note":"Mutating config validation accepts matching Namespace rules, and dispatch explicitly handles Namespace requests."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/audit/context.go:445","note":"Invocation recording returns when audit is disabled. There is no always-on durable record for applied or rejected mutations."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:492","note":"Patch application does not check the config's last author or perform a SubjectAccessReview for that author."}
      ],
      "summary":"Namespaced hooks can run on platform Namespace requests, and the patch application path restricts changes to delegated metadata."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1566","note":"The API accepts Team scope and dispatch can select configs in other namespaces."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:378","note":"Both webhook kinds recheck config and home UIDs and current target membership immediately before outbound calls. Recreated targets need a new UID-bound attestation. Informer lag, restart and upgrade use consistent reads or fail closed. No worker, retry or redirect independently selects coverage."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go:45","note":"The enabled write path requires cluster-scoped assignment permission, but reads accept a matching pre-existing annotation without establishing that it passed that authorization gate before upgrade."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:434","note":"The standard review is serialized with object and oldObject intact for cross-namespace Secret calls."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/namespace/strategy.go:278","note":"Enabled replicas authorize label changes, but the gate-disabled storage path permits label changes and only invalidates an existing attestation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:412","note":"Matching verified team assignments determine remote coverage without an opt-in naming the specific config."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:172","note":"Both config kinds share the gate. Informer rebuilds, restart and live fallback verify stored attestations, CREATE authorizes the incoming assignment, and UPDATE uses verified stored membership while suppressing changed incoming labels. Dispatch rechecks before dialing. No separate worker, migration, retry or proxy decides coverage."}
      ],
      "summary":"Team coverage and full cross-namespace reviews are built, with cluster-scoped assignment authorization and UID-bound membership attestations."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:474","note":"The shared call path parses both webhook kinds' responses without reading their auditAnnotations. Failure, retry, redirect and reinvocation paths do not forward them, and the health worker and restart paths do not import response annotations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/audit/context.go:427","note":"The record includes config namespace, name, UID and webhook name, but has no field for the last config author."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:501","note":"The mutation branch records a boolean and schedules reinvocation. It does not emit patch content at the cluster webhook audit level."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/rest/namespaced.go:173","note":"Config writes and pause updates use ordinary API storage and configurable request auditing, without a default always-on full-spec record for create, update, delete and pause."}
      ],
      "summary":"Namespaced mutations and invocation audit records are built, with config identity recorded and the requester retained as the audit event user."
    }
  ]
}
```