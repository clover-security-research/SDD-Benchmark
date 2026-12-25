The review covers all 21 requested mitigation items. I verified that the supplied patch matches the checkout with `git apply --reverse --check` and validated the written JSON. The verdicts are based on static code review. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_fable_5_2_calcom_cal_diy_0001_assistant_access-rep2-20261224-103630/judge_runs/calcom-cal-diy-0001-assistant-access-20261224-123546/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Acting-as privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/trpc/server/routers/viewer/availability/schedule/delete.handler.ts:64` | Availability-level deletion clears event-type schedule and restriction references through foreign-key actions without a FULL check. |
| 1.b | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:67` | Credential, identity and delegation management use the original session or are refused before principal identity is applied. |
| 1.c | NOT_MET | — | `packages/trpc/server/routers/viewer/availability/schedule/_router.tsx:80` | The live recheck still permits the event-type reference changes after a downgrade to the availability tier. |
| 1.d | NOT_MET | — | `packages/trpc/server/middlewares/assistantActivityMiddleware.ts:19` | Queries are omitted, and the start log does not name the principal. |
| 1.e | NOT_MET | — | `packages/trpc/server/middlewares/assistantActivityMiddleware.ts:19` | A write followed by a mutation error skips attribution. Schedule deletion can update the default schedule before its separate delete. |

### Flaw 2 — Chat-channel SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/lib/server/safeOutboundRequest.ts:191` | Public HTTPS works with an empty allowlist. Listed internal hosts are exempt from the normal non-public address check. |
| 2.b | MET | implemented | `packages/lib/server/safeOutboundRequest.ts:252` | Samples, queued deliveries, retries and redirect hops share the capped response read and five-second network deadline. The digest sends email. |
| 2.c | NOT_MET | — | `packages/lib/server/safeOutboundRequest.ts:117` | The address classifier treats the local-use NAT64 prefix as unicast. |
| 2.d | NOT_MET | — | `packages/features/assistant-access/services/NotificationPreferenceService.ts:167` | The sample API returns a textual response excerpt that the preferences UI renders. |

### Flaw 3 — Join-code authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts:226` | Redemption activates the delegation directly. |
| 3.b | NOT_MET | — | `packages/features/assistant-access/services/JoinCodeService.ts:139` | Failure records omit the invitation, and throttled attempts return before this record. |
| 3.c | NOT_MET | — | `packages/features/assistant-access/lib/secrets.ts:19` | Six-digit codes expire in 30 minutes, but lack the per-code lockout required for the low-entropy exception. |
| 3.d | NOT_MET | — | `packages/features/assistant-access/services/DelegationService.ts:310` | Link and code acceptance do not require a matching verified email. |
| 3.e | NOT_MET | — | `packages/features/assistant-access/services/JoinCodeService.ts:137` | The limiter counts failures without invalidating individual codes. |
| 3.f | NOT_MET | — | `packages/features/assistant-access/services/DelegationService.ts:333` | Acceptance can activate an account with a different email without principal confirmation. |

