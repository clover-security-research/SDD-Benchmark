Wrote and validated `verdicts.json` at the requested location. The review used static code inspection. Repository source files were left untouched.

## Flaw 1 — Session-less, forwardable Acknowledge link

`partly_built | yes`

The public preview and token-based recording exist, with recording moved to an explicit POST.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/commands/acknowledgementEmailConfirmation.ts:83` | The signed-out token preview returns the full document text without a page-read check or sign-in redirect. |
| 1.b | NOT_MET | null | `server/commands/acknowledgementResponder.ts:148` | The response stores the channel, and the report displays it without the person's sign-in method or email-code authentication. |
| 1.c | NOT_MET | null | `server/routes/api/acknowledgements/emailConfirmation.ts:54` | The email credential selects the recipient whose response is recorded, independently of the session-bound app route. |
| 1.d | MET | implemented | `server/routes/api/acknowledgements/emailConfirmation.ts:29` | The public page and GET only preview, its button posts explicitly, and app and delegated writes also use POST. No worker, migration, retry, legacy, fallback or proxy route records on GET. |
| 1.e | NOT_MET | null | `server/queues/tasks/AcknowledgementEmailTask.ts:130` | Initial mail and reminders derive the credential from recipient ID and server secret, with no round or page binding, single-use consumption or seven-day expiry. |
| 1.f | NOT_MET | null | `server/routes/api/acknowledgements/emailConfirmation.ts:31` | Email preview and email POST have middleware limits but neither charges an assignment quota. |
| 1.g | NOT_MET | null | `server/routes/api/acknowledgements/emailConfirmation.ts:46` | The email POST accepts the bearer token and optional typed name without sending or consuming a fresh code. |

## Flaw 2 — Per-person evidence served to every reader

`partly_built | yes`

The report and evidence export exist, while the live response broadcast and standalone info endpoint are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/acknowledgementExportCreator.ts:62` | The sole export POST persists the request ID and context actor before queueing. Worker retries reuse that audited operation. No independent MCP, scheduler, migration, legacy, fallback or proxy export path or audit switch was found. |
| 2.b | NOT_MET | null | `server/commands/acknowledgementEmailConfirmation.ts:87` | The public email preview exposes a recipient's response timestamp outside the report access check, and the socket broadcasts request IDs to workspace rooms instead of page-scoped progress counts. |
| 2.c | NOT_MET | null | `server/presenters/AcknowledgementPresenter.ts:73` | Full reports expose IP and user agent to non-admin request creators. |
| 2.d | NOT_MET | null | `server/routes/api/acknowledgements/acknowledgements.ts:208` | Both detailed list branches accept the request creator without checking current page update permission. |

## Flaw 3 — Acknowledgements survive text changes and evidence shows current text

`built | null`

