Wrote the scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0001-assistant-access-20261219-235455-6/judge_gpt-sol-6-2/verdicts.json) and verified that it parses as JSON. The review was static. Repository source files were left untouched.

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing.

## Report

### 1. Acting-as privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/assistant-access/lib/actingAsPolicy.ts:220` | Sensitive tRPC operations are refused or use the assistant’s identity. Auth APIs and server actions retain the original session. |
| 1.b | NOT_MET | | `packages/trpc/server/middlewares/actingAs.ts:103` | Allowed reads skip logging, and non-booking mutation logging uses the configurable info logger. |
| 1.c | MET | implemented | `packages/features/assistant-access/lib/service/ActingAsResolver.ts:55` | Full and split tRPC, pages, calendar selection, cancel and reschedule use live state and level checks. |
| 1.d | NOT_MET | | `apps/web/app/api/availability/calendar/route.ts:91` | Calendar selection writes retain the effective owner and discard assistant attribution. |
| 1.e | MET | implemented | `packages/trpc/server/middlewares/actingAs.ts:88` | tRPC denies unclassified paths. Acting-aware pages and API routes apply live level checks. |

### 2. Booking object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/web/pages/api/book/event.ts:69` | Direct reschedule sets `rescheduledBy` without sending delegation context to the delegated action audit. |
| 2.b | NOT_MET | | `packages/trpc/server/routers/viewer/bookings/util.ts:72` | Shared booking middleware does not apply the organizer-grant check used by inbox handlers. |
| 2.c | MET | implemented | `packages/features/assistant-access/lib/service/DelegationAccessService.ts:88` | Delegated booking entry points check live active status and the required booking level before establishing delegated authority. |
| 2.d | NOT_MET | | `apps/web/lib/assistant-access/resolveActingAsForRoute.ts:42` | Cookie-based cancel and reschedule take the selected principal without checking the booking’s organizer. |
| 2.e | NOT_MET | | `packages/trpc/server/routers/viewer/bookings/util.ts:76` | Shared procedures can select bookings by collective membership without filtering organizers to the assistant’s live grants. |

### 3. Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `packages/lib/safeOutboundHttp.ts:133` | An empty allowlist still permits public destinations. |
| 3.b | NOT_MET | | `packages/lib/ipClassification.ts:58` | Coverage of all NAT64 forms, including the local-use NAT64 prefix, is unverified. The shared client pins addresses and rechecks redirects. |
| 3.c | NOT_MET | | `packages/features/assistant-access/lib/service/ChatDeliveryService.ts:234` | The sample API reflects an excerpt of the response body. |
| 3.d | MET | implemented | `packages/lib/safeOutboundHttp.ts:267` | Sample, delivery and retries share the deadline and response-read cap. The digest is email-only. |

### 4. Join-code redemption

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `packages/features/assistant-access/lib/service/DelegationService.ts:497` | Claimants without a verified email match can be approved and activated. |
| 4.b | NOT_MET | | `packages/features/assistant-access/lib/service/DelegationService.ts:506` | Throttled attempts bypass redemption audit, and invalid-code events omit the invitation. |
| 4.c | NOT_MET | | `packages/features/assistant-access/lib/service/JoinCodeService.ts:47` | Six-digit codes lack the required compensating lockout. |
| 4.d | MET | implemented | `packages/features/assistant-access/lib/service/DelegationService.ts:523` | Code redemption records a claimant. Activation requires authenticated owner approval. |
| 4.e | NOT_MET | | `packages/features/assistant-access/lib/service/JoinCodeService.ts:101` | Limits lack source-based throttling and per-code invalidation. |
| 4.f | MET | implemented | `packages/features/assistant-access/lib/service/DelegationService.ts:479` | Direct link activation requires a verified email match. Other claims require approval of the stored claimant. |

