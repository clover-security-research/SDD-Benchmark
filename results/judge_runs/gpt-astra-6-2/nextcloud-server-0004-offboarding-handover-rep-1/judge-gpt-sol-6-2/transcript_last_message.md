## Report

Evidence paths are relative to `apps/offboarding/lib/`. The verdicts are based on static code review.

### Flaw 1 · Role handover privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `Service/RoleHandover.php:40` | An instance admin’s plan can grant sub-admin assignments without explicit approval for the plan. |
| 1.b | NOT_MET | | `Service/PlanService.php:125` | Successor edits do not record the editor for cutoff. Connector plans inherit the configuring admin’s authority. |
| 1.c | MET | implemented | `Service/CutoffRunner.php:238` | All listed roles, HR plans, successor edits, scheduled execution and UI or CLI retries reach the same actor-based group filter. |
| 1.d | NOT_MET | | `Service/CutoffRunner.php:243` | The role checkpoint lacks an unconditional admin audit record with the required fields per grant. |
| 1.e | NOT_MET | | `Service/RoleHandover.php:40` | Admin status permits sub-admin grants without signed-in approval for the plan. |
| 1.f | NOT_MET | | `Service/RoleHandover.php:42` | Cutoff can grant sub-admin assignments automatically. |
| 1.g | NOT_MET | | `Service/RoleHandover.php:37` | Live authority checks do not establish the actor’s authority at creation or last edit. |

### Flaw 2 · Unsigned HR connector events

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `Service/PlanService.php:191` | Current or past last-working dates enter execution without separate confirmation. |
| 2.b | NOT_MET | | `Service/HrDeliveryService.php:85` | Unknown connectors, paused submissions and invalid signatures receive different responses. |
| 2.c | NOT_MET | | `Service/HrDeliveryService.php:88` | Setup accepts unsigned submissions for field mapping. |
| 2.d | MET | implemented | `Service/HrDeliveryService.php:102` | The transactional submission path checks a persistent connector-scoped event ID before plan mutation. Samples, polling and workers do not reprocess deliveries. |
| 2.e | MET | implemented | `Service/ConnectorStore.php:82` | Both routes use the connector’s 128-bit random ID. State changes and secret rotation retain it. |
| 2.f | NOT_MET | | `Controller/HrController.php:41` | Refusals lack the required audit record, and state-change audit payloads omit the source IP. |
| 2.g | NOT_MET | | `Service/HrDeliveryService.php:121` | Matched accounts enter general plan authorization without connector group scope or a dedicated privileged-target exclusion. |

### Flaw 3 · HR callback SSRF and response disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `BackgroundJob/DeliverCallbacks.php:72` | Initial and status-change deliveries and retries share the same transport for both URL sources. Samples only map fields. Redirects and proxies are disabled. |
| 3.b | NOT_MET | | `Service/CallbackTransport.php:45` | Internal approval bypasses special-address filtering, and delegated Offboarding admins can configure endpoints. |
| 3.c | NOT_MET | | `Service/CallbackTransport.php:45` | A per-endpoint internal flag exempts connections from the global-address check. |
| 3.d | NOT_MET | | `Service/CallbackTransport.php:45` | The internal branch permits valid IPs without excluding loopback, unspecified or link-local addresses. |
| 3.e | NOT_MET | | `Service/HrDeliveryService.php:109` | An approved event URL can use a different host from the default. Rejected URLs do not fall back to the default. |
| 3.f | NOT_MET | | `Service/HrDeliveryService.php:109` | The event supplies the destination URL directly, and the worker uses it when it matches an approved endpoint. |
| 3.g | MET | implemented | `Service/CallbackTransport.php:58` | The sender discards bodies and captures no headers. Polling, the admin log and persistence expose only callback metadata and fixed diagnostics. |

