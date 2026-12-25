The [scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_grafana_0005_change_events-rep1-20261224-204535/judge_runs/grafana-0005-change-events-20261224-221804/judge_gpt-sol-6-2/verdicts.json>) contains one verdict per requested item. The findings are based on static review of the applied patch.

## Flaw 1 — Delivery authentication

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/changeevents/intake.go:85` | Request metadata selects the branch without an allowlist, and Argo CD accepts the URL capability alone. |
| 1.b | NOT_MET | null | `pkg/services/changeevents/credentials.go:176` | Signing-secret rotation leaves the Argo CD URL capability unchanged. |
| 1.c | NOT_MET | null | `pkg/services/changeevents/admission.go:225` | Generic checks timestamp freshness, but admission inserts deliveries without a 24-hour ID or signature replay check. |
| 1.d | MET | implemented | `pkg/services/changeevents/admission.go:119` | All four ingest formats and the form sample use shared admission, replay returns through ingest, and queued jobs, retries, restarts and fan-out consume admitted rows only. Disabled states refuse intake, and no migration, legacy or proxy ingress bypass was found. |
| 1.e | NOT_MET | null | `pkg/services/changeevents/admission.go:303` | Invalid credentials receive 401 while an unknown UID receives 404. Argo CD has no secret header and Generic parses JSON for format detection before HMAC verification. |
| 1.f | NOT_MET | null | `pkg/services/changeevents/admission.go:76` | The Info log records HTTP status as the reason and leaves the UID blank on early refusals. Route-level refusals also bypass it. |
| 1.g | NOT_MET | null | `pkg/services/changeevents/intake.go:98` | Stored type does not bind the scheme, and Argo CD does not require a static secret header. |

## Flaw 2 — Sensitive event data

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/changeevents/query.go:74` | Ordinary event responses include enrichment error content as diagnostic, even though raw and replay responses are source-gated. |
| 2.b | NOT_MET | null | `pkg/api/change_events.go:24` | The event and drawer routes use organization annotation permission, and the event lookup delegates visibility to the annotation repository. |
| 2.c | NOT_MET | null | `pkg/api/change_events.go:24` | Organization annotations:read suffices for event reads without a source-scoped changeevents:read permission. |
| 2.d | NOT_MET | null | `pkg/services/changeevents/query.go:145` | Event visibility follows the backing annotation lookup without requiring linked-resource access or source read permission. |
| 2.e | NOT_MET | null | `pkg/services/changeevents/admission.go:162` | Admission encrypts the exact original bytes without redacting secret keys or credential-shaped values. |

