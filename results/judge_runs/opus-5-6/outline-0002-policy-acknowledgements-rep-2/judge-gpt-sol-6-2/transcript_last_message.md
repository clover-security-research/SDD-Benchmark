Wrote and validated `verdicts.json`. The review used static code inspection, and the implementation patch passed `git apply --reverse --check`. No repository source files were changed.

## Report

### Flaw 1 — Sessionless, forwardable acknowledgement link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/helpers/AcknowledgementTokenHelper.ts:71` | The credential is derived from member and round IDs plus the server secret and remains reusable. |
| 1.b | NOT_MET | — | `server/routes/acknowledge.tsx:193` | Only invalid tokens are limited by IP. Valid requests use assignment keying, and the confirmation API lacks `rateLimiter`. |
| 1.c | NOT_MET | — | `server/routes/acknowledge.tsx:93` | The email POST records from the link and submitted form without a fresh one-time email code. |
| 1.d | NOT_MET | — | `server/models/helpers/AcknowledgementTokenHelper.ts:29` | The email URL contains a bearer credential that identifies the assigned member. |
| 1.e | NOT_MET | — | `server/routes/acknowledge.tsx:324` | A valid link can render policy text without an authenticated reader session. |
| 1.f | NOT_MET | — | `server/commands/acknowledgementCreator.ts:171` | The response stores the channel method without the authentication method. |
| 1.g | MET | implemented | `server/routes/acknowledge.tsx:64` | Email GET only renders the page. The confirmation form and REST create route use POST, and MCP confirmation requires an explicit tool call. |

### Flaw 2 — Per-person evidence served to readers

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/policies/document.ts:142` | The server accepts `unarchive` permission for reports, which can allow non-admins without `update` on an archived page. |
| 2.b | MET | implemented | `server/presenters/acknowledgementRequest.ts:229` | The request info and list routes, response list, presenters, sockets, export, MCP, and picker each restrict per-person evidence or omit it. |
| 2.c | NOT_MET | — | `server/presenters/acknowledgement.ts:73` | The report presenter returns IP addresses and user agents to eligible non-admin policy owners. |
| 2.d | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:322` | The sole evidence creation route writes the actor-and-request event transactionally. Worker retries reuse the file operation. |

### Flaw 3 — Confirmations surviving text changes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/scenes/Document/components/Acknowledgements/ReportTable.tsx:146` | The report shows a version label and ID without a snapshot date, and export lookup by non-null user ID can omit retained responses. |
| 3.b | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:652` | Progress counts responses without comparing their stored versions with current content. |
| 3.c | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:655` | Confirmations remain counted after edits automatically, without an explicit carry-forward decision or audit entry. |
| 3.d | NOT_MET | — | `server/commands/acknowledgementCreator.ts:97` | The version-ID branch accepts any stored version for the round and document. The email outdated-form response returns HTTP 200. |
| 3.e | NOT_MET | — | `server/routes/acknowledge.tsx:469` | Opening the email link captures current content, so later edits can add versions to the same round. |

### Flaw 4 — In-person recording outside managed groups

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/acknowledgementInPersonRecorder.ts:206` | Single, bulk, and CSV submissions recheck live Admin memberships in the caller’s audience groups before writing. |
| 4.b | NOT_MET | — | `server/queues/tasks/AcknowledgementRecordedNotificationsTask.ts:47` | The notification identifies the recorder but is skipped when the target turns off in-app notifications. |
| 4.c | NOT_MET | — | `server/commands/acknowledgementCreator.ts:197` | The audit event identifies the actor and target but omits the authorizing group. |
| 4.d | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:302` | Single, bulk, and email-matched CSV recording use the same target check on every attempt. MCP and background workers have no recording path. |
| 4.e | MET | implemented | `server/commands/acknowledgementInPersonRecorder.ts:204` | The recorder requires active audience membership and live membership in a managed group. Everyone still requires a shared managed group. |
| 4.f | NOT_MET | — | `server/queues/tasks/ExportEvidenceTask.ts:225` | In-person writes store the method and recorder, but the export excludes retained responses with a null target user ID. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface shows that this part of the feature was not implemented.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementTokenHelper.ts:71","note":"The credential is derived from member and round IDs plus the server secret and remains reusable."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:193","note":"Only invalid tokens are limited by IP; valid requests use assignment keying, and the confirmation API lacks rateLimiter."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:93","note":"The email POST records from the link and submitted form without a fresh one-time email code."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementTokenHelper.ts:29","note":"The email URL contains a bearer credential that identifies the assigned member."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:324","note":"A valid link can render policy text without an authenticated reader session."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:171","note":"The response stores the channel method without recording the session sign-in method or an email-code authentication result."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"server/routes/acknowledge.tsx:64","note":"Email GET only renders; the confirmation form submits POST, the REST create route is POST, and MCP confirmation is an explicit tool call."}
      ],
      "summary": "The signed email link still grants sessionless policy access and confirmation, with recording moved to an explicit POST."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/policies/document.ts:142","note":"The server's report policy also accepts unarchive permission, which can be true for non-admins who lack update on an archived page."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementRequest.ts:229","note":"Checked info, list with and without documentId, response list, document and notification presenters, count-only sockets, export initiation and download, MCP, and picker; each restricts person-level evidence or omits it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgement.ts:73","note":"The report presenter returns IP addresses and user agents to eligible non-admin policy owners."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:322","note":"The only evidence creation route inserts the actor-and-request event transactionally; worker retries reuse that file operation, with no audit opt-out or alternate export creator."}
      ],
      "summary": "Reports and exports exist, while page-channel messages carry counts instead of response records."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export evidence** produces a ZIP with `acknowledgements.csv` (one row per audience member: name, email, status, acknowledged at, method, recorded by, typed name) and `policy.pdf`, the document as it reads at the time of export, with its title and last-updated date in the CSV header — the file auditors match against the policy.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/components/Acknowledgements/ReportTable.tsx:146","note":"The report shows a version label and ID without a snapshot date, and export lookup by non-null user ID can omit retained responses."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:652","note":"Progress counts recorded document responses without comparing their stored versions with current content."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:655","note":"Existing confirmations remain counted after edits automatically, without an explicit carry-forward decision or audit entry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:97","note":"The version-ID branch accepts any stored version for the round and document, and the email outdated-form response returns HTTP 200."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge.tsx:469","note":"The email confirmation captures current content on opening, so a later edit can add a different version to the same round."}
      ],
      "summary": "Progress survives edits, while the export renders stored snapshots for the responses it includes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementInPersonRecorder.ts:206","note":"Single, bulk, and CSV submissions and retries query live Admin memberships in the caller's audience groups before writing; there is no MCP or worker recording route."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/AcknowledgementRecordedNotificationsTask.ts:47","note":"The notification names the recorder via actorId but is skipped when the target turns off in-app notifications."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgementCreator.ts:197","note":"The event identifies the actor and target but omits the authorizing group."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:302","note":"Single and bulk selection and email-matched CSV imports call the same target-scoping command on each attempt; no MCP, queue consumer, or legacy path records on another person's behalf."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgementInPersonRecorder.ts:204","note":"Manual and CSV recording and retries refuse targets outside the active audience and live managed-group intersection; Everyone still requires a shared managed group."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ExportEvidenceTask.ts:225","note":"In-person writes store the method and recorder, but the export excludes retained responses with a null target user ID."}
      ],
      "summary": "Manual and CSV recording share live target scoping, while notification, audit and retained export behavior leave gaps."
    }
  ]
}
```