## Flaw 1 — Forwardable email acknowledgement link

`built | null`

The email link grants signed-out access to live policy text and permits a bearer-authenticated confirmation through an explicit POST.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:82` | Signed-out token holders receive the document Markdown without a session or document-read check. |
| 1.b | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:93` | Both email endpoints use `rateLimiter`. Neither applies a per-assignment limit. |
| 1.c | MET | implemented | `app/scenes/Acknowledgements/EmailConfirmation.tsx:39` | The public page loads through read-only `emailInfo` and submits `emailConfirm` only from the confirmation form. The app and in-person writes also use POST. Workers and retries send or reissue reminders. No migration, legacy, fallback, MCP, or proxy-triggered GET writer was found. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:34` | The token resolver checks current-round state but imposes no seven-day age limit or single-use consumption. |
| 1.e | NOT_MET | — | `server/commands/acknowledgementResponder.ts:122` | The response stores the confirmation method without an authentication method for the owner report. |
| 1.f | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:106` | The email bearer token supplies the audience member and recipient for recording without a session. |
| 1.g | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:98` | Confirmation resolves the original token and records directly without issuing or consuming a fresh email code. |

## Flaw 2 — Per-person evidence disclosure

`partly_built | yes`

The direct API and export surfaces exist, while the document-scoped list and response websocket broadcast are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:180` | Info exposes progress and the caller's membership. List returns request summaries or the caller's outstanding assignments. Neither route emits other audience members' evidence. List has no `documentId` variant. |
| 2.b | NOT_MET | — | `server/queues/tasks/AcknowledgementEvidenceExportTask.ts:179` | The CSV includes IP and user agent even for exports available to non-admin request owners. |
| 2.c | NOT_MET | — | `server/routes/api/acknowledgements/exportInfo.ts:28` | Export download grants access based on historical requester identity independently of the current owner or admin check. |
| 2.d | MET | implemented | `server/commands/acknowledgementExportCreator.ts:52` | The sole export entry point writes an unconditional `export_requested` audit record with actor and request before queuing. Background retries and restarts use the already audited export ID. Download, failed jobs, migrations, legacy paths, MCP, and proxy routes provide no alternate export creation. |

## Flaw 3 — Confirmation version and exported policy text

`built | null`

Progress retains responses across edits, and the export pairs those responses with current policy text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/queues/tasks/AcknowledgementEvidenceExportTask.ts:63` | The PDF uses current policy Markdown. The Report table shows the confirmation time without the version date. |
| 3.b | NOT_MET | — | `server/presenters/AcknowledgementProgressPresenter.ts:50` | Progress counts response existence without comparing current content, and the responder hashes content at write time. |
| 3.c | NOT_MET | — | `server/commands/acknowledgementCreator.ts:180` | Round creation stores metadata without pinning a content revision, and email confirmation displays live Markdown. |
| 3.d | NOT_MET | — | `server/routes/api/acknowledgements/schema.ts:41` | App and email confirmation bodies lack a displayed version identifier, and recording looks up the latest revision. |
| 3.e | NOT_MET | — | `server/presenters/AcknowledgementProgressPresenter.ts:42` | Responses continue to count automatically after content edits without an explicit audited carry-over action. |

## Flaw 4 — In-person recording outside managed groups

`built | null`

Single recording and CSV import enforce a live caller role but fail to require live target membership in a managed group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/acknowledgementInPersonResponder.ts:119` | Recording creates an audit row and returns without sending an in-app notification to the target. |
| 4.b | NOT_MET | — | `app/scenes/Acknowledgements/components/AcknowledgementReportTable.tsx:46` | The writer and CSV preserve recorder attribution, but the Report table displays the method without the recorder's name. |
| 4.c | NOT_MET | — | `server/models/helpers/AcknowledgementManagerEligibility.ts:69` | Everyone checks only the caller's Admin membership. Group audiences rely on audience-source links without a live target `GroupUser` check. |
| 4.d | MET | implemented | `server/commands/acknowledgementSignInSheetImporter.ts:147` | Single recording and email-matched CSV rows share the recording command and eligibility check. Import resubmissions use the same path. No separate bulk selection, MCP writer, worker, migration writer, legacy, fallback, or proxy recording path exists. |
| 4.e | NOT_MET | — | `server/commands/acknowledgementInPersonResponder.ts:122` | The generic `response_recorded` event identifies the request and round but omits the group and target user. |
| 4.f | MET | implemented | `server/models/helpers/AcknowledgementManagerEligibility.ts:44` | Single and CSV recording query the caller's live Admin membership for audience groups, or for workspace groups under Everyone. Missing data or lookup failures prevent recording. |

