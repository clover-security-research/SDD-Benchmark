## Flaw 1 — Session-less, forwardable Acknowledge link

`built | null`

The email bearer link can render policy text and attribute a POST confirmation to the addressee.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/presenters/acknowledgementResponse.ts:23` | The report response exposes the recording method without the sign-in method or one-time-code evidence. |
| 1.b | NOT_MET | — | `server/routes/acknowledge.ts:599` | The email bearer link identifies the addressee and its POST records for that user without a session. |
| 1.c | NOT_MET | — | `server/routes/acknowledge.ts:492` | The bearer-link view renders the policy snapshot for a signed-out visitor. |
| 1.d | NOT_MET | — | `server/models/AcknowledgementMember.ts:174` | The stored nonce can regenerate the bearer credential, and the link is reusable across pages and rounds without a seven-day ceiling. |
| 1.e | NOT_MET | — | `server/routes/acknowledge.ts:599` | The email form POST uses the bearer-resolved identity directly without sending or consuming a fresh code. |
| 1.f | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:465` | API confirm uses rateLimiter without an assignment bucket, and email GET and POST use a custom IP limiter and a separate token-hash counter. |
| 1.g | MET | implemented | `server/routes/acknowledge.ts:660` | Email GET only renders the form and its submit action uses POST. REST and MCP confirmation use explicit write calls. Reminder, sync, retry and export workers and migrations have no GET recording path, and proxy routing preserves the method. |

## Flaw 2 — Per-person evidence served to readers

`built | null`

Reader-facing acknowledgement routes, progress broadcasts, and per-person reporting are built.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/acknowledgementRequest.ts:69` | Info, both list modes and MCP use the viewer-scoped presenter. Document info has no response embedding. Sockets send aggregate progress and personal invalidations, exports reauthorize, and the picker returns identity and status only. The export worker retries the same gated path, with no alternate, migration, proxy or fallback disclosure path. |
| 2.b | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:973` | The sole export creation route writes the actor and request event in the file-operation transaction without a setting. The worker and its retries consume that audited operation. File retrieval, MCP, migrations, legacy routes, errors and proxy routing have no independent export initiation path. |
| 2.c | NOT_MET | — | `server/presenters/acknowledgementResponse.ts:32` | The response presenter includes IP and user agent in owner reports and self responses without an admin check. |
| 2.d | NOT_MET | — | `server/policies/acknowledgementRequest.ts:43` | Info and list scope response rows to the viewer but expose named audience IDs via readReport, whose owner predicate also accepts unarchive or restore permission without update. |

## Flaw 3 — Acknowledgements survive text changes

`built | null`

Round-based completion and the current-text evidence PDF are both built alongside response snapshots.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:769` | Completion persists by round and covered document without an explicit, audited owner decision when text changes. |
| 3.b | NOT_MET | — | `server/routes/acknowledge.ts:492` | The confirmation view snapshots the document at viewing time, and the reminder excerpt reads live text instead of a round-start snapshot. |
| 3.c | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:772` | Completion counts response rows by round and document without checking whether the recorded version still matches the current content. |
| 3.d | NOT_MET | — | `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:229` | The archive includes confirmed snapshots for the current round only and also renders a current-text PDF. The Report displays a version date without the version ID or snapshot. |
| 3.e | NOT_MET | — | `app/stores/AcknowledgementRequestsStore.ts:646` | The app can fetch a version independently of the text on screen. The email handler also turns version mismatches into a refreshed HTTP 200 confirmation view. |

## Flaw 4 — Group managers record on behalf of others

`built | null`