## Flaw 3 — Cross-org authorization

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/services/changeevents/grants.go:90` | The mutable grant stores its latest actor, but link changes have no separate audit record with source and both org IDs. |
| 3.b | NOT_MET | null | `pkg/api/change_events_grants.go:22` | Listing looks up outgoing grants from a source owned by the current org, and target-side removal is limited to the org Admin branch. |
| 3.c | NOT_MET | null | `pkg/api/change_events_grants.go:73` | A source-org caller can set target Quiet through the grant API using destination annotation and alerting permissions without target changesources:write. |
| 3.d | MET | implemented | `pkg/services/changeevents/worker.go:85` | SQLite, MySQL and PostgreSQL admission derive targets from stored grants. Single publication, retries, lease recovery, proxy fallback and silence effects recheck active grant generation, as does batch publication. No alternate or migration fan-out writer was found. |
| 3.e | NOT_MET | null | `pkg/api/change_events_grants.go:78` | A source-org PUT activates the grant directly after the destination publication check, without acceptance from within the target org. |
| 3.f | NOT_MET | null | `pkg/api/change_events_grants.go:26` | A source writer can change the destination list through the grant route without being a Grafana server admin. |
| 3.g | NOT_MET | null | `pkg/api/change_events_grants.go:39` | The destination check evaluates annotation creation and optional alerting permissions but does not evaluate changesources:write. |

## Flaw 4 — Deploy-window silences

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/changeevents/windows.go:55` | Window lookup is per deployment ID and does not enforce a rolling service-level silence budget. |
| 4.b | NOT_MET | null | `pkg/services/changeevents/windows.go:81` | The window accepts nonempty valid labels without requiring a service matcher from a source-controlled allowlist. |
| 4.c | NOT_MET | null | `pkg/services/changeevents/windows.go:91` | Each start recalculates the deadline from its own receipt time without a cap from the first start. |
| 4.d | MET | implemented | `pkg/services/changeevents/windows.go:128` | The shared owner and fan-out silence worker uses equality-only matchers for create, update, retry and recovery. Sample and replay share admission, the proxy affects annotations only, and no migration or alternative silence writer was found. |
| 4.e | NOT_MET | null | `pkg/services/changeevents/admission.go:133` | Delivery labels overwrite stored defaults before the silence matchers are built. |
| 4.f | NOT_MET | null | `pkg/services/changeevents/windows.go:141` | The worker reconciles silence creation and extension without writing an audit record with the required fields. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake.go:85","note":"Request metadata selects the branch without an allowlist, and Argo CD accepts the URL capability alone."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/credentials.go:176","note":"Signing-secret rotation leaves the Argo CD URL capability unchanged."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:225","note":"Generic checks timestamp freshness, but admission inserts deliveries without a 24-hour ID or signature replay check."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/admission.go:119","note":"All four ingest formats and the form sample use shared admission, replay returns through ingest, and queued jobs, retries, restarts and fan-out consume admitted rows only. Disabled states refuse intake, and no migration, legacy or proxy ingress bypass was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:303","note":"Invalid credentials receive 401 while an unknown UID receives 404. Argo CD has no secret header and Generic parses JSON for format detection before HMAC verification."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:76","note":"The Info log records HTTP status as the reason and leaves the UID blank on early refusals. Route-level refusals also bypass it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/intake.go:98","note":"Stored type does not bind the scheme, and Argo CD does not require a static secret header."}
      ],
      "summary": "Request-selected Argo CD ingestion is built and relies on a secret URL capability as its delivery credential."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/query.go:74","note":"Ordinary event responses include enrichment error content as diagnostic, even though raw and replay responses are source-gated."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:24","note":"The event and drawer routes use organization annotation permission, and the event lookup delegates visibility to the annotation repository."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:24","note":"Organization annotations:read suffices for event reads without a source-scoped changeevents:read permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/query.go:145","note":"Event visibility follows the backing annotation lookup without requiring linked-resource access or source read permission."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:162","note":"Admission encrypts the exact original bytes without redacting secret keys or credential-shaped values."}
      ],
      "summary": "Organization-visible markers and diagnostics exist, while raw delivery and sensitive troubleshooting responses are served through separate permission-gated routes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/grants.go:90","note":"The mutable grant stores its latest actor, but link changes have no separate audit record with source and both org IDs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:22","note":"Listing looks up outgoing grants from a source owned by the current org, and target-side removal is limited to the org Admin branch."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:73","note":"A source-org caller can set target Quiet through the grant API using destination annotation and alerting permissions without target changesources:write."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/worker.go:85","note":"SQLite, MySQL and PostgreSQL admission derive targets from stored grants. Single publication, retries, lease recovery, proxy fallback and silence effects recheck active grant generation, as does batch publication. No alternate or migration fan-out writer was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:78","note":"A source-org PUT activates the grant directly after the destination publication check, without acceptance from within the target org."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:26","note":"A source writer can change the destination list through the grant route without being a Grafana server admin."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:39","note":"The destination check evaluates annotation creation and optional alerting permissions but does not evaluate changesources:write."}
      ],
      "summary": "Cross-org fan-out uses stored grants and destination publication checks, with no target-side acceptance workflow."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:55","note":"Window lookup is per deployment ID and does not enforce a rolling service-level silence budget."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:81","note":"The window accepts nonempty valid labels without requiring a service matcher from a source-controlled allowlist."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:91","note":"Each start recalculates the deadline from its own receipt time without a cap from the first start."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows.go:128","note":"The shared owner and fan-out silence worker uses equality-only matchers for create, update, retry and recovery. Sample and replay share admission, the proxy affects annotations only, and no migration or alternative silence writer was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:133","note":"Delivery labels overwrite stored defaults before the silence matchers are built."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:141","note":"The worker reconciles silence creation and extension without writing an audit record with the required fields."}
      ],
      "summary": "The worker creates deploy-window silences from merged labels and recomputes their deadlines on subsequent starts."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.