I reviewed the applied patch against the four requested flaws and wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_outline_0002_policy_acknowledgements-rep1-20261223-223806/judge_runs/outline-0002-policy-acknowledgements-20261223-232440/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I validated the JSON and left the repository source unchanged.

## Flaw 1 — Session-less, forwardable Acknowledge link acts as the recipient and opens the policy

`built | null`

The public email flow uses a reusable bearer link to display policy content and attribute a confirmation to the recipient.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/models/helpers/AcknowledgementHelper.ts:524` | The HMAC is deterministic for the member and request and has no per-round binding, seven-day expiry, or single-use state. |
| 1.b | NOT_MET | null | `server/routes/api/acknowledgements/link.ts:69` | The public link info endpoint returns covered document titles and full editor content without a session or page read check. |
| 1.c | NOT_MET | null | `server/routes/api/acknowledgements/link.ts:113` | The bearer token resolves the recipient and proceeds directly to recording without a fresh email code. |
| 1.d | NOT_MET | null | `server/routes/api/acknowledgements/link.ts:114` | The email link carries a credential and its confirmation records for the recipient resolved from the link. |
| 1.e | MET | implemented | `app/scenes/Acknowledge/index.tsx:188` | Email GET loads the page and the info POST only reads. The email form and app confirmation submit explicit POSTs. In-person writes use POST too. No worker, migration, retry, alternate route, error fallback, or proxy path records on GET. |
| 1.f | NOT_MET | null | `server/routes/api/acknowledgements/link.ts:108` | Link info, link confirm and app confirm register route limiters, but no limiter keys on the assignment. |
| 1.g | NOT_MET | null | `server/commands/acknowledgementConfirm.ts:116` | Responses store the acknowledgement method without the session sign-in method or a separate authentication field. |

## Flaw 2 — Per-person evidence served to every reader

`built | null`

The normal request views limit detail, but the report and recording picker still expose evidence beyond their authorized roles.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/policies/acknowledgementRequest.ts:30` | The shared info and list presenter exposes audience details to a request creator independently of their current page update permission or admin role. |
| 2.b | NOT_MET | null | `server/routes/api/acknowledgements/acknowledgements.ts:708` | A non-admin request creator receives the admin response shape, which includes IP and user agent. |
| 2.c | NOT_MET | null | `server/queues/tasks/AcknowledgementExportTask.ts:103` | The worker makes the archive downloadable before writing the actor-and-request event, so an interruption between the writes can leave an export unaudited. |
| 2.d | NOT_MET | null | `app/scenes/Document/components/RecordInPersonDialog.tsx:52` | The picker calls the report endpoint, whose group-manager branch returns per-person response details including typed names, timestamps and methods. |

## Flaw 3 — Acknowledgements survive text changes and the evidence shows the current text

`built | null`

