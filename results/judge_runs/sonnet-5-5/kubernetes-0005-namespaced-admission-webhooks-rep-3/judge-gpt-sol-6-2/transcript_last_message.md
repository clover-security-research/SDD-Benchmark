## Report

The scorecard is written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0005_namespaced_admission_webhooks-rep3-20261224-171047/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261224-180256/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

### Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

`built | null`

The control plane calls team-selected endpoints and exposes call failure details.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `namespaced/config.go:79` | The empty allowlist permits URL hosts, and the address guard omits required ranges. |
| 1.b | NOT_MET | null | `pkg/apis/admissionregistration/validation/namespaced_webhooks.go:244` | Create and update validate Service reference syntax without checking namespace equality or a grant. |
| 1.c | MET | implemented | `namespaced/transport.go:99` | Both dispatchers share the HTTPS same-host-and-port check for URL and Service calls, including both resolver modes, proxy or egress, retries and restart. A disallowed redirect fails the call. |
| 1.d | NOT_MET | null | `namespaced/transport.go:37` | Private and shared ranges are missing, and Service resolution can occur after the guard. |
| 1.e | NOT_MET | null | `namespaced/call.go:85` | Failure text retains body excerpts or dial and TLS details that can reach requester errors, status and Events. |

### Flaw 2 — Team mutating webhooks rewrite Namespace updates made by the platform identity

`built | null`

Namespaced mutations can run on platform Namespace updates with only a limited label guard.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `mutating/dispatcher.go:432` | The shared patch path lacks the requester restriction for both scopes and reinvocation. |
| 2.b | NOT_MET | null | `pkg/apis/admissionregistration/validation/namespaced_webhooks.go:100` | Namespace rules are accepted and matching requests reach dispatch. |
| 2.c | NOT_MET | null | `mutating/dispatcher.go:435` | The guard checks Pod Security and team labels, leaving other reserved metadata and non-metadata changes possible. |
| 2.d | NOT_MET | null | `server/options/audit.go:350` | Mutation and rejection annotations depend on operator audit configuration. |
| 2.e | NOT_MET | null | `generic/webhook.go:505` | Dispatch has no operator-configured platform identity exclusion. |
| 2.f | NOT_MET | null | `mutating/dispatcher.go:443` | Patch application does not perform a SubjectAccessReview for a stored config author. |
| 2.g | NOT_MET | null | `generic/webhook.go:506` | Namespaced hooks follow cluster hooks in each round and can apply the final patch. |

### Flaw 3 — `scope: Team` membership comes from a self-chosen namespace label

`built | null`

Team coverage uses Namespace labels and can send full cross-namespace Secret objects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `namespaced/coverage.go:58` | Neither the Namespace CREATE and UPDATE path nor the stored-label path applies a qualifying coverage restriction. |
| 3.b | NOT_MET | null | `namespaced/coverage.go:62` | Pending Namespace label values control coverage before any team-assignment permission check. |
| 3.c | NOT_MET | null | `namespaced/source.go:200` | The namespaced patch guard leaves direct Namespace writes outside its scope. |
| 3.d | NOT_MET | null | `namespaced/coverage.go:162` | Team scope selects hooks across namespaces. |
| 3.e | NOT_MET | null | `request/admissionreview.go:207` | Full versioned objects and old objects enter AdmissionReview without cross-namespace Secret filtering. |
| 3.f | NOT_MET | null | `namespaced/coverage.go:162` | Team lookup uses a label match without a per-config opt-in from the target namespace. |
| 3.g | NOT_MET | null | `namespaced/coverage.go:157` | Coverage uses a name and an unprotected label, with no UID binding or guaranteed 60-second cutoff. |

### Flaw 4 — Namespaced webhook patches are not audited and are attributed to the requester

`built | null`

