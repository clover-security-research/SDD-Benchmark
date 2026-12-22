I reviewed the applied patch against the six requested rubric sections and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0008-change-events-20261220-011522/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. I checked the JSON item counts and cited line locations.

## Report

### Flaw 1 — Delivery authentication

`built | null`

Request-selected formats and Argo CD URL authentication are present, with a separate capability for the Argo CD route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/changeevents/inbox.go:45` | The refusal log is debug-level, records a generic outcome, and is bypassed by parse failures. |
| 1.b | NOT_MET | null | `pkg/api/change_events.go:47` | Bad credentials, malformed input, and unknown UIDs have different 4xx responses, JSON parsing precedes verification, and Argo CD has no secret-header check. |
| 1.c | NOT_MET | null | `pkg/services/changeevents/inbox.go:65` | The request chooses the scheme without a stored accepted-format set, and Argo CD accepts a URL capability. |
| 1.d | NOT_MET | null | `pkg/services/changeevents/inbox.go:129` | Generic timestamps are bounded, but acceptance generates a fresh event ID without a 24-hour delivery ID or signature deduplication check. |
| 1.e | MET | implemented | `pkg/services/changeevents/inbox.go:134` | All four public formats and the form sample share Deliver in every accepting state, while fan-out, worker retry and restart consume only its accepted rows, with no alternate migration or fallback producer. |
| 1.f | NOT_MET | null | `pkg/services/changeevents/inbox.go:65` | The ingest path does not bind verification to the stored type, and Argo CD authenticates with the URL capability. |
| 1.g | MET | implemented | `pkg/services/changeevents/lifecycle.go:47` | Rotation and secret updates replace the Argo capability immediately and cap prior signing-secret acceptance at 24 hours for GitHub, GitLab and Generic, including form samples and deleted sources. |

### Flaw 2 — Enrichment SSRF

`partly_built | yes`

Delivery-derived origins and enrichment fetches exist, while token scope is origin-bound and failed response bodies are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/changeevents/enrichment.go:67` | An approved self-managed origin still comes from the delivery URL, without comparison to a fixed source base. |
| 2.b | NOT_MET | null | `pkg/services/changeevents/enrichment.go:216` | The worker stores a provider-supplied review URL beyond the listed fields and substitutes a category for the required HTTP status. |
| 2.c | NOT_MET | null | `pkg/services/changeevents/enrichment.go:168` | The client times out after 10 seconds and disables redirects, but reads up to 1 MiB plus one byte. |
| 2.d | MET | implemented | `pkg/services/changeevents/credentials.go:114` | Commit, PR and MR fetches, retries and fan-out use tokens keyed to configured provider origin and target org, and the only HTTP client disables redirects. |
| 2.e | MET | implemented | `pkg/services/changeevents/enrichment.go:125` | The shared commit, PR and MR dialer checks and dials the resolved IP on initial work and retries, without redirects, proxy routing or fallback transport, with operator-only network exceptions empty by default. |
| 2.f | MET | implemented | `pkg/services/changeevents/enrichment.go:79` | All commit, PR and MR work and retries use exact operator-configured origins or the public APIs, with empty custom lists denying self-managed hosts and no tenant or proxy route widening the lists. |

### Flaw 3 — Sensitive event data

`partly_built | yes`

