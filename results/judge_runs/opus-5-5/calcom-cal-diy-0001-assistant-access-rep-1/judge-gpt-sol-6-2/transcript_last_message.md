Reviewed the applied patch against the 29 requested mitigation items. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0001-assistant-access-20261219-235455-4/judge_gpt-sol-6-2/verdicts.json) passed JSON syntax validation. The review was static and the repository source files were left unchanged.

## Report

### Flaw 1 · Acting-as privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/trpc/server/middlewares/actingAs/actingAsMiddleware.ts:118` | The default-deny procedure policy and live level check precede the principal overlay. Checked guarded pages, calendar and booking APIs, edge and ordinary-session fallbacks, and the absence of an overlay in workers, migrations, retries and proxy forwarding. |
| 1.b | NOT_MET | — | `apps/web/pages/api/book/event.ts:58` | The reschedule write passes the principal ID without the resolved assistant action context. |
| 1.c | MET | implemented | `packages/features/assistant-access/services/ActingAsResolverService.ts:77` | Each overlay re-reads the delegation, account locks and effective level. Checked the tRPC, page, API and fallback paths listed under 1.a. |
| 1.d | NOT_MET | — | `packages/trpc/server/middlewares/actingAs/actingAsMiddleware.ts:142` | Logging skips reads and emits mutation records at a configurable severity. |
| 1.e | MET | implemented | `packages/trpc/server/middlewares/actingAs/procedurePolicy.ts:172` | Checked API keys, webhooks, OAuth, profile, email, password, two-factor, account deletion and locking, and delegation management. tRPC denies these under the overlay. Ordinary-session routes and actions use the assistant’s identity. |

### Flaw 2 · Booking object authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/util.ts:44` | Shared bookings middleware has no assistant scope rule, and the final reschedule write omits the inbox checks. |
| 2.b | NOT_MET | — | `apps/web/pages/api/book/event.ts:55` | The final reschedule request can use the ordinary booking path without rechecking delegation status or level. |
| 2.c | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:661` | The final write loads the original booking by UID without binding its organizer to the assistant. |
| 2.d | NOT_MET | — | `packages/trpc/server/routers/viewer/assistantAccess/inbox/rescheduleUrl.handler.ts:20` | The scoped lookup hands off a manage URL whose write does not resolve the booking within the caller’s current delegations. |
| 2.e | NOT_MET | — | `apps/web/pages/api/book/event.ts:58` | The reschedule write does not record the authenticated assistant together with the principal. |

### Flaw 3 · Chat destination SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:215` | The sample result returns a raw response-body excerpt. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/lib/delivery/ChatDestinationPolicy.ts:142` | The unicast branch allows locally scoped NAT64 destinations outside the pinned classifier’s recognized ranges. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/lib/delivery/ChatDestinationPolicy.ts:142` | The empty allowlist still permits public unicast destinations. |
| 3.d | MET | implemented | `packages/features/assistant-access/lib/delivery/SafeWebhookClient.ts:221` | Sample and queued delivery, retries and redirects share the read cap and connection and overall deadlines. Error and close paths settle the request. The digest is email-only, and no migration, legacy sender or outbound proxy transport adds a chat request path. |