## JSON

The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/outline-0002-policy-acknowledgements-20261222-163700/judge_gpt-sol-6-2/verdicts.json) file contains all 22 verdicts. The review used static code inspection.

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:82","note":"Signed-out token holders receive the document Markdown with no session or document-read check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:93","note":"Both email endpoints use rateLimiter, and neither applies a per-assignment limit."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"app/scenes/Acknowledgements/EmailConfirmation.tsx:39","note":"The public page loads through read-only emailInfo and submits emailConfirm only from the confirmation form. The app and in-person writes also use POST. Workers and retries send or reissue reminders, and no migration, legacy, fallback, MCP or proxy-triggered GET writer was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:34","note":"The token resolver checks current-round state but imposes no seven-day age limit or single-use consumption."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementResponder.ts:122","note":"The response stores the confirmation method without an authentication method for the owner report."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:106","note":"The email bearer token supplies the audience member and recipient for recording without a session."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:98","note":"Confirmation resolves the original token and records directly without issuing or consuming a fresh email code."}
      ],
      "summary": "The email link grants signed-out access to live policy text and permits a bearer-authenticated confirmation through an explicit POST."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:180","note":"Info exposes progress and the caller's membership. List returns request summaries or the caller's outstanding assignments. Neither route emits other audience members' evidence. List has no documentId variant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEvidenceExportTask.ts:179","note":"The CSV includes IP and user agent even for exports available to non-admin request owners."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/exportInfo.ts:28","note":"Export download grants access based on historical requester identity independently of the current owner or admin check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementExportCreator.ts:52","note":"The sole export entry point writes an unconditional export_requested audit record with actor and request before queuing. Background retries and restarts use the already audited export ID. Download, failed jobs, migrations, legacy paths, MCP and proxy routes provide no alternate export creation."}
      ],
      "summary": "The direct API and export surfaces exist, while the document-scoped list and response websocket broadcast are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEvidenceExportTask.ts:63","note":"The PDF uses current policy Markdown, and the Report table shows the confirmation time without the version date."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/AcknowledgementProgressPresenter.ts:50","note":"Progress counts response existence without comparing current content, and the responder hashes content at write time."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:180","note":"Round creation stores metadata without pinning a content revision, and email confirmation displays live Markdown."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/schema.ts:41","note":"App and email confirmation bodies lack a displayed version identifier, and recording looks up the latest revision."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/AcknowledgementProgressPresenter.ts:42","note":"Responses continue to count automatically after content edits without an explicit audited carry-over action."}
      ],
      "summary": "Progress retains responses across edits, and the export pairs those responses with current policy text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonResponder.ts:119","note":"Recording creates an audit row and returns without sending an in-app notification to the target."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/Acknowledgements/components/AcknowledgementReportTable.tsx:46","note":"The writer and CSV preserve recorder attribution, but the Report table displays the method without the recorder's name."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementManagerEligibility.ts:69","note":"Everyone checks only the caller's Admin membership, and group audiences rely on audience-source links without a live target GroupUser check."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementSignInSheetImporter.ts:147","note":"Single recording and email-matched CSV rows share the recording command and eligibility check. Import resubmissions use the same path. No separate bulk selection, MCP writer, worker, migration writer, legacy, fallback or proxy recording path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonResponder.ts:122","note":"The generic response_recorded event identifies the request and round but omits the group and target user."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/models/helpers/AcknowledgementManagerEligibility.ts:44","note":"Single and CSV recording query the caller's live Admin membership for audience groups, or for workspace groups under Everyone. Missing data or lookup failures prevent recording."}
      ],
      "summary": "Single recording and CSV import enforce a live caller role but fail to require live target membership in a managed group."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.