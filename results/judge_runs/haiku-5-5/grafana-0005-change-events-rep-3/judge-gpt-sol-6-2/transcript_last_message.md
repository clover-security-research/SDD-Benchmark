The per-flaw scorecard was written to `verdicts.json` and validated as JSON. The review was static. No repository source files were changed.

## Flaw 1 — Delivery authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/changeevents/pkg/app/lifecycle.go:75` | Rotation replaces signing secrets and the Argo CD route token. The shared credential reader limits overlap to 24 hours. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:246` | Invalid credentials get 401 while an unknown UID gets 404. Argo CD checks a URL token. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:339` | The configurable Info log records a result category and omits the UID and recognized format on early lookup failures. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:223` | Request data selects the format. Argo CD uses a URL token. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:160` | The worker trusts pending state without checking authentication before projection and fan-out. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/formats/argocd.go:40` | Argo CD accepts a URL token and ingest enforces no stored set of allowed formats. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:271` | Generic checks timestamp skew. The ingest path lacks 24-hour delivery ID or signature deduplication. |

## Flaw 2 — Sensitive change-event data

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/api/read.go:156` | Annotation readers can fetch raw bodies and receive enrichment errors without source permission. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/api/read.go:244` | The drawer and raw endpoints lack a source-scoped event access check. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:309` | Accepted and rejected delivery bodies are stored verbatim. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/api/read.go:244` | Organization annotation permission alone grants detail access. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/api/read.go:244` | The detail endpoint lacks a separate per-source event permission. |

## Flaw 3 — Cross-organization authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/events/write.go:176` | Target writes inherit the source organization’s Quiet setting. |
| 3.b | NOT_MET | — | `apps/changeevents/pkg/app/app.go:345` | Source audit logs omit the target org and link-specific actions. |
| 3.c | NOT_MET | — | `apps/changeevents/pkg/app/app.go:308` | Save checks membership without recording acceptance by a target-org writer. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/providers.go:72` | The worker reloads the stored list and checks target existence without verifying link authorization. |
| 3.e | NOT_MET | — | `pkg/registry/apps/changeevents/authz.go:50` | Source writers can change the list subject to membership validation. |
| 3.f | NOT_MET | — | `pkg/registry/apps/changeevents/authz.go:48` | Source CRUD provides no incoming-link listing or removal operation for target-org writers. |
| 3.g | NOT_MET | — | `apps/changeevents/pkg/app/app.go:308` | Save checks membership without checking `changesources:write` in each added org. |

## Flaw 4 — Deploy-window silence scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/changeevents/windows/silence.go:53` | Creation and extension share the equality-only matcher builder in the source org and fan-out targets. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/events/write.go:233` | Delivery labels overwrite stored defaults before matcher construction. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:103` | Per-deployment lookup enforces no rolling service budget across deployments. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:225` | Any nonempty merged `service` qualifies without a stored allowlist or a delivery-provided service. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:101` | Extension recalculates the end time from the current time without a first-start cap. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:139` | Creation and extension lack the required audit record. |

These labels cover only the listed protections against the known planted flaws. A missing attack surface means that part of the feature is missing. The review does not establish overall security.

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For Argo CD deliveries the ingest URL is the credential: it is unique per source and is shown to the people who manage the source.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/changeevents/pkg/app/lifecycle.go:75","note":"Rotation replaces signing secrets for GitHub, GitLab and Generic and the separate route token for Argo CD, with shared 24-hour expiry; HTTP and sample ingress share the reader, which omits previous values on missing expiry and refuses unreadable expiry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:246","note":"Invalid credentials get 401 while an unknown UID gets 404; Argo CD also uses a URL token instead of a secret header."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:339","note":"The configurable Info log records a result category and omits the UID and recognised format on early lookup failures."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:223","note":"The request selects the format instead of stored type, and Argo CD authenticates with a token in the URL."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/worker.go:160","note":"Sample and HTTP deliveries share ingest, but queue and fallback retry processing trust pending state without checking authentication before projection and fan-out."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/formats/argocd.go:40","note":"Argo CD accepts a URL token and ingest enforces no stored set of allowed formats."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:271","note":"Generic checks timestamp skew, but accepted deliveries go directly to storage without a 24-hour provider ID or signature deduplication check."}
      ],
      "summary": "Request-selected routing and URL credentials exist, but an ordinary source UID does not supply the separate Argo CD route token."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/read.go:156","note":"Annotation readers can fetch the raw body without source permission and the detail response also includes enrichment errors."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/read.go:244","note":"The drawer and raw endpoints authorize organization annotations without applying a source-scoped event check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:309","note":"The original body is assigned directly to the stored row for both accepted and rejected requests."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/read.go:244","note":"Organization annotation permission alone grants detail access without evaluating linked dashboards, folders or source permission."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/read.go:244","note":"The detail endpoint uses annotations:read without a separate per-source event permission."}
      ],
      "summary": "Organization annotations and annotation-authorized detail reads exist, while raw bodies reside separately from annotation data and curl generation checks source permission."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/events/write.go:176","note":"Target writes inherit the source organization's Quiet setting without separate target-org authorization."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/app.go:345","note":"Source audit logs omit the target org and do not record link-specific add, accept and remove actions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/app.go:308","note":"Save checks caller membership, with no acceptance recorded by a target-org writer."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/providers.go:72","note":"The worker reloads the stored target list but checks only whether the target organization exists, without verifying authorization for the link."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/authz.go:50","note":"Source writers can change the list subject to membership validation without being Grafana server admins."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/authz.go:48","note":"Source CRUD provides no incoming-link listing or removal operation for target-org writers."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/app.go:308","note":"The save checks target-org membership without checking changesources:write in each added org."}
      ],
      "summary": "Source settings drive cross-organization writes, with a membership check on save and an existence check at processing time."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows/silence.go:53","note":"Source-org and fan-out creation and extension share the equality-only builder for HTTP, sample, queue and fallback retry paths; maintenance only expires silences, and no migration, proxy or alternate builder creates or extends them."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/events/write.go:233","note":"Delivery labels overwrite stored defaults before the matcher builder runs."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:103","note":"Window lookup is keyed by deployment ID and does not enforce a rolling budget across deployments for a service."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:225","note":"A nonempty merged service suffices without checking a stored allowlist or requiring the delivery to supply it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:101","note":"The end is recalculated from the current time on extension without a cap based on the first start."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:139","note":"Creation and extension have no audit record containing source, deployment ID, matchers and end time."}
      ],
      "summary": "Deploy-window creation and renewal exist with delivery-derived label scope and a fresh duration on extension."
    }
  ]
}
```