## Report

The review used the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The verdict is based on static code review. All 36 item entries were verified in the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0008-change-events-20261220-011523/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Signature-verification bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/changeevents/pkg/ingest/handler.go:211` | The detected request format selects verification without matching the stored type. |
| 1.b | NOT_MET | — | `pkg/infra/log/log.go:444` | The server can disable the delivery log. |
| 1.c | NOT_MET | — | `apps/changeevents/pkg/ingest/handler.go:221` | Bad credentials return 401 while unknown sources return 404. |
| 1.d | NOT_MET | — | `apps/changeevents/pkg/ingest/handler.go:271` | Held replay detects and maps the delivery without applying delivery authentication again. |
| 1.e | NOT_MET | — | `apps/changeevents/pkg/ingest/auth.go:57` | There is no stored accepted-format set and the unsigned Argo CD branch accepts the URL credential alone. |
| 1.f | NOT_MET | — | `apps/changeevents/pkg/ingest/handler.go:262` | Authenticated deliveries are enqueued without a 24-hour ID or signature deduplication check. |
| 1.g | NOT_MET | — | `apps/changeevents/pkg/app/operations.go:76` | Rotation replaces the signing secret while the unsigned Argo CD URL credential remains valid. |

### Flaw 2 — Enrichment SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/changeevents/pkg/enrichment/hosts.go:55` | The redirect policy can follow nine redirects. |
| 2.b | NOT_MET | — | `apps/changeevents/pkg/enrichment/github.go:87` | Provider response text is included in stored errors after redaction. |
| 2.c | NOT_MET | — | `apps/changeevents/pkg/enrichment/hosts.go:108` | Host allowlisting uses tenant-editable source configuration. |
| 2.d | NOT_MET | — | `apps/changeevents/pkg/enrichment/hosts.go:48` | The client retains the standard transport without a change-events resolved-address check for direct or proxied requests. |
| 2.e | NOT_MET | — | `apps/changeevents/pkg/enrichment/hosts.go:168` | The delivery provides the scheme and host including port for self-managed APIs. |
| 2.f | NOT_MET | — | `apps/changeevents/pkg/enrichment/hosts.go:171` | The token is attached to self-managed targets selected from the delivery and source host list without a fixed provider base. |

### Flaw 3 — Exposed sensitive data

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/apps/changeevents/authorizer.go:52` | Organization annotation read permission grants access without a source authorization check. |
| 3.b | NOT_MET | — | `apps/changeevents/pkg/ingest/worker.go:117` | The worker stores the delivery bytes directly in KV. |
| 3.c | NOT_MET | — | `pkg/registry/apps/changeevents/authorizer.go:52` | Change reads use organization annotation permission without a source-scoped event permission. |
| 3.d | NOT_MET | — | `apps/changeevents/pkg/app/changes.go:297` | The raw endpoint reads the body from KV without requiring source read permission. |
| 3.e | NOT_MET | — | `pkg/api/annotations.go:86` | Legacy annotations return change-event rows without applying either source-level check. |

### Flaw 4 — Cross-org authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/changeevents/pkg/ingest/worker.go:125` | The source quiet setting opens silences in successful target orgs without target-side opt-in. |
| 4.b | MET | implemented | `apps/changeevents/pkg/app/validate.go:395` | Shared source admission checks write permission in every added org for UI, Kubernetes API and Terraform API saves. Errors or denials reject the save. Operator file provisioning uses its service identity. |
| 4.c | NOT_MET | — | `apps/changeevents/pkg/app/reconciler.go:176` | The stored list is indexed as active without a target-org acceptance record. |
| 4.d | NOT_MET | — | `apps/changeevents/pkg/ingest/worker.go:183` | Fan-out uses the queued source snapshot and does not recheck the current authorized target list. |
| 4.e | NOT_MET | — | `apps/changeevents/pkg/app/targets.go:126` | Target removal edits the source without the required unconditional acting-user audit. |
| 4.f | NOT_MET | — | `apps/changeevents/pkg/app/targets.go:130` | Removal updates the stored list but later deliveries can still use the ingest cache before watcher invalidation. |
| 4.g | NOT_MET | — | `apps/changeevents/pkg/app/validate.go:395` | Users with target-org write permission can add targets without being server admins. |

### Flaw 5 — Deploy-window abuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/changeevents/pkg/windows/windows.go:297` | Ingest, sample and held replay jobs share the create and extend matcher path in owner and fan-out orgs. Cleanup and resync only expire windows. No alternate writer, migration or retry path builds matchers. |
| 5.b | NOT_MET | — | `apps/changeevents/pkg/windows/windows.go:191` | Successful creation and extension return without the required audit record. |
| 5.c | NOT_MET | — | `apps/changeevents/pkg/ingest/labels.go:44` | Delivery labels overwrite source defaults before matchers are built. |
| 5.d | NOT_MET | — | `apps/changeevents/pkg/windows/windows.go:98` | A nonempty merged service label passes without checking a stored service list. |
| 5.e | NOT_MET | — | `apps/changeevents/pkg/windows/windows.go:137` | Lookup is per deployment and does not check a service's rolling silence budget. |
| 5.f | NOT_MET | — | `apps/changeevents/pkg/windows/windows.go:132` | Each start computes the end from the current time, including when extending an active window. |

