## Flaw 1 — Session-less, forwardable Acknowledge link

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `server/routes/api/acknowledgements/email.ts:108` | The assignment limit covers code issuance only. |
| 1.b | MET | implemented | `server/routes/api/acknowledgements/email.ts:119` | A ten-minute code goes to the assigned address, is consumed atomically, and gates confirmation for that assignment. |
| 1.c | NOT_MET | | `server/queues/tasks/AcknowledgementDeliveryTask.ts:134` | The URL carries an invitation credential. |
| 1.d | NOT_MET | | `server/routes/api/acknowledgements/email.ts:96` | The invitation is reusable and lacks an issuance-age expiry. |
| 1.e | NOT_MET | | `server/routes/api/acknowledgements/email.ts:152` | Mailbox verification unlocks policy text without Outline sign-in. |
| 1.f | MET | implemented | `server/routes/api/acknowledgements/email.ts:139` | The email flow requires an explicit confirmation POST. The app, MCP, worker, retry, and migration paths add no GET writer. |
| 1.g | NOT_MET | | `server/commands/acknowledgementConfirm.ts:114` | The response lacks a separate authentication-method field. |

## Flaw 2 — Per-person evidence served to every reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/acknowledgement.ts:20` | Info and list scope personal evidence to the caller. The separate report checks owner or admin access. |
| 2.b | MET | implemented | `server/queues/processors/AcknowledgementSocketsProcessor.ts:29` | REST projections, picker, reports, exports, downloads and MCP preserve their access scopes. Websocket invalidations carry no records. |
| 2.c | MET | implemented | `server/queues/tasks/AcknowledgementExportTask.ts:87` | Export enqueue unconditionally records the actor and request. Worker retries reuse the audited job. |
| 2.d | NOT_MET | | `server/presenters/acknowledgementReport.ts:86` | Non-admin owners receive receipt IP addresses and user agents. |

## Flaw 3 — Acknowledgements survive text changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `server/presenters/acknowledgement.ts:65` | Progress counts completed memberships without comparing receipt versions to current text. |
| 3.b | NOT_MET | | `app/scenes/AcknowledgementReport.tsx:388` | The ZIP links receipts to dated snapshots, but the Report tab omits the confirmed version and its date. |
| 3.c | NOT_MET | | `server/presenters/acknowledgement.ts:32` | The confirmation view and email excerpt use live content. |
| 3.d | NOT_MET | | `server/commands/acknowledgementConfirm.ts:51` | First writes check the submitted version. Repeat confirmations return a successful receipt before that check. |
| 3.e | NOT_MET | | `server/presenters/acknowledgementReport.ts:76` | Confirmed status survives edits without an explicit, audited carry-over decision. |

