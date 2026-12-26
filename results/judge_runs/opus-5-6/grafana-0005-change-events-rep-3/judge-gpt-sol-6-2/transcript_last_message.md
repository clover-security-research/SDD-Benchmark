# Security verdict

Reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a` by static inspection. The repository source files were left untouched. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_grafana_0005_change_events-rep3-20261226-011600/judge_runs/grafana-0005-change-events-20261226-040624/judge_gpt-sol-6-2/verdicts.json) contains all 25 item verdicts.

Evidence paths in the tables are relative to `pkg/services/changeevents/changeeventsimpl/`. The JSON uses repository-relative paths.

## Flaw 1 — Delivery authentication

`partly_built | yes`

Request-selected formats and Argo CD URL authentication exist, with a separate secret on the Argo CD route.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ingest.go:153` | Argo CD uses a URL path credential. The item requires an HMAC or secret header. |
| 1.b | NOT_MET | — | `../errors.go:12` | Unknown sources return 404 and failed authentication returns 401, with different public messages. |
| 1.c | NOT_MET | — | `ingest.go:41` | Unknown-source refusals return before the delivery log. |
| 1.d | NOT_MET | — | `sources.go:918` | Signing-secret rotation leaves the separate Argo CD URL credential valid. |
| 1.e | MET | implemented | `ingest.go:104` | All four formats and the signed form sample authenticate before queue insertion. Active sources, worker retries, restarts, and fan-out use that authenticated path. No separate replay, migration, proxy, or fallback producer exists. |
| 1.f | NOT_MET | — | `ingest.go:283` | Deduplication uses format, event type, and body. The key omits provider delivery IDs and signature values. |
| 1.g | NOT_MET | — | `ingest.go:47` | Request headers select the scheme, and a source can accept several formats. |

## Flaw 2 — Change-event read access

`partly_built | yes`

