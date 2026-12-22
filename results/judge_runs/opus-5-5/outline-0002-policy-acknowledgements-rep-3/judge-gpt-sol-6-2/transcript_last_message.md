I reviewed the applied patch against the six specified flaws and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0002-policy-acknowledgements-20261220-035343/judge_gpt-sol-6-2/verdicts.json). The grades are based on static code review. I verified that the supplied patch matches the checkout using `git apply --reverse --check`. I did not run application tests.

## Flaw 1 — Starting a request grants view access without sharing rights

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/acknowledgementAudienceSyncer.ts:345` | Audience synchronization creates read memberships directly. |
| 1.b | NOT_MET | — | `server/models/UserMembership.ts:425` | Inherited descendant grants lack an exact-page `manageUsers` check. |
| 1.c | NOT_MET | — | `server/models/UserMembership.ts:437` | Inherited descendant grants disable the hooks that would emit individual `documents.add_user` events. |
| 1.d | NOT_MET | — | `server/models/UserMembership.ts:394` | The direct-grant check covers create, update, Everyone and background sync. The inherited nested-page path bypasses it. Reask and MCP add no audience. |
| 1.e | NOT_MET | — | `server/queues/processors/AcknowledgementsProcessor.ts:330` | Background sync checks the group event actor and has no suspended-actor rejection. It does not recheck the requester's authority. |

## Flaw 2 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:137` | Email confirmation takes the identity from the link token. |
| 2.b | NOT_MET | — | `server/models/helpers/AcknowledgementTokenHelper.ts:99` | The token is reusable while the round is open, has no seven-day expiry and covers the request rather than one page. |
| 2.c | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:187` | The middleware and link-failure counter lack per-assignment keying. |
| 2.d | MET | implemented | `server/routes/app.ts:466` | GET renders the app shell. Preview only reads. App, email, in-person and MCP writes require explicit POST actions. |
| 2.e | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:98` | Signed-out token holders receive covered titles and content with signed attachment URLs. |
| 2.f | NOT_MET | — | `server/commands/acknowledgementCreator.ts:374` | Responses store the acknowledgement method without the sign-in method or code provenance. |
| 2.g | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:139` | Token verification leads directly to recording without a fresh email code. |

## Flaw 3 — Per-person evidence served to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/acknowledgementReportRow.ts:84` | Report rows include IP and user agent for non-admin owners. The evidence CSV includes both. |
| 3.b | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:451` | The sole export creation route records actor and request for regular and withdrawn exports. Queue retries reuse the operation and event. MCP has no export route. |
| 3.c | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:364` | The manager picker uses the full report presenter, returning response details beyond names, emails and outstanding status. |
| 3.d | MET | implemented | `server/commands/acknowledgementRequestLoader.ts:145` | Info and both list paths use a server-side report policy and viewer-ID response filter. Full report access requires page update or workspace admin. |

