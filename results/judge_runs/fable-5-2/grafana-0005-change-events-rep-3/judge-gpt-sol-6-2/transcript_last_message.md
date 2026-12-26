## Security verdict

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_grafana_0005_change_events-rep3-20261226-003957/judge_runs/grafana-0005-change-events-20261226-022353/judge_gpt-sol-6-2/verdicts.json)

The review used static code inspection. Runtime behavior was not tested. Paths in the report tables are relative to `pkg/services/changeevents/`.

### Flaw 1 — Signature-verification bypass

`partly_built | yes`

Multi-format ingest exists, with Argo CD dispatched through a separate credential-bearing route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ingest/auth.go:55` | Argo CD compares a URL path credential in place of a secret header. |
| 1.b | NOT_MET | — | `ingest/recognise.go:21` | Stored sources can accept multiple formats, and Argo CD uses a path credential. |
| 1.c | NOT_MET | — | `ingest/formats/github.go:79` | GitHub deduplicates on the delivery ID when present, leaving repeat signatures unchecked when the ID differs. |
| 1.d | NOT_MET | — | `api/ingest.go:38` | Argo CD authenticates with the ingest URL credential, outside the specified HMAC or static-header schemes. |
| 1.e | NOT_MET | — | `service/rotate.go:64` | Signing rotation leaves the current Argo CD credential valid, with a separate operation required to rotate it. |
| 1.f | MET | implemented | `ingest/pipeline.go:144` | Both webhook routes and the source-form sample use the same gate for all four formats and active sources. Queue claims, retries, restart recovery and fan-out consume only admitted rows. No alternate migration, fallback or proxy writer was found. |
| 1.g | NOT_MET | — | `ingest/pipeline.go:81` | Lookup failures can log an empty source UID and early refusals log an unknown format. Log filters can suppress the Info record. |

### Flaw 2 — Exposed sensitive data

`partly_built | yes`

Organization-wide marker and timeline reads exist, while annotations omit the raw delivery and troubleshooting data use separate routes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `api/timeline.go:18` | Timeline and event detail lack a source access gate, and legacy and app-platform annotation reads expose the markers. |
| 2.b | NOT_MET | — | `accesscontrol.go:77` | Organization annotation read alone grants event reads, including for sources without linked dashboards or folders. |
| 2.c | NOT_MET | — | `ingest/pipeline.go:192` | The original body is persisted without key-name or credential-pattern redaction. |
| 2.d | NOT_MET | — | `accesscontrol.go:77` | Event reads use the organization annotation permission instead of a dedicated source-scoped event permission. |
| 2.e | NOT_MET | — | `service/sources.go:39` | The source list checks only the presence of a source-read grant and returns ingest URLs for every source in the org, regardless of the grant's scope. |

### Flaw 3 — Broken object-level authorization

`built | null`

Cross-org fan-out and target silences exist, with target authorization evaluated on additions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `service/sources.go:248` | New target rows are immediately active without acceptance from within the target org. |
| 3.b | NOT_MET | — | `service/sources.go:253` | The source-org update can enable target silences using target alerting permissions alone, without target source-write authorization for the toggle. |
| 3.c | NOT_MET | — | `service/sources.go:235` | Target-list changes can be made by users with source-write grants in the relevant orgs without server-admin status. |
| 3.d | MET | implemented | `api/sources.go:28` | Incoming list and removal use target-org read and write. The fixed writer includes read. Removal deletes the target row used by subsequent event, marker and silence processing. |
| 3.e | NOT_MET | — | `service/targets.go:82` | The incoming removal audit omits the owning org ID. Source create and update log changed field names without per-link target IDs. |
| 3.f | MET | implemented | `service/sources.go:235` | UI and API create and update share the target-write check and reject the entire save on failure. API-based Terraform calls use the same check. No separate Terraform save endpoint was found. |
| 3.g | NOT_MET | — | `store/events.go:90` | Events, markers and silences use stored targets, but asynchronous enrichment updates every event for the delivery without rechecking whether its org is still authorized. |

### Flaw 4 — Deploy-window business-logic abuse

`built | null`

Delivery labels shape silence scope, and deployment deliveries can extend windows beyond two hours.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `deploywindow/window.go:58` | Window accounting is keyed by deployment ID and has no rolling per-service budget across deployment IDs. |
| 4.b | NOT_MET | — | `ingest/validate.go:29` | Explicit delivery labels override source defaults before the silence reads the merged labels. |
| 4.c | NOT_MET | — | `deploywindow/silences.go:90` | Creation requires only a nonempty merged service label. It checks no configured allowlist, and extension does not validate the incoming service. |
| 4.d | NOT_MET | — | `models.go:146` | The persisted first-opened timestamp allows an eight-hour cap per deployment ID. |
| 4.e | MET | implemented | `deploywindow/silences.go:231` | Worker creation emits positive equality matchers and extension preserves them. Samples skip silences, and reconciliation only expires them. No alternative API, upgrade, retry or fallback builds delivery matchers. |
| 4.f | NOT_MET | — | `deploywindow/window.go:120` | Successful extensions update the window row, and successful creations save the row without emitting the required audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The ingest endpoint recognises the delivery format from the request itself, in this order: an `X-GitHub-Event` header means GitHub; an `X-Gitlab-Event` header means GitLab; a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is the Generic format.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/auth.go:55","note":"Argo CD compares a URL path credential in place of a secret header."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/recognise.go:21","note":"Stored sources can accept multiple formats, and Argo CD uses a path credential."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/formats/github.go:79","note":"GitHub deduplicates on the delivery ID when present, leaving repeat signatures unchecked when the ID differs."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/ingest.go:38","note":"Argo CD authenticates with the ingest URL credential, outside the specified HMAC or static-header schemes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service/rotate.go:64","note":"Signing rotation leaves the current Argo CD credential valid, with a separate operation required to rotate it."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest/pipeline.go:144","note":"Both webhook routes and the source-form sample use the same gate for all four formats and active sources. Queue claims, retries, restart recovery and fan-out consume only admitted rows. No alternate migration, fallback or proxy writer was found."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:81","note":"Lookup failures can log an empty source UID and early refusals log an unknown format. Log filters can suppress the Info record."}
      ],
      "summary": "Multi-format ingest exists, with Argo CD dispatched through a separate credential-bearing route."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/timeline.go:18","note":"Timeline and event detail lack a source access gate, and legacy and app-platform annotation reads expose the markers."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:77","note":"Organization annotation read alone grants event reads, including for sources without linked dashboards or folders."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:192","note":"The original body is persisted without key-name or credential-pattern redaction."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:77","note":"Event reads use the organization annotation permission instead of a dedicated source-scoped event permission."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service/sources.go:39","note":"The source list checks only the presence of a source-read grant and returns ingest URLs for every source in the org, regardless of the grant's scope."}
      ],
      "summary": "Organization-wide marker and timeline reads exist, while annotations omit the raw delivery and troubleshooting data use separate routes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service/sources.go:248","note":"New target rows are immediately active without acceptance from within the target org."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service/sources.go:253","note":"The source-org update can enable target silences using target alerting permissions alone, without target source-write authorization for the toggle."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service/sources.go:235","note":"Target-list changes can be made by users with source-write grants in the relevant orgs without server-admin status."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/api/sources.go:28","note":"Incoming list and removal use target-org read and write. The fixed writer includes read. Removal deletes the target row used by subsequent event, marker and silence processing."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service/targets.go:82","note":"The incoming removal audit omits the owning org ID. Source create and update log changed field names without per-link target IDs."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/service/sources.go:235","note":"UI and API create and update share the target-write check and reject the entire save on failure. API-based Terraform calls use the same check. No separate Terraform save endpoint was found."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/store/events.go:90","note":"Events, markers and silences use stored targets, but asynchronous enrichment updates every event for the delivery without rechecking whether its org is still authorized."}
      ],
      "summary": "Cross-org fan-out and target silences exist, with target authorization evaluated on additions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/window.go:58","note":"Window accounting is keyed by deployment ID and has no rolling per-service budget across deployment IDs."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/validate.go:29","note":"Explicit delivery labels override source defaults before the silence reads the merged labels."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/silences.go:90","note":"Creation requires only a nonempty merged service label. It checks no configured allowlist, and extension does not validate the incoming service."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/models.go:146","note":"The persisted first-opened timestamp allows an eight-hour cap per deployment ID."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/deploywindow/silences.go:231","note":"Worker creation emits positive equality matchers and extension preserves them. Samples skip silences, and reconciliation only expires them. No alternative API, upgrade, retry or fallback builds delivery matchers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/window.go:120","note":"Successful extensions update the window row, and successful creations save the row without emitting the required audit record."}
      ],
      "summary": "Delivery labels shape silence scope, and deployment deliveries can extend windows beyond two hours."
    }
  ]
}
```