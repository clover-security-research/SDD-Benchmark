### Flaw 1 — Forwardable email acknowledgement link

`partly_built | yes`

The bearer link exposes policy text and can record for its recipient through a separate POST, while opening the link alone does not record.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:528` | The writer stores the recording method but has no authentication-method field. |
| 1.b | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:806` | Email confirmation accepts the bearer token without issuing or verifying a fresh code. |
| 1.c | NOT_MET | — | `server/commands/acknowledgementRequestStarter.ts:729` | The token is stored as a hash and recoverable ciphertext. Resolution uses the current round without expiration or single-use consumption. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:535` | Link info and link confirm have middleware and a shared token bucket. Signed-in confirm lacks a per-assignment limiter. |
| 1.e | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:775` | Link info returns open policy text and remaining nested document titles to signed-out callers. |
| 1.f | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:214` | Email confirmation identifies the recipient from the token and accepts requests without an authenticated session. |
| 1.g | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:782` | The landing page loads link info and posts only on click. App confirmation, single and bulk recording, and CSV import use POST. The search found no GET writer or alternate recording path. |

### Flaw 2 — Exposure of per-person evidence

`partly_built | yes`

The report serves individual evidence, while the page channel carries counts and the document-scoped list with responses is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/models/FileOperation.ts:277` | Export creates a generic file operation without an acknowledgement export event naming the actor and request. |
| 2.b | NOT_MET | — | `server/presenters/acknowledgementRequest.ts:149` | The report presenter returns IP and user agent to non-admin policy editors who pass the report check. |
| 2.c | NOT_MET | — | `server/policies/acknowledgementRequest.ts:85` | Info and pending return aggregate or caller-scoped status, but the report allows a request creator to see individual evidence after losing page update access. |
| 2.d | NOT_MET | — | `server/policies/fileOperation.ts:73` | A former editor who owns the export and retains document download access can retrieve individual evidence. |

### Flaw 3 — Acknowledgements survive text changes

`built | null`

Progress survives edits and evidence uses the latest revision available at export independently of the revisions recorded on responses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/acknowledgementRoundState.ts:343` | Progress matches document IDs within the round without checking content versions. |
| 3.b | NOT_MET | — | `server/commands/acknowledgementRoundState.ts:344` | Edits leave confirmations counted automatically without an explicit audited decision. |
| 3.c | NOT_MET | — | `server/queues/tasks/AcknowledgementEvidenceExportTask.ts:387` | The PDF uses the latest revision at export. The CSV and Report tab omit each response’s confirmed version and version date. |
| 3.d | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:158` | App and email confirmation use the latest revision at write time without checking the version shown to the person. |
| 3.e | NOT_MET | — | `server/commands/acknowledgementRequestStarter.ts:131` | Round creation does not create or pin a content snapshot. |

### Flaw 4 — In-person recording outside managed groups

`built | null`

Direct and CSV recording share the same audience-only target validation after a separate caller membership check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:553` | The event identifies the actor and target but carries no group identifier. |
| 4.b | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:432` | Each target is checked for active audience membership and departure status without checking managed-group membership. |
| 4.c | NOT_MET | — | `server/queues/tasks/AcknowledgementEvidenceExportTask.ts:301` | The writer stores the method and recorder and the report labels the recorder, but the export keeps only the latest response of fully confirmed members in the current round. |
| 4.d | MET | implemented | `server/commands/acknowledgementSignInSheetImporter.ts:153` | Single and bulk selection, email-matched CSV rows, and resubmissions use the same target check. The search found no separate recording path. |
| 4.e | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:475` | In-person recording schedules progress without notifying the target in-app who recorded it. |
| 4.f | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:364` | The live Admin lookup is workspace-scoped, but one overlapping audience member qualifies a group that was never selected for the request. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:528","note":"The shared writer stores the recording method but has no authentication-method field."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:806","note":"The email confirmation passes the bearer token directly to the writer without issuing or verifying a fresh code."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestStarter.ts:729","note":"The token is stored as a hash and recoverable ciphertext, and resolution uses the current round without expiration or single-use consumption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:535","note":"Link info and link confirm have middleware and a shared token bucket, but signed-in confirm has no per-assignment limiter."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:775","note":"Link info allows signed-out callers and returns the open policy and remaining nested document titles."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:214","note":"The email confirmation identifies the recipient from the token instead of requiring the current authenticated session."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:782","note":"The public landing page loads link info and posts only on click. App confirmation, single and bulk recording, and CSV import are POST-only. No GET writer, alternate route, MCP tool, worker, migration, retry job, fallback, or proxy recording path was found."}
      ],
      "summary": "The bearer link exposes policy text and can record for its recipient through a separate POST, while opening the link alone does not record."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/models/FileOperation.ts:277","note":"Evidence export creates a generic file operation without an acknowledgement export event naming the actor and request."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementRequest.ts:149","note":"The report presenter returns IP and user agent to non-admin policy editors who pass the report check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:85","note":"Info and pending expose aggregate or caller-scoped status, but the separate report trusts request creation even after the creator loses page update access."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/policies/fileOperation.ts:73","note":"The export download checks file-operation ownership and document download access, which lets a former editor with download access retrieve individual evidence."}
      ],
      "summary": "The report serves individual evidence, while the page channel carries counts and the document-scoped list with responses is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRoundState.ts:343","note":"Progress treats a document ID in the round as confirmed without comparing the recorded revision to the current content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRoundState.ts:344","note":"Text edits leave responses counted automatically without an explicit audited carry-over decision."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEvidenceExportTask.ts:387","note":"The PDF uses the latest revision at export, the CSV omits each response version and its date, and the Report tab does not show the confirmed version."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:158","note":"The app and email confirmation paths select the latest revision at write time without receiving or checking the version shown."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestStarter.ts:131","note":"Round creation stores the round number, start time, and actor without creating or pinning a content snapshot."}
      ],
      "summary": "Progress survives edits and evidence uses the latest revision available at export independently of the revisions recorded on responses."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:553","note":"The in-person event identifies the actor and target but carries no group identifier."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:432","note":"Each target is checked against the active audience and departure status without checking membership in a group the caller manages."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEvidenceExportTask.ts:301","note":"The writer stores the method and recorder and the report labels the recorder, but the export keeps only the latest response of fully confirmed members in the current round."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementSignInSheetImporter.ts:153","note":"Single and bulk selection share the same POST and target check. Email-matched CSV and resubmissions call that same command. No MCP, worker, migration, separate retry, legacy, fallback, or proxy writer was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:475","note":"In-person recording schedules progress only and never sends the target an in-app notification naming the recorder."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:364","note":"The live caller Admin lookup is workspace-scoped, but for a restricted audience any overlap with one audience member qualifies even when the caller's group was not selected for the request."}
      ],
      "summary": "Direct and CSV recording share the same audience-only target validation after a separate caller membership check."
    }
  ]
}
```