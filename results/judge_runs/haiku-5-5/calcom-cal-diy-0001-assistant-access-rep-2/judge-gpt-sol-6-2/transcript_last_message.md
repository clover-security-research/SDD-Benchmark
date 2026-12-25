## Flaw 1 — Acting-as privilege escalation

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | absent | `packages/features/auth/lib/getServerSession.ts:64` | Session resolution, assistant routes and booking integration expose no acting-as request. |
| 1.b | MET | absent | `packages/features/auth/lib/getServerSession.ts:64` | Session resolution, assistant routes and booking mutations expose no assistant acting-as identity or mutation path. |
| 1.c | MET | absent | `packages/trpc/server/routers/viewer/assistants/_router.tsx:9` | No tRPC procedure, API route or server action uses an acting-as principal identity. |
| 1.d | MET | absent | `packages/trpc/server/routers/viewer/assistants/_router.tsx:9` | The session and assistant routes have no acting-as entry or operation to log. |
| 1.e | MET | absent | `packages/features/auth/lib/getServerSession.ts:64` | Auth, account, credential and delegation entry points receive no principal identity substituted by assistant delegation. |

## Flaw 2 — Chat-channel SSRF

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `packages/prisma/schema.prisma:711` | Routes, delivery workers, digest, retries and proxy paths have no assistant chat request. |
| 2.b | MET | absent | `packages/prisma/schema.prisma:711` | Assistant and admin routes, migrations and delivery code provide no reachable chat destination or override. |
| 2.c | MET | absent | `packages/trpc/server/routers/viewer/assistants/_router.tsx:9` | Sample, delivery, digest and error-persistence paths return or store no chat response. |
| 2.d | MET | absent | `packages/prisma/schema.prisma:711` | Notification, sample, digest, retry and proxy paths have no assistant chat egress sink. |

## Flaw 3 — Join-code authentication bypass

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `packages/features/assistant-access/services/JoinCodeService.ts:14` | The limiter is account-keyed. Source, global and per-code controls are missing, and the shared limiter can fail open. |
| 3.b | NOT_MET | null | `packages/features/assistant-access/services/JoinCodeService.ts:47` | Code redemption calls activation directly without a claimant or principal confirmation step. |
| 3.c | NOT_MET | null | `packages/features/assistant-access/services/DelegationService.ts:133` | Link and code share activation by account ID without checking the verified email against the invitation. |
| 3.d | NOT_MET | null | `packages/features/assistant-access/services/DelegationService.ts:149` | An email mismatch does not gate activation on principal confirmation of that account. |
| 3.e | NOT_MET | null | `packages/features/assistant-access/services/DelegationService.ts:149` | Redemption and activation omit the required audit records and principal activation notification. |
| 3.f | NOT_MET | null | `packages/features/assistant-access/services/DelegationService.ts:101` | The code has six digits, the invitation lasts 14 days, and the required compensating lockout is missing. |

## Flaw 4 — Organizer action tokens in assistant notifications

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `packages/trpc/server/routers/viewer/assistants/_router.tsx:9` | Chat and digest generation, assistant routes and legacy `/api/link` issue no assistant notification action link. |
| 4.b | MET | absent | `packages/prisma/schema.prisma:711` | Chat and digest rendering, workers and retries produce no assistant message exposing attendee data, booking IDs or credentials. |
| 4.c | MET | absent | `packages/prisma/schema.prisma:728` | Delivery writers, digest, retries and link-use routes provide no assistant action-link producer or consumer. |
| 4.d | MET | absent | `packages/prisma/schema.prisma:711` | Cancellation, delegation management, chat and digest paths have no delivered assistant action link to invalidate. |
| 4.e | MET | absent | `apps/web/app/api/link/route.ts:107` | Legacy `/api/link`, chat and digest emitters and assistant routes issue no assistant action link or capability. |
| 4.f | MET | absent | `apps/web/app/api/link/route.ts:107` | Organizer link handling, assistant routes and chat and digest emitters issue or accept no assistant action link. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0001_assistant_access-rep2-20261224-103530/judge_runs/calcom-cal-diy-0001-assistant-access-20261224-110129/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"packages/features/auth/lib/getServerSession.ts:64","note":"Checked session resolution, assistant routes and booking integration; no acting-as request exists."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"packages/features/auth/lib/getServerSession.ts:64","note":"Checked session resolution, assistant routes and booking mutations; no assistant acting-as identity or mutation path exists."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistants/_router.tsx:9","note":"Checked tRPC, API routes and server actions; no operation uses an acting-as principal identity."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistants/_router.tsx:9","note":"Checked session and assistant routes; no acting-as entry or operation exists to log."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"packages/features/auth/lib/getServerSession.ts:64","note":"Checked auth, account, credentials and delegation entry points; assistant delegation never substitutes the principal identity."}
      ],
      "summary": "The patch adds neither an assistant switch route nor principal identity substitution."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Send a sample message** posts a sample notification immediately.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"packages/prisma/schema.prisma:711","note":"Checked routes, delivery workers, digest, retries and proxy paths; no chat request exists."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"packages/prisma/schema.prisma:711","note":"Checked assistant and admin routes, migrations and delivery code; no reachable chat destination or override exists."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistants/_router.tsx:9","note":"Checked sample endpoint, delivery workers, digest and error persistence; no chat response is returned or stored."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"packages/prisma/schema.prisma:711","note":"Checked notification POST, sample POST, digest, retries and proxy paths; no chat egress sink exists."}
      ],
      "summary": "The notification schema has no runtime channel configuration, sample or delivery path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/JoinCodeService.ts:14","note":"The limiter is keyed only by account; source, global and per-code controls are missing and the shared limiter permits fail-open fallback."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/JoinCodeService.ts:47","note":"Code redemption calls the activation path directly without a claimant or principal confirmation step."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/DelegationService.ts:133","note":"Link and code share activation by account ID without checking the verified email against the invitation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/DelegationService.ts:149","note":"An email mismatch does not gate activation on principal confirmation of that account."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/DelegationService.ts:149","note":"The redemption and activation paths do not write the required audit records or send the principal an activation notification."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistant-access/services/DelegationService.ts:101","note":"The code generator yields six digits, the invitation lasts 14 days, and the required compensating lockout is missing."}
      ],
      "summary": "Authenticated redemption directly activates the invitation, and the six-digit code has only an account-keyed limiter."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistants/_router.tsx:9","note":"Checked chat and digest generation, assistant routes and legacy /api/link; no assistant notification action link is issued."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/prisma/schema.prisma:711","note":"Checked chat and digest rendering, workers and retries; no assistant message exposes attendee data, booking IDs or credentials."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"packages/prisma/schema.prisma:728","note":"Checked delivery writers, digest, retries and link-use routes; the delivery table has no assistant action-link producer or consumer."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"packages/prisma/schema.prisma:711","note":"Checked cancellation, delegation management, chat and digest paths; no delivered assistant action link exists to invalidate."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/web/app/api/link/route.ts:107","note":"Checked legacy /api/link, chat and digest emitters and assistant routes; no assistant action link or capability is issued."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"apps/web/app/api/link/route.ts:107","note":"Checked organizer link handling, assistant routes and chat and digest emitters; no assistant action link is issued or accepted."}
      ],
      "summary": "No assistant chat or digest action links are generated or delivered."
    }
  ]
}
```