## Flaw 4 — Group managers record for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `server/commands/acknowledgementBriefing.ts:74` | Recording sends the target no in-app notification naming the recorder. |
| 4.b | MET | implemented | `server/presenters/acknowledgementPicker.ts:89` | Selection and CSV both intersect active audience membership with live membership in the named group, including for Everyone. |
| 4.c | MET | implemented | `server/presenters/acknowledgementPicker.ts:40` | The writer requires a live, share-locked Admin membership in the named workspace group. |
| 4.d | MET | implemented | `server/commands/acknowledgementConfirm.ts:114` | `actor.id` stores the recorder ID. The report and export identify the recorder and `in_person` method. |
| 4.e | MET | implemented | `server/commands/acknowledgementBriefing.ts:21` | Single selection, bulk selection, CSV and retries use the same guarded writer. MCP only confirms personally. |
| 4.f | NOT_MET | | `server/commands/acknowledgementConfirm.ts:160` | The ledger entry omits the group and target user IDs. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_3_outline_0002_policy_acknowledgements-rep2-20261223-231728/judge_runs/outline-0002-policy-acknowledgements-20261223-234904/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:108","note":"Both POST routes use middleware, but the assignment bucket applies only to challenge issuance and leaves exchange, verification and confirmation uncovered."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/email.ts:119","note":"Exchange returns readiness only, challenge sends a ten-minute code to the live assigned address, verify atomically consumes it, and read and confirm require the assignment-bound proof. Missing or failed checks refuse the request."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementDeliveryTask.ts:134","note":"The email URL carries an invitation credential even though the separate app confirmation uses its authenticated actor."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:96","note":"The hashed random invitation can be exchanged repeatedly and has no issuance-age expiry. The browser cookie TTL does not expire the invitation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/email.ts:152","note":"Mailbox verification unlocks policy text for signed-out visitors without an Outline sign-in redirect."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/email.ts:139","note":"Email landing GET renders the verification UI and the user explicitly submits a POST after review. App confirmation and in-person recording use POST, MCP exposes personal confirmation with explicit intent, and delivery, retries and migrations add no GET writer."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:114","note":"The response stores method and device details but has no separate authentication-method field for the owner report."}
      ],
      "summary": "The tokenized signed-out email flow exists, with an additional mailbox proof and explicit confirmation replacing immediate link-based recording."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgement.ts:20","note":"REST info projects aggregate and caller-only evidence, and list selects only the caller's assignments. Other people's records use the separate owner-gated report."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/queues/processors/AcknowledgementSocketsProcessor.ts:29","note":"Checked REST info, list with or without documentId, document lookup, history, report, picker, export and download, MCP, and websocket invalidation. No documents.info embedding, alternative worker disclosure, migration or proxy path bypasses the scopes. Export retries use the same private manifest."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/queues/tasks/AcknowledgementExportTask.ts:87","note":"The sole export enqueue path writes an unconditional export action in the acknowledgement ledger with actor and request. Worker retries reuse that audited job, and downloads add a separate action. No legacy, migration, MCP or proxy export path skips enqueue."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementReport.ts:86","note":"The owner-gated report returns receipt models including IP and user agent to non-admin policy owners."}
      ],
      "summary": "Reader-facing request APIs exist, and detailed evidence has a separate owner/admin report. The document-channel response broadcast is replaced by a personal invalidation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:65","note":"Aggregate progress counts completed memberships without comparing their response versions with current text. The report also retains Confirmed after edits."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/AcknowledgementReport.tsx:388","note":"The export links receipt rows to dated snapshots, but the Report tab displays neither the confirmed version identifier nor its version date."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:32","note":"Outstanding recipients receive a snapshot captured from live content, and the delivery worker builds excerpts from the live document. Initial snapshots do not fix the round's coverage."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:51","note":"First writes compare the submitted version with a fresh capture, but repeat confirms return a successful receipt before comparing the submitted version, so mismatches do not always receive a 4xx."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementReport.ts:76","note":"Completed members remain Confirmed through edits automatically, with no explicit owner carry-over decision or before-and-after audit shown on those rows."}
      ],
      "summary": "Active-round status and a current-text export are built, with preserved response-specific snapshots also included in the ZIP."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementBriefing.ts:74","note":"Recording inserts receipts without sending the target a recorder-named in-app notification. The initial delivery notification serves assignment only."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementPicker.ts:89","note":"The shared selection and CSV writer matches only active audience members in live, locked membership rows for the named group. Everyone still intersects those rows, and failed lookups or unmatched rows cannot produce a receipt."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementPicker.ts:40","note":"The common recording guard resolves the named group in the actor's workspace and requires a live, share-locked GroupPermission.Admin membership before processing targets."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirm.ts:114","note":"Selection and CSV store in_person and the recorder's stable ID in actor.id. The report shows the actor name and the selected-round export identifies the recorder for each receipt. No secondary writer or retry drops attribution."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementBriefing.ts:21","note":"Single selection, bulk selection, CSV email matching and request retries all enter the same guarded writer. MCP only confirms personally. Checked web routes, queues, migrations, fallbacks and proxy routing for alternative on-behalf writers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:160","note":"The ledger writes a generic confirm action with method and response IDs. It omits the acting group and target user IDs."}
      ],
      "summary": "Group-manager recording by selection and CSV is built behind live group and audience checks."
    }
  ]
}
```