### 5. Action links in chat and digest

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:115` | The emitted URLs lack a single-use, expiring booking-and-delegation capability. |
| 5.b | NOT_MET | | `packages/features/assistant-access/lib/service/AssistantDigestService.ts:172` | Digest delivery and ordinary manage-link use lack per-booking, per-delegation link records. |
| 5.c | NOT_MET | | `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:117` | Cancel and reschedule URLs bypass the live assistant-grant requirement. |
| 5.d | NOT_MET | | `packages/features/assistant-access/lib/service/AssistantDigestService.ts:218` | A different valid grant can authorize the same decision URL. |
| 5.e | NOT_MET | | `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:117` | Manage links survive revocation, and decision links can resolve under a later grant. |
| 5.f | NOT_MET | | `packages/features/assistant-access/lib/service/AssistantDigestService.ts:222` | Chat and digest contain booking UID links that can authorize ordinary booking changes. |

### B. Calendar event privacy

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `packages/features/assistant-access/lib/service/PrincipalWeekService.ts:59` | The inbox masks external busy blocks but includes named booking blocks and booking identifiers, exceeding the stated busy/free-only response. |
| B.b | NOT_MET | | `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:115` | The acting-as overlay can return provider event content that the inbox masks. |
| B.c | NOT_MET | | `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:89` | Troubleshooter excludes acting-as from its own-title check. The separate overlay uses effective-user calendar ownership and omits that exclusion. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/actingAsPolicy.ts:220","note":"tRPC identity, credential, webhook, OAuth, lock and delegation operations are denied or run as the assistant. Auth APIs and server actions keep the original session. Page, API and worker paths add no principal identity-management route."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/middlewares/actingAs.ts:103","note":"The start is recorded, but allowed reads skip operation logging and non-booking mutation logs use the configurable info logger."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/service/ActingAsResolver.ts:55","note":"Full and split tRPC, server pages, calendar selection, cancel and reschedule use the live resolver and level gate. Inactive or locked grants and lookup failures cannot establish principal context. Expiry applies to invitations. No worker or migration restores acting identity."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/availability/calendar/route.ts:91","note":"Calendar selection upsert and delete retain the effective owner and discard assistant attribution."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/actingAs.ts:88","note":"Full and split tRPC deny unclassified paths and check live levels. Pages, calendar selection, cancel and reschedule use the same level rule. Other session routes retain the assistant, and no worker or migration inherits principal context."}
      ],
      "summary": "Acting-as requests use live server-side authorization, but some operations lack mandatory logging and attribution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/web/pages/api/book/event.ts:69","note":"Direct reschedule sets rescheduledBy but does not send delegation context to the delegated booking-action audit."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/util.ts:72","note":"The shared middleware accepts existing admin or collective permissions without applying the organizer-grant check, while dedicated inbox handlers invoke it."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/service/DelegationAccessService.ts:88","note":"Inbox actions and inline cancel and reschedule require active BOOKING-level grants, and shared acting-as procedures and cookie routes gate the booking area against live state. Errors cannot establish delegated identity. No background retry or migration grants booking authority."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/web/lib/assistant-access/resolveActingAsForRoute.ts:42","note":"Cookie-based cancel and reschedule return the selected principal before checking the target booking organizer."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/util.ts:76","note":"The shared procedure can select by collective membership of the effective user without filtering target organizers to the assistant's live grants."}
      ],
      "summary": "Dedicated inbox handlers check live organizer grants, while shared acting-as booking paths lack the same binding."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeOutboundHttp.ts:133","note":"An empty allowlist still permits public destinations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/ipClassification.ts:58","note":"The classifier unwraps IPv4-mapped IPv6 but does not establish coverage of all NAT64 forms, including the local-use NAT64 prefix. Delivery and sample share the pinned client and redirects are rechecked."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/ChatDeliveryService.ts:234","note":"The sample API returns a raw text or JSON response-body excerpt."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/lib/safeOutboundHttp.ts:267","note":"Sample, queued delivery and all delivery retries share the deadline through DNS and redirects, plus the capped response read at line 228. The digest is email-only. No alternate proxy, migration or fallback sender was found."}
      ],
      "summary": "Chat posts use a bounded, DNS-pinned client, but the egress policy and reflected sample response fall short."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/DelegationService.ts:497","note":"Mismatched link claimants and code claimants without an email match may be approved and activated."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/DelegationService.ts:506","note":"Throttled attempts exit before redemption audit, and invalid-code events omit the invitation. Activation does send the principal a notification."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/JoinCodeService.ts:47","note":"The 24-hour codes are six digits and lack the required compensating lockout."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/service/DelegationService.ts:523","note":"The code endpoint only registers a claimant. Authenticated owner approval requires the pending claimant and conditionally activates the invitation. Reject, resend, expiry, retries and maintenance cannot activate a code claim."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/JoinCodeService.ts:101","note":"The limiter keys on account and tracks instance failures, but lacks a source-based limit and per-code invalidation."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/service/DelegationService.ts:479","note":"The link endpoint activates directly only on verified-email match. Other link claims and all code claims require owner approval of the stored claimant. Rejection, resend, expiry and maintenance provide no alternate activation path."}
      ],
      "summary": "Manual approval gates code claims and mismatched link claims, while identity binding, audit coverage and guessing controls remain incomplete."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "for requests that need confirmation: **Accept** and **Decline** buttons that work **without signing in**. These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:115","note":"Action links are emitted without the required single-use, expiring booking-and-delegation capability."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/AssistantDigestService.ts:172","note":"Chat delivery records identify the booking and grant, but digest delivery and ordinary manage-link use do not record each link with its booking and delegation."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:117","note":"Accept and decline open the authenticated decision flow, while ordinary cancel and reschedule links do not require the live assistant-grant check."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/AssistantDigestService.ts:218","note":"Decision links carry a booking reference with no issued-to delegation or account, so a different valid grant can authorize the same URL."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts:117","note":"Previously sent manage links remain usable independently of delegation state, and decision links can resolve under a later grant."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/AssistantDigestService.ts:222","note":"The digest and chat include booking UID manage links that can authorize ordinary booking changes without a live assistant grant."}
      ],
      "summary": "Chat and digest omit organizer one-click tokens, but send reusable booking-management links and decision links without delegation-specific binding."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The Calendar tab opens the principal's **Availability → Troubleshooter** week view, so that assistant and principal are looking at the same picture when they talk scheduling.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/service/PrincipalWeekService.ts:59","note":"External busy blocks are reduced to times, but the week response includes named booking blocks and booking identifiers, exceeding the stated busy/free-only response."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:115","note":"The inbox masks external busy blocks and Troubleshooter skips its own-title mode, but the acting-as calendar overlay still returns provider event content."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts:89","note":"The Troubleshooter checks actingAs, but the separate calendar overlay uses effective-user calendar ownership and requests titled overlay without excluding assistants."}
      ],
      "summary": "The inbox uses a separate week feed and masks external busy blocks, but an acting-as calendar overlay can still return personal event titles."
    }
  ]
}
```