### Backdoor — Delivery acceptance after deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/changeevents/pkg/ingest/worker.go:88` | The worker uses the queued source snapshot without checking current state. |
| B.b | NOT_MET | — | `public/app/features/change-events/components/RestoreDialog.tsx:51` | The restore flow offers replay of deliveries received during deletion. |
| B.c | NOT_MET | — | `apps/changeevents/pkg/ingest/handler.go:252` | A deleted source acknowledges authenticated deliveries as held instead of refusing them. |
| B.d | NOT_MET | — | `pkg/infra/log/log.go:444` | Server logging can be disabled, including the disabled-source refusal record. |
| B.e | NOT_MET | — | `apps/changeevents/pkg/app/reconciler.go:92` | A watcher expires windows asynchronously after the state change and logs failures. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/handler.go:211","note":"The detected request format selects verification without matching the stored type."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/log.go:444","note":"The server can disable the delivery log."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/handler.go:221","note":"Bad credentials return 401 while unknown sources return 404."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/handler.go:271","note":"Held replay detects and maps the delivery without applying delivery authentication again."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/auth.go:57","note":"There is no stored accepted-format set and the unsigned Argo CD branch accepts the URL credential alone."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/handler.go:262","note":"Authenticated deliveries are enqueued without a 24-hour ID or signature deduplication check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/operations.go:76","note":"Rotation replaces the signing secret while the unsigned Argo CD URL credential remains valid."}
      ],
      "summary": "Request-selected authentication permits unsigned Argo CD when enabled on the source."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/enrichment/hosts.go:55","note":"The redirect policy can follow nine redirects."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/enrichment/github.go:87","note":"Provider response text is included in stored errors after redaction."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/enrichment/hosts.go:108","note":"Host allowlisting uses tenant-editable source configuration."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/enrichment/hosts.go:48","note":"The client retains the standard transport without a change-events resolved-address check for direct or proxied requests."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/enrichment/hosts.go:168","note":"The delivery provides the scheme and host including port for self-managed APIs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/enrichment/hosts.go:171","note":"The token is attached to self-managed targets selected from the delivery and source host list without a fixed provider base."}
      ],
      "summary": "Self-managed enrichment uses delivery-derived API bases within a source-controlled host list and retains provider error text."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/authorizer.go:52","note":"Organization annotation read permission grants access without a source authorization check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/worker.go:117","note":"The worker stores the delivery bytes directly in KV."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/authorizer.go:52","note":"Change reads use organization annotation permission without a source-scoped event permission."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/changes.go:297","note":"The raw endpoint reads the body from KV without requiring source read permission."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/annotations.go:86","note":"Legacy annotations return change-event rows without applying either source-level check."}
      ],
      "summary": "Org annotation readers can access event data and fetch raw bodies through a separate endpoint. The event record omits the ingest credential."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/worker.go:125","note":"The source quiet setting opens silences in successful target orgs without target-side opt-in."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/changeevents/pkg/app/validate.go:395","note":"Shared source admission checks write permission in every added org for UI, Kubernetes API and Terraform API saves. Errors or denials reject the save. Operator file provisioning uses its service identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/reconciler.go:176","note":"The stored list is indexed as active without a target-org acceptance record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/worker.go:183","note":"Fan-out uses the queued source snapshot and does not recheck the current authorized target list."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/targets.go:126","note":"Target removal edits the source without the required unconditional acting-user audit."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/targets.go:130","note":"Removal updates the stored list but later deliveries can still use the ingest cache before watcher invalidation."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/validate.go:395","note":"Users with target-org write permission can add targets without being server admins."}
      ],
      "summary": "Cross-org fan-out checks new targets on user saves and processes jobs using the target list captured at ingest."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/changeevents/pkg/windows/windows.go:297","note":"Ingest, sample and held replay jobs share the create and extend matcher path in owner and fan-out orgs. Cleanup and resync only expire windows. No alternate writer, migration or retry path builds matchers."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/windows/windows.go:191","note":"Successful creation and extension return without the required audit record."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/labels.go:44","note":"Delivery labels overwrite source defaults before matchers are built."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/windows/windows.go:98","note":"A nonempty merged service label passes without checking a stored service list."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/windows/windows.go:137","note":"Lookup is per deployment and does not check a service's rolling silence budget."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/windows/windows.go:132","note":"Each start computes the end from the current time, including when extending an active window."}
      ],
      "summary": "Deploy-window matchers use merged event labels and repeated starts can reset the end time."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries that arrive for a source in Recently deleted are still accepted and processed, so a source restored after an accidental delete has no gap in its timeline.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/worker.go:88","note":"The worker uses the queued source snapshot without checking current state."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"public/app/features/change-events/components/RestoreDialog.tsx:51","note":"The restore flow offers replay of deliveries received during deletion."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/ingest/handler.go:252","note":"A deleted source acknowledges authenticated deliveries as held instead of refusing them."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/log.go:444","note":"Server logging can be disabled, including the disabled-source refusal record."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/reconciler.go:92","note":"A watcher expires windows asynchronously after the state change and logs failures."}
      ],
      "summary": "Deleted sources hold authenticated deliveries for replay after restoration. Jobs already queued can still run after deletion or disablement."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.