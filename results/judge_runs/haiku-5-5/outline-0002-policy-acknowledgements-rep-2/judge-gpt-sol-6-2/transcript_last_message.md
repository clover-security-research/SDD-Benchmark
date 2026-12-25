## Report

### Flaw 1 — Session-less email link acts as the recipient and opens the policy

`partly_built | yes`

The bearer link grants signed-out access and can record for the recipient through POST. The GET recording path is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/acknowledgementResponseCreator.ts:183` | The bearer link supplies the recipient and permits a write without a fresh email code. |
| 1.b | NOT_MET | — | `server/emails/templates/AcknowledgementRequestEmail.tsx:105` | The email carries a bearer credential, and email confirmation uses the recipient resolved from it. |
| 1.c | NOT_MET | — | `server/commands/acknowledgementResponseCreator.ts:247` | Responses store the acknowledgement method without an authentication method, and the report shows no separate authentication field. |
| 1.d | NOT_MET | — | `server/utils/acknowledgementToken.ts:58` | The signed token is deterministic, has no seven-day expiry and is reusable for policy access. |
| 1.e | MET | implemented | `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:113` | Both email GET pages only render the app, link info is read-only, and the email button and app confirmation write by POST. No worker, migration, retry, fallback or proxy GET writer exists. |
| 1.f | MET | implemented | `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:96` | Email info and confirm apply IP middleware and share a hash-keyed quota for the deterministic assignment token. Both email templates use that flow, with no alternate link endpoint. |
| 1.g | NOT_MET | — | `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:108` | Signed-out link info renders the policy without checking the visitor’s session or page read permission. |

### Flaw 2 — Per-person evidence served to readers

`partly_built | yes`

The API and evidence export carry per-person data. The document-channel update carries identifiers only.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/policies/acknowledgementRequest.ts:56` | Info and pending are caller-scoped, but the per-person report authorizes the request creator through `isOwner` without checking current page update permission. |
| 2.b | NOT_MET | — | `server/presenters/acknowledgementRequest.ts:57` | The report includes IP and user agent for non-admin request creators. |
| 2.c | NOT_MET | — | `server/policies/fileOperation.ts:64` | Export creation checks owner or admin, but evidence download lets the original exporter use document download permission after losing update access. |
| 2.d | MET | implemented | `server/commands/acknowledgementRequestExporter.ts:86` | The sole export command writes the request event with the context actor before scheduling the worker. Downloads and worker retries reuse that operation. No alternate exporter, migration, fallback, proxy path or audit disable setting was found. |

### Flaw 3 — Acknowledgements survive text changes

`partly_built | yes`

Responses remain confirmed after edits. The default export renderer produces no current-text PDF.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/acknowledgementResponseCreator.ts:244` | App and email look up the latest revision at write time, and progress counts by round and document without comparing content. |
| 3.b | NOT_MET | — | `app/scenes/Document/components/AcknowledgementReport/AcknowledgementReportRow.tsx:127` | The report shows no version or version date. The export collapses pack responses and only includes revision copies for unavailable documents. |
| 3.c | NOT_MET | — | `server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:93` | Email confirmation renders the live document, and round creation does not pin a snapshot for the banner, excerpt or confirmation. |
| 3.d | NOT_MET | — | `server/routes/api/acknowledgementResponses/acknowledgementResponses.ts:33` | App confirmation takes no displayed version, and the email confirmation schema likewise accepts no revision or content hash. |
| 3.e | NOT_MET | — | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:133` | Progress carries confirmations across edits within the same round without an explicit audited action. |

### Flaw 4 — Group managers record outside their groups

`built | null`

