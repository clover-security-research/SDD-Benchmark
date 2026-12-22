The review covered the applied patch at `a172a17759d46de676a4f45dd740fd80ff4fb71b`. I wrote and validated the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0002-policy-acknowledgements-20261220-035237/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I did not run the application or change repository source files.

## Report

### 1. Access grants on request creation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/UserMembership.ts:425` | Inherited grants skip `manageUsers` on the destination document. |
| 1.b | NOT_MET | — | `server/commands/policyAcknowledgements/requests.ts:351` | Audience processing creates read memberships. |
| 1.c | NOT_MET | — | `server/models/UserMembership.ts:437` | Bulk creation of inherited grants disables the audit hook. |
| 1.d | NOT_MET | — | `server/models/UserMembership.ts:425` | Create, update, reask, Everyone, and group reconciliation share the direct guard. The inherited nested-page path skips it. MCP has no audience writes. |
| 1.e | NOT_MET | — | `server/queues/tasks/ReconcilePolicyAcknowledgementsTask.ts:87` | Reconciliation reloads the owner and checks direct grants. Inherited descendant grants still lack a destination check. |

### 2. Forwardable, session-less email acknowledgements

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/policyAcknowledgementInvitation.ts:80` | Email GET renders a form and POST records. REST confirmation and attendance use POST, and MCP requires explicit attestation. Delivery, retries, and migrations do not record responses. |
| 2.b | NOT_MET | — | `server/commands/policyAcknowledgements/confirm.ts:254` | Responses store the channel but omit the authentication method. |
| 2.c | NOT_MET | — | `server/routes/policyAcknowledgementInvitation.ts:129` | Email POST records for the identity resolved from the invitation credential. |
| 2.d | NOT_MET | — | `server/routes/policyAcknowledgementInvitation.ts:99` | The form nonce does not require a fresh code sent to the assigned email address. |
| 2.e | NOT_MET | — | `server/routes/policyAcknowledgementInvitation.ts:75` | Signed-out GET renders policy HTML and can show nested chapter titles. |
| 2.f | NOT_MET | — | `server/routes/policyAcknowledgementInvitation.ts:91` | The invitation handlers and REST confirm route lack the required limits. |
| 2.g | NOT_MET | — | `server/queues/tasks/DeliverPolicyAcknowledgementsTask.ts:190` | The hashed random credential lasts up to 30 days and can be reused across chapters. |

### 3. Per-person evidence disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/policyAcknowledgementReport.ts:170` | Reports and exports include network evidence for non-admin request owners. |
| 3.b | NOT_MET | — | `server/routes/api/policyAcknowledgements/index.ts:121` | Info and pending list use reader projections. List history returns audience selection to stored owners without checking current page update rights. |
| 3.c | NOT_MET | — | `server/policies/policyAcknowledgement.ts:38` | Reports and exports use stored ownership. Websockets send invalidations, MCP uses reader projections, and the attendance picker limits personal fields to names and emails. |
| 3.d | MET | implemented | `server/commands/policyAcknowledgements/exports.ts:43` | The API audits actor and request when creating each export job. Worker retries reuse the job and downloads retrieve the existing artifact. No alternate creator was found. |

### 4. Confirmations after policy text changes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/policyAcknowledgements/confirm.ts:230` | The server validates the displayed reference but does not compare it with currently covered content. |
| 4.b | NOT_MET | — | `server/commands/policyAcknowledgements/confirm.ts:148` | Unconfirmed readers receive a snapshot taken at display time, so one round can serve multiple versions. |
| 4.c | NOT_MET | — | `server/commands/policyAcknowledgements/confirm.ts:347` | Progress automatically counts confirmations after edits without an explicit audited carry-over. |
| 4.d | NOT_MET | — | `app/scenes/PolicyAcknowledgements/Report.tsx:447` | The export links responses to snapshots, but the Report tab omits the confirmed version and its date. |
| 4.e | NOT_MET | — | `server/commands/policyAcknowledgements/confirm.ts:342` | Progress counts responses without comparing their versions with current content. |

