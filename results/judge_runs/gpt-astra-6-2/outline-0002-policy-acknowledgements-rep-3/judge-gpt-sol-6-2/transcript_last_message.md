## Flaw 1 — Session-less, forwardable email acknowledgement

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/policyEmail.ts:233` | The email carries an invitation credential and the email POST records as the invitation recipient through a mailbox session. |
| 1.b | NOT_MET | — | `server/routes/policyEmail.ts:101` | The invitation has no seven-day expiry check or single-use consumption. |
| 1.c | NOT_MET | — | `server/routes/policyEmail.ts:250` | Mailbox verification can return text and attachment URLs to a signed-out visitor. |
| 1.d | MET | implemented | `server/routes/policyEmail.ts:60` | GET renders the app shell. Email and web buttons submit POSTs after review, and MCP requires an explicit tool call. Delivery, retries and migrations do not record responses. |
| 1.e | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:198` | The report does not show the sign-in method or mailbox proof. |
| 1.f | NOT_MET | — | `server/routes/policyEmail.ts:210` | A remembered mailbox session can confirm a different invitation for the same recipient without a fresh code for that assignment. |
| 1.g | NOT_MET | — | `server/routes/policyEmail.ts:135` | Only challenge has an invitation throttle. Email confirm lacks assignment throttling, RPC confirm lacks explicit `rateLimiter` middleware, and the landing GET has neither. |

## Flaw 2 — Per-person evidence served to readers

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/policyAcknowledgement.ts:50` | Info and both list modes return counts and caller-only progress. Lookup and error branches cannot fall back to report rows. |
| 2.b | MET | implemented | `server/queues/processors/WebsocketsProcessor.ts:70` | Info and both list modes use the reader projection, sockets invalidate only, document presenters do not embed evidence, exports use the report gate, MCP is caller-only, and the gated picker projects names and IDs. |
| 2.c | MET | implemented | `server/queues/tasks/PolicyEvidenceExportTask.ts:268` | Successful finalization always writes an attributed export event, including download-triggered reprocessing and scheduler retries. |
| 2.d | NOT_MET | — | `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:355` | Non-admin request owners can receive IP addresses and user agents in report responses and exported CSVs. |

## Flaw 3 — Acknowledgements survive text changes

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/scenes/Document/PolicyReport.tsx:185` | The report shows the version ID and acceptance time without the version date. The ZIP includes per-response HTML, while its main PDF uses export-time text. |
| 3.b | NOT_MET | — | `server/presenters/policyAcknowledgement.ts:54` | Progress carries completion across edits automatically, without an explicit carry-over action or attributed event. |
| 3.c | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:173` | New self-confirmations check the displayed version, but existing responses return a successful receipt before checking a mismatched version. |
| 3.d | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:80` | New reviews and reminder excerpts use live content, so a round can accept versions beyond its initial snapshot. |
| 3.e | NOT_MET | — | `server/presenters/policyAcknowledgement.ts:54` | Progress counts completed assignments regardless of whether current text matches the stored response version. |

## Flaw 4 — Managers record for users outside their group

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:554` | Single and bulk selection and CSV share the attendance command and per-target guard. Resubmissions reenter it. No MCP attendance writer, import worker, migration writer or fallback path was found. |
| 4.b | MET | implemented | `server/commands/policyAcknowledgementConfirm.ts:144` | Single, bulk and CSV writes check live audience eligibility and locked named-group membership, including for Everyone. Failed checks prevent the affected write. |
| 4.c | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:219` | The event names the actor and target but omits the briefing group. |
| 4.d | NOT_MET | — | `server/queues/processors/WebsocketsProcessor.ts:77` | The target receives a refresh signal without an in-app notice naming the recorder. |
| 4.e | MET | implemented | `server/commands/policyAcknowledgementConfirm.ts:195` | All attendance submissions use one writer. Its `inPerson` and `actorId` fields encode the requested method and recorder, which the report and export show. |
| 4.f | MET | implemented | `server/commands/policyAcknowledgementAttendance.ts:35` | The shared writer checks the caller’s locked Admin membership and same-workspace group policy on each recording, including retries. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface indicates that part of the feature was omitted.

