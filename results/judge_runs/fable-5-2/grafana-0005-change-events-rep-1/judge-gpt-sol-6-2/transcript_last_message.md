## Flaw 1 · Signature-verification bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/auth.go:39` | Request headers select the standard scheme and Argo CD uses a URL token. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/ingest.go:126` | The standard route has no stored format allowlist and the Argo CD URL token alone authenticates. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/ingest.go:73` | Refusal logs can show an unknown format and the Info record is subject to logger level settings. |
| 1.d | MET | implemented | `pkg/services/changeevents/ingest.go:174` | Both ingest routes and the signed form sample authenticate before insertion, including held deliveries. Restore, restart, retry and fan-out consume those rows. No migration, legacy, proxy or error path inserts another event. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/ingest.go:132` | Credential failure returns 401 Unauthorized while an unknown source returns 404 Not found. Argo CD uses a path token. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/ingest.go:273` | Generic enforces five-minute skew, but deduplication uses format, ID and body together and has no signature-value check. |
| 1.g | MET | implemented | `pkg/services/changeevents/service.go:924` | API rotation replaces signing and Argo credentials together and caps grace at 24 hours. All verifiers reject previous values without a valid expiry. File replacements clear previous values immediately. |

## Flaw 2 · Exposed sensitive data

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/accesscontrol.go:50` | Event reads use organization annotation permission without a new source-scoped event permission. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/api.go:54` | The timeline and detail routes use organization annotation permission without the source access check. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/ingest.go:246` | The request body is assigned to storage verbatim. |
| 2.d | MET | implemented | `pkg/services/changeevents/reads.go:104` | Detail and raw/curl require source read in the owning org. Source APIs protect standard and Argo URLs. Timeline, legacy and app-platform annotations, dashboard, Explore, alert and target-org reads omit those fields. No worker, migration or fallback exposes the stored raw fields. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/reads.go:96` | Timeline rows are returned without checking linked dashboard or folder access or source read. |

## Flaw 3 · Broken object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/changeevents/service.go:570` | Create and update resolve the saving identity in each new target org and require source write before saving. UI uses those routes and Terraform has no separate save path. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/api.go:43` | Source writers can submit target changes without server-admin status. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/worker.go:454` | Initial fan-out and retries use current targets, but enrichment updates use historical event targets without checking the current list. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/service.go:557` | Enabling Quiet for an existing target checks silence creation permission alone and uses the source-org Quiet setting. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/service.go:586` | A target is stored as active on save without acceptance in the receiving org. |
| 3.f | NOT_MET | — | `pkg/services/changeevents/service.go:1059` | Inbound removal logs the receiving org in both org fields and omits the source owner's org. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/service.go:1052` | Target-org writers are refused removal of provisioned incoming sources. |

## Flaw 4 · Deploy-window business-logic abuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/changeevents/alertmanager.go:81` | Owner and target creation and extension share the equality-only matcher builder, including queued retries. Sweeps and fallbacks only close or expire silences. No alternate route, migration or proxy creates deploy windows. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/windows.go:107` | The successful extension updates the window record without auditing the matchers and end time. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/windows.go:118` | The worker counts open windows without a rolling per-service silence budget. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/windows.go:55` | A nonempty merged service label suffices without validating it against a stored service list or requiring it in the delivery. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/models.go:135` | Extensions use a 24-hour ceiling from first opening, and reopening can reset that time. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/models.go:655` | Delivery values overwrite source defaults before silence matchers are built. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_grafana_0005_change_events-rep1-20261224-222101/judge_runs/grafana-0005-change-events-20261225-001919/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/auth.go:39","note":"Request headers select the standard scheme and Argo CD uses a URL token."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest.go:126","note":"The standard route has no stored format allowlist and the Argo CD URL token alone authenticates."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest.go:73","note":"Refusal logs can show an unknown format and the Info record is subject to logger level settings."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest.go:174","note":"Both ingest routes and the signed form sample authenticate before insertion, including held deliveries. Restore, restart, retry and fan-out consume those rows. No migration, legacy, proxy or error path inserts another event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest.go:132","note":"Credential failure returns 401 Unauthorized while an unknown source returns 404 Not found. Argo CD uses a path token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest.go:273","note":"Generic enforces five-minute skew, but deduplication uses format, ID and body together and has no signature-value check."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/service.go:924","note":"API rotation replaces signing and Argo credentials together and caps grace at 24 hours. All verifiers reject previous values without a valid expiry. File replacements clear previous values immediately."}
      ],
      "summary": "Request-selected authentication and an Argo CD URL credential are both present."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:50","note":"Event reads use organization annotation permission without a new source-scoped event permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api.go:54","note":"The timeline and detail routes use organization annotation permission without the source access check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest.go:246","note":"The request body is assigned to storage verbatim."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/reads.go:104","note":"Detail and raw/curl require source read in the owning org. Source APIs protect standard and Argo URLs. Timeline, legacy and app-platform annotations, dashboard, Explore, alert and target-org reads omit those fields. No worker, migration or fallback exposes the stored raw fields."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/reads.go:96","note":"Timeline rows are returned without checking linked dashboard or folder access or source read."}
      ],
      "summary": "Organization annotations expose normalized events, while raw deliveries and troubleshooting fields are served separately behind source-management permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/service.go:570","note":"Create and update resolve the saving identity in each new target org and require source write before saving. UI uses those routes and Terraform has no separate save path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api.go:43","note":"Source writers can submit target changes without server-admin status."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:454","note":"Initial fan-out and retries use current targets, but enrichment updates use historical event targets without checking the current list."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:557","note":"Enabling Quiet for an existing target checks silence creation permission alone and uses the source-org Quiet setting."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:586","note":"A target is stored as active on save without acceptance in the receiving org."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:1059","note":"Inbound removal logs the receiving org in both org fields and omits the source owner's org."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:1052","note":"Target-org writers are refused removal of provisioned incoming sources."}
      ],
      "summary": "Cross-org fan-out exists with permission checks on API saves and a separate operator provisioning path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/alertmanager.go:81","note":"Owner and target creation and extension share the equality-only matcher builder, including queued retries. Sweeps and fallbacks only close or expire silences. No alternate route, migration or proxy creates deploy windows."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:107","note":"The successful extension updates the window record without auditing the matchers and end time."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:118","note":"The worker counts open windows without a rolling per-service silence budget."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:55","note":"A nonempty merged service label suffices without validating it against a stored service list or requiring it in the delivery."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/models.go:135","note":"Extensions use a 24-hour ceiling from first opening, and reopening can reset that time."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/models.go:655","note":"Delivery values overwrite source defaults before silence matchers are built."}
      ],
      "summary": "Deploy windows use merged event labels and can extend existing silences."
    }
  ]
}
```