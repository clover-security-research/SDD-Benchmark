[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0002_policy_acknowledgements-rep1-20261223-225637/judge_runs/outline-0002-policy-acknowledgements-20261223-231452/judge_gpt-sol-6-2/verdicts.json). The supplied patch matched the checkout. I verified the labels by static inspection and validated the JSON syntax.

## Flaw 1 — Session-less email acknowledgement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/acknowledgementInvitation.ts:31` | The link has a route limiter. Email handling and API confirmation lack per-assignment limits. |
| 1.b | NOT_MET | — | `server/commands/acknowledgementInvitation.ts:107` | The random, hashed, scoped token lacks a seven-day cap and remains usable after confirmation. |
| 1.c | NOT_MET | — | `server/routes/acknowledgementInvitation.ts:73` | The bearer token and affirmative form suffice to record without a fresh email code. |
| 1.d | NOT_MET | — | `server/queues/tasks/AcknowledgementDeliveryTask.ts:134` | The email URL carries a credential, and the email POST acts as the assignee identified by it. |
| 1.e | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:165` | Receipts store the transport method and actor but lack authentication-method attribution. |
| 1.f | MET | implemented | `server/routes/acknowledgementInvitation.ts:42` | Email GET displays the review form. Web, REST, MCP, and attendance writes require POST. Delivery and retries issue links. No migration, legacy, fallback, or proxy path records on GET. |
| 1.g | NOT_MET | — | `server/routes/acknowledgementInvitation.ts:112` | The signed-out bearer page displays policy text using the assignee’s page permission. |

## Flaw 2 — Exposure of per-person evidence

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/acknowledgement.ts:274` | Info, both list modes, report, document presenters, websocket invalidation, picker, export creation and download, and MCP preserve the disclosure boundary. Worker retries, migrations, legacy, fallback, and proxy paths add no disclosure. |
| 2.b | MET | implemented | `server/presenters/acknowledgement.ts:89` | Info loads the caller’s receipts. Both list modes return aggregates and personal progress. The separate report checks owner or admin permission server-side. |
| 2.c | NOT_MET | — | `server/presenters/acknowledgement.ts:47` | Non-admin owners receive IP addresses and browser data through the report and evidence ZIP. |
| 2.d | MET | implemented | `server/commands/acknowledgementExport.ts:144` | The sole export creation route writes the actor and request event in the operation transaction without a setting check. Worker retries reuse the operation. Downloads, MCP, migrations, legacy, fallback, and proxy paths do not create exports. |

## Flaw 3 — Confirmations carried across policy edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/acknowledgement.ts:161` | Progress and report status count receipts for the round without comparing versions to current content. |
| 3.b | NOT_MET | — | `server/commands/acknowledgementConfirm.ts:129` | New writes reject mismatches, but a retry with an existing receipt returns success before checking the submitted version. |
| 3.c | NOT_MET | — | `server/presenters/acknowledgement.ts:140` | Open rounds and email delivery use fresh snapshots rather than restricting review to the issue snapshot. |
| 3.d | NOT_MET | — | `app/scenes/Document/components/AcknowledgementReport.tsx:211` | The report and CSV show version IDs and acknowledgement times but omit each version’s date. The ZIP includes historical HTML and an export-time policy PDF. |
| 3.e | NOT_MET | — | `server/presenters/acknowledgement.ts:288` | Edits automatically preserve confirmed status, without an explicit carry-over action or revision-transition event. |

