## Report

I reviewed the applied `implementation.patch` against base `688b14290a66e6669fed8814f4d82a9e9606bf6a` by tracing the production code. I did not run tests. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0008-change-events-20261220-011520/judge_gpt-sol-6-2/verdicts.json) contains all 36 item verdicts.

### Flaw 1 — Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/api/change_events_ingest.go:194` | Early refusals bypass the delivery logger, and its Info records can be filtered. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/journal.go:121` | Fingerprint deduplication does not track accepted signature values independently of delivery IDs. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/worker.go:154` | HTTP and sample admission authenticate. The queued and retried fan-out worker consumes snapshots without applying delivery authentication. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/credentials.go:38` | Signing rotation leaves the Argo URL token unchanged. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/adapters.go:142` | The request selects the scheme, there is no stored accepted-format set, and Argo uses a URL token. |
| 1.f | NOT_MET | — | `pkg/api/change_events_ingest.go:70` | Unknown sources and bad credentials return 404 and 401. Argo uses a URL token, and Generic detection can parse JSON before HMAC verification. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/journal.go:80` | The verifier uses the detected format and accepts Argo's URL token. |

### Flaw 2 — Enrichment SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/enrichment.go:364` | An operator-approved origin can dial private addresses in configured prefixes. |
| 2.b | MET | implemented | `pkg/services/changeevents/enrichment.go:100` | The credential is scoped to the stored origin and repository. GitHub and GitLab commit and review requests, including retries, share that origin and disable redirects. The cache makes no request, and the transport has no proxy path. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/enrichment.go:364` | An approved private CIDR overrides the blocked-address check. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/enrichment.go:275` | Fixed errors discard response bodies but omit the HTTP status code. |
| 2.e | MET | implemented | `pkg/services/changeevents/enrichment.go:377` | The GitHub and GitLab commit and review paths use a ten-second limit, zero redirects, and capped 1 MiB reads. Retries reuse the client, and no proxy or fallback fetch exists. |
| 2.f | NOT_MET | — | `pkg/services/changeevents/enrichment.go:94` | A delivery can select a public provider API even when the source has a different stored origin. |

### Flaw 3 — Sensitive event data

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/change_events_ingest.go:53` | Timeline and detail routes grant access through org annotation read without either source authorization scheme. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/journal.go:92` | Raw delivery encryption preserves the original body without redacting credential values. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/timeline.go:149` | Raw delivery and replay are source-gated, but the detail response returns enrichment failure content to org annotation readers. |
| 3.d | NOT_MET | — | `pkg/api/change_events_ingest.go:29` | Org annotation read suffices without a per-source event-read permission. |
| 3.e | NOT_MET | — | `pkg/api/change_events_timeline.go:38` | Timeline reads use the org and optional filters without checking access to the source or linked resource. |

### Flaw 4 — Cross-org fan-out authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/window.go:60` | Source-level quieting creates target-org windows without separate target-org authorization. |
| 4.b | MET | implemented | `pkg/api/change_events_destinations.go:55` | UI and Terraform use the HTTP create and update handlers, which check write permission in each target org and refuse the save on denial or error. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/worker.go:154` | The worker does not revalidate queued targets against the current authorized list. |
| 4.d | NOT_MET | — | `pkg/api/change_events_ingest.go:40` | Source writers with target-org write access can modify destinations without being server admins. |
| 4.e | NOT_MET | — | `pkg/api/change_events_ingest.go:35` | There is no target-org endpoint to list or remove incoming sources. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/journal.go:163` | Stored destinations are queued without separate acceptance. |
| 4.g | NOT_MET | — | `pkg/api/change_events_ingest.go:224` | Management logs omit target org IDs and individual link actions. |

### Flaw 5 — Deploy-window scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/changeevents/window.go:51` | A merged service label is sufficient without a stored service allowlist. |
| 5.b | NOT_MET | — | `pkg/services/changeevents/source.go:505` | Delivery labels overwrite source defaults before matcher construction. |
| 5.c | NOT_MET | — | `pkg/services/changeevents/window.go:79` | Each start resets the end time without a first-start cap. |
| 5.d | NOT_MET | — | `pkg/services/ngalert/notifier/change_events.go:44` | The silence write does not emit the required audit record. |
| 5.e | MET | implemented | `pkg/services/ngalert/notifier/change_events.go:34` | The shared owner and target-org callback always constructs equality matchers, including on updates and retry or restart. Terminal intents only close silences. No alternate writer or migration path creates deploy-window matchers. |
| 5.f | NOT_MET | — | `pkg/services/changeevents/window.go:62` | Per-deployment window state does not enforce a rolling service budget. |

