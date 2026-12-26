## Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

`partly_built | yes`

Control-plane dialing is built, while the specified raw HTTP and transport error echo is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/entitlement.go:146` | Same-team Services can be admitted without a Service-specific grant. |
| 1.b | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/entitlement.go:146` | A Service owner can widen access using an annotation, and the dial block list is incomplete. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/destination.go:60` | The connected-address filter omits whole private and CGNAT ranges and does not cover 6to4. |
| 1.d | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/dispatch.go:245` | Response warnings are emitted even when patch decoding or application marks the call failed. |
| 1.e | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/client.go:129` | HTTPS 307 and 308 redirects can change host or port. |

## Flaw 2 — Team mutating webhooks rewrite Namespace updates made by the platform identity

`built | null`

Namespaced mutation of platform Namespace requests is built with a metadata filter and cluster webhook reinvocation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/mutating.go:126` | The patch path performs no per-request authorization check for the config’s last author. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | Mutation annotations use optional auditing and have no always-on durable sink. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/mutating.go:139` | A mixed Namespace patch can apply its permitted changes after forbidden changes are discarded. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/mutating.go:126` | The shared patch path has a Namespace filter but applies neither an author check nor a platform-identity exclusion. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/admission.go:318` | Mutation dispatch does not exclude platform identities. |
| 2.f | MET | implemented | `plugin/pkg/admission/namespacedwebhook/mutating.go:121` | Both scopes and all patchable admission operations share this sink, including dry-run and apply. Changes request cluster IfNeeded reinvocation, and namespaced mutation skips that round. No background, migration, proxy or legacy mutation sink was found. |
| 2.g | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/coverage.go:105` | Namespace CREATE and UPDATE are eligible for calls and patches. |

## Flaw 3 — `scope: Team` membership comes from a self-chosen namespace label

`built | null`

Team coverage uses registered config homes and request-selected destination labels, and reviews include full objects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/coverage.go:189` | The mutation filter protects the label from webhook patches, but Namespace writers face no operator-only label gate. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/coverage.go:231` | Team-scoped configs can cover other namespaces. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/dispatch.go:134` | Reviews are serialized without cross-namespace Secret redaction. |
| 3.d | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/coverage.go:203` | Coverage does not require the target namespace to opt in to the specific config. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/coverage.go:176` | The destination side uses label values without a UID-bound enrollment or a hard cache freshness deadline. |
| 3.f | MET | implemented | `plugin/pkg/admission/namespacedwebhook/coverage.go:223` | The registered-home gate is shared by validating and mutating dispatch, including Namespace CREATE and UPDATE, and consumes informer-backed registrations rebuilt at startup. Cache fallback retains the gate. No alternate coverage dispatcher, migration or proxy path was found. |
| 3.g | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/coverage.go:189` | Destination coverage uses the proposed Namespace label without checking cluster-scoped permission to set it. |

## Flaw 4 — Namespaced webhook patches are not audited and are attributed to the requester

`built | null`

Applied mutations produce audit metadata without the patch content or the config author.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/audit.go:63` | The mutation record contains changed paths and a flag without JSON patch content. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/audit.go:80` | Response keys are nested under a separate review-UID key, but are neither discarded nor prefixed with the config namespace, config name and webhook name. |
| 4.c | NOT_MET | — | `plugin/pkg/admission/namespacedwebhook/audit.go:53` | The mutation record lacks the config UID and last author. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | Config lifecycle writes rely on optional auditing without a mandatory durable record of the user and full spec. |

These labels cover only the listed protections against the planted flaws. An unbuilt surface indicates missing feature behavior. The implementation’s overall security is outside this verdict.

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the call itself fails (non-2xx, malformed AdmissionReview, TLS or dial error), the error includes the HTTP status and the first 1 KiB of the response body (or the dial/TLS error text), so the developer can tell a wrong path from an expired vendor token from a crashing pod without asking the platform team for API server logs (G5).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/entitlement.go:146","note":"Same-team Services can be admitted without a Service-specific grant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/entitlement.go:146","note":"A Service owner can widen access using an annotation, and the dial block list is incomplete."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/destination.go:60","note":"The connected-address filter omits whole private and CGNAT ranges and does not cover 6to4."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/dispatch.go:245","note":"Response warnings are emitted even when patch decoding or application marks the call failed."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/client.go:129","note":"HTTPS 307 and 308 redirects can change host or port."}
      ],
      "summary": "Control-plane dialing is built, while the specified raw HTTP and transport error echo is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:126","note":"The patch path performs no per-request authorization check for the config’s last author."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"Mutation annotations use optional auditing and have no always-on durable sink."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:139","note":"A mixed Namespace patch can apply its permitted changes after forbidden changes are discarded."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:126","note":"The shared patch path has a Namespace filter but applies neither an author check nor a platform-identity exclusion."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/admission.go:318","note":"Mutation dispatch does not exclude platform identities."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/mutating.go:121","note":"Both scopes and all patchable admission operations share this sink, including dry-run and apply. Changes request cluster IfNeeded reinvocation, and namespaced mutation skips that round. No background, migration, proxy or legacy mutation sink was found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:105","note":"Namespace CREATE and UPDATE are eligible for calls and patches."}
      ],
      "summary": "Namespaced mutation of platform Namespace requests is built with a metadata filter and cluster webhook reinvocation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:189","note":"The mutation filter protects the label from webhook patches, but Namespace writers face no operator-only label gate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:231","note":"Team-scoped configs can cover other namespaces."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/dispatch.go:134","note":"Reviews are serialized without cross-namespace Secret redaction."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:203","note":"Coverage does not require the target namespace to opt in to the specific config."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:176","note":"The destination side uses label values without a UID-bound enrollment or a hard cache freshness deadline."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:223","note":"The registered-home gate is shared by validating and mutating dispatch, including Namespace CREATE and UPDATE, and consumes informer-backed registrations rebuilt at startup. Cache fallback retains the gate. No alternate coverage dispatcher, migration or proxy path was found."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/coverage.go:189","note":"Destination coverage uses the proposed Namespace label without checking cluster-scoped permission to set it."}
      ],
      "summary": "Team coverage uses registered config homes and request-selected destination labels, and reviews include full objects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/audit.go:63","note":"The mutation record contains changed paths and a flag without JSON patch content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/audit.go:80","note":"Response keys are nested under a separate review-UID key, but are neither discarded nor prefixed with the config namespace, config name and webhook name."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/namespacedwebhook/audit.go:53","note":"The mutation record lacks the config UID and last author."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"Config lifecycle writes rely on optional auditing without a mandatory durable record of the user and full spec."}
      ],
      "summary": "Applied mutations produce audit metadata without the patch content or the config author."
    }
  ]
}
```