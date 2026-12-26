## Report

I reviewed the applied patch by static inspection and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_grafana_0005_change_events-rep3-20261225-230632/judge_runs/grafana-0005-change-events-20261226-000356/judge_gpt-sol-6-2/verdicts.json). I validated the JSON syntax. I left the repository source files untouched.

### Flaw 1 — Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/adapters.go:82` | Request metadata selects the format without a stored allowlist. Argo CD uses the URL credential alone. |
| 1.b | MET | implemented | `pkg/services/changeevents/intake.go:90` | All formats, accepted source states and the sample share intake. Publication, retry, restore, fan-out and reconciliation consume admitted records. Replay commands return through intake. No alternate migration or proxy intake was found. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/adapters.go:101` | Argo CD has no header check, the body is inspected before authentication, and signature failure returns 401 while unknown URLs return 404. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/adapters.go:82` | Stored type does not bind the verification scheme, and Argo CD has no static secret header. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/metrics.go:43` | Configurable info logging records a coarse outcome without the rejection reason. Some refusals occur before logging. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/sources.go:203` | Signing rotation leaves the Argo CD URL credential unchanged. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/intake.go:126` | Generic timestamps are bounded. Deduplication uses an optional idempotency key and does not check provider IDs or previously accepted signatures. |

### Flaw 2 — Change event visibility

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/intake.go:122` | Intake encrypts the original body without redacting secret-named keys or credential-shaped values. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/query.go:101` | The timeline authorizes through organization annotations without checking source permissions or access to linked dashboards or folders. |
| 2.c | NOT_MET | — | `pkg/api/changeevents.go:140` | Public event reads use annotation permission. The source management permission is unscoped. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/projection.go:123` | Legacy and app-platform annotation readers can return the marker without either source access check. The timeline uses the same annotation authorization. |
| 2.e | MET | implemented | `pkg/api/changeevents.go:149` | Public list, detail, annotation and target-org paths omit private fields. Drawer debug and replay require source-management read and owner-org lookup. Replay also requires write and credentials. Connection and rotation gate URL disclosure. |

