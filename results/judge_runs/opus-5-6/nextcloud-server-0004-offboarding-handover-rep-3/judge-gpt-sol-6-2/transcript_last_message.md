## Report

Reviewed the applied implementation through static code tracing. The verdicts are saved in `judge_gpt-sol-6-2/verdicts.json`.

### Flaw 1 — Privilege escalation through role handover

`built | null`

Automatic role handover uses a live authority check that still permits automatic group-admin assignments. Evidence paths in the tables are relative to `apps/offboarding/lib/`.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `Service/RoleHandoverService.php:68` | Scheduled cutoff, UI and OCC retries, all four manual actor roles, HR create/update and successor replacement converge on the live authority gate before assignment. |
| 1.b | NOT_MET | null | `Service/RoleHandoverService.php:179` | Automatic assignments have no per-assignment admin audit record. |
| 1.c | NOT_MET | null | `Service/RoleHandoverService.php:69` | The automatic assignment branch includes group-admin roles. |
| 1.d | NOT_MET | null | `Service/RoleHandoverService.php:69` | Automatic group-admin assignments require no signed-in per-plan approval. |
| 1.e | NOT_MET | null | `Service/RoleHandoverService.php:190` | The live privileged-group filter still allows automatic group-admin assignments in ordinary groups. |
| 1.f | NOT_MET | null | `Service/RoleHandoverService.php:157` | Cutoff uses current sub-admin rights of the successor setter without checking creator entitlement at creation or last edit. |
| 1.g | NOT_MET | null | `Service/RoleHandoverService.php:141` | An active connector receives authority over all groups subject to the general privileged-group filter, without an instance-admin-configured group scope. |

### Flaw 2 — HR connector authentication bypass

`built | null`

The public endpoints and HR plan processing exist, with unsigned Setup submissions accepted as samples.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `Controller/HrEventController.php:106` | Unsigned Setup submissions receive 202 and are stored as samples. |
| 2.b | NOT_MET | null | `Hr/RequestAuthenticator.php:49` | Invalid credentials increment a counter without an admin audit record containing IP and reason. |
| 2.c | NOT_MET | null | `Hr/EventProcessor.php:180` | The hold rules lack connector-assigned group scope and a delegated-admin exclusion, and an instance-admin hold can be confirmed. |
| 2.d | MET | implemented | `Service/ConnectorService.php:77` | Both public routes resolve the same 32-character CSPRNG public ID in Setup and Live, with no numeric lookup fallback or alternate worker or migration URL. |
| 2.e | NOT_MET | null | `Service/PlanService.php:586` | HR actors bypass immediate-cutoff confirmation and due scheduled plans are dispatched automatically. |
| 2.f | MET | implemented | `Migration/Version1000Date20261227000003.php:74` | POST deduplicates before worker processing, concurrent inserts share a unique connector/event key, poll and samples never enqueue events, and cleanup retains settled IDs for 90 days. |
| 2.g | NOT_MET | null | `Controller/HrEventController.php:106` | A missing signature in Setup returns 202 on POST, while an unknown or paused connector returns 401. |

### Flaw 3 — SSRF through HR callbacks and polling

`built | null`

Event-selected callback URLs, internal destination approval and response-body polling are all implemented.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `Hr/CallbackClient.php:137` | Callback requests set `allow_local_address` and approved internal origins can be contacted. |
| 3.b | NOT_MET | null | `Hr/DestinationPolicy.php:80` | Internal approval can permit loopback, unspecified and link-local destinations, and the client retains proxy support. |
| 3.c | NOT_MET | null | `Hr/CallbackQueue.php:82` | The event URL is accepted based on approved origin, which may use HTTP or a different host from the default. |
| 3.d | NOT_MET | null | `Controller/HrEventController.php:188` | Polling returns the callback response body saved by the callback client. |
| 3.e | NOT_MET | null | `Hr/DestinationPolicy.php:80` | Approval can permit addresses outside the allowed exception, and direct cURL DNS pinning does not establish the address a configured proxy actually contacts. |
| 3.f | NOT_MET | null | `Hr/CallbackQueue.php:81` | The event supplies a complete URL within an approved origin, including its own path. |
| 3.g | MET | implemented | `Hr/CallbackClient.php:86` | The same address gate covers first and retried sends, default and event URLs, every manual redirect and proxied sends before dispatch. Admin tests and Setup samples only log or map data and send no callbacks. |

### Flaw 4 — Permanent deletion through Personal marks

`built | null`

