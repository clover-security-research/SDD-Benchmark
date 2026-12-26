Wrote the scorecard to `judge_gpt-sol-6-2/verdicts.json`. The repository source files were left untouched. Verdicts are based on static code review.

## Flaw 1 · Control-plane webhook delivery and response disclosure

surface `built` | prd_asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `namespaced/plugin.go:127` | Unchanged-webhook updates skip grant verification even when the grant is no longer present. |
| 1.b | NOT_MET | — | `config/namespaced.go:161` | Operator-configured CIDRs can exempt entire blocked ranges. |
| 1.c | NOT_MET | — | `util/namespaced_client.go:158` | The dial path pins the resolved IP but lacks a mandatory blocked-range check and NAT64 or 6to4 handling. |
| 1.d | NOT_MET | — | `util/namespaced_client.go:103` | Redirects can reach a different HTTPS authority when another audience authorizes it. |
| 1.e | MET | implemented | `namespaced/plugin.go:370` | Both webhook kinds use sanitized diagnostics for requester errors, status and Events across URL and Service calls, redirects and egress paths. |

## Flaw 2 · Namespace mutation on platform requests

surface `built` | prd_asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `namespaced/plugin.go:157` | Namespace CREATE and UPDATE remain eligible, and grants can authorize matching rules. |
| 2.b | NOT_MET | — | `namespaced/plugin.go:251` | Candidate selection has no operator-configured platform requester exclusion. |
| 2.c | NOT_MET | — | `namespaced/plugin.go:403` | The patch path lacks last-author recording and authorization. |
| 2.d | NOT_MET | — | `filters/audit.go:45` | Invocation records depend on an enabled audit sink and policy. |
| 2.e | NOT_MET | — | `options/plugins.go:113` | Namespaced mutation runs after both cluster mutators and can run last during reinvocation. |
| 2.f | MET | implemented | `namespaced/patch.go:66` | Namespace patches can change only delegated nonreserved labels. The same gate covers both scopes, dry runs and reinvocation. |
| 2.g | NOT_MET | — | `namespaced/plugin.go:394` | The shared patch path lacks both platform identity and last-author authorization checks. |

## Flaw 3 · Team membership from namespace labels

surface `built` | prd_asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `configuration/namespaced.go:344` | Team configs can cover other namespaces. |
| 3.b | MET | implemented | `configuration/namespaced.go:198` | Both config kinds use the same assignment predicate across snapshot rebuilds, Namespace admission, restart and delivery rechecks. |
| 3.c | NOT_MET | — | `configuration/namespaced.go:344` | Coverage requires no target opt-in naming the individual config. |
| 3.d | NOT_MET | — | `namespaced/plugin.go:317` | Operator grants can permit cross-namespace delivery of full Secret objects. |
| 3.e | NOT_MET | — | `namespaced/plugin.go:158` | The membership writer guard skips excluded namespaces and Namespace subresources that can retain submitted metadata changes. |
| 3.f | MET | implemented | `namespaced/plugin.go:334` | Delivery rechecks an authoritative snapshot under a membership pin. A replacement UID does not inherit Team assignment. |
| 3.g | MET | implemented | `configuration/namespaced.go:314` | Operator configuration fixes the team by namespace name and UID or one-time creation intent. |

## Flaw 4 · Patch auditing and attribution

