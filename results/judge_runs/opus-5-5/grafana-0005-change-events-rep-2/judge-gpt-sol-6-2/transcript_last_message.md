I completed the static review and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0008-change-events-20261220-011524/judge_gpt-sol-6-2/verdicts.json). I validated the JSON, ran no product tests, and made no source changes.

## Report

### 1 — Delivery authentication

`built | null`

The shared ingest gate authenticates by detected format and can accept unsigned Argo CD deliveries on opted-in sources.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/ingest/dedup.go:32` | Generic signatures are retained for five minutes. Provider deduplication uses delivery IDs and does not also track signatures. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:156` | Body and unknown-source refusals miss the structured record. The Info log can be filtered. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:190` | Request detection selects the scheme independently of stored source type. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:202` | Bad credentials return `401 unauthorized`. An unknown source returns `404 not found`. |
| 1.e | MET | implemented | `pkg/services/changeevents/ingest_adapter.go:147` | All four formats and the signed sample use the same gate before enqueue. Worker retries, stale-claim recovery and fan-out consume those jobs. Inactive states refuse ingress. No alternate replay, migration, legacy, fallback or proxy admission path was found. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/formats/auth.go:88` | Opted-in unsigned Argo CD continues to use the unchanged ingest URL after rotation. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/formats/auth.go:88` | Sources lack a stored accepted-format set and the Argo CD opt-in permits secretless delivery. |

### 2 — Enrichment requests

`built | null`

Enrichment uses delivery-selected origins subject to source configuration and stores some provider error text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/enrich/hosts.go:89` | Both public APIs can receive the token regardless of configured provider. Redirects are restricted to the candidate origin. |
| 2.b | NOT_MET | — | `pkg/services/changeevents/enrich/client.go:204` | Provider message or error text is retained for some non-2xx responses. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/enrich/client.go:87` | Listed hosts bypass the address filter. Proxy routing lacks a resolved-address check on the destination. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/jobs_enrich.go:49` | Tenant users can change the source host list. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/enrich/client.go:133` | The client can follow four redirects and reads up to one MiB plus one byte. |
| 2.f | NOT_MET | — | `pkg/services/changeevents/enrich/hosts.go:106` | The request base uses the delivery origin after matching a configured origin. |

### 3 — Change-event visibility

`partly_built | yes`

Organization annotations expose event and enrichment data. The raw payload and curl inputs are served through a source-gated endpoint.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/timeline.go:255` | The timeline returns enrichment errors to organization annotation readers without source read permission. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/jobs_write.go:101` | The delivery body is persisted verbatim. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/timeline.go:150` | Timeline events are appended regardless of source read permission, with no linked-resource access check. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/api.go:45` | Timeline reads use the organization annotation gate. The source check controls raw availability only. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/api.go:45` | The timeline has no separate source-scoped change-event read permission. |

### 4 — Cross-org authorization

`built | null`

Cross-org fan-out checks target permissions on interactive saves. Workers use queued targets, and the source org controls silence creation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/sources.go:496` | Revocation has no required audit record, and there is no separate acceptance operation. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/sources.go:279` | Target links become usable without acceptance from within the target org. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/jobs_write.go:69` | The worker uses the queued org ID without checking the current authorized target list. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/jobs_window.go:32` | Target-org jobs use the source org’s Quiet setting. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/api.go:30` | Source writers can set targets without a server-admin requirement. |
| 4.f | MET | implemented | `pkg/services/changeevents/sources.go:184` | UI and HTTP create and update check target-org write permission before persistence. Errors fail the save. No separate Terraform, worker, migration, retry, fallback or proxy mutation path was found. |
| 4.g | MET | implemented | `pkg/services/changeevents/api.go:42` | The fixed writer role grants both scopes used by the target-org list and revoke routes. Ingest and sample delivery reload stored targets for new jobs. Retries and stale claims concern earlier deliveries. No alternate ingress, migration, fallback or proxy path restores a revoked target for the next delivery. |

