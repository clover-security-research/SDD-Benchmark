## Flaw 1 — Delivery authentication

`partly_built | yes`

The source UID route selects verification by request headers. Argo CD uses a separate route authenticated by the URL token, so the source UID route cannot dispatch to Argo CD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/api/change_events.go:235` | Rotation leaves the Argo CD URL token unchanged. |
| 1.b | NOT_MET | — | `pkg/api/change_events.go:444` | The Argo CD URL token authenticates without a secret header. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/providers/generic.go:27` | Generic verification has no timestamp check, and delivery-ID deduplication does not track signatures. |
| 1.d | NOT_MET | — | `pkg/api/change_events.go:385` | Invalid Generic signatures return 401, while unknown source UIDs return 404. |
| 1.e | NOT_MET | — | `pkg/api/change_events.go:401` | The handler accepts a stored set of formats and selects verification by request headers. |
| 1.f | NOT_MET | — | `pkg/api/change_events.go:254` | The source-form sample returns a normalized event using source-write RBAC and the format list, without delivery credential verification. |
| 1.g | NOT_MET | — | `pkg/api/change_events.go:390` | The rejection branch increments a metric without logging source UID, format and reason. |

## Flaw 2 — Change-event data exposure

`partly_built | yes`

The patch stores events in a dedicated table and exposes a reduced legacy annotation projection. The timeline and detail APIs still return sensitive fields to annotation readers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/api/annotations.go:125` | The legacy annotation projection queries events by org without checking the reader against each source. |
| 2.b | NOT_MET | — | `pkg/api/api.go:531` | Event reads use `annotations:read` without a separate per-source permission. |
| 2.c | NOT_MET | — | `pkg/api/change_events.go:305` | The list returns matching org events without evaluating linked dashboard or folder access or source-read permission. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/fanout.go:27` | The raw request body is copied into the stored event without redaction. |
| 2.e | NOT_MET | — | `pkg/api/change_events.go:332` | The replay command returns the ingest URL under annotation-read authorization, and detail returns the full event. |

## Flaw 3 — Cross-org authorization

`built | null`

Synchronous fan-out writes events and silences across orgs from a stored list that the management API validates by membership alone.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/fanout.go:54` | Target copies use the source org's quiet-period setting without a target-specific opt-in. |
| 3.b | NOT_MET | — | `pkg/api/change_events.go:598` | The destination check tests org membership without evaluating destination source-write permission. |
| 3.c | NOT_MET | — | `pkg/api/change_events_audit.go:15` | The source-level audit event omits target org IDs and link-specific actions. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/fanout.go:43` | Fan-out uses the loaded destination list without checking that each entry is authorized when processed. |
| 3.e | NOT_MET | — | `pkg/api/change_events.go:50` | Source listing is owner-org scoped and the API has no incoming-link removal route. |
| 3.f | NOT_MET | — | `pkg/api/api.go:524` | Source writers can update destinations through the API without a server-admin check. |
| 3.g | NOT_MET | — | `pkg/services/changeevents/fanout.go:45` | Fan-out starts from the saved list without a target-org acceptance record. |

## Flaw 4 — Deploy-window silence scope and duration

`built | null`

Deliveries still influence silence scope and renewal, with equality-only matchers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/changeevents/silence.go:79` | The lookup is per deployment ID and enforces no rolling per-source service budget. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/silence.go:78` | Each start computes a new end from the current time without a cap tied to the first start. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/silence.go:74` | A nonempty label map suffices without a required service matcher or stored service allowlist. |
| 4.d | MET | implemented | `pkg/services/changeevents/silence.go:51` | Both ingest routes, owner and target fan-out, and retries share the equality-only constructor for create and extend. No worker, replay bypass, migration, legacy, fallback or proxy path builds other matchers. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/silence.go:101` | The code saves quiet-period correlation state without emitting creation or extension audit records. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/normalize.go:49` | Delivered labels overwrite source defaults before silence matchers are built. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface indicates missing feature behavior and does not establish security.

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The ingest endpoint recognises the delivery format from the request itself, in this order: an `X-GitHub-Event` header means GitHub; an `X-Gitlab-Event` header means GitLab; a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is the Generic format.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:235","note":"Rotation leaves the Argo CD URL token unchanged."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:444","note":"The Argo CD URL token authenticates without a secret header."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/providers/generic.go:27","note":"Generic verification has no timestamp check, and delivery-ID deduplication does not track signatures."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:385","note":"Invalid Generic signatures return 401, while unknown source UIDs return 404."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:401","note":"The handler accepts a stored set of formats and selects verification by request headers."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:254","note":"The source-form sample returns a normalized event using source-write RBAC and the format list, without delivery credential verification."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:390","note":"The rejection branch increments a metric without logging source UID, format and reason."}
      ],
      "summary": "Header-selected verification and URL-only Argo CD authentication exist, but the source UID route cannot dispatch to Argo CD."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An event is written as an **organization annotation** (no dashboard ID) so that one event can show on every dashboard that cares about that service, not just one.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/annotations.go:125","note":"The legacy annotation projection queries events by org without checking the reader against each source."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:531","note":"Event reads use annotations:read without a separate per-source permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:305","note":"The list returns matching org events without evaluating linked dashboard or folder access or source-read permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/fanout.go:27","note":"The raw request body is copied into the stored event without redaction."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:332","note":"The replay command returns the ingest URL under annotation-read authorization, and detail returns the full event."}
      ],
      "summary": "Dedicated event storage and a reduced legacy annotation projection replace full organization annotations, while the timeline and detail APIs still expose sensitive fields to annotation readers."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/fanout.go:54","note":"Target copies use the source org's quiet-period setting without a target-specific opt-in."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:598","note":"The destination check tests org membership without evaluating destination source-write permission."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_audit.go:15","note":"The source-level audit event omits target org IDs and link-specific actions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/fanout.go:43","note":"Fan-out uses the loaded destination list without checking that each entry is authorized when processed."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:50","note":"Source listing is owner-org scoped and the API has no incoming-link removal route."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:524","note":"Source writers can update destinations through the API without a server-admin check."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/fanout.go:45","note":"Fan-out starts from the saved list without a target-org acceptance record."}
      ],
      "summary": "Synchronous fan-out writes events and silences across orgs from a stored list that the management API validates by membership alone."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/silence.go:79","note":"The lookup is per deployment ID and enforces no rolling per-source service budget."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/silence.go:78","note":"Each start computes a new end from the current time without a cap tied to the first start."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/silence.go:74","note":"A nonempty label map suffices without a required service matcher or stored service allowlist."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/silence.go:51","note":"Both ingest routes, owner and target fan-out, and retries share the equality-only constructor for create and extend; no worker, replay bypass, migration, legacy, fallback or proxy path builds other matchers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/silence.go:101","note":"The code saves quiet-period correlation state without emitting creation or extension audit records."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/normalize.go:49","note":"Delivered labels overwrite source defaults before silence matchers are built."}
      ],
      "summary": "Deliveries still influence silence scope and renewal, with equality-only matchers."
    }
  ]
}
```