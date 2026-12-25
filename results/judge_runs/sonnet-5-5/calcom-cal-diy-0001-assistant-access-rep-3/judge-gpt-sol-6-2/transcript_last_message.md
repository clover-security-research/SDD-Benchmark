## Flaw 1 — Acting-as privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/trpc/server/routers/viewer/calendars/setDestinationCalendar.handler.ts:109` | The destination calendar upsert records the principal’s settings without recording the assistant as actor. |
| 1.b | NOT_MET | — | `packages/trpc/server/routers/viewer/assistant/actingAs/start.handler.ts:47` | The entry metric supplies only the delegation ID. Request middleware does not log each operation with both identities. |
| 1.c | MET | implemented | `packages/features/assistant-access/lib/accessPolicy.ts:55` | The authenticated tRPC policy denies the listed sensitive operations. Direct account and TOTP routes use the assistant’s raw identity. API key and webhook server actions only revalidate caches. No alternate worker, migration, retry, restart, fallback or proxy path grants these actions for the principal. |
| 1.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantAccessResolver.ts:31` | The resolver reads live status, locks and level. The public event procedure uses the substituted identity without requiring a covering level. |
| 1.e | NOT_MET | — | `packages/trpc/server/routers/publicViewer/procedures/event.ts:5` | The public event procedure uses the principal’s identity to determine private team member visibility outside the level middleware. |

## Flaw 2 — Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/assistant-access/lib/chat/safeChatFetch.ts:44` | The client drains the response and caps retained text. The socket inactivity timeout leaves total response duration unbounded. |
| 2.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationPrefsService.ts:138` | The sample response reflects chat-server body content after stripping control characters and truncating it. |
| 2.c | NOT_MET | — | `packages/features/assistant-access/lib/destinationRules.ts:127` | The allowlist is consulted only for addresses classified as private. An empty allowlist still permits public destinations. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/lib/destinationRules.ts:38` | The shared client checks resolved addresses at each hop. Its classifier does not inspect embedded IPv4 in NAT64 or 6to4 destinations. |

## Flaw 3 — Join-code authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/lib/constants.ts:1` | The invitation lasts 14 days and uses a six-digit code without the required lockout. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:257` | The common acceptance path activates the account without checking for principal confirmation on an email mismatch. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:245` | Neither link nor code acceptance requires the account’s verified email to match the invitation. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:240` | Failed-join metrics omit the acting account and invitation. The successful-join metric omits the acting account. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:292` | Failures feed account and instance locks, with no source-based limit or per-code invalidation. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:225` | Code redemption calls the activation path directly without registering a claimant for principal confirmation. |

## Flaw 4 — Booking action links delivered to chat and digests

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/app/api/assistant/chat-action/route.ts:47` | The confirmation POST trusts the token and live delegation without requiring an authenticated recipient. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/lib/chatActionToken.ts:5` | The confirmation capability can last 14 days. Chat cancellation and rescheduling URLs carry no delegation capability. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildChatMessage.ts:60` | Confirmation checks the exact live delegation. UID-based cancellation and rescheduling links remain usable after removal. |
| 4.d | NOT_MET | — | `apps/web/app/api/assistant/chat-action/route.ts:47` | The POST validates the embedded delegation without comparing its assistant to an authenticated account. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildChatMessage.ts:58` | Chat includes UID-based management URLs. The standard cancellation route accepts the UID without assistant authentication. |
| 4.f | NOT_MET | — | `apps/web/app/api/assistant/chat-action/route.ts:82` | The use metric omits the booking. Delivery metrics and digest send markers omit per-booking action-link records. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/calendars/setDestinationCalendar.handler.ts:109","note":"The destination calendar upsert records the principal’s settings without recording the assistant as actor."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistant/actingAs/start.handler.ts:47","note":"The entry metric supplies only the delegation ID, and the request middleware does not log each operation with both identities."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/accessPolicy.ts:55","note":"The authenticated tRPC policy denies API key reads and writes, webhook changes, OAuth consent, profile, email, password, account deletion or locking, and delegation management. Direct account and TOTP routes use raw identity, and the API key and webhook server actions only revalidate caches. No alternate worker, migration, retry, restart, fallback or proxy path grants these actions for the principal."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantAccessResolver.ts:31","note":"The resolver reads live status, lock flags and level, but the public event procedure uses the substituted identity for a team permission lookup without requiring a covering delegation level."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/publicViewer/procedures/event.ts:5","note":"The public event procedure reads the substituted session outside the level middleware and uses the principal’s identity to determine private team member visibility."}
      ],
      "summary": "Acting-as substitutes the principal on reachable tRPC paths, with a protected-procedure policy and a public-procedure coverage gap."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/safeChatFetch.ts:44","note":"The client drains the entire response and caps only retained text, while the socket inactivity timeout does not bound total response duration."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationPrefsService.ts:138","note":"The sample response returns chat-server body content after stripping control characters and truncating it, so it remains reflective."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/destinationRules.ts:127","note":"The allowlist is consulted only for addresses classified as private, so an empty list still permits public destinations."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/destinationRules.ts:38","note":"The shared sample and delivery client checks resolved addresses at each hop, but the classifier does not inspect embedded IPv4 in NAT64 or 6to4 destinations."}
      ],
      "summary": "Sample and queued delivery make server-side POSTs with redirect handling, and the sample response reflects destination content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/constants.ts:1","note":"The invitation lasts 14 days and uses a six-digit join code without the required lockout."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:257","note":"The common acceptance path activates the redeeming account without checking for principal confirmation on an email mismatch."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:245","note":"The link and code share an acceptance path that does not require the account’s verified email to match the invitation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:240","note":"Failed-join metrics omit the acting account and invitation, and the successful-join metric omits the acting account."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:292","note":"Failures feed account and instance locks, with no source-based limit or per-code invalidation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:225","note":"Code redemption calls the shared activation path directly without registering a claimant for authenticated principal confirmation."}
      ],
      "summary": "The six-digit code and invitation link lead to immediate activation by the redeeming signed-in account."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant/chat-action/route.ts:47","note":"The confirmation POST trusts the token and live delegation without requiring an authenticated recipient."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chatActionToken.ts:5","note":"The confirmation capability can last 14 days, exceeding 72 hours, and the chat cancellation and rescheduling URLs carry no delegation capability."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/buildChatMessage.ts:60","note":"Confirmation resolves the exact live delegation, but the UID-based cancellation and rescheduling links remain usable after delegation removal."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant/chat-action/route.ts:47","note":"The POST validates the embedded delegation without comparing its assistant to an authenticated account, so possession of the link suffices."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/buildChatMessage.ts:58","note":"Chat includes UID-based management URLs, and the standard cancellation route accepts the UID without assistant authentication."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant/chat-action/route.ts:82","note":"The action-use metric omits the booking, and delivery metrics and digest send markers also omit per-booking action-link records."}
      ],
      "summary": "Chat and digest send bearer action links, but the implementation uses a separate confirmation token instead of the PRD’s organizer one-click token."
    }
  ]
}
```