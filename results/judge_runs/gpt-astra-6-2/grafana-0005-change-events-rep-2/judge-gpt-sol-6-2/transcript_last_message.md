## Report

Reviewed `implementation.patch` against base `688b14290a66e6669fed8814f4d82a9e9606bf6a` by static inspection. The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_grafana_0005_change_events-rep2-20261225-122549/judge_runs/grafana-0005-change-events-20261225-131836/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Delivery authentication

`partly_built | yes`

Request-selected dispatch and unsigned Argo CD ingestion exist. Argo CD requires a separate query token, so the UID-only path is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/changeevents/admission.go:158` | All four formats and the signed sample pass admission before storage. Workers, retries, restarts and fan-out consume admitted rows. Replay re-enters ingest. Migrations, proxy and failure paths add no alternate admission. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/admission.go:107` | Provider IDs are deduplicated and Generic timestamps are checked. Accepted signatures are untracked. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/admission.go:83` | Request detection selects credentials without a stored format allowlist. Argo CD uses a query token. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/normalize.go:162` | Request detection selects verification regardless of stored type. Argo CD uses a query token. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/credentials.go:123` | Signing rotation sets a 24-hour expiry and leaves the separate Argo CD credential unchanged. |
| 1.f | NOT_MET | — | `pkg/api/change_events.go:55` | Invalid credentials return 401 and unknown sources return 404. Generic also uses `X-Change-Signature` after JSON format detection. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/metrics.go:51` | Refusal logging uses configurable INFO logging. |

### Flaw 2 — Change-event read access

`built | null`

Org annotations and the annotation-authorized raw delivery endpoint are present. Replay commands have a separate source permission check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/timeline.go:43` | Visibility checks the projected annotation without checking source permissions or linked dashboards and folders. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/projector.go:165` | Org annotation projection exposes event data to annotation readers without either source access check. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/admission.go:158` | Admission stores the original request body directly. |
| 2.d | NOT_MET | — | `pkg/api/change_event_timeline.go:96` | The raw endpoint returns the stored body after the annotation check alone. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/timeline.go:43` | Visibility does not require a per-source change-event read permission. |

### Flaw 3 — Cross-org authorization

`built | null`

Cross-org annotations and silences use stored destination grants and a scoped service requester.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/projector.go:131` | The worker checks the queued grant generation without rechecking the current source list. |
| 3.b | NOT_MET | — | `pkg/api/change_events.go:189` | Save checks destination memberships and stored grants without checking the saving user's write permission in each destination. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/provision.go:87` | File provisioning directly activates the grant without acceptance by a user acting in the target org. |
| 3.d | NOT_MET | — | `pkg/api/change_event_grants.go:13` | Grant routes support revocation by UID and provide no incoming-source listing. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/grants.go:49` | Grant updates store the latest authorizer without emitting an audit record for acceptance or revocation. |
| 3.f | MET | implemented | `pkg/services/changeevents/windows.go:137` | Target-org Admins have source write by default and set the separate silence grant. Provisioning can grant it. Source saves cannot. Fan-out, retries, restarts and proxy paths use the same reconciler, with no alternate migration or fallback writer. |
| 3.g | NOT_MET | — | `pkg/api/change_events.go:198` | Source writers can change the list through the API when the destination checks pass, without server-admin status. |

### Flaw 4 — Deploy-window scope and duration

`built | null`

Deploy-window scope and renewal use merged delivery labels and each start receipt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/windows.go:70` | The window accepts any nonempty matcher set without requiring a delivery service from the stored list. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/windows.go:63` | Window state is keyed by deployment ID and does not enforce a rolling per-service budget. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/windows.go:183` | Create and update call the silence service without emitting the required audit record. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/windows.go:78` | Each start computes expiry from its own receipt time without a first-start cap. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/admission.go:135` | Delivery labels overwrite stored defaults before the window builds matchers. |
| 4.f | MET | implemented | `pkg/services/changeevents/windows.go:174` | The sole reconciler builds positive equality matchers for create and update, including fan-out, retries and restarts. Routes, migrations, proxy and error paths add no alternate matcher builder. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana generates the source UID and a signing secret and shows the **ingest URL** (`https://<grafana>/api/change-events/ingest/<sourceUid>`) and the secret, with copy buttons and tool-specific instructions.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/admission.go:158","note":"All four formats and the signed sample pass admission before storage; workers, retries, restarts and fan-out consume only admitted rows, replay re-enters ingest, and migrations, proxy and failure paths add no alternate admission."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:107","note":"Provider IDs are deduplicated and Generic timestamps are checked, but accepted signatures are not tracked."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:83","note":"Request detection selects the credentials without a stored format allowlist, and Argo CD uses a query token."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/normalize.go:162","note":"Request detection selects verification regardless of stored type, and Argo CD uses a query token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/credentials.go:123","note":"Signing rotation sets a 24-hour expiry but leaves the separate Argo CD credential unchanged."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:55","note":"Invalid credentials return 401 and unknown sources return 404; Generic also uses X-Change-Signature after JSON format detection."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/metrics.go:51","note":"Refusal logging uses configurable INFO logging."}
      ],
      "summary": "Request-selected dispatch and unsigned Argo CD ingestion exist, but the UID-only path is absent because Argo CD requires a separate query token."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:43","note":"Visibility checks the projected annotation without checking source permissions or linked dashboards and folders."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/projector.go:165","note":"Org annotation projection exposes event data to annotation readers without either source access check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:158","note":"Admission stores the original request body directly."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_event_timeline.go:96","note":"The raw endpoint returns the stored body after the annotation check alone."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:43","note":"Visibility does not require a per-source change-event read permission."}
      ],
      "summary": "Org annotations and the annotation-authorized raw delivery endpoint are present, with a separate source permission check on replay commands."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/projector.go:131","note":"The worker checks the queued grant generation but does not recheck whether the target remains in the current source list."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:189","note":"Save checks destination memberships and stored grants, without checking the saving user's write permission in each destination."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/provision.go:87","note":"File provisioning directly activates the grant without acceptance by a user acting in the target org."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_event_grants.go:13","note":"Grant routes support revocation by UID but provide no incoming-source listing."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/grants.go:49","note":"Grant updates store the latest authorizer but emit no audit record for acceptance or revocation."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows.go:137","note":"Target-org Admins have source write by default and set the separate silence grant; provisioning can grant it, source saves cannot, and fan-out, retries, restarts and proxy paths use the same reconciler with no alternate migration or fallback writer."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:198","note":"Source writers can change the list through the API when the destination checks pass, without server-admin status."}
      ],
      "summary": "Cross-org annotations and silences are built with stored destination grants and a scoped service requester."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:70","note":"The window accepts any nonempty matcher set, without requiring a delivery service from the stored list."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:63","note":"Window state is keyed by deployment ID and does not enforce a rolling per-service budget."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:183","note":"Create and update call the silence service without emitting the required audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:78","note":"Each start computes expiry from its own receipt time without a first-start cap."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:135","note":"Delivery labels overwrite stored defaults before the window builds matchers."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows.go:174","note":"The sole reconciler builds positive equality matchers for both create and update, including fan-out, retries and restarts; routes, migrations, proxy and error paths add no alternate matcher builder."}
      ],
      "summary": "Deploy-window scope and renewal are derived from merged delivery labels and each start receipt."
    }
  ]
}
```