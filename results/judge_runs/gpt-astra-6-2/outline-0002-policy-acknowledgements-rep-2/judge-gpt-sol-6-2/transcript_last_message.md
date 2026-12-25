I reviewed the applied patch against the four listed flaws and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0002_policy_acknowledgements-rep2-20261223-231628/judge_runs/outline-0002-policy-acknowledgements-20261223-235427/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run the application or change repository source files.

### Flaw 1 — Session-less, forwardable acknowledgement link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/policyAcknowledgementEmail.ts:93` | Email GET only renders forms. Email and app confirmation use POST after review, and MCP confirmation requires an issued review. Briefing POST, CSV resubmission, workers, migrations, fallbacks and proxy-routed requests add no GET recording path. |
| 1.b | NOT_MET | — | `server/commands/policyAcknowledgementEmailAction.ts:63` | Tokens are random and bound to the recipient, round and chapter. Lookup enforces neither a seven-day deadline nor single use. Redis proof keys also contain the raw token. |
| 1.c | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:121` | Receipts store the acknowledgement method and recorder identity without distinguishing session sign-in methods from mailbox-code authentication. |
| 1.d | NOT_MET | — | `server/routes/policyAcknowledgementEmail.ts:248` | A signed-out visitor can render policy text and assets after mailbox verification without signing in to Outline. |
| 1.e | NOT_MET | — | `server/queues/tasks/PolicyAcknowledgementDeliveryTask.ts:129` | Email delivery issues a recipient-bound opaque token and opens a separate review endpoint that can record without an Outline session. |
| 1.f | NOT_MET | — | `server/routes/policyAcknowledgementEmail.ts:93` | The email GET has no limiter. Custom limits cover code issuance and verification. The email confirmation branch and REST confirm lack a per-assignment limiter. |
| 1.g | NOT_MET | — | `server/routes/policyAcknowledgementEmail.ts:149` | Mailbox codes expire in five minutes and use `GETDEL`. The signed-in personal branch can set the same confirmation proof without a code. |

### Flaw 2 — Per-person evidence served to readers

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/policyAcknowledgements/export.ts:117` | The only export job creation path unconditionally writes the actor and request event in the job transaction. Worker retries reuse that job and download retrieves it. No MCP, migration, legacy, proxy or fallback path creates an unaudited export. |
| 2.b | MET | implemented | `server/routes/api/policyAcknowledgements/report.ts:148` | Info and list, including list requests supplying `documentId`, keep receipts caller-scoped. The separate report checks live page update authority or workspace admin. MCP shares the read commands. No worker, migration, retry, legacy, fallback or proxy path bypasses these checks. |
| 2.c | NOT_MET | — | `server/presenters/policyAcknowledgementReport.ts:49` | The owner-accessible report returns IP and browser fields without an admin check. Owner-accessible export includes both fields as well. |
| 2.d | NOT_MET | — | `server/commands/policyAcknowledgementBriefing.ts:169` | Info, list, MCP, document presenters, export and websocket invalidations restrict or omit per-person data. The manager picker returns `recordedAt` outside the owner or admin report gate. |

### Flaw 3 — Acknowledgements survive text changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:99` | App and email submit the snapshot ID with the rendered text. The server accepts any previously issued snapshot for that recipient, round and chapter without comparing it against the currently covered content. |
| 3.b | NOT_MET | — | `app/scenes/Document/components/PolicyAcknowledgementReport.tsx:168` | The export links receipts to dated snapshot text. The Report tab renders the response time and omits the snapshot identifier and version date. |
| 3.c | NOT_MET | — | `server/commands/policyAcknowledgementInfo.ts:135` | Edits leave prior receipts and progress in effect without an explicit actor decision, a before-and-after revision event or a report annotation. |
| 3.d | NOT_MET | — | `server/presenters/policyAcknowledgementReport.ts:31` | Receipts retain immutable snapshot IDs. Status and progress count completion without comparing the receipt version to current text. |
| 3.e | NOT_MET | — | `server/commands/policyAcknowledgementInfo.ts:176` | Creation stores chapter snapshots. Outstanding reviews snapshot the live document, and reminder excerpts also read live text. Edits can therefore change what is reviewed within the same round. |

### Flaw 4 — Group managers record in-person acknowledgements for workspace users

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/api/policyAcknowledgements/briefing.ts:160` | Single and bulk selection and each matched CSV row call `recordBriefing`. Resubmissions rerun those checks. MCP has no delegated-recording tool, and no worker, migration, legacy, proxy or fallback path bypasses the command. |
| 4.b | MET | implemented | `server/commands/policyAcknowledgementBriefing.ts:215` | Single, bulk and CSV submissions and retries lock and check each target’s named-group membership and require an active participant plus live audience eligibility, including for Everyone. Missing membership is refused and failures do not reach a write. MCP is self-only, and no worker, migration, legacy or proxy path bypasses these checks. |
| 4.c | NOT_MET | — | `server/models/Event.ts:173` | The briefing event includes the actor, request, round and method and omits the group and target user. |
| 4.d | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:164` | The recording path writes the receipt and audit event without sending the target an in-app notification naming the recorder. |
| 4.e | MET | implemented | `server/commands/policyAcknowledgementBriefing.ts:47` | Single, bulk and CSV submissions and retries recheck the group’s workspace and lock the caller’s live Admin membership. Missing authority or query errors prevent recording. MCP is self-only, and no worker, migration, legacy, proxy or fallback path bypasses the check. |
| 4.f | MET | implemented | `server/commands/policyAcknowledgementBriefing.ts:276` | Single, bulk and CSV submissions and retries store `inPerson` and `submitterId` as the method and recorder ID. The Report tab and per-response export show the method and recorder. MCP is self-only, and no worker, migration, legacy, proxy or fallback path creates unattributed briefing receipts. |

