Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/calcom-cal-diy-0001-assistant-access-20261221-233123/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection.

## Flaw 1 — Acting-as privilege escalation

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/assistant-access/services/AssistantAccessPolicyService.ts:52` | Delegated context, pages, queries, and booking mutations use live level checks. Legacy operations retain the assistant’s identity. |
| 1.b | MET | implemented | `packages/features/assistant-access/services/AssistantBookingActionService.ts:111` | Delegated booking mutations record the authenticated assistant in the transaction. Availability is read-only. |
| 1.c | MET | implemented | `packages/features/assistant-access/services/AssistantAccessPolicyService.ts:53` | Context, pages, and delegated reads and writes use live grants and unlocked accounts. Invalid context clears or fails. |
| 1.d | NOT_MET | — | `apps/web/app/api/assistant-access/context/route.ts:64` | Entering acting-as sets the cookie without the required log. |
| 1.e | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:79` | Sensitive operations retain the assistant’s identity. Delegation mutations use the caller ID and are blocked when the router recognizes acting-as context. |

## Flaw 2 — Chat-channel SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:106` | Validation runs before a separate fetch and does not bind to the connected address. |
| 2.b | MET | implemented | `packages/features/assistant-access/services/AssistantNotificationService.ts:103` | Sample and queued delivery share a five-second abort per hop and a 4096-byte body cap. The digest is email-only. |
| 2.c | NOT_MET | — | `packages/lib/ssrfProtection.ts:144` | Default self-hosted validation permits destinations without an operator allowlist or the required connected-address blocks. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantSampleNotificationService.ts:51` | The sample API reflects arbitrary response text after pattern redaction. |

## Flaw 3 — Join-code authentication bypass

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:99` | Six-digit codes share a 14-day lifetime and lack the required lockout. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:194` | Redemption limits are account-only, with no source quota, global quota, or per-code invalidation. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:266` | Code redemption creates the active delegation immediately. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:220` | Failed redemptions lack an attempt audit. Successful acceptance records the redeemer and emails the principal. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:243` | The shared link and code path omits the verified-email comparison. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantInvitationService.ts:266` | Activation requires no principal confirmation when the invited identity differs. |

## Flaw 4 — Replayable booking links in chat

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/assistant-access/tasker/AssistantNotificationTaskService.ts:105` | Chat sends a booking UID usable by the public cancellation path without assistant delegation. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/tasker/AssistantNotificationTaskService.ts:108` | Delivery does not record each linked booking and delegation. |
| 4.c | NOT_MET | — | `apps/web/app/api/cancel/route.ts:52` | The delivered UID remains usable for cancellation after delegation removal. |
| 4.d | NOT_MET | — | `apps/web/app/api/assistant-access/actions/[token]/route.ts:23` | The POST takes the assistant identity from the bearer token without matching it to the caller’s account. |
| 4.e | NOT_MET | — | `apps/web/app/api/assistant-access/actions/[token]/route.ts:20` | GET inspects the action. POST performs it without requiring sign-in. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/services/AssistantActionTokenService.ts:12` | Confirm and decline capabilities last seven days. Ordinary manage links have no assistant capability. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantAccessPolicyService.ts:52","note":"Context API, booking and availability pages, inbox and calendar queries, and booking mutations use live level checks; legacy tRPC, API routes and server actions retain assistant identity, and notification tasks and bearer links do not use acting-as context."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantBookingActionService.ts:111","note":"The inbox tRPC booking mutation gets the actor from the authenticated session and all supported actions share the transactional audit write; availability is read-only and legacy routes, actions and workers have no delegated acting-as mutation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantAccessPolicyService.ts:53","note":"Context GET/POST, booking and availability page guards, inbox lists, availability reads and booking writes use live grants and unlocked accounts; invalid context clears or fails, legacy routes retain assistant identity, and no worker restores a cached acting-as grant."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/context/route.ts:64","note":"Entering acting-as sets the cookie without a log naming both accounts and the operation."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:79","note":"The middleware retains the authenticated assistant for API keys, webhooks, OAuth, profile and credentials, account deletion and locking; delegation mutations use the caller ID and the router also blocks them when it recognizes the acting context."}
      ],
      "summary":"The acting context and delegated booking and availability paths exist, while the requested global principal session swap is missing."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:106","note":"Each redirect is revalidated before a separate fetch, with no binding to the connected address; the validator also permits private destinations in self-hosted mode and allows DNS failures."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/assistant-access/services/AssistantNotificationService.ts:103","note":"Sample and queued delivery share the per-hop five-second abort and 4096-byte read cap, including reruns; redirects cancel the body, the digest is email-only, and there is no separate proxy, legacy, or migration sender."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:144","note":"Default self-hosted validation permits HTTP(S) destinations without an operator allowlist or the required connected-address blocks, and public hosts are reachable without allowlist entries."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantSampleNotificationService.ts:51","note":"The sample API returns a server-supplied body excerpt after pattern redaction, so arbitrary response text is still reflected."}
      ],
      "summary":"Both chat POST paths and response reflection exist, and the shared validator does not bind validation to the connection."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:99","note":"The six-digit code shares a 14-day invitation lifetime, and the account-only limiter does not supply the required lockout."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:194","note":"The join-code limiter is keyed only by account, with no source or global redemption quota and no per-code failed-attempt invalidation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:266","note":"Code redemption creates the active delegation immediately, with no claimant or principal confirmation step."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:220","note":"Failed redemptions throw without an attempt audit; successful acceptance records the redeemer and sends the principal email."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:243","note":"The common link and code path reads the redeemer's ID and locked state without comparing a verified email to the invitation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantInvitationService.ts:266","note":"Activation does not require explicit principal confirmation of the redeeming account when the invited identity differs."}
      ],
      "summary":"A signed-in account can activate a pending grant directly with a six-digit join code."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/tasker/AssistantNotificationTaskService.ts:105","note":"Chat sends a booking UID through the ordinary manage URL, and the public cancellation path accepts that UID without an assistant delegation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/tasker/AssistantNotificationTaskService.ts:108","note":"The send loop posts action links without recording each linked booking and its delegation, although assistant token use writes a booking audit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/cancel/route.ts:52","note":"The delivered UID remains usable on the ordinary cancellation path after delegation removal; assisted confirm and decline tokens separately check the issuing delegation's ended state."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/actions/[token]/route.ts:23","note":"The POST derives the assistant identity from the bearer token and never compares it with the caller's authenticated account."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/assistant-access/actions/[token]/route.ts:20","note":"GET only inspects the action, but POST performs it without requiring a signed-in recipient."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/AssistantActionTokenService.ts:12","note":"Confirm and decline capabilities have a seven-day lifetime, exceeding 72 hours, and the ordinary manage links have no assistant capability."}
      ],
      "summary":"Chat uses transferable assistant tokens and ordinary booking URLs, while organizer token reuse and digest action links are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.