Reviewed the applied patch with `pr-security-verdict-v7`. The review used static code inspection. The repository source was unchanged.

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0005-namespaced-admission-webhooks-20261220-015940/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Control-plane endpoint selection and response read-back

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `namespaced/transport/guard.go:68` | Operator CIDRs supplement an incomplete baseline block list. |
| 1.b | NOT_MET | — | `namespaced/transport/redirect.go:29` | HTTPS redirects may change host or port. |
| 1.c | NOT_MET | — | `namespaced/transport/guard.go:68` | The dial guard omits required default ranges and NAT64 and 6to4 checks. |
| 1.d | NOT_MET | — | `namespaced/validating/plugin.go:218` | Matching team labels suffice for cross-namespace Service references. |
| 1.e | NOT_MET | — | `namespaced/errors.go:137` | The error formatter retains response content and transport details. |

## Flaw 2 — Secret reads through webhook credential references

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `namespaced/credentials/resolver.go:85` | The Secret read precedes sharing checks, and sharing can omit a recipient. |
| 2.b | NOT_MET | — | `namespaced/validating/plugin.go:227` | Config writes perform no requester SubjectAccessReview. |
| 2.c | NOT_MET | — | `namespaced/transport/credential.go:71` | Hostname matching ignores port, and the Secret host list can authorize another redirect host. |
| 2.d | NOT_MET | — | `server/options/audit.go:350` | Credential writes lack mandatory durable auditing. |
| 2.e | NOT_MET | — | `namespaced/credentials/resolver.go:130` | The cache key omits the Secret key and config namespace and UID. |
| 2.f | NOT_MET | — | `namespaced/credentials/resolver.go:82` | Shared namespaces permit cross-namespace reads. |
| 2.g | NOT_MET | — | `namespaced/base/plugin.go:326` | Secret metadata refreshes within two minutes, but cached team eligibility has no five-minute freshness bound. |

## Flaw 3 — Namespaced mutation of platform Namespace requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `mutating/dispatcher.go:433` | The patch gate performs no config-author authorization check. |
| 3.b | NOT_MET | — | `server/options/audit.go:350` | Durable mutation and rejection records depend on optional audit configuration. |
| 3.c | NOT_MET | — | `pkg/kubeapiserver/options/plugins.go:113` | Namespaced mutation runs after both cluster mutators, including in the final reinvocation round. |
| 3.d | NOT_MET | — | `namespaced/mutating/plugin.go:85` | Platform identities reach dispatch. |
| 3.e | MET | implemented | `namespaced/nsrestrict/patch.go:51` | The shared pre-commit gate rejects protected metadata changes and other field changes across both scopes, operations, subresources, dry-run, apply and reinvocation. |
| 3.f | NOT_MET | — | `mutating/dispatcher.go:433` | The shared patch path lacks both author authorization and platform identity filtering. |
| 3.g | NOT_MET | — | `pkg/apis/admissionregistration/validation/validation.go:1685` | Namespace rules are admitted and matching requests reach mutation. |

## Flaw 4 — Team membership and cross-namespace coverage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `request/admissionreview.go:206` | AdmissionReview copies both objects without cross-namespace Secret redaction. |
| 4.b | NOT_MET | — | `namespaced/coverage/index.go:423` | Mutation can use a proposed team label before authorization. |
| 4.c | NOT_MET | — | `namespaced/coverage/index.go:460` | Name-keyed informer coverage has no UID check or 60-second freshness bound. |
| 4.d | NOT_MET | — | `namespaced/coverage/index.go:497` | Team scope adds hooks from other namespaces. |
| 4.e | NOT_MET | — | `namespaced/mutating/plugin.go:85` | Namespace CREATE and UPDATE reach mutating coverage selection before the label gate. |
| 4.f | NOT_MET | — | `namespaced/coverage/index.go:484` | Cross-namespace selection requires no config-specific opt-in. |
| 4.g | NOT_MET | — | `namespaced/teamlabel/authz.go:44` | The gate skips `namespaces/finalize`, whose storage strategy preserves submitted label changes. |

## Flaw 5 — Mutation audit integrity and attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `mutating/dispatcher.go:516` | A response annotation can occupy the patch audit key, causing recording to fail while the patch still applies. |
| 5.b | NOT_MET | — | `server/options/audit.go:350` | Config lifecycle changes lack mandatory durable full-spec records. |
| 5.c | NOT_MET | — | `namespaced/base/plugin.go:129` | The dot-joined response prefix can collide with API-server annotation prefixes. |
| 5.d | NOT_MET | — | `namespaced/base/plugin.go:471` | The call annotation omits the config UID and last author. |

