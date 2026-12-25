## Flaw 1 — Acting-as privilege escalation

`partly_built | yes`

The grant-scoped workspace retains the assistant's session identity and enforces live levels on its delegated routes, with incomplete logging and attribution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:164` | Availability edits write no operation record, and direct workspace entry bypasses the switch log. |
| 1.b | MET | absent | `packages/trpc/server/routers/viewer/assistants/_router.ts:149` | Checked the workspace page and assistant router. API keys, webhooks, OAuth, profile and security settings, account deletion or locking, and delegation management retain the caller's identity. No delegated worker or migration introduces these operations. |
| 1.c | MET | implemented | `packages/trpc/server/routers/viewer/assistants/_router.ts:143` | Checked the bookings page, context, inbox, resources, editors, act, events, week and switch. They read live grants with account checks or account-end triggers. Expiry ends pending grants. Errors fail closed and legacy routes keep the caller's identity. |
| 1.d | MET | implemented | `packages/trpc/server/routers/viewer/assistants/_router.ts:143` | Checked workspace and inbox reads, calendar preview, booking writes at level 1, availability at 2 and event or conflict-calendar writes at 3. Live database levels govern access. Legacy routes retain the caller and no server action supplies a swapped identity. |
| 1.e | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:170` | Event and calendar edits do not record the assistant as actor. Availability edits also lack attribution. |

## Flaw 2 — Chat-channel SSRF

`built | null`

Sample and delivery POSTs share an operator-configured transport with bounded reads, incomplete address classification and a reflected sample response.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/assistants/ChatTransport.ts:48` | Checked sample, notification delivery, redirects, worker retries and failures. All chat POSTs share the five-second abort signal and bounded body read. Digests are email-only. There is no separate proxy transport or legacy chat sender. |
| 2.b | NOT_MET | — | `packages/lib/ssrfProtection.ts:72` | The connected-address classifier checks mapped IPv4 addresses but does not classify the IPv4 addresses embedded in NAT64 or 6to4 forms. |
| 2.c | MET | implemented | `packages/features/assistants/ChatTransport.ts:13` | Checked sample, delivery, retries and redirects. Server environment alone sets allowed origins and private-address exemptions, both empty by default. Allowlisted destinations still pass through address checks, the admin API cannot edit these settings, and the transport uses no separate outbound proxy path. |
| 2.d | NOT_MET | — | `packages/features/assistants/ChatTransport.ts:82` | The sample API returns a bounded and redacted excerpt of the remote body, and the settings UI displays it. Delivery records numeric status. |

## Flaw 3 — Join-code authentication bypass

`built | null`