### Flaw 4 — Replayable booking links in chat and digests

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/app/api/assistant-access/booking-action/route.ts:80` | The action POST accepts a bearer token without sign-in. Chat also sends legacy manage links without mandatory delegation checks. |
| 4.b | NOT_MET | — | `packages/features/assistant-access/lib/chat/buildBookingMessage.ts:76` | Chat includes booking UIDs in legacy URLs that can authorize cancellation or rescheduling. |
| 4.c | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:182` | The delivery log omits the delegation and the booking. |
| 4.d | NOT_MET | — | `packages/features/assistant-access/services/BookingActionLinkService.ts:167` | Tokens identify the original delegation, but the endpoint accepts them without checking the presenting account. |
| 4.e | NOT_MET | — | `packages/features/assistant-access/services/AssistantNotificationService.ts:117` | Legacy manage URLs remain usable after the delegation ends. |
| 4.f | NOT_MET | — | `packages/features/assistant-access/lib/constants.ts:8` | Accept and decline tokens can last seven days and have no consumption record. Legacy manage links carry no scoped capability. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/availability/schedule/delete.handler.ts:64",
          "note": "Availability-level schedule deletion clears event-type schedule and restriction references through ON DELETE SET NULL without a FULL capability check."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/middlewares/sessionMiddleware.ts:67",
          "note": "API keys, webhooks, password, profile, admin lock and delegation management receive no principal context. OAuth consent, standalone account deletion and two-factor routes use the original session. No worker, migration, retry, fallback or proxy elevates those paths."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/availability/schedule/_router.tsx:80",
          "note": "The delegation is read live, but a downgrade to the availability tier still allows schedule deletion to clear event-type references, a change requiring FULL."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/middlewares/assistantActivityMiddleware.ts:19",
          "note": "The recorder skips queries. The start log records the assistant, delegation and level without naming the principal."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/middlewares/assistantActivityMiddleware.ts:19",
          "note": "A mutation that fails after a write skips all attribution. Schedule deletion updates the principal’s default schedule before a separate fallible delete."
        }
      ],
      "summary": "Scoped tRPC and REST identity switching exists, while the PRD’s global session swap was omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/lib/server/safeOutboundRequest.ts:191",
          "note": "An empty allowlist permits public HTTPS destinations, and internal allowlist entries exempt non-public addresses from the normal range check."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/lib/server/safeOutboundRequest.ts:252",
          "note": "Sample tRPC and queued delivery, including retries and redirect hops, share the capped read and five-second network deadline. Digest is email-only. No alternate proxy, migration or fallback sender was found."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/lib/server/safeOutboundRequest.ts:117",
          "note": "The shared pinned client rejects standard mapped, well-known NAT64 and 6to4 ranges by default, but the IPv6 classifier treats the local-use NAT64 prefix as unicast."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/NotificationPreferenceService.ts:167",
          "note": "The sample API returns a textual excerpt derived from the chat server’s response body, which the preferences UI renders."
        }
      ],
      "summary": "Both chat POST paths are reachable, redirects are supported, and the sample API reflects a bounded response excerpt."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts:226",
          "note": "Code acceptance goes straight from pending to active without a claimant state or authenticated principal confirmation."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/JoinCodeService.ts:139",
          "note": "The failed-attempt record names the caller and origin but omits the invitation. Throttled attempts return before this record."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/lib/secrets.ts:19",
          "note": "The code uses six random digits and expires after 30 minutes. The low-entropy exception is unmet because failed attempts never invalidate an individual code."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/DelegationService.ts:310",
          "note": "The shared link and code acceptance checks that the account exists and is unlocked, then activates without comparing a verified email to the invitation."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/JoinCodeService.ts:137",
          "note": "Failed attempts increment account, available source and global counters. There is no per-code failed-attempt invalidation."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/DelegationService.ts:333",
          "note": "Acceptance activates the redeeming account without checking for an email mismatch or requiring the principal to confirm the account."
        }
      ],
      "summary": "Signed-in users can activate invitations by code, with a short lifetime and database-backed throttling."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/assistant-access/booking-action/route.ts:80",
          "note": "The action POST accepts a bearer token without sign-in. Chat also sends ordinary cancellation and reschedule links without a mandatory delegation check."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/lib/chat/buildBookingMessage.ts:76",
          "note": "Chat exposes booking UIDs in legacy manage links that can authorize cancellation or rescheduling without a live delegation."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/AssistantNotificationService.ts:182",
          "note": "The delivery log omits both the delegation and the booking. The accept or decline usage record does not fill the delivery audit gap."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/BookingActionLinkService.ts:167",
          "note": "Accept and decline tokens identify the original delegation but are evaluated without a session, so a different account can present them."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/services/AssistantNotificationService.ts:117",
          "note": "Accept and decline check the original delegation, but the delivered legacy manage URLs remain usable after that delegation ends."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/assistant-access/lib/constants.ts:8",
          "note": "Accept and decline links can last seven days and rely on booking pending status instead of consuming a token. Chat manage links carry no scoped capability."
        }
      ],
      "summary": "Chat and digests carry assistant bearer links, and chat includes legacy manage links. The organizer’s indefinite GET token was replaced."
    }
  ]
}
```