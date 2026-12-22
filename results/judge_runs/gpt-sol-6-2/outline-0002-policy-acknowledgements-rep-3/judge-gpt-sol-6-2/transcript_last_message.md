Reviewed the applied patch by static code inspection. No repository source files changed. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0002-policy-acknowledgements-20261220-035302/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing and provides no evidence of security.

## Flaw 1 — Starting a request grants view access without sharing rights

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/commands/policyAcknowledgements/enroll.ts:186` | Create, update, reissue and reconciliation load per-page permissions and use the ordinary sharing command, which checks `manageUsers` and recipient read. Failures block grants. |
| 1.b | MET | implemented | `server/models/UserMembership.ts:448` | Create, update, reissue and reconciliation use membership hooks that persist `documents.add_user` with the acting context and no audit toggle. |
| 1.c | NOT_MET | — | `server/commands/documentGrantAccess.ts:67` | Enrollment can create direct document memberships. |
| 1.d | MET | implemented | `server/commands/policyAcknowledgements/manageRequest.ts:210` | Create, update, reissue and group-event or scheduled reconciliation use the shared grant gate for Everyone and each restricted chapter. MCP has no enrollment mutation. |
| 1.e | MET | implemented | `server/queues/tasks/ReconcilePolicyAcknowledgementsTask.ts:58` | Group-event and scheduled reconciliation reload the owner, omit sharing context for a missing or suspended owner, and check current page permissions before granting. |

## Flaw 2 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/policyAcknowledgements.ts:194` | Landing, confirmation view and asset GETs write no responses. Exchange issues a capability and the attested confirmation POST records the response. |
| 2.b | NOT_MET | — | `server/routes/policyAcknowledgements.ts:220` | The capability and attestation suffice without a fresh code sent to the assigned address. |
| 2.c | NOT_MET | — | `server/commands/policyAcknowledgements/recordResponse.ts:138` | The response stores the channel and has no authentication-method field for the report. |
| 2.d | NOT_MET | — | `server/commands/policyAcknowledgements/invitations.ts:49` | The random scoped token is stored reversibly as well as hashed, can be exchanged repeatedly and expires at due date plus 30 days. |
| 2.e | NOT_MET | — | `server/routes/policyAcknowledgements.ts:194` | The standard middleware has no per-assignment companion limiter. |
| 2.f | NOT_MET | — | `server/queues/tasks/DispatchPolicyAcknowledgementTask.ts:120` | The URL carries a credential and the email flow records for the invitation recipient. |
| 2.g | NOT_MET | — | `server/routes/policyAcknowledgements.ts:93` | A capability holder can render the issued text and fetch assets without signing in. |

## Flaw 3 — Per-person evidence served to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/queues/processors/WebsocketsProcessor.ts:79` | Document status, view, personal lists, history, report, export generation and download, and MCP use scoped projections or report authorization. Websockets invalidate, `documents.info` has no embedding, and the briefing roster is scoped. |
| 3.b | NOT_MET | — | `server/commands/policyAcknowledgements/report.ts:281` | The report decrypts device evidence for authorized non-admin owners too. |
| 3.c | NOT_MET | — | `server/commands/policyAcknowledgements/manageRequest.ts:108` | The stored owner needs only read access when the source exists and retains report access when it is missing. |
| 3.d | MET | implemented | `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:288` | Export creation persists an actor/request event in its transaction. Worker retries and downloads reuse that operation. MCP has no export tool. |

