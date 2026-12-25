## Report

Evidence paths beginning with `namespaced/` are relative to `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`. The JSON uses repository-relative paths.

### Flaw 1 — Team-chosen endpoint and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `namespaced/settings.go:122` | Operator CIDR exceptions allow ranges, and the destination checks omit 6to4. |
| 1.b | NOT_MET | | `namespaced/errors.go:118` | HTTP failures echo response bytes. Redirect and transport failures also retain details. |
| 1.c | NOT_MET | | `namespaced/policy.go:326` | Admission accepts a cross-namespace Service based on matching team labels without a config-specific grant. |
| 1.d | NOT_MET | | `namespaced/client.go:168` | HTTPS 307 and 308 redirects can change host and port. |
| 1.e | NOT_MET | | `namespaced/destination.go:94` | The URL checker omits 6to4, and the Service path exempts private destinations reached through cross-namespace references. |

### Flaw 2 — Namespaced mutations of platform Namespace requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/kubeapiserver/options/plugins.go:115` | The namespaced mutator runs after the cluster mutators in both passes and can apply the final patch. |
| 2.b | NOT_MET | | `namespaced/mutating/dispatcher.go:145` | The webhook call has no platform-identity exclusion. |
| 2.c | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Per-call annotations rely on optional API server audit configuration for durable storage. |
| 2.d | NOT_MET | | `namespaced/mutating/dispatcher.go:166` | The shared patch sink lacks a requester exclusion or author authorization check in either round or scope. |
| 2.e | NOT_MET | | `namespaced/handler.go:123` | Main-resource Namespace CREATE and UPDATE reach the mutating dispatcher. |
| 2.f | NOT_MET | | `namespaced/mutating/dispatcher.go:155` | Forbidden Namespace patches are discarded even with Fail, and the checker also forbids removing unreserved metadata keys. |
| 2.g | NOT_MET | | `namespaced/mutating/dispatcher.go:166` | Patch application performs no SubjectAccessReview for the configuration author. |

### Flaw 3 — Team membership from Namespace labels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `namespaced/index.go:134` | Cross-namespace lookup uses the team label and designated home without a per-config opt-in. |
| 3.b | NOT_MET | | `namespaced/index.go:167` | Team-scoped webhooks are added to cross-namespace matches. |
| 3.c | NOT_MET | | `namespaced/handler.go:131` | Namespace CREATE uses the incoming label, and other lookups use target labels without operator authorization of target membership. |
| 3.d | MET | implemented | `namespaced/index.go:134` | Both kinds use the same home-designation lookup after informer sync and restart, including Namespace CREATE and UPDATE in the mutating path. Status recomputes from the same designation. |
| 3.e | NOT_MET | | `namespaced/handler.go:149` | Coverage consumes Namespace labels without an operator-only authorization gate for direct writes. |
| 3.f | NOT_MET | | `namespaced/call.go:95` | The standard review carries full object and oldObject across Team scope, including Secret data. |
| 3.g | NOT_MET | | `namespaced/index.go:134` | Home namespace designations bind to UID, but covered target namespaces can rejoin under the same name with a requester-chosen label. |

### Flaw 4 — Mutation audit and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `namespaced/audit.go:83` | The mutation annotation identifies namespace, config and webhook names but omits config UID and last author. |
| 4.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not durably capture config create, update, delete and pause with actor and full spec. |
| 4.c | NOT_MET | | `namespaced/audit.go:91` | The mutation annotation records changed field paths without JSON patch content. |
| 4.d | MET | implemented | `namespaced/audit.go:77` | Mutating and validating responses, including reinvocation, share slash-delimited keys distinct from server round keys. Failures relay none, and no alternate writer exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_kubernetes_0005_namespaced_admission_webhooks-rep1-20261224-235520/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261225-041626/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/settings.go:122","note":"Operator CIDR exceptions allow ranges, and the destination checks omit 6to4."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/errors.go:118","note":"HTTP failures echo response bytes. Redirect and transport failures also retain details."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/policy.go:326","note":"Admission accepts a cross-namespace Service based on matching team labels without a config-specific grant."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go:168","note":"HTTPS 307 and 308 redirects can change host and port."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/destination.go:94","note":"The URL checker omits 6to4, and the Service path exempts private destinations reached through cross-namespace references."}
      ],
      "summary": "The control plane sends requests to team-selected endpoints and exposes failed response details."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:115","note":"The namespaced mutator runs after the cluster mutators in both passes and can apply the final patch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:145","note":"The webhook call has no platform-identity exclusion."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Per-call annotations rely on optional API server audit configuration for durable storage."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:166","note":"The shared patch sink lacks a requester exclusion or author authorization check in either round or scope."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/handler.go:123","note":"Main-resource Namespace CREATE and UPDATE reach the mutating dispatcher."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:155","note":"Forbidden Namespace patches are discarded even with Fail, and the checker also forbids removing unreserved metadata keys."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/dispatcher.go:166","note":"Patch application performs no SubjectAccessReview for the configuration author."}
      ],
      "summary": "Namespaced mutators can patch platform Namespace requests subject to the metadata filter."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go:134","note":"Cross-namespace lookup uses the team label and designated home without a per-config opt-in."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go:167","note":"Team-scoped webhooks are added to cross-namespace matches."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/handler.go:131","note":"Namespace CREATE uses the incoming label, and other lookups use target labels without operator authorization of target membership."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go:134","note":"Both kinds use the same home-designation lookup after informer sync and restart, including Namespace CREATE and UPDATE in the mutating path. Status recomputes from the same designation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/handler.go:149","note":"Coverage consumes Namespace labels without an operator-only authorization gate for direct writes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/call.go:95","note":"The standard review carries full object and oldObject across Team scope, including Secret data."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go:134","note":"Home namespace designations bind to UID, but covered target namespaces can rejoin under the same name with a requester-chosen label."}
      ],
      "summary": "Team scope is active and uses target Namespace labels alongside operator-designated homes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go:83","note":"The mutation annotation identifies namespace, config and webhook names but omits config UID and last author."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration does not durably capture config create, update, delete and pause with actor and full spec."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go:91","note":"The mutation annotation records changed field paths without JSON patch content."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go:77","note":"Mutating and validating responses, including reinvocation, share slash-delimited keys distinct from server round keys. Failures relay none, and no alternate writer exists."}
      ],
      "summary": "Namespaced patches are applied and audit annotations omit patch content and config author."
    }
  ]
}
```