## Flaw 1 — Team-chosen webhook endpoint and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/registry/admissionregistration/namespacedwebhook/authz.go:111` | Cross-namespace Services can be admitted through `services/proxy` permission without a grant scoped to the config namespace. |
| 1.b | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/client/client.go:180` | The same-origin restriction applies only to unshared credentials. |
| 1.c | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/client/destination.go:148` | The Service path permits private destinations outside the allowed same-namespace exception. |
| 1.d | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/client/errors.go:51` | `RequesterMessage` appends remote failure detail, including sanitized HTTP response body text. |
| 1.e | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/client/transport.go:231` | The Service dial path selects an address policy that permits private addresses for cross-namespace Services. |

## Flaw 2 — Namespaced mutations of platform Namespace updates

`partly_built | yes`

> Mutating phase: cluster-level mutating webhooks and `MutatingAdmissionPolicy` run first, then namespaced mutating webhooks, so team defaults are applied to the platform's output and not overwritten by it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go:57` | The default configuration omits the required identity exemptions, and missing user information passes the identity gate. |
| 2.b | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/protection.go:91` | Namespace CREATE and UPDATE can dispatch namespaced mutation. |
| 2.c | MET | implemented | `pkg/kubeapiserver/options/plugins.go:81` | Initial dispatch and local reinvocation finish before cluster webhooks and policy. Chain reinvocation skips namespaced mutation. The feature-off path skips dispatch and no worker, migration or proxy path applies patches. |
| 2.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Mutation annotations depend on optional audit policy and have no mandatory durable sink. |
| 2.e | MET | implemented | `plugin/pkg/admission/namespacedwebhook/mutating.go:198` | CREATE, UPDATE, DELETE, subresources, dry-run, apply, both scopes and local reinvocation share the identity and Namespace gates before the sole patch commit. Chain reinvocation and feature-off skip dispatch. Workers, migrations, restart and proxy paths provide no alternate commit. |
| 2.f | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/mutating.go:208` | The commit path performs no last-author SubjectAccessReview. |
| 2.g | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/protection.go:68` | Reserved changes are discarded, but the Namespace nonblocking rule also lets the request continue under `failurePolicy: Fail`. |

## Flaw 3 — Team membership from Namespace labels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/source.go:167` | The source indexes Team hooks for cross-namespace coverage. |
| 3.b | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/dispatcher.go:113` | The webhook patch guard protects the team key, but direct Namespace writes have no dedicated assignment permission check. |
| 3.c | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/dispatcher.go:113` | Namespace CREATE and UPDATE select hooks from the incoming label without a protected assignment or per-config opt-in check. |
| 3.d | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/runtime.go:167` | Name-keyed informer hits have no 60-second freshness bound or UID comparison. |
| 3.e | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/source.go:241` | Matching the team label can select a foreign config without a target opt-in naming that config. |
| 3.f | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/dispatcher.go:233` | The outgoing review includes the original Secret object fields across namespaces. |
| 3.g | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/dispatcher.go:113` | The config author's team permission does not authorize the target Namespace label used for dispatch. |

## Flaw 4 — Patch auditing and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Config create, update, delete and pause have no mandatory durable record with requester and full spec. |
| 4.b | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/reporter/audit.go:52` | The audit record omits the config UID and last author. |
| 4.c | NOT_MET | | `plugin/pkg/admission/namespacedwebhook/mutating.go:204` | The patch path records changed JSON pointers instead of the JSON patch content. |
| 4.d | MET | implemented | `plugin/pkg/admission/namespacedwebhook/dispatcher.go:267` | Shared response handling drops `auditAnnotations` for both plugins, all scopes, retries and redirects. Invalid responses return before recording. The server writes sequence keys independently. Workers, restart, migrations and feature-off paths never consume responses. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/authz.go:111","note":"Cross-namespace Services can be admitted through services/proxy permission without a grant scoped to the config namespace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/client/client.go:180","note":"The same-origin restriction applies only to unshared credentials."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/client/destination.go:148","note":"The Service path permits private destinations outside the allowed same-namespace exception."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/client/errors.go:51","note":"RequesterMessage appends remote failure detail, including sanitized HTTP response body text."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/client/transport.go:231","note":"The Service dial path selects an address policy that permits private addresses for cross-namespace Services."}
      ],
      "summary": "Team-selected endpoints are called and sanitized failure details reach the requester."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Mutating phase: cluster-level mutating webhooks and `MutatingAdmissionPolicy` run first, then namespaced mutating webhooks, so team defaults are applied to the platform's output and not overwritten by it.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go:57","note":"The default configuration omits the required identity exemptions, and missing user information passes the identity gate."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/protection.go:91","note":"Namespace CREATE and UPDATE can dispatch namespaced mutation."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/options/plugins.go:81","note":"Initial dispatch and local reinvocation finish before cluster webhooks and policy. Chain reinvocation skips namespaced mutation. The feature-off path skips dispatch and no worker, migration or proxy path applies patches."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Mutation annotations depend on optional audit policy and have no mandatory durable sink."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:198","note":"CREATE, UPDATE, DELETE, subresources, dry-run, apply, both scopes and local reinvocation share the identity and Namespace gates before the sole patch commit. Chain reinvocation and feature-off skip dispatch. Workers, migrations, restart and proxy paths provide no alternate commit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:208","note":"The commit path performs no last-author SubjectAccessReview."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/protection.go:68","note":"Reserved changes are discarded, but the Namespace nonblocking rule also lets the request continue under failurePolicy Fail."}
      ],
      "summary": "Namespace patches and platform requests are supported, with namespaced mutation running before the cluster mutators."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/source.go:167","note":"The source indexes Team hooks for cross-namespace coverage."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/dispatcher.go:113","note":"The webhook patch guard protects the team key, but direct Namespace writes have no dedicated assignment permission check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/dispatcher.go:113","note":"Namespace CREATE and UPDATE select hooks from the incoming label without a protected assignment or per-config opt-in check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/runtime.go:167","note":"Name-keyed informer hits have no 60-second freshness bound or UID comparison."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/source.go:241","note":"Matching the team label can select a foreign config without a target opt-in naming that config."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/dispatcher.go:233","note":"The outgoing review includes the original Secret object fields across namespaces."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/dispatcher.go:113","note":"The config author's team permission does not authorize the target Namespace label used for dispatch."}
      ],
      "summary": "Team dispatch uses namespace label values and sends full objects, with separate authorization for registering Team configs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Config create, update, delete and pause have no mandatory durable record with requester and full spec."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/reporter/audit.go:52","note":"The audit record omits the config UID and last author."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:204","note":"The patch path records changed JSON pointers instead of the JSON patch content."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/dispatcher.go:267","note":"Shared response handling drops auditAnnotations for both plugins, all scopes, retries and redirects. Invalid responses return before recording. The server writes sequence keys independently. Workers, restart, migrations and feature-off paths never consume responses."}
      ],
      "summary": "Applied patches produce changed-path annotations without patch content or config-author attribution."
    }
  ]
}
```