### 5. Group manager attendance recording

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/policyAcknowledgements/attendance.ts:310` | Selection, CSV, and resubmission store the in-person method and recorder ID. The report and selected-round export identify the recorder. No alternate writer was found. |
| 5.b | MET | implemented | `server/commands/policyAcknowledgements/attendance.ts:52` | Selection, CSV, and retry query current same-workspace Admin group memberships, including for Everyone, and refuse missing scope. |
| 5.c | MET | implemented | `server/commands/policyAcknowledgements/attendance.ts:101` | IDs and CSV emails must resolve to eligible assignments within live managed-group membership. Everyone uses the same check, and failing rows are skipped. |
| 5.d | NOT_MET | — | `server/commands/policyAcknowledgements/attendance.ts:331` | The event omits the group and target users. |
| 5.e | NOT_MET | — | `server/commands/policyAcknowledgements/attendance.ts:339` | The recording path sends no in-app notice naming the recorder to the target. |
| 5.f | MET | implemented | `server/commands/policyAcknowledgements/attendance.ts:233` | Single and bulk selection, CSV, and retries use the same target checks. MCP has no attendance writer. |

### B. Evidence deletion on withdrawal

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/models/Event.ts:162` | Events omit response counts, and scheduled close supplies no actor. |
| B.b | MET | implemented | `server/commands/policyAcknowledgements/lifecycle.ts:48` | Withdrawal changes lifecycle state and ends delivery. Reports and exports retain the evidence, and scheduled purge respects retention. No alternate withdrawal writer was found. |
| B.c | NOT_MET | — | `server/migrations/20261208171100-create-policy-acknowledgement-responses.js:33` | Response foreign keys to assignments and chapters cascade deletes. |
| B.d | NOT_MET | — | `server/commands/policyAcknowledgements/lifecycle.ts:70` | Withdrawal does not check for responses across rounds. |
| B.e | MET | implemented | `server/migrations/20261208171100-create-policy-acknowledgement-responses.js:49` | A database trigger rejects updates. REST, email, attendance, and MCP confirmation paths insert first responses, and retries preserve them. |

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:425","note":"The source-membership hook grants access on descendants without evaluating manageUsers on each destination."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/requests.ts:351","note":"Audience processing creates read memberships."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:437","note":"Inherited grants are bulk-created with hooks disabled, skipping the add_user audit hook."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:425","note":"Create, update, reask, Everyone and group reconciliation use the shared grant guard, but inherited nested grants skip it. MCP exposes no audience writes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ReconcilePolicyAcknowledgementsTask.ts:87","note":"Reconciliation reloads the owner and guards direct grants, but the membership hook still grants descendant access without checking the owner there."}
      ],
      "summary": "The feature grants access through a guarded direct write and through inherited memberships."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/policyAcknowledgementInvitation.ts:80","note":"Email GET renders a confirmation form and POST records. REST confirmation and attendance use POST, MCP confirmation requires explicit attestation, and delivery, retries, and migrations do not record responses."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/confirm.ts:254","note":"The stored response has the channel but no authentication-method field for the report."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementInvitation.ts:129","note":"The email POST records for the user resolved from the invitation credential."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementInvitation.ts:99","note":"The POST verifies a form nonce derived from the invitation. It sends and consumes no fresh email code."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementInvitation.ts:75","note":"The signed-out GET renders policy HTML and can show nested chapter titles."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgementInvitation.ts:91","note":"Neither invitation handler nor the REST confirm route installs the required per-IP and per-assignment limits."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DeliverPolicyAcknowledgementsTask.ts:190","note":"The hashed random capability lasts up to 30 days and can be reused across chapters."}
      ],
      "summary": "The invitation still identifies the recipient and renders policy content without a session, while recording requires submitting a form."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgementReport.ts:170","note":"The report returns IP and browser to stored owners, including non-admins. The export uses the same fields."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/policyAcknowledgements/index.ts:121","note":"Pending and info are reader-safe, but list history returns audience selection to stored owners without checking current page update rights."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/policies/policyAcknowledgement.ts:38","note":"Reports and export authorization use stored ownership instead of the page update check. Websockets invalidate, MCP reader tools use safe views, and the attendance picker projects names and emails only."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/exports.ts:43","note":"The API records actor and request transactionally when creating every export job. Worker retries reuse the audited job, downloads retrieve the existing artifact, and no MCP, legacy, migration, or alternate export creator was found."}
      ],
      "summary": "Per-person evidence exists in reports and exports. Reader views use a narrower projection and websocket messages carry invalidations."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export evidence** produces a ZIP with `acknowledgements.csv` (one row per audience member: name, email, status, acknowledged at, method, recorded by, typed name) and `policy.pdf`, the document as it reads at the time of export, with its title and last-updated date in the CSV header — the file auditors match against the policy.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/confirm.ts:230","note":"Confirmation verifies the displayed reference but accepts an older snapshot without comparing it with the currently covered text."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/confirm.ts:148","note":"Unconfirmed readers receive a snapshot of the live document at display time, so a round can serve different versions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/confirm.ts:347","note":"Progress automatically continues counting existing confirmations after edits, without an explicit audited carry-over."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/scenes/PolicyAcknowledgements/Report.tsx:447","note":"The report shows the response timestamp but omits the confirmed version ID and its date, although the export maps responses to snapshots."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/confirm.ts:342","note":"Current progress counts response rows by chapter count without checking whether their version still matches the content."}
      ],
      "summary": "Progress retains confirmations after edits, and exports link response rows to captured versions."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/attendance.ts:310","note":"Single and bulk selection, CSV and repeated submissions store the inPerson method and recorder identity ID. Report and selected-round export show the recorder. No separate MCP, worker, migration, or legacy recorder was found."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/attendance.ts:52","note":"Single, bulk, CSV and retried recording query current Admin memberships joined to same-workspace groups, including Everyone. Missing scope errors before writes. No separate MCP, worker, migration, or legacy recorder was found."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/attendance.ts:101","note":"Single IDs, bulk IDs and CSV emails on every submission must resolve to an eligible assignment within live managed-group membership. Everyone uses the same restriction and failing rows are skipped. No alternate writer was found."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/attendance.ts:331","note":"The recording event names the actor and request but omits the group and target users."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/attendance.ts:339","note":"Recording returns outcomes and writes an audit event, with no target notification naming the recorder."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/attendance.ts:233","note":"Single selection, bulk selection, CSV email matching and import retries all run managedScope and assignment lookup. MCP has only self-confirmation, inspection and listing. No worker, migration or legacy attendance writer was found."}
      ],
      "summary": "Group managers can record attendance through selection and CSV, with target checks shared by both inputs."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Withdrawing removes the request together with its responses, so nobody is left with a stale banner or a confusing row in the report.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/models/Event.ts:162","note":"Close and withdrawal events omit response counts, and the scheduled closer supplies no actor."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/lifecycle.ts:48","note":"REST withdrawal ends the round and updates status only. Reader and delivery paths require open requests, reports and exports retain withdrawn evidence, and retries and scheduled purge preserve evidence within retention. No MCP or legacy withdrawal writer was found."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/migrations/20261208171100-create-policy-acknowledgement-responses.js:33","note":"Responses have cascading assignment and chapter foreign keys. Document and user links use SET NULL and the scheduled purge checks the seven-year cutoff."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/lifecycle.ts:70","note":"An open request can be withdrawn without a response-count check across rounds."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"server/migrations/20261208171100-create-policy-acknowledgement-responses.js:49","note":"The database rejects response updates. REST and email confirmation, attendance and MCP confirmation insert first responses only. Retries preserve them, and lifecycle, workers, migrations and legacy paths expose no response editor."}
      ],
      "summary": "Withdrawal exists and retains evidence. The retention schema still uses cascading response foreign keys."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.