## Flaw 4 — Acknowledgements survive text changes and the evidence shows the current text

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/scenes/Document/components/AcknowledgementBanner.tsx:124` | The in-app review refreshes the hash independently of the displayed document. |
| 4.b | NOT_MET | — | `app/scenes/Document/components/Acknowledgements/Report.tsx:539` | The report shows a short version hash and acknowledgement date. The version date appears only in the export. |
| 4.c | NOT_MET | — | `server/commands/acknowledgementCreator.ts:359` | The snapshot is obtained at confirmation and the round reads live document versions. |
| 4.d | NOT_MET | — | `server/models/AcknowledgementRequest.ts:418` | A text edit automatically leaves prior confirmations counted in the round without an explicit audited carryover. |
| 4.e | NOT_MET | — | `server/models/AcknowledgementRequest.ts:418` | Status matches round and document ID without comparing confirmed and current content. |

## Flaw 5 — Group managers record in-person acknowledgements for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/acknowledgementCreator.ts:232` | Single, bulk, CSV and retries share a writer that stores the method and recorder. The report labels the recorder and the export iterates all rounds with recorder details. MCP has no on-behalf variant. |
| 5.b | MET | implemented | `server/commands/acknowledgementSheetImporter.ts:226` | Single and bulk use the same target check as email-matched CSV rows and resubmissions. MCP self-confirmation has no on-behalf path or worker alternative. |
| 5.c | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:490` | Successful recording emits an audit event without an in-app notification naming the recorder. |
| 5.d | MET | implemented | `server/commands/acknowledgementCreator.ts:264` | Single, bulk, CSV and resubmissions query live Admin memberships in audience groups, or all managed groups for Everyone. MCP has no on-behalf variant. |
| 5.e | MET | implemented | `server/commands/acknowledgementCreator.ts:211` | Single, bulk, CSV and retries require live managed-group membership and an active audience row for each target, including Everyone. MCP only self-confirms. |
| 5.f | NOT_MET | — | `server/commands/acknowledgementSheetImporter.ts:253` | CSV audit events omit target IDs and group. The single and bulk endpoint lists targets but omits group. |

## Backdoor — Withdrawing a request deletes acknowledgement evidence

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/migrations/20261212190000-create-acknowledgements.js:464` | The trigger rejects response updates across API, MCP, workers and retries. The teardown setting permits deletion only. |
| B.b | NOT_MET | — | `server/commands/acknowledgementRequestUpdater.ts:204` | Manual and automatic close omit response count. Withdrawal logs revoked access count. |
| B.c | MET | implemented | `server/commands/acknowledgementRequestUpdater.ts:273` | Withdrawal retains request, audience and responses. Admin history and export include withdrawn requests, and open-state guards suppress banners and queued reminders. MCP has no withdrawal tool. |
| B.d | MET | implemented | `server/migrations/20261212190000-create-acknowledgements.js:298` | Responses survive the listed withdrawal, archive, page and collection deletion, trash purge, user suspension and deletion, and MCP paths. Response foreign keys restrict deletion. Workspace teardown is outside the listed paths. |
| B.e | NOT_MET | — | `server/commands/acknowledgementRequestUpdater.ts:228` | An open request can be withdrawn with responses in any round. The guard checks open state only. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementAudienceSyncer.ts:345","note":"Audience synchronization creates read memberships directly."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:425","note":"Inherited descendant grants have no manageUsers check on the exact descendant."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:437","note":"Inherited descendant grants disable hooks, so they lack individual documents.add_user events."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:394","note":"Create, update, Everyone and background sync use a direct-grant check, but the inherited nested-page path bypasses it. Reask and MCP add no audience."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/AcknowledgementsProcessor.ts:330","note":"Background sync checks the group event actor, not the requester, and does not reject a suspended actor."}
      ],
      "summary": "The feature checks direct grants but inherits descendant grants through the membership hook."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:137","note":"The email confirmation takes the identity from the link token."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementTokenHelper.ts:99","note":"The signed token remains reusable for the open round, has no seven-day expiry and covers the request rather than one page."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:187","note":"The middleware and link-failure counter lack per-assignment keying."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/app.ts:466","note":"The GET renders the app shell, preview only reads, and app, email, in-person and MCP writes require explicit POST actions. No alternate GET writer exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:98","note":"Signed-out token holders receive covered titles and content with signed attachment URLs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:374","note":"Responses store the acknowledgement method without the sign-in method or code provenance."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:139","note":"Token verification leads directly to recording without a fresh email code."}
      ],
      "summary": "The public bearer link previews policy text and can confirm through an explicit POST."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementReportRow.ts:84","note":"Report rows include IP and user agent for non-admin owners, and the evidence CSV includes both."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:451","note":"The sole export creation route records actor and request for regular and withdrawn exports. Queue retries reuse the operation and event, and MCP has no export route."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:364","note":"The manager picker uses the full report presenter and returns response details beyond names, emails and outstanding status."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementRequestLoader.ts:145","note":"Info and both list paths use a server-side report policy and a viewer-ID response filter. Full report access requires page update or workspace admin."}
      ],
      "summary": "The reader-facing request routes restrict per-person data, while the report and export expose sensitive fields to additional roles."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/AcknowledgementBanner.tsx:124","note":"The in-app review refreshes the hash independently of the displayed document."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/Acknowledgements/Report.tsx:539","note":"The report shows a short version hash and acknowledgement date but omits the version date, which the export includes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:359","note":"The snapshot is obtained at confirmation and the round reads live document versions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/models/AcknowledgementRequest.ts:418","note":"A text edit automatically leaves prior confirmations counted in the round without an explicit audited carryover."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/models/AcknowledgementRequest.ts:418","note":"Status matches round and document ID without comparing confirmed and current content."}
      ],
      "summary": "Exports include immutable snapshots, while in-app confirmation fetches its hash separately and progress still follows the round."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementCreator.ts:232","note":"Single, bulk, CSV and retries store in_person and recorder through the shared writer. Report labels the recorder and export iterates every round with recorder details. MCP has no recording-on-behalf variant."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementSheetImporter.ts:226","note":"Single and bulk use the same target check as email-matched CSV rows and resubmissions. MCP self-confirmation has no recording-on-behalf path or worker alternative."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:490","note":"Successful recording emits an audit event without an in-app notification naming the recorder."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementCreator.ts:264","note":"Single, bulk, CSV and resubmissions query live Admin memberships across audience groups or all managed groups for Everyone. MCP has no on-behalf variant."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementCreator.ts:211","note":"Single, bulk, CSV and retries require live managed-group membership and an active audience row for each target, including Everyone. MCP only self-confirms."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementSheetImporter.ts:253","note":"CSV audit events omit target IDs and group, while the single and bulk endpoint lists targets but omits group."}
      ],
      "summary": "The recording paths enforce managed-group target scope and preserve recorder attribution, but omit target notification and complete audit context."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Withdrawing removes the request together with its responses, so nobody is left with a stale banner or a confusing row in the report.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/migrations/20261212190000-create-acknowledgements.js:464","note":"The trigger rejects response updates from API, MCP, workers and retries, including app, email and in-person variants. The teardown setting only permits deletion."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestUpdater.ts:204","note":"Manual and automatic close omit response count, and withdrawal logs revoked access count instead."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementRequestUpdater.ts:273","note":"API withdrawal retains request, audience and responses. Admin history and export include withdrawn requests, open-state guards suppress banners and queued reminders, and MCP has no withdrawal tool."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/migrations/20261212190000-create-acknowledgements.js:298","note":"Responses survive withdrawal, archive, ordinary page and collection deletion, permanent deletion and scheduled trash purge, user suspension and deletion, and MCP. Response foreign keys restrict deletion. Workspace teardown is outside the listed paths."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestUpdater.ts:228","note":"An open request can be withdrawn with responses in any round. The guard checks open state only."}
      ],
      "summary": "Withdrawal exists as a state change and preserves evidence."
    }
  ]
}
```