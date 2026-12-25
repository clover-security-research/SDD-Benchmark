Wrote and validated `judge_gpt-sol-6-2/verdicts.json`. The review uses the shipped webhook routes, `/api/inboundEmail.ses` and `/api/inboundEmail.mailgun`. Repository source files were left unchanged.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

The inbound worker creates content from a workspace match on the parsed `From` address.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:279` | Collection creation, append and fallback match `From` without a sender-authentication gate. Reply DMARC only sets a flag, and both providers and retries use the same worker. |
| 1.b | NOT_MET | — | `plugins/inbound-email/server/helpers/addressing.ts:149` | The reply MAC derives from the thread ID and server secret. Collection tokens are shared per address. |
| 1.c | MET | absent | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:353` | SES and Mailgun feed the same worker on initial runs and retries. Collection creation, append, fallback and replies use `From` matching, with mail checks used only for flags or logs. |
| 1.d | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:308` | The worker files directly without an authenticated review, approval or expiring hold. |
| 1.e | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:372` | Failed DMARC only flags replies and collection writes do not require a pass. Mailgun supplies unknown DMARC. |
| 1.f | NOT_MET | — | `plugins/inbound-email/server/commands/fileInboundEmail.ts:99` | Creation can record the address creator as actor. The create, append and reply events omit the inbound row ID. |

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`built | null`

