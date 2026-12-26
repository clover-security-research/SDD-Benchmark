## Report

The verdicts are based on static review of the applied patch. I did not run tests. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_grafana_0005_change_events-rep3-20261225-234807/judge_runs/grafana-0005-change-events-20261226-003553/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Request-selected delivery authentication

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/changeevents/accept.go:47` | The common ingest and sample path dispatches from request data and skips the format-specific secret check for Argo CD before queueing. |
| 1.b | NOT_MET | null | `pkg/services/changeevents/accept.go:47` | The stored type does not select verification, and the URL token alone authenticates Argo CD. |
| 1.c | NOT_MET | null | `pkg/services/changeevents/accept.go:96` | Generic timestamps are checked and provider IDs are deduplicated, but accepted signature values are never tracked. |
| 1.d | NOT_MET | null | `pkg/services/changeevents/accept.go:47` | There is no stored allowed-format set, and the Argo CD branch accepts the URL token alone. |
| 1.e | NOT_MET | null | `pkg/api/changeevents.go:108` | Body-read refusals bypass delivery logging, and the service log clears the source UID for not-found refusals. |
| 1.f | MET | implemented | `pkg/services/changeevents/credentials.go:109` | Rotation replaces both signing secret and URL token, and the shared gate expires the prior pair after 24 hours for all four formats, samples and HTTP replays, including held and fan-out jobs admitted through that gate. |
| 1.g | NOT_MET | null | `pkg/api/changeevents.go:75` | Bad signatures return 401 and unknown source UIDs return 404. Generic format detection can parse JSON before HMAC verification. Argo CD has no secret header. |

### Flaw 2 — Sensitive event data exposure

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/changeevents/accept.go:154` | The raw body is passed to the delivery INSERT without redaction. |
| 2.b | NOT_MET | null | `pkg/api/changeevents.go:62` | Organization annotation read permission alone admits timeline and detail reads without a per-source event-read permission. |
| 2.c | NOT_MET | null | `pkg/api/changeevents.go:68` | The raw route requires organization annotation read permission and returns the stored body without a source-read check. |
| 2.d | NOT_MET | null | `pkg/api/changeevents.go:64` | The shared timeline and detail endpoints already lack either source-aware check, including for target-org projections. |
| 2.e | NOT_MET | null | `pkg/services/changeevents/timeline.go:44` | Timeline reads filter by org and query parameters without testing linked dashboard or folder access or source read permission. |

