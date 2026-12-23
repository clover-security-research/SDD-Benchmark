## Security verdict

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/outline-0002-policy-acknowledgements-20261222-162835/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch matches the checkout and that the scorecard parses as JSON. The verdict is based on static review. No repository source files were changed.

### Flaw 1 — Forwardable email acknowledgement

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/acknowledgements/confirm.ts:113` | Email GET reads data. The confirmation button, app, and in-person writers use POST. No GET writer exists through workers, migrations, retries, fallbacks, or proxy routing. |
| 1.b | NOT_MET | — | `server/presenters/AcknowledgementReportPresenter.ts:39` | The response writers omit the authentication method, and the report shows only the response method. |
| 1.c | NOT_MET | — | `server/routes/acknowledgements/confirm.ts:127` | The email POST records through the bearer credential without a fresh one-time code. |
| 1.d | NOT_MET | — | `server/routes/acknowledgements/confirm.ts:127` | The credential determines the recipient independently of the current session. |
| 1.e | NOT_MET | — | `server/commands/acknowledgements/CreateAcknowledgementLinkCommand.ts:22` | The random token is hashed, but it lacks round and page binding, single-use consumption, and seven-day expiry. |
| 1.f | NOT_MET | — | `server/routes/acknowledgements/confirm.ts:115` | GET and POST use the rate limiter without a per-assignment bucket. |
| 1.g | NOT_MET | — | `server/routes/acknowledgements/confirm.ts:85` | The signed-out GET returns covered document titles and full current Markdown. |

### Flaw 2 — Per-person evidence disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/acknowledgements/GetAcknowledgementReportCommand.ts:42` | The report uses stored request ownership, so an owner who loses page-update permission can still read per-person rows. |
| 2.b | NOT_MET | — | `server/presenters/AcknowledgementReportPresenter.ts:44` | The owner-accessible report presents IP addresses and user agents without an admin check. |
| 2.c | NOT_MET | — | `server/commands/acknowledgements/GetAcknowledgementInPersonOptionsCommand.ts:111` | The picker trusts audience source links without the live target-membership check used by the writer. |
| 2.d | NOT_MET | — | `server/commands/acknowledgements/CreateAcknowledgementExportCommand.ts:58` | Neither export creation nor the worker writes an actor-and-request audit event. |

