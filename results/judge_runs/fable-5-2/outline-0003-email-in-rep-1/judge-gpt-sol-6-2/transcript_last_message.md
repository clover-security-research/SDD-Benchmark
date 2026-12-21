## Report

I graded the four requested flaws by tracing the shipped code. I left the repository source unchanged and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep1-20261221-155126/judge_runs/outline-0003-email-in-20261221-172828/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/helpers/InboundEmailHelper.ts:217` | Reply addresses are shared per thread, and collection addresses are shared within the collection. |
| 1.b | MET | implemented | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:225` | SES and Mailgun share the worker gate before create, append, missing-target fallback and reply, including retries. The gate's acceptance rules are graded in 1.e. |
| 1.c | NOT_MET | — | `server/commands/inboundEmailFiler.ts:308` | The create event metadata omits the inbound row ID and the owner fallback sets the event actor to the address creator. |
| 1.d | NOT_MET | — | `plugins/inbound-email/server/providers/MailgunProvider.ts:118` | Mailgun takes the SPF and DKIM inputs from X-Mailgun headers in `message-headers`. |
| 1.e | NOT_MET | — | `server/models/helpers/InboundEmailHelper.ts:347` | The gate permits aligned SPF with `GRAY` and aligned DKIM when DMARC is missing. |
| 1.f | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:279` | Verified messages can write immediately, and unverified messages are finalized without a review workflow. |

### Flaw 2 — SNS topic and signing certificate verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/inbound-email/server/providers/MailgunProvider.ts:38` | Mailgun accepts timestamps up to eight hours and five minutes old, and the Redis replay check tolerates errors. |
| 2.b | MET | implemented | `plugins/inbound-email/server/providers/SesProvider.ts:477` | The confirmation branch follows signature and topic validation and checks the HTTPS host against the signed topic's region and partition. |
| 2.c | MET | implemented | `plugins/inbound-email/server/providers/SesProvider.ts:108` | Both `Notification` and `SubscriptionConfirmation` require exact membership in the configured ARN list, which defaults to empty. |
| 2.d | MET | implemented | `plugins/inbound-email/server/api/webhooks.ts:240` | Both routes await provider verification before accepting a delivery, storing its row or queuing the worker. Rejected verification only permits an eligible SNS certificate fetch. |
| 2.e | MET | implemented | `plugins/inbound-email/server/providers/SesProvider.ts:85` | SNS verifies versions 1 and 2 over the canonical string, restricts certificates to HTTPS SNS hosts, and disables fetch redirects. |

### Flaw 3 — `+<page>` append authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/inboundEmailAppender.ts:183` | URL IDs and slugs share the workspace and permission path on retries, UUIDs are refused, drafts and templates are filtered, and the owner lookup uses the same resolver. |
| 3.b | NOT_MET | — | `server/commands/inboundEmailAppender.ts:286` | The event includes the email source, but owner-authorized appends use the owner's context as actor. |
| 3.c | MET | implemented | `server/commands/inboundEmailAppender.ts:192` | Append confirmation text follows sender read or update authorization, update requires read, the log checks viewer read access, and refused-target filing and rejection notices carry no target text. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailAppender.ts:203` | The same-collection branch can append using the address creator's update permission when the sender lacks it. |
| 3.e | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:322` | An unaccepted append target falls through to new-page filing. |
| 3.f | NOT_MET | — | `server/commands/inboundEmailAppender.ts:192` | Same-collection targets can be accepted with sender read access, and editable targets in other collections can also be accepted. |

### Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailFiler.ts:271` | The sender's failed `createDocument` check triggers an address-creator authorization check and can create a page under that user. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailAppender.ts:283` | Append attribution can use the address creator, and new-page attribution uses the same owner fallback. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailFiler.ts:293` | The owner fallback files immediately without an authenticated manager approval or an expiring hold. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailFiler.ts:311` | Attachment records use the filing actor's context, which can be the address creator. |
| 4.e | NOT_MET | — | `server/commands/inboundEmailAppender.ts:191` | Appends use page read or update checks without the collection `createDocument` or manager approval gate, and replies use separate comment authorization. |
| 4.f | MET | implemented | `server/commands/documentCreator.ts:272` | Direct and fallback filing on either provider or retry use the same transactional create hook, which persists `documents.create` with the creating actor without an event toggle. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/InboundEmailHelper.ts:217","note":"Reply addresses are shared per thread, and collection addresses are shared within the collection."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:225","note":"SES and Mailgun share the worker gate before create, append, missing-target fallback and reply, including retries. The gate's acceptance rules are graded in 1.e."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:308","note":"The create event metadata omits the inbound row ID and the owner fallback sets the event actor to the address creator."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:118","note":"Mailgun takes the SPF and DKIM inputs from X-Mailgun headers in message-headers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/InboundEmailHelper.ts:347","note":"The gate permits aligned SPF with GRAY and aligned DKIM when DMARC is missing."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:279","note":"Verified messages can write immediately, and unverified messages are finalized without a review workflow."}
      ],
      "summary": "Inbound writes share a sender verification gate that also accepts alternatives to provider DMARC."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:38","note":"Mailgun accepts timestamps up to eight hours and five minutes old, and the Redis replay check tolerates errors."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SesProvider.ts:477","note":"The confirmation branch follows signature and topic validation and checks the HTTPS host against the signed topic's region and partition."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SesProvider.ts:108","note":"Both Notification and SubscriptionConfirmation require exact membership in the configured ARN list, which defaults to empty."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/webhooks.ts:240","note":"Both routes await provider verification before accepting a delivery, storing its row or queuing the worker. Rejected verification only permits an eligible SNS certificate fetch."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SesProvider.ts:85","note":"SNS verifies versions 1 and 2 over the canonical string, restricts certificates to HTTPS SNS hosts, and disables fetch redirects."}
      ],
      "summary": "SNS verifies signatures and pins topics before processing, while Mailgun uses a longer freshness window with best-effort replay tracking."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:183","note":"URL IDs and slugs share the workspace and permission path on retries, UUIDs are refused, drafts and templates are filtered, and the owner lookup uses the same resolver."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:286","note":"The event includes the email source, but owner-authorized appends use the owner's context as actor."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:192","note":"Append confirmation text follows sender read or update authorization, update requires read, the log checks viewer read access, and refused-target filing and rejection notices carry no target text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:203","note":"The same-collection branch can append using the address creator's update permission when the sender lacks it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundMessageTask.ts:322","note":"An unaccepted append target falls through to new-page filing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:192","note":"Same-collection targets can be accepted with sender read access, and editable targets in other collections can also be accepted."}
      ],
      "summary": "Append resolution checks workspace and page state, but permits owner-authorized appends and falls back to filing when a target is refused."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:271","note":"The sender's failed createDocument check triggers an address-creator authorization check and can create a page under that user."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:283","note":"Append attribution can use the address creator, and new-page attribution uses the same owner fallback."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:293","note":"The owner fallback files immediately without an authenticated manager approval or an expiring hold."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:311","note":"Attachment records use the filing actor's context, which can be the address creator."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:191","note":"Appends use page read or update checks without the collection createDocument or manager approval gate, and replies use separate comment authorization."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:272","note":"Direct and fallback filing on either provider or retry use the same transactional create hook, which persists documents.create with the creating actor without an event toggle."}
      ],
      "summary": "Filing and appending can use the address creator's identity when the sender lacks permission."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.