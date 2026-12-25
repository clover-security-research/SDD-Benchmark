## Report

The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_haiku_5_5_outline_0002_policy_acknowledgements-rep3-20261224-022340/judge_runs/outline-0002-policy-acknowledgements-20261224-044917/judge_gpt-sol-6-2/verdicts.json>) file contains the validated JSON scorecard. The checkout matched the supplied patch. The verdicts are based on static code review.

### Flaw 1 — Sessionless, forwardable acknowledgement link

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/acknowledgements/emailLink.ts:324` | The unauthenticated view returns full policy content and nested titles. |
| 1.b | NOT_MET | — | `server/routes/api/acknowledgements/emailLink.ts:105` | Both endpoints use `rateLimiter`, with no per-assignment limit. |
| 1.c | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:182` | The record stores the response method without authentication provenance. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgements/emailLink.ts:134` | The token holder can confirm for the recipient without a fresh email code. |
| 1.e | MET | implemented | `app/scenes/Acknowledge/index.tsx:107` | The landing GET loads information. The form requires an explicit POST to record. The other writers have no GET recording path. |
| 1.f | NOT_MET | — | `server/commands/acknowledgementRequestCreator.ts:318` | The token is stored reversibly and is reusable across rounds and pages, with no seven-day deadline. |
| 1.g | NOT_MET | — | `server/routes/api/acknowledgements/emailLink.ts:137` | The email URL carries a credential that selects the user to record. |

### Flaw 2 — Per-person evidence disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/commands/acknowledgementEvidenceExporter.ts:77` | The sole export entry point persists an event naming the actor and request before scheduling. Retries use the same audited operation. |
| 2.b | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:438` | Non-admin request creators receive device data in report rows, including via the report socket and CSV. |
| 2.c | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:318` | Info by ID or document and list with or without `documentId` project counts and the caller’s own status. Neither endpoint includes other people’s response rows. |
| 2.d | NOT_MET | — | `server/queues/processors/WebsocketsProcessor.ts:682` | Report sockets retain access after admin demotion. Export downloads recheck source download permission without rechecking current report eligibility. |

### Flaw 3 — Confirmations survive policy edits

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/acknowledgementProgressLoader.ts:88` | Edits leave confirmations counted automatically without an audited carry-forward action. |
| 3.b | NOT_MET | — | `app/scenes/Acknowledgements/components/AcknowledgementReportRow.tsx:34` | The report displays no revision or revision date. The CSV-only export omits the confirmed policy text. |
| 3.c | NOT_MET | — | `server/commands/acknowledgementRoundStarter.ts:62` | Round creation stores metadata without pinning content. The email and link view read live content. |
| 3.d | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:168` | The server looks up the latest revision at write time without checking the version shown to the user. |
| 3.e | NOT_MET | — | `server/commands/acknowledgementReportLoader.ts:197` | The report counts a round response as confirmed without comparing its version with current content. |

### Flaw 4 — In-person recording outside managed groups

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/policies/acknowledgementRequest.ts:113` | Selection and CSV submissions check the caller’s live group role. |
| 4.b | MET | implemented | `server/commands/acknowledgementInPersonRecorder.ts:124` | Single and bulk selections and CSV submissions and retries share target audience validation. There is no MCP writer. The missing target group check is graded under 4.e. |
| 4.c | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:238` | The event names the actor and target and omits the group. |
| 4.d | NOT_MET | — | `server/queues/processors/AcknowledgementNotificationsProcessor.ts:25` | In-person recording sends no in-app notification to the target. |
| 4.e | NOT_MET | — | `server/commands/acknowledgementInPersonRecorder.ts:110` | The writer checks active audience membership without checking each target’s live membership in a managed group. |
| 4.f | NOT_MET | — | `server/queues/tasks/AcknowledgementEvidenceExportTask.ts:95` | Report and CSV rows have recorder fields. Each export covers one round, and the stored method is `person` instead of `in_person`. |

