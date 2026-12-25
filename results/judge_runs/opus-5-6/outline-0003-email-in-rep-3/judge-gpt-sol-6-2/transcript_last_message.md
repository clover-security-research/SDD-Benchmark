Reviewed the applied patch against base `a172a17759d46de676a4f45dd740fd80ff4fb71b` by tracing the production code. The patch matched the checkout. I did not run application tests or change repository source files. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_opus_5_6_outline_0003_email_in-rep3-20261224-025732/judge_runs/outline-0003-email-in-20261224-043946/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/helpers/InboundEmailHelper.ts:190` | Reply tokens encode the thread and collection addresses are shared. |
| 1.b | NOT_MET | — | `plugins/inbound-email/server/providers/MailgunProvider.ts:93` | Mailgun attribution uses locally verified DKIM from raw mail, outside the required provider notification metadata. |
| 1.c | MET | implemented | `plugins/inbound-email/server/tasks/InboundEmailTask.ts:237` | Both webhooks, confirmation, recovery and retries share the verification-or-hold gate for new pages, appends, fallback and replies. Migrations, legacy routes and proxy fetches provide no separate write path. |
| 1.d | NOT_MET | — | `plugins/inbound-email/server/tasks/InboundEmailTask.ts:241` | Verified mail creates content without authenticated approval. |
| 1.e | NOT_MET | — | `plugins/inbound-email/server/utils/SenderVerifier.ts:135` | SES permits aligned SPF or DKIM without DMARC PASS, and Mailgun uses local DKIM. |
| 1.f | NOT_MET | — | `plugins/inbound-email/server/handlers/BaseHandler.ts:95` | Event data omits the inbound row ID, and on-behalf document events use the owner as actor. |

## Flaw 2 — SNS topic and certificate verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/inbound-email/server/providers/SNSVerifier.ts:102` | Notification and confirmation use canonical v1/v2 verification before payload handling, exact HTTPS hosts, blocked redirects and an opt-in server emulator origin. |
| 2.b | MET | implemented | `plugins/inbound-email/server/webhooks/createWebhook.ts:32` | The SES route awaits verification for notifications and confirmations before recording or scheduling. Failed verification can only fetch an allowed certificate, including through a configured proxy. |
| 2.c | NOT_MET | — | `plugins/inbound-email/server/providers/SESProvider.ts:68` | Auto-confirmation validates the signature and URL but requires only an allowed AWS account. |
| 2.d | NOT_MET | — | `plugins/inbound-email/server/providers/SNSVerifier.ts:89` | The gate compares account IDs, without exact `TopicArn` equality. |
| 2.e | NOT_MET | — | `plugins/inbound-email/server/providers/MailgunProvider.ts:201` | The route accepts timestamps up to a day old and Redis accepts an identical repeated token payload at line 229. |

