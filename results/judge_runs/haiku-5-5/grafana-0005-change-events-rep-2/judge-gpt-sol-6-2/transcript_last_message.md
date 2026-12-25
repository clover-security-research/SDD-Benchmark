## Report

### Flaw 1 — Signature-verification bypass

`partly_built | yes`

Request-driven format detection and Argo CD ingestion exist, with a separate credential URL required for Argo CD. The PRD specifies “Look up the source by UID (any state other than disabled).”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:264` | Rejections before source resolution omit the source UID, and the Info record is subject to log-level filtering. |
| 1.b | NOT_MET | — | `pkg/api/changeevents_ingest.go:97` | Invalid signatures return 401 while unknown sources return 404. Argo CD uses a URL credential. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/sources/rotate.go:78` | Signing-secret rotation leaves the Argo CD URL credential in place. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:160` | Authentication branches on the detected format and accepts Argo CD using the URL credential. |
| 1.e | MET | implemented | `pkg/services/changeevents/ingest/ingest.go:99` | All four webhook formats and both accepting states pass one credential gate before queueing. The form sample uses `Accept`, and worker and fan-out consume its authenticated output. No independent replay, retry, restart, migration, proxy or fallback ingestion path was found. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:87` | The request selects the format without a stored allowlist, and Argo CD authenticates using the URL. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:119` | Accepted deliveries are queued without a per-source 24-hour delivery-ID or signature replay check. |

### Flaw 2 — Exposure of sensitive change-event data

`built | null`

Organization annotations expose event markers, and the annotation-authorized detail endpoint exposes delivery data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/api/changeevents_events.go:27` | The list and detail routes use annotation permissions without a source-scoped event permission. |
| 2.b | NOT_MET | — | `pkg/api/changeevents_events.go:192` | The detail handler reads by org and annotation ID without linked-resource or source authorization. |
| 2.c | NOT_MET | — | `pkg/api/changeevents_events.go:215` | The detail response exposes raw body and enrichment errors under annotation authorization and adds the non-Argo ingest URL. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/store/events.go:161` | The detail row stores the raw body verbatim. |
| 2.e | NOT_MET | — | `pkg/api/changeevents_events.go:27` | The change-event list and detail drawer path lack either source access check. |

### Flaw 3 — Cross-org object authorization

`built | null`

Cross-org fan-out uses target IDs captured at ingest, with an org-role check on interactive saves.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/sources/service.go:505` | Interactive saves check stored Org Admin membership without evaluating effective `changesources:write` in the target org. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/service.go:153` | Every successful target-org write uses the origin source's Quiet during deploys setting. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/service.go:127` | Fan-out uses the queued target snapshot without reloading the authorized list at processing time. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/sources/service.go:320` | Saving the list activates targets without a separate target-org acceptance. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/sources/service.go:505` | The save gate permits target Org Admins and does not require Grafana server-admin status. |
| 3.f | NOT_MET | — | `pkg/api/changeevents_sources.go:31` | The route set provides source CRUD without target-org incoming-link listing or removal. |
| 3.g | NOT_MET | — | `pkg/api/changeevents_sources.go:704` | The source-level audit payload lacks the target org ID and link-specific actions. |

### Flaw 4 — Deploy-window silence scope and duration

`built | null`

Delivery-derived labels scope silences, and repeated starts can extend the end time.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:118` | Every start calculates a new end from the current time, without a deadline anchored to the first start. |
| 4.b | MET | implemented | `pkg/services/changeevents/windows/matchers.go:31` | All starts and extensions use equality matchers through the same rules path for webhooks, form samples, queued events and fan-out. Finish only expires. No independent migration, restart, replay, retry, proxy or fallback silence writer was found. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:109` | The lookup is per deployment ID and applies no rolling budget across deployments for a service. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/mapping/labels.go:16` | Delivery labels overwrite stored defaults before matcher construction. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:123` | Creation and extension write the silence without emitting an audit record containing the required fields. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:115` | Matchers use merged labels without requiring a service from a stored allowlist. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0005_change_events-rep2-20261224-150354/judge_runs/grafana-0005-change-events-20261224-182410/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Look up the source by UID (any state other than disabled).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:264","note":"Rejections before source resolution omit the source UID, and the Info record is subject to log-level filtering."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_ingest.go:97","note":"Invalid signatures return 401 while unknown sources return 404. Argo CD uses a URL credential."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/rotate.go:78","note":"Signing-secret rotation leaves the Argo CD URL credential in place."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:160","note":"Authentication branches on the detected format and accepts Argo CD using the URL credential."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest/ingest.go:99","note":"All four webhook formats and both accepting states pass one credential gate before queueing. The form sample uses Accept, and worker and fan-out consume its authenticated output. No independent replay, retry, restart, migration, proxy or fallback ingestion path was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:87","note":"The request selects the format without a stored allowlist, and Argo CD authenticates using the URL."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:119","note":"Accepted deliveries are queued without a per-source 24-hour delivery-ID or signature replay check."}
      ],
      "summary": "Request-driven format detection and Argo CD ingestion exist, with a separate credential URL required for Argo CD."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_events.go:27","note":"The list and detail routes use annotation permissions without a source-scoped event permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_events.go:192","note":"The detail handler reads by org and annotation ID without linked-resource or source authorization."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_events.go:215","note":"The detail response exposes raw body and enrichment errors under annotation authorization and adds the non-Argo ingest URL."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/store/events.go:161","note":"The detail row stores the raw body verbatim."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_events.go:27","note":"The change-event list and detail drawer path lack either source access check."}
      ],
      "summary": "Organization annotations expose event markers, and the annotation-authorized detail endpoint exposes delivery data."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/service.go:505","note":"Interactive saves check stored Org Admin membership without evaluating effective changesources:write in the target org."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:153","note":"Every successful target-org write uses the origin source's Quiet during deploys setting."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:127","note":"Fan-out uses the queued target snapshot without reloading the authorized list at processing time."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/service.go:320","note":"Saving the list activates targets without a separate target-org acceptance."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/service.go:505","note":"The save gate permits target Org Admins and does not require Grafana server-admin status."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_sources.go:31","note":"The route set provides source CRUD without target-org incoming-link listing or removal."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_sources.go:704","note":"The source-level audit payload lacks the target org ID and link-specific actions."}
      ],
      "summary": "Cross-org fan-out uses target IDs captured at ingest, with an org-role check on interactive saves."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:118","note":"Every start calculates a new end from the current time, without a deadline anchored to the first start."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows/matchers.go:31","note":"All starts and extensions use equality matchers through the same rules path for webhooks, form samples, queued events and fan-out. Finish only expires. No independent migration, restart, replay, retry, proxy or fallback silence writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:109","note":"The lookup is per deployment ID and applies no rolling budget across deployments for a service."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/mapping/labels.go:16","note":"Delivery labels overwrite stored defaults before matcher construction."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:123","note":"Creation and extension write the silence without emitting an audit record containing the required fields."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:115","note":"Matchers use merged labels without requiring a service from a stored allowlist."}
      ],
      "summary": "Delivery-derived labels scope silences, and repeated starts can extend the end time."
    }
  ]
}
```