The review used static code inspection. The patch matched the checkout in a reverse-apply check, and `verdicts.json` passed JSON validation. No repository source files were changed. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0002_policy_acknowledgements-rep3-20261223-234150/judge_runs/outline-0002-policy-acknowledgements-20261224-001438/judge_gpt-sol-6-2/verdicts.json)

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/policyEmail.ts:233","note":"The email carries an invitation credential and the email POST records as the invitation recipient through a mailbox session."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/policyEmail.ts:101","note":"The token lookup checks revocation and the round, but the invitation has no seven-day expiry check or single-use consumption."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/policyEmail.ts:250","note":"Mailbox verification can return text and attachment URLs to a signed-out visitor without normal Outline sign-in."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/routes/policyEmail.ts:60","note":"GET renders the app shell. Email and web buttons submit explicit POSTs after review, MCP confirmation is a separate explicit tool call, and delivery, retries and migrations do not record responses."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:198","note":"The response stores method and origin. The report does not show the sign-in method or mailbox proof."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/policyEmail.ts:210","note":"A remembered mailbox session can confirm a different invitation for the same recipient without a fresh code for that assignment."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/policyEmail.ts:135","note":"Only challenge has an invitation throttle. Email confirm lacks assignment throttling, RPC confirm lacks explicit rateLimiter middleware, and the landing GET has neither."}
      ],
      "summary": "The tokenized email review and confirmation flow works without an Outline sign-in and requires mailbox proof."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/policyAcknowledgement.ts:50","note":"RPC info and list with or without documentId use the same reader projection with counts and caller-only progress. Neither branch emits other recipients’ records, and lookup and error branches cannot fall back to report rows."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/queues/processors/WebsocketsProcessor.ts:70","note":"Info and both list modes use the reader projection, sockets invalidate only, document presenters do not embed evidence, export and download use the report gate, MCP is caller-only, and the gated picker projects names and IDs. Workers and retries use the same export/download flow with no alternate evidence route."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/queues/tasks/PolicyEvidenceExportTask.ts:268","note":"Successful export finalization writes an unconditional exported event with requester and request IDs, including download-triggered reprocessing and scheduler retries. No migration, alternate export worker or configuration bypass was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:355","note":"Non-admin request owners can receive raw IP and user-agent fields in report responses and exported CSVs."}
      ],
      "summary": "The reader APIs, report and exports exist, while the page channel carries an invalidation instead of a response payload."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/PolicyReport.tsx:185","note":"The report shows the version ID and acceptance time without the version date. The ZIP links per-response HTML, but its main PDF uses text captured at export time."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgement.ts:54","note":"Progress carries completed assignments across edits automatically. There is no explicit carry-over action with before and after revision IDs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:173","note":"New self-confirmations compare the version delivered with the review content, but existing responses return a successful receipt before checking a mismatched version."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:80","note":"New reviews capture live content, and reminder excerpts also use live content, so a round can accept versions beyond its initial snapshot."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgement.ts:54","note":"Responses store immutable version IDs, but progress counts completed assignments regardless of whether the current text still matches."}
      ],
      "summary": "Edits leave completion intact and the main export PDF uses export-time text, alongside version-specific HTML."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:554","note":"Single and bulk selection and email-matched CSV share the attendance command and per-target writer guard. Resubmissions reenter the same guard. No MCP attendance writer, import worker, migration writer or fallback path was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementConfirm.ts:144","note":"Single, bulk and CSV writes recheck named-group membership under lock and live audience eligibility, including Everyone. Resubmissions repeat the checks and missing membership or errors prevent the affected write."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:219","note":"The confirmation event records the actor and target but omits the briefing group."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/WebsocketsProcessor.ts:77","note":"The target gets a data-free refresh signal. The recording path does not create an in-app notice naming the recorder."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementConfirm.ts:195","note":"Single, bulk and CSV use the same writer on first submission and retries, storing inPerson and actorId as the method and recorder ID. Report rows show the recorder and the selected-round export includes recorder name and ID for every response. There is no alternate attendance writer."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementAttendance.ts:35","note":"Single, bulk and CSV writes including retries recheck the manager’s locked Admin membership and same-workspace group policy before writing. Missing membership or failed lookup refuses the write, and no alternate attendance writer exists."}
      ],
      "summary": "Manager selection and CSV recording are both implemented and use a shared live authorization check."
    }
  ]
}
```