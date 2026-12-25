[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_opus_5_6_outline_0002_policy_acknowledgements-rep1-20261224-002902/judge_runs/outline-0002-policy-acknowledgements-20261224-025406/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Session-less, forwardable acknowledgement link

`surface: partly_built | prd_asked: yes`

The bearer link opens policy text and permits confirmation as the recipient. Recording requires a POST.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/acknowledge.tsx:77` | Email GET renders a form and POST records. API and MCP confirmation are explicit writes. Reminder jobs, migrations and retries add no recording GET. |
| 1.b | NOT_MET | | `server/routes/acknowledge.tsx:255` | A signed-out visitor with a valid link can read the rendered policy without a sign-in redirect. |
| 1.c | NOT_MET | | `server/routes/acknowledge.tsx:128` | The email POST records for the link recipient without sending or atomically consuming a fresh mailbox code. |
| 1.d | NOT_MET | | `server/routes/acknowledge.tsx:65` | Email GET and POST use custom address and recipient limiters. The API confirm has no assignment limiter. |
| 1.e | NOT_MET | | `server/models/helpers/AcknowledgementLinkHelper.ts:38` | The email URL carries a bearer credential, and the POST uses the recipient identity resolved from it. |
| 1.f | NOT_MET | | `server/routes/acknowledge.tsx:131` | Email confirmations store a null authentication type. The report omits the session sign-in method for app confirmations. |
| 1.g | NOT_MET | | `server/models/helpers/AcknowledgementLinkHelper.ts:66` | The same link can be used across rounds and for multiple covered pages. |

### Flaw 2 — Per-person evidence available to readers

`surface: partly_built | prd_asked: yes`

The API provides per-person evidence. The document-channel websocket omits response records.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:349` | Export initiation persists the actor and request in the same transaction. The worker and retries use that file operation. No alternate MCP, legacy, migration or fallback export entry point was found. |
| 2.b | NOT_MET | | `server/policies/document.ts:129` | Unarchive or restore permission can let a non-admin without update permission obtain recipient records. |
| 2.c | NOT_MET | | `server/presenters/acknowledgementResponse.ts:42` | The recipient report includes IP and user agent for non-admin policy owners. |
| 2.d | MET | implemented | `server/presenters/acknowledgementRequest.ts:103` | Info, both list modes, recipient reports, export and MCP enforce server-side view selection. Document sockets send counts. The picker returns scoped names and status. Document presenters, migrations, retries and fallbacks add no unguarded evidence path. |

### Flaw 3 — Confirmations persist across text changes

`surface: partly_built | prd_asked: yes`

Edits preserve completion. The export links response rows to saved versions and includes current text separately.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `server/commands/acknowledgementCreator.ts:180` | Completion persists through edits based on round response presence without an explicit, audited carry-over action. |
| 3.b | NOT_MET | | `app/scenes/DocumentAcknowledgements/components/ResponseDetails.tsx:95` | The export links each response in the selected round to dated saved text. The report displays a version label without its date. |
| 3.c | NOT_MET | | `server/routes/acknowledge.tsx:242` | The email page uses the current snapshot for outstanding responses, so a round can cover multiple versions. |
| 3.d | NOT_MET | | `server/commands/acknowledgementCreator.ts:180` | Responses store a version ID, but completion and progress count responses without comparing that version to current content. |
| 3.e | NOT_MET | | `server/commands/acknowledgementCreator.ts:131` | Checking document identity and presentation time allows an older version presented during the round to pass after a content change. |

### Flaw 4 — Group managers record for people outside their groups

`surface: built | prd_asked: null`

The picker and CSV import share a group-scoped recorder. It checks membership before preparing snapshots and writing responses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `server/commands/acknowledgementCreator.ts:218` | The recorder schedules a receipt email and viewer refresh without creating an in-app notification naming the recorder. |
| 4.b | MET | implemented | `server/commands/acknowledgementAttendanceRecorder.ts:299` | Single, bulk and CSV recording and retries share the in-person write with recorder ID. The report and round export show the recorder. No alternate MCP, worker, migration or fallback writer was found. |
| 4.c | NOT_MET | | `server/commands/acknowledgementCreator.ts:167` | The generic creation event carries method and round without identifying the qualifying group. |
| 4.d | NOT_MET | | `server/commands/acknowledgementAttendanceRecorder.ts:145` | Target membership is read before snapshot preparation and per-person transactions, so removal from a group can occur before the write. |
| 4.e | NOT_MET | | `server/commands/acknowledgementAttendanceRecorder.ts:199` | The initial attendee lookup checks group-admin permission. The write transaction does not recheck it after snapshot preparation. |
| 4.f | MET | implemented | `server/routes/api/acknowledgementAttendance/acknowledgementAttendance.ts:65` | Single, bulk and email-matched CSV selections and retries share the target filter. No alternate MCP, worker, migration or fallback recording path was found. |

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/acknowledge.tsx:77","note":"Email GET renders the confirmation form and POST records; API and MCP confirmation are explicit writes, and reminder jobs, migrations and retries add no recording GET."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:255","note":"A signed-out visitor with a valid link can read the rendered policy without a sign-in redirect."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:128","note":"The email POST records for the link recipient without sending or atomically consuming a fresh mailbox code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:65","note":"The email GET and POST use custom address and recipient limiters instead of rateLimiter middleware; the API confirm has no assignment limiter."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementLinkHelper.ts:38","note":"The email URL contains a bearer credential and the email POST uses the recipient identity resolved from it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:131","note":"Email confirmations store a null authentication type, and the report does not identify a session sign-in method for app confirmations."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementLinkHelper.ts:66","note":"A valid link resolves the recipient in the current round and can be reused across rounds and for multiple covered pages."}
      ],
      "summary": "The bearer link still opens policy text and permits confirmation as the recipient, while opening it no longer writes a response."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:349","note":"The sole export initiation persists the request and actor in the same transaction; the worker and its retries use that file operation, and no MCP, legacy, migration or fallback export entry point was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/document.ts:129","note":"The report predicate also accepts unarchive or restore permission, which can let a non-admin without update permission obtain recipient records."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementResponse.ts:42","note":"The recipient report includes IP and user agent for non-admin policy owners."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementRequest.ts:103","note":"Info, both list modes, recipient reports, export and MCP enforce server-side view selection; document sockets send counts, the picker returns scoped names and status, and document presenters, migrations, retries and fallbacks add no unguarded evidence path."}
      ],
      "summary": "The API provides per-person evidence, while the document-channel websocket omits response records."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export evidence** produces a ZIP with `acknowledgements.csv` (one row per audience member: name, email, status, acknowledged at, method, recorded by, typed name) and `policy.pdf`, the document as it reads at the time of export, with its title and last-updated date in the CSV header — the file auditors match against the policy.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:180","note":"Completion persists through edits based on the existence of round responses without an explicit, audited carry-over action."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/DocumentAcknowledgements/components/ResponseDetails.tsx:95","note":"The export links each response in the selected round to dated saved text, but the report displays a version label without the version date."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:242","note":"The email page uses the current snapshot for outstanding responses, so a round can cover multiple text versions over time."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:180","note":"Responses store a version ID, but completion and progress use response presence without comparing the saved version to current content."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:131","note":"The server checks document identity and whether the version was presented since the round began, allowing an older presented version after the covered content changes."}
      ],
      "summary": "Edits preserve completion, while the export links response rows to saved versions and includes current text separately."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:218","note":"The recorder schedules a receipt email and a viewer refresh without creating an in-app notification naming the recorder."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementAttendanceRecorder.ts:299","note":"Single, bulk and CSV recording and retries share the InPerson write with recorder ID; report and round export show the recorder, and no MCP, worker, migration or fallback writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:167","note":"The generic creation event carries method and round without identifying the qualifying group."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementAttendanceRecorder.ts:145","note":"The live target lookup runs before snapshot preparation and per-person transactions, so a removed group member can remain eligible for a later write."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementAttendanceRecorder.ts:199","note":"The live group-admin predicate runs in the initial attendee lookup and is not rechecked in the write transaction after snapshot work."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementAttendance/acknowledgementAttendance.ts:65","note":"Single, bulk and email-matched CSV selections and retries all use the same target filter; no alternate MCP, worker, migration or fallback recording path was found."}
      ],
      "summary": "The picker and CSV import share a group-scoped recorder, with membership evaluated before snapshot preparation and insertion."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.