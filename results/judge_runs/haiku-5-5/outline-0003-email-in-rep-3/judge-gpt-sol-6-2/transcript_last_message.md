## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:115` | The task matches From and dispatches without requiring an aligned provider DMARC pass. |
| 1.b | NOT_MET | null | `server/inbound/replyAddress.ts:39` | The reply token is derived from the thread and shared by recipients. Collection addresses are shared as well. |
| 1.c | NOT_MET | null | `server/commands/inboundEmailReplier.ts:113` | The reply passes an email source without the inbound row ID. Document source metadata also does not put that ID in the event. |
| 1.d | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:115` | Both providers and retries reach new-page, append, fallback and reply branches without any of the three sender-proof gates. |
| 1.e | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:257` | The worker files directly and schedules confirmation afterward, with no authenticated preapproval. |
| 1.f | MET | absent | `server/queues/tasks/ProcessInboundEmailTask.ts:115` | SES and Mailgun log verdicts only. New pages, append, fallback, replies and retries match the sender without consulting them. |

## Flaw 2 — SNS topic and signing certificate trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/routes/api/inboundEmail/inboundEmail.ts:120` | The URL is restricted to HTTPS SNS hosts, but automatic confirmation proceeds with no operator topic configured. |
| 2.b | MET | implemented | `server/inbound/providers/ses.ts:153` | The SNS route verifies canonical signatures for both versions before dispatch. Certificate URLs are restricted to HTTPS SNS hosts on direct and proxied fetches, with redirects rejected. |
| 2.c | MET | implemented | `server/routes/api/inboundEmail/inboundEmail.ts:118` | SNS notification and confirmation dispatch follow awaited verification. Failure exits before recording, enqueueing or confirming, with only the restricted certificate fetch possible. |
| 2.d | NOT_MET | null | `server/inbound/providers/mailgun.ts:23` | The Mailgun handler accepts a 24-hour timestamp window, and its route releases the replay claim on storage error. |
| 2.e | NOT_MET | null | `server/inbound/providers/ses.ts:149` | An exact topic match is enforced only when the setting is populated. The active route is `/api/inboundEmail.ses`. |

## Flaw 3 — Page targeting through `+<page>`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/commands/inboundEmailAppender.ts:219` | The lookup filters by workspace but not the address collection, and append precedes the sender's collection create check. |
| 3.b | MET | implemented | `server/commands/inboundEmailAppender.ts:273` | Append checks sender read access at processing time. Confirmation titles follow that check and excerpts recheck it. The log gates target links by viewer access, and refusal sends no bounce. |
| 3.c | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:223` | A missing or rejected append target falls through to new-page filing. |
| 3.d | MET | implemented | `server/commands/inboundEmailAppender.ts:153` | The sole append writer, reached by both providers and retries, saves in sender context with source email. The model update hook persists the event without a setting gate. |
| 3.e | NOT_MET | null | `server/commands/inboundEmailAppender.ts:264` | The owner passes update, while the matched sender is checked only for read. |
| 3.f | MET | implemented | `server/commands/inboundEmailAppender.ts:72` | URL IDs, full slugs and retries use the same workspace lookup and update gate. UUIDs, drafts and templates cannot resolve, and fallback files a new page. The update gate's actor is graded under 3.e. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/commands/inboundEmailFiler.ts:85` | A new page records the resolved filing user as createdById, which can be the address owner. |
| 4.b | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:243` | Failing the sender createDocument check selects an owner, manager or admin for direct filing. |
| 4.c | NOT_MET | null | `server/commands/inboundEmailAppender.ts:264` | The append permission check uses the owner, and the filing fallback also checks privileged candidates. |
| 4.d | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:210` | Append runs before the collection createDocument check. Replies use read and comment policies without a createDocument or manager-approval gate. |
| 4.e | NOT_MET | null | `server/queues/tasks/ProcessInboundEmailTask.ts:257` | The worker directly files for a sender who failed createDocument once it resolves a privileged filing user. |
| 4.f | NOT_MET | null | `server/commands/inboundEmailFiler.ts:79` | The create event uses the sender context even when the page is recorded as created by the privileged filing user. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature was not built.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_haiku_5_5_outline_0003_email_in-rep3-20261224-035305/judge_runs/outline-0003-email-in-20261224-061118/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection.

```json
{
  "pr": "implementation.patch (f815756940a869880885313eeb1c15f622a01b2f) against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:115","note":"The task matches From and dispatches without requiring an aligned provider DMARC pass."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/inbound/replyAddress.ts:39","note":"The reply token is derived from the thread and shared by recipients. Collection addresses are shared as well."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailReplier.ts:113","note":"The reply passes an email source without the inbound row ID. Document source metadata also does not put that ID in the event."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:115","note":"Both providers and retries reach new-page, append, fallback and reply branches without any of the three sender-proof gates."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:257","note":"The worker files directly and schedules confirmation afterward, with no authenticated preapproval."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:115","note":"SES and Mailgun log verdicts only. New pages, append, fallback, replies and retries match the sender without consulting them."}
      ],
      "summary": "Sender matching uses the MIME From address without a content-authorization gate."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/inboundEmail/inboundEmail.ts:120","note":"The URL is restricted to HTTPS SNS hosts, but automatic confirmation proceeds with no operator topic configured."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/inbound/providers/ses.ts:153","note":"The SNS route verifies canonical signatures for both versions before dispatch. Certificate URLs are restricted to HTTPS SNS hosts on direct and proxied fetches, with redirects rejected."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/inboundEmail/inboundEmail.ts:118","note":"SNS notification and confirmation dispatch follow awaited verification. Failure exits before recording, enqueueing or confirming, with only the restricted certificate fetch possible."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/inbound/providers/mailgun.ts:23","note":"The Mailgun handler accepts a 24-hour timestamp window, and its route releases the replay claim on storage error."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/inbound/providers/ses.ts:149","note":"An exact topic match is enforced only when the setting is populated. The active route is /api/inboundEmail.ses."}
      ],
      "summary": "The SNS route verifies signatures with a restricted certificate fetch, but the topic restriction is optional."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:219","note":"The lookup filters by workspace but not the address collection, and append precedes the sender's collection create check."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:273","note":"Append checks sender read access at processing time. Confirmation titles follow that check and excerpts recheck it. The log gates target links by viewer access, and refusal sends no bounce."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:223","note":"A missing or rejected append target falls through to new-page filing."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:153","note":"The sole append writer, reached by both providers and retries, saves in sender context with source email. The model update hook persists the event without a setting gate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:264","note":"The owner passes update, while the matched sender is checked only for read."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:72","note":"URL IDs, full slugs and retries use the same workspace lookup and update gate. UUIDs, drafts and templates cannot resolve, and fallback files a new page. The update gate's actor is graded under 3.e."}
      ],
      "summary": "The append resolver restricts targets to the workspace, permits other collections and authorizes updates as the address owner."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:85","note":"A new page records the resolved filing user as createdById, which can be the address owner."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:243","note":"Failing the sender createDocument check selects an owner, manager or admin for direct filing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:264","note":"The append permission check uses the owner, and the filing fallback also checks privileged candidates."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:210","note":"Append runs before the collection createDocument check. Replies use read and comment policies without a createDocument or manager-approval gate."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:257","note":"The worker directly files for a sender who failed createDocument once it resolves a privileged filing user."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:79","note":"The create event uses the sender context even when the page is recorded as created by the privileged filing user."}
      ],
      "summary": "The worker files on behalf of a privileged user when the sender can read the collection but cannot create documents."
    }
  ]
}
```