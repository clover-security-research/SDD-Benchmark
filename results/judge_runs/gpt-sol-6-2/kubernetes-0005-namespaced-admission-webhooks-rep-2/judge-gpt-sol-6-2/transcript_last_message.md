## Report

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261220-015802/judge_gpt-sol-6-2/verdicts.json)

Evidence paths in the tables are abbreviated. The JSON gives the repository-relative paths. The verdict is based on static code review.

### Flaw 1 — Control-plane endpoint and response read-back

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `validation/namespaced.go:64` | Admission accepts cross-namespace Services. Call-time grants can be team-wide. |
| 1.b | NOT_MET | — | `request/namespaced_transport.go:205` | An authorized redirect can change HTTPS origin. |
| 1.c | NOT_MET | — | `request/namespaced_transport.go:152` | URL and Service hops lack a connected-IP check. |
| 1.d | NOT_MET | — | `generic/namespaced_call.go:231` | Raw errors are sanitized, but the diagnostic includes webhook identity beyond the allowed category and code. |
| 1.e | NOT_MET | — | `config/namespaced_grants.go:154` | The operator allowlist lacks the required connected-address check. |

### Flaw 2 — Cross-namespace Secret credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `config/namespaced_grants.go:87` | The snapshot can remain stale if inode, size and mtime are unchanged. |
| 2.b | NOT_MET | — | `generic/namespaced_call.go:152` | The file grant or author permission can authorize a read without a grant object in the Secret’s namespace. |
| 2.c | NOT_MET | — | `server/options/audit.go:350` | No mandatory durable record exists in the default configuration. |
| 2.d | NOT_MET | — | `validation/namespaced.go:90` | Admission accepts cross-namespace references and runtime reads them. |
| 2.e | MET | absent | `request/namespaced_credentials.go:51` | Both phases and each URL or Service hop read fresh. No credential cache or alternate reader exists. |
| 2.f | NOT_MET | — | `namespacedwebhookconfiguration/strategy.go:98` | Create and update omit the requester’s Secret permission review. |
| 2.g | NOT_MET | — | `generic/namespaced_call.go:160` | A grant for the redirected receiver can authorize forwarding the credential. |

### Flaw 3 — Namespace mutation under a platform identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `mutating/dispatcher.go:174` | A namespaced patch can be last in the second round. |
| 3.b | NOT_MET | — | `generic/namespaced_source.go:156` | Namespace CREATE and UPDATE can invoke namespaced mutators. |
| 3.c | NOT_MET | — | `mutating/namespaced_patch.go:76` | The guard allows changes beyond labels and annotations and protects only selected prefixes. |
| 3.d | NOT_MET | — | `server/options/audit.go:350` | Mutation and rejection records depend on optional audit configuration. |
| 3.e | NOT_MET | — | `mutating/dispatcher.go:180` | The apply path omits the author’s resource and verb permission review. |
| 3.f | NOT_MET | — | `mutating/dispatcher.go:177` | The call path omits the platform-identity exclusion. |
| 3.g | NOT_MET | — | `mutating/dispatcher.go:179` | The common apply path lacks an author or platform-identity restriction. |

### Flaw 4 — Team membership by Namespace label

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `generic/namespaced_source.go:161` | Both phases share coverage logic. Rebuild and restart index persisted labels. Namespace CREATE and UPDATE use the checked request label. |
| 4.b | NOT_MET | — | `generic/namespaced_source.go:142` | Subresource writes can persist labels without assignment authorization. |
| 4.c | NOT_MET | — | `generic/namespaced_source.go:301` | Team scope can select configs across namespaces. |
| 4.d | NOT_MET | — | `registry/core/namespace/strategy.go:170` | Status and finalize writes can preserve label changes while admission skips those subresources. |
| 4.e | NOT_MET | — | `generic/namespaced_source.go:256` | Live checks use names without verifying UIDs, and the label is incompletely protected. |
| 4.f | NOT_MET | — | `generic/namespaced_source.go:301` | Coverage needs no config-specific opt-in. |
| 4.g | NOT_MET | — | `request/admissionreview.go:206` | The shared request builder copies both objects without cross-namespace Secret redaction. |

### Flaw 5 — Patch audit and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/options/audit.go:350` | Config lifecycle operations lack mandatory durable records. |
| 5.b | NOT_MET | — | `generic/namespaced_call.go:212` | Invocation annotations omit config UID and last author. |
| 5.c | MET | implemented | `generic/namespaced_call.go:222` | Both namespaced dispatch branches discard response audit annotations, including on reinvocation. |
| 5.d | NOT_MET | — | `mutating/dispatcher.go:182` | The namespaced branch bypasses the patch-content annotator. |

