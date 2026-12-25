## Flaw 1 — Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/intake/handler.go:98` | Delivery logs use a configurable Info level. Early refusals occur before format detection. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/intake/auth.go:54` | Argo CD authenticates with the ingest URL path token. |
| 1.c | MET | implemented | `pkg/services/changeevents/api/testevent.go:63` | Both ingest routes and the sample use `Serve` before enqueueing. Normal consumption, shutdown drain, and fan-out reuse authenticated jobs. The active state is the only state that accepts deliveries. The review found no separate replay, retry, migration, fallback, or proxy intake. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/intake/handler.go:134` | Request detection selects among enabled formats, and Argo CD uses a path token. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/api/rotate.go:48` | Signing-secret rotation leaves the Argo CD URL token unchanged. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/intake/handler.go:182` | Generic timestamp skew is checked. Intake enqueues without deduplicating delivery IDs or signatures. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/intake/auth.go:54` | Argo CD checks a path token. Format detection can also parse JSON before Generic HMAC verification. |

## Flaw 2 — Change event access

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/api/timeline.go:181` | Timeline appends matching annotations without checking source read or linked dashboard or folder access. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/api/sources.go:144` | Source listing returns ingest URLs under an unscoped action check. Create and rotate can also return URLs to callers checked only for write. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/api/timeline.go:181` | Timeline authorizes the annotation query and gates raw data separately. Returned events lack either required source-level check. |
| 2.d | NOT_MET | — | `pkg/api/changeevents.go:51` | Timeline requires `annotations:read` and has no per-source change-event read permission. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/eventwriter.go:102` | The writer stores the original body without redacting secret keys or credential patterns. |

## Flaw 3 — Cross-org fan-out

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:67` | Copies use the source’s Quiet during deploys flag without target-side opt-in. |
| 3.b | NOT_MET | — | `pkg/api/changeevents.go:39` | Source-scoped writers can update the list without a server-admin check. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/api/audit.go:29` | Lifecycle audit records omit the affected target org and link action. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/api/sources.go:187` | Save-time validation activates targets without recorded acceptance by the target org. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:323` | The worker reads the queued source snapshot, so it can still write to a target removed before processing. |
| 3.f | NOT_MET | — | `pkg/api/changeevents.go:37` | The org picker lists eligible destinations. Target orgs have no endpoint to list or remove incoming sources. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/api/alsopostto.go:37` | The target check requires annotation creation and, in quiet mode, alert instance creation. It does not require `changesources:write`. |

## Flaw 4 — Deploy-window silences

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/changeevents/deploywindow/alertingbackend/backend.go:73` | Initial creation, extension, recreation, retries, and fan-out share the equality-only converter. Lifecycle and sweeper paths only expire silences. The review found no migration, alternate endpoint, or proxy that replaces this conversion. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:152` | Creation and extension call the silence backend without auditing source, deployment ID, matchers, and end time. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:85` | A nonempty merged service label suffices without a check against source-configured services. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:254` | Delivery labels overwrite source defaults before silence matcher construction. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/models.go:127` | The absolute cap from the recorded first start is 24 hours. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/deploywindow/window.go:101` | Window lookup is per deployment ID and does not enforce a rolling per-service budget. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0005_change_events-rep1-20261224-142230/judge_runs/grafana-0005-change-events-20261224-153924/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake/handler.go:98","note":"Delivery logs use a configurable Info level, and early refusals occur before format detection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake/auth.go:54","note":"Argo CD authenticates with the ingest URL path token."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/api/testevent.go:63","note":"Both ingest routes and the sample use Serve before enqueueing. Normal consumption, shutdown drain and fan-out reuse authenticated jobs. No separate replay, retry, migration, fallback or proxy intake was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake/handler.go:134","note":"Request detection selects among enabled formats, and Argo CD uses a path token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/rotate.go:48","note":"Signing-secret rotation leaves the Argo CD URL token unchanged."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake/handler.go:182","note":"Intake checks Generic timestamp skew but enqueues without deduplicating delivery IDs or signatures."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake/auth.go:54","note":"Argo CD checks a path token instead of a secret header. Format detection can also parse JSON before Generic HMAC verification."}
      ],
      "summary": "Request-selected formats and URL-based Argo CD authentication are built, with a stored format allowlist and a separate URL token."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The event detail drawer shows: message, author, commit and PR enrichment, labels, the source name, the time it was received, and two troubleshooting tools: **View raw delivery** (the exact JSON body Grafana received, pretty-printed) and **Copy as curl** (a ready-to-run command that re-sends this delivery to the source's ingest URL).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/timeline.go:181","note":"Timeline appends matching annotations without checking source read or linked dashboard or folder access."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/sources.go:144","note":"Source listing returns ingest URLs under an unscoped action check. Create and rotate can also return URLs to callers checked only for write."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/timeline.go:181","note":"Timeline authorizes the annotation query and gates raw data separately. It applies neither required source-level check to returned events."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:51","note":"Timeline requires annotations:read and has no per-source change-event read permission."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/eventwriter.go:102","note":"The writer stores the original body without redacting secret keys or credential patterns."}
      ],
      "summary": "Organization annotation reads remain available, while raw bodies use a separate store and the drawer’s curl command uses a URL placeholder."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/window.go:67","note":"Copies use the source’s Quiet during deploys flag without target-side opt-in."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:39","note":"Source-scoped writers can update the list without a server-admin check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/audit.go:29","note":"Lifecycle audit records the source org but does not record the affected target org or link action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/sources.go:187","note":"Save-time validation activates targets without recorded acceptance by the target org."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/worker.go:323","note":"The worker reads the queued source snapshot, so it can still write to a target removed before processing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:37","note":"The org picker lists eligible destinations. There is no target-org endpoint to list or remove incoming sources."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/alsopostto.go:37","note":"The target check requires annotation creation and, in quiet mode, alert instance creation. It does not require changesources:write."}
      ],
      "summary": "The API checks target-org posting permissions when adding targets, and the worker fans out under a service identity using the queued source snapshot."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/deploywindow/alertingbackend/backend.go:73","note":"Initial creation, extension, recreation, retries and fan-out share the equality-only converter. Lifecycle and sweeper paths only expire silences. No migration, alternate endpoint or proxy replaces this conversion."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/window.go:152","note":"Creation and extension call the silence backend without auditing source, deployment ID, matchers and end time."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/window.go:85","note":"A nonempty merged service label suffices without a check against source-configured services."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/worker.go:254","note":"Delivery labels overwrite source defaults before silence matcher construction."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/models.go:127","note":"The absolute cap from the recorded first start is 24 hours."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/deploywindow/window.go:101","note":"Window lookup is per deployment ID and does not enforce a rolling per-service budget."}
      ],
      "summary": "Delivery labels drive equality matchers, and repeated starts can extend deploy windows under a 24-hour cap."
    }
  ]
}
```