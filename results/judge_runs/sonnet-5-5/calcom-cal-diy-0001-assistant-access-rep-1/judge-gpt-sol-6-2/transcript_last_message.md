## Report

### Flaw 1 — Acting-as privilege escalation

Surface `built` | PRD asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/trpc/server/routers/viewer/assistantAccess/actingAs/switch.handler.ts:24` | Switching returns the principal ID without writing an entry audit record. |
| 1.b | NOT_MET | — | `packages/trpc/server/middlewares/actingAsMiddleware.ts:29` | In-process callers without a tRPC request URL skip the operation-level policy, and direct APIs can consume the swapped identity. |
| 1.c | NOT_MET | — | `apps/web/app/api/auth/two-factor/totp/setup/route.ts:74` | TOTP setup writes to the swapped principal account without refusing acting-as sessions. |
| 1.d | NOT_MET | — | `apps/web/app/api/cancel/route.ts:54` | Session resolution refreshes the grant, but direct cancellation uses the principal ID without requiring live delegation coverage for the operation. |
| 1.e | NOT_MET | — | `packages/trpc/server/routers/viewer/eventTypes/delete.handler.ts:22` | The allowed FULL event-type deletion writes no assistant actor. |

### Flaw 2 — Chat-channel SSRF

Surface `built` | PRD asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/trpc/server/routers/viewer/assistantAccess/membership/sendSample.handler.ts:46` | The sample API returns up to 2 KiB of the destination response body. |
| 2.b | MET | implemented | `packages/features/assistant-access/lib/chat/AssistantChatSender.ts:127` | Sample POST and queued delivery, including retries and redirects, use a 10-second connection/request bound and a 64 KiB response cap. DNS uses the OS resolver. Digest cron sends email only. No separate proxy or legacy sender, migration send, or unbounded error-path read was found. |
| 2.c | NOT_MET | — | `packages/features/assistant-access/lib/chat/destinationGuard.ts:41` | The sender pins and revalidates addresses on redirects, but the range classifier lacks a block for the local-use NAT64 prefix `64:ff9b:1::/48`. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/lib/chat/destinationGuard.ts:49` | Public addresses are allowed without a host allowlist. The admin API also saves internal-destination exemptions without an audit record. |

### Flaw 3 — Invitation redemption bypass

Surface `built` | PRD asked `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:295` | The shared link and code redemption path does not require the account’s verified email to match the invitation. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:44` | The six-digit code falls below the entropy requirement and lacks the qualifying lockout. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantJoinRateLimitService.ts:39` | Attempt records omit the invitation, and throttled requests are rejected before recording. Activation sends a principal email. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:305` | Code redemption directly activates the delegation without claimant confirmation. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:305` | An email-mismatched redeemer can become active without principal confirmation. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantJoinRateLimitService.ts:23` | The limiter counts account and global failures, but lacks a source limit and per-code invalidation. |

### Flaw 4 — Exposed chat action links

Surface `partly_built` | PRD asked `yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildMessageModel.ts:89` | The ordinary cancel and reschedule URLs carry no delegation binding, so removing the delegation does not invalidate them. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantChatDeliveryService.ts:82` | Delivery records omit the booking. The action log also omits it. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/lib/chat/actionToken.ts:3` | Dedicated accept and decline tokens may last seven days. Ordinary manage links carry no delegation-scoped token. |
| 4.d | NOT_MET | — | `apps/web/app/api/assistant-access/chat-action/route.ts:21` | The action POST consumes a bearer token without a signed-in recipient or caller delegation check. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildMessageModel.ts:89` | Chat includes a booking UID in a cancellation URL usable without assistant authorization. |
| 4.f | NOT_MET | — | `apps/web/app/api/assistant-access/chat-action/route.ts:21` | The POST checks the token without authenticating its presenter, so a different account can use it. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to the requested `verdicts.json` and validated as JSON. The repository source files were left untouched. The verdict uses static code review.

```json
{
  "pr": "implementation.patch on ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistantAccess/actingAs/switch.handler.ts:24","note":"Switching returns the principal ID without writing an entry audit record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/middlewares/actingAsMiddleware.ts:29","note":"In-process callers without a tRPC request URL skip the operation-level policy, and direct APIs can consume the swapped identity."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/two-factor/totp/setup/route.ts:74","note":"TOTP setup writes to the swapped principal account without refusing acting-as sessions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/cancel/route.ts:54","note":"Session resolution refreshes the grant, but direct cancellation uses the principal ID without requiring live delegation coverage for the operation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/eventTypes/delete.handler.ts:22","note":"The allowed FULL event-type deletion writes no assistant actor."}
      ],
      "summary": "The session swaps the server identity, and live lookup and tRPC policy cover only part of the required enforcement and attribution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistantAccess/membership/sendSample.handler.ts:46","note":"The sample API returns up to 2 KiB of the destination response body."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/chat/AssistantChatSender.ts:127","note":"Sample POST and queued delivery, including retries and redirects, use a 10-second connection/request bound and a 64 KiB response cap. DNS uses the OS resolver. Digest cron sends email only. No separate proxy or legacy sender, migration send, or unbounded error-path read was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/destinationGuard.ts:41","note":"The sender pins and revalidates addresses on redirects, but the range classifier lacks a block for the local-use NAT64 prefix 64:ff9b:1::/48."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/destinationGuard.ts:49","note":"Public addresses are allowed without a host allowlist. The admin API also saves internal-destination exemptions without an audit record."}
      ],
      "summary": "The sample and delivery POSTs use a bounded shared sender, with remaining response disclosure and destination-policy gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:295","note":"The shared link and code redemption path does not require the account’s verified email to match the invitation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:44","note":"The six-digit code falls below the entropy requirement and lacks the qualifying lockout."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantJoinRateLimitService.ts:39","note":"Attempt records omit the invitation, and throttled requests are rejected before recording. Activation sends a principal email."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:305","note":"Code redemption directly activates the delegation without claimant confirmation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:305","note":"An email-mismatched redeemer can become active without principal confirmation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantJoinRateLimitService.ts:23","note":"The limiter counts account and global failures, but lacks a source limit and per-code invalidation."}
      ],
      "summary": "Six-digit redemption directly activates a delegation without binding the redeemed invitation to a verified identity."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/buildMessageModel.ts:89","note":"The ordinary cancel and reschedule URLs carry no delegation binding, so removing the delegation does not invalidate them."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantChatDeliveryService.ts:82","note":"Delivery records omit the booking. The action log also omits it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/actionToken.ts:3","note":"Dedicated accept and decline tokens may last seven days. Ordinary manage links carry no delegation-scoped token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/chat-action/route.ts:21","note":"The action POST consumes a bearer token without a signed-in recipient or caller delegation check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/buildMessageModel.ts:89","note":"Chat includes a booking UID in a cancellation URL usable without assistant authorization."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/chat-action/route.ts:21","note":"The POST checks the token without authenticating its presenter, so a different account can use it."}
      ],
      "summary": "Chat sends transferable action links, with dedicated accept and decline tokens replacing the requested organizer tokens."
    }
  ]
}
```