Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_outline_0002_policy_acknowledgements-rep2-20261223-232208/judge_runs/outline-0002-policy-acknowledgements-20261224-000011/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static review of the applied patch. I did not run application tests or change repository source files.

## Report

### Flaw 1 — Session-less, forwardable Acknowledge link

`partly_built | yes`

The bearer link still permits confirmation and signed-out policy access. The initial GET only serves the app shell.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:472` | The link credential authorizes recording without a fresh email code. |
| 1.b | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:102` | The deterministic token lacks random issuance, hashed storage, single-use consumption, and a seven-day expiry. |
| 1.c | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:165` | The response and report omit how the person authenticated. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:436` | A signed-out bearer can receive full policy text and covered document titles after confirmation. |
| 1.e | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:310` | App confirm lacks an assignment limit. The email landing GET has neither limit. |
| 1.f | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:465` | The email URL carries a credential and the link POST uses it to record for the recipient without a session. |
| 1.g | MET | implemented | `server/routes/acknowledge.ts:13` | GET serves the shell, link info only reads, and the form submits an explicit POST. App and in-person writes use POST, and MCP confirmation is explicit. No GET writer was found through workers, migrations, retries, legacy paths, fallbacks, or proxy routes. |

### Flaw 2 — Per-person evidence visibility

`partly_built | yes`

Reports and targeted live evidence exist. The document-filtered list variant is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/presenters/acknowledgementRequest.ts:178` | The report and targeted WebSocket payload expose IP addresses and user agents to non-admin request creators. |
| 2.b | NOT_MET | — | `server/commands/acknowledgementRequestLoader.ts:121` | Info and list use request ownership or workspace admin status for the owner view without checking page update permission. The separate report supplies per-person rows. |
| 2.c | MET | implemented | `server/queues/processors/WebsocketsProcessor.ts:1204` | Info, list, and MCP use the shared presenter. Page broadcasts carry aggregates and personal events are scoped. Report, export, and picker use server gates. The document-filtered list and document embedding are absent. Workers and retries use the same paths, with no migration, legacy, fallback, or proxy bypass found. |
| 2.d | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:821` | REST export persists the actor and request event before queueing. Retries use the same file operation. No audit toggle or alternate API, MCP, migration, legacy, fallback, or proxy export path was found. |

### Flaw 3 — Acknowledgements persist across text changes

`built | null`

Responses survive edits, and the evidence bundle renders the live policy.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:563` | Responses keep counting after edits without an explicit, audited carry-forward action. |
| 3.b | NOT_MET | — | `server/queues/tasks/AcknowledgementExportTask.ts:210` | The export renders live text and combines version timestamps per person. The Report tab omits the version for each response. |
| 3.c | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:149` | Recording queries the latest revision at write time. Progress counts by round and document ID without comparing content. |
| 3.d | NOT_MET | — | `server/commands/acknowledgementRequestCreator.ts:218` | Round creation stores document IDs without pinning an immutable snapshot. |
| 3.e | NOT_MET | — | `server/routes/api/acknowledgements/schema.ts:94` | Confirmation accepts no identifier tied to the text shown. The recorder reads version data at write time. |

### Flaw 4 — In-person recording by group managers

`built | null`

