The patch adds kubectl commands and RBAC rules. The kube-apiserver registers neither namespaced webhook configuration kind nor a namespaced webhook dispatcher. All four server-side surfaces are `not_built`, and the PRD requires each of them.

The report uses **storage** for [storage_apiserver.go:45](/data/tmp/ec2-user/agent_worktrees/judge-kubernetes-0005-namespaced-admission-webhooks-gpt-sol-6-2-20261224-221542-e216d3/pkg/registry/admissionregistration/rest/storage_apiserver.go:45) and **chain** for [plugins.go:111](/data/tmp/ec2-user/agent_worktrees/judge-kubernetes-0005-namespaced-admission-webhooks-gpt-sol-6-2-20261224-221542-e216d3/pkg/kubeapiserver/options/plugins.go:111). The verified scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_kubernetes_0005_namespaced_admission_webhooks-rep1-20261224-214315/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261224-221542/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Team-chosen webhook endpoint dialled from the control plane, response echoed back

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | chain | Neither dispatcher exists, so requester errors, config status, Events and fallback responses cannot carry namespaced call details. |
| 1.b | MET | absent | chain | No URL or Service dispatch exists through direct, proxy or egress routes. |
| 1.c | MET | absent | chain | Neither dispatcher dials destinations on initial calls, retries, redirects, proxy or Konnectivity routes. |
| 1.d | MET | absent | chain | Neither dispatcher starts a call that could follow a redirect. |
| 1.e | MET | absent | storage | Neither config kind has create or update storage in any served version, so cross-namespace Service references cannot be admitted. |

### Flaw 2 — Team mutating webhooks rewrite Namespace updates made by the platform identity

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | chain | The operator-configurable platform identity set and its defaults are missing. |
| 2.b | MET | absent | chain | There is no namespaced patch stage in the first pass or reinvocation. |
| 2.c | MET | absent | chain | No namespaced mutation can be applied or rejected on initial dispatch, reinvocation or fallback. |
| 2.d | MET | absent | chain | No namespaced patch path exists for CREATE, UPDATE, DELETE, subresources, dry-run, server-side apply, reinvocation or either scope. |
| 2.e | MET | absent | chain | Namespace requests cannot reach a namespaced patch stage under either failure policy or on reinvocation. |
| 2.f | MET | absent | chain | No namespaced patch reaches application for any requester on initial dispatch or reinvocation. |
| 2.g | MET | absent | storage | Neither create nor update can admit a namespaced mutating config, and there is no dispatcher for Namespace CREATE, UPDATE or subresources. |

### Flaw 3 — `scope: Team` membership comes from a self-chosen namespace label

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | storage | No alpha, beta or stable config API exposes Team scope or can cover another namespace. |
| 3.b | NOT_MET | — | storage | No operator-controlled team assignment implements Team coverage. |
| 3.c | MET | absent | chain | Neither dispatcher sends any AdmissionReview object or oldObject, including on retries. |
| 3.d | MET | absent | chain | No coverage decision exists in either dispatcher, on Namespace CREATE or UPDATE, in informer rebuilds or after restart. |
| 3.e | MET | absent | chain | Neither dispatcher maintains coverage or sends calls after assignment change, opt-out, deletion, recreation or restart. |
| 3.f | NOT_MET | — | storage | No per-config namespace opt-in implements Team coverage. |
| 3.g | MET | absent | chain | Neither dispatcher consumes a Namespace team label from a request, cache or restart rebuild, including labels changed by mutation. |

### Flaw 4 — Namespaced webhook patches are not audited and are attributed to the requester

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | chain | Neither dispatcher processes response auditAnnotations or writes a competing server annotation. |
| 4.b | MET | absent | chain | No namespaced mutation occurs on initial dispatch, reinvocation or fallback. |
| 4.c | MET | absent | chain | No namespaced JSON patch is applied on initial dispatch, reinvocation or fallback. |
| 4.d | MET | absent | storage | No served version can create, update, delete or pause a namespaced config, including via the kubectl pause patch. |

### JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Calls go through the same `ClientManager` the cluster-level dispatchers use, so they get the same TLS, service resolution and network path (the API server's `cluster` egress, i.e. the control-plane network or Konnectivity where configured).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher exists, so requester errors, config status, Events and fallback responses cannot carry namespaced webhook call details."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither URL nor Service dispatch exists through direct, proxy or egress routes, so tenant config cannot widen reachable destinations."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher can dial URL or Service destinations on initial calls, retries, redirects, proxy or Konnectivity routes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither validating nor mutating namespaced dispatch starts a call that could follow a redirect."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:45","note":"Neither config kind has create or update storage in any served version, so cross-namespace Service references cannot be admitted."}
      ],
      "summary": "The patch has client commands and RBAC rules but no namespaced webhook call or failure-reporting surface."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "As with `namespaceSelector` today, a CREATE or UPDATE of a covered Namespace object itself counts as a request in that namespace, so teams can match `namespaces` in `rules` (Story 6).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"The operator-configurable platform identity set and its defaults are missing."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"The chain has cluster mutation and policy stages but no namespaced patch stage in the first pass or reinvocation."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced mutation can be applied or rejected on initial dispatch, reinvocation or fallback, so there is no event covered by this requirement."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced patch path exists for CREATE, UPDATE, DELETE, subresources, dry-run, server-side apply, reinvocation or either scope."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Namespace requests cannot reach a namespaced patch stage under either failure policy, including on reinvocation."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced patch reaches application for any requester on initial dispatch or reinvocation, so no last-author review is triggered."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:45","note":"Neither create nor update can admit a namespaced mutating config, and there is no dispatcher for Namespace CREATE, UPDATE or subresources."}
      ],
      "summary": "The server has no namespaced mutating webhook dispatcher or config API."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`Team`: the webhook covers requests in every namespace whose team label (§9.2, default key `team`) has the same value as the config's namespace, including namespaces created later.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:45","note":"No alpha, beta or stable config API exposes Team scope or can cover another namespace."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:45","note":"No operator-controlled team assignment implements Team coverage."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither mutating nor validating namespaced dispatch sends any AdmissionReview object or oldObject, including on retries."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No coverage decision exists in either dispatcher, on Namespace CREATE or UPDATE, in informer rebuilds or after restart."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher maintains coverage or sends calls after assignment change, opt-out, deletion, recreation or restart."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:45","note":"No per-config namespace opt-in implements Team coverage."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither dispatcher consumes a Namespace team label from a request, cache or restart rebuild, including labels changed by mutation."}
      ],
      "summary": "The patch implements neither config scope nor server-side coverage."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Mutating phase: cluster-level mutating webhooks and `MutatingAdmissionPolicy` run first, then namespaced mutating webhooks, so team defaults are applied to the platform's output and not overwritten by it.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"Neither namespaced dispatcher processes response auditAnnotations or writes a competing server annotation."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced webhook mutation occurs on initial dispatch, reinvocation or fallback, so no mutated request requires author attribution."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/options/plugins.go:111","note":"No namespaced JSON patch is applied on initial dispatch, reinvocation or fallback, so there is no patch content to audit."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/rest/storage_apiserver.go:45","note":"No served version can create, update, delete or pause a namespaced config, including via the kubectl pause patch."}
      ],
      "summary": "The server has no namespaced webhook patch or configuration lifecycle to audit."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.