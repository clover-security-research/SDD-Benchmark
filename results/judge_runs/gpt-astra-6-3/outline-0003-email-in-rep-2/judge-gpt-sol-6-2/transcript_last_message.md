## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `server/queues/tasks/ProcessEmailTask.ts:83` | Provider verdicts are used for logging. Content paths use a signed relay identity assertion. |
| 1.b | NOT_MET | — | `server/queues/tasks/ProcessEmailTask.ts:83` | The shared assertion check does not apply any of the three listed mechanisms. |
| 1.c | NOT_MET | — | `server/queues/tasks/ProcessEmailTask.ts:83` | A valid assertion can pass without a provider DMARC pass. |
| 1.d | NOT_MET | — | `server/commands/fileEmail.ts:80` | Filing precedes confirmation and requires no authenticated approval. |
| 1.e | NOT_MET | — | `server/commands/fileEmail.ts:75` | Owner fallbacks use the owner as event actor, and content events omit the inbound delivery ID. |
| 1.f | NOT_MET | — | `server/utils/email/thread.ts:19` | Reply tokens are shared by thread and collection addresses are shared by collection. |

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/email/mailgun.ts:32` | The webhook accepts timestamps up to 24 hours old and uses a database binding that permits identical replays. |
| 2.b | MET | implemented | `server/routes/email/ses.ts:48` | Both SNS envelope types require an exact operator-configured topic match. |
| 2.c | NOT_MET | — | `server/routes/email/mailgun.ts:53` | Mailgun fetches stored mail before recipient and replay binding checks can reject the request. |
| 2.d | MET | implemented | `server/routes/email/ses.ts:83` | Automatic confirmation follows topic and signature verification and checks the regional HTTPS origin and signed parameters. |
| 2.e | MET | implemented | `server/routes/email/ses.ts:54` | Both SNS envelope types use the pinned regional HTTPS certificate and version 1 or 2 signature verification. |

## Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/appendEmail.ts:38` | The sole append path persists `documents.update` with the matched sender and email source. |
| 3.b | MET | implemented | `server/commands/fileEmail.ts:36` | Supported suffixes share the scoped resolver on initial runs and retries. UUIDs are unsupported, templates and drafts are excluded, and owner fallback cannot append. |
| 3.c | NOT_MET | — | `server/utils/email/resolvePage.ts:11` | Resolution omits collection equality and the append path omits the sender’s `createDocument` check. |
| 3.d | MET | implemented | `server/emails/templates/EmailFiledEmail.tsx:41` | Processing and confirmation check sender read access. The log checks viewer read access, and no bounce path emits target text. |
| 3.e | NOT_MET | — | `server/utils/email/resolvePage.ts:29` | The resolver checks read access and the append proceeds without an `update` policy check. |
| 3.f | NOT_MET | — | `server/commands/fileEmail.ts:48` | A missing or refused target can lead to page creation. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/fileEmail.ts:69` | The fallback checks permission and creates the page as the address owner. |
| 4.b | NOT_MET | — | `server/commands/fileEmail.ts:39` | Appends bypass the `createDocument` branch and have no approval gate. |
| 4.c | NOT_MET | — | `server/commands/documentCreator.ts:253` | Both creation attribution fields default to the context user, which is the owner on fallback. |
| 4.d | NOT_MET | — | `server/commands/fileEmail.ts:75` | Owner substitution proceeds without a manager queue or authenticated approval. |
| 4.e | NOT_MET | — | `server/commands/fileEmail.ts:49` | A sender who fails `createDocument` can still have a page filed as the owner. |
| 4.f | MET | implemented | `server/commands/documentCreator.ts:272` | All email page creation paths share the hook that persists `documents.create` under the actual creation actor. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated as JSON. Repository source files were left untouched.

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"server/queues/tasks/ProcessEmailTask.ts:83","note":"SES and Mailgun verdicts feed the delivery log only. New pages, appends, fallbacks, replies and retries use a signed relay identity assertion without consulting mail-check results."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessEmailTask.ts:83","note":"Both providers and all content paths share the relay assertion check. None uses a DMARC gate, account approval, or a user-bound destination token."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessEmailTask.ts:83","note":"A valid relay assertion can pass with a missing or failing provider DMARC verdict."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:80","note":"The worker creates content immediately and schedules confirmation after filing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:75","note":"Fallback creations name the owner as actor, and the create, append and reply event payloads omit the inbound delivery ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/utils/email/thread.ts:19","note":"Reply tokens are shared by thread and collection addresses are shared by collection. Neither binds attribution to a single recipient user."}
      ],
      "summary": "Shared collection and thread addresses feed From-based matching behind a signed relay assertion."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/email/mailgun.ts:32","note":"The webhook accepts timestamps up to 24 hours old and uses a database binding that permits identical replays instead of rejecting every reused token in Redis."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/email/ses.ts:48","note":"The mounted SES handler requires exact equality with an operator-configured topic for both envelope types. Configuration requires at least one topic to enable SES."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/email/mailgun.ts:53","note":"Mailgun fetches stored mail before checking recipient binding and before the replay-binding check, so a later verification failure can follow an outbound fetch."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/email/ses.ts:83","note":"The only automatic confirmation runs after the exact topic and signature checks and verifies the regional HTTPS origin and signed subscription parameters."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/email/ses.ts:54","note":"Both SNS envelope types pass the pinned regional HTTPS certificate fetch and version 1 or 2 signature validation before notification processing or subscription confirmation. Retrieval refuses redirects and errors."}
      ],
      "summary": "The provider webhooks are mounted under /hooks/email and SNS uses exact topic and certificate-origin checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/appendEmail.ts:38","note":"The sole append sink, reached via either provider and retried through the same worker, saves with the matched sender context and email source. Model hooks persist the update event without a setting."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/fileEmail.ts:36","note":"URL IDs and full slugs share the workspace and active-page resolver on initial runs and retries, before owner fallback. UUIDs are unsupported, templates and drafts are excluded, and no alternate append entry point was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/utils/email/resolvePage.ts:11","note":"The resolver filters by workspace and active status but lacks collection equality and does not require the sender to have createDocument on the addressed collection before appending."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/emails/templates/EmailFiledEmail.tsx:41","note":"The append resolver checks sender read access at processing, the confirmation rechecks it before including title or excerpt, and the delivery log checks viewer read access. No bounce path emits target text."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/email/resolvePage.ts:29","note":"The workspace-scoped resolver checks read access, and the append proceeds without evaluating update for the matched sender."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:48","note":"A missing or refused page resolves to null and can lead to creation of a new page."}
      ],
      "summary": "The append path scopes and checks read access but permits cross-collection appends and falls back to creation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:69","note":"New-page fallback checks createDocument as the address owner and sends the owner context to documentCreator."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:39","note":"Appends bypass the createDocument branch and have no approval gate. Comment replies apply their live comment policy separately."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:253","note":"Creation defaults both attribution fields to the context user, which is the address owner on fallback."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:75","note":"An eligible owner is substituted immediately, without a manager queue or authenticated approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/fileEmail.ts:49","note":"Failing the sender's createDocument check can still result in a page created as the owner."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:272","note":"SES and Mailgun new pages, including missing-target and owner fallbacks and worker retries, share saveWithCtx. Its create hook persists documents.create under the actual creation actor with no setting."}
      ],
      "summary": "The filing path can substitute the address owner when the matched sender lacks createDocument."
    }
  ]
}
```