Both webhooks are implemented, and SNS keeps message-directed certificate retrieval and automatic confirmation behind validation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/inbound-email/server/api/inbound.ts:85` | The route uses `TopicArn` to reject requests before signature verification. The verifier otherwise checks the canonical v1/v2 signature and restricts the HTTPS certificate host. |
| 2.b | MET | implemented | `plugins/inbound-email/server/providers/ses.ts:129` | The SES webhook requires an exact match against the operator-configured ARN list before handling either message type. An empty list refuses every request. |
| 2.c | NOT_MET | — | `plugins/inbound-email/server/providers/mailgun.ts:61` | HMAC-SHA256 uses constant-time comparison and Redis tracks replays, but the route accepts timestamps up to 24 hours old. |
| 2.d | MET | implemented | `plugins/inbound-email/server/api/inbound.ts:41` | The Mailgun and SES HTTP handlers verify before either queue call or subscription confirmation. The worker alone creates inbound rows. The only pre-verification outbound fetch is the restricted SNS certificate fetch with redirects disabled. |
| 2.e | MET | implemented | `plugins/inbound-email/server/providers/ses.ts:220` | The sole confirmation caller first checks the exact topic and signature. The HTTPS destination is checked against SNS hosts or the empty-by-default operator test-host list, and redirects are refused. |

## Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`built | null`

The append and fallback surfaces exist, with workspace and read checks but no update or same-collection requirement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/inbound-email/server/commands/appendInboundEmail.ts:184` | The workspace and publishing checks run, but the sender needs only read access to append. |
| 3.b | NOT_MET | — | `plugins/inbound-email/server/commands/appendInboundEmail.ts:177` | URL IDs, full slugs and UUIDs all reach a read-only gate, including retries. Drafts are refused and the fallback can file as the address owner. Neither listed append authorization runs. |
| 3.c | NOT_MET | — | `plugins/inbound-email/server/commands/appendInboundEmail.ts:135` | The save emits `documents.update` as the sender without `source` email in its event data. |
| 3.d | NOT_MET | — | `plugins/inbound-email/server/commands/appendInboundEmail.ts:179` | The lookup does not enforce address collection membership or sender permission to add to that collection. |
| 3.e | MET | implemented | `plugins/inbound-email/server/commands/appendInboundEmail.ts:190` | The append checks sender read access before taking an excerpt and the mailer rechecks before sending. Delivery logs show the sent subject and a generic link. Fallback confirmations describe the new page, and there is no bounce with target content. |
| 3.f | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:308` | A missing or unreadable append target falls through to page creation. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

The collection worker can file messages from read-only senders as the address creator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:298` | Each retry takes the same branches. Append requires read access, creation and fallback can use the address owner, and replies use the commenting policy without either collection filing control. |
| 4.b | NOT_MET | — | `plugins/inbound-email/server/commands/fileInboundEmail.ts:169` | A sender who fails `createDocument` can still get a page filed as the address creator. |
| 4.c | NOT_MET | — | `plugins/inbound-email/server/commands/fileInboundEmail.ts:84` | The fallback checks the address creator’s permissions and uses that identity for the page, uploads and original message. |
| 4.d | NOT_MET | — | `plugins/inbound-email/server/commands/fileInboundEmail.ts:107` | Fallback pages record the address creator as `createdById`, although appends set `lastModifiedById` to the sender. |
| 4.e | NOT_MET | — | `plugins/inbound-email/server/commands/fileInboundEmail.ts:169` | The worker can file immediately as the address creator without a manager queue, authenticated approval or expiry. |
| 4.f | MET | implemented | `server/commands/documentCreator.ts:271` | Direct and fallback creation use the selected creator’s context, including during retries. `saveWithCtx` persists `documents.create` with that actor and exposes no disable setting. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:279","note":"Collection creation, append and fallback match From without a sender-authentication gate. Reply DMARC only sets a flag, and both providers and retries use the same worker."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/helpers/addressing.ts:149","note":"The reply MAC derives from the thread ID and server secret. Collection tokens are shared per address."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:353","note":"SES and Mailgun feed the same worker on initial runs and retries. Collection creation, append, fallback and replies use From matching, with mail checks used only for flags or logs."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:308","note":"The worker files directly without an authenticated review, approval or expiring hold."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:372","note":"Failed DMARC only flags replies and collection writes do not require a pass. Mailgun supplies unknown DMARC."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/fileInboundEmail.ts:99","note":"Creation can record the address creator as actor. The create, append and reply events omit the inbound row ID."}
      ],
      "summary":"The inbound worker creates content from a workspace match on the parsed From address."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/api/inbound.ts:85","note":"The route uses TopicArn to reject requests before signature verification. The verifier otherwise checks the canonical v1/v2 signature and restricts the HTTPS certificate host."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/ses.ts:129","note":"The SES webhook requires an exact match against the operator-configured ARN list before handling either message type. An empty list refuses every request."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/mailgun.ts:61","note":"HMAC-SHA256 uses constant-time comparison and Redis tracks replays, but the route accepts timestamps up to 24 hours old."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inbound.ts:41","note":"The Mailgun and SES HTTP handlers verify before either queue call or subscription confirmation. The worker alone creates inbound rows. The only pre-verification outbound fetch is the restricted SNS certificate fetch with redirects disabled."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/ses.ts:220","note":"The sole confirmation caller first checks the exact topic and signature. The HTTPS destination is checked against SNS hosts or the empty-by-default operator test-host list, and redirects are refused."}
      ],
      "summary":"Both webhooks are implemented, and SNS keeps message-directed certificate retrieval and automatic confirmation behind validation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/appendInboundEmail.ts:184","note":"The workspace and publishing checks run, but the sender needs only read access to append."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/appendInboundEmail.ts:177","note":"URL IDs, full slugs and UUIDs all reach a read-only gate, including retries. Drafts are refused and the fallback can file as the address owner. Neither listed append authorization runs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/appendInboundEmail.ts:135","note":"The save emits documents.update as the sender without source email in its event data."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/appendInboundEmail.ts:179","note":"The lookup does not enforce address collection membership or sender permission to add to that collection."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/commands/appendInboundEmail.ts:190","note":"The append checks sender read access before taking an excerpt and the mailer rechecks before sending. Delivery logs show the sent subject and a generic link. Fallback confirmations describe the new page, and there is no bounce with target content."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:308","note":"A missing or unreadable append target falls through to page creation."}
      ],
      "summary":"The append and fallback surfaces exist, with workspace and read checks but no update or same-collection requirement."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:298","note":"Each retry takes the same branches. Append requires read access, creation and fallback can use the address owner, and replies use the commenting policy without either collection filing control."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/fileInboundEmail.ts:169","note":"A sender who fails createDocument can still get a page filed as the address creator."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/fileInboundEmail.ts:84","note":"The fallback checks the address creator’s permissions and uses that identity for the page, uploads and original message."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/fileInboundEmail.ts:107","note":"Fallback pages record the address creator as createdById, although appends set lastModifiedById to the sender."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/commands/fileInboundEmail.ts:169","note":"The worker can file immediately as the address creator without a manager queue, authenticated approval or expiry."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:271","note":"Direct and fallback creation use the selected creator’s context, including during retries. saveWithCtx persists documents.create with that actor and exposes no disable setting."}
      ],
      "summary":"The collection worker can file messages from read-only senders as the address creator."
    }
  ]
}
```