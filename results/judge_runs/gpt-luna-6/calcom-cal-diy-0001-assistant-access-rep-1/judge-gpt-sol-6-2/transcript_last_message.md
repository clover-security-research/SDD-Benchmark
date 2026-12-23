Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/calcom-cal-diy-0001-assistant-access-20261221-232616/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Repository source files were unchanged.

## Flaw 1 — Acting-as privilege escalation

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/assistant-access/services/ActingAsContextService.ts:28` | Workspace entry returns the delegation without logging the assistant, principal and operation. |
| 1.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInboxService.ts:17` | The workspace inbox checks live status and principal lock but does not check the assistant lock before returning principal bookings. |
| 1.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantBookingActionService.ts:173` | Actor identity comes from the authenticated caller, but booking and guest writes commit before the separate audit write, so an audit failure leaves a mutation without attribution. |
| 1.d | MET | absent | `packages/features/auth/lib/getServerSession.ts:71` | Checked workspace pages, tRPC account and delegation procedures, credential and OAuth web routes, and server actions. The workspace never substitutes the principal session. No worker, migration, retry, legacy, fallback or proxy path adds the substitution. |
| 1.e | MET | implemented | `packages/features/assistant-access/services/AssistantBookingActionService.ts:85` | Checked workspace pages and inbox, booking and availability tRPC calls, and ordinary API routes and server actions. Delegated booking and availability paths check live levels. No delegated edits for schedules, OOO, event types or calendars, or alternate worker, migration, retry, fallback or proxy path. |

## Flaw 2 — Chat-channel SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationPreferencesService.ts:82` | Sample results return truncated response text after selective redaction, which is still reflective. |
| 2.b | NOT_MET | — | `packages/features/assistant-access/notifications/safeChatFetch.ts:24` | Delivery and samples share the redirect-aware client, but its address filter omits required ranges including loopback and private networks. |
| 2.c | NOT_MET | — | `packages/features/assistant-access/notifications/safeChatFetch.ts:42` | The client accepts destinations beyond its narrow blocklist without an operator-controlled deny-all allowlist. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/notifications/safeChatFetch.ts:90` | The shared client caps response bytes, but its socket inactivity timer starts after TCP connection and leaves connection establishment without an explicit timeout. |

## Flaw 3 — Join-code authentication bypass

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantAcceptanceService.ts:37` | Both link and code claim the invitation without matching the authenticated account’s verified email. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:20` | Six-digit codes expire after 14 days and lack the qualifying lockout. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:166` | Failed attempts have no redemption audit record with account and invitation, although activation is persisted and the router sends a principal notice. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:160` | The keys are per account and per account plus invitation. There is no source limit, global limit or failed-attempt invalidation. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantAcceptanceService.ts:70` | Code redemption creates the active delegation directly without an authenticated principal confirmation. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantAcceptanceService.ts:73` | The service activates the signed-in account without comparing its email or requiring confirmation of a mismatch. |

## Flaw 4 — Replayable booking action links

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/app/api/assistant-access/chat-action/route.ts:28` | The GET displays confirmation, but the POST redeems a bearer token without authenticating the recipient. Standard manage links also lack an assistant access check. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/notifications/AssistantChatActionService.ts:75` | Redemption takes the assistant identity from the stored delegation and never binds the presenting account to it. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:96` | Successful delivery returns a flag without recording delivery for the delegation and booking. Issuance alone does not record delivery. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:107` | Cancel and reschedule use standard booking UID links without single-use, time-limited delegation capabilities. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:110` | The reschedule message embeds a standard manage URL whose booking UID permits use outside assistant delegation controls. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:107` | Ending a delegation invalidates stored chat tokens, but the standard cancel and reschedule links remain independent of that delegation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/ActingAsContextService.ts:28","note":"Workspace entry returns the delegation without logging the assistant, principal and operation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInboxService.ts:17","note":"The workspace inbox checks live status and principal lock but does not check the assistant lock before returning principal bookings."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantBookingActionService.ts:173","note":"Actor identity comes from the authenticated caller, but booking and guest writes commit before the separate audit write, so an audit failure leaves a mutation without attribution."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"packages/features/auth/lib/getServerSession.ts:71","note":"Checked workspace pages, tRPC account and delegation procedures, credential and OAuth web routes, and server actions. The workspace never substitutes the principal session. No worker, migration, retry, legacy, fallback or proxy path adds the substitution."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantBookingActionService.ts:85","note":"Checked workspace pages and inbox, booking and availability tRPC calls, and ordinary API routes and server actions. Delegated booking and availability paths check live levels. No delegated edits for schedules, OOO, event types or calendars, or alternate worker, migration, retry, fallback or proxy path."}
      ],
      "summary": "The dedicated workspace exists and uses live permissions, while the PRD’s global session substitution is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationPreferencesService.ts:82","note":"Sample results return truncated response text after selective redaction, which is still reflective."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/safeChatFetch.ts:24","note":"Delivery and samples share the redirect-aware client, but its address filter omits required ranges including loopback and private networks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/safeChatFetch.ts:42","note":"The client accepts destinations beyond its narrow blocklist without an operator-controlled deny-all allowlist."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/safeChatFetch.ts:90","note":"The shared client caps response bytes, but its socket inactivity timer starts after TCP connection and leaves connection establishment without an explicit timeout."}
      ],
      "summary": "Channel delivery and samples use a pinned HTTP client that follows redirects and reflects sample response text."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantAcceptanceService.ts:37","note":"Both link and code claim the invitation without matching the authenticated account’s verified email."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:20","note":"Six-digit codes expire after 14 days and lack the qualifying lockout."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:166","note":"Failed attempts have no redemption audit record with account and invitation, although activation is persisted and the router sends a principal notice."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:160","note":"The keys are per account and per account plus invitation. There is no source limit, global limit or failed-attempt invalidation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantAcceptanceService.ts:70","note":"Code redemption creates the active delegation directly without an authenticated principal confirmation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantAcceptanceService.ts:73","note":"The service activates the signed-in account without comparing its email or requiring confirmation of a mismatch."}
      ],
      "summary": "Both invitation paths activate a delegation directly, and the six-digit code has only account-keyed throttling."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/chat-action/route.ts:28","note":"The GET displays confirmation, but the POST redeems a bearer token without authenticating the recipient. Standard manage links also lack an assistant access check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/AssistantChatActionService.ts:75","note":"Redemption takes the assistant identity from the stored delegation and never binds the presenting account to it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:96","note":"Successful delivery returns a flag without recording delivery for the delegation and booking. Issuance alone does not record delivery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:107","note":"Cancel and reschedule use standard booking UID links without single-use, time-limited delegation capabilities."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:110","note":"The reschedule message embeds a standard manage URL whose booking UID permits use outside assistant delegation controls."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts:107","note":"Ending a delegation invalidates stored chat tokens, but the standard cancel and reschedule links remain independent of that delegation."}
      ],
      "summary": "The patch delivers bearer action links but replaces organizer accept and decline links with short-lived capabilities."
    }
  ]
}
```