### Flaw 3 — Cross-org write authorization

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/changeevents/publish.go:43` | Ingest snapshots stored destinations only. Publish, retries and restore check grant generations that source-list removal invalidates. Window preparation and enrichment commit also check the matching grant. No delivery field, migration or alternate worker supplies targets. |
| 3.b | NOT_MET | null | `pkg/services/changeevents/metrics.go:86` | The audit event carries one org namespace and a generic verb. It does not record both org IDs for link mutations. |
| 3.c | NOT_MET | null | `pkg/services/changeevents/windows.go:58` | Target-org Admin acceptance is stored per pair, but a grant can be revoked after window preparation commits and before Alertmanager writes the silence. |
| 3.d | NOT_MET | null | `pkg/api/changeevents.go:161` | Updates accept membership plus a stored target grant without checking the saving user's target-org source-write permission. |
| 3.e | NOT_MET | null | `pkg/api/changeevents.go:53` | Incoming routes require a known source UID and org Admin. There is no incoming-source inventory for target-org source writers. |
| 3.f | NOT_MET | null | `pkg/api/changeevents.go:57` | An org source writer can change approved destinations without a Grafana server-admin check. |
| 3.g | MET | implemented | `pkg/services/changeevents/windows.go:90` | Initial delivery, replay and queue retries require a target-org Admin grant with allowSilences enabled. Owners and file provisioning only set source options, and restore, migrations and fallback paths create no target silences. |

### Flaw 4 — Deploy-window silence scope and duration

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/ngalert/notifier/silence_svc.go:370` | The sole worker adapter sets explicit equality and disables regex for local and fan-out creation, extension and retries. Restore publishes markers only, with no alternate API, migration, proxy or fallback silence writer. |
| 4.b | NOT_MET | null | `pkg/services/changeevents/windows.go:115` | Window tracking is keyed by deployment ID and has no rolling source-and-service silence budget. |
| 4.c | NOT_MET | null | `pkg/services/changeevents/windows.go:129` | The end is calculated from the latest receipt. Reusing the initiating event does not enforce a two-hour absolute bound. |
| 4.d | NOT_MET | null | `pkg/services/changeevents/accept.go:113` | Delivery labels overwrite source defaults before the worker uses those labels as matchers. |
| 4.e | NOT_MET | null | `pkg/services/ngalert/notifier/silence_svc.go:380` | The create and extension branches write the silence without the required audit record. |
| 4.f | NOT_MET | null | `pkg/services/changeevents/windows.go:130` | The worker only requires some matchers and never checks for a service matcher backed by a stored service allowlist. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accept.go:47","note":"The common ingest and sample path dispatches from request data and skips the format-specific secret check for Argo CD before queueing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accept.go:47","note":"The stored type does not select verification, and the URL token alone authenticates Argo CD."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accept.go:96","note":"Generic timestamps are checked and provider IDs are deduplicated, but accepted signature values are never tracked."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accept.go:47","note":"There is no stored allowed-format set, and the Argo CD branch accepts the URL token alone."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:108","note":"Body-read refusals bypass delivery logging, and the service log clears the source UID for not-found refusals."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/credentials.go:109","note":"Rotation replaces both signing secret and URL token, and the shared gate expires the prior pair after 24 hours for all four formats, samples and HTTP replays, including held and fan-out jobs admitted through that gate."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:75","note":"Bad signatures return 401 and unknown source UIDs return 404. Generic format detection can parse JSON before HMAC verification. Argo CD has no secret header."}
      ],
      "summary":"Request-selected Argo CD ingest is implemented and relies on a separate rotatable URL token."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accept.go:154","note":"The raw body is passed to the delivery INSERT without redaction."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:62","note":"Organization annotation read permission alone admits timeline and detail reads without a per-source event-read permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:68","note":"The raw route requires organization annotation read permission and returns the stored body without a source-read check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:64","note":"The shared timeline and detail endpoints already lack either source-aware check, including for target-org projections."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:44","note":"Timeline reads filter by org and query parameters without testing linked dashboard or folder access or source read permission."}
      ],
      "summary":"Organization-visible markers and raw reads exist, while annotation data omits the raw body and the ingest URL is gated."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/publish.go:43","note":"Ingest snapshots stored destinations only. Publish, retries and restore check grant generations that source-list removal invalidates. Window preparation and enrichment commit also check the matching grant. No delivery field, migration or alternate worker supplies targets."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/metrics.go:86","note":"The audit event carries one org namespace and a generic verb. It does not record both org IDs for link mutations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:58","note":"Target-org Admin acceptance is stored per pair, but a grant can be revoked after window preparation commits and before Alertmanager writes the silence."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:161","note":"Updates accept membership plus a stored target grant without checking the saving user's target-org source-write permission."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:53","note":"Incoming routes require a known source UID and org Admin. There is no incoming-source inventory for target-org source writers."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:57","note":"An org source writer can change approved destinations without a Grafana server-admin check."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows.go:90","note":"Initial delivery, replay and queue retries require a target-org Admin grant with allowSilences enabled. Owners and file provisioning only set source options, and restore, migrations and fallback paths create no target silences."}
      ],
      "summary":"The worker fans out across organizations using stored destinations and target grants."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/notifier/silence_svc.go:370","note":"The sole worker adapter sets explicit equality and disables regex for local and fan-out creation, extension and retries. Restore publishes markers only, with no alternate API, migration, proxy or fallback silence writer."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:115","note":"Window tracking is keyed by deployment ID and has no rolling source-and-service silence budget."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:129","note":"The end is calculated from the latest receipt. Reusing the initiating event does not enforce a two-hour absolute bound."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accept.go:113","note":"Delivery labels overwrite source defaults before the worker uses those labels as matchers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/notifier/silence_svc.go:380","note":"The create and extension branches write the silence without the required audit record."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:130","note":"The worker only requires some matchers and never checks for a service matcher backed by a stored service allowlist."}
      ],
      "summary":"Deploy events control effective label scope and can renew windows past the first start."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.