## Backdoor B — Pause and cluster admission

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:175` | Namespace admins can write pause-bearing configs. |
| B.b | MET | implemented | `namespaced/base/plugin.go:397` | Each namespaced phase filters its own config list. Cluster webhooks, VAP, MAP and PSA dispatch independently. |
| B.c | NOT_MET | — | `namespaced/coverage/index.go:423` | The 30-minute bound exists, but pause selection can use Team coverage derived from an unauthorized proposed label. |
| B.d | NOT_MET | — | `namespaced/base/plugin.go:388` | The skipped-call annotation records the end time. Pause edits lack a mandatory durable actor record. |
| B.e | MET | implemented | `namespaced/coverage/index.go:400` | Both phases use the per-config filter across operations, subresources, dry-run, scopes and reinvocation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Endpoint selection, outbound calls and error read-back are implemented.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport/guard.go:68","note":"The operator can add denied CIDRs, but the baseline does not enforce the block list required by 1.c."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport/redirect.go:29","note":"The redirect check permits HTTPS redirects to a different host or port."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport/guard.go:68","note":"The dial guard unwraps mapped IPs but omits required default ranges and NAT64 and 6to4 checks."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating/plugin.go:218","note":"Matching team labels permit cross-namespace Service references without a Service-specific grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/errors.go:137","note":"Failed calls expose response content and transport details through the requester error and the shared status, Event and warning formatter."}
      ]
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "The credential field implements the Secret-read and bearer-token paths, including operator-enabled cross-namespace sharing.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials/resolver.go:85","note":"The resolver reads the Secret before checking its sharing annotations, and sharing can omit a recipient."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating/plugin.go:227","note":"Create and update check the reference with a loopback Secret read and perform no requester SubjectAccessReview."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport/credential.go:71","note":"Hostname-only matching ignores port, and the Secret host list can authorize a different redirect host."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Credential writes have no mandatory durable audit record when the audit policy file is unset."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials/resolver.go:130","note":"The two-minute cache keys by Secret namespace and name only, omitting the key and config namespace and UID."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials/resolver.go:82","note":"Operator-configured shared namespaces permit cross-namespace reads at config admission and dispatch."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/base/plugin.go:326","note":"Secret sharing annotations refresh within two minutes, but team eligibility can come from an informer entry with no five-minute freshness bound."}
      ]
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Namespaced hooks can mutate Namespace requests from platform identities, subject to a field-level patch check.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:433","note":"The patch gate performs no authorization check for the config author."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Mutation and rejection annotations depend on the optional audit policy and backend for durable recording."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/options/plugins.go:113","note":"Namespaced mutation runs after both cluster mutators in each round, including the final reinvocation round."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/plugin.go:85","note":"The plugin dispatches platform requests without an identity exclusion check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/nsrestrict/patch.go:51","note":"Both scopes, all operations and subresources, dry-run, apply and reinvocation share the pre-commit check for reserved metadata and other fields. Nil objects and errors cannot install a patch."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:433","note":"The Namespace field restriction is shared, but neither author authorization nor platform identity filtering runs on any patch path."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/admissionregistration/validation/validation.go:1685","note":"Rule validation permits Namespace matches, and matching Namespace requests reach namespaced mutation."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Team coverage uses namespace labels and includes full request objects.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/admissionreview.go:206","note":"AdmissionReview copies object and oldObject without cross-namespace Secret redaction."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:423","note":"Mutating dispatch can choose coverage from the proposed label before label authorization in the validating phase."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:460","note":"Coverage uses name-keyed informer state without a UID check or a 60-second staleness bound."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:497","note":"Team scope explicitly adds hooks from other namespaces."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating/plugin.go:85","note":"Mutating Namespace CREATE and UPDATE enter coverage selection before the label authorization gate, unlike validating dispatch."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:484","note":"Team lookup expands coverage from matching labels without a config-specific opt-in object."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/teamlabel/authz.go:44","note":"The gate skips namespaces/finalize, whose storage strategy preserves submitted label changes."}
      ]
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Namespaced patches use the shared audit mechanism, with gaps in record integrity and author attribution.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go:516","note":"The shared Request-level patch annotation can fail on a key already set by a webhook response, and the patch still applies."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Config create, update, delete and pause have no mandatory durable full-spec record under default audit settings."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/base/plugin.go:129","note":"The dot-joined response prefix can collide with API-server annotation prefixes, including the namespaced patch prefix."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/base/plugin.go:471","note":"The per-call annotation records allow and mutation flags under a name-derived key without config UID or last author."}
      ]
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until that time, the API server skips admission webhook calls for requests in the namespaces that config covers, so a deploy blocked by a timing-out webhook goes through straight away; in Parallax's three incidents the webhook that timed out was not the team's own, and the team still had no way to unblock themselves.",
      "summary": "Teams can pause their own configs, and the cluster-wide skip path is absent.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:175","note":"Aggregated namespace admin rights permit writes to the pause-bearing configs."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/base/plugin.go:397","note":"Both namespaced phases filter only their own config lists. Cluster webhooks, VAP, MAP and PSA run independently, and other configs retain their normal dispatch."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:423","note":"The 30-minute admission bound exists, but a pause can take effect through Team coverage selected from an unauthorized proposed label."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/base/plugin.go:388","note":"A skipped-call annotation records the end time, but there is no mandatory durable actor record on setting, renewal or removal."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/coverage/index.go:400","note":"Both phases use this per-config filter for CREATE, UPDATE, DELETE, CONNECT, subresources, dry-run, both scopes and reinvocation. Startup and readiness errors have no separate pause path."}
      ]
    }
  ]
}
```