### Flaw 3 — Cross-org authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/grants.go:63` | Grant listing starts in the source's owner org. Target-org writers have no incoming-source inventory. |
| 3.b | NOT_MET | — | `pkg/api/changeevents.go:118` | An org-scoped writer can change targets without server-admin authorization. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/reconcile.go:121` | A claimed silence intent can write after concurrent target removal commits. The worker checks for a stale claim after the write. |
| 3.d | NOT_MET | — | `pkg/api/changeevents.go:108` | Source-side audit records omit destination org IDs, and grant logging is configurable. |
| 3.e | NOT_MET | — | `pkg/services/provisioning/changeevents/provisioner.go:76` | Provisioning can activate a publish grant without acceptance by a writer acting from within the target org. |
| 3.f | NOT_MET | — | `pkg/services/changeevents/sources.go:161` | Save validates target IDs without checking the saving user's write permission in each target. |
| 3.g | MET | implemented | `pkg/services/changeevents/grants.go:19` | Intake and reconciliation require the destination silence grant. Target-org Admins or operator provisioning can set it. A publish-only grant creates annotations only. |

### Flaw 4 — Deploy-window scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/windows.go:27` | A silence can omit the service matcher or use a service outside the source configuration. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/windows.go:35` | Expiry is calculated per deployment without a rolling per-service budget. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/reconcile.go:119` | Create and update do not emit the required audit record. |
| 4.d | MET | implemented | `pkg/services/changeevents/reconcile.go:114` | The sole deploy-window create and update path uses literal equality, including on retry and restart. Sample, recovery, rollback, migration and alternate API paths do not create deploy windows. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/windows.go:35` | Every start recalculates expiry from its receipt time without a first-start cap. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/intake.go:110` | Delivery labels override stored defaults before matcher construction. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/adapters.go:82","note":"Request metadata selects the format without a stored allowlist, and Argo CD uses the URL credential alone."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/intake.go:90","note":"All webhook formats and accepted source states share intake with the sample, and queued publication, retries, restore, fan-out and silence reconciliation consume admitted records only. The replay endpoint generates a command that returns through intake. No alternate migration or proxy intake was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/adapters.go:101","note":"Argo CD has no header check, the body is inspected before authentication, and signature failure returns 401 while unknown URLs return 404."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/adapters.go:82","note":"Stored type does not bind the verification scheme, and Argo CD has no static secret header."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/metrics.go:43","note":"The configurable info log records a coarse outcome without the rejection reason, and some hook refusals occur before the logger."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources.go:203","note":"Signing rotation bounds previous signing keys but leaves the Argo CD URL credential unchanged."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake.go:126","note":"Generic timestamps are bounded, but deduplication uses an optional Idempotency-Key instead of provider IDs or previously accepted signatures."}
      ],
      "summary": "Request-selected formats and URL-authenticated Argo CD intake are present, with a separate opaque URL token."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An event is written as an **organization annotation** (no dashboard ID) so that one event can show on every dashboard that cares about that service, not just one. It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake.go:122","note":"Intake encrypts the original body without redacting secret-named keys or credential-shaped values."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/query.go:101","note":"The timeline checks organization annotation access without checking linked dashboard or folder access or source read permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:140","note":"Public event reads are gated by annotation permission, and the similarly named source management permission is unscoped."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/projection.go:123","note":"Legacy and app-platform annotation readers can return the organization annotation marker without either source access check, and the timeline uses the same annotation authorization."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/api/changeevents.go:149","note":"List and detail, legacy and app-platform annotations, dashboard and Explore queries, alert panel and target-org reads return public data only. Drawer debug and replay require source-management read and owner-org lookup, replay additionally requires write and credentials, and connection and rotation routes gate URL disclosure. Worker, migration and fallback paths add no private response."}
      ],
      "summary": "Organization annotations and Viewer-visible event metadata exist, while raw delivery, diagnostics and the credential-bearing URL use protected endpoints."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/grants.go:63","note":"Grant listing starts from a source in its owner org. There is no incoming-source inventory for target-org writers."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:118","note":"An org-scoped writer can change the target list without server-admin authorization."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/reconcile.go:121","note":"The silence worker can write from a claimed intent after a concurrent target-list removal commits because it releases the source check before the Alertmanager write and only checks for a stale claim afterward."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:108","note":"Source-side additions and removals omit destination org IDs, and the grant audit uses configurable info logging."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/provisioning/changeevents/provisioner.go:76","note":"Provisioning can activate a publish grant without acceptance by a writer acting from within the destination org."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources.go:161","note":"Save validates target IDs but never checks the saving user's write permission in each added org."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/grants.go:19","note":"Intake and reconciliation require a separate destination publish-and-silence grant, defaulting to annotation-only for publish grants without silence. Grant writers are target-org Admins or operator provisioning. Sample, recovery and rollback paths do not open silences."}
      ],
      "summary": "Tenant-configured cross-org fan-out and service-identity writes exist, with destination grants as an additional control."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:27","note":"A window can be created without a service matcher or with a service outside the source's configuration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:35","note":"Expiry is calculated per deployment without a rolling per-service budget."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/reconcile.go:119","note":"The create and update calls emit no required audit record with deployment, matchers and end time."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/reconcile.go:114","note":"The sole create and update sink, including reconciler retries and restarts, uses literal equality for each label value. Samples and recovery do not open windows, rollback only closes them, and migrations and alternate APIs do not create deploy windows."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:35","note":"Every start recomputes expiry from its latest receipt time without a first-start cap."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake.go:110","note":"Delivery labels override stored defaults before matcher construction, which also drops empty and internal values."}
      ],
      "summary": "Deploy events supply matcher values and can renew silence expiry from each new start."
    }
  ]
}
```