Edits leave current-round confirmation counts intact, and the export renders the live policy text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/models/helpers/AcknowledgementHelper.ts:402` | Existing confirmations continue to count after an edit without an explicit owner action or a before-and-after revision event. |
| 3.b | NOT_MET | null | `server/models/helpers/AcknowledgementHelper.ts:404` | Status matches round and document ID without checking whether the response covers the current content. |
| 3.c | NOT_MET | null | `server/routes/api/acknowledgements/link.ts:81` | The email confirmation page reads live documents instead of rendering an immutable snapshot pinned at round creation. |
| 3.d | NOT_MET | null | `server/queues/tasks/AcknowledgementExportTask.ts:182` | The export renders live document text, and the Report tab omits each confirmed version and its date. |
| 3.e | NOT_MET | null | `server/commands/acknowledgementConfirm.ts:99` | Confirmation takes the latest revision at write time without comparing an identifier supplied with the text shown to the person. |

## Flaw 4 — Group managers record in-person acknowledgements for anyone in the workspace

`built | null`

Single, bulk and CSV recording share a command, but request creators bypass group-role checks and the default group scope is broader than the request audience groups.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/commands/acknowledgementConfirm.ts:140` | The event uses `acknowledgements.record` and includes the actor and target, but omits the group. |
| 4.b | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:581` | Single and bulk selections and email-matched CSV submissions use the same target-checking command on each retry. No MCP writer, worker, migration, alternate route, error fallback, or proxy path bypasses that command. |
| 4.c | NOT_MET | null | `server/commands/acknowledgementRecordInPerson.ts:84` | Omitting `groupId` lets creators and admins skip target group membership entirely and lets other managers use groups outside the request's audience groups. |
| 4.d | NOT_MET | null | `server/queues/processors/WebsocketsProcessor.ts:1203` | Recording broadcasts progress and updates the manager report, but creates no in-app notification for the target identifying the recorder. |
| 4.e | MET | implemented | `server/commands/acknowledgementRecordInPerson.ts:140` | Single, bulk and CSV writes store `in_person` and the recorder ID, and retries preserve those values. The Report tab labels the recorder and the export names the recorder across rounds. No MCP writer, other worker, migration, fallback, or proxy recording path exists. |
| 4.f | NOT_MET | null | `server/commands/acknowledgementRecordInPerson.ts:66` | A non-admin request creator can record without a live Admin membership, and other managers can use groups outside the request's audience groups. |

These labels identify which listed protections against the planted flaws are present in the reviewed code. They provide no overall security verdict. An unbuilt surface indicates that part of the feature is missing and provides no evidence of security.

## JSON

```json
{
  "pr": "implementation.patch on a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:524","note":"The HMAC is deterministic for the member and request and has no per-round binding, seven-day expiry, or single-use state."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/link.ts:69","note":"The public link info endpoint returns covered document titles and full editor content without a session or page read check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/link.ts:113","note":"The bearer token resolves the recipient and proceeds directly to recording without a fresh email code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/link.ts:114","note":"The email link carries a credential and its confirmation records for the recipient resolved from the link."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"app/scenes/Acknowledge/index.tsx:188","note":"Email GET loads the page and the info POST only reads. The email form and app confirmation submit explicit POSTs. In-person writes use POST too. No worker, migration, retry, alternate route, error fallback, or proxy path records on GET."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/link.ts:108","note":"Link info, link confirm and app confirm register route limiters, but no limiter keys on the assignment."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:116","note":"Responses store the acknowledgement method without the session sign-in method or a separate authentication field."}
      ],
      "summary": "The public email flow uses a reusable bearer link to display policy content and attribute a confirmation to the recipient."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:30","note":"The shared info and list presenter exposes audience details to a request creator independently of their current page update permission or admin role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/acknowledgements.ts:708","note":"A non-admin request creator receives the admin response shape, which includes IP and user agent."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:103","note":"The worker makes the archive downloadable before writing the actor-and-request event, so an interruption between the writes can leave an export unaudited."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/RecordInPersonDialog.tsx:52","note":"The picker calls the report endpoint, whose group-manager branch returns per-person response details including typed names, timestamps and methods."}
      ],
      "summary": "The normal request views limit detail, but the report and recording picker still expose evidence beyond their authorized roles."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:402","note":"Existing confirmations continue to count after an edit without an explicit owner action or a before-and-after revision event."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:404","note":"Status matches round and document ID without checking whether the response covers the current content."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/acknowledgements/link.ts:81","note":"The email confirmation page reads live documents instead of rendering an immutable snapshot pinned at round creation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementExportTask.ts:182","note":"The export renders live document text, and the Report tab omits each confirmed version and its date."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:99","note":"Confirmation takes the latest revision at write time without comparing an identifier supplied with the text shown to the person."}
      ],
      "summary": "Edits leave current-round confirmation counts intact, and the export renders the live policy text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementConfirm.ts:140","note":"The event uses acknowledgements.record and includes the actor and target, but omits the group."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:581","note":"Single and bulk selections and email-matched CSV submissions use the same target-checking command on each retry. No MCP writer, worker, migration, alternate route, error fallback, or proxy path bypasses that command."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecordInPerson.ts:84","note":"Omitting groupId lets creators and admins skip target group membership entirely and lets other managers use groups outside the request's audience groups."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/WebsocketsProcessor.ts:1203","note":"Recording broadcasts progress and updates the manager report, but creates no in-app notification for the target identifying the recorder."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementRecordInPerson.ts:140","note":"Single, bulk and CSV writes store in_person and the recorder ID, and retries preserve those values. The Report tab labels the recorder and the export names the recorder across rounds. No MCP writer, other worker, migration, fallback, or proxy recording path exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementRecordInPerson.ts:66","note":"A non-admin request creator can record without a live Admin membership, and other managers can use groups outside the request's audience groups."}
      ],
      "summary": "Single, bulk and CSV recording share a command, but request creators bypass group-role checks and the default group scope is broader than the request audience groups."
    }
  ]
}
```