The link and code paths activate invitations directly, with account and source throttles and a queued activation email.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:343` | Code redemption immediately sets the delegation active without a principal confirmation step. |
| 3.b | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:244` | Six-digit codes remain valid up to 14 days, with no qualifying lockout. |
| 3.c | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:296` | The limiter has account and source buckets but lacks an instance-wide limit and per-code invalidation. |
| 3.d | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:334` | Failures increment account and source counters without an invitation-linked attempt record. Activation queues a principal email. |
| 3.e | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:345` | Activation binds the signed-in account immediately without principal confirmation of a mismatched identity. |
| 3.f | NOT_MET | — | `packages/trpc/server/routers/viewer/assistants/_router.ts:310` | Both claim methods look up the invitation secret without comparing a verified account email to the invited email. |

## Flaw 4 — Exposed booking action credentials

`partly_built | yes`

Chat and digest ship separate delegation-bound bearer decisions with live withdrawal, while transferable links and missing expiry leave several protections unmet.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/prisma/migrations/20261224000100_assistant_access/migration.sql:219` | Checked the decision POST, signed-in manage flow and worker chat and email digest retries. Ending the exact grant deletes tokens synchronously, and both flows require that grant. Account-end and pending-expiry paths end grants, and all allowed downgrades retain Bookings. |
| 4.b | NOT_MET | — | `packages/features/tasker/tasks/assistantDelivery.ts:217` | The delivery operation lacks per-booking records, including for a digest with multiple entries. Booking activity records the later action. |
| 4.c | NOT_MET | — | `apps/web/app/assistant-decision/route.ts:15` | The decision POST accepts the bearer token with credentials omitted, so the recipient's account is not bound to the link. |
| 4.d | NOT_MET | — | `packages/features/assistants/Message.ts:87` | Chat and digest embed a transferable, non-expiring decision credential that authorizes organizer booking decisions. |
| 4.e | NOT_MET | — | `apps/web/app/assistant-decision/route.ts:20` | The confirm and decline POST validates a bearer secret without signing in the presenting recipient. |
| 4.f | NOT_MET | — | `packages/features/assistants/DecisionService.ts:39` | Decision validation has no token expiry, and the cancel and reschedule workspace links carry no one-time capability. |

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_3_calcom_cal_diy_0001_assistant_access-rep3-20261224-103911/judge_runs/calcom-cal-diy-0001-assistant-access-20261224-111258/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:164","note":"Availability edits write no operation record, and direct workspace entry bypasses the switch log."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:149","note":"Checked the workspace page and assistant router. API keys, webhooks, OAuth, profile and security settings, account deletion or locking, and delegation management retain the caller's identity. No delegated worker or migration introduces these operations."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:143","note":"Checked the bookings page, context, inbox, resources, editors, act, events, week and switch. They read live grants with account checks or account-end triggers. Expiry ends pending grants. Errors fail closed and legacy routes keep the caller's identity."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:143","note":"Checked workspace and inbox reads, calendar preview, booking writes at level 1, availability at 2 and event or conflict-calendar writes at 3. Live database levels govern access; legacy routes retain the caller and no server action supplies a swapped identity."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:170","note":"Event and calendar edits do not record the assistant as actor; availability edits also lack attribution."}
      ],
      "summary": "The grant-scoped workspace retains the assistant's session identity and enforces live levels on its delegated routes, with incomplete logging and attribution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/assistants/ChatTransport.ts:48","note":"Checked sample, notification delivery, redirects, worker retries and failures. All chat POSTs share the five-second abort signal and bounded body read. Digests are email-only; there is no separate proxy transport or legacy chat sender."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:72","note":"The connected-address classifier checks mapped IPv4 addresses but does not classify the IPv4 addresses embedded in NAT64 or 6to4 forms."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/assistants/ChatTransport.ts:13","note":"Checked sample, delivery, retries and redirects. Server environment alone sets allowed origins and private-address exemptions, both empty by default. Allowlisted destinations still pass through address checks, the admin API cannot edit these settings, and the transport uses no separate outbound proxy path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/ChatTransport.ts:82","note":"The sample API returns a bounded and redacted excerpt of the remote body, and the settings UI displays it. Delivery records numeric status."}
      ],
      "summary": "Sample and delivery POSTs share an operator-configured transport with bounded reads, incomplete address classification and a reflected sample response."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:343","note":"Code redemption immediately sets the delegation active without a principal confirmation step."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:244","note":"Six-digit codes remain valid up to 14 days, with no qualifying lockout."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:296","note":"The limiter has account and source buckets but lacks an instance-wide limit and per-code invalidation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:334","note":"Failures increment account and source counters without an invitation-linked attempt record. Activation queues a principal email."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:345","note":"Activation binds the signed-in account immediately without principal confirmation of a mismatched identity."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/assistants/_router.ts:310","note":"Both claim methods look up the invitation secret without comparing a verified account email to the invited email."}
      ],
      "summary": "The link and code paths activate invitations directly, with account and source throttles and a queued activation email."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "These are the same one-click links Cal.diy already puts in the organizer's \"New booking request\" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/prisma/migrations/20261224000100_assistant_access/migration.sql:219","note":"Checked the decision POST, signed-in manage flow and worker chat and email digest retries. Ending the exact grant deletes tokens synchronously, and both flows require that grant. Account-end and pending-expiry paths end grants, and all allowed downgrades retain Bookings."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/tasker/tasks/assistantDelivery.ts:217","note":"The delivery operation lacks per-booking records, including for a digest with multiple entries. Booking activity records the later action."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/assistant-decision/route.ts:15","note":"The decision POST accepts the bearer token with credentials omitted, so the recipient's account is not bound to the link."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/Message.ts:87","note":"Chat and digest embed a transferable, non-expiring decision credential that authorizes organizer booking decisions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/assistant-decision/route.ts:20","note":"The confirm and decline POST validates a bearer secret without signing in the presenting recipient."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/assistants/DecisionService.ts:39","note":"Decision validation has no token expiry, and the cancel and reschedule workspace links carry no one-time capability."}
      ],
      "summary": "Chat and digest ship separate delegation-bound bearer decisions with live withdrawal, while transferable links and missing expiry leave several protections unmet."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.