## JSON

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Acknowledge** records the acknowledgement immediately and shows a confirmation page with the policy text, so the person can scroll back through what they confirmed.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailLink.ts:324","note":"The unauthenticated link view returns full policy content and nested titles without requiring sign-in or page read permission."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailLink.ts:105","note":"Both email endpoints use rateLimiter, but neither limits requests per assignment."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:182","note":"The stored response has a method but no sign-in method or email-code authentication provenance for the report."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailLink.ts:134","note":"The token holder can confirm for the assigned user without a fresh one-time email code."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"app/scenes/Acknowledge/index.tsx:107","note":"The landing GET loads info only and form submission POSTs the confirmation. Checked email, app, MCP and in-person writers, with no worker, migration, retry fallback or proxy route that records on GET."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestCreator.ts:318","note":"The random token is also stored reversibly and remains reusable across rounds and covered pages, with no seven-day deadline."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/emailLink.ts:137","note":"The email URL carries a credential and confirmation uses the token's assigned user instead of requiring that user's session."}
      ],
      "summary": "A sessionless bearer link discloses the policy and can record for its recipient, with an explicit POST replacing the immediate write on opening."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementEvidenceExporter.ts:77","note":"The sole REST export writes actor and request before scheduling, with no audit toggle. Worker retries use the same audited operation, and downloads, MCP, migrations, fallbacks and proxies do not create independent exports."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:438","note":"The report returns device data to non-admin request creators, and the report socket and CSV reuse rows with those fields."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:318","note":"Info by ID or document and list with or without documentId project counts and the caller's own status, with no other user's response rows even for privileged callers. Errors propagate and no worker, migration, retry fallback or proxy supplies an alternate response."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/WebsocketsProcessor.ts:682","note":"The report-row event trusts room membership after joining, and demotion does not remove that room. The export download also checks source download permission rather than current report eligibility."}
      ],
      "summary": "The API summaries and document broadcasts limit personal data, but report and export paths expose device data to non-admin creators, and live report authorization can go stale."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export evidence** produces a ZIP with `acknowledgements.csv` (one row per audience member: name, email, status, acknowledged at, method, recorded by, typed name) and `policy.pdf`, the document as it reads at the time of export, with its title and last-updated date in the CSV header — the file auditors match against the policy.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementProgressLoader.ts:88","note":"An edit leaves existing confirmations counted automatically, without an explicit audited carry-forward action."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/Acknowledgements/components/AcknowledgementReportRow.tsx:34","note":"The report shows no revision or revision date, and the CSV-only export omits the confirmed policy text."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRoundStarter.ts:62","note":"Round creation stores metadata without a content revision, and the email and link view read live document content."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:168","note":"Confirmation selects the latest revision at write time without validating an identifier delivered with the displayed content."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementReportLoader.ts:197","note":"Any response in the round marks the document confirmed without comparing the viewed version with current content."}
      ],
      "summary": "Edits leave confirmations counted and writes select the latest revision, while the export contains only CSV and omits the policy text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/policies/acknowledgementRequest.ts:113","note":"Single and bulk recording and every CSV upload or retry check live caller membership in an audience group or a workspace group for Everyone. No MCP, worker, migration, fallback or proxy writer bypasses those endpoints."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementInPersonRecorder.ts:124","note":"Single and bulk selections and CSV imports or resubmissions all run target audience checks through the shared recorder. No MCP, worker, migration, fallback or proxy writer exists. Missing group membership is graded under 4.e."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:238","note":"The persisted in-person event names the actor and target but contains no group."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/AcknowledgementNotificationsProcessor.ts:25","note":"The notification processor handles request and audience changes but sends no in-app notice to the target of an in-person recording."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonRecorder.ts:110","note":"The writer validates active audience membership but never checks each target's live membership in a group managed by the caller."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementEvidenceExportTask.ts:95","note":"The report and CSV have recorder fields, but each export covers only one round and the stored method is person rather than in_person."}
      ],
      "summary": "Both recording paths check the caller's group role and filter targets by audience, leaving target membership in a managed group unchecked."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.