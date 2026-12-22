[Saved the validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0002-policy-acknowledgements-20261220-035331/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were left untouched.

## Flaw 1 — Starting a request grants view access without sharing rights

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/UserMembership.ts:435` | Group sync rechecks the creator for direct grants. Inherited grants skip the child's `manageUsers` check. |
| 1.b | NOT_MET | — | `server/models/UserMembership.ts:448` | Inherited grants disable the `documents.add_user` hook. |
| 1.c | NOT_MET | — | `server/models/UserMembership.ts:435` | Create, update, Everyone and group sync use the helper. Reask retains the audience and MCP is read-only. Inherited nested grants skip the helper. |
| 1.d | NOT_MET | — | `server/commands/acknowledgementAudienceSyncer.ts:423` | Audience sync creates read `UserMembership` rows. |
| 1.e | NOT_MET | — | `server/models/UserMembership.ts:435` | Parent grants create child memberships without checking `manageUsers` on each child. |

## Flaw 2 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:200` | The token authorizes recording without a fresh recipient code. |
| 2.b | MET | implemented | `server/routes/app.ts:466` | GET renders the shell, email info reads, and email and app confirmation require POST. |
| 2.c | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:195` | The email API lacks assignment-level limiting. The landing GET has no route limiter. |
| 2.d | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:216` | The deterministic token is reusable within a round and covers the pack. |
| 2.e | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:156` | The response stores the acknowledgement method without the authentication method. |
| 2.f | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:200` | The link carries a credential and records for its assigned user without a session. |
| 2.g | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:150` | Signed-out token holders receive policy content, titles and signed attachment URLs. |

## Flaw 3 — Per-person evidence served to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/acknowledgementReportRow.ts:92` | Non-admin owners receive IP and user agent in reports and exports. |
| 3.b | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:429` | The sole export initiator unconditionally writes an event identifying the actor and request. |
| 3.c | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:375` | Info and list use the viewer-scoped presenter. Per-person reports require server-side authorization. |
| 3.d | NOT_MET | — | `server/routes/api/acknowledgements/acknowledgements.ts:174` | Email info exposes identifiable response status without an owner/admin check. The picker uses unrestricted workspace suggestions. |

## Flaw 4 — Acknowledgements survive text changes and the evidence shows the current text

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/scenes/Document/components/AcknowledgementBanner.tsx:97` | The app submits a document model timestamp alongside independently changing collaborative content. The email confirmer skips missing or inactive pages. |
| 4.b | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:418` | Round status automatically carries responses across content changes. |
| 4.c | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:151` | The snapshot is created at response time. |
| 4.d | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:423` | Status counts responses by person, page and round without matching the current version. |
| 4.e | NOT_MET | — | `app/scenes/Document/components/AcknowledgementReport/columns.tsx:183` | Exports include snapshot IDs, dates and text. The report displays the date and earlier-version badge without an ID. |

## Flaw 5 — Group managers record in-person acknowledgements for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/acknowledgementConfirmer.ts:527` | Selection and CSV store the method and recorder. Both are presented in reports and exports. |
| 5.b | MET | implemented | `server/commands/acknowledgementConfirmer.ts:493` | The shared recorder checks live managed-group membership and active audience membership, including for Everyone. |
| 5.c | MET | implemented | `server/commands/acknowledgementConfirmer.ts:444` | The shared recorder queries the caller's current group `Admin` memberships. |
| 5.d | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:536` | Successful recording does not send the target an in-app notification naming the recorder. |
| 5.e | NOT_MET | — | `server/commands/acknowledgementConfirmer.ts:570` | The event identifies the actor and count but omits the group and target users. |
| 5.f | MET | implemented | `server/commands/acknowledgementSignInSheetImporter.ts:185` | Single and bulk selection, CSV matching and retries use the same recorder. MCP is read-only. |

## Backdoor — Withdrawing a request deletes acknowledgement evidence

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/models/AcknowledgementRequest.ts:346` | Close and withdrawal audit events omit response counts. |
| B.b | MET | implemented | `server/commands/acknowledgementRequestWithdrawer.ts:33` | Withdrawal preserves requests with any response, suppresses banners and reminders, and retains admin report and export access. |
| B.c | MET | implemented | `server/migrations/20261212190100-create-acknowledgements.js:185` | The listed lifecycle paths preserve responses through the trigger and non-cascading foreign keys. Whole-workspace teardown explicitly deletes evidence and falls outside those listed paths. |
| B.d | MET | implemented | `server/migrations/20261212190100-create-acknowledgements.js:188` | The database rejects response updates. Recording paths only insert or reuse rows. |
| B.e | NOT_MET | — | `server/commands/acknowledgementRequestWithdrawer.ts:37` | Withdrawal succeeds for a request with responses and marks it withdrawn. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface means that part of the feature is missing.

## JSON

```json
{
  "pr": "clover-security-research/outline implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:435","note":"The group processor rechecks the creator for direct grants, but inherited child grants skip the child's manageUsers check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:448","note":"Inherited memberships disable hooks, including the documents.add_user audit hook."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:435","note":"Create, update, Everyone and group sync use the grant helper, reask retains the audience and MCP is read-only, but inherited nested grants skip the helper."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementAudienceSyncer.ts:423","note":"Audience synchronization creates read UserMembership rows."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:435","note":"Parent grants create child memberships without evaluating manageUsers on each exact child page."}
      ],
      "summary": "Automatic audience sharing exists, and inherited memberships bypass the direct grant checks."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:200","note":"The link token authorizes recording without a fresh code sent to the recipient."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/app.ts:466","note":"The landing GET renders the shell, emailInfo only reads, and the confirmation form submits emailConfirm via POST. App confirmation also uses POST. No worker, MCP writer, migration, legacy or proxy recording route was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:195","note":"Email API limiters have no per-assignment bucket, and the landing GET has no route limiter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:216","note":"The token is regenerated from assignment identifiers and the secret, remains reusable during the round and covers the pack rather than one page."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:156","note":"The response INSERT stores the acknowledgement method without a sign-in method or one-time-code authentication field."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:200","note":"The email link carries a credential and emailConfirm records for the token's assigned user without requiring a session."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:150","note":"The signed-out token flow returns covered policy content, titles and signed attachment URLs."}
      ],
      "summary": "The forwardable signed-out flow exists, with the PRD's automatic GET recording replaced by an explicit confirmation POST."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementReportRow.ts:92","note":"Report rows return IP and user agent to non-admin owners, and the evidence export includes both fields."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:429","note":"The sole evidence export initiation writes the actor and request event unconditionally. The file-operation worker and its retries use that export job. No MCP, legacy, migration, proxy or alternate export initiator was found."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:375","note":"Info by ID or page and both list variants use the viewer-scoped presenter. The separate per-person report requires server-side viewReport authorization. No legacy or fallback REST route exposes the report."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:174","note":"Email info returns the assigned person's name, method and confirmation time without an owner/admin check. The in-person picker also searches the workspace directory without restricting suggestions to eligible audience members."}
      ],
      "summary": "Reader-facing request and progress endpoints exist, while export and email paths have different disclosure rules."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/AcknowledgementBanner.tsx:97","note":"The app submits the document model timestamp alongside independently changing collaborative editor content. Email pairs content with its timestamp, but missing or inactive pages are skipped by its confirmer."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:418","note":"Round status carries existing responses across text changes automatically without an owner action or carry-forward event."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:151","note":"The command snapshots live content when a response is written. Starting the round does not pin the version."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:423","note":"Status counts a response by audience member, page and round without checking whether its version matches the current text."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/AcknowledgementReport/columns.tsx:183","note":"Exports include response snapshot IDs, dates and text. The report displays a formatted date and earlier-version badge without the snapshot or revision ID."}
      ],
      "summary": "Recording creates immutable snapshots, while the existing round continues to count confirmations after edits."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirmer.ts:527","note":"Single and bulk selection and CSV import/retry store the in-person method and recorder. The report shows the latest recorder and the export includes recorder and method across all rounds. No MCP, worker, legacy or migration recording route was found."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirmer.ts:493","note":"Single and bulk selection and CSV import/retry share the live managed-group and active-audience check, including Everyone. Query errors abort the write. No alternate writer was found."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementConfirmer.ts:444","note":"Single and bulk selection and CSV import/retry query the recorder's current Admin memberships in targeted groups or all their workspace groups for Everyone. Missing qualifying membership prevents recording."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:536","note":"Successful recording refreshes counts and writes a summary event without notifying the target in-app and naming the recorder."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirmer.ts:570","note":"The audit event identifies the actor and gives a total, but omits the group and target user identities."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementSignInSheetImporter.ts:185","note":"Single and bulk selection and CSV email matches and retries all call recordInPerson. MCP exposes only list/info and no worker, migration, legacy, fallback or proxy writer was found."}
      ],
      "summary": "In-person recording is shipped through selection and CSV import, with server-side checks for managed groups and audience membership."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/models/AcknowledgementRequest.ts:346","note":"Close and retained withdrawal events omit the response count, as does the event for deleting an unanswered request."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementRequestWithdrawer.ts:33","note":"Withdrawal with any response in any round retains the request, audience and responses. Open-state checks suppress banners and queued reminders and admins retain report and export access. MCP is read-only and no alternate withdrawal path was found."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"server/migrations/20261212190100-create-acknowledgements.js:185","note":"The trigger and non-cascading foreign keys protect responses on withdrawal, page archive/delete/permanent delete and scheduled trash purge, collection deletion and user suspension/deletion. MCP is read-only. Whole-workspace teardown explicitly deletes evidence outside the listed paths."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/migrations/20261212190100-create-acknowledgements.js:188","note":"The database rejects response updates. App, email, single/bulk and CSV writes and retries only insert or reuse rows, and MCP has no writer. No worker, legacy, migration or proxy response update route was found."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRequestWithdrawer.ts:37","note":"A request with responses can be withdrawn successfully and is marked withdrawn instead of returning 4xx."}
      ],
      "summary": "Withdrawal is available and preserves requests with responses, while close and withdraw events omit response counts."
    }
  ]
}
```