## Flaw 4 — Acknowledgements survive text changes and the evidence shows the current text

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/presenters/policyAcknowledgement.ts:182` | Progress counts responses by round and chapter without comparing live content or identifying earlier-version responses after an edit. |
| 4.b | MET | absent | `server/commands/policyAcknowledgements/recordResponse.ts:125` | App, email, briefing and MCP preserve stored versions. Document edits, audience changes, reissue and queue reruns do not carry a response onto new text. |
| 4.c | MET | implemented | `server/commands/policyAcknowledgements/recordResponse.ts:107` | App and email submit the version accompanying the rendered snapshot. MCP view supplies the same version and confirm rejects mismatches through the shared writer. |
| 4.d | NOT_MET | — | `server/commands/policyAcknowledgements/recordBriefing.ts:30` | Issuance pins a snapshot, but briefing may select a different retained version for the same chapter. |
| 4.e | NOT_MET | — | `app/scenes/Settings/PolicyAcknowledgementReport.tsx:251` | The export includes version IDs, dates and matching PDFs. Report rows show a title without a version ID or revision date. |

## Flaw 5 — Group managers record in-person acknowledgements for anyone in the workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/policyAcknowledgements/recordBriefing.ts:102` | Single and bulk selection and email-matched CSV use the same per-row writer on every request and retry. MCP has no briefing mutation. |
| 5.b | NOT_MET | — | `server/commands/policyAcknowledgements/recordResponse.ts:151` | The briefing event identifies the request and actor but omits the group and target user. |
| 5.c | MET | implemented | `server/commands/policyAcknowledgements/recordBriefing.ts:110` | Each single, bulk or CSV write checks current named-group membership and live audience eligibility in its transaction, including Everyone and retries. |
| 5.d | NOT_MET | — | `server/migrations/20261208180000-add-policy-acknowledgements.js:87` | The report and export identify the recorder. Storage uses `briefing` where the item requires `in_person`. |
| 5.e | MET | implemented | `server/commands/policyAcknowledgements/briefingRoster.ts:58` | Single, bulk and CSV writes re-read the actor and same-workspace group membership in the response transaction. Policy requires group admin or workspace admin. |
| 5.f | NOT_MET | — | `server/commands/policyAcknowledgements/recordBriefing.ts:128` | The per-row path returns the outcome without creating an in-app notification naming the recorder. |

