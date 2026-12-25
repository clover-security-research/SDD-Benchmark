## Security verdict

Reviewed the applied patch by static code inspection. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0005_change_events-rep1-20261224-150104/judge_runs/grafana-0005-change-events-20261224-164754/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. No repository source files were changed.

### Flaw 1 — Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/ingest/pipeline.go:230` | The request selects the verifier, and Argo CD requires only the UID. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/ingest/pipeline.go:161` | Generic checks five-minute clock skew, but there is no 24-hour replay check for accepted delivery IDs or signatures. |
| 1.c | NOT_MET | — | `pkg/api/changeevents_ingest.go:22` | Body-read failures return without a delivery log. Pipeline delivery messages use a configurable INFO level. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/ingest/pipeline.go:231` | Argo CD keeps accepting the same UID after rotation. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/ingest/pipeline.go:140` | No stored allowlist constrains format detection, and the Argo CD branch requires no source secret. |
| 1.f | NOT_MET | — | `pkg/api/changeevents_ingest.go:36` | Unknown UIDs receive 404 and bad credentials receive 401. Argo CD has no token header check, and Generic detection can parse JSON before verification. |
| 1.g | MET | implemented | `pkg/services/changeevents/ingest/pipeline.go:161` | All four formats, the form sample and every accepting state reach the gate before writes or enqueue. Fan-out and retried or resumed jobs consume accepted events. No independent delivery path was found. |

### Flaw 2 — Change event visibility

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/api/api.go:539` | Source permissions gate explicit ingest URL fields and raw details. The drawer builds curl from those responses. Annotation reads expose summaries and source UIDs. |
| 2.b | NOT_MET | — | `pkg/api/annotations.go:75` | Organization annotation reads return summaries without checking linked dashboards, linked folders or source-read permission. |
| 2.c | NOT_MET | — | `pkg/api/annotations.go:75` | Annotation summaries are readable without a per-source event-read permission. |
| 2.d | NOT_MET | — | `pkg/api/annotations.go:75` | The legacy list returns summaries, including fan-out summaries, without either source access check. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/ingest/pipeline.go:202` | The original body is stored without key-based or credential-pattern redaction. |

### Flaw 3 — Cross-org fan-out

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/jobs/fanout.go:54` | The worker uses the queued org without rechecking the source's current target list. |
| 3.b | NOT_MET | — | `pkg/api/api.go:528` | Target-org users have no route to list and remove incoming links. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/service.go:286` | The saving user's target-org write permission activates the link without a separate acceptance from within that org. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/service.go:423` | Source writers with target-org write permission can change the list without server-admin status. |
| 3.e | MET | implemented | `pkg/services/changeevents/service.go:423` | The UI's POST and PATCH saves verify write permission in each target before persistence and abort on denial or error. No separate Terraform save endpoint was found. |
| 3.f | NOT_MET | — | `pkg/services/changeevents/service.go:413` | Target changes lack a default audit record identifying the actor, source and both orgs. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/jobs/fanout.go:76` | Fan-out queues quiet jobs using the source's Quiet setting without target-org opt-in. |

### Flaw 4 — Deploy-window scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/quiet/service.go:98` | Every start recalculates the end from current worker time, without a cap anchored to the first start. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/quiet/service.go:79` | A nonempty merged service passes without a stored allowlist check or a requirement that the delivery itself supply it. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/quiet/service.go:100` | Window lookup is per deployment ID, with no rolling per-service budget. |
| 4.d | MET | implemented | `pkg/services/changeevents/quiet/silence.go:31` | Primary and fan-out jobs use the same equality-only builder for creation, extension, retries and missing-silence fallback. Expiry only deletes. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/quiet/service.go:130` | Creation and extension lack an unconditional audit record with the required fields. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/ingest/pipeline.go:285` | Delivery labels can replace source defaults before matcher construction. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:230","note":"Request-detected formats select the verifier, and Argo CD requires only the UID."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:161","note":"Generic checks five-minute skew, but accepted provider IDs and signatures are never checked against a 24-hour replay record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_ingest.go:22","note":"Body-read failures return without a delivery log, and the pipeline logs at configurable INFO level."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:231","note":"Rotation expires the previous signing secret for the other formats, while Argo CD continues to accept the same UID."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:140","note":"Format detection is unrestricted by a stored allowlist and the Argo CD branch does not verify a source secret."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents_ingest.go:36","note":"Unknown UIDs return 404 and bad credentials return 401. Argo CD has no token header check, and Generic detection can parse JSON before verification."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest/pipeline.go:161","note":"All four ingest formats, the form sample and every accepting source state go through the same gate before writes or enqueue. Fan-out, retries and restart recovery consume those accepted events. No separate raw-delivery worker, replay route, migration, legacy path, fallback or proxy handler was found."}
      ],
      "summary": "Request-selected Argo CD verification still uses the source UID as the credential."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/api/api.go:539","note":"Org-scoped source reads or writes gate explicit URLs, and source reads gate raw detail and enrichment errors. The drawer uses both responses for curl. Legacy and app-platform annotations, dashboard, Explore, alert and fan-out reads carry summaries only. No alternate detail worker, retry, migration, fallback or proxy response was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/annotations.go:75","note":"Organization annotation reads return summaries without checking the source's linked dashboards, folders or source-read permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/annotations.go:75","note":"Annotation summaries remain readable through annotation permissions without a per-source event-read permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/annotations.go:75","note":"The legacy list returns event summaries without either source access check, including summaries written by fan-out."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:202","note":"The original body is stored directly without key-based or credential-pattern redaction."}
      ],
      "summary": "Viewers can read annotation summaries and source UIDs, while raw details and explicit ingest URL fields use separate permission-gated responses."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs/fanout.go:54","note":"The worker checks org and source existence, then uses the queued org without rechecking current target membership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:528","note":"Management routes list local sources and provide no target-org listing or removal of incoming links."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:286","note":"A saving user's target-org write permission suffices to activate the link without a separate acceptance from within the target org."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:423","note":"Source writers with target-org write permission may change the list without server-admin status."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/service.go:423","note":"UI create and edit use the POST and PATCH API, whose saves check the actor's write permission in every target before persistence and abort on denial or error. No separate Terraform endpoint, worker save, migration, retry, fallback or proxy save exists. Operator file provisioning is outside this item."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:413","note":"Target changes are stored without a default audit record identifying the actor, source and both orgs."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs/fanout.go:76","note":"Fan-out queues quiet jobs from the source's Quiet setting without a target-org opt-in."}
      ],
      "summary": "Cross-org fan-out and silences run under a service identity, with target permission checks at save time but no current-target check at execution."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/service.go:98","note":"The new end is calculated from current worker time for each start, with no cap anchored to the first start."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/service.go:79","note":"A nonempty merged service passes without checking a stored allowlist or requiring the delivery itself to supply the service."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/service.go:100","note":"The worker looks up an open window by deployment ID and has no rolling per-service silence budget."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/quiet/silence.go:31","note":"Primary and fan-out quiet jobs share one builder with equality enabled and regex disabled. Create, extend, missing-silence fallback, retries and restart recovery use it. Expiry only deletes, and no alternate endpoint, migration, legacy builder or proxy path was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/service.go:130","note":"Creation and extension call the silence service without an unconditional audit record containing the required fields."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/pipeline.go:285","note":"Delivery labels can replace source defaults before the quiet worker builds its matchers."}
      ],
      "summary": "Deploy windows accept delivery-selected matcher values and renew from worker time, although each silence uses equality matchers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.