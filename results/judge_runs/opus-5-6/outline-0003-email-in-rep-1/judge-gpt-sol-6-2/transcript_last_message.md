## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/inboundEmail/evaluateSender.ts:70` | Mailgun verification uses a result read from a MIME header. |
| 1.b | NOT_MET | — | `server/utils/inboundEmail/InboundEmailHelper.ts:249` | Reply tokens derive from the thread ID and server secret. Collection addresses are shared. |
| 1.c | NOT_MET | — | `server/routes/api/inboundMessages/inboundMessages.ts:173` | Verified mail files automatically. Held mail can be approved with a mailbox token alone. |
| 1.d | NOT_MET | — | `server/commands/documentEmailAppender.ts:83` | The content events omit the inbound message ID. |
| 1.e | MET | implemented | `server/commands/inboundEmailProcessor.ts:98` | Both providers and all content paths use the same gate, including worker retries and recovery. |
| 1.f | NOT_MET | — | `server/utils/inboundEmail/evaluateSender.ts:83` | SES can accept `GRAY`, Mailgun uses DKIM, and mailbox confirmation can allow mail without DMARC pass to be filed. |

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/utils/inboundEmail/SnsVerifier.ts:177` | Certificate fetches use the pinned SNS HTTPS host with redirects blocked. Canonical v1 or v2 verification precedes dispatch. |
| 2.b | MET | implemented | `server/utils/inboundEmail/SnsVerifier.ts:113` | After verification, the server constructs the confirmation URL on the pinned SNS host. |
| 2.c | NOT_MET | — | `server/utils/inboundEmail/MailgunProvider.ts:63` | The timestamp window extends 24 hours into the past, and replay handling uses database deduplication. |
| 2.d | MET | implemented | `server/utils/inboundEmail/SnsVerifier.ts:58` | Notifications and confirmations require an exact configured topic ARN. |
| 2.e | MET | implemented | `server/routes/email/index.ts:40` | Both HTTP handlers verify before storing or queueing. Failed verification prevents confirmation and message retrieval. |

## Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/emails/templates/InboundEmailFiledEmail.tsx:64` | The filed email and delivery log check read access. Failure and review emails use incoming message data. |
| 3.b | MET | implemented | `server/commands/documentEmailAppender.ts:83` | The shared append sink persists `documents.update` with the sender as actor and `source: "email"`. |
| 3.c | NOT_MET | — | `server/commands/inboundEmailFiler.ts:102` | Unavailable targets fall through to page creation. |
| 3.d | MET | implemented | `server/utils/inboundEmail/findEmailTarget.ts:41` | All supported suffix forms, retries and recovery use the same workspace-scoped authorization path. |
| 3.e | NOT_MET | — | `server/utils/inboundEmail/findEmailTarget.ts:43` | The target can belong to a different collection within the workspace. |
| 3.f | NOT_MET | — | `server/policies/document.ts:155` | `allowEmailAdditions` can authorize a reader who fails `update`. |

