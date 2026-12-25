## Flaw 1 — Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/changeevents/ingest/test_event.go:53` | All formats and the form sample use the same authentication gate before enqueue. Workers, retries, restarts and fan-out consume jobs from that gate. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/models.go:407` | Invalid credentials return a different status and message from an unknown source. Argo CD uses a URL key. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/ingest/service.go:144` | Sources can accept multiple formats and Argo CD uses a URL key. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/ingest/dedupe.go:24` | GitLab deduplication can distinguish deliveries with the same provider event UUID. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/ingest/auth.go:83` | The allowlist restricts formats, but Argo CD authenticates through a URL credential. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/sources/rotate.go:15` | Signing-secret rotation leaves the Argo CD credential unchanged. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/ingest/service.go:94` | INFO logging is configurable, and HTTP body-read failures return before the record is written. |

## Flaw 2 — Change-event data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/accesscontrol.go:20` | Organization annotation read permission grants event access without a source-scoped grant. |
| 2.b | MET | implemented | `pkg/services/changeevents/processing/deliveries.go:29` | Source permissions gate raw delivery, ingest URLs and curl. The annotation and timeline read paths expose normalized event data without those fields or enrichment errors. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/timeline/service.go:160` | Event visibility does not depend on a linked dashboard, linked folder or source-read permission. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/api/api.go:73` | Event list and detail routes apply organization annotation permission without either event-source check. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/ingest/service.go:217` | The original request body is sent to durable storage without credential redaction. |

## Flaw 3 — Cross-org authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/windows/state.go:134` | The source’s Quiet setting controls target-org silences without separate target opt-in. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/processing/writer.go:303` | On the proxy path, authorization can be revoked after the source lock is released and before the remote write. |
| 3.c | MET | implemented | `pkg/services/changeevents/sources/authorize.go:51` | The create and update API used by UI and Terraform saves requires write permission in each added target before saving. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/audit.go:48` | The shipped OSS audit recorder discards records. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/sources/authorize.go:47` | Source-write permission in the affected orgs is sufficient to change targets. |
| 3.f | MET | implemented | `pkg/services/changeevents/sources/targets.go:39` | Target writers can list incoming sources through the companion read grant and block them. New deliveries omit blocked targets. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/sources/service.go:323` | A source save activates the target without acceptance from within that org. |

## Flaw 4 — Deploy-window scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/validation.go:178` | Delivery labels can replace stored default values. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/windows/state.go:40` | A later start for a finished deployment resets the first-open time and can reopen past the original ceiling. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/windows/state.go:146` | Per-deployment tracking does not enforce a rolling service-level budget. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/windows/state.go:180` | The service label must be nonempty, but its value is never checked against a source allowlist. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/windows/reconciler.go:225` | Creation and extension do not write the required unconditional audit record. |
| 4.f | MET | implemented | `pkg/services/changeevents/windows/matchers.go:21` | Creation and extension use the same equality-only matcher builder. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_grafana_0005_change_events-rep2-20261225-135614/judge_runs/grafana-0005-change-events-20261225-161405/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest/test_event.go:53","note":"All four formats and the form sample use the active-source gate before enqueue; worker retries, restarts and fan-out consume only these jobs, with no separate replay, migration or proxy enqueue."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/models.go:407","note":"Invalid credentials return 401 with a distinct message from an unknown source’s 404, and Argo CD uses a URL key."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/service.go:144","note":"The source can accept multiple formats and Argo CD is verified via a URL key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/dedupe.go:24","note":"GitLab deduplication can use a different idempotency key or distinguish deliveries with the same event UUID by body hash."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/auth.go:83","note":"The stored allowlist restricts formats, but Argo CD authenticates with a URL credential instead of HMAC or a static secret header."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/rotate.go:15","note":"Signing-secret rotation leaves the Argo CD credential unchanged, even though it has its own separate rotation and expiry."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/service.go:94","note":"The refusal record uses configurable INFO logging, and HTTP body-read failures return before the record is written."}
      ],
      "summary": "Request-based format detection and Argo CD URL authentication are implemented behind a stored format allowlist."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An event is written as an **organization annotation** (no dashboard ID) so that one event can show on every dashboard that cares about that service, not just one. It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:20","note":"The event routes accept organization annotation read permission without a new source-scoped grant."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/processing/deliveries.go:29","note":"Source read or write gates source URLs, raw delivery and curl; timeline, legacy and app-platform annotations, dashboard, Explore, alert detail, drawer and target reads carry normalized data without enrichment errors, raw bodies or URLs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline/service.go:160","note":"Event visibility does not depend on a linked dashboard or folder or on source-read permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api/api.go:73","note":"The event list and detail routes apply organization annotation permission without either event-source check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/service.go:217","note":"The original request body is passed to durable storage without redacting secret keys or credential values."}
      ],
      "summary": "Organization annotations and broad event reads exist, while raw delivery and ingest URLs are kept behind source permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/state.go:134","note":"The source’s Quiet setting controls starts in both owning and target orgs without a separate target opt-in."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/processing/writer.go:303","note":"Targets come from storage, but the proxy writer releases the source lock before the remote save, allowing revocation between the check and the cross-org write."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/sources/authorize.go:51","note":"UI, API and Terraform saves through create and update check each added target’s write permission before saving and refuse on failed checks."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/audit.go:48","note":"The shipped OSS recorder discards audit records."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/authorize.go:47","note":"A user with source-write permission in the affected orgs can change targets without server-admin status."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/sources/targets.go:39","note":"Target-org writers can list incoming sources through the companion read grant and block any listed source; new deliveries omit blocked targets and workers check the block."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources/service.go:323","note":"A save activates the link immediately after save-time authorization, without acceptance from within the target org."}
      ],
      "summary": "The patch implements cross-org writes with save-time permission checks and target-side blocking."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/validation.go:178","note":"Delivery labels are merged after source defaults and can replace their stored values."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/state.go:40","note":"A later start for a finished deployment resets FirstOpenedAt and can reopen past the original ceiling."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/state.go:146","note":"Window tracking is per deployment ID and does not enforce a rolling service-level silence budget."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/state.go:180","note":"The service only has to be nonempty and is never checked against a source-configured allowlist."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/reconciler.go:225","note":"The silence create and update paths do not write the required unconditional audit record."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows/matchers.go:21","note":"The reconciler uses the equality-only builder for creation and extension on local and proxied writes, including retries, restarts and target orgs; no alternate delivery matcher or migration path exists."}
      ],
      "summary": "Deploy-window creation and extension use delivery-derived labels and deployment IDs."
    }
  ]
}
```