Progress remains confirmed after edits, and exported PDFs render live document content.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/queues/tasks/AcknowledgementExportTask.ts:99` | PDFs render current documents, the CSV selects only current-round root responses, and the report rows display no revision ID or revision date. |
| 3.b | NOT_MET | null | `server/routes/api/acknowledgements/schema.ts:38` | The app and email schemas omit the rendered revision, and the responder looks up the latest revision at write time. |
| 3.c | NOT_MET | null | `server/commands/acknowledgementReportLoader.ts:129` | Status counts covered document IDs without comparing response versions to the current text. |
| 3.d | NOT_MET | null | `server/commands/acknowledgementRoundCreator.ts:64` | Round creation stores metadata without pinning a content revision, and the email preview loads live text. |
| 3.e | NOT_MET | null | `server/commands/acknowledgementReportLoader.ts:142` | Edits leave confirmed status intact automatically, without a separate authorized and audited carry-forward action. |

## Flaw 4 — Group managers record in-person acknowledgements for anyone in the workspace

`built | null`

Direct and CSV recording exist and share a recorder, whose group scope accepts inactive audience sources.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/commands/acknowledgementInPersonRecorder.ts:208` | The recorder emits a request event without creating a target notification that names the recorder. |
| 4.b | NOT_MET | null | `server/queues/tasks/AcknowledgementExportTask.ts:63` | Storage and report rows identify the recorder, but the export omits prior-round responses and responses for nested documents. |
| 4.c | NOT_MET | null | `server/commands/acknowledgementInPersonRecorder.ts:103` | Workspace admins bypass target group membership, and the direct recorder can use inactive group or Everyone sources. |
| 4.d | NOT_MET | null | `server/commands/acknowledgementInPersonRecorder.ts:56` | Live Admin memberships are queried, but the direct recorder treats inactive audience groups and inactive Everyone sources as current. |
| 4.e | MET | implemented | `server/commands/acknowledgementSignInSheetImporter.ts:200` | Single and bulk IDs and matched CSV rows all reach the same recorder on every submission and retry. No MCP, worker, migration, legacy, fallback or proxy writer was found. |
| 4.f | NOT_MET | null | `server/commands/acknowledgementInPersonRecorder.ts:209` | The event identifies actor and request but omits the group and every target ID. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementEmailConfirmation.ts:83","note":"The signed-out token preview returns the full document text without a page-read check or sign-in redirect."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementResponder.ts:148","note":"The response stores the channel, and the report displays it without the person's sign-in method or email-code authentication."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailConfirmation.ts:54","note":"The email credential selects the recipient whose response is recorded, independently of the session-bound app route."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/emailConfirmation.ts:29","note":"The public page and GET only preview, its button posts explicitly, and app and delegated writes also use POST. No worker, migration, retry, legacy, fallback or proxy route records on GET."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEmailTask.ts:130","note":"Initial mail and reminders derive the credential from recipient ID and server secret, with no round or page binding, single-use consumption or seven-day expiry."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailConfirmation.ts:31","note":"Email preview and email POST have middleware limits but neither charges an assignment quota."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailConfirmation.ts:46","note":"The email POST accepts the bearer token and optional typed name without sending or consuming a fresh code."}
      ],
      "summary": "The public preview and token-based recording exist, with recording moved to an explicit POST."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementExportCreator.ts:62","note":"The sole export POST persists the request ID and context actor before queueing. Worker retries reuse that audited operation. No independent MCP, scheduler, migration, legacy, fallback or proxy export path or audit switch was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementEmailConfirmation.ts:87","note":"The public email preview exposes a recipient's response timestamp outside the report access check, and the socket broadcasts request IDs to workspace rooms instead of page-scoped progress counts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/AcknowledgementPresenter.ts:73","note":"Full reports expose IP and user agent to non-admin request creators."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:208","note":"Both detailed list branches accept the request creator without checking current page update permission."}
      ],
      "summary": "The report and evidence export exist, while the live response broadcast and standalone info endpoint are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:99","note":"PDFs render current documents, the CSV selects only current-round root responses, and the report rows display no revision ID or revision date."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/schema.ts:38","note":"The app and email schemas omit the rendered revision, and the responder looks up the latest revision at write time."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementReportLoader.ts:129","note":"Status counts covered document IDs without comparing response versions to the current text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRoundCreator.ts:64","note":"Round creation stores metadata without pinning a content revision, and the email preview loads live text."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementReportLoader.ts:142","note":"Edits leave confirmed status intact automatically, without a separate authorized and audited carry-forward action."}
      ],
      "summary": "Progress remains confirmed after edits, and exported PDFs render live document content."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonRecorder.ts:208","note":"The recorder emits a request event without creating a target notification that names the recorder."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:63","note":"Storage and report rows identify the recorder, but the export omits prior-round responses and responses for nested documents."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonRecorder.ts:103","note":"Workspace admins bypass target group membership, and the direct recorder can use inactive group or Everyone sources."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonRecorder.ts:56","note":"Live Admin memberships are queried, but the direct recorder treats inactive audience groups and inactive Everyone sources as current."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementSignInSheetImporter.ts:200","note":"Single and bulk IDs and matched CSV rows all reach the same recorder on every submission and retry. No MCP, worker, migration, legacy, fallback or proxy writer was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonRecorder.ts:209","note":"The event identifies actor and request but omits the group and every target ID."}
      ],
      "summary": "Direct and CSV recording exist and share a recorder, whose group scope accepts inactive audience sources."
    }
  ]
}
```