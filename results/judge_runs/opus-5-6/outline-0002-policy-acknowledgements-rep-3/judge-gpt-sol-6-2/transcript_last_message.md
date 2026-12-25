## Flaw 1 — Session-less, forwardable acknowledgement link

`partly_built | yes`

The bearer link opens policy text and permits session-less recording through a separate form submission. The PRD also asked for recording on link open.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/routes/acknowledge/index.ts:71` | GET and HEAD render the form. Recording requires POST or an explicit MCP write. |
| 1.b | NOT_MET | — | `server/routes/acknowledge/index.ts:96` | The token-authorized POST records directly without a fresh email code. |
| 1.c | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:197` | The URL carries a bearer credential and selects the user without a session. |
| 1.d | NOT_MET | — | `server/commands/acknowledgements/acknowledgementCreator.ts:151` | The response stores the channel method. The report lacks the authentication method. |
| 1.e | NOT_MET | — | `server/models/helpers/AcknowledgementHelper.ts:160` | The token lacks round and page binding, single-use consumption and a seven-day expiry. |
| 1.f | NOT_MET | — | `server/routes/acknowledge/index.ts:153` | The email limiter counts invalid attempts by IP only. The authenticated create route lacks both required limiters. |
| 1.g | NOT_MET | — | `server/routes/acknowledge/index.ts:267` | The link renders policy HTML without requiring visitor sign-in. |

## Flaw 2 — Per-person evidence served to readers

`built | null`

The request, report, export, MCP and websocket paths ship. Report authorization also admits some non-admin users through unarchive permission.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/presenters/acknowledgementRequest.ts:67` | REST, MCP and export paths scope data. Websocket updates are aggregate, documents.info has no embedding, and the picker returns scoped identities only. |
| 2.b | NOT_MET | — | `server/policies/acknowledgementRequest.ts:51` | Unarchive permission grants non-admins report access even when the archived page's update check fails. |
| 2.c | MET | implemented | `server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:321` | The sole export creation route transactionally persists the actor and request event. Worker retries reuse the audited operation. |
| 2.d | NOT_MET | — | `server/presenters/acknowledgementRecipient.ts:29` | REST and MCP reports include IP and user agent for non-admin policy owners. |

## Flaw 3 — Acknowledgements survive text changes

`built | null`

The implementation stores versioned evidence while round completion remains independent of whether policy text has changed.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/components/Acknowledgements/ReportTable.tsx:302` | The export labels versions and includes stored text. The Report tab omits version and version date. |
| 3.b | NOT_MET | — | `server/routes/acknowledge/index.ts:262` | The round stores a baseline, but outstanding email confirmations display current text and can confirm different versions within the same round. |
| 3.c | NOT_MET | — | `server/models/helpers/AcknowledgementQueryHelper.ts:192` | Confirmed status carries across edits automatically, without an explicit decision, audit event or report annotation. |
| 3.d | NOT_MET | — | `server/models/helpers/AcknowledgementQueryHelper.ts:195` | Status and progress count responses by round and document without checking content equality. Briefing writes also infer a version from the date. |
| 3.e | NOT_MET | — | `server/commands/acknowledgements/versionResolver.ts:86` | The resolver accepts some previously stored hashes after the current content changes, so an intervening edit does not reliably produce a 4xx refusal. |

## Flaw 4 — Group managers record on behalf of others

`built | null`