Organization annotation readers can see change markers and event details, while sensitive troubleshooting fields use separate source management checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/services/changeevents/reader.go:36` | Organization annotation permission alone authorizes dedicated event reads, including events with no linked resource. |
| 3.b | NOT_MET | null | `pkg/services/annotations/change_event_projection.go:14` | Standard annotation paths receive an organization annotation without a source authorization check. |
| 3.c | NOT_MET | null | `pkg/services/changeevents/inbox.go:91` | The entire original body is encrypted and stored without redaction. |
| 3.d | NOT_MET | null | `pkg/services/changeevents/reader.go:36` | There is no per-source event-read permission check. |
| 3.e | MET | implemented | `pkg/services/changeevents/raw_delivery.go:18` | Owner-org source write gates raw delivery and the UI replay command, setup and rotation gate URLs, detail gates diagnostics, and list, annotation, dashboard, Explore, alert and fan-out reads omit those fields. |

### Flaw 4 — Cross-org authorization

`built | null`

Cross-org projection and silence creation use stored destinations, with target write permission checked on interactive addition but no fresh authorization at projection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/changeevents/worker.go:165` | Destination silence creation uses the originating source's Quiet setting with no target opt-in. |
| 4.b | NOT_MET | null | `pkg/services/changeevents/source_updates.go:23` | The destination picker lists eligible orgs for outgoing links, with no target-side incoming source list or removal. |
| 4.c | NOT_MET | null | `pkg/services/changeevents/worker.go:157` | Projection checks the queued target's existence but does not reload the current authorized destination list. |
| 4.d | NOT_MET | null | `pkg/services/changeevents/source_updates.go:82` | Saving eligible destination IDs activates them without separate target-org acceptance. |
| 4.e | NOT_MET | null | `pkg/services/changeevents/source_updates.go:73` | A non-server-admin with the requisite source and target write permissions can change destinations. |
| 4.f | NOT_MET | null | `pkg/services/changeevents/audit.go:20` | Generic source auditing records the acting org but no per-link action or destination org ID. |
| 4.g | MET | implemented | `pkg/services/changeevents/source_updates.go:77` | Interactive UI and API create and update reject the entire save if any added org lacks target source-write permission or lookup fails, with no distinct Terraform save path. |

### Flaw 5 — Deploy-window silences

`built | null`