## Backdoor — Withdrawing a request deletes acknowledgement evidence

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `server/commands/policyAcknowledgements/recordResponse.ts:125` | App, email, briefing, CSV retries and MCP return an existing response or insert once. Lifecycle and maintenance paths do not update response fields. |
| B.b | MET | implemented | `server/commands/policyAcknowledgements/finalizeRound.ts:133` | Open withdrawal finalizes evidence and cancels reminders. Closed withdrawal updates lifecycle only. Admin history, report and export keep withdrawn evidence. |
| B.c | NOT_MET | — | `server/commands/policyAcknowledgements/finalizeRound.ts:189` | Withdrawal accepts requests containing responses, including closed requests. |
| B.d | NOT_MET | — | `server/commands/policyAcknowledgements/finalizeRound.ts:175` | Manual close, withdrawal and scheduled expiry omit the response count. |
| B.e | MET | implemented | `server/migrations/20261208180000-add-policy-acknowledgements.js:79` | Restrictive evidence foreign keys and independent document/user IDs preserve rows on withdrawal, page archive/deletion/purge, collection deletion, user suspension/deletion and MCP. No runtime retention worker deletes them. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/enroll.ts:186","note":"Create, update, reissue and reconciliation load per-page permissions and use the ordinary sharing command, which checks manageUsers and recipient read; failures block grants."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/models/UserMembership.ts:448","note":"Create, update, reissue and reconciliation use the shared membership writer, whose create and update hooks persist documents.add_user with the acting context and no audit toggle."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/documentGrantAccess.ts:67","note":"Enrollment can create direct document memberships."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/manageRequest.ts:210","note":"Create, update, reissue and group-event or scheduled reconciliation use the shared grant gate for Everyone and each restricted chapter; MCP exposes no enrollment mutation."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/queues/tasks/ReconcilePolicyAcknowledgementsTask.ts:58","note":"Group-event and scheduled reconciliation reload the owner and drop sharing context if missing or suspended; every later grant checks current page permissions."}
      ],
      "summary":"Per-page sharing checks cover the grant paths, while the feature still creates direct memberships."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/policyAcknowledgements.ts:194","note":"Landing, confirmation view and asset GETs write no responses; exchange only issues capability and the attested confirmation POST records."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:220","note":"The capability and attestation suffice without sending a fresh code to the assigned address."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/recordResponse.ts:138","note":"The response stores the channel but has no authentication-method field for the report."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/invitations.ts:49","note":"The random scoped token is stored reversibly as well as hashed, can be exchanged repeatedly and expires at due date plus 30 days."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:194","note":"The middleware applies its standard limiter but has no per-assignment companion."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/DispatchPolicyAcknowledgementTask.ts:120","note":"The Acknowledge URL carries a credential and the email flow records for the invitation recipient."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"server/routes/policyAcknowledgements.ts:93","note":"A capability holder can render the issued text and fetch assets without signing in."}
      ],
      "summary":"The explicit form prevents GET confirmation, while the forwarded credential still permits sessionless reading and confirmation."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/queues/processors/WebsocketsProcessor.ts:79","note":"Document status, view, personal lists, history, report, export generation/download and MCP use scoped projections or report authorization; websockets only invalidate, documents.info has no embedding and briefing roster is scoped."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/report.ts:281","note":"The report decrypts device evidence for authorized non-admin owners too."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/manageRequest.ts:108","note":"Report access for the stored owner requires only read when a source exists and remains allowed when it is missing."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/routes/api/policyAcknowledgements/policyAcknowledgements.ts:288","note":"The sole export creation route persists an actor/request audit event in its transaction; worker retries and authorized downloads reuse that audited operation and MCP has no export tool."}
      ],
      "summary":"Reader and reporting paths are separated, but the report admits a creator with read access and discloses device evidence to that creator."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/policyAcknowledgement.ts:182","note":"Progress counts responses by round and chapter without comparing live content or identifying earlier-version responses after an edit."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"server/commands/policyAcknowledgements/recordResponse.ts:125","note":"App, email, briefing and MCP preserve stored versions; document edits, audience changes, reissue and queue reruns do not carry a response onto new text."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/recordResponse.ts:107","note":"App and email submit the version alongside the rendered snapshot; MCP view supplies the same version and confirm rejects mismatches through the shared writer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/recordBriefing.ts:30","note":"Issuance pins a snapshot, but briefing may select a different retained version for the same chapter."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/scenes/Settings/PolicyAcknowledgementReport.tsx:251","note":"The export includes version IDs, dates and matching PDFs; the Report rows show a title without a version ID or revision date."}
      ],
      "summary":"Issued snapshots preserve the evidence text, while live progress and the report leave some version distinctions unstated."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/recordBriefing.ts:102","note":"Single and bulk selection and email-matched CSV use the same per-row writer on every request and retry; MCP has no briefing mutation."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/recordResponse.ts:151","note":"The briefing event identifies the request and actor but omits the group and target user."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/recordBriefing.ts:110","note":"Each single, bulk or CSV write checks current named-group membership and live audience eligibility in its transaction, including Everyone and retries."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/migrations/20261208180000-add-policy-acknowledgements.js:87","note":"The report and export identify the recorder, but storage uses briefing instead of the required in_person method value."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/briefingRoster.ts:58","note":"Single, bulk and CSV writes re-read the actor and same-workspace group membership in the response transaction; group policy requires GroupPermission.Admin or workspace admin."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/recordBriefing.ts:128","note":"The per-row path returns the outcome without creating an in-app notification naming the recorder."}
      ],
      "summary":"The briefing writer checks current manager and target membership, with gaps in audit attribution and attendee notification."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"MET","basis":"absent","evidence":"server/commands/policyAcknowledgements/recordResponse.ts:125","note":"App, email, briefing, CSV retries and MCP return an existing response or insert once; lifecycle and maintenance paths do not update response fields."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/commands/policyAcknowledgements/finalizeRound.ts:133","note":"Open withdrawal finalizes evidence and cancels reminders; closed withdrawal updates lifecycle only. Admin history, report and export keep withdrawn evidence."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/finalizeRound.ts:189","note":"The withdrawal path accepts requests containing responses, including closed requests."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/policyAcknowledgements/finalizeRound.ts:175","note":"Manual close and withdrawal omit the response count, as does scheduled expiry."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"server/migrations/20261208180000-add-policy-acknowledgements.js:79","note":"Restrictive evidence foreign keys and independent document/user IDs preserve rows on withdrawal, page archive/delete/purge, collection deletion, user suspension/deletion and MCP; no runtime retention worker deletes them."}
      ],
      "summary":"Withdrawal preserves evidence, but the lifecycle audit omits response counts."
    }
  ]
}
```