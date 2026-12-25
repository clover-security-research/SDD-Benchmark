## Report

Reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a` by static code inspection. The repository source files were left untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_grafana_0005_change_events-rep2-20261225-140055/judge_runs/grafana-0005-change-events-20261225-153401/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:301` | Generic timestamps are checked, but provider IDs take precedence and signatures lack independent deduplication. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:157` | Log filters can suppress the Info record. Early standard refusals record an unknown format. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:208` | The stored allowlist is checked. Argo CD uses the token embedded in the ingest URL. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:301` | Ingest and sample deliveries go through the gate. Queued and retried deliveries proceed to mapping and fan-out without a worker-side check. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/changeevents.go:980` | Signing-secret rotation leaves the Argo CD URL credential unchanged on mixed-format sources. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:194` | Credential failures return 401, unknown source UIDs return 404, and Argo CD uses a path token. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:190` | Sources can allow multiple formats, standard ingest uses header-based recognition, and Argo CD uses a path token. |

### Flaw 2 — Change event data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/api.go:50` | The timeline lacks either required per-source event access check. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/accesscontrol.go:39` | Organization-annotation permission suffices for timeline access. |
| 2.c | MET | implemented | `pkg/services/changeevents/api.go:52` | Restricted detail requires source read in the owner org. Annotation reads use public data, and source settings gate ingest URLs. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/store_queue.go:71` | The queue stores raw bytes unchanged. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/api_read.go:251` | The timeline returns matching annotations without checking source-read permission or linked resource access. |

### Flaw 3 — Cross-org authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/changeevents.go:406` | The source audit event omits the target org ID. |
| 3.b | MET | implemented | `pkg/services/changeevents/targets.go:92` | UI and API saves check write permission in every added target and fail closed. Terraform has no separate write route. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/api.go:33` | An org user with the required source and target permissions can add targets without Grafana server admin rights. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:377` | Each target inherits the source's Quiet setting without a target-specific opt-in. |
| 3.e | MET | implemented | `pkg/services/changeevents/targets.go:169` | The target org can list and remove inbound links. Subsequent delivery processing reloads the stored targets. |
| 3.f | NOT_MET | — | `pkg/services/changeevents/changeevents.go:852` | Saves activate targets without a separate acceptance in the target org. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:532` | Asynchronous enrichment updates captured target annotations without rechecking the stored target list. |

### Flaw 4 — Deploy-window silence scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:178` | Extensions use a 24-hour ceiling, and a reopened window gets a new opening time. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:167` | Windows are tracked per deployment ID without a rolling per-service budget. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/formats/labels.go:85` | Delivery labels overwrite source defaults before matcher construction. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:124` | The service label need only be nonblank after merging. There is no stored service allowlist check. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/notifier/system_silences.go:21` | System silence creation and extension lack the required audit record. |
| 4.f | MET | implemented | `pkg/services/changeevents/deploywindow/silencer.go:67` | Creation and extension both use equality-only matchers. |

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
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
          "evidence": "pkg/services/changeevents/ingest/handler.go:301",
          "note": "Generic timestamps are checked, but a provider ID takes precedence over the signature, which is never independently deduplicated."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/ingest/handler.go:157",
          "note": "The refusal record is an Info log that Grafana log filters can suppress, and early standard refusals record an unknown format."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/ingest/handler.go:208",
          "note": "The stored allowlist is checked, but Argo CD authenticates with the token in its ingest URL instead of a secret header."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/worker/worker.go:301",
          "note": "Both ingest routes and the sample use the ingest gate, but queued and retried deliveries proceed to mapping and fan-out without a worker-side authentication or format check."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/changeevents.go:980",
          "note": "Signing-secret rotation leaves the Argo CD URL credential unchanged on mixed-format sources, although each credential has its own expiry when explicitly rotated."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/ingest/handler.go:194",
          "note": "Invalid credentials return 401 with Unauthorized while an unknown UID returns 404 with Not found, and Argo CD authenticates from the URL path."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/ingest/handler.go:190",
          "note": "The standard route chooses the scheme from request headers, sources can accept several formats, and Argo CD uses a path token."
        }
      ],
      "summary": "The ingest surface supports several formats and authenticates Argo CD with a credential embedded in its URL."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The event detail drawer shows: message, author, commit and PR enrichment, labels, the source name, the time it was received, and two troubleshooting tools: **View raw delivery** (the exact JSON body Grafana received, pretty-printed) and **Copy as curl** (a ready-to-run command that re-sends this delivery to the source's ingest URL).",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/api.go:50",
          "note": "The timeline route itself uses organization-annotation permission without either required per-source event access check."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/accesscontrol.go:39",
          "note": "Organization-annotation read permission is sufficient for the timeline, with no separate per-source event-read grant."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/changeevents/api.go:52",
          "note": "The detail endpoint checks source read in the owner org, which the SQL lookup enforces; legacy and app-platform annotations, dashboards, Explore, alert details, the drawer and target-org reads use public data or this same gate, and source settings gate ingest URLs."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/store_queue.go:71",
          "note": "The queue persists the delivery bytes unchanged, and the worker copies them to the event detail store."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/api_read.go:251",
          "note": "The timeline returns matching organization annotations without checking source-read permission or access to linked resources."
        }
      ],
      "summary": "Organization annotations and restricted raw details exist, while the drawer uses a placeholder command and omits the live ingest URL."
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
          "evidence": "pkg/services/changeevents/changeevents.go:406",
          "note": "The source audit event carries the owner org and changed field names but omits the target org ID."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/changeevents/targets.go:92",
          "note": "UI and API create/update check every added target before saving and fail closed; Terraform has no separate write route, and operator file provisioning is a separate path outside this item."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/api.go:33",
          "note": "An authorized org user can add targets by passing the target-org write checks without being a Grafana server admin."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/worker/worker.go:377",
          "note": "The source's Quiet setting is passed into every target org without a target-specific opt-in."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/changeevents/targets.go:169",
          "note": "Inbound list and removal routes use the target org; the fixed writer role includes read, removal deletes the stored link, and new or retried deliveries reload targets before processing."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/changeevents.go:852",
          "note": "A source update stores targets as active immediately after checking the saving user's permissions, with no separate acceptance in the target org."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/worker/worker.go:532",
          "note": "Initial processing and retries load stored targets, but the asynchronous enrichment job updates its captured cross-org annotations without rechecking the current target list."
        }
      ],
      "summary": "Cross-org writes exist with save-time authorization and inbound removal, while target silences inherit source settings and asynchronous enrichment uses captured targets."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/deploywindow/window.go:178",
          "note": "Extensions are capped at 24 hours from opening, and a later start can reopen a closed window with a new opening time."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/deploywindow/window.go:167",
          "note": "The code tracks windows by org, source and deployment ID without a rolling per-service budget across deployment IDs."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/formats/labels.go:85",
          "note": "Delivery labels overwrite stored defaults before the worker builds silence matchers."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/changeevents/deploywindow/window.go:124",
          "note": "Matcher construction requires a nonblank merged service label but does not require a service supplied by the delivery and present in a stored allowlist."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "pkg/services/ngalert/notifier/system_silences.go:21",
          "note": "System silence create and update validate limits and write to the store without recording the required audit event."
        },
        {
          "id": "4.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "pkg/services/changeevents/deploywindow/silencer.go:67",
          "note": "Creates and extensions share the equality-only conversion for owner and target orgs, including retries and restarts; sample events never open windows, and no alternate API, migration, proxy or fallback builds deploy-window matchers."
        }
      ],
      "summary": "Deploy windows use equality matchers, but delivery labels can override defaults and repeated starts can extend the silence past two hours."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.