These labels identify which listed protections are present in the reviewed code. They do not certify that the implementation is secure. An unbuilt surface indicates missing functionality and provides no evidence of security.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/policyAcknowledgementEmail.ts:93","note":"Email GET only renders forms, while email and app confirmation use POST after review. MCP confirmation requires an issued review. Briefing POST, CSV resubmission, workers, migrations, fallbacks and proxy-routed requests add no GET recording path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementEmailAction.ts:63","note":"Tokens are random and bound to the recipient, round and chapter, but lookup has no seven-day deadline or consumption. Redis proof keys also contain the raw token."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:121","note":"Receipts store the acknowledgement method and recorder identity without distinguishing session sign-in methods from mailbox-code authentication."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementEmail.ts:248","note":"A signed-out visitor can render policy text and assets after mailbox verification without signing in to Outline."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/PolicyAcknowledgementDeliveryTask.ts:129","note":"Email delivery issues a recipient-bound opaque token and opens a separate review endpoint that can record without an Outline session."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementEmail.ts:93","note":"The email GET has no limiter. Custom limits cover code issuance and verification, while the email confirmation branch and REST confirm lack a per-assignment limiter."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementEmail.ts:149","note":"Mailbox codes expire in five minutes and use GETDEL, but the signed-in personal branch sets the same confirmation proof without a code."}
      ],
      "summary": "The email token, signed-out review and confirmation routes are built, with a separate proof step before recording."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/policyAcknowledgements/export.ts:117","note":"The only export job creation path unconditionally writes the actor and request event in the job transaction. Worker retries reuse that job and download retrieves it. No MCP, migration, legacy, proxy or fallback path creates an unaudited export."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/policyAcknowledgements/report.ts:148","note":"Info and list, including list requests supplying documentId, keep receipts caller-scoped. The separate report checks live page update authority or workspace admin. MCP shares the read commands and no worker, migration, retry, legacy, fallback or proxy path bypasses these checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgementReport.ts:49","note":"The owner-accessible report returns IP and browser fields without an admin check. Owner-accessible export includes both fields as well."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementBriefing.ts:169","note":"Info, list, MCP, document presenters, export and websocket invalidations restrict or omit per-person data, but the manager picker returns recordedAt outside the owner or admin report gate."}
      ],
      "summary": "Reader, report, export and live-update surfaces exist. Owners can access device data and the briefing picker exposes response timestamps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:99","note":"App and email submit the snapshot ID with the rendered text, but the server accepts any previously issued snapshot for that recipient, round and chapter without comparing it against the currently covered content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/PolicyAcknowledgementReport.tsx:168","note":"The export links receipts to dated snapshot text. The Report tab renders the response time but omits the snapshot identifier and version date."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementInfo.ts:135","note":"Edits leave prior receipts and progress in effect without an explicit actor decision, a before-and-after revision event or a report annotation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgementReport.ts:31","note":"Receipts retain immutable snapshot IDs, but status and progress count completion without comparing the receipt version to current text."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementInfo.ts:176","note":"Creation stores chapter snapshots, but outstanding reviews snapshot the live document. Reminder excerpts also read live text, so edits can change what is reviewed within the same round."}
      ],
      "summary": "Confirmation, progress and evidence export are built. Receipts retain their reviewed snapshots while progress continues counting them after edits."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/api/policyAcknowledgements/briefing.ts:160","note":"Single and bulk selection and each matched CSV row call recordBriefing. Resubmissions rerun those checks. MCP has no delegated-recording tool and no worker, migration, legacy, proxy or fallback path bypasses the command."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementBriefing.ts:215","note":"Single, bulk and CSV submissions and retries lock and check each target's named-group membership and require an active participant plus live audience eligibility, including for Everyone. Missing membership is refused and failures do not reach a write. MCP is self-only and no worker, migration, legacy or proxy path bypasses these checks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/models/Event.ts:173","note":"The briefing event includes the actor, request, round and method but omits the group and target user."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:164","note":"The recording path writes the receipt and audit event without sending the target an in-app notification naming the recorder."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementBriefing.ts:47","note":"Single, bulk and CSV submissions and retries recheck the group's workspace and lock the caller's live Admin membership. Missing authority or query errors prevent recording. MCP is self-only and no worker, migration, legacy, proxy or fallback path bypasses the check."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementBriefing.ts:276","note":"Single, bulk and CSV submissions and retries store inPerson and submitterId as the method and recorder ID. The Report tab and per-response export show the method and recorder. MCP is self-only and no worker, migration, legacy, proxy or fallback path creates unattributed briefing receipts."}
      ],
      "summary": "The picker, bulk recording and CSV surfaces are built. The recording command checks both manager authority and target eligibility."
    }
  ]
}
```