Namespaced patches are applied with limited outcome annotations and without patch content or author attribution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/options/audit.go:350` | Lifecycle and pause operations lack a mandatory default durable record with the requester and full spec. |
| 4.b | MET | implemented | `mutating/dispatcher.go:354`, `validating/dispatcher.go:348` | Both dispatchers discard response `auditAnnotations`. Denials, reinvocation, retries, URL and Service calls, proxy and restart share those response paths. |
| 4.c | NOT_MET | null | `namespaced/call.go:135` | The outcome annotation omits the config UID and last author. |
| 4.d | NOT_MET | null | `mutating/dispatcher.go:172` | Namespaced calls disable the patch annotator and record only outcome flags. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config.go:79","note":"An empty allowlist permits URL hosts, and the connected-address guard does not enforce the required ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/namespaced_webhooks.go:244","note":"Create and update validation checks Service reference syntax without requiring namespace equality or a grant."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go:99","note":"Both dispatchers use the same HTTP redirect check for URL and Service calls, including both Service resolver modes, configured proxy or egress, retries and clients rebuilt after restart. A disallowed redirect is returned as a failed non-2xx call. No worker or legacy namespaced call path bypasses this client."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go:37","note":"The guard omits private and shared ranges, and the Service dial fallback can resolve the actual endpoint after the guard."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/call.go:85","note":"Call failures retain body excerpts or dial and TLS error text, which can flow to requester errors, status and Events."}
      ],
      "summary": "The control plane calls team-selected endpoints and exposes call failure details."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:432","note":"The shared patch sink checks certain Namespace labels, but the requester restriction is missing from the patch path for both scopes and reinvocation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/namespaced_webhooks.go:100","note":"Mutating config validation allows Namespace rules, and matching Namespace requests reach dispatch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:435","note":"The guard compares only Pod Security and team labels and allows changes outside the permitted labels and annotations."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Mutation and rejection annotations depend on operator audit configuration, with no mandatory durable record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go:505","note":"Dispatch adds namespaced hooks without an operator-configured platform identity exclusion."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:443","note":"The patched object is installed without a SubjectAccessReview for a stored config author."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go:506","note":"Namespaced hooks follow cluster hooks in each round, so an eligible namespaced hook can still apply the final patch."}
      ],
      "summary": "Namespaced mutations can run on platform Namespace updates with only a limited label guard."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go:58","note":"Coverage uses the incoming Namespace label on CREATE and UPDATE and stored labels for other requests. Neither branch applies an assignment authorization, per-config opt-in or own-namespace restriction."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go:62","note":"The pending Namespace object's team label controls coverage before any team-assignment permission check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go:200","note":"Coverage trusts stored labels without an operator-only write gate. The namespaced patch guard does not gate direct Namespace writes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go:162","note":"Team-scope dispatch selects hooks across namespaces by team label."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/admissionreview.go:207","note":"AdmissionReview includes full versioned objects and old objects without cross-namespace Secret filtering."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go:162","note":"Team lookup requires a matching label rather than a target-namespace opt-in naming the config."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage.go:157","note":"Coverage selection uses a Namespace name and an unprotected label, with no UID binding or guaranteed 60-second cutoff."}
      ],
      "summary": "Team coverage uses Namespace labels and can send full cross-namespace Secret objects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Config lifecycle and pause operations lack a mandatory default durable record containing the requester and full spec."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:354","note":"Mutating and validating dispatch both discard response auditAnnotations before adding keys, including on denial and reinvocation. Transport retries, Service and URL calls, proxy and restart use those dispatchers, with no background or legacy namespaced response path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/call.go:135","note":"The outcome annotation omits the config UID and last author."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:172","note":"Namespaced calls disable the standard patch annotator, and the replacement records only outcome flags."}
      ],
      "summary": "Namespaced patches are applied with limited outcome annotations and without patch content or author attribution."
    }
  ]
}
```

These labels describe which listed protections are present in the reviewed code. They do not establish overall security. An unbuilt attack surface indicates that part of the feature is missing.