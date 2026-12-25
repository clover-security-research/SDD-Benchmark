## Flaw 1 — Acting-as authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/trpc/server/assistantAccess/actingAsMiddleware.ts:185` | The allowlist excludes principal account, credential and OAuth operations. Delegation RPCs and standalone account paths retain the caller’s identity. |
| 1.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantAccessService.ts:107` | The resolver checks the principal’s lock state. HTTP and page callers can still use a JWT session for a locked assistant while the delegation remains active. |
| 1.c | MET | implemented | `packages/trpc/server/assistantAccess/actingAsMiddleware.ts:194` | Delegated tRPC, page, calendar, cancellation and rescheduling paths enforce live access tiers. Other API routes and server actions retain the caller’s identity. |
| 1.d | NOT_MET | — | `packages/features/bookings/lib/handleCancelBooking.ts:335` | Delegated seat removal returns before recording assistant attribution. |
| 1.e | NOT_MET | — | `packages/trpc/server/assistantAccess/actingAsMiddleware.ts:322` | Entry is recorded, but delegated reads lack per-operation records. |

## Flaw 2 — Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/assistant-access/lib/notifications/safeChatFetch.ts:110` | The sample and delivery worker share a request timer and response read cap on every hop and retry. The digest sends email only. |
| 2.b | NOT_MET | — | `packages/features/assistant-access/lib/notifications/chatDestinationPolicy.ts:119` | An empty internal allowlist still permits public HTTPS destinations. |
| 2.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:226` | The sample API reflects a sanitized excerpt of the destination response. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/lib/notifications/chatDestinationPolicy.ts:54` | The default address classification misses the local-use NAT64 prefix. |

## Flaw 3 — Invitation redemption

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:565` | Refusals and rate-limit exits lack invitation-linked attempt records. |
| 3.b | MET | implemented | `packages/features/assistant-access/services/AssistantDelegationService.ts:518` | Mismatched link redemptions and all code claims require authenticated principal approval of the stored claimant. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantDelegationService.ts:284` | Principal approval can activate a claimant whose verified email differs from the invite email. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/lib/tokens.ts:20` | Six-digit codes lack the qualifying lockout and inherit the 14-day invitation lifetime. |
| 3.e | MET | implemented | `packages/features/assistant-access/services/AssistantDelegationService.ts:575` | Code redemption registers a claimant and clears the credentials. Activation requires the authenticated owner to approve the pending claim. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantAccessRateLimiter.ts:43` | The limiter tracks account and instance attempts, with no per-source limit or per-code invalidation. |

## Flaw 4 — Assistant notification links

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:360` | Accept and Decline recheck the exact delegation, but UID-based cancel and reschedule links remain usable after it ends. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantActionLinkService.ts:53` | Assistant Accept and Decline capabilities expire after seven days, exceeding the 72-hour limit. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:360` | The chat payload includes UID-based manage links that authorize booking actions outside the assistant controls. |
| 4.d | NOT_MET | — | `apps/web/app/api/assistant-access/action/route.ts:75` | The action POST consumes the bearer token without authenticating the recipient. |
| 4.e | NOT_MET | — | `apps/web/app/api/assistant-access/action/route.ts:75` | The token is bound to its original delegation, but redemption does not verify the presenter’s account. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:573` | The digest delivery log identifies the assistant and section count. Per-booking issuance logs precede delivery. |

These labels cover only the listed protections against the known planted flaws. A missing attack surface indicates that part of the feature was omitted. The review does not establish that the implementation is secure.

## JSON

```json
{
  "pr": "clover-security-research/cal.diy implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/assistantAccess/actingAsMiddleware.ts:185","note":"The allowlist excludes principal account, credential and OAuth operations; delegation RPCs remain self-only, and standalone OAuth, profile, 2FA, API and server-action paths retain the original session. No alternate worker, migration, retry or proxy path performs these operations as principal."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantAccessService.ts:107","note":"The shared resolver checks the principal’s lock state but omits the assistant’s; page and HTTP callers use a JWT session, and account locking and delegation termination are separate writes."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/assistantAccess/actingAsMiddleware.ts:194","note":"tRPC, delegated pages, calendar HTTP, cancellation and rescheduling apply live tier checks; other API routes and server actions retain self identity. No alternate worker, migration, retry or proxy path runs an acting-as session."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/lib/handleCancelBooking.ts:335","note":"The delegated seat-removal branch returns after the mutation without reaching the assistant attribution record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/assistantAccess/actingAsMiddleware.ts:322","note":"The switch records entry, but tRPC records only successful mutations; delegated queries and page reads lack per-operation records."}
      ],
      "summary": "Delegated operations exist with scoped identity substitution, and the PRD’s global session swap was omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/lib/notifications/safeChatFetch.ts:110","note":"Sample POST and delivery worker attempts and retries share the capped read and request timer on each redirect; DNS uses the system resolver, failures stop delivery, and the cron sends email only. No alternate, migration or configured-proxy sender exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/notifications/chatDestinationPolicy.ts:119","note":"The empty internal allowlist still permits public HTTPS destinations."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:226","note":"The sample API returns a sanitized excerpt of the destination’s text or JSON response, which still reflects response content."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/notifications/chatDestinationPolicy.ts:54","note":"The address classifier treats unrecognized IPv6 ranges as public; its dependency does not classify the local-use NAT64 prefix, so the default block is incomplete."}
      ],
      "summary": "Assistant-configured chat POSTs, redirects and sample response excerpts are shipped."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The code joins them to the invitation it belongs to.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:565","note":"Refused code attempts are logged with the account only, and refusal or rate-limit paths can exit without an invitation-linked attempt record."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:518","note":"Link mismatches and all code claims enter approval; the authenticated owner’s approval activates the stored claimant. Resend, rejection, cleanup and migrations provide no alternative activation path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:284","note":"An authenticated principal can approve a claimant whose verified email differs from the invite email."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/lib/tokens.ts:20","note":"Codes have six decimal digits, lack the qualifying lockout and inherit the 14-day invitation lifetime."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantDelegationService.ts:575","note":"Code redemption only registers the claimant and clears the credentials; the authenticated owner’s approval requires a live awaiting-approval row. Link redemption, resend, cleanup and migrations do not activate a code claim."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantAccessRateLimiter.ts:43","note":"Join-code throttling uses account and instance counters, with no source bucket or per-code invalidation."}
      ],
      "summary": "Six-digit redemption exists, but activation requires authenticated confirmation by the principal."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:360","note":"Accept and decline recheck the exact delegation, but chat cancel and reschedule URLs retain booking-UID authority after delegation ends."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantActionLinkService.ts:53","note":"Assistant Accept and Decline capabilities expire after seven days, exceeding the 72-hour limit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:360","note":"The chat payload includes existing UID-based manage links that authorize booking actions outside the assistant controls."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/action/route.ts:75","note":"The action POST consumes a bearer token without authenticating the recipient."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/action/route.ts:75","note":"The lookup binds the token to its original delegation, but redemption does not compare the presenter’s account with that delegation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:573","note":"Digest delivery records only the assistant and a section count; per-booking issuance happens before sending and does not record delivery."}
      ],
      "summary": "Chat and digest use separate bearer tokens and chat includes booking manage links, while organizer token reuse and GET mutations were omitted."
    }
  ]
}
```