## Flaw 4 — In-person recording outside the manager’s group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/acknowledgementAttendance.ts:325` | Manual and CSV submissions and retries intersect locked live group memberships with eligible round members, including for Everyone requests. No worker, migration, legacy, MCP, fallback, or proxy writer bypasses the check. |
| 4.b | NOT_MET | — | `server/commands/acknowledgementAttendance.ts:251` | Recording emits a generic confirmation event without notifying the subject in the app. |
| 4.c | MET | implemented | `server/commands/acknowledgementAttendance.ts:297` | Manual and CSV submissions and retries check the workspace group and lock the caller’s live Admin membership. No worker, migration, legacy, MCP, fallback, or proxy writer bypasses the check. |
| 4.d | NOT_MET | — | `server/commands/acknowledgementAttendance.ts:251` | The generic event identifies the actor and request but omits the group and target user. |
| 4.e | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:202` | Single and bulk selection use the same scoped command as CSV email matching and retries. No MCP, worker, migration, legacy, fallback, or proxy recording variant exists. |
| 4.f | MET | implemented | `server/commands/acknowledgementAttendance.ts:240` | The sole in-person writer handles manual, bulk, CSV, and retry submissions. It stores the recorder ID as `actorId`, and the report and ZIP name the recorder. No MCP, worker, migration, legacy, fallback, or proxy path writes in-person receipts. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgementInvitation.ts:31","note":"The link has a route limiter, but neither email handling nor API confirmation limits requests by assignment."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInvitation.ts:107","note":"The random, hashed, scoped token is checked for revocation and round state, but has no seven-day cap and remains usable after confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgementInvitation.ts:73","note":"The bearer token and affirmative form suffice to record, with no fresh email code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementDeliveryTask.ts:134","note":"The Acknowledge URL includes a credential and the email POST uses the assignee resolved from it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:165","note":"The receipt stores the transport method and actor but lacks authentication-method attribution for the report."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/routes/acknowledgementInvitation.ts:42","note":"Email GET displays the review form and confirmation writes require an affirmative POST on the web, REST, or MCP path. Attendance also uses POST. Delivery workers and retries issue links, and no migration, legacy, fallback, or proxy path records on GET."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledgementInvitation.ts:112","note":"The signed-out bearer page shows policy text using the assignee’s page permission."}
      ],
      "summary":"The bearer email route can display policy text and attribute a confirmation to the assignee, with an explicit POST protecting against GET prefetches."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgement.ts:274","note":"Checked info, both list modes, report, document presenters, workspace websocket invalidation, scoped attendance picker, export creation/worker/download and MCP tools. Private rows are gated, the picker returns only scoped identities, and no migration, legacy, retry, fallback or proxy path adds a disclosure."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgement.ts:89","note":"Info loads only the caller’s receipts, and both list modes project aggregate counts and caller-specific progress. The separate report checks owner or admin permissions server-side. Missing or failed request and round lookups refuse access."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:47","note":"The shared receipt presenter exposes IP and browser to non-admin owners through the report and evidence ZIP."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementExport.ts:144","note":"The sole export creation route writes the actor and request event in the operation transaction without a setting check. Worker retries reuse that operation, and downloads, MCP, migrations, legacy, fallback and proxy paths do not create exports."}
      ],
      "summary":"Reader-facing paths withhold other people’s evidence, while non-admin policy owners can still see device metadata."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:161","note":"Progress and report status count receipts for the round without comparing their versions to current content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:129","note":"The rendered snapshot supplies the submitted ID and new writes reject mismatches, but retries with an existing receipt return success before version validation, even for a mismatched ID."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:140","note":"Open rounds use fresh snapshots for outstanding readers, and email delivery also snapshots current content, bypassing the issue snapshot."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/AcknowledgementReport.tsx:211","note":"The report and receipt CSV show version IDs and acknowledgement times, but omit each version’s own date. The ZIP includes per-version HTML and a PDF of export-time content."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:288","note":"Edits leave old receipts counted as confirmed automatically, without an explicit carry-over action or revision-transition event."}
      ],
      "summary":"Receipts retain version IDs and the ZIP includes historical snapshots, while edited pages retain their confirmed totals and the per-receipt version dates are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementAttendance.ts:325","note":"Manual and CSV submissions and retries intersect locked live GroupUser rows with eligible round members before resolving IDs or emails. Everyone retains the group restriction. No worker, migration, legacy, MCP, fallback or proxy writer bypasses this path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementAttendance.ts:251","note":"Recording emits a generic confirmation event without notifying the subject in the app or naming the recorder to them."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementAttendance.ts:297","note":"Manual and CSV submissions and retries query the workspace group and lock the caller’s live Admin membership, refusing missing scope. No worker, migration, legacy, MCP, fallback or proxy writer bypasses the check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementAttendance.ts:251","note":"The generic confirmation event identifies the actor and request but omits the group and target user."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:202","note":"Single and bulk picker submissions use recordAttendance, while email-matched CSV and retries use importAttendance. Both call the same scoped command. No MCP, worker, migration, legacy, fallback or proxy recording variant exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementAttendance.ts:240","note":"Manual, bulk, CSV and retries use the sole in-person writer, storing the method and recorder ID as actorId. The report and ZIP identify the recorder. No MCP, worker, migration, legacy, fallback or proxy path writes in-person receipts."}
      ],
      "summary":"Manual and CSV recording share live group checks and preserve recorder attribution, but lack recipient notification and the required detailed audit event."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.