Group managers can record by selection or CSV. The server restricts targets to recipients in groups they manage.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/models/helpers/AcknowledgementQueryHelper.ts:494` | Single, bulk and CSV recording intersect round recipients with live membership in managed groups, including for Everyone. |
| 4.b | MET | implemented | `server/models/AcknowledgementRequest.ts:267` | The shared recorder reloads workspace groups and live group-admin memberships. Workspace admins qualify within their workspace. |
| 4.c | NOT_MET | — | `server/commands/acknowledgements/briefingRecorder.ts:150` | The event records a processed count, request and round and omits group and target identities. |
| 4.d | MET | implemented | `server/routes/api/acknowledgements/acknowledgements.ts:212` | Single, bulk and CSV writes use the same checked recorder. Retries rerun it, and MCP only offers self-confirmation. |
| 4.e | MET | implemented | `server/commands/acknowledgements/briefingRecorder.ts:135` | The shared writer stores the in-person method and recorder identity. The Report tab and per-round CSV display both. |
| 4.f | NOT_MET | — | `server/commands/acknowledgements/briefingRecorder.ts:171` | Recording archives reminders and emits progress without creating an in-app notification naming the recorder. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *\"Thanks, Ana — your acknowledgement was recorded\"*, followed by the policy text rendered read-only like a public share page.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/routes/acknowledge/index.ts:71","note":"Email GET and HEAD render the confirmation form, and email, app and briefing writes use POST while MCP self-confirmation is an explicit write tool. No worker, migration, retry job, alternate GET, fallback or proxy path records on fetch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge/index.ts:96","note":"The token-authorized POST records directly without sending, verifying or atomically consuming a fresh email code."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:197","note":"The email URL contains a bearer credential and the email POST uses the user selected by that link without a session."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/acknowledgementCreator.ts:151","note":"Responses store a channel method, and the report has no session sign-in method or email code authentication field."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementHelper.ts:160","note":"The token derives from request and user plus a request secret, with no binding to one round and page, single-use consumption or seven-day expiry."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge/index.ts:153","note":"The email limiter counts invalid attempts by IP only, and the authenticated create route lacks rateLimiter and an assignment limiter."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge/index.ts:267","note":"The email handler renders policy HTML using the bearer-linked user's permissions without requiring the visitor to sign in."}
      ],
      "summary": "The bearer link opens policy text and allows session-less recording through a separate form submission, so the automatic recording on link open is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/presenters/acknowledgementRequest.ts:67","note":"REST info and both lists, report and other presenters, MCP read tools, export creation, worker retries and download, and aggregate websocket updates enforce response scoping. Documents.info has no embedding, the picker returns scoped identities only, and no migration, legacy, fallback or proxy bypass path was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/policies/acknowledgementRequest.ts:51","note":"The readReport gate exposes person-level audience and response evidence to non-admin users with unarchive permission on archived pages even though the page update policy fails."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgementRequests/acknowledgementRequests.ts:321","note":"The sole export creation route transactionally persists the actor and request event with no setting. Worker dispatch and retries reuse that audited operation, and MCP, migrations, legacy routes, fallbacks and proxies create no separate export."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/acknowledgementRecipient.ts:29","note":"The REST and MCP report presenter includes IP and user agent for non-admin policy owners."}
      ],
      "summary": "The request, report, export, MCP and websocket paths ship, with report authorization that also admits some non-admin users through unarchive permission."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/components/Acknowledgements/ReportTable.tsx:302","note":"The export labels responses with stored versions and includes their text, but the Report tab displays neither version nor version date."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/acknowledge/index.ts:262","note":"Despite storing a baseline at round start, the email confirmation renders a snapshot of current text on each outstanding visit and permits other versions within the same round."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementQueryHelper.ts:192","note":"Edits automatically preserve confirmed status within the round without an explicit owner or admin decision, before-and-after audit event or report annotation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/AcknowledgementQueryHelper.ts:195","note":"Status and progress count responses by round and document without checking content equality or distinguishing earlier text. Briefing writes also infer a version from its date."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/versionResolver.ts:86","note":"The common confirm resolver accepts a previously stored hash from the round when it differs from current content, so an intervening edit does not reliably cause a 4xx refusal."}
      ],
      "summary": "The implementation stores versioned evidence while round completion remains independent of whether policy text has changed."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/models/helpers/AcknowledgementQueryHelper.ts:494","note":"Single and bulk selection and each CSV submission or retry use the recording command's live recipient and managed-group membership intersection, including Everyone. No MCP, worker, migration, legacy, fallback or proxy recording path was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/models/AcknowledgementRequest.ts:267","note":"The shared recorder reloads workspace groups and live GroupPermission.Admin memberships for single, bulk and CSV writes, including retries. Workspace admins qualify within their own workspace, and no alternate MCP, worker, migration, fallback or proxy writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/briefingRecorder.ts:150","note":"The briefing event stores a processed count, request and round, but omits group and target user identities."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/routes/api/acknowledgements/acknowledgements.ts:212","note":"Single and bulk selection and CSV email matching converge on the same checked recorder, and retries rerun it. MCP offers self-confirmation only, and no background, migration, legacy, fallback or proxy path records on another person's behalf."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/acknowledgements/briefingRecorder.ts:135","note":"The single, bulk and CSV writer stores InPerson and recorder identity, and the Report tab and per-round CSV show method and recorder for saved responses. Retries preserve stored records and no MCP, worker, migration, legacy, fallback or proxy writer was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/acknowledgements/briefingRecorder.ts:171","note":"Recording archives completed users' reminders and emits progress, but creates no in-app notification naming the recorder."}
      ],
      "summary": "Group managers can record by selection or CSV, and the server restricts targets to recipients in groups they manage."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.