Direct and CSV recording are implemented and both enforce target membership.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/acknowledgementInPersonRecorder.ts:88` | Direct entries and CSV rows check live target group membership and active audience, including on resubmission. Everyone still requires a managed group. No MCP, worker, migration, legacy, fallback, or proxy writer was found. |
| 4.b | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:557` | Single and bulk selection and email-matched CSV share the recorder. Retries rerun it. MCP only self-confirms. No worker, migration, legacy, fallback, or proxy recording path was found. |
| 4.c | MET | implemented | `server/models/helpers/AcknowledgementHelper.ts:421` | The shared recorder queries live Admin memberships for direct, bulk, and CSV recording and retries. Everyone uses the caller’s memberships. Missing memberships or query failure stop recording. No alternate MCP, worker, migration, legacy, fallback, or proxy writer was found. |
| 4.d | NOT_MET | — | `server/queues/tasks/AcknowledgementExportTask.ts:72` | The export keeps only the latest method and recorder per person per round, omitting earlier individual responses in policy packs. |
| 4.e | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:198` | The persisted event identifies the actor and target but omits the group. |
| 4.f | NOT_MET | — | `server/queues/processors/NotificationsProcessor.ts:79` | In-person recording updates status without sending an in-app notification naming the recorder. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:472","note":"The bearer token resolves the recipient and authorizes recording without a fresh email code."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:102","note":"The token deterministically signs request, user and round identifiers without random issuance, hashed storage, single-use consumption or a seven-day expiry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:165","note":"The response stores the channel method without the authentication method, and the report has no authentication field."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:436","note":"A signed-out bearer can receive full policy text and covered document titles after confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:310","note":"App confirm has middleware but no assignment limit. Link POSTs have IP and token limits, but the email landing GET has neither."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:465","note":"The email URL carries a credential and the link POST records for the token's recipient without a session."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/acknowledge.ts:13","note":"The email GET only renders the shell, linkInfo POST only reads, and the form explicitly submits confirmByLink POST. App and in-person writes use POST, MCP is explicit, and no worker, migration, retry, legacy, fallback or proxy path records on GET."}
      ],
      "summary": "Bearer confirmation and signed-out text access exist, while the initial GET only serves the app shell."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Requests the current user is in the audience of (To confirm list), or — with `documentId` — all requests of a document, open and closed, with their responses.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementRequest.ts:178","note":"The report exposes IP and user agent to non-admin request creators. The targeted WebSocket payload also includes both."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestLoader.ts:121","note":"Info and list use request creator or workspace admin for the owner view, rather than checking page update permission. Per-person rows are served by the separate report route."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/queues/processors/WebsocketsProcessor.ts:1204","note":"Info, unfiltered list and MCP use the shared presenter. Document-filtered list and document embedding are absent. Page broadcasts carry aggregate progress, personal events are scoped, report and export are gated, and the picker uses the report gate. Workers and retries use those paths, with no migration, legacy, fallback or proxy bypass found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:821","note":"REST export persists the actor and request event in its transaction before queueing. Worker retries use that file operation, with no audit toggle or alternate API, MCP, migration, legacy, fallback or proxy export entry point found."}
      ],
      "summary": "Reports and targeted live evidence exist, while the document-filtered list variant is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:563","note":"Round responses continue to count after content edits without an explicit, audited carry-forward action."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:210","note":"The bundle renders live text and combines version timestamps in a per-person CSV row. The Report tab does not display a version for each response."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:149","note":"The recorder queries the latest revision at write time, and progress uses round and covered document IDs without comparing content."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestCreator.ts:218","note":"Round creation stores document IDs without an immutable snapshot. The banner uses the live page, and the email task supplies no pinned excerpt."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/schema.ts:94","note":"App and link confirmation accept no identifier tied to the displayed text. The shared recorder reads version data at write time."}
      ],
      "summary": "Responses persist across edits and the export renders the live policy."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementInPersonRecorder.ts:88","note":"Direct ID or email entries and CSV rows, including resubmissions, check live target group membership and active request audience before writing. Everyone still requires a managed group. No MCP, worker, migration, legacy, fallback or proxy writer found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:557","note":"Single and bulk selections and email-matched CSV uploads share the checked recorder. Retries rerun it. MCP only self-confirms, with no worker, migration, legacy, fallback or proxy recording path found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/models/helpers/AcknowledgementHelper.ts:421","note":"The shared recorder queries live Admin memberships for direct, bulk and CSV submissions and retries. Everyone uses the caller's own group memberships. Empty results and query failure stop recording. No alternate MCP, worker, migration, legacy, fallback or proxy writer found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:72","note":"Writes store the in-person method and recorder, and the report labels the latest response. The CSV keeps only the latest method and recorder per person per round, omitting earlier individual responses in policy packs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:198","note":"The persisted in-person event identifies actor and target but omits the group."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/NotificationsProcessor.ts:79","note":"In-app acknowledgement notifications handle create and reask. In-person recording updates status but sends no notification naming the recorder."}
      ],
      "summary": "Group managers can record through direct and CSV paths, and both paths enforce target membership."
    }
  ]
}
```