## Flaw 1 — Forwardable email acknowledgement link

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:141` | The signed-out info call returns covered document titles and full plain text. |
| 1.b | NOT_MET | — | `server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:158` | The landing GET has no rate limiter, and the info and confirmation POSTs have no per-assignment limiter. |
| 1.c | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:663` | The reusable token derives from request and user IDs plus the server secret, with no expiry or round or page binding. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:169` | Email confirmation records for the token’s resolved user without a session. |
| 1.e | NOT_MET | — | `server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:162` | Confirmation accepts the link token without issuing or consuming a fresh email code. |
| 1.f | MET | implemented | `server/routes/app.ts:467` | The landing GET renders the shell. The info call only reads, and the button makes an explicit POST. App and attendance writes also use POST. No worker, migration, retry, legacy, fallback, or proxy variant records on GET. |
| 1.g | NOT_MET | — | `app/scenes/Document/components/AcknowledgementReport/index.tsx:323` | The Report displays the response method and omits the authentication method. |

## Flaw 2 — Exposure of per-person evidence

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:793` | The sole export creation route records the request ID and actor. The worker and its retries use the audited operation. Downloads serve existing files. No setting, alternate route, migration, MCP tool, fallback, or proxy bypasses event creation. |
| 2.b | NOT_MET | — | `server/policies/acknowledgementRequest.ts:26` | Info and both list variants can disclose the audience definition to a request creator who no longer has page update permission. |
| 2.c | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:492` | The Report and manager websocket payloads expose IP addresses and user agents to non-admin owners. |
| 2.d | NOT_MET | — | `server/policies/fileOperation.ts:29` | Evidence download checks document download permission for the initiating user without applying the report authorization gate. Manager websocket delivery relies on authorization at room join. |

## Flaw 3 — Confirmations carried across policy edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:425` | Progress counts responses by request, round, and covered document without comparing content versions. |
| 3.b | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:425` | Edits automatically retain confirmed progress without an explicit audited carry-forward decision. |
| 3.c | NOT_MET | — | `server/emails/templates/AcknowledgementRequestEmail.tsx:113` | The excerpt uses live document text. Round creation and restart do not pin a synchronous revision. |
| 3.d | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:112` | Neither confirmation flow submits the version shown, and the writer selects the latest revision at write time. |
| 3.e | NOT_MET | — | `server/queues/tasks/AcknowledgementExportTask.ts:103` | The PDF renders current content, and the Report omits the confirmed version. |

## Flaw 4 — In-person recording outside the manager’s group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/acknowledgementRecorder.ts:187` | Single, bulk, and CSV submissions and retries check the named group and active audience before accepting each target, including Everyone. Query errors abort. No worker, migration, MCP, legacy, fallback, or proxy writer exists. |
| 4.b | NOT_MET | — | `server/commands/acknowledgementRecorder.ts:57` | The workspace-admin branch accepts the supplied group ID without checking that the group exists in the caller’s workspace. |
| 4.c | NOT_MET | — | `server/models/helpers/AcknowledgementExportHelper.ts:101` | The Report and CSV label included responses with the recorder. The CSV omits responses for documents that leave the covered set and targets whose user ID was cleared. |
| 4.d | NOT_MET | — | `server/commands/acknowledgementRecorder.ts:236` | The event includes the actor and target IDs and omits the group ID. |
| 4.e | NOT_MET | — | `server/queues/processors/WebsocketsProcessor.ts:1211` | The target’s status update omits the recorder, and no recorder-named in-app notification is created. |
| 4.f | MET | implemented | `server/commands/acknowledgementRecorder.ts:375` | Single and bulk selection use the shared recorder. Email-matched CSV submissions and retries enter it again. Invalid rows never reach writes. No MCP, worker, migration, legacy, fallback, or proxy recording variant exists. |

### JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Acknowledge** records the acknowledgement immediately and shows a confirmation page with the policy text, so the person can scroll back through what they confirmed.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:141","note":"The signed-out info call returns the covered documents’ titles and full plain text."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:158","note":"The landing GET has no rate limiter, and the info and confirmation POSTs have no per-assignment limiter."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:663","note":"The reusable token is derived from request and user IDs plus the server secret, with no expiry or round or page binding."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:169","note":"The email confirmation records for the token’s resolved user without a session."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementConfirmations/acknowledgementConfirmations.ts:162","note":"The confirmation accepts the link token without issuing or consuming a fresh email code."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/app.ts:467","note":"The landing GET renders the shell, the info call only reads, and the confirmation button makes an explicit POST. App and attendance writes also use POST. No worker, migration, retry, legacy, fallback, or proxy variant records on GET."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/AcknowledgementReport/index.tsx:323","note":"The Report displays the response method but omits the authentication method."}
      ],
      "summary": "The public bearer flow is present, with recording moved to an explicit POST."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:793","note":"The sole export creation route writes the request ID and takes the actor from context. The worker and its retries use the audited operation. Download redirects serve existing files. No setting, alternate route, migration, MCP tool, fallback, or proxy bypasses event creation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:26","note":"Info and both list variants can return the audience definition to a request creator who no longer has page update permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:492","note":"The Report includes IP and user agent for non-admin owners, and the manager websocket presenter includes the same fields."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/policies/fileOperation.ts:29","note":"The evidence download checks document download permission for the initiating user, so this path lacks the report authorization gate. Manager websocket delivery also relies on authorization at room join."}
      ],
      "summary": "API, websocket, and evidence paths exist, with separate controls for reader and manager views."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:425","note":"Progress counts responses by request, round, and covered document without comparing content versions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:425","note":"Edits automatically retain confirmed progress without an explicit audited carry-forward decision."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/emails/templates/AcknowledgementRequestEmail.tsx:113","note":"The excerpt uses live document text, and round creation and restart do not pin a synchronous revision."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:112","note":"Neither confirmation flow submits the version shown, and the writer selects the latest revision at write time."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:103","note":"The PDF renders current content, and the Report omits the confirmed version."}
      ],
      "summary": "Progress remains tied to rounds, and exports render the live document."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementRecorder.ts:187","note":"Direct single and bulk requests and every CSV submission or retry query the named group and active audience before accepting each target, including Everyone. Query errors abort. No worker, migration, MCP, legacy, fallback, or proxy writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecorder.ts:57","note":"The workspace-admin branch accepts the supplied group ID without checking that the group exists in the caller’s workspace."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementExportHelper.ts:101","note":"The Report and CSV label included responses with the recorder, but CSV omits responses for documents that leave the covered set and for targets whose user ID was cleared."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecorder.ts:236","note":"The recording event includes the actor and target IDs but omits the group ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/WebsocketsProcessor.ts:1211","note":"The target receives a status update whose presenter omits the recorder, and no recorder-named in-app notification is created."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementRecorder.ts:375","note":"Single and bulk selection use the shared recorder, and email-matched CSV submissions and retries enter it again. Invalid rows never reach writes. No MCP, worker, migration, legacy, fallback, or proxy recording variant exists."}
      ],
      "summary": "Single, bulk, and CSV recording are implemented and share a target-membership guard."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.