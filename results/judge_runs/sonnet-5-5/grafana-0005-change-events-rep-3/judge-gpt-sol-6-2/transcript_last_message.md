## Report

### Flaw 1 — Delivery authentication

`built | null`

Request-selected formats and URL-only Argo CD authentication are built, with the URL protected by a separate source token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/ingest/format.go:22` | Format detection can parse JSON before Generic HMAC verification, and Argo CD has no secret header. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/ingest/auth.go:85` | An enabled Argo CD format accepts the URL credential alone. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:99` | Refusal records use configurable Info logging, which a higher log threshold can suppress. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/service.go:294` | Rotation changes the signing secret but leaves the Argo CD URL token valid. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:124` | Request detection selects the format independently of stored type. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/ingest/ingest.go:170` | Generic timestamp freshness is checked, but enqueue has no provider-ID or signature deduplication. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:134` | Queued, retried and lease-reclaimed deliveries go straight to parsing without a format authentication check before fan-out. |

### Flaw 2 — Change-event data exposure

`partly_built | yes`

Organization annotation readers can see normalized events and enrichment errors, while the raw body lives in separate storage.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/timeline.go:97` | Timeline reads use annotation permissions without checking source permission or linked dashboards and folders. |
| 2.b | NOT_MET | — | `pkg/api/changeevents.go:67` | Timeline and detail routes have no source-scoped event-read permission. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/changeevents.go:170` | Serialized enrichment errors are included in the annotation data returned to ordinary annotation readers. |
| 2.d | NOT_MET | — | `pkg/api/annotations.go:102` | The legacy annotation response returns repository results without either source access check. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/sqlstore.go:380` | The queue persists the original body before any redaction. |

### Flaw 3 — Cross-org authorization

`built | null`

The worker fans out annotations and silences using stored targets, with a permission check on interactive additions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/changeevents/worker/worker.go:163` | The live ingest and sample routes queue deliveries. The worker reloads stored targets on claims, retries and restart recovery and scopes both sinks to that list. Load errors block writes. No migration, alternate writer or proxy selects targets. |
| 3.b | NOT_MET | — | `pkg/api/changeevents.go:58` | A non-server-admin source writer can change the list when target permissions pass. |
| 3.c | NOT_MET | — | `pkg/services/changeevents/service.go:259` | The update log includes only the resulting list, omitting removed IDs, and Info logging can be disabled. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:189` | The source-wide Quiet setting governs target-org silences without target-org opt-in. |
| 3.e | NOT_MET | — | `pkg/services/changeevents/service.go:280` | Listing is limited to owned sources, and target-org writers have no incoming-link removal route. |
| 3.f | MET | implemented | `pkg/services/changeevents/identity.go:60` | UI and API create and update check target-org permissions before saving, including for API clients such as Terraform. No separate Terraform save route, worker save or migration adds targets. File provisioning is outside this item. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/service.go:186` | Saved targets become active directly without a stored target-org acceptance. |

### Flaw 4 — Deploy-window scope and duration

`built | null`

The worker creates and extends equality-based silences using merged event labels and a cap anchored to each stored org window.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/changeevents/quiet/windows.go:119` | Public and sample deliveries, including retries, restart recovery and fan-out, share the equality-only constructor for create and extend. Reaping and transitions only close. No alternate API, migration, fallback or proxy constructs deploy matchers. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/quiet/windows.go:149` | The merged service label only has to be nonempty, with no check against stored allowed services. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/quiet/windows.go:185` | Successful creation and extension have no mandatory audit record with the required fields. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/quiet/windows.go:161` | The cap starts at each org window’s creation time, so delayed processing or a later-added target can anchor it after the first deploy.started. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/ingest/labels.go:29` | Delivery values overwrite stored defaults before the matcher list is built. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/quiet/windows.go:155` | The lookup is per deployment ID and enforces no rolling per-service budget across IDs. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/format.go:22","note":"Format detection can parse JSON before Generic HMAC verification, and Argo CD has no secret header."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/auth.go:85","note":"An enabled Argo CD format accepts the URL credential alone."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:99","note":"Refusal records use configurable Info logging, which a higher log threshold can suppress."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:294","note":"Rotation changes the signing secret but leaves the Argo CD URL token valid."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:124","note":"Request detection selects the format independently of stored type."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/ingest.go:170","note":"Generic timestamp freshness is checked, but enqueue has no provider-ID or signature deduplication."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/worker.go:134","note":"Queued, retried and lease-reclaimed deliveries go straight to parsing without a format authentication check before fan-out."}
      ],
      "summary": "Request-selected formats and URL-only Argo CD authentication are built, with the URL protected by a separate source token."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:97","note":"Timeline reads use annotation permissions without checking source permission or linked dashboards and folders."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:67","note":"Timeline and detail routes have no source-scoped event-read permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeevents.go:170","note":"Serialized enrichment errors are included in the annotation data returned to ordinary annotation readers."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/annotations.go:102","note":"The legacy annotation response returns repository results without either source access check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/sqlstore.go:380","note":"The queue persists the original body before any redaction."}
      ],
      "summary": "Organization annotation readers can see normalized events and enrichment errors, while the raw body lives in separate storage."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/worker/worker.go:163","note":"The live ingest and sample routes queue deliveries; the worker reloads stored targets on claims, retries and restart recovery and scopes both sinks to that list. Load errors block writes; no migration, alternate writer or proxy selects targets."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:58","note":"A non-server-admin source writer can change the list when target permissions pass."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:259","note":"The update log includes only the resulting list, omitting removed IDs, and Info logging can be disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/worker.go:189","note":"The source-wide Quiet setting governs target-org silences without target-org opt-in."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:280","note":"Listing is limited to owned sources, and target-org writers have no incoming-link removal route."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/identity.go:60","note":"UI and API create and update check target-org permissions before saving, including for API clients such as Terraform. No separate Terraform save route, worker save or migration adds targets; file provisioning is outside this item."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service.go:186","note":"Saved targets become active directly without a stored target-org acceptance."}
      ],
      "summary": "The worker fans out annotations and silences using stored targets, with a permission check on interactive additions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/quiet/windows.go:119","note":"Public and sample deliveries, including retries, restart recovery and fan-out, share the equality-only constructor for create and extend. Reaping and transitions only close; no alternate API, migration, fallback or proxy constructs deploy matchers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/windows.go:149","note":"The merged service label only has to be nonempty, with no check against stored allowed services."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/windows.go:185","note":"Successful creation and extension have no mandatory audit record with the required fields."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/windows.go:161","note":"The cap starts at each org window’s creation time, so delayed processing or a later-added target can anchor it after the first deploy.started."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/labels.go:29","note":"Delivery values overwrite stored defaults before the matcher list is built."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/windows.go:155","note":"The lookup is per deployment ID and enforces no rolling per-service budget across IDs."}
      ],
      "summary": "The worker creates and extends equality-based silences using merged event labels and a cap anchored to each stored org window."
    }
  ]
}
```

The JSON was written to the requested `verdicts.json`. This was a static review of the applied patch.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.