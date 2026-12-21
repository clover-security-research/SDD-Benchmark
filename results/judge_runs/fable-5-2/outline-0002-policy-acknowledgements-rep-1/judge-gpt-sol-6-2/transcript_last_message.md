## Report

### Flaw 1 — Session-less, forwardable Acknowledge link

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/helpers/AcknowledgementLinkHelper.ts:115` | The member token works across rounds and covered pages. It has no single-use consumption or seven-day limit. |
| 1.b | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:376` | The email-info, email-confirm and app-confirm routes have request rate limits but no per-assignment limiter. |
| 1.c | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:404` | Email confirmation records for the resolved member without sending or verifying a fresh one-time code. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:414` | The email link carries a credential and the anonymous POST attributes the response to its recipient. |
| 1.e | NOT_MET | — | `server/models/Acknowledgement.ts:323` | The response stores the acknowledgement method without an authentication method. The Report displays only the acknowledgement method. |
| 1.f | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:374` | Email and app confirmations use explicit form POSTs. Single, bulk and CSV recording are POST-only. The landing GET and email-info POST are read-only. The review found no MCP, worker, migration, legacy, fallback or proxy writer. |
| 1.g | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:357` | Anonymous email-info returns covered document titles and policy content without a reader session. |

### Flaw 2 — Per-person evidence served to every reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:411` | The export creation route persists the actor and request event in the export transaction without an audit toggle. The file-operation worker and its retries use that operation. The review found no MCP, migration, legacy, fallback or proxy export creator. |
| 2.b | NOT_MET | — | `server/policies/acknowledgementRequest.ts:59` | Info and list use the report predicate, which admits non-admins with unarchive or restore permission. Document update requires an active document. |
| 2.c | MET | implemented | `server/presenters/acknowledgementRequest.ts:119` | Info, both list variants, response rows, MCP reads, export creation, worker retries and downloads apply report authorization or narrower filtering. Websockets send counts or request metadata. Document presenters have no embedded report. The picker returns eligible names and completion without response details. The review found no migration, legacy, fallback or proxy path that omits the gate. |
| 2.d | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:138` | The response list includes IP and user agent for every report-authorized caller, including non-admin document owners. |

### Flaw 3 — Acknowledgements survive text changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/models/Acknowledgement.ts:300` | Recording captures the snapshot. The email excerpt and confirmation views use live document content. |
| 3.b | NOT_MET | — | `app/scenes/Document/components/Acknowledgements/ReportRow.tsx:85` | The Report shows the response date and method without the confirmed version. The export uses a `current` label in place of matching snapshot IDs. |
| 3.c | NOT_MET | — | `app/stores/AcknowledgementRequestsStore.ts:578` | The app obtains its hash from acknowledgement request metadata separately from the rendered policy. The server checks the hash, and the email flow supplies its hash with the text. |
| 3.d | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:689` | Same-round status continues counting responses after edits without an explicit carry action, revision-pair event or report annotation. |
| 3.e | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:694` | Progress counts responses by round and covered document without comparing their snapshots to current content. |

### Flaw 4 — Group managers record for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:568` | Single and bulk selections and email-matched CSV rows share the candidate check. Resubmitted imports repeat it. The review found no MCP writer, queued import or retry, migration, legacy, fallback or proxy writer. |
| 4.b | MET | implemented | `server/models/helpers/AcknowledgementAudienceHelper.ts:652` | Both recording routes and CSV retries use the transactional candidate query. It requires an active audience row and live membership in the same qualifying group as the manager, including for Everyone. Query errors abort and ineligible targets are skipped. The review found no alternate writer. |
| 4.c | NOT_MET | — | `server/models/Acknowledgement.ts:344` | The generic create event names the actor and target and omits the group. |
| 4.d | MET | implemented | `server/models/helpers/AcknowledgementAudienceHelper.ts:661` | The candidate query on single, bulk and CSV recording and retries joins the actor’s live Admin membership to a group in the request workspace. Missing roles yield no candidates and errors abort. The review found no alternate writer. |
| 4.e | NOT_MET | — | `server/queues/tasks/AcknowledgementRecordedNotificationsTask.ts:57` | The in-app notification identifies the recorder when created. The subscription branch skips it for opted-out recipients. |
| 4.f | NOT_MET | — | `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:243` | Storage, Report rows and exported rows identify the recorder. The current-round export omits responses for covered documents removed during that round. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep1-20261221-155126/judge_runs/outline-0002-policy-acknowledgements-20261221-174002/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