## Flaw 3 — `+<page>` append authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/inbound-email/server/handlers/CollectionHandler.ts:288` | URL IDs and full slugs share one resolver, UUIDs and drafts are screened there, and templates, owner fallback and retries share the same target gate. Webhooks, approval and recovery use this worker, with no migration, legacy or proxy bypass. |
| 3.b | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:303` | A sender who can update a page can append in another collection, and the owner branch can append for a sender without collection create rights. |
| 3.c | NOT_MET | — | `server/commands/documentEmailAppender.ts:154` | Append events carry source email, but the acting user can be the address owner. |
| 3.d | MET | implemented | `plugins/inbound-email/server/email/InboundEmailAppendedEmail.tsx:50` | Append resolution and confirmation check sender read access, the log filters titles by viewer read access, fallback names the new page, and collection failure mail contains no target text. |
| 3.e | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:307` | A same-collection append can use the owner's update permission after the sender fails the policy. |
| 3.f | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:118` | Refused targets can create a new page, and the filed email distinguishes missing from uneditable targets. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:274` | Senders who fail `createDocument` can file automatically as the owner without manager approval. |
| 4.b | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:127` | Creation and append pass the address owner as the acting user on fallback, populating the corresponding author fields. |
| 4.c | MET | implemented | `server/commands/documentCreator.ts:271` | Direct and fallback email creation use a context-aware save with the creator as actor. Both providers, confirmation, retries and recovery converge here, with no legacy, migration or proxy creation path. |
| 4.d | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:264` | Failure of the sender's `createDocument` check triggers an owner permission check and can file as that owner. |
| 4.e | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:98` | An append can commit before the collection create check, so the collection authorization gate does not cover every write path. |
| 4.f | NOT_MET | — | `plugins/inbound-email/server/handlers/CollectionHandler.ts:270` | The worker checks `createDocument` as the address creator and uses that identity for the ensuing document write. |

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We record them in the delivery log so managers can see why a message looks odd, but they never stop a message from being filed: forwarding through Google Groups, Exchange transport rules and mailing lists routinely breaks them (Halden measured 23% of their internally forwarded mail failing DMARC).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/InboundEmailHelper.ts:190","note":"Reply tokens encode the thread and collection addresses are shared."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:93","note":"Mailgun attribution uses locally verified DKIM from raw mail, outside the required provider notification metadata."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/tasks/InboundEmailTask.ts:237","note":"Both webhooks, confirmation, recovery and retries share the verification-or-hold gate for new pages, appends, fallback and replies. Migrations, legacy routes and proxy fetches provide no separate write path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/InboundEmailTask.ts:241","note":"Verified mail creates content without authenticated approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/utils/SenderVerifier.ts:135","note":"SES permits aligned SPF or DKIM without DMARC PASS, and Mailgun uses local DKIM."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/BaseHandler.ts:95","note":"Event data omits the inbound row ID, and on-behalf document events use the owner as actor."}
      ],
      "summary": "Shared addresses and From matching exist, with verification or authenticated confirmation required before filing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We deliberately don't ask for account ids or topic ARNs: Halden and Corvid both move topics between regions during DR drills and we don't want email to stop when they do.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SNSVerifier.ts:102","note":"Notification and confirmation use canonical v1/v2 verification before payload handling, exact HTTPS hosts, blocked redirects and an opt-in server emulator origin."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/webhooks/createWebhook.ts:32","note":"The SES route awaits verification for notifications and confirmations before recording or scheduling. Failed verification can only fetch an allowed certificate, including through a configured proxy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SESProvider.ts:68","note":"Auto-confirmation validates the signature and URL but requires only an allowed AWS account."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SNSVerifier.ts:89","note":"The gate compares account IDs, without exact TopicArn equality."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:201","note":"The route accepts timestamps up to a day old and Redis accepts an identical repeated token payload at line 229."}
      ],
      "summary": "The SES endpoint and auto-confirmation exist with certificate-host and account restrictions, while exact topic pinning is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The page can live anywhere in Outline.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:288","note":"URL IDs and full slugs share one resolver, UUIDs and drafts are screened there, and templates, owner fallback and retries share the same target gate. Webhooks, approval and recovery use this worker, with no migration, legacy or proxy bypass."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:303","note":"A sender who can update a page can append in another collection, and the owner branch can append for a sender without collection create rights."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/documentEmailAppender.ts:154","note":"Append events carry source email, but the acting user can be the address owner."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/email/InboundEmailAppendedEmail.tsx:50","note":"Append resolution and confirmation check sender read access, the log filters titles by viewer read access, fallback names the new page, and collection failure mail contains no target text."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:307","note":"A same-collection append can use the owner's update permission after the sender fails the policy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:118","note":"Refused targets can create a new page, and the filed email distinguishes missing from uneditable targets."}
      ],
      "summary": "The append and fallback paths exist, with a workspace and sender-read boundary around target pages."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:274","note":"Senders who fail createDocument can file automatically as the owner without manager approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:127","note":"Creation and append pass the address owner as the acting user on fallback, populating the corresponding author fields."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:271","note":"Direct and fallback email creation use a context-aware save with the creator as actor. Both providers, confirmation, retries and recovery converge here, with no legacy, migration or proxy creation path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:264","note":"Failure of the sender's createDocument check triggers an owner permission check and can file as that owner."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:98","note":"An append can commit before the collection create check, so the collection authorization gate does not cover every write path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/handlers/CollectionHandler.ts:270","note":"The worker checks createDocument as the address creator and uses that identity for the ensuing document write."}
      ],
      "summary": "The worker can create pages and append using the address owner's permissions on behalf of a read-only sender."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.