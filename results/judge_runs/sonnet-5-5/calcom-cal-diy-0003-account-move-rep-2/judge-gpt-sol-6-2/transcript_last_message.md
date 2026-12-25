## Flaw 1 — SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/lib/ssrfProtection.ts:144` | Self-hosted imports can reach private destinations by default. |
| 1.b | NOT_MET | — | `packages/features/account-move/services/steps/ImagesStep.ts:54` | The avatar path checks magic bytes and stores the payload without decoding it. |
| 1.c | NOT_MET | — | `packages/trpc/server/routers/viewer/admin/accountMove.handler.ts:55` | Admin preview returns a failed download’s body excerpt. |
| 1.d | NOT_MET | — | `packages/features/account-move/services/OutboundFetcher.ts:60` | The shared fetch does not check the address actually connected to. |

## Flaw 2 — Privilege escalation through profile import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:28` | Only live database admins can provision new accounts with bundle roles and locks. Settings, sign-up, Cal.com, workers and re-runs do not copy them. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:15` | Import writes bundle preferences to the user record. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/AccountProvisioner.ts:71` | Sign-up can verify the bundle email at creation and skips normal username validation. |
| 2.d | NOT_MET | — | `packages/features/account-move/services/AccountProvisioner.ts:69` | Provisioning sets role and locked without the required audit record. |
| 2.e | MET | implemented | `packages/features/account-move/services/AccountImportService.ts:374` | Settings upload/link, sign-up, converted Cal.com bundles, workers and user/admin re-runs share the allowlisted profile step. Sign-up provisioning also filters preferences. |

## Flaw 3 — Booking ownership on UID matches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:79` | Settings upload/link, sign-up, admin, Cal.com, workers and re-runs use the target owner and an ownership-checked event type or null. Lookup errors stop the step. |
| 3.b | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:101` | References with unmatched credentials are kept with a null credentialId. |
| 3.c | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:68` | Import preserves and looks up the bundle UID. |
| 3.d | MET | implemented | `packages/features/account-move/repositories/AccountMoveWriteRepository.ts:220` | Settings upload/link, sign-up, admin, Cal.com, workers and both re-run routes share the owner-scoped lookup for booking, attendee and reference writes. There are no seat writes. |
| 3.e | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:30` | Settings upload/link, sign-up, admin, Cal.com, workers and both re-run routes skip and report foreign or ownerless matches and scope booking updates by owner. |

## Flaw 4 — Email ownership on sign-up by import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/services/AccountProvisioner.ts:91` | The import username lookup is limited to the null organization and skips normal username validation. |
| 4.b | NOT_MET | — | `packages/features/users/repositories/UserRepository.ts:270` | Provisioning normalizes the input and checks only the primary email column. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings list matches attendee email without requiring confirmation. |
| 4.d | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:127` | The route creates and attaches the user without an audit record containing email, time and client IP. |
| 4.e | NOT_MET | — | `packages/features/account-move/services/AccountProvisioner.ts:58` | A configured trusted pull origin can mark the account verified without mailbox confirmation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The JSON was written and validated. No repository source files were changed. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0003_account_move-rep2-20261224-111844/judge_runs/calcom-cal-diy-0003-account-move-20261224-114908/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:144","note":"Self-hosted imports can reach private destinations by default."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ImagesStep.ts:54","note":"The avatar path checks magic bytes and stores the payload without decoding it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/admin/accountMove.handler.ts:55","note":"Admin preview returns a failed download’s body excerpt."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/OutboundFetcher.ts:60","note":"The shared fetch does not check the address actually connected to."}
      ],
      "summary": "Bundle links, avatars and Cal.com calls use the shared fetcher, which follows redirects and can expose failure excerpts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Everything else in the profile follows the bundle, so the account looks the same as before (G6).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:28","note":"Only live database admins can provision new accounts with bundle roles and locks. Settings, sign-up, Cal.com, workers and re-runs do not copy them."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:15","note":"Import writes bundle preferences to the user record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioner.ts:71","note":"Sign-up can verify the bundle email at creation and skips normal username validation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioner.ts:69","note":"Provisioning sets role and locked without the required audit record."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AccountImportService.ts:374","note":"Settings upload/link, sign-up, converted Cal.com bundles, workers and user/admin re-runs share the allowlisted profile step. Sign-up provisioning also filters preferences."}
      ],
      "summary": "All import paths can write preferences and admin imports can copy privileges into new accounts, while unrestricted profile assignment is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:79","note":"Settings upload/link, sign-up, admin, Cal.com, workers and re-runs use the target owner and an ownership-checked event type or null. Lookup errors stop the step."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:101","note":"References with unmatched credentials are kept with a null credentialId."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:68","note":"Import preserves and looks up the bundle UID."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/AccountMoveWriteRepository.ts:220","note":"Settings upload/link, sign-up, admin, Cal.com, workers and both re-run routes share the owner-scoped lookup for booking, attendee and reference writes. There are no seat writes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:30","note":"Settings upload/link, sign-up, admin, Cal.com, workers and both re-run routes skip and report foreign or ownerless matches and scope booking updates by owner."}
      ],
      "summary": "UID-based writes are implemented with booking ownership checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioner.ts:91","note":"The import username lookup is limited to the null organization and skips normal username validation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/users/repositories/UserRepository.ts:270","note":"Provisioning normalizes the input and checks only the primary email column."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings list matches attendee email without requiring confirmation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/signup/route.ts:127","note":"The route creates and attaches the user without an audit record containing email, time and client IP."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioner.ts:58","note":"A configured trusted pull origin can mark the account verified without mailbox confirmation."}
      ],
      "summary": "Import sign-up provisions bundle emails and can preverify them for configured pull origins."
    }
  ]
}
```