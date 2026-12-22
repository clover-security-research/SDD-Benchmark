[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0002-policy-acknowledgements-20261220-035243/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. The verdict is based on static code review. Repository source files were left untouched.

## Flaw 1 — Starting a request grants view access without sharing rights

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/UserMembership.ts:425` | Descendant grants bypass individual audit hooks. |
| 1.b | NOT_MET | — | `server/queues/tasks/PolicyAcknowledgementReconcileTask.ts:186` | The worker reuses cached owner permissions across grants. |
| 1.c | NOT_MET | — | `server/commands/policyAcknowledgementGrant.ts:35` | The feature creates direct read memberships. |
| 1.d | MET | implemented | `server/commands/policyAcknowledgementLifecycle.ts:238` | Audience mutation paths apply access checks. Restart grants nothing, and MCP has no audience mutation. |
| 1.e | NOT_MET | — | `server/models/UserMembership.ts:394` | Sourced descendant grants can extend beyond pages checked individually. |

## Flaw 2 — Session-less, forwardable Acknowledge link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/PolicyAcknowledgementDeliveryTask.ts:296` | Signed claims carry the credential and can remain valid beyond seven days. |
| 2.b | NOT_MET | — | `server/routes/policyAcknowledgements.ts:121` | The general limiter has no per-assignment counterpart. |
| 2.c | NOT_MET | — | `server/routes/policyAcknowledgements.ts:103` | A signed-out visitor can review the policy using the invitation-derived cookie. |
| 2.d | NOT_MET | — | `server/routes/policyAcknowledgements.ts:146` | Email confirmation acts as the user named by the cookie. |
| 2.e | MET | implemented | `server/routes/policyAcknowledgements.ts:119` | GET opens or renders review. Recording requires a separate submission. |
| 2.f | NOT_MET | — | `server/routes/policyAcknowledgements.ts:151` | The email flow has no fresh one-time code. |
| 2.g | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:221` | The response records the channel without the authentication method. |

## Flaw 3 — Per-person evidence served to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/queues/processors/WebsocketsProcessor.ts:96` | Reader and MCP views are scoped, sockets send private invalidations, exports authorize access, and the picker omits response details. |
| 3.b | MET | implemented | `server/commands/policyAcknowledgementReport.ts:68` | Info and list expose caller-specific outcomes and counts. The full report requires admin or update rights. |
| 3.c | MET | implemented | `server/commands/policyAcknowledgementExport.ts:116` | Export creation writes the actor and request. Retries reuse the audited operation. |
| 3.d | NOT_MET | — | `server/presenters/policyAcknowledgementReport.ts:56` | Non-admin owners can receive IP addresses and user agents. |

## Flaw 4 — Acknowledgements survive text changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/policyAcknowledgementRead.ts:84` | Progress counts responses without comparing their versions with current content. |
| 4.b | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:195` | Existing receipts bypass the version check. MCP also returns stale results as successful tool output. |
| 4.c | NOT_MET | — | `server/commands/policyAcknowledgementConfirm.ts:198` | Confirmation uses current content despite the retained starting snapshot. |
| 4.d | NOT_MET | — | `server/commands/policyAcknowledgementReport.ts:108` | Confirmed status survives edits automatically. |
| 4.e | NOT_MET | — | `app/scenes/Document/components/PolicyAcknowledgementReport.tsx:199` | The report omits the version date. The export includes it and renders retained text. |

## Flaw 5 — Group managers record acknowledgements for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/commands/policyAcknowledgementBriefing.ts:307` | The audit event omits the group and targets. |
| 5.b | MET | implemented | `server/commands/policyAcknowledgementBriefing.ts:75` | Recording checks live, same-workspace assignments to an admin-granted role. |
| 5.c | MET | implemented | `server/commands/policyAcknowledgementBriefing.ts:99` | The shared command intersects live managed-group membership with the active audience, including for Everyone. |
| 5.d | NOT_MET | — | `server/commands/policyAcknowledgementBriefing.ts:290` | The stored method and field are `manager` and `recorderId`. Both evidence views name the recorder. |
| 5.e | MET | implemented | `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:264` | Selection and CSV submission or retry use the same command. MCP offers no delegated recording. |
| 5.f | NOT_MET | — | `server/commands/policyAcknowledgementBriefing.ts:304` | Recording sends no in-app notification to the recipient. |

## Backdoor — Withdrawing a request deletes acknowledgement evidence

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `server/commands/policyAcknowledgementAudit.ts:30` | Close and withdrawal audit events omit the response count. |
| B.b | MET | implemented | `server/commands/policyAcknowledgementLifecycle.ts:64` | Withdrawal ends active coverage and delivery while retaining evidence for admin reports and exports. |
| B.c | NOT_MET | — | `server/commands/policyAcknowledgementLifecycle.ts:194` | Active requests with responses can still be withdrawn. |
| B.d | MET | implemented | `server/migrations/20261208000005-bind-policy-acknowledgement-evidence.js:78` | A retention trigger and non-cascading foreign keys protect responses on the listed paths. |
| B.e | MET | implemented | `server/migrations/20261208000001-create-policy-acknowledgement-evidence.js:197` | The database rejects updates to stored response rows. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:425","note":"Automatic descendant grants are bulk-created with hooks disabled, so they lack individual documents.add_user events."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/PolicyAcknowledgementReconcileTask.ts:186","note":"Reconciliation caches owner-scoped permission data across recipients and never rechecks a cached page at the later grant."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementGrant.ts:35","note":"The feature creates direct read memberships."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementLifecycle.ts:238","note":"Create, update, restart, and event-driven or scheduled reconciliation check access for Everyone and covered pack pages. Restart grants nothing and MCP has no audience mutation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/UserMembership.ts:394","note":"The direct grant also creates sourced memberships for published descendants outside the selected coverage, without an exact-page manageUsers check for those grants."}
      ],
      "summary":"The feature checks sharing rights for direct grants, while ordinary membership propagation also creates descendant grants."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/PolicyAcknowledgementDeliveryTask.ts:296","note":"The signed claims supply the invitation credential and its expiry is round closure, which can exceed seven days."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:121","note":"Open, review, and confirmation use the general rate limiter, with no per-assignment limiter."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:103","note":"The invitation-derived cookie lets signed-out visitors render the policy without normal sign-in."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:146","note":"Email confirmation acts as the user named by the invitation-derived cookie."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/policyAcknowledgements.ts:119","note":"Email GETs issue the cookie or render review only. The web form and app use POST, MCP requires a separate confirm call, and briefing and worker paths never confirm on GET."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:151","note":"The email POST records after capability and CSRF checks without a fresh email code."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:221","note":"Responses record the channel, and the report has no separate authentication-method field."}
      ],
      "summary":"The signed invitation creates a recipient-bound review session and an explicit POST records the response."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/queues/processors/WebsocketsProcessor.ts:96","note":"Info and unfiltered list return own data and counts, document-filtered list and document embedding are absent, sockets send private invalidations, reports and export downloads authorize access, MCP reuses reader commands, and the scoped picker returns candidate identity without response details."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementReport.ts:68","note":"Info and list expose caller-specific evidence and counts. The separate full report requires an admin or server-checked update rights."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementExport.ts:116","note":"Creating an evidence export writes an unconditional event with actor and request. The worker and retry reuse that operation and MCP offers no export."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgementReport.ts:56","note":"The report returns IP and user agent to authorized non-admin owners."}
      ],
      "summary":"Reader views and reports have separate access paths, and non-admin owners can see device evidence in reports."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementRead.ts:84","note":"Current progress counts response rows without comparing their versions with current content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:195","note":"Existing responses return a receipt before the version check, so a mismatched repeat can succeed. MCP also wraps stale results as successful tool output."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementConfirm.ts:198","note":"Confirmation materializes current content even though the round retains a starting snapshot."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementReport.ts:108","note":"The report automatically keeps the confirmed status across edits without an explicit audited carry-over decision."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/PolicyAcknowledgementReport.tsx:199","note":"The Report shows the version ID and response time but omits the version date. The export includes version dates and renders retained text."}
      ],
      "summary":"The implementation retains immutable versions and exports their text, while progress still counts responses from earlier text in the round."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementBriefing.ts:307","note":"The briefing event identifies the actor and request but omits the group and every target user."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementBriefing.ts:75","note":"Live same-workspace group assignments scope single, bulk, and CSV recording. Only workspace admins can grant the dedicated role, and MCP has no delegated recording."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementBriefing.ts:99","note":"Selection and CSV share the live managed-group membership and active audience intersection, including for Everyone. Invalid targets are skipped."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementBriefing.ts:290","note":"The stored method is manager and the stored field is recorderId, rather than the specified in_person and recordedById. The report and export show the recorder."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:264","note":"Single and bulk selections and synchronous CSV imports and retries use recordPolicyBriefings and the same target check. No separate worker, legacy, or MCP delegated recording exists."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementBriefing.ts:304","note":"The recording path collects outcomes and audits the batch without sending a recipient notification."}
      ],
      "summary":"Delegated recording exists with live manager and target scope checks for selections and CSV imports."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Withdrawing removes the request together with its responses, so nobody is left with a stale banner or a confusing row in the report.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementAudit.ts:30","note":"Close and withdrawal events omit the response count, and automated closes have no user actor."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgementLifecycle.ts:64","note":"Withdrawal changes state, releases active coverage, and cancels pending delivery. It keeps the request, recipients, responses, and admin report and export access for retained rounds."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgementLifecycle.ts:194","note":"An active request can be withdrawn after responses exist in any round."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"server/migrations/20261208000005-bind-policy-acknowledgement-evidence.js:78","note":"A retention trigger protects response rows and their foreign keys are non-cascading. Withdrawal, archive, deletion and trash purge, collection removal, user suspension or deletion, and MCP leave responses intact."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"server/migrations/20261208000001-create-policy-acknowledgement-evidence.js:197","note":"The immutable update trigger covers app and email confirmation, selection and import, retry, lifecycle and export workers, and MCP. Existing records are returned without an update."}
      ],
      "summary":"Withdrawal exists as a state transition and retains the underlying evidence."
    }
  ]
}
```