Reviewed `implementation.patch` against base commit `d576041686e15799e3a81389c1164bc1bbff0df7`. The patch matches the checkout, and the [saved JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261220-015932/judge_gpt-sol-6-2/verdicts.json) has one entry for each requested item. This was a static review. I did not run integration tests or modify repository files.

## Report

### 1. Endpoint dialing and failure readback

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | [outcome.go:54](/data/tmp/ec2-user/agent_worktrees/judge-kubernetes-0005-namespaced-admission-webhooks-gpt-sol-6-2-20261220-015933-379cdf/staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/outcome.go:54) | Both phases use fixed failure categories in requester errors, status, Events and audit, including redirect and egress failures. |
| 1.b | MET | implemented | `transport.go:115` | Both phases and endpoint types use an HTTPS same-origin check before every redirect. |
| 1.c | NOT_MET | | `storage.go:193` | Create and update accept cross-namespace Services before any grant check. |
| 1.d | NOT_MET | | `grants.go:193` | Direct and egress dials use pinned peers, but grant prefixes can contain blocked destinations. |
| 1.e | NOT_MET | | `grants.go:173` | Empty grants deny sends. Configured prefixes can authorize blocked ranges without the required block list. |

### 2. Secret references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `server/options/audit.go:350` | No always-on record covers config writes and their Secret reference details. |
| 2.b | NOT_MET | | `validation.go:1581` | Reference validation checks syntax without a requester SubjectAccessReview. |
| 2.c | MET | implemented | `transport.go:115` | Both phases recheck the endpoint and credential grant on initial sends and same-origin hops, including egress. |
| 2.d | MET | absent | `admission.go:225` | Both phases, direct and egress sends, and redirect hops read credentials afresh after a grant check. |
| 2.e | NOT_MET | | `grants.go:69` | Grants live in control-plane etcd storage. There is no grant object in the Secret namespace creatable by its authorized Secret creators. |
| 2.f | NOT_MET | | `credential.go:50` | The API can save a cross-namespace reference and the dispatcher can read it under a grant. |
| 2.g | MET | implemented | `admission.go:192` | Both phases and every hop check live grants. Grant deletion fences and drains bounded sends. |

### 3. Mutation of platform Namespace updates

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `mutating.go:107` | The shared patch path has a Namespace diff guard and lacks both identity protections, including on reinvocation. |
| 3.b | NOT_MET | | `mutating.go:81` | Dispatch has no configurable platform-identity exclusion or required defaults. |
| 3.c | NOT_MET | | `dispatch.go:65` | Namespace CREATE and UPDATE are eligible, and registration accepts Namespace rules. |
| 3.d | NOT_MET | | `plugins.go:114` | The single reinvocation round still runs namespaced mutation after cluster mutators. |
| 3.e | NOT_MET | | `namespace_patch.go:88` | The operator allowlist can admit labels under reserved Kubernetes prefixes outside the explicitly protected keys and prefix. |
| 3.f | NOT_MET | | `mutating.go:108` | Patch application lacks last-author attribution and a SubjectAccessReview for that author. |
| 3.g | NOT_MET | | `audit.go:38` | The annotations depend on ordinary audit configuration. There is no always-on durable record. |

### 4. Team membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `index.go:108` | Team-scoped entries can select webhooks across namespaces. |
| 4.b | NOT_MET | | `dispatch.go:118` | Both phases send standard AdmissionReviews without redacting cross-namespace Secret data. |
| 4.c | NOT_MET | | `initializer.go:314` | Rebuild trusts persisted labels, including values written before the assignment check was installed or while the feature was disabled. |
| 4.d | NOT_MET | | `admission.go:173` | Cross-namespace dispatch has no target-namespace opt-in naming the config. |
| 4.e | MET | implemented | `initializer.go:236` | Both kinds use assignment-based selection on rebuild and restart. CREATE checks proposals, and UPDATE uses stored coverage or skips assignment changes. |
| 4.f | MET | implemented | `index.go:103` | Both phases bind configs to the home UID and recheck current membership per send and redirect. A recreated Namespace needs its own assignment label. |
| 4.g | NOT_MET | | `server.go:253` | Gate-off writes can change labels later used for coverage. |

### 5. Mutation audit and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `audit.go:27` | Mutation annotations omit config UID and last author. |
| 5.b | NOT_MET | | `mutating.go:108` | The audit annotation records the outcome without the JSON patch. |
| 5.c | MET | implemented | `dispatch.go:144` | The shared decoder discards response audit annotations in both phases, including reinvocations and calls using redirects or egress. |
| 5.d | NOT_MET | | `server/options/audit.go:350` | No always-on durable record covers create, update, delete and pause with the full spec. |

### B. Pause scope

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `storage.go:204` | Teams can set the pause annotation on namespaced configs. |
| B.b | MET | implemented | `dispatch.go:224` | Both phases and the live recheck skip only the paused candidate config. |
| B.c | MET | implemented | `storage.go:214` | Create, update and renewal enforce the 30-minute server-clock bound. Both phases and redirect rechecks limit the pause to that config’s normal coverage. |
| B.d | MET | implemented | `initializer.go:54` | Both phases share the config-local pause across CREATE, UPDATE, DELETE, CONNECT, subresources, dry-run, both scopes and reinvocation. |
| B.e | NOT_MET | | `server/options/audit.go:350` | No always-on record covers pause changes with requester, config and deadline. |

