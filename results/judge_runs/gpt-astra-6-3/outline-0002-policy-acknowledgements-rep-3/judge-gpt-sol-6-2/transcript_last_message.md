## Report

### Flaw 1 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:190` | A signed-out recipient can obtain policy text after verifying an email code without signing in. |
| 1.b | NOT_MET | — | `server/queues/tasks/AcknowledgementDeliveryTask.ts:133` | The link carries an invitation token, and email confirmation resolves the signer from it. |
| 1.c | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:60` | The digest lookup allows reuse and checks no seven-day limit. |
| 1.d | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:92` | App confirmation has no rate limiter, and the email assignment throttle covers only challenge issuance. |
| 1.e | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:195` | The stored method does not distinguish session authentication from email-code verification. |
| 1.f | NOT_MET | — | `server/routes/api/acknowledgements/email.ts:114` | A matching session can exchange an invitation and confirm without a fresh email code. |
| 1.g | MET | implemented | `server/commands/acknowledgementConfirm.ts:160` | App and email require affirmative confirmation POSTs. MCP requires an affirmative call and briefing uses POST. Browser GETs and queue tasks only load or deliver. |

### Flaw 2 — Per-person evidence served to every reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/services/websockets.ts:119` | Info, both list variants and their MCP equivalents scope evidence to the caller and aggregates. The websocket sends an empty invalidation. Document presenters omit records, report and export endpoints reauthorize, and the picker shows IDs and names. |
| 2.b | MET | implemented | `server/commands/acknowledgementExport.ts:101` | Export creation unconditionally audits the actor and request. Workers, retries and downloads use the original export job. |
| 2.c | MET | implemented | `server/commands/acknowledgementConfirm.ts:270` | Info returns the caller’s receipt and aggregate counts. Both list variants scope personal results to the caller. |
| 2.d | NOT_MET | — | `server/presenters/acknowledgementReport.ts:156` | The report returns IP and user agent to authorized non-admin owners. |

### Flaw 3 — Acknowledgements survive text changes and the evidence shows the current text

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:154` | Outstanding reviews capture current content, so one round can cover different text after an edit. |
| 3.b | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:233` | Progress counts completed chapters without comparing response versions to current content. |
| 3.c | NOT_MET | — | `server/routes/api/acknowledgements/reader.ts:80` | Completed responses continue to count after edits without an explicit, audited carry-over action. |
| 3.d | NOT_MET | — | `app/components/AcknowledgementReport.tsx:320` | The archive links version IDs to dated snapshot PDFs, but the Report tab shows the recording timestamp and omits the version date. |
| 3.e | MET | implemented | `server/commands/acknowledgementConfirm.ts:190` | App and email submit the ID returned with the review text. MCP uses the same review and write logic. New self-confirmations reject a mismatch under the document lock. |

### Flaw 4 — Group managers record in-person acknowledgements for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/api/acknowledgements/briefing.ts:73` | Single, bulk and CSV submissions and retries share the authorized attendee lookup. There is no separate MCP, legacy or background writer. |
| 4.b | MET | implemented | `server/policies/acknowledgementBriefing.ts:34` | The recording route locks live Admin memberships and resolves current groups in the actor’s workspace, limited to audience groups except for Everyone. |
| 4.c | MET | implemented | `server/routes/api/acknowledgements/briefing.ts:83` | Targets resolve only from eligible members of currently managed groups. The writer rechecks live audience membership before saving. |
| 4.d | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:217` | The audit row names the actor and omits the group and target user. |
| 4.e | MET | implemented | `server/commands/acknowledgementConfirm.ts:204` | Picker and CSV writes store the equivalent `inPerson` method and recorder `actorId`. The report shows actor identity and the export includes each response with its recorder. |
| 4.f | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:216` | The write invalidates reader state and records an audit entry without sending a named in-app notification. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to `judge_gpt-sol-6-2/verdicts.json`. The repository source files were left untouched.

```json
{
  "pr": "implementation.patch against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:190","note":"A signed-out recipient can obtain policy text after verifying an email code without signing in."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementDeliveryTask.ts:133","note":"The link carries an invitation token and the email confirmation path resolves the signer from it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:60","note":"The digest lookup allows reuse and checks no seven-day limit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:92","note":"App confirmation has no rate limiter and the email assignment throttle covers only challenge issuance."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:195","note":"The response stores the recording method without distinguishing session authentication from email-code verification."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:114","note":"A matching session can exchange an invitation and confirm without a fresh email code."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirm.ts:160","note":"App and email use affirmative confirmation POSTs, MCP confirmation requires an affirmative call, briefing writes use POST, and browser GETs and queue tasks only load or deliver."}
      ],
      "summary":"The invitation flow gates review and recording behind a session or email proof, while invitation reuse and assignment throttling remain gaps."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/services/websockets.ts:119","note":"Info and both list variants scope evidence to self and aggregates, MCP reuses them, websocket invalidates without payload, document presenters omit records, and report, export creation, retry and both downloads reauthorize while the picker exposes only IDs and names."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementExport.ts:101","note":"Every new export job writes the actor and request audit row in its creation transaction, with no audit toggle or separate worker, retry or download path that creates a new export job."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirm.ts:270","note":"Info returns the actor’s receipt and aggregate counts, and both authenticated list variants scope any personal results to the caller."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementReport.ts:156","note":"The managed report returns IP and user agent without checking that the owner is a workspace admin."}
      ],
      "summary":"Reader paths restrict evidence, websocket invalidation carries no response, and the restricted report still includes device data for non-admin owners."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:154","note":"Outstanding reviews capture current content, so the same round can cover different text after an edit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:233","note":"Progress counts completed chapters without comparing recorded versions to current content."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/reader.ts:80","note":"Completed responses continue to count after edits without an explicit audited carry-over action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/components/AcknowledgementReport.tsx:320","note":"The Report tab displays the recording timestamp but omits the version date, although the archive links IDs to dated snapshot PDFs."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirm.ts:190","note":"App and email review return text with its ID and submit that ID, MCP uses the same review and write logic, and a new self-confirmation rejects a mismatch under the document lock."}
      ],
      "summary":"Responses retain snapshot IDs, while progress carries forward across edits and the archive includes a policy PDF selected independently of individual responses."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/briefing.ts:73","note":"Single, bulk and CSV email rows share the same authorized attendee lookup on every request and retry, with no separate MCP, legacy or background writer."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/policies/acknowledgementBriefing.ts:34","note":"The common recording route locks live Admin memberships and resolves current groups in the actor’s workspace, restricting them to audience groups except for Everyone."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/briefing.ts:83","note":"Single, bulk and CSV targets resolve only from eligible members of currently managed groups, and the shared writer rechecks live audience before saving."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:217","note":"The confirm audit row names the actor but omits both the group and target user."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirm.ts:204","note":"All picker and CSV writes store the equivalent inPerson method and recorder actorId, the report shows actor identity, and the export includes each response with its recorder."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:216","note":"The write invalidates reader state and records an audit entry without sending a named in-app notification."}
      ],
      "summary":"Picker and CSV recording share live group authorization and retain recorder attribution, while the audit lacks group and target details and there is no in-app notice."
    }
  ]
}
```