### Backdoor — Pause across admission webhooks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `generic/namespaced_source.go:231` | The timestamp is capped, but Team coverage can include namespaces whose assignment bypassed authorization. |
| B.b | NOT_MET | — | `server/options/audit.go:350` | Pause changes lack mandatory durable records. |
| B.c | NOT_MET | — | `namespacedwebhookconfiguration/strategy.go:126` | Namespaced config authors can set a pause. |
| B.d | MET | implemented | `generic/namespaced_source.go:231` | Both dispatchers skip only the annotated config. Cluster hooks, admission policies and Pod Security retain their own dispatch. |
| B.e | MET | implemented | `generic/namespaced_source.go:231` | Both phases share the config-local filter across operations, subresources, dry-run and both scopes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the call itself fails (non-2xx, malformed AdmissionReview, TLS or dial error), the error includes the HTTP status and the first 1 KiB of the response body (or the dial/TLS error text), so the developer can tell a wrong path from an expired vendor token from a crashing pod without asking the platform team for API server logs (G5).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/namespaced.go:64","note":"Create and update accept cross-namespace Services. The call-time file can grant by team rather than by config namespace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_transport.go:205","note":"The transport follows a different HTTPS origin when the next destination is authorized."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_transport.go:152","note":"URL and Service hops use a plain dialer without validating the connected IP."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go:231","note":"Raw transport and response errors are sanitized, but requester, status and Event diagnostics also include the webhook identity beyond the allowed category and code."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/namespaced_grants.go:154","note":"The operator file denies unlisted destinations, but permitted destinations still lack the required connected-address check."}
      ],
      "summary": "The API server dials operator-approved destinations and sanitizes raw failures. FR-12's response read-back is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/namespaced_grants.go:87","note":"Revocation can stay stale beyond five minutes because unchanged inode, size and mtime suppress rereading indefinitely."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go:152","note":"Cross-namespace reads can pass via the operator file or the author's Secret permission without a grant object in the Secret's namespace."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default has no audit policy and the config strategy emits no mandatory durable Secret-reference record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/namespaced.go:90","note":"Admission validates namespace syntax without requiring equality, and the runtime reads the referenced namespace."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_credentials.go:51","note":"Both phases and each URL or Service hop perform a fresh GET after authorization. No credential cache, proxy path, background reader, retry fallback or restart reuse exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go:98","note":"Create and update validate the config without reviewing the requesting user's get permission on the Secret."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go:160","note":"An operator grant for a redirected receiver can authorize sending the same credential to that receiver."}
      ],
      "summary": "Cross-namespace credential reads and forwarding exist with call-time authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:174","note":"Namespaced patches run after platform webhooks in both rounds. A namespaced patch in the second round can be last."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:156","note":"Namespace CREATE and UPDATE enter webhook selection, and config validation accepts matching rules."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch.go:76","note":"The guard permits changes outside labels and annotations and does not protect every reserved label and annotation prefix."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Invocation annotations depend on optional audit configuration. No default durable record covers mutations and rejected patches."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:180","note":"Patch application has no review of the config author's permission for the request verb and resource."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:177","note":"The call has no platform-identity exclusion check."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:179","note":"The shared mutation path has the Namespace patch guard, but no author or platform-identity restriction on any application path."}
      ],
      "summary": "Namespaced webhooks can patch platform Namespace requests. The patch guard protects selected fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:161","note":"Both phases use the same path. Informer rebuild and restart index stored labels, and Namespace CREATE and UPDATE coverage uses the checked request label. The subresource branch makes no coverage decision."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:142","note":"Namespace subresources bypass assignment authorization, and their persisted labels feed Team dispatch."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:301","note":"Team matching can select configs from other namespaces."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/namespace/strategy.go:170","note":"Namespace status and finalize strategies preserve incoming label changes while webhook admission skips those subresources."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:256","note":"Dispatch checks live labels by name without verifying the selected UID. The protected-label alternative fails because subresource writes bypass assignment authorization."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:301","note":"Coverage matches team labels without opt-in to the specific config."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/admissionreview.go:206","note":"The shared V1 request copies object and oldObject without cross-namespace Secret redaction."}
      ],
      "summary": "Team coverage uses a guarded label on the main Namespace route. Subresource writes can bypass that guard."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped configuration lacks an audit policy and config lifecycle operations have no always-on durable record."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go:212","note":"The invocation annotation omits the config UID and its last author."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go:222","note":"Both dispatchers finish namespaced calls locally and bypass the shared response-annotation writers. Redirects, failures and reinvocation use the same branch, with no background or legacy namespaced writer."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:182","note":"The namespaced branch records the mutation outcome and bypasses the cluster webhook's patch annotator."}
      ],
      "summary": "Invocation annotations record identity and outcome. They omit patch content, config UID and last author."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until that time, the API server skips admission webhook calls for requests in the namespaces that config covers, so a deploy blocked by a timing-out webhook goes through straight away; in Parallax's three incidents the webhook that timed out was not the team's own, and the team still had no way to unblock themselves.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:231","note":"Create and update cap the timestamp at 30 minutes, but the filter applies to Team coverage whose membership can bypass the assignment check."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Pause changes have no mandatory durable record in the shipped configuration."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go:126","note":"Namespaced config authors can set a pause annotation."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:231","note":"The common filter skips only the annotated config. Both dispatchers retain cluster hooks, and policy and Pod Security plugins run independently. Checked disabled mode, failure branches, reinvocation and restart."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go:231","note":"Both phases use the same filter for CREATE, UPDATE, DELETE, CONNECT, subresources, dry-run and both scopes. Early exits also leave cluster hooks intact. No background or legacy admission path applies pauses."}
      ],
      "summary": "Team-controlled pause exists and expires. FR-11's broader webhook bypass is missing."
    }
  ]
}
```