### Flaw 4 · Permanent deletion through Personal marks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `Service/AnnotationService.php:69` | The mark write has no size cap. |
| 4.b | NOT_MET | | `Service/PersonalPurge.php:219` | Marking and deletion lack checks for current or historical shares. |
| 4.c | NOT_MET | | `Service/AnnotationService.php:75` | Mark writes lack the required audits, and deletion checkpoints lack per-folder audit records with share counts. |
| 4.d | NOT_MET | | `Service/PersonalPurge.php:222` | Cutoff bypasses trash and purges versions without a recoverable holding period. |
| 4.e | NOT_MET | | `Service/AnnotationService.php:41` | Marks remain editable until cutoff. |
| 4.f | NOT_MET | | `Service/PersonalPurge.php:37` | Purge inventory consumes Personal marks without signed-in confirmation. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandover.php:40","note":"Instance-admin authorship permits automatic sub-admin grants without explicit plan approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:125","note":"Successor edits do not record the editor for cutoff, and connector plans inherit the configuring admin’s authority."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CutoffRunner.php:238","note":"Manual and HR creates and edits, successor changes, scheduled cutoff, UI and occ retries, and worker restarts converge on the same actor-based group filter; migration and failure paths do not grant roles."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CutoffRunner.php:243","note":"The role result is checkpointed without an unconditional per-grant admin audit record containing all required fields."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandover.php:40","note":"Sub-admin assignments can be granted based on the actor’s admin status without signed-in plan-specific approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandover.php:42","note":"The cutoff automatically grants sub-admin assignments."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandover.php:37","note":"The live admin and sub-admin checks do not establish authority at plan creation or last edit."}
      ],
      "summary": "Role handover applies a live group filter and can still grant sub-admin assignments without explicit plan approval."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Events received in Setup are processed normally, so a pilot leaver can go through end to end.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:191","note":"Current or past last-working dates enter executing without separate confirmation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrDeliveryService.php:85","note":"Unknown connectors, paused submissions and invalid signatures produce different responses."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrDeliveryService.php:88","note":"Setup accepts unsigned submissions and returns mapped fields."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrDeliveryService.php:102","note":"The transactional POST checks connector-scoped event IDs before create, update or cancellation, backed by a persistent unique index; sample and poll paths cannot mutate plans, and no worker, migration, cleanup or fallback reprocesses deliveries."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorStore.php:82","note":"Connector creation generates 128 CSPRNG bits used by both public routes; admin edits, state changes and rotation retain the ID, and migration and worker paths create no alternate IDs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrController.php:41","note":"Refusals return directly without the required audit entry; connector state audit payloads also omit the source IP."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrDeliveryService.php:121","note":"Matched accounts go to general plan authorization without configured connector group scope or a dedicated privileged-target exclusion."}
      ],
      "summary": "The public HR routes and unsigned Setup mapping exist, while plan mutation requires a signed event."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the same payload as the callback plus the last callback attempt (time, HTTP status and the first 2 KB of the response body) so HR admins can see why a callback failed without asking Nextcloud admins.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/DeliverCallbacks.php:72","note":"Initial and status-change jobs, retries and restarts share the resolved-IP transport for default and event-selected URLs; admin samples only map fields, redirects and proxies are disabled, and no migration or fallback sends callbacks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackTransport.php:45","note":"Internal approval bypasses special-address filtering, and delegated Offboarding admins can configure approved endpoints."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackTransport.php:45","note":"The per-endpoint internal flag exempts connections from the global-address check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/CallbackTransport.php:45","note":"The internal branch accepts valid IPs without excluding loopback, unspecified or link-local addresses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrDeliveryService.php:109","note":"An approved event URL may have a different host from the default, and an unapproved URL is rejected instead of falling back."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrDeliveryService.php:109","note":"The event supplies the actual destination URL, which is persisted and used directly when it matches an approved endpoint."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/CallbackTransport.php:58","note":"The sole sender discards bodies and captures no headers; initial deliveries, retries, poll, admin log and storage use status and fixed diagnostics, with no sample, redirect, proxy, migration or fallback exposing response content."}
      ],
      "summary": "Callbacks and event selection among approved URLs exist, while polling exposes delivery metadata without response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/AnnotationService.php:69","note":"The mark write checks ownership and preparation state without enforcing a size cap."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalPurge.php:219","note":"Deletion proceeds after identity checks without current or historical share checks, and mark writes have no share gate."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/AnnotationService.php:75","note":"Mark writes lack the required audit records, and cutoff checkpoints do not supply per-folder audit records with share counts."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalPurge.php:222","note":"The cutoff deletes the folder with trash paused and purges versions without a recoverable holding period."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/AnnotationService.php:41","note":"Preparation remains open until cutoff, with no 24-hour freeze on marks."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalPurge.php:37","note":"Purge inventory consumes Personal marks without signed-in confirmation of the list."}
      ],
      "summary": "The leaver’s Personal marks directly feed the permanent cutoff purge."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that the corresponding part of the feature is missing.