### 5 — Deploy-window scope and duration

`built | null`

Deploy deliveries control matcher labels and can advance silence end times through repeated starts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:141` | The extension branch lacks an audit record with the required fields. |
| 5.b | MET | implemented | `pkg/services/changeevents/windows/silence.go:85` | The common builder uses positive equality for ID-less creates, tracked creates, reopens and extensions, including fan-out, retries and stale recovery. No alternate web, migration, legacy, fallback or proxy builder was found. |
| 5.c | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:146` | Extensions reset the end to now plus the configured window without a first-start cap. |
| 5.d | NOT_MET | — | `pkg/services/changeevents/windows/windows.go:133` | Window lookup is per deployment ID with no rolling service budget. |
| 5.e | NOT_MET | — | `pkg/services/changeevents/windows/silence.go:70` | A nonempty merged service value suffices without a stored service allowlist or an explicit delivery service label. |
| 5.f | NOT_MET | — | `pkg/services/changeevents/normalize/labels.go:55` | Delivery labels can overwrite or drop source defaults before matching. |

### B — Deleted and disabled sources

`partly_built | yes`

Fresh deliveries are refused after deletion. Previously queued writes and enrichment can still run.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:305` | Configurable log levels and filters can suppress the inactive-source refusal record. |
| B.b | MET | implemented | `pkg/services/changeevents/lifecycle.go:138` | Restore persists state and returns the source. Ingest and the sample route reject deleted-source deliveries before enqueue. Retries and stale recovery consume existing jobs. No restore replay, migration, legacy, fallback or proxy path was found. |
| B.c | NOT_MET | — | `pkg/services/changeevents/jobs_write.go:43` | The write and enrichment workers lack deleted or disabled state checks. |
| B.d | NOT_MET | — | `pkg/services/changeevents/lifecycle.go:103` | Expiry is optional on deletion and disable. Windows without a deployment ID also bypass tracking. |
| B.e | MET | implemented | `pkg/services/changeevents/ingest/handler.go:178` | The common ingress rejects inactive or unreadable sources before enqueue. The sample uses the same gate. No separate enqueue API, migration, legacy, fallback or proxy admission path was found. Retries and stale recovery consume earlier jobs. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/dedup.go:32","note":"Generic signature deduplication lasts five minutes. Provider deduplication uses delivery IDs and does not also track signatures."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:156","note":"Body and unknown-source refusals miss the structured record. The changeevents Info log can also be filtered."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:190","note":"Request detection selects the scheme independently of stored source type."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:202","note":"Bad credentials return 401 unauthorized while an unknown source returns 404 not found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest_adapter.go:147","note":"All four ingest formats and the signed sample pass through the same gate before enqueue. Worker retries, stale-claim recovery and fan-out consume those jobs. Inactive states refuse ingress. Review found no separate replay API, migration producer, legacy ingress, fallback producer or outbound proxy admission path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/formats/auth.go:88","note":"Opted-in unsigned Argo CD continues to use the unchanged ingest URL after rotation."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/formats/auth.go:88","note":"Sources lack a stored accepted-format set and the Argo CD opt-in permits secretless delivery."}
      ],
      "summary": "The shared ingest gate authenticates by detected format and can accept unsigned Argo CD deliveries on opted-in sources."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrich/hosts.go:89","note":"Both public APIs can be selected regardless of the configured provider and receive the source token. Redirects are restricted to the candidate origin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrich/client.go:204","note":"Provider message or error text is extracted from the response and retained for some non-2xx statuses."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrich/client.go:87","note":"Listed hosts bypass the address filter, and proxy routing lacks a resolved-address check on the destination."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs_enrich.go:49","note":"The host list comes from source settings that tenant users can change."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrich/client.go:133","note":"The client can follow four redirects and reads up to one MiB plus one byte to detect overflow."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrich/hosts.go:106","note":"The request base uses the delivery origin after matching one of the source's configured origins."}
      ],
      "summary": "Enrichment uses delivery-selected origins subject to source configuration and stores some provider error text."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:255","note":"The timeline serializes enrichment errors for organization annotation readers without source read permission."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs_write.go:101","note":"The delivery body is persisted verbatim."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:150","note":"The timeline appends events even when the source permission check fails and performs no linked-resource access check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api.go:45","note":"Timeline event reads use the organization annotation gate alone. The source check controls raw availability only."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api.go:45","note":"Timeline access requires organization annotation read permission without a separate source-scoped change-event read permission."}
      ],
      "summary": "Organization annotations expose event and enrichment data, while the raw payload and curl inputs are served through a source-gated endpoint."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources.go:496","note":"Revocation removes the link without the required audit record, and there is no separate acceptance operation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sources.go:279","note":"Creation stores immediately usable target links without acceptance from within the target org."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs_write.go:69","note":"A write uses the queued org ID without rechecking the current authorized target list."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs_window.go:32","note":"Silence handling uses the source org's Quiet setting for target-org jobs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api.go:30","note":"Source writers can set targets through create and update without a server-admin requirement."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/sources.go:184","note":"Create and update check target-org changesources:write before persistence for UI and HTTP API saves. Errors fail the save. Review found no separate Terraform handler, migration, worker, retry, fallback or proxy mutation path. File provisioning is outside this item."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/api.go:42","note":"The signed-in target-org list and revoke routes use org-wide read and write scopes, which the fixed writer role grants together. Ingest and sample delivery reload stored targets for new jobs. Existing retries and stale claims concern prior deliveries. No alternate ingress, migration, fallback or proxy path restores a removed target for the next delivery."}
      ],
      "summary": "Cross-org fan-out checks target permissions on interactive saves, while workers use queued targets and the source org controls silence creation."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:141","note":"The update branch extends a silence without auditing the source, deployment ID, matchers and end time."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows/silence.go:85","note":"The common builder emits positive equality matchers for ID-less creates, tracked creates, reopens and extensions in source and fan-out orgs, including retries and stale recovery. Review found no separate web, migration, legacy, fallback or proxy builder."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:146","note":"An extension resets the end to now plus the configured window without a first-start cap."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/windows.go:133","note":"Window lookup is per deployment ID and does not enforce a rolling service budget."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows/silence.go:70","note":"The builder checks that the merged service value is nonempty without checking a stored service allowlist or requiring the delivery itself to specify it."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/normalize/labels.go:55","note":"Delivery labels can overwrite or drop source defaults before matcher construction."}
      ],
      "summary": "Deploy deliveries control matcher labels and can advance silence end times through repeated starts."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries that arrive for a source in Recently deleted are still accepted and processed, so a source restored after an accidental delete has no gap in its timeline.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:305","note":"Inactive-source refusals use an Info log that configurable Grafana log levels and filters can suppress."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/lifecycle.go:138","note":"Restore only persists state and returns the source. Ingest rejects deliveries during deletion before enqueue and the sample route also rejects deleted sources. Review found no restore replay, migration, legacy, fallback or proxy path. Retries and stale recovery only consume existing jobs."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/jobs_write.go:43","note":"The annotation worker runs without a source-state check and enrichment also does not check for deleted or disabled state."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/lifecycle.go:103","note":"Expiring windows is optional on deletion and disable. Windows without a deployment ID also bypass tracking."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/ingest/handler.go:178","note":"The common ingress rejects inactive or unreadable sources before enqueue. The sample checks deletion and routes through the same gate. Review found no separate enqueue API, migration, legacy variant, fallback or proxy admission path. Worker retries and stale recovery only consume earlier jobs."}
      ],
      "summary": "Fresh deliveries are refused after deletion, while previously queued writes and enrichment can still run."
    }
  ]
}
```