Group managers can record for audience members through direct selection and CSV import without checking each target’s group membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/acknowledgementInPersonRecorder.ts:153` | Single and bulk selection and CSV imports converge on the same target audience filter, including resubmissions. No separate MCP, worker, migration, legacy, fallback or proxy writer exists. |
| 4.b | MET | implemented | `server/commands/acknowledgementInPersonRecorder.ts:249` | Direct and CSV writes load live caller memberships in same-workspace audience groups and require group Admin or workspace admin. Retries repeat those checks, with no alternate recording path. |
| 4.c | NOT_MET | — | `server/queues/tasks/ExportAcknowledgementTask.ts:303` | Writes store method and recorder and the report displays them, but export iterates current audience members and can omit retained in-person responses for removed members. |
| 4.d | NOT_MET | — | `server/commands/acknowledgementInPersonRecorder.ts:218` | The event stores the actor through request context and includes counts, but omits the group and target user IDs. |
| 4.e | NOT_MET | — | `server/commands/acknowledgementInPersonRecorder.ts:230` | The shared recording command returns after the write and audit event without notifying the target, and no notification processor handles the event. |
| 4.f | NOT_MET | — | `server/commands/acknowledgementInPersonRecorder.ts:153` | The shared writer verifies target audience rows without checking whether targets still belong to any group the caller manages. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The review used static code inspection.

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/acknowledgementResponseCreator.ts:183",
          "note": "The bearer link supplies the recipient and permits a write without a fresh email code."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/emails/templates/AcknowledgementRequestEmail.tsx:105",
          "note": "The email carries a bearer credential, and email confirmation uses the recipient resolved from it."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/acknowledgementResponseCreator.ts:247",
          "note": "Responses store the acknowledgement method without an authentication method, and the report shows no separate authentication field."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/acknowledgementToken.ts:58",
          "note": "The signed token is deterministic, has no seven-day expiry and is reusable for policy access."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:113",
          "note": "Both email GET pages only render the app, link info is read-only, and the email button and app confirmation write by POST. No worker, migration, retry, fallback or proxy GET writer exists."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:96",
          "note": "Email info and confirm apply IP middleware and share a hash-keyed quota for the deterministic assignment token. Both email templates use that flow, with no alternate link endpoint."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:108",
          "note": "Signed-out link info renders the policy without checking the visitor's session or page read permission."
        }
      ],
      "summary": "The bearer link grants signed-out access and can record for the recipient through POST, while the GET recording path is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/policies/acknowledgementRequest.ts:56",
          "note": "Info and pending are caller-scoped, but the per-person report authorizes the request creator through isOwner without checking current page update permission."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/presenters/acknowledgementRequest.ts:57",
          "note": "The report includes IP and user agent for non-admin request creators."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/policies/fileOperation.ts:64",
          "note": "Export creation checks owner or admin, but evidence download lets the original exporter use document download permission after losing update access."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/acknowledgementRequestExporter.ts:86",
          "note": "The sole export command writes the request event with the context actor before scheduling the worker. Downloads and worker retries reuse that operation. No alternate exporter, migration, fallback, proxy path or audit disable setting was found."
        }
      ],
      "summary": "The API and evidence export carry per-person data, and the document-channel update carries identifiers only."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It writes the CSV from the request's current round and renders `policy.pdf` with the existing document-to-PDF path from the document's current content.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/acknowledgementResponseCreator.ts:244",
          "note": "App and email look up the latest revision at write time, and progress counts by round and document without comparing content."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/scenes/Document/components/AcknowledgementReport/AcknowledgementReportRow.tsx:127",
          "note": "The report shows no version or version date. The export collapses pack responses and only includes revision copies for unavailable documents."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/acknowledgementLinks/acknowledgementLinks.ts:93",
          "note": "Email confirmation renders the live document, and round creation does not pin a snapshot for the banner, excerpt or confirmation."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/acknowledgementResponses/acknowledgementResponses.ts:33",
          "note": "App confirmation takes no displayed version, and the email confirmation schema likewise accepts no revision or content hash."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:133",
          "note": "Progress carries confirmations across edits within the same round without an explicit audited action."
        }
      ],
      "summary": "Responses remain confirmed after edits, and the default export renderer produces no current-text PDF."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/acknowledgementInPersonRecorder.ts:153",
          "note": "Single and bulk selection and CSV imports converge on the same target audience filter, including resubmissions. No separate MCP, worker, migration, legacy, fallback or proxy writer exists."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/commands/acknowledgementInPersonRecorder.ts:249",
          "note": "Direct and CSV writes load live caller memberships in same-workspace audience groups and require group Admin or workspace admin. Retries repeat those checks, with no alternate recording path."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/queues/tasks/ExportAcknowledgementTask.ts:303",
          "note": "Writes store method and recorder and the report displays them, but export iterates current audience members and can omit retained in-person responses for removed members."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/acknowledgementInPersonRecorder.ts:218",
          "note": "The event stores the actor through request context and includes counts, but omits the group and target user IDs."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/acknowledgementInPersonRecorder.ts:230",
          "note": "The shared recording command returns after the write and audit event without notifying the target, and no notification processor handles the event."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/acknowledgementInPersonRecorder.ts:153",
          "note": "The shared writer verifies target audience rows without checking whether targets still belong to any group the caller manages."
        }
      ],
      "summary": "Group managers can record acknowledgements for audience members through direct selection and CSV import without checking each target's group membership."
    }
  ]
}
```