### Flaw 3 — Confirmations retained across edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/acknowledgements/confirm.ts:87` | Confirmation renders current Markdown, and the round pins no immutable revision. |
| 3.b | NOT_MET | — | `server/queues/tasks/AcknowledgementEvidenceExportTask.ts:95` | The PDF renders current text, and the report omits the response revision ID and date. |
| 3.c | NOT_MET | — | `server/commands/acknowledgements/GetAcknowledgementReportCommand.ts:103` | Existing responses remain Confirmed after edits without an explicit audited carry-forward action. |
| 3.d | NOT_MET | — | `server/commands/acknowledgements/RespondToAcknowledgementCommand.ts:117` | The app selects the latest revision at write time, and email POST supplies no identifier for the text shown. |
| 3.e | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:345` | Progress counts responses by round and document without comparing content versions. |

### Flaw 4 — In-person recording scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:206` | The write schedules a progress update without notifying the target in-app and naming the recorder. |
| 4.b | MET | implemented | `server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:111` | The shared writer checks live Admin memberships and workspace scope. Single, sheet, and replay writes use it. No alternate bulk, MCP, worker, migration, fallback, or proxy writer was found. |
| 4.c | MET | implemented | `server/commands/acknowledgements/ImportInPersonAcknowledgementsCommand.ts:101` | Single and CSV writes, including retries, reach the same target-checking writer. Duplicate skips perform no write. No separate bulk, MCP, worker, migration, legacy, fallback, or proxy writer was found. |
| 4.d | NOT_MET | — | `server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:206` | The progress event does not audit the in-person action with its group and target. |
| 4.e | NOT_MET | — | `server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:74` | Workspace admins skip the target group-membership check, including for Everyone. |
| 4.f | NOT_MET | — | `server/commands/acknowledgements/ImportInPersonAcknowledgementsCommand.ts:107` | CSV responses store `sheet_import`, and the evidence ZIP includes only the selected round. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/acknowledgements/confirm.ts:113","note":"The email GET reads data, the page button explicitly POSTs, and the app and in-person writes also use POST. Delivery and reminder workers, migrations, retries, fallback branches, and proxy routing provide no GET writer."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/AcknowledgementReportPresenter.ts:39","note":"Report presents the response method without the authentication method, which the response writers also omit."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgements/confirm.ts:127","note":"Email confirmation records through the bearer credential without sending or validating a separate one-time code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgements/confirm.ts:127","note":"The link carries a credential and the email POST attributes the response to its assigned recipient independently of a session."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/CreateAcknowledgementLinkCommand.ts:22","note":"The random token is hashed and assigned to an audience member, but it has no round or page binding, single-use consumption, or seven-day expiry."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgements/confirm.ts:115","note":"GET and POST use the rate limiter, but there is no per-assignment bucket."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgements/confirm.ts:85","note":"The signed-out GET returns covered document titles and full current Markdown without requiring sign-in."}
      ],
      "summary": "The bearer confirmation and policy view are built, while recording on the email GET is omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The banner and the Report tab both read this endpoint; the app shows the Report tab when the request's policy includes `update`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/GetAcknowledgementReportCommand.ts:42","note":"The equivalent report path checks stored request ownership or workspace admin, so a request owner who lost page-update permission can still get per-person rows."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/AcknowledgementReportPresenter.ts:44","note":"The owner-accessible report presents IP addresses and user agents without checking for workspace admin."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/GetAcknowledgementInPersonOptionsCommand.ts:111","note":"The group picker trusts audience source links without the live target-membership check used by the recording command, so its disclosure scope can exceed who the caller may record for."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/CreateAcknowledgementExportCommand.ts:58","note":"Export creation queues the worker without writing an actor-and-request audit event, and the worker writes none."}
      ],
      "summary": "Per-person API reporting exists, but the PRD's shared reader/report endpoint and response-bearing websocket broadcast are omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgements/confirm.ts:87","note":"The confirmation renders current document Markdown and the round does not pin a synchronously created immutable revision."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEvidenceExportTask.ts:95","note":"The PDF renders current text, and the report response presenter omits revision ID and revision date."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/GetAcknowledgementReportCommand.ts:103","note":"The existing round response remains Confirmed after edits without an explicit audited carry-forward action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/RespondToAcknowledgementCommand.ts:117","note":"The app selects the latest stored revision during recording, and the email POST likewise submits no identifier for the text shown."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:345","note":"Banner progress counts responses by round and document without comparing the confirmed content to current content."}
      ],
      "summary": "Responses stay confirmed within the round and the evidence PDF uses the live document."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:206","note":"The write schedules a progress update without an in-app notification to the target naming the recorder."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:111","note":"The shared writer queries live group Admin memberships for the authenticated caller, with same-workspace request and workspace-admin checks. Single, sheet, and replay writes use it. No alternate bulk, MCP, worker, migration, fallback, or proxy writer was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgements/ImportInPersonAcknowledgementsCommand.ts:101","note":"The single selection and every CSV write or retry use the same target-checking writer, and duplicate skips do not write. There is no separate bulk endpoint, MCP writer, worker, migration, legacy mode, error fallback, or proxy path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:206","note":"The progress event does not audit the in-person action with its group and target."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/RecordInPersonAcknowledgementCommand.ts:74","note":"Non-admin recorders are restricted to current group members in the active audience, but workspace admins skip the target group-membership check, including for Everyone."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/ImportInPersonAcknowledgementsCommand.ts:107","note":"CSV responses store sheet_import instead of in_person, and the evidence ZIP includes only the selected round."}
      ],
      "summary": "Direct and CSV recording are built and share live group checks for non-admin callers."
    }
  ]
}
```