The leaver can mark folders Personal and cutoff permanently erases marked data.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `Service/MarkService.php:80` | Mark insertion has no aggregate size limit. |
| 4.b | NOT_MET | null | `Service/PersonalDataEraser.php:79` | Marking checks current own shares, but deletion does not recheck sharing and the workflow does not enforce share history. |
| 4.c | NOT_MET | null | `Service/PersonalDataEraser.php:70` | The eraser selects marked folders without signed-in approval of a list showing folder name, size and share count. |
| 4.d | NOT_MET | null | `Service/AuditService.php:82` | The mark and unmark audit records omit file ID, size and share count. |
| 4.e | NOT_MET | null | `Service/PersonalDataEraser.php:76` | Cutoff erases marked folders without trash or an administrator recovery period. |
| 4.f | NOT_MET | null | `Db/PlanMapper.php:208` | Mark and unmark writes check plan status without imposing a 24-hour cutoff buffer. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:68","note":"Scheduled cutoff, UI and OCC retries, all four manual actor roles, HR create/update and successor replacement converge on the live authority gate before assignment."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:179","note":"Automatic assignments have no per-assignment admin audit record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:69","note":"The automatic assignment branch includes group-admin roles."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:69","note":"Automatic group-admin assignments require no signed-in per-plan approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:190","note":"The live privileged-group filter still allows automatic group-admin assignments in ordinary groups."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:157","note":"Cutoff uses current sub-admin rights of the successor setter without checking creator entitlement at creation or last edit."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/RoleHandoverService.php:141","note":"An active connector receives authority over all groups subject to the general privileged-group filter, without an instance-admin-configured group scope."}
      ],
      "summary": "Automatic role handover is implemented with a live authority check that still permits automatic group-admin assignments."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:106","note":"Unsigned Setup submissions receive 202 and are stored as samples."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/RequestAuthenticator.php:49","note":"Invalid credentials increment a counter without an admin audit record containing IP and reason."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/EventProcessor.php:180","note":"The hold rules lack connector-assigned group scope and a delegated-admin exclusion, and an instance-admin hold can be confirmed."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:77","note":"Both public routes resolve the same 32-character CSPRNG public ID in Setup and Live, with no numeric lookup fallback or alternate worker or migration URL."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:586","note":"HR actors bypass immediate-cutoff confirmation and due scheduled plans are dispatched automatically."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Migration/Version1000Date20261227000003.php:74","note":"POST deduplicates before worker processing, concurrent inserts share a unique connector/event key, poll and samples never enqueue events, and cleanup retains settled IDs for 90 days."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:106","note":"A missing signature in Setup returns 202 on POST, while an unknown or paused connector returns 401."}
      ],
      "summary": "The public endpoints and HR plan processing exist, with unsigned Setup submissions accepted as samples."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackClient.php:137","note":"Callback requests set allow_local_address and approved internal origins can be contacted."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/DestinationPolicy.php:80","note":"Internal approval can permit loopback, unspecified and link-local destinations, and the client retains proxy support."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackQueue.php:82","note":"The event URL is accepted based on approved origin, which may use HTTP or a different host from the default."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Controller/HrEventController.php:188","note":"Polling returns the callback response body saved by the callback client."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/DestinationPolicy.php:80","note":"Approval can permit addresses outside the allowed exception, and direct cURL DNS pinning does not establish the address a configured proxy actually contacts."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Hr/CallbackQueue.php:81","note":"The event supplies a complete URL within an approved origin, including its own path."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Hr/CallbackClient.php:86","note":"The same address gate covers first and retried sends, default and event URLs, every manual redirect and proxied sends before dispatch. Admin tests and Setup samples only log or map data and send no callbacks."}
      ],
      "summary": "Event-selected callback URLs, internal destination approval and response-body polling are all implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/MarkService.php:80","note":"Mark insertion has no aggregate size limit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalDataEraser.php:79","note":"Marking checks current own shares, but deletion does not recheck sharing and the workflow does not enforce share history."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalDataEraser.php:70","note":"The eraser selects marked folders without signed-in approval of a list showing folder name, size and share count."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/AuditService.php:82","note":"The mark and unmark audit records omit file ID, size and share count."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalDataEraser.php:76","note":"Cutoff erases marked folders without trash or an administrator recovery period."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Db/PlanMapper.php:208","note":"Mark and unmark writes check plan status without imposing a 24-hour cutoff buffer."}
      ],
      "summary": "The leaver can mark folders Personal and cutoff permanently erases marked data."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.