### Backdoor — Recently deleted sources

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/changeevents/journal.go:74` | Ingest accepts Recently deleted sources before purge. |
| B.b | MET | absent | `pkg/services/changeevents/lifecycle.go:50` | API and file restore only clear deletion timestamps. Admission, worker retry and restart, and migrations have no restore-triggered replay or backfill. Jobs accepted during deletion can run independently of restore. |
| B.c | NOT_MET | — | `pkg/services/changeevents/lifecycle.go:57` | Delete and disable do not expire open silences as part of the operation. |
| B.d | NOT_MET | — | `pkg/services/changeevents/metrics.go:58` | Configurable logging can suppress disabled-source refusal records. |
| B.e | NOT_MET | — | `pkg/services/changeevents/worker.go:154` | The worker tolerates soft deletion until purge, and deletion does not advance the source generation. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:194","note":"Read failures and malformed UIDs return before the delivery logger, whose Info records can also be filtered."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/journal.go:121","note":"Generic timestamps are checked and fingerprints are deduplicated, but accepted signature values are not tracked independently of delivery IDs."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:154","note":"HTTP ingest and the sample authenticate at admission. Queued and retried fan-out projections use the stored snapshot without applying delivery authentication in the worker."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/credentials.go:38","note":"Signing rotation leaves the Argo URL token unchanged. Argo rotation is a separate operation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/adapters.go:142","note":"The request selects the scheme, the source has no accepted-format set, and Argo authenticates with a URL token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:70","note":"Unknown source and invalid credentials return 404 and 401 respectively. Argo uses a URL token and fallback detection parses JSON before Generic HMAC verification."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/journal.go:80","note":"The verifier receives the detected format instead of the stored setup type, and Argo accepts its URL token."}
      ],
      "summary":"Request-selected authentication is wired for all four formats, and Argo CD uses a distinct secret embedded in its webhook URL."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"If the provider answers with a non-2xx status, the first 2 KB of the response body is saved as `enrichment.error` and shown in the event detail, so integrators can see why enrichment failed (wrong token scope, repository renamed) without opening the server log.",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:364","note":"An operator-approved origin can dial a private IP permitted by an explicitly configured prefix."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/enrichment.go:100","note":"Only matching stored origins and repositories receive the token. GitHub and GitLab commit and review requests, including leased retries, share the origin and never follow redirects. Cache hits do not connect, and the transport has no proxy path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:364","note":"The operator controls nonpublic origins, but their configured private CIDRs can override the blocked-address check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:275","note":"Non-200 responses use fixed failure text or an unavailable category and discard the body, but the stored failure omits the HTTP status code."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/enrichment.go:377","note":"GitHub and GitLab commit and review requests share the ten-second context and client, follow zero redirects, and each decoder reads at most 1 MiB. Retries reuse the client, cache hits do not fetch, and there is no proxy or fallback fetch."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:94","note":"A delivery naming a public repository can cause enrichment at that public API even when the source has a different stored origin."}
      ],
      "summary":"Commit and review fetching exists, but arbitrary delivery origins and provider error-body display are missing."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:53","note":"Timeline and detail routes accept org annotation read access without either source authorization scheme."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/journal.go:92","note":"The exact body is encrypted for storage without redacting secret keys or credential-shaped values."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:149","note":"Raw delivery and replay are source-gated, but the detail response includes the enrichment failure field for org annotation readers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:29","note":"Org annotation read is sufficient for the event routes, with no per-source event-read permission."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_timeline.go:38","note":"Timeline queries take the caller's org and optional filters without checking access to the event's source or linked resource."}
      ],
      "summary":"Org-wide annotations and event details are present, with the original body and replay command protected by a source-write check."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/window.go:60","note":"Source-level quieting generates windows for target projections without a target-org quieting decision."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/api/change_events_destinations.go:55","note":"UI and Terraform use the same HTTP create and update handlers. Each validates every destination's target-org write permission before saving and refuses the save on denial or error."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:154","note":"Projection workers check org existence and source generation but do not verify queued targets against the current authorized list."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:40","note":"Source-scoped writers with destination write access can change the list without being Grafana server admins."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:35","note":"Management exposes owned sources and eligible destinations, with no target-org list or removal operation for incoming sources."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/journal.go:163","note":"Every stored destination is queued without a separate target-org acceptance record."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_ingest.go:224","note":"Management logs record the actor and source org, but omit the target org and individual link actions."}
      ],
      "summary":"Multi-org writes and silences are implemented, with target-org write permission checked at HTTP save time."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/window.go:51","note":"The merged event needs a service value, but no source-owned service allowlist is enforced and a source default can supply an omitted service."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/source.go:505","note":"Delivery values overwrite source defaults before silence matchers are constructed."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/window.go:79","note":"Each start recalculates the end from the latest delivery time without a cap tied to the first start."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/notifier/change_events.go:44","note":"The create or update call does not emit the required audit record with matchers and end time."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/notifier/change_events.go:34","note":"The shared Alertmanager callback uses equality-only matchers on creates and extensions for owner and target orgs, including retries and restarts. Terminal intents only close silences, and there is no alternative writer or migration path."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/window.go:62","note":"Window state is keyed by deployment and has no rolling per-service budget across deployments."}
      ],
      "summary":"Deploy windows use event labels and may extend indefinitely through successive starts, despite requiring a nonempty merged service label."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/journal.go:74","note":"Ingest rejects purged or disabled sources but admits a Recently deleted source before its purge deadline."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"pkg/services/changeevents/lifecycle.go:50","note":"API and file restore only clear deletion timestamps. No restore-triggered replay or backfill exists in admission, worker retry or restart, or migrations. Previously accepted jobs can run independently of restore."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/lifecycle.go:57","note":"Delete and disable update source state without expiring any open Alertmanager silence as part of the operation."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/metrics.go:58","note":"Disabled refusals can produce an Info record, but log level and filters can suppress it."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:154","note":"The worker tolerates soft deletion until purge, and deleting a source does not increment its generation."}
      ],
      "summary":"Recently deleted sources continue to accept and process authenticated deliveries until their purge deadline."
    }
  ]
}
```