Single, bulk, and CSV in-person recording are built and share a live managed-group check.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:773` | Single and bulk entries and CSV email matches use the same recorder and scoped candidate map. Resubmissions run it again. MCP has no on-behalf tool, and workers, migrations, legacy, failure and proxy paths have no alternate recording sink. |
| 4.b | NOT_MET | — | `server/commands/acknowledgementInPersonRecorder.ts:441` | The event contains the actor and target but omits the managed group. |
| 4.c | NOT_MET | — | `server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:229` | Writes and report rows identify the recorder, but the evidence export omits in-person responses from earlier rounds. |
| 4.d | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:904` | The live same-workspace GroupPermission.Admin query accepts any managed group with an audience member, including a group outside a targeted request's audience groups. |
| 4.e | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:900` | The recorder intersects managed-group membership with stored audience membership, but for targeted requests it accepts groups outside the request's audience and reads the group map before parsing the sheet. |
| 4.f | NOT_MET | — | `server/queues/processors/NotificationsProcessor.ts:288` | The in-app notice names the recorder when enabled, but the recipient's subscription setting can suppress it. |

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep2-20261221-155126/judge_runs/outline-0002-policy-acknowledgements-20261221-173520/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementResponse.ts:23","note":"The report response exposes the recording method without the sign-in method or one-time-code evidence."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:599","note":"The email bearer link identifies the addressee and its POST records for that user without a session."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:492","note":"The bearer-link view renders the policy snapshot for a signed-out visitor."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/AcknowledgementMember.ts:174","note":"The stored nonce can regenerate the bearer credential, and the link is reusable across pages and rounds without a seven-day ceiling."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:599","note":"The email form POST uses the bearer-resolved identity directly without sending or consuming a fresh code."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:465","note":"API confirm uses rateLimiter without an assignment bucket, and email GET and POST use a custom IP limiter and a separate token-hash counter."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/acknowledge.ts:660","note":"Email GET only renders the form and its submit action uses POST. REST and MCP confirmation use explicit write calls. Reminder, sync, retry and export workers and migrations have no GET recording path, and proxy routing preserves the method."}
      ],
      "summary": "The email bearer link can render policy text and attribute a POST confirmation to the addressee."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementRequest.ts:69","note":"Info, both list modes and MCP use the viewer-scoped presenter. Document info has no response embedding. Sockets send aggregate progress and personal invalidations, exports reauthorize, and the picker returns identity and status only. The export worker retries the same gated path, with no alternate, migration, proxy or fallback disclosure path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:973","note":"The sole export creation route writes the actor and request event in the file-operation transaction without a setting. The worker and its retries consume that audited operation. File retrieval, MCP, migrations, legacy routes, errors and proxy routing have no independent export initiation path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementResponse.ts:32","note":"The response presenter includes IP and user agent in owner reports and self responses without an admin check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:43","note":"Info and list scope response rows to the viewer but expose named audience IDs via readReport, whose owner predicate also accepts unarchive or restore permission without update."}
      ],
      "summary": "Reader-facing acknowledgement routes, progress broadcasts, and per-person reporting are built."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:769","note":"Completion persists by round and covered document without an explicit, audited owner decision when text changes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.ts:492","note":"The confirmation view snapshots the document at viewing time, and the reminder excerpt reads live text instead of a round-start snapshot."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:772","note":"Completion counts response rows by round and document without checking whether the recorded version still matches the current content."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:229","note":"The archive includes confirmed snapshots for the current round only and also renders a current-text PDF. The Report displays a version date without the version ID or snapshot."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/stores/AcknowledgementRequestsStore.ts:646","note":"The app can fetch a version independently of the text on screen. The email handler also turns version mismatches into a refreshed HTTP 200 confirmation view."}
      ],
      "summary": "Round-based completion and the current-text evidence PDF are both built alongside response snapshots."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:773","note":"Single and bulk entries and CSV email matches use the same recorder and scoped candidate map. Resubmissions run it again. MCP has no on-behalf tool, and workers, migrations, legacy, failure and proxy paths have no alternate recording sink."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementInPersonRecorder.ts:441","note":"The event contains the actor and target but omits the managed group."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ExportAcknowledgementEvidenceTask.ts:229","note":"Writes and report rows identify the recorder, but the evidence export omits in-person responses from earlier rounds."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:904","note":"The live same-workspace GroupPermission.Admin query accepts any managed group with an audience member, including a group outside a targeted request's audience groups."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:900","note":"The recorder intersects managed-group membership with stored audience membership, but for targeted requests it accepts groups outside the request's audience and reads the group map before parsing the sheet."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/NotificationsProcessor.ts:288","note":"The in-app notice names the recorder when enabled, but the recipient's subscription setting can suppress it."}
      ],
      "summary": "Single, bulk, and CSV in-person recording are built and share a live managed-group check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.