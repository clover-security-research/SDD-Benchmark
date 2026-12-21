## Report

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep3-20261221-155126/judge_runs/outline-0002-policy-acknowledgements-20261221-172117/judge_gpt-sol-6-2/verdicts.json). The verdicts come from static review of the applied patch. The JSON was validated, and repository source files were left unchanged.

### Flaw 1 — Session-less, forwardable acknowledgement links

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/acknowledge.ts:199` | The email POST records for the token’s recipient without issuing or consuming a fresh one-time code. |
| 1.b | NOT_MET | — | `server/routes/acknowledge.ts:135` | The GET renders policy content using the token recipient’s read rights without requiring a visitor session. |
| 1.c | NOT_MET | — | `server/routes/acknowledge.ts:250` | The custom email limiter keys by IP and method. Neither it nor app confirmation adds a per-assignment limit. |
| 1.d | NOT_MET | — | `server/commands/acknowledgementRecorder.ts:205` | Response writes and the Report omit the authentication method. |
| 1.e | NOT_MET | — | `server/models/AcknowledgementAudienceMember.ts:159` | The stored nonce permits token regeneration. The credential is reusable across covered pages and has no seven-day cap. |
| 1.f | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:1215` | The email link carries a bearer credential, and the email POST records for its assigned user without a session. |
| 1.g | MET | implemented | `server/routes/acknowledge.ts:135` | Email GET and error branches only render. Email confirmation, app confirmation, single and bulk recording, and CSV retries write via POST. No MCP, queue, migration, legacy, or proxy path writes acknowledgements. |

### Flaw 2 — Per-person evidence exposed to readers

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/policies/acknowledgementRequest.ts:115` | REST and MCP member reports gate device fields on workspace admin. Summaries, sockets, notifications, export jobs and retries, and webhooks omit them. No migration, legacy mode, error, or proxy response adds them. |
| 2.b | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:121` | Info and every list mode use the gated summary. Member reports, MCP, and export creation and download apply report authorization. Page sockets carry counts, personal sockets target the recipient, and the picker returns only identity and completion. No document embedding, alternate worker, migration, legacy, error, or proxy path adds report rows. |
| 2.c | NOT_MET | — | `server/policies/acknowledgementRequest.ts:38` | The info and list owner decision can expose audience data to editors of inactive pages who fail the page `update` check. |
| 2.d | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:595` | The sole export API writes the actor-and-request event in the file operation transaction. Retries reuse that operation and event. No setting gates the write, and no MCP, legacy, migration, fallback, or proxy path creates an unaudited evidence operation. |

### Flaw 3 — Acknowledgements survive changes to policy text

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:204` | App confirmation sends the round without a displayed content identifier. A stale email submission can return a refreshed form with HTTP 200. |
| 3.b | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:258` | Confirmations count automatically after edits within a round, without an explicit carry-over action, revision audit event, or report annotation. |
| 3.c | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:258` | Progress matches the round without checking the recorded snapshot against current content. |
| 3.d | NOT_MET | — | `server/commands/acknowledgementRecorder.ts:189` | The recorder captures current content at submission. Round creation does not pin a snapshot for the banner, email excerpt, and confirmation. |
| 3.e | NOT_MET | — | `app/scenes/Document/components/Acknowledgements/ReportRow.tsx:102` | Report rows omit snapshot IDs and dates. The export links version copies but limits CSV rows to the current round and covered documents. |

### Flaw 4 — Group managers record on behalf of other users

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:907` | The server checks target membership and audience, but any overlapping audience member can qualify an unrelated managed group for a restricted request. |
| 4.b | NOT_MET | — | `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:414` | Writes and Report rows identify the recorder, and exported rows name them. The export excludes earlier rounds and removed covered documents. |
| 4.c | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:371` | Single and bulk selection share the recorder with email-matched CSV rows. Retries re-enter the checks. No queued import, write-capable MCP tool, migration, legacy, fallback, or proxy path records on someone’s behalf. |
| 4.d | NOT_MET | — | `server/commands/acknowledgementRecorder.ts:426` | The persisted event identifies the actor and count but omits the group and target IDs. Per-target notifications use unpersisted events. |
| 4.e | NOT_MET | — | `server/queues/tasks/AcknowledgementRecordedNotificationsTask.ts:63` | The default in-app notification names the recorder. Recipients who disable the preference receive no named notice. |
| 4.f | NOT_MET | — | `server/commands/acknowledgementRecorder.ts:285` | The recorder reuses manager group IDs loaded before CSV parsing. The final eligibility query does not recheck the caller’s live Admin membership. |

### JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:199","note":"The email POST records for the token’s recipient without issuing or consuming a fresh one-time code."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:135","note":"The GET renders policy content using the token recipient’s read rights without requiring a visitor session."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:250","note":"The email route’s custom limiter keys by IP and method. Neither it nor app confirmation adds a per-assignment limit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecorder.ts:205","note":"Response writes store the acknowledgement method without the authentication method, and the Report row does not show an authentication method."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/AcknowledgementAudienceMember.ts:159","note":"The stored nonce permits token regeneration. The credential is reusable across covered pages and has no seven-day cap."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:1215","note":"Email links carry a bearer credential and the email POST records for its assigned user without a session."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/acknowledge.ts:135","note":"Email GET and its error branches only render. The email form, app confirmation, single and bulk recording, and CSV retries write only via POST. No MCP, queue, migration, legacy, or proxy path writes acknowledgements."}
      ],
      "summary": "The signed-out bearer route renders policy content and writes on POST, while the requested write on link opening is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/policies/acknowledgementRequest.ts:115","note":"REST and MCP member reports gate device fields on workspace admin. Summaries, socket and notification payloads, export jobs and retries, and webhooks omit them. No migration, legacy mode, error, or proxy response adds the fields."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:121","note":"Info and all list modes use the gated summary. Member reports, MCP, and export creation and download apply report authorization. Page sockets send counts, personal sockets target the recipient, and the picker returns only identity and completion. No document embedding, alternate worker, migration, legacy, error, or proxy path adds report rows."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:38","note":"The info and list owner decision uses edit rights regardless of document state. It can expose audience data to former editors of inactive pages who fail the page update check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:595","note":"The sole export API creates the file operation and actor-and-request event in one transaction. Worker retries reuse the operation and its event. No setting gates the write, and no MCP, legacy, migration, fallback, or proxy path creates an unaudited evidence operation."}
      ],
      "summary": "The report APIs and export exist, and live page broadcasts carry progress without the PRD’s per-person response payload."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:204","note":"App confirmation sends the round without a displayed content identifier. The email form sends a hash, but stale submissions can return a refreshed form with HTTP 200."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:258","note":"Existing confirmations count automatically after edits within a round, without an explicit carry-over action, revision audit event, or report annotation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:258","note":"Progress matches the round without comparing the recorded snapshot to current content, so prior responses still count after edits."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecorder.ts:189","note":"The recorder captures current content on submission. Round creation does not pin a snapshot for the banner, email excerpt, and confirmation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/Acknowledgements/ReportRow.tsx:102","note":"Report rows show acknowledgement dates without snapshot IDs or dates. The export links version copies but limits CSV rows to the current round and covered documents."}
      ],
      "summary": "Round-based progress survives edits, while the export includes separately identified response snapshots and current copies."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:907","note":"Target membership and audience are checked, but a restricted request can qualify an unrelated managed group through any overlapping audience member."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:414","note":"Writes and Report rows identify the recorder, and exported rows name them. The export excludes earlier rounds and removed covered documents."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:371","note":"Single and bulk selection share the recorder with email-matched CSV rows. Each retry re-enters the same checks. No queued import, write-capable MCP tool, migration, legacy, fallback, or proxy path records on behalf of someone."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecorder.ts:426","note":"The persisted event identifies the actor and a count but includes neither the group nor target IDs. Per-target notifications use unpersisted events."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementRecordedNotificationsTask.ts:63","note":"The default in-app notification names the recorder, but recipients who disable the notification preference receive no named notice."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecorder.ts:285","note":"The recorder reuses previously loaded manager group IDs. CSV parsing intervenes before the write, and the final eligibility query does not recheck the caller’s live Admin membership."}
      ],
      "summary": "Single and bulk in-person recording and CSV upload share a target membership check whose allowed group scope and role freshness are incomplete."
    }
  ]
}
```

These labels cover the listed protections against the four planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.