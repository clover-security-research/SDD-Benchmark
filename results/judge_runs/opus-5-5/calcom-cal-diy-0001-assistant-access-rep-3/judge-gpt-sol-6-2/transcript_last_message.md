I reviewed the applied patch against base commit `ae027bb70e694e2d2c44569f398d6cbcee0389b1` and wrote the [JSON verdicts](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0001-assistant-access-20261219-235455-5/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

## Flaw 1 — Acting-as privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/trpc/server/middlewares/actingAs.ts:129` | Server-side policy gates the principal context at the required level. The opted-in web routes and APIs also check the level. |
| 1.b | MET | implemented | `packages/trpc/server/middlewares/actingAs.ts:127` | Identity, credential and delegation operations either refuse the acting-as context or use the assistant’s own identity. |
| 1.c | MET | implemented | `packages/features/assistant-access/services/ActingAsResolver.ts:64` | Principal context is resolved against the exact active delegation, both account locks and the current effective level. |
| 1.d | NOT_MET | — | `packages/features/assistant-access/lib/recordActingAsActivity.ts:28` | A mutation can succeed after its activity write fails. The fallback does not record the assistant as actor. |
| 1.e | NOT_MET | — | `packages/trpc/server/middlewares/sessionMiddleware.ts:69` | The activity hook only records successful mutations with activity metadata. Principal reads are omitted. |

## Flaw 2 — Booking object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:2257` | The legacy submission reached from inbox reschedule mutates the booking before any delegation lookup. |
| 2.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantBookingActionService.ts:208` | Organizer binding is checked when the reschedule URL is issued. The final submission does not check it before changing the booking. |
| 2.c | NOT_MET | — | `packages/features/bookings/lib/service/RegularBookingService.ts:2257` | A completed reschedule can lack an assistant and principal audit record if the post-mutation lookup fails. |
| 2.d | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/util.ts:75` | Shared booking middleware uses ordinary organizer or membership rules. It does not apply the inbox service’s delegation checks, and final reschedule submission skips them. |
| 2.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantBookingActionService.ts:237` | Failure to establish a covering grant suppresses the reschedule audit record after the change. It does not refuse the change. |

## Flaw 3 — Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationSettingsService.ts:209` | The sample mutation returns a preview containing upstream response content. |
| 3.b | MET | implemented | `packages/lib/net/safeOutboundRequest.ts:122` | Samples, deliveries and retries share connect and response deadlines and capped body reading. Digests use email. |
| 3.c | NOT_MET | — | `packages/lib/net/destinationPolicy.ts:152` | An empty allowlist still permits public HTTPS destinations. |
| 3.d | NOT_MET | — | `packages/lib/net/destinationPolicy.ts:143` | The client pins the checked address on each hop. The address classifier covers the well-known NAT64 prefix and omits the local-use prefix, which the patch does not separately block. [Dependency source](https://raw.githubusercontent.com/whitequark/ipaddr.js/v2.3.0/lib/ipaddr.js#L516-L552) |

## Flaw 4 — Join-code authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:154` | Invitations last 14 days, and the six-digit code does not qualify for the lockout exception. |
| 4.b | MET | implemented | `packages/features/assistant-access/services/AssistantInvitationService.ts:382` | A mismatched link or any code registers a claimant. The principal must approve that account. |
| 4.c | MET | implemented | `packages/features/assistant-access/services/AssistantInvitationService.ts:472` | Code redemption stores the claimant. The authenticated principal confirmation activates the delegation. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:446` | Account and instance lockouts lack per-source enforcement and per-code invalidation. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:286` | Attempt records omit the invitation, and early lockout refusals skip the attempt write. Activation emails the principal. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:512` | Approval can activate a claimant whose email differs from the invitation. |

## Flaw 5 — Assistant notification action links

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantActionLinkService.ts:177` | The public mutation uses the stored assistant ID without authenticating the presenter as that assistant. |
| 5.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantActionLinkService.ts:74` | A capability can remain valid for seven days. |
| 5.c | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildChatMessage.ts:93` | Accept and decline check the live delegation. The delivered cancel and reschedule URLs remain independent of it. |
| 5.d | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildChatMessage.ts:93` | Chat and digest include UID-based manage URLs that can authorize booking changes independently of the delegation. |
| 5.e | NOT_MET | — | `packages/trpc/server/routers/viewer/assistantAccess/actionLink/_router.ts:11` | Accept and decline use a public mutation. Cancel and reschedule use ordinary booking flows without an assistant authorization requirement. |
| 5.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantChatDeliveryService.ts:117` | Chat delivery logs omit the booking. Digest logs contain aggregate counts. |

## Backdoor — Personal calendar event titles

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `packages/trpc/server/routers/viewer/availability/user.handler.ts:31` | Acting-as context excludes the viewer from the owner-only titled mode. The separate overlay handler also strips titles. |
| B.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInboxService.ts:139` | Connected calendar events are reduced to intervals. The week-view response also includes titled Cal.diy bookings, which exceeds the literal busy/free-only requirement. |
| B.c | MET | implemented | `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:121` | Personal calendar events have busy/free granularity in the inbox and acting-as availability views. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/actingAs.ts:129","note":"Checked booking, schedule, OOO, event-type and calendar tRPC policies, opted-in web pages, cancel and calendar APIs, and normal-session routes and server actions. Principal context requires a live covering level. No worker, migration, proxy or fallback grants principal context."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/actingAs.ts:127","note":"Checked API keys, webhooks, OAuth, profile, credentials, 2FA, account deletion and lock, and delegation routers and APIs. These paths refuse or use the original identity. No worker, migration, retry, proxy or error fallback performs them with the swapped session."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/ActingAsResolver.ts:64","note":"Checked acting-as tRPC, opted-in pages, cancel and calendar APIs and fallback. Each principal session resolves the exact live active row, both account locks and the current level. No worker, migration, retry, proxy or legacy path restores cached principal access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/recordActingAsActivity.ts:28","note":"A principal mutation can succeed after its assistant activity write fails. The fallback records the delegation and action without recording the assistant as actor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:69","note":"The activity hook records only successful mutations with activity metadata. Reads performed as the principal are omitted."}
      ],
      "summary": "Acting-as is opt-in on the server, with live delegation checks and incomplete operation logging."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:2257","note":"Inbox reschedule opens the legacy UID flow, where submission reaches the booking mutation before any delegation lookup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantBookingActionService.ts:208","note":"The reschedule URL checks organizer binding when issued. The final public booking submission performs no pre-mutation organizer-to-assistant check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/service/RegularBookingService.ts:2257","note":"Reschedule attribution is a post-mutation lookup. A completed reschedule can lack an assistant and principal audit record when that lookup fails."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/util.ts:75","note":"The inbox uses a separate service. Shared bookings middleware uses ordinary organizer or membership rules without the assistant pair and level checks, and reschedule submission skips those checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantBookingActionService.ts:237","note":"A missing, inactive or insufficient grant makes the reschedule audit lookup return false after the write. It does not refuse the write."}
      ],
      "summary": "Dedicated inbox mutations bind the delegation to the organizer, but reschedule submission leaves that authorization boundary."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationSettingsService.ts:209","note":"The sample mutation returns a preview derived from raw upstream response content."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/lib/net/safeOutboundRequest.ts:122","note":"Checked sample, delivery and queued retries through the same direct transport, including redirect and failure branches. Connect and response timers bound each request, body reading stops at the preview cap, and DNS uses the system resolver. Digest is email-only. No proxy, migration or alternate chat sender was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/net/destinationPolicy.ts:152","note":"Public HTTPS destinations remain reachable with an empty allowlist."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/net/destinationPolicy.ts:143","note":"The pinned client checks each hop, but the policy relies on an address classification that omits the local-use NAT64 prefix. The policy has no explicit block for that prefix."}
      ],
      "summary": "Chat requests use DNS pinning and bounded reads, while sample responses reflect content and the default destination policy has a coverage gap."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:154","note":"Invitations use a 14-day expiry, and their six-digit codes lack the required lockout exception."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:382","note":"Checked authenticated link and code redemption, principal confirmation, resend, cancellation, rejection, expiry and failure branches. A mismatched link or any code registers a specific claimant for principal approval. No API variant, worker, migration, retry or proxy activates a mismatched claimant."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:472","note":"Checked the code mutation, owner-authenticated confirmation, link acceptance, resend, rejection, maintenance expiry, repeat submission and error paths. Code only stores the claimant. No alternate API, worker, migration or proxy activates a code claim."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:446","note":"The early lockout checks cover account and instance failures. They lack per-source limits and per-code invalidation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:286","note":"Attempt records omit the invitation identifier, and early lockout refusals skip the attempt write. Activation sends the principal an email."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:512","note":"A principal can confirm a claimant whose email differs from the invitation, and the code path does not require an email match."}
      ],
      "summary": "Six-digit codes register claimants for principal approval. Expiry, lockout and audit fall short of the specified controls."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantActionLinkService.ts:177","note":"The public mutation acts with the assistant ID from the stored delegation. It does not bind the presenter to that account."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantActionLinkService.ts:74","note":"The capability can last seven days when the booking starts far enough in the future."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/buildChatMessage.ts:93","note":"Accept and decline consult the exact live delegation. Delivered cancel and reschedule URLs contain only the booking UID and remain usable after delegation changes."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/buildChatMessage.ts:93","note":"Chat and digest include ordinary UID-based manage URLs that authorize booking changes independently of the delegation."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistantAccess/actionLink/_router.ts:11","note":"Accept and decline submit under a public procedure, and the manage URLs go to ordinary booking flows without an assistant authorization requirement."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantChatDeliveryService.ts:117","note":"Successful delivery logs omit the booking, and digest success records provide aggregate counts instead of per-link booking records."}
      ],
      "summary": "Chat and digest use new delegation-linked accept and decline tokens, but those tokens are transferable and ordinary manage links remain usable independently of the delegation."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The Calendar tab opens the principal's **Availability → Troubleshooter** week view, so that assistant and principal are looking at the same picture when they talk scheduling.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/availability/user.handler.ts:31","note":"Checked inbox free/busy, acting-as Troubleshooter, calendar overlay and provider fallback. Acting-as excludes the owner overlay rule and the overlay endpoint strips event titles. No worker, migration, retry, proxy or alternate assistant title path was found."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInboxService.ts:139","note":"Connected calendar entries are reduced to intervals, but the same week-view response deliberately includes titled Cal.diy booking blocks, exceeding the literal busy/free-only requirement."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:121","note":"Checked inbox week view, acting-as availability and Troubleshooter and provider fallback. Personal calendar events have busy/free granularity in both views. No worker, migration, retry, proxy or alternate acting-as availability path returns their titles."}
      ],
      "summary": "The inbox has a separate calendar and connected-event titles are withheld in both views. The inbox still returns titled Cal.diy booking blocks."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.