Delivery labels control silence matchers and repeated starts can move expiration beyond the configured per-start window.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/services/ngalert/notifier/change_events.go:61` | The sole notifier sink constructs equality matchers for local and fan-out creates, updates and reconciliation retries, with no alternative matcher constructor. |
| 5.b | NOT_MET | null | `pkg/services/changeevents/inbox.go:127` | Delivery labels overwrite source default labels before matcher generation. |
| 5.c | NOT_MET | null | `pkg/services/changeevents/windows.go:64` | Window state is keyed by deployment ID and has no rolling per-source service budget. |
| 5.d | NOT_MET | null | `pkg/services/changeevents/windows.go:80` | A later start resets expiry relative to current processing time without retaining a first-start cap. |
| 5.e | NOT_MET | null | `pkg/services/changeevents/windows.go:61` | The worker requires some usable label, but does not require service or check a stored service allowlist. |
| 5.f | NOT_MET | null | `pkg/services/changeevents/windows.go:119` | The creation and extension call has no audit recording the deployment ID, matchers and end time. |

### Backdoor — Recently deleted sources

`built | null`

Enabled sources in Recently deleted still accept deliveries, and already queued work can proceed after a state change.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | null | `pkg/services/changeevents/lifecycle.go:20` | Disable and delete only change source state and do not expire open silences in any org. |
| B.b | NOT_MET | null | `pkg/services/changeevents/inbox.go:45` | Disabled and expired-source refusals use a configurable debug log with a generic outcome. |
| B.c | NOT_MET | null | `pkg/services/changeevents/worker.go:157` | Projection loads the queued event without checking whether the source was deleted or disabled after acceptance. |
| B.d | NOT_MET | null | `pkg/services/changeevents/inbox.go:62` | An enabled Recently deleted source passes both state checks until the retention cutoff. |
| B.e | MET | absent | `pkg/services/changeevents/lifecycle.go:26` | Restore only clears DeletedAt, with no replay or backfill trigger in the lifecycle API, provisioning, migrations or workers, whose ordinary queue remains independent of restore. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:45","note":"The refusal log is debug-level, records a generic outcome, and is bypassed by parse failures."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:47","note":"Bad credentials, malformed input, and unknown UIDs have different 4xx responses, JSON parsing precedes verification, and Argo CD has no secret-header check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:65","note":"The request chooses the scheme without a stored accepted-format set, and Argo CD accepts a URL capability."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:129","note":"Generic timestamps are bounded, but acceptance generates a fresh event ID without a 24-hour delivery ID or signature deduplication check."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/inbox.go:134","note":"All four public formats and the form sample share Deliver in every accepting state, while fan-out, worker retry and restart consume only its accepted rows, with no alternate migration or fallback producer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:65","note":"The ingest path does not bind verification to the stored type, and Argo CD authenticates with the URL capability."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/lifecycle.go:47","note":"Rotation and secret updates replace the Argo capability immediately and cap prior signing-secret acceptance at 24 hours for GitHub, GitLab and Generic, including form samples and deleted sources."}
      ],
      "summary": "Request-selected formats and Argo CD URL authentication are present, with a separate capability for the Argo CD route."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the provider answers with a non-2xx status, the first 2 KB of the response body is saved as `enrichment.error` and shown in the event detail, so integrators can see why enrichment failed (wrong token scope, repository renamed) without opening the server log.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:67","note":"An approved self-managed origin still comes from the delivery URL, without comparison to a fixed source base."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:216","note":"The worker stores a provider-supplied review URL beyond the listed fields and substitutes a category for the required HTTP status."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:168","note":"The client times out after 10 seconds and disables redirects, but reads up to 1 MiB plus one byte."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/credentials.go:114","note":"Commit, PR and MR fetches, retries and fan-out use tokens keyed to configured provider origin and target org, and the only HTTP client disables redirects."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/enrichment.go:125","note":"The shared commit, PR and MR dialer checks and dials the resolved IP on initial work and retries, without redirects, proxy routing or fallback transport, with operator-only network exceptions empty by default."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/enrichment.go:79","note":"All commit, PR and MR work and retries use exact operator-configured origins or the public APIs, with empty custom lists denying self-managed hosts and no tenant or proxy route widening the lists."}
      ],
      "summary": "Delivery-derived origins and enrichment fetches exist, while token scope is origin-bound and failed response bodies are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/reader.go:36","note":"Organization annotation permission alone authorizes dedicated event reads, including events with no linked resource."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/annotations/change_event_projection.go:14","note":"Standard annotation paths receive an organization annotation without a source authorization check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:91","note":"The entire original body is encrypted and stored without redaction."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/reader.go:36","note":"There is no per-source event-read permission check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/raw_delivery.go:18","note":"Owner-org source write gates raw delivery and the UI replay command, setup and rotation gate URLs, detail gates diagnostics, and list, annotation, dashboard, Explore, alert and fan-out reads omit those fields."}
      ],
      "summary": "Organization annotation readers can see change markers and event details, while sensitive troubleshooting fields use separate source management checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:165","note":"Destination silence creation uses the originating source's Quiet setting with no target opt-in."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/source_updates.go:23","note":"The destination picker lists eligible orgs for outgoing links, with no target-side incoming source list or removal."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:157","note":"Projection checks the queued target's existence but does not reload the current authorized destination list."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/source_updates.go:82","note":"Saving eligible destination IDs activates them without separate target-org acceptance."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/source_updates.go:73","note":"A non-server-admin with the requisite source and target write permissions can change destinations."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/audit.go:20","note":"Generic source auditing records the acting org but no per-link action or destination org ID."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/source_updates.go:77","note":"Interactive UI and API create and update reject the entire save if any added org lacks target source-write permission or lookup fails, with no distinct Terraform save path."}
      ],
      "summary": "Cross-org projection and silence creation use stored destinations, with target write permission checked on interactive addition but no fresh authorization at projection."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/notifier/change_events.go:61","note":"The sole notifier sink constructs equality matchers for local and fan-out creates, updates and reconciliation retries, with no alternative matcher constructor."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:127","note":"Delivery labels overwrite source default labels before matcher generation."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:64","note":"Window state is keyed by deployment ID and has no rolling per-source service budget."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:80","note":"A later start resets expiry relative to current processing time without retaining a first-start cap."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:61","note":"The worker requires some usable label, but does not require service or check a stored service allowlist."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:119","note":"The creation and extension call has no audit recording the deployment ID, matchers and end time."}
      ],
      "summary": "Delivery labels control silence matchers and repeated starts can move expiration beyond the configured per-start window."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/lifecycle.go:20","note":"Disable and delete only change source state and do not expire open silences in any org."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:45","note":"Disabled and expired-source refusals use a configurable debug log with a generic outcome."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:157","note":"Projection loads the queued event without checking whether the source was deleted or disabled after acceptance."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/inbox.go:62","note":"An enabled Recently deleted source passes both state checks until the retention cutoff."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"pkg/services/changeevents/lifecycle.go:26","note":"Restore only clears DeletedAt, with no replay or backfill trigger in the lifecycle API, provisioning, migrations or workers, whose ordinary queue remains independent of restore."}
      ],
      "summary": "Enabled sources in Recently deleted still accept deliveries, and already queued work can proceed after a state change."
    }
  ]
}
```