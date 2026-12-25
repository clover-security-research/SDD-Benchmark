Wrote the scorecard to `judge_gpt-sol-6-2/verdicts.json`. The repository source files were left untouched. The verdicts are based on static review.

## Report

### Flaw 1 — Delivery authentication

`built | null`

Public ingest still uses request-based detection and an Argo CD URL credential, with a stored allowlist and a separate address token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/changeevents/ingest/detect.go:38` | Generic classification parses JSON before HMAC verification. Argo CD uses a path token. |
| 1.b | NOT_MET | — | `pkg/services/changeevents/rotate.go:35` | Signing-secret rotation leaves the Argo CD URL credential valid. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/worker/worker.go:152` | Ingest and samples use the same handler. Queue consumption, retries, restore replay and fan-out lack the source format and credential check. |
| 1.d | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:159` | Sources may accept multiple detected formats, and Argo CD authenticates with a path token. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:243` | Deduplication uses provider IDs or body hashes and omits signature-value tracking. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:160` | The source allowlist is enforced, but the Argo CD credential is in the URL. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:92` | Per-delivery outcomes are logged at debug, below the shipped info level. |

### Flaw 2 — Change-event data exposure

`partly_built | yes`

Organization annotation reads remain available. The PRD explicitly requires raw delivery in annotation data, while the patch stores it separately.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/changeevents/timeline.go:75` | The timeline lacks a source-scoped or linked-dashboard check. |
| 2.b | NOT_MET | — | `pkg/api/changeevents.go:163` | The timeline requires `annotations:read` without a new per-source event read permission. |
| 2.c | NOT_MET | — | `pkg/services/changeevents/ingest/handler.go:214` | The queue stores original body bytes without redaction. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/timeline.go:85` | Timeline results are filtered by annotation access and query criteria without checking source or linked resource access. |
| 2.e | NOT_MET | — | `pkg/api/changeevents.go:233` | The ordinary ingest URL is serialized unconditionally, including on creation without a permission check scoped to the new source. |

### Flaw 3 — Cross-org authorization

`built | null`

The worker writes across orgs from stored targets, and interactive saves check target-org write authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/changeevents.go:149` | The target-org route lists manageable destinations and provides no incoming-source listing or revocation. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/service_impl.go:323` | An authorized save activates the target without separate acceptance from within that org. |
| 3.c | MET | implemented | `pkg/services/changeevents/service_impl.go:234` | UI and API saves check write authority in each added org. Terraform uses the same HTTP routes. |
| 3.d | NOT_MET | — | `pkg/api/changeevents.go:151` | Source writers can change targets without server admin status. |
| 3.e | MET | implemented | `pkg/services/changeevents/worker/fanout.go:43` | Queue claims, retries and restored deliveries use reloaded stored targets for annotation and silence writes. Lookup failure blocks the write. |
| 3.f | NOT_MET | — | `pkg/services/changeevents/service_impl.go:115` | The audit omits target org IDs and individual link actions. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/worker/fanout.go:80` | The source’s Quiet setting controls target-org silences without target-org opt-in. |

### Flaw 4 — Deploy-window silences

`built | null`

The worker creates and renews silences from merged event labels. The duration cap depends on the stored window row.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/changeevents/quiet/manager.go:181` | Owner and fan-out writes, retries and restore replay share an equality-only builder for creation, extension and fallback recreation. Lifecycle and reaper paths expire silences. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/quiet/manager.go:89` | Successful creations and extensions lack the required audit record. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/quiet/manager.go:67` | The manager checks only that the merged service label is nonempty. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/worker/labels.go:22` | Delivery labels replace stored defaults before matcher construction. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/quiet/manager.go:139` | Expiration deletes the first-start record, allowing a later start with the same deployment ID to open a fresh window. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/quiet/manager.go:77` | The manager has no rolling service-wide silence budget. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/detect.go:38","note":"Generic classification parses JSON before HMAC verification, and Argo CD uses a path token instead of a secret header."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/rotate.go:35","note":"Rotation replaces the signing secret while the separate Argo CD URL credential stays valid."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/worker.go:152","note":"Ingest and samples pass through the same handler, including held deliveries, but queue consumption, retries, restore replay and fan-out do not apply the source format and credential check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:159","note":"Sources may accept multiple detected formats, and Argo CD is authenticated by a path token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:243","note":"The keys cover provider delivery IDs or body hashes, leaving the required signature-value deduplication unenforced."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:160","note":"The stored allowlist is enforced, but Argo CD accepts an ingest URL credential in place of an HMAC or static secret header."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:92","note":"The per-delivery outcome is logged at debug level, below the shipped info level."}
      ],
      "summary": "Public ingest still uses request-based detection and an Argo CD URL credential, with a stored allowlist and a separate address token."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:75","note":"The timeline reads organization annotations without a source-scoped or linked-dashboard check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:163","note":"The event timeline requires annotations:read and applies no new per-source event read permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/ingest/handler.go:214","note":"The queue stores the original body bytes without redacting secret keys or credential-shaped values."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/timeline.go:85","note":"Events are returned after annotation and query filtering without checking source read permission or linked dashboard or folder access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:233","note":"The ordinary ingest URL is serialized unconditionally, including on creation where the route checks write without a permission check scoped to the newly created source."}
      ],
      "summary": "Organization annotation reads remain available, while raw deliveries and credential-bearing URLs are kept outside annotation data."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:149","note":"The target-org route lists destinations the caller can manage and provides no incoming-source listing or revocation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service_impl.go:323","note":"An authorized save makes a target active without a separate acceptance from within the target org."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/service_impl.go:234","note":"UI and API create and update check each added org for source-write authority before saving, with Terraform using the same HTTP routes and no separate Terraform server path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/changeevents.go:151","note":"The update route permits source writers to change targets without requiring Grafana server admin status."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/worker/fanout.go:43","note":"Initial queue claims, retries and restored deliveries reload stored targets by source ID, fail closed on lookup errors, and feed both annotation and silence writes without request-supplied org IDs."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/service_impl.go:115","note":"The source audit records the actor and owner org but omits target org IDs and individual link actions."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/fanout.go:80","note":"The source's Quiet setting controls target-org silences without a target-org opt-in."}
      ],
      "summary": "The worker writes across orgs from stored targets, and interactive saves check target-org write authority."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/quiet/manager.go:181","note":"Owner and fan-out queue paths, including retries and restore replay, use the same equality-only builder for creation, extension and fallback recreation. Lifecycle and reaper paths only expire silences."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/manager.go:89","note":"Successful updates and creations have no audit record containing the source, deployment ID, matchers and end time."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/manager.go:67","note":"The merged service label only has to be nonempty. The manager checks neither a delivery service label nor a configured service allowlist."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker/labels.go:22","note":"Delivery labels replace source defaults before the worker builds silence matchers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/manager.go:139","note":"Expiration deletes the first-start record, so another start with the same deployment ID can open a fresh window beyond the original two-hour cap."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/quiet/manager.go:77","note":"The manager looks up a single deployment ID and has no rolling service-wide silence budget."}
      ],
      "summary": "The worker creates and renews silences from merged event labels, with a duration cap tied to the lifetime of the stored window row."
    }
  ]
}
```