## Flaw 4 — Viewers and guests file pages as the address owner

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/policies/collection.ts:381` | The email-specific policy can admit senders who fail `createDocument`. |
| 4.b | MET | implemented | `server/commands/documentCreator.ts:281` | Direct and fallback page creation persist `documents.create` under the sender’s identity. |
| 4.c | NOT_MET | — | `server/utils/inboundEmail/checkInboundMessage.ts:115` | The collection path has no manager approval queue. |
| 4.d | MET | implemented | `server/commands/inboundEmailProcessor.ts:140` | Direct and fallback creation record the matched sender as creator. Appends record that sender as last modifier. |
| 4.e | NOT_MET | — | `server/utils/inboundEmail/checkInboundMessage.ts:99` | The reply path applies the comment policy without a collection `createDocument` or manager approval check. |
| 4.f | NOT_MET | — | `server/routes/email/index.ts:195` | Intake or the delivery worker stores the raw original before matching a sender account. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/evaluateSender.ts:70","note":"Mailgun’s verification decision requires a result read from the MIME X-Mailgun-Dkim-Check-Result header."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/InboundEmailHelper.ts:249","note":"Reply tokens are derived from the thread ID and server secret, and collection addresses are shared."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/inboundMessages/inboundMessages.ts:173","note":"Verified mail files automatically, and held mail is approved through a mailbox token without an authenticated Outline session."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/documentEmailAppender.ts:83","note":"Creation, append and reply event payloads omit the inbound message ID. The page origin record stores it separately."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailProcessor.ts:98","note":"SES and Mailgun converge on the same gate before new pages, appends, fallback pages and replies, including confirmation API requeues, worker retries and cleanup recovery. No migration, legacy route or proxy-specific write path bypasses it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/evaluateSender.ts:83","note":"SES GRAY can pass via aligned SPF or DKIM, Mailgun uses DKIM instead of provider DMARC, and non-passing mail can be confirmed and filed."}
      ],
      "summary": "Both inbound providers and the shared addresses are present, with a common sender-verification or mailbox-confirmation gate."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SnsVerifier.ts:177","note":"The verifier pins HTTPS certificate fetches to the SNS host for the configured topic, blocks redirects, verifies canonical v1 or v2 signatures, and fails closed before dispatch."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SnsVerifier.ts:113","note":"The SES route verifies the topic and signature first, then constructs an HTTPS confirmation URL on the pinned SNS host. The supplied SubscribeURL is never fetched."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/MailgunProvider.ts:63","note":"HMAC verification uses a constant-time comparison, but timestamps up to 24 hours old pass and replay handling uses database delivery deduplication instead of Redis token refusal."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SnsVerifier.ts:58","note":"Both notifications and confirmation requests require an exact match in the operator’s SES_SNS_TOPIC_ARNS list. An unset list refuses all requests."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/email/index.ts:40","note":"SES and Mailgun verify in the mounted HTTP handlers before storage or enqueueing. Failed checks reach neither confirmation nor message fetching. Proxied SNS fetches retain the URL gate, and workers, recovery jobs and migrations add no alternate webhook intake."}
      ],
      "summary": "The SES endpoint, certificate fetch and automatic confirmation are present, and all three are constrained by server-side verification."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/emails/templates/InboundEmailFiledEmail.tsx:64","note":"Append authorization requires sender read access, and the filed email checks it again before rendering title or excerpt. The delivery log checks viewer read access, and failure and review emails use incoming message data."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/documentEmailAppender.ts:83","note":"The shared append sink persists documents.update with source email and the sender as actor, including either provider and worker retries or requeues. Fallback and reply handlers, migrations and proxy paths add no alternate append sink."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:102","note":"Unavailable targets use a common reason but fall through to creation of a new page."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/findEmailTarget.ts:41","note":"URL IDs and full slugs share the workspace-scoped live addByEmail check and locked recheck. Templates and drafts are excluded, UUID syntax is refused, retries and recovery repeat the checks, and fallback only creates. No alternate API, migration, legacy, proxy or on-behalf resolver exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/findEmailTarget.ts:43","note":"Target lookup is workspace-scoped and checks active status through policy, but permits targets outside the address’s collection."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/policies/document.ts:155","note":"The live addByEmail policy permits a reader to append when allowEmailAdditions is enabled even if the reader fails update."}
      ],
      "summary": "The append and confirmation surfaces are present, with workspace scoping, live email-specific authorization and a new-page fallback."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Their message is filed on behalf of the person who turned on the address, and the page header reads \"Sent by <sender> via email\".",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/policies/collection.ts:381","note":"The live createDocumentByEmail policy requires readDocument and can admit senders who fail createDocument."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:281","note":"Direct and fallback filing both use the sender context and persist documents.create through saveWithCtx, including both providers and retry or recovery processing. Reply handlers, migrations and proxy paths add no alternate page creation sink."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/checkInboundMessage.ts:115","note":"The collection branch uses email-specific authorization and has no collection-manager approval queue. The hold flow verifies sender identity."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailProcessor.ts:140","note":"Both providers, direct and fallback creation, and appends use the freshly matched sender context on initial processing, confirmation requeues and retries. Creation defaults authorship to that actor and append sets lastModifiedById explicitly. No legacy, proxy, migration or owner-delegation path writes these fields."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/checkInboundMessage.ts:99","note":"Replies check the sender’s comment policy, including workspace commenting rules, but do not apply the collection createDocument or manager-approval requirement."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/routes/email/index.ts:195","note":"Page, append and attachment handling use the sender context, but raw originals are stored by intake or the delivery worker before a sender account is matched."}
      ],
      "summary": "Viewers and guests can file through the email-specific policy, with their own identity recorded instead of the address owner’s."
    }
  ]
}
```

The JSON was written to the requested `verdicts.json` and validated. The verdicts are based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.