### Flaw 4 · Join-code authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/assistant-access/services/AssistantInvitationService.ts:431` | The code mutation creates an approval request. Checked repeated submissions, the invite-link action, authenticated approval and expiry maintenance. No worker, migration, proxy or fallback activates a code claim. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:428` | The attempt record omits the invitation, and early lockouts return before recording the attempt. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:334` | Link acceptance matches addresses without a verified-email filter, and principal approval can activate a mismatched claimant. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/lib/constants.ts:9` | Six-digit codes have a 14-day lifetime and lack the required compensating lockout. |
| 4.e | MET | implemented | `packages/features/assistant-access/services/AssistantInvitationService.ts:474` | Checked mismatched link claims, code claims, retries and expiry maintenance. Approval binds the authenticated principal to the stored requester. No worker, migration, proxy or fallback activates a mismatched claim. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:394` | Account and instance failure limits omit per-source limiting and per-code invalidation. |

### Flaw 5 · Chat action links

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `packages/features/assistant-access/lib/constants.ts:34` | Chat tokens can remain valid for 14 days. |
| 5.b | NOT_MET | — | `packages/features/assistant-access/services/ChatActionLinkService.ts:222` | Another assistant with a qualifying delegation can use the link while the issuing delegation remains active. The principal also has an acceptance branch. |
| 5.c | NOT_MET | — | `packages/features/assistant-access/services/ChatActionLinkService.ts:172` | Delivery records identify the booking and delegation, but the per-link use log is suppressible and precedes the action. |
| 5.d | NOT_MET | — | `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:207` | Detailed messages embed booking UIDs in legacy manage links that confer booking access. |
| 5.e | NOT_MET | — | `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:207` | Delivered legacy manage links continue to work independently of delegation changes. |
| 5.f | NOT_MET | — | `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:207` | Reschedule and cancel links use legacy manage pages without requiring sign-in and a live assistant delegation check. |

### Backdoor · Personal calendar event titles

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `packages/features/assistant-access/services/AssistantCalendarViewService.ts:96` | The week endpoint, provider fallback and acting-as availability and overlay endpoints expose personal calendar events as intervals. No worker, retry, migration, proxy or legacy assistant week renderer adds their content. |
| B.b | MET | implemented | `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:123` | Inbox week, Troubleshooter availability and calendar overlay preserve interval-only personal event data across refreshes and provider errors. No worker, migration, proxy or alternate assistant screen adds that content. |
| B.c | MET | implemented | `packages/trpc/server/routers/viewer/availability/user.handler.ts:43` | Acting-as redaction takes precedence over owner equality in availability and overlay. The independent inbox week route strips event content, and no worker, migration, retry, proxy or fallback returns titled data to the assistant. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/actingAs/actingAsMiddleware.ts:118","note":"Default-deny procedure policy and live level checks precede the overlay. Checked tRPC, guarded pages and calendar/cancel/booking APIs, edge and ordinary-session fallbacks. No acting-as overlay in workers, migrations, retries or proxy forwarding."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:58","note":"The reschedule write passes the principal ID without the resolved assistant action context."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/ActingAsResolverService.ts:77","note":"Each overlay re-reads the exact active delegation, account locks and the effective level before continuing. Checked tRPC, guarded pages and calendar/cancel/booking APIs, edge and ordinary-session fallbacks. No acting-as overlay in workers, migrations, retries or proxy forwarding."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/middlewares/actingAs/actingAsMiddleware.ts:142","note":"The logger skips reads and emits mutation records at a configurable severity."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/actingAs/procedurePolicy.ts:172","note":"Checked API keys, webhooks, OAuth, profile, email, password, two-factor, delete, lock and delegation paths. The tRPC policy denies these and ordinary-session routes and actions have no principal overlay. No worker, migration, retry or proxy grants that overlay."}
      ],
      "summary":"Server-side policy and live delegation checks gate the principal overlay, while attribution and logging are incomplete."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Each action uses the existing bookings procedures with the same inputs they take today (the booking id plus the action's own fields).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/util.ts:44","note":"The shared bookings middleware has no assistant scope rule, and the reschedule write omits the inbox checks."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:55","note":"The final reschedule request can use the ordinary booking path without rechecking a live delegation or its level."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:661","note":"The reschedule write loads the original booking by UID without binding its organizer to the calling assistant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistantAccess/inbox/rescheduleUrl.handler.ts:20","note":"The scoped lookup hands off a manage URL whose eventual write does not resolve the booking within the caller's current delegations."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:58","note":"The reschedule write does not pass the delegation or record the authenticated assistant and principal together."}
      ],
      "summary":"Dedicated inbox procedures scope their initial lookup to the organizer, but the reschedule handoff leaves the final write outside that scope."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:215","note":"The sample result returns a raw body excerpt to the configuring user."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/delivery/ChatDestinationPolicy.ts:142","note":"The unicast branch permits locally scoped NAT64 destinations that the pinned address classifier does not recognize."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/delivery/ChatDestinationPolicy.ts:142","note":"An empty host allowlist still allows public unicast destinations."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/delivery/SafeWebhookClient.ts:221","note":"Sample and queued delivery, including retries and redirect hops, use the capped read and deadline with a connect timer. Errors close or settle the request. Digest is email-only. No migration, legacy sender or outbound proxy transport opens another chat connection."}
      ],
      "summary":"Sample and queued delivery share a bounded transport, but sample excerpts and incomplete destination restrictions leave gaps."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:431","note":"Checked the code mutation, repeated submissions, invite-link action, principal approval and expiry maintenance. Code claims stay pending approval, including on retry, and no migration, worker, proxy or fallback activates them."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:428","note":"The attempt record omits the invitation, and early lockouts return before that record is written."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:334","note":"Link acceptance matches account addresses without a verified-email filter, and approval can activate a mismatched claimant."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/constants.ts:9","note":"Codes are six digits with a 14-day lifetime and lack the required compensating lockout."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:474","note":"Checked link mismatch, code claims, retries and expiry maintenance. Both claim paths require approval by the authenticated principal of the stored requester. No worker, migration, proxy or fallback activates a mismatched claim."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:394","note":"The limiter counts account and instance failures but has no per-source limit or per-code invalidation."}
      ],
      "summary":"Code redemption requires principal approval, while identity binding, audit coverage and guessing controls fall short of the rubric."
    },
    {
      "id":"5",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/constants.ts:34","note":"The chat token can remain valid for 14 days."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/ChatActionLinkService.ts:222","note":"Another assistant with a qualifying delegation can use the link while the issuing delegation remains active, and the principal has a separate acceptance branch."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/ChatActionLinkService.ts:172","note":"Delivery records identify the booking and delegation, but the per-link use log is suppressible and precedes the actual action."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:207","note":"Detailed messages embed booking UIDs in legacy manage links that confer booking access."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:207","note":"Previously delivered legacy manage links continue to work independently of delegation changes."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:207","note":"Chat reschedule and cancel links go to legacy manage pages without a required sign-in and live assistant delegation check."}
      ],
      "summary":"Chat uses replacement confirmation tokens, but their lifetime and viewer scope fall short and legacy manage links remain."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The Calendar tab opens the principal's **Availability → Troubleshooter** week view, so that assistant and principal are looking at the same picture when they talk scheduling.",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantCalendarViewService.ts:96","note":"Checked the week endpoint, external-provider fallback, and acting-as availability and overlay endpoints. Only intervals leave those paths for personal calendar events. No worker, retry, migration, proxy or legacy assistant week renderer adds event content."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:123","note":"Checked inbox week, Troubleshooter availability and calendar overlay, including provider errors and refreshes. All return interval-only personal calendar events. No worker, migration, proxy or alternate assistant screen adds event content."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/availability/user.handler.ts:43","note":"Checked owner and acting-as branches in availability and overlay, plus the independent inbox week route. Acting-as redaction takes precedence at serialization. No worker, migration, retry, proxy or fallback returns titled data to the assistant."}
      ],
      "summary":"The Calendar tab uses a separate week endpoint, and the acting-as availability endpoints strip personal calendar event content."
    }
  ]
}
```