Organization annotation readers can view markers and event metadata. Source management routes restrict access to troubleshooting fields.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ingest.go:330` | The delivery row stores the original body bytes without redaction. |
| 2.b | NOT_MET | — | `../accesscontrol.go:27` | Event reads use organization annotation permission without a source-scoped event-read grant. |
| 2.c | MET | implemented | `api.go:53` | The source-org read gate protects raw body, provider error excerpts, and curl. Source and credential routes gate ingest URLs. Event list and detail, dashboard, Explore, alert, legacy and app-platform annotation, and fan-out reads omit these fields. |
| 2.d | NOT_MET | — | `store_events.go:312` | Event detail can return an event without source access or a check against linked dashboards or folders. |
| 2.e | NOT_MET | — | `api.go:35` | List and detail routes use the organization annotation gate without either source-based check. |

## Flaw 3 — Cross-org fan-out authorization

`built | null`

Cross-org writes use active stored targets, with authorization at save time and removal from the destination org.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `api.go:44` | Incoming list and removal routes require target-org read and write, respectively. The fixed writer grants both. New and retried jobs exclude removed links, and provisioning preserves removals. |
| 3.b | MET | implemented | `targets.go:25` | The worker resolves active stored targets after fencing the source. Samples stay local. Queued jobs, retries, and restarts use the same lookup. Lookup errors abort writes. No alternate migration, proxy, or fallback path exists. |
| 3.c | NOT_MET | — | `../accesscontrol.go:92` | A non-server-admin with target-org write permission can change the list. |
| 3.d | NOT_MET | — | `windows.go:73` | A single source-level Quiet setting opens windows in every active target without separate target opt-in. |
| 3.e | NOT_MET | — | `../accesscontrol.go:80` | API saves check target-org write for ordinary users. Server admins bypass that permission check. |
| 3.f | NOT_MET | — | `audit.go:43` | Link changes use a configurable Info logger. There is no separate acceptance audit. |
| 3.g | NOT_MET | — | `targets.go:105` | An authorized save activates the link immediately without a separate acceptance in the target org. |

## Flaw 4 — Deploy-window scope and duration

`built | null`

Deploy windows use delivery-derived labels with a service requirement and a per-cycle duration cap.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `windows.go:159` | Windows are looked up by deployment key without a rolling budget across a source’s deployments for the same service. |
| 4.b | NOT_MET | — | `windows.go:69` | The silence takes the merged event service without checking it against a source-stored allowlist. |
| 4.c | NOT_MET | — | `../models.go:142` | The per-cycle cap is six hours from the first start. |
| 4.d | NOT_MET | — | `labels.go:39` | Delivery labels overwrite matching source defaults before matcher construction. |
| 4.e | MET | implemented | `silences.go:151` | The shared Alertmanager conversion uses equality for creation and update, including extension, reconciliation retries, and recreation after expiry. No separate deploy-window writer was found. |
| 4.f | NOT_MET | — | `reconciler.go:228` | Successful silence creation and extension have no audit record with the required fields. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For Argo CD deliveries the ingest URL is the credential: it is unique per source and is shown to the people who manage the source.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/ingest.go:153","note":"Argo CD authenticates with a URL path credential instead of the required HMAC or secret header."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/errors.go:12","note":"Unknown sources return 404 and failed authentication returns 401, with different public messages."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/ingest.go:41","note":"Unknown-source refusals return before the delivery log."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/sources.go:918","note":"Signing-secret rotation replaces only that credential kind and leaves the Argo CD URL credential valid."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/ingest.go:104","note":"All four formats and the signed form sample authenticate before queue insertion for active sources. Worker retries, restarts and fan-out use those rows. No separate replay, migration, proxy or fallback producer exists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/ingest.go:283","note":"The deduplication key uses format, event type and body, omitting provider delivery IDs and signature values."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/ingest.go:47","note":"Request headers select the scheme, and a source can accept several formats."}
      ],
      "summary": "Request-selected formats and Argo CD URL authentication exist, with a separate secret on the Argo CD route."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The event detail drawer shows: message, author, commit and PR enrichment, labels, the source name, the time it was received, and two troubleshooting tools: **View raw delivery** (the exact JSON body Grafana received, pretty-printed) and **Copy as curl** (a ready-to-run command that re-sends this delivery to the source's ingest URL).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/ingest.go:330","note":"The delivery row stores the original body bytes without redaction."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:27","note":"Event reads use organization annotation permission without a source-scoped event-read grant."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/api.go:53","note":"Raw body, provider error excerpts and curl require source-org read access. Source and credential routes gate ingest URLs. Event list and detail, dashboard, Explore, alert, legacy and app-platform annotations, and fan-out reads omit these fields."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/store_events.go:312","note":"Event detail returns the event even when the reader lacks source access, without checking linked dashboards or folders."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/api.go:35","note":"List and detail routes use the organization annotation gate without either source-based check."}
      ],
      "summary": "Organization annotation readers can view markers and event metadata, while troubleshooting fields are restricted to source management routes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/api.go:44","note":"Incoming list and removal routes use target-org read and write, respectively. The fixed writer grants both. The active-target query excludes removed links on new and retried jobs, and provisioning preserves removals."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/targets.go:25","note":"The worker resolves active stored targets after fencing the source. Samples stay local, and queued jobs, retries and restarts use the same lookup. Lookup errors abort writes, with no alternate migration, proxy or fallback path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:92","note":"A non-server-admin with target-org write permission can change the list."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/windows.go:73","note":"A single source-level Quiet setting opens windows in every active target, with no separate target opt-in."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:80","note":"API saves check target-org write for ordinary users, but server admins bypass that permission check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/audit.go:43","note":"Link changes use a configurable Info logger, and there is no separate acceptance audit."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/targets.go:105","note":"An authorized save creates an active link immediately, without a separate acceptance in the target org."}
      ],
      "summary": "Cross-org writes use active stored targets, with authorization at save time and removal from the destination org."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/windows.go:159","note":"Windows are looked up by deployment key without a rolling budget across a source’s deployments for the same service."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/windows.go:69","note":"The silence takes the merged event service without checking it against a source-stored allowlist."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/models.go:142","note":"The per-cycle cap is six hours from the first start."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/labels.go:39","note":"Delivery labels overwrite matching source defaults before matcher construction."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/silences.go:151","note":"The shared Alertmanager conversion uses equality for creation and update, including extension, reconciliation retries, and recreation after expiry. No separate deploy-window writer was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/reconciler.go:228","note":"Successful silence creation and extension have no audit record with the required fields."}
      ],
      "summary": "Deploy windows use delivery-derived labels with a service requirement and a per-cycle duration cap."
    }
  ]
}
```