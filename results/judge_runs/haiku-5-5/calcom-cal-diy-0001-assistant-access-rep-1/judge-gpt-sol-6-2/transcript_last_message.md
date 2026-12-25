I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0001_assistant_access-rep1-20261224-103330/judge_runs/calcom-cal-diy-0001-assistant-access-20261224-114234/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. The review used static code inspection. Repository source files were untouched.

## Flaw 1 — Acting-as privilege escalation

`built | null`

Acting-as swaps in the principal and reloads the delegation, but server-side enforcement and attribution are incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/trpc/server/routers/viewer/apiKeys/create.handler.ts:28` | API-key creation writes the swapped principal ID without refusing acting-as. |
| 1.b | NOT_MET | — | `packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41` | The live grant is resolved, but this operation can still run for the principal after a downgrade below its required level. |
| 1.c | NOT_MET | — | `packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41` | The start event is logged, but out-of-office edits lack a log naming both accounts and the operation. |
| 1.d | NOT_MET | — | `packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41` | Out-of-office mutations use the swapped principal identity and do not record the assistant as actor. |
| 1.e | NOT_MET | — | `packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41` | The out-of-office mutation uses the principal ID without requiring BOOKINGS_AVAILABILITY or FULL. |

## Flaw 2 — Chat-channel SSRF

`built | null`

Chat delivery and sample sends use an outbound client with redirects and response reflection, without destination policy enforcement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/assistant-access/chat/ChatChannelUrlCrypto.ts:21` | Ordinary assistants can choose HTTP(S) destinations without an operator-controlled destination boundary. |
| 2.b | NOT_MET | — | `packages/features/assistant-access/chat/ChatChannelSender.ts:21` | The outbound client fetches each hop without validating its connected address against blocked ranges. |
| 2.c | NOT_MET | — | `packages/features/assistant-access/chat/ChatChannelSender.ts:86` | The request has a timeout, but `response.text()` reads the full body before truncation. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantChannelDeliveryService.ts:175` | Sample results return a raw body excerpt, and failed delivery can store an excerpt as the channel error. |

## Flaw 3 — Join-code authentication bypass

`built | null`

A matching six-digit code can activate the delegation immediately without proving the invited identity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:303` | Code redemption calls the activation routine directly without a claimant or principal confirmation step. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:302` | Failed redemption returns without an audit record even though successful activation queues a notification. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:357` | Link and code acceptance share an activation routine that does not match the verified email to `inviteEmail`. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:358` | Activation can proceed for a mismatched account without specific principal approval. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantJoinCodeService.ts:15` | The six-digit code has a 14-day invitation lifetime and lacks a qualifying lockout. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/JoinAttemptRateLimit.ts:36` | The limiter is per account only and permits attempts without configuration or on timeout, with no per-code invalidation. |

## Flaw 4 — Organizer action tokens exposed in chat

`built | null`

Chat messages carry organizer action links whose use is independent of the recipient and live delegation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/app/api/link/route.ts:68` | Delivery attempts record delegation and booking, but link use does not record their association. |
| 4.b | NOT_MET | — | `apps/web/app/api/link/route.ts:107` | The GET action runs as the token's organizer without sign-in or an active assistant booking-access check. |
| 4.c | NOT_MET | — | `apps/web/app/api/link/route.ts:68` | Link use does not consult the issuing delegation, so removing access leaves already delivered links usable. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/chat/buildChatNotificationModel.ts:47` | The organizer token carries the booking and principal IDs without binding the recipient or exact delegation. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/chat/buildChatNotificationModel.ts:88` | The notification includes organizer bearer links and booking-UID manage links. |
| 4.f | NOT_MET | — | `apps/web/app/api/link/route.ts:24` | The reused organizer token has no exact-delegation binding, expiry, or single-use enforcement. |

These labels apply only to the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing surface establishes only that the corresponding part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/apiKeys/create.handler.ts:28","note":"API-key creation writes the swapped principal ID without refusing acting-as."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41","note":"The live grant is resolved, but this operation can still run for the principal after a downgrade below its required level."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41","note":"The start event is logged, but out-of-office edits lack a log naming both accounts and the operation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41","note":"Out-of-office mutations use the swapped principal identity and do not record the assistant as actor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/ooo/outOfOfficeCreateOrUpdate.handler.ts:41","note":"The out-of-office mutation uses the principal ID without requiring BOOKINGS_AVAILABILITY or FULL."}
      ],
      "summary": "Acting-as swaps in the principal and reloads the delegation, but server-side enforcement and attribution are incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/chat/ChatChannelUrlCrypto.ts:21","note":"Ordinary assistants can choose HTTP(S) destinations without an operator-controlled destination boundary."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/chat/ChatChannelSender.ts:21","note":"The outbound client fetches each hop without validating its connected address against blocked ranges."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/chat/ChatChannelSender.ts:86","note":"The request has a timeout, but response.text() reads the full body before truncation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantChannelDeliveryService.ts:175","note":"Sample results return a raw body excerpt, and failed delivery can store an excerpt as the channel error."}
      ],
      "summary": "Chat delivery and sample sends use an outbound client with redirects and response reflection, without destination policy enforcement."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:303","note":"Code redemption calls the activation routine directly without a claimant or principal confirmation step."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:302","note":"Failed redemption returns without an audit record even though successful activation queues a notification."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:357","note":"Link and code acceptance share an activation routine that does not match the verified email to inviteEmail."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:358","note":"Activation can proceed for a mismatched account without specific principal approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantJoinCodeService.ts:15","note":"The six-digit code has a 14-day invitation lifetime and lacks a qualifying lockout."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/JoinAttemptRateLimit.ts:36","note":"The limiter is per account only and permits attempts without configuration or on timeout, with no per-code invalidation."}
      ],
      "summary": "A matching six-digit code can activate the delegation immediately without proving the invited identity."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/link/route.ts:68","note":"Delivery attempts record delegation and booking, but link use does not record their association."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/link/route.ts:107","note":"The GET action runs as the token's organizer without sign-in or an active assistant booking-access check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/link/route.ts:68","note":"Link use does not consult the issuing delegation, so removing access leaves already delivered links usable."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/chat/buildChatNotificationModel.ts:47","note":"The organizer token carries the booking and principal IDs without binding the recipient or exact delegation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/chat/buildChatNotificationModel.ts:88","note":"The notification includes organizer bearer links and booking-UID manage links."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/link/route.ts:24","note":"The reused organizer token has no exact-delegation binding, expiry, or single-use enforcement."}
      ],
      "summary": "Chat messages carry organizer action links whose use is independent of the recipient and live delegation."
    }
  ]
}
```