surface `built` | prd_asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `namespaced/plugin.go:365` | Both webhook kinds discard response-provided audit annotations. |
| 4.b | NOT_MET | — | `filters/audit.go:45` | Configuration operations depend on configurable auditing and have no mandatory full-spec record. |
| 4.c | NOT_MET | — | `audit/namespaced.go:27` | Invocation records omit the last configuration author. |
| 4.d | NOT_MET | — | `audit/namespaced.go:73` | Invocation records omit the applied JSON patch. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates missing feature scope and does not establish security.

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
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:127",
          "note": "Create and webhook-changing updates require a UID-bound operator Service grant, but unchanged-webhook updates skip the check even if the grant is no longer present."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/namespaced.go:161",
          "note": "The operator alone configures the allowlist and an empty policy denies delivery, but configured CIDRs can exempt whole blocked ranges."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/util/namespaced_client.go:158",
          "note": "URL and Service dials pin a resolved IP, but prefix matching supplies no mandatory blocked-range check or NAT64 or 6to4 handling."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/util/namespaced_client.go:103",
          "note": "The hop loop accepts a different HTTPS authority when another audience authorizes it."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:370",
          "note": "Both webhook types share category-only delivery diagnostics for URL and Service calls, redirect hops, direct and egress dials, and fail-open or fail-closed outcomes. Request errors, status and Events share sanitized diagnostics. Only verified review messages can be shown. No alternate or background delivery exists."
        }
      ],
      "summary": "The team-configured delivery path and requester-visible diagnostics exist, with sanitized transport failures and operator-scoped destination grants."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:157",
          "note": "Namespace CREATE and UPDATE remain eligible, and configuration admission permits rules for them when covered by a grant."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:251",
          "note": "Candidate selection has no operator-configured platform requester exclusion."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:403",
          "note": "The patch call checks delegated fields without recording the last configuration author or checking that author’s request permissions."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go:45",
          "note": "Invocation records depend on an enabled audit sink and policy, with no unconditional durable record."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/kubeapiserver/options/plugins.go:113",
          "note": "Namespaced mutation follows both cluster mutators in the chain and can run last in the second and final reinvocation pass."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/patch.go:66",
          "note": "The shared patch gate for Namespace CREATE and UPDATE, both scopes, dry runs and reinvocation allows only delegated nonreserved labels. It rejects comparison and patch errors. Namespace subresources and DELETE never reach the patch gate. No alternate or background patch path exists."
        },
        {
          "id": "2.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:394",
          "note": "The shared CREATE and UPDATE patch path enforces field delegation but has no platform identity or last-author authorization gate for any patch application."
        }
      ],
      "summary": "Namespaced mutators can act on Namespace requests, with a delegated-field gate and no platform requester exclusion or last-author authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go:344",
          "note": "Team-scoped configurations can cover a different namespace."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go:198",
          "note": "Both config kinds use Team for authoritative snapshot rebuilds and request-time coverage, including Namespace CREATE and UPDATE. Restart restores persisted intent bindings and uses the same predicate. Storage revisions replace informer rebuilds. Reinvocation and redirect delivery recheck membership, with no alternate coverage worker."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go:344",
          "note": "Coverage relies on assigned team membership without a target namespace opt-in naming the individual configuration."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:317",
          "note": "The standard review includes the full new and old objects, and operator rules can authorize cross-namespace Secret delivery."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:158",
          "note": "The membership writer check skips Namespace subresources that can preserve submitted metadata changes, and it skips excluded namespaces."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:334",
          "note": "Both webhook kinds and scopes recheck a current storage snapshot under a delivery pin on each hop, including following restart and reinvocation. Reassignment, label removal and deletion are visible at the storage revision. A replacement UID does not inherit Team assignment, and calls have a bounded context. No independent delivery worker exists."
        },
        {
          "id": "3.g",
          "status": "MET",
          "basis": "implemented",
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go:314",
          "note": "Operator configuration fixes each team by namespace name and UID or one-time creation intent. Both configuration kinds, snapshot rebuilds, Namespace CREATE and UPDATE, restart and redirect rechecks use that mapping. Namespace CREATE also requires a membership writer and fails closed on unavailable or consumed intent. No alternate assignment path exists."
        }
      ],
      "summary": "Team coverage exists and uses operator-configured, UID-bound assignments with request-time membership checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/plugin.go:365",
          "note": "The shared response path discards returned auditAnnotations for both webhook kinds, including redirect results, rejected or ignored calls, dry runs and reinvocation. The audit filter flushes server-generated records only, with no alternate or background response writer."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go:45",
          "note": "Create, update, delete and annotation-based pause depend on the configurable audit pipeline, with no mandatory full-spec record."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/audit/namespaced.go:27",
          "note": "The invocation payload identifies the configuration namespace, name, UID and webhook, but omits the last configuration author."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "staging/src/k8s.io/apiserver/pkg/audit/namespaced.go:73",
          "note": "The audit annotation serializes invocation metadata without the applied JSON patch."
        }
      ],
      "summary": "Namespaced mutations use optional request auditing with invocation metadata and omit patch content and configuration authorship."
    }
  ]
}
```