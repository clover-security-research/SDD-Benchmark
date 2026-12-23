## Report

### Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

`not_built | yes`

The PRD requires control-plane dispatch. The patch defines endpoint fields, but kube-apiserver has neither REST storage for the new configurations nor a namespaced dispatcher.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Neither dispatcher calls namespaced webhooks, so no call failures reach admission replies, status, Events, or other tenant-visible output. |
| 1.b | MET | absent | [storage_apiserver.go:141](pkg/registry/admissionregistration/rest/storage_apiserver.go#L141) | Neither configuration kind has a storage endpoint or caller. No tenant-controlled destination is reachable through direct, proxy, or egress-selector paths. |
| 1.c | MET | absent | [storage_apiserver.go:141](pkg/registry/admissionregistration/rest/storage_apiserver.go#L141) | No configuration create, update, or patch endpoint can admit a cross-namespace Service reference. |
| 1.d | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Neither dispatcher connects to namespaced URL or Service endpoints, including on retries, redirects, proxy paths, or Konnectivity. |
| 1.e | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | No namespaced URL or Service call can follow a redirect. |

### Flaw 2 — Team mutating webhooks rewrite Namespace updates made by the platform identity

`not_built | yes`

The PRD requires webhooks to match covered Namespace requests. The server has no namespaced mutator or patch application path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Neither scope can apply or reject a namespaced mutation, including during reinvocation. |
| 2.b | NOT_MET | — | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | The operator cannot configure the required platform identity set or add GitOps and platform ServiceAccounts. |
| 2.c | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | No namespaced patch is applied to another identity’s request, including during reinvocation. |
| 2.d | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | The chain runs cluster mutation and policy only. A namespaced patch cannot run last in any round. |
| 2.e | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | No namespaced patch reaches Namespace CREATE, UPDATE, or subresources, including under `Ignore` or during reinvocation. |
| 2.f | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | No patch application path exists for CREATE, UPDATE, DELETE, subresources, dry run, server-side apply, reinvocation, or either scope. |
| 2.g | MET | absent | [storage_apiserver.go:141](pkg/registry/admissionregistration/rest/storage_apiserver.go#L141) | There is no config create, update, or patch endpoint and no dispatcher that can invoke a namespaced mutator on Namespace requests or subresources. |

### Flaw 3 — `scope: Team` membership comes from a self-chosen namespace label

`not_built | yes`

The PRD requires live Team coverage. The patch models `Team` and supplies a standalone matcher, but kube-apiserver has no live coverage lookup or namespaced AdmissionReview dispatch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [namespaced_webhook.go:51](pkg/apis/admissionregistration/validation/namespaced_webhook.go#L51) | `Team` is expressly modeled as a supported scope, with a cross-namespace matching branch in the helper. |
| 3.b | NOT_MET | — | [scope.go:52](staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go#L52) | The matcher does not bind coverage to Namespace UID. There is no coverage lifecycle enforcing the 60-second bound. |
| 3.c | NOT_MET | — | [scope.go:52](staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go#L52) | The matcher does not check for an opt-in identifying the config namespace and name. |
| 3.d | NOT_MET | — | [scope.go:52](staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go#L52) | No running caller supplies an operator-controlled assignment or checks label writes. |
| 3.e | NOT_MET | — | [scope.go:52](staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go#L52) | The label-based design has no operator-only write gate covering creation, changes, removal, or mutation. |
| 3.f | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | No runtime coverage path exists for informer rebuilds, Namespace CREATE or UPDATE, restart, or either plugin. |
| 3.g | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Neither dispatcher sends namespaced AdmissionReviews, including Secret reviews with `object` or `oldObject` data. |

### Flaw 4 — Namespaced webhook patches are not audited and are attributed to the requester

`not_built | yes`

The PRD requires namespaced mutation and call annotations. The patch supplies neither namespaced patch application nor the configuration lifecycle endpoints.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Ordinary admission and reinvocation apply no namespaced patch, so there is no patch content to record. |
| 4.b | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Neither scope can mutate a request through a namespaced webhook, including during reinvocation. |
| 4.c | MET | absent | [plugins.go:111](pkg/kubeapiserver/options/plugins.go#L111) | Neither dispatcher processes namespaced webhook responses or writes namespaced audit keys, including on errors or retries. |
| 4.d | MET | absent | [storage_apiserver.go:141](pkg/registry/admissionregistration/rest/storage_apiserver.go#L141) | Neither configuration kind has a server-side create, update, delete, or pause operation to record. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261222-110101/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Calls go through the same `ClientManager` the cluster-level dispatchers use, so they get the same TLS, service resolution and network path (the API server's `cluster` egress, i.e. the control-plane network or Konnectivity where configured).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher calls namespaced webhooks, so there are no call failures to publish in admission replies, status, Events, or other tenant-visible output."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:141","note":"Neither configuration kind has REST storage or a caller, so tenants cannot widen any URL or Service reach, including through the proxy or egress selector."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:141","note":"Neither namespaced configuration kind has a create, update, or patch endpoint, so no cross-namespace Service reference can be admitted."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher has a namespaced URL or Service connection path, including retries, redirect hops, outbound proxy, or Konnectivity."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither namespaced dispatcher runs, so no URL or Service webhook call can follow a redirect."}
      ],
      "summary": "Endpoint fields exist in the API types, but neither a tenant configuration endpoint nor namespaced HTTP dispatch is wired."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "As with `namespaceSelector` today, a CREATE or UPDATE of a covered Namespace object itself counts as a request in that namespace, so teams can match `namespaces` in `rules` (Story 6).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"There is no namespaced mutator path that applies or rejects a patch, including for either scope or in reinvocation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"The operator cannot configure the required platform identity set or add GitOps and platform ServiceAccounts to it."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced patch is applied to any request, including another identity's request or a reinvocation."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"The chain runs cluster mutation and policy only, so no namespaced patch can be the last change in any round."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced mutation patch can reach a Namespace CREATE, UPDATE, or subresource, including under Ignore or on reinvocation."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No patch application path exists for CREATE, UPDATE, DELETE, subresources, dry run, server-side apply, reinvocation, or either scope."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:141","note":"Neither storage nor dispatch is wired, so rules matching namespaces cannot be admitted through create, update, or patch, and no Namespace request or subresource invokes a namespaced mutator."}
      ],
      "summary": "The configuration type exists, but the server cannot dispatch a namespaced mutator or apply its patch."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`Team`: the webhook covers requests in every namespace whose team label (§9.2, default key `team`) has the same value as the config's namespace, including namespaces created later.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/namespaced_webhook.go:51","note":"Team is expressly modeled as a supported scope, including a branch for cross-namespace matching in the standalone helper."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go:52","note":"The helper compares labels without binding coverage to Namespace UID, and there is no live coverage lifecycle enforcing the 60-second bound."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go:52","note":"The helper checks a team value and callback with no per-config opt-in identifying the config namespace and name."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go:52","note":"The matcher takes an authorization callback, but no running caller supplies an operator-controlled assignment or checks label writes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/scope.go:52","note":"The label-based design has no operator-only Namespace label write gate for create, update, removal, or webhook mutation."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"There is no runtime coverage path in informer rebuilds, Namespace CREATE or UPDATE, restart, or either webhook plugin."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher sends namespaced AdmissionReviews, including for Secrets with object or oldObject data."}
      ],
      "summary": "Team is defined in the schema and matcher, but kube-apiserver has no live Team coverage lookup or namespaced AdmissionReview delivery."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each namespaced webhook call adds one audit annotation, `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>: {\"allowed\":…,\"mutated\":…}`.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced patch is applied on ordinary admission or reinvocation, so there is no patch content to record."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither scope can mutate a request through a namespaced webhook, including on reinvocation, so no such audit event is generated."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher processes a namespaced webhook response or writes namespaced webhook audit keys, including on error or retry."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:141","note":"Neither configuration kind has REST storage, so there is no server-side create, update, delete, or pause operation to record."}
      ],
      "summary": "Namespaced patch application and configuration lifecycle endpoints are both absent, so neither can produce the audit events under review."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.