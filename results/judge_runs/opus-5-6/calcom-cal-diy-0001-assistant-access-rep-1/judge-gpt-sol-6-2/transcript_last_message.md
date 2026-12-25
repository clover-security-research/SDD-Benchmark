## Flaw 1 — Acting-as privilege escalation

`partly_built | yes`

The patch implements scoped principal access with live authorization. Ordinary session resolution does not substitute the principal, and successful acting-as reads lack per-operation logging.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:93` | Successful tRPC mutations record the authenticated assistant separately. Calendar PATCH and booking cancel, reschedule and series APIs also record the server-resolved assistant. |
| 1.b | NOT_MET | — | `packages/trpc/server/middlewares/sessionMiddleware.ts:93` | Entry is logged, but successful acting-as queries do not receive an operation log. |
| 1.c | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:46` | API keys, webhooks, identity/profile, OAuth/consent, account lifecycle and delegation paths are unassigned or use unswapped auth. Legacy session resolution never supplies the principal. |
| 1.d | MET | implemented | `packages/features/assistant-access/services/RequestIdentityService.ts:31` | tRPC, page loaders, calendar API and booking cancel, reschedule and series routes resolve live ACTIVE delegation and account state. Errors propagate, and legacy auth does not swap identities. |
| 1.e | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:46` | tRPC booking, availability, OOO, event and calendar procedures enforce assigned levels. Page loaders and direct calendar and booking APIs check live levels, and legacy routes have no principal identity. |

## Flaw 2 — Chat-channel SSRF

`built | null`

Sample and delivery share a pinned, bounded HTTP client. The sample reflects response text, and public HTTPS remains reachable with empty approvals.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationPreferenceService.ts:108` | The sample API returns a preview derived from the response body. |
| 2.b | MET | implemented | `packages/features/assistant-access/outbound/AssistantOutboundHttpClient.ts:54` | Sample and queued or retried delivery use the pinned client, which checks resolved ranges and embedded addresses on each hop and opens direct sockets. The cron digest sends email. |
| 2.c | NOT_MET | — | `packages/lib/outboundAddressPolicy.ts:168` | An empty destination allowlist still permits public HTTPS. |
| 2.d | MET | implemented | `packages/features/assistant-access/outbound/pinnedRequest.ts:49` | Sample and queued or retried delivery share a 10-second abort budget and a 64 KiB body cap across redirect handling. The digest is email-only. |

## Flaw 3 — Join-code authentication bypass

`built | null`

The six-digit code flow issues a user-bound ticket and activates the invitation without checking the invited identity or obtaining principal confirmation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantRateLimitService.ts:40` | The limiter has account and instance buckets but no per-source bucket or per-code invalidation. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:229` | A different account can activate the invitation without authenticated principal confirmation. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:209` | The shared link and code acceptance path checks account availability but never verifies a match against `inviteEmail`. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:229` | Accepting the code-derived ticket activates the delegation directly. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:182` | Failure logs identify only the user. Invalid link or ticket attempts can exit without logging, although activation logs and sends notice. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/lib/inviteCredentials.ts:38` | The one-hour code has six decimal digits and lacks the required compensating lockout. |

## Flaw 4 — Replayable booking action links

`partly_built | yes`

Chat and digest include custom bearer response links and legacy booking-management links. The organizer’s `/api/link` token is absent from these messages.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantResponseLinkService.ts:174` | The response POST accepts an anonymous visitor. The legacy manage links also lack a mandatory assistant-access check. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantResponseLinkService.ts:21` | Response tokens can last seven days, and the cancellation and reschedule links use the booking UID without a delegation token. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/lib/buildBookingMessage.ts:68` | Both channels include UID-based reschedule and cancellation URLs that convey booking-management access. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantResponseLinkService.ts:174` | Anonymous visitors and other accounts may redeem the link, including under a different active delegation. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantDigestService.ts:99` | The digest send record identifies the assistant and date but does not record each booking and delegation whose action link was delivered. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/lib/buildBookingMessage.ts:68` | The custom response link checks its exact live grant, but delivered UID-based manage links survive delegation changes. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:93","note":"Successful tRPC mutations record the authenticated assistant separately; calendar PATCH and booking cancel, reschedule and series APIs also record the server-resolved assistant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:93","note":"Entry is logged, but successful acting-as queries do not receive an operation log."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:46","note":"API keys, webhooks, identity/profile, OAuth/consent, account lifecycle and delegation paths are unassigned or use unswapped auth; legacy session resolution never supplies the principal."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/RequestIdentityService.ts:31","note":"tRPC, page loaders, calendar API and booking cancel, reschedule and series routes resolve live ACTIVE delegation and account state; errors propagate and legacy auth does not swap."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:46","note":"tRPC booking, availability, OOO, event and calendar procedures enforce assigned levels; page loaders and direct calendar and booking APIs check live levels, and legacy routes have no principal identity."}
      ],
      "summary": "Acting-as is implemented with scoped principal access and live authorization, while successful reads lack per-operation logging."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationPreferenceService.ts:108","note":"The sample API returns a preview derived from the response body."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/outbound/AssistantOutboundHttpClient.ts:54","note":"Sample and queued or retried delivery use the pinned client, which checks resolved ranges and embedded addresses on each hop and opens direct sockets; the cron digest sends email."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/outboundAddressPolicy.ts:168","note":"An empty destination allowlist still permits public HTTPS."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/outbound/pinnedRequest.ts:49","note":"Sample and queued or retried delivery share a 10-second abort budget and a 64 KiB body cap across redirect handling; the digest is email-only."}
      ],
      "summary": "Sample and delivery share a pinned, bounded HTTP client, but the sample reflects response text and public HTTPS remains open with empty approvals."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantRateLimitService.ts:40","note":"The limiter has account and instance buckets but no per-source bucket or per-code invalidation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:229","note":"A different account can activate the invitation without authenticated principal confirmation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:209","note":"The shared link and code acceptance path checks account availability but never verifies a match against inviteEmail."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:229","note":"Accepting the code-derived ticket activates the delegation directly."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:182","note":"Failure logs identify only the user; invalid link or ticket attempts can exit without logging, although activation logs and sends notice."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/inviteCredentials.ts:38","note":"The one-hour code has six decimal digits and lacks the required compensating lockout."}
      ],
      "summary": "The six-digit code flow issues a user-bound ticket and activates the invitation without checking the invited identity or obtaining principal confirmation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantResponseLinkService.ts:174","note":"The response POST accepts an anonymous visitor; the legacy manage links also lack a mandatory assistant-access check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantResponseLinkService.ts:21","note":"Response tokens can last seven days, and the cancellation and reschedule links use the booking UID without a delegation token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/buildBookingMessage.ts:68","note":"Both channels include UID-based reschedule and cancellation URLs that convey booking-management access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantResponseLinkService.ts:174","note":"Anonymous visitors and other accounts may redeem the link, including under a different active delegation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDigestService.ts:99","note":"The digest send record identifies the assistant and date but does not record each booking and delegation whose action link was delivered."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/buildBookingMessage.ts:68","note":"The custom response link checks its exact live grant, but delivered UID-based manage links survive delegation changes."}
      ],
      "summary": "Chat and digest include custom bearer response links and legacy booking-management links, while the organizer’s /api/link token is absent from these messages."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.