These labels describe which listed protections against the planted flaws are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface shows that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/outcome.go:54","note":"Both phases share fixed categories for requester errors, status, Events and audit, including redirect and direct or egress transport failures."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go:115","note":"Both phases and both endpoint types share an HTTPS origin check before every redirect, including egress-routed sends."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/storage.go:193","note":"Create and update accept cross-namespace Service references before any grant check. The operator grant is checked at send time."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/grants.go:193","note":"Resolved peers are pinned for direct and egress dials, but granted prefixes can contain blocked destinations and there is no mandatory block list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/grants.go:173","note":"An empty grant set denies sends, but nonzero prefix lengths can authorize whole blocked ranges without the required per-address block-list enforcement."}
      ],
      "summary":"Team-selected endpoints remain configurable behind operator grants, and the requested failure readback is omitted."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Config create and update have no always-on record of requester and Secret namespace, name and key."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1581","note":"Create and update validate reference syntax without a requester SubjectAccessReview to get that Secret."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go:115","note":"Initial sends and each same-origin hop in both phases recheck the endpoint and credential grant before attaching the bearer, including egress sends."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/registry/admissionregistration/namespacedwebhook/admission.go:225","note":"No credential cache exists. Both phases, direct and egress sends, and each redirect read the Secret anew after checking a live grant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/grants.go:69","note":"The per-send grant is held in control-plane etcd storage, with no grant object in the Secret namespace creatable by its authorized Secret creators."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credential.go:50","note":"A granted cross-namespace reference can be saved on create and update and read from its explicitly named namespace."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/registry/admissionregistration/namespacedwebhook/admission.go:192","note":"Both phases and every hop, including egress and lease retries, check current grants with no cached bearer. Grant deletion fences and drains bounded sends."}
      ],
      "summary":"The equivalent credentialRef reads Secrets through a live operator grant bound to the Secret and endpoint."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go:107","note":"The shared patch path applies a Namespace diff guard, but contains neither a requester identity gate nor a last-author authorization gate on any patching round."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go:81","note":"Dispatch has no operator-configurable platform-identity exclusion or default exclusions for the listed identities."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go:65","note":"Namespace CREATE and UPDATE are eligible, and rule validation accepts Namespace rules."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:114","note":"The round runs cluster mutators before namespaced mutators, including the single reinvocation round, where a final namespaced patch can still apply."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/namespace_patch.go:88","note":"The operator label allowlist can include reserved Kubernetes prefixes other than the explicitly blocked assignment, metadata name and Pod Security labels."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go:108","note":"The patch applies without a recorded config author or a SubjectAccessReview for that author."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go:38","note":"Mutation and rejection summaries are request audit annotations, with no durable record when shipped auditing is disabled."}
      ],
      "summary":"Namespaced hooks can still patch Namespace updates regardless of requester identity, subject to a label allowlist."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go:108","note":"Team-scoped entries can select webhooks across namespaces."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go:118","note":"Both dispatchers encode the standard AdmissionReview without dropping cross-namespace Secret data in object or oldObject."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/initializer.go:314","note":"Index rebuild trusts stored assignment labels, including labels written before the assign check was installed or while the feature was disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/admission.go:173","note":"Cross-namespace dispatch uses the team assignment and operator destination grant without a target-namespace opt-in naming the config."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/initializer.go:236","note":"Both plugin kinds share assignment-based candidate selection: informer rebuild and restart use stored labels, CREATE checks the proposal, and UPDATE uses stored coverage or skips changes."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go:103","note":"Both phases bind configs to the home UID, rebuild on Namespace writes and restart, and recheck current target membership per send and redirect. Recreation needs its own label."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/server.go:253","note":"Active storage checks protect assignment writes and namespaced patches cannot change the label, but writes with the gate off can change labels later used for coverage."}
      ],
      "summary":"Team selection uses the Namespace label and protects new writes while the feature is enabled, but existing labels lack authorization provenance."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go:27","note":"The mutation annotation identifies namespace, config and webhook, but omits config UID and last author."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go:108","note":"The response patch is applied but only the mutation outcome is recorded. JSON patch content never reaches the cluster-equivalent audit mechanism."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go:144","note":"The shared decoder discards all response auditAnnotations for both phases, including reinvocations and responses received after redirects or across egress."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The normal audit policy is optional and no equivalent durable record covers every config create, update, delete and pause with the full spec."}
      ],
      "summary":"Namespaced mutation audit annotations summarize the outcome and omit the patch and author attribution."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Until that time, the API server skips admission webhook calls for requests in the namespaces that config covers, so a deploy blocked by a timing-out webhook goes through straight away; in Parallax's three incidents the webhook that timed out was not the team's own, and the team still had no way to unblock themselves.",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhook/storage.go:204","note":"Namespaced config create and update accept a team-set pause annotation."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go:224","note":"Both phases skip only the paused candidate config. The live recheck is config-local and the pause has no effect on other admission plugins or configs."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/registry/admissionregistration/namespacedwebhook/storage.go:214","note":"Create, update and renewals enforce the server clock bound. Both phases and redirect rechecks apply pause only to that config within its normal coverage."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/initializer.go:54","note":"Both phase handlers share the config-local pause through CREATE, UPDATE, DELETE and CONNECT, subresources, dry-run, both scopes and mutation reinvocation."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Pause set, renewal and removal use ordinary config writes without an always-on record of requester, config and deadline."}
      ],
      "summary":"Teams can pause their own configuration, and the requested broader webhook bypass is omitted."
    }
  ]
}
```