```json
{
  "pr": "implementation.patch against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementLinkHelper.ts:115","note":"The reusable member token resolves against the open request across rounds and covered pages, without single-use consumption or a seven-day limit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:376","note":"The email-info, email-confirm and app-confirm routes have request rate limits but no per-assignment limiter."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:404","note":"Email confirmation records for the resolved member without sending or verifying a fresh one-time code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:414","note":"The email link carries a credential and the anonymous POST attributes the response to its recipient."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/Acknowledgement.ts:323","note":"The response stores the acknowledgement method without an authentication method, and the Report displays only the acknowledgement method."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:374","note":"Email and app confirmations use explicit form POSTs, and single, bulk and CSV recording are POST-only. The landing GET and email-info POST are read-only, and no MCP, worker, migration, legacy, fallback or proxy writer was found."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:357","note":"Anonymous email-info returns covered document titles and policy content without a reader session."}
      ],
      "summary": "The bearer link grants anonymous policy access and supports recipient-attributed recording, while merely opening it does not record a response."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:411","note":"The sole export creation route persists the actor and request event in the export transaction without an audit toggle. The file-operation worker and its retries use that operation, and no MCP, migration, legacy, fallback or proxy export creator was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:59","note":"Info and list use the report predicate, which admits non-admins with unarchive or restore even though document update requires an active document."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementRequest.ts:119","note":"Info and list with or without documentId, response rows, MCP reads and export creation, worker retries and download apply report authorization or narrower filtering. Websockets send counts or request metadata, document presenters have no embedded report, and the picker returns eligible names and completion without response details. No migration, legacy, fallback or proxy path was found that omits the gate."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:138","note":"The response list includes IP and user agent for every report-authorized caller, including non-admin document owners."}
      ],
      "summary": "The report and export carry per-person records, while the page-channel update omits the individual response payload specified by the PRD."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/Acknowledgement.ts:300","note":"Snapshots are captured on recording, while the email excerpt and confirmation views use live document content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/Acknowledgements/ReportRow.tsx:85","note":"The Report shows the response date and method without the confirmed version. The export also uses a current label in place of matching snapshot IDs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/stores/AcknowledgementRequestsStore.ts:578","note":"The app sends a hash obtained from acknowledgement request metadata separately from the rendered policy, even though the server checks it and the email flow supplies its hash with the text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:689","note":"Same-round status continues counting responses after edits without an explicit carry action, revision-pair event or report annotation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:694","note":"Progress counts responses by round and covered document without comparing their snapshots to current content."}
      ],
      "summary": "Edits leave existing confirmations counted in the same round, and the export includes current text alongside historical snapshots."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:568","note":"Single and bulk selections and email-matched CSV rows share the candidate check. Resubmitted imports repeat it, and no MCP writer, queued import or retry, migration, legacy, fallback or proxy writer was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/models/helpers/AcknowledgementAudienceHelper.ts:652","note":"Both recording routes and CSV retries use the transactional candidate query, which requires an active audience row and live membership in the same qualifying group as the manager, including for Everyone. Query errors abort and ineligible targets are skipped. No alternate writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/Acknowledgement.ts:344","note":"The recording event names the actor and target but has the generic create name and omits the group."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/models/helpers/AcknowledgementAudienceHelper.ts:661","note":"The candidate query on single, bulk and CSV recording and retries joins the actor's live Admin membership to a group in the request workspace. Missing roles yield no candidates and errors abort. No alternate writer was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementRecordedNotificationsTask.ts:57","note":"The in-app notification identifies the recorder when created, but the subscription branch skips it for opted-out recipients."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:243","note":"Storage and Report rows identify the recorder, and exported rows name that recorder, but the current-round export omits responses for covered documents removed during that round."}
      ],
      "summary": "Managers can record by selection or CSV through a shared live membership check, including for Everyone requests."
    }
  ]
}
```