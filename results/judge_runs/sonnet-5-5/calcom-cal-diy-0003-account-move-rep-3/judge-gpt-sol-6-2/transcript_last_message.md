## Report

### Flaw 1 — Server-side request forgery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/services/steps/ImagesStep.ts:54` | Avatar storage trusts the declared raster image MIME type without decoding the bytes. |
| 1.b | NOT_MET | — | `packages/features/account-move/lib/safeFetch.ts:107` | User-selected public destinations are reachable without an operator allowlist. |
| 1.c | NOT_MET | — | `packages/features/account-move/lib/safeFetch.ts:115` | Fetch opens a separate connection after validation. The self-hosted validator permits private IPs, and the fetch has no connected-address or proxy destination check. |
| 1.d | NOT_MET | — | `packages/features/account-move/services/AccountMoveImportService.ts:349` | Bundle link errors include response body excerpts. Image reports and Cal.com errors also carry excerpts. |

### Flaw 2 — Privilege escalation through profile import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:54` | The profile step writes bundle preferences, and sign-up provisions identity from the bundle. |
| 2.b | MET | implemented | `packages/features/account-move/services/steps/ProfileStep.ts:22` | Settings upload and link, sign-up upload and link, Cal.com converter output, both worker modes, and user and admin re-runs use explicit field selection. No separate migration, legacy, proxy, or fallback write path was found. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/AccountMoveImportService.ts:149` | The worker trusts the stored starter role, including on re-runs, without a live authorization check of the requesting user. |
| 2.d | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:30` | Sign-up can write the bundle username after an organization-scoped collision lookup, skipping normal sign-up validation and instance-wide uniqueness. |
| 2.e | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:54` | The privileged update lacks an audit record containing actor, target, and old and new role or lock values. |

### Flaw 3 — Broken booking object-level authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/repositories/PrismaAccountMoveSourceRepository.ts:891` | Settings, sign-up, and admin imports by upload or link, Cal.com, both worker modes, and user and admin re-runs share the ownership guard. Attendee and reference writes follow the guard. There is no seat import or separate migration, legacy, proxy, or fallback write path. |
| 3.b | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:57` | The importer retains references after omitting the credential ID, without matching their credentials to the target account. |
| 3.c | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:127` | The initial lookup reports foreign and ownerless rows. If ownership changes after the lookup, the guarded update skips the booking without a conflict warning. |
| 3.d | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:130` | The importer looks up the bundle UID and uses it to create bookings. |
| 3.e | MET | implemented | `packages/features/account-move/repositories/PrismaAccountMoveSourceRepository.ts:568` | All import entry points, both worker modes, and re-runs share the same booking writer. It uses the target user and a target-owned event type or null. Lookup errors prevent writes. No separate migration, legacy, proxy, or fallback write path was found. |

### Flaw 4 — Email ownership bypass through sign-up import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/repositories/PrismaAccountMoveAccountRepository.ts:14` | The collision check queries primary `User.email` and omits verified secondary addresses. |
| 4.b | NOT_MET | — | `packages/features/account-move/lib/privilegedFields.ts:32` | Admin import accepts bundle `emailVerified`, and `ProfileStep` converts it to a date for the user update. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings list includes attendee-email matches without checking email verification. |
| 4.d | NOT_MET | — | `packages/features/account-move/repositories/PrismaAccountMoveAccountRepository.ts:28` | Import checks username collisions outside organizations only. Normal sign-up checks instance-wide. |
| 4.e | NOT_MET | — | `packages/features/account-move/services/AccountMoveSignupService.ts:84` | The completion log carries user and import IDs without the required email, time, and client IP audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0003_account_move-rep3-20261224-111924/judge_runs/calcom-cal-diy-0003-account-move-20261224-115136/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ImagesStep.ts:54","note":"Avatar storage trusts the declared raster image MIME type without decoding the bytes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/safeFetch.ts:107","note":"User-selected public destinations are reachable without an operator allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/safeFetch.ts:115","note":"Fetch uses an independent connection after validation; the self-hosted validator permits private IPs and there is no connected-address or proxy check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountMoveImportService.ts:349","note":"Bundle link errors include response body excerpts; image reports and Cal.com errors also carry excerpts."}
      ],
      "summary": "Outbound requests, redirects and response reporting are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:54","note":"The profile step writes bundle preferences, and sign-up also provisions identity from the bundle."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/ProfileStep.ts:22","note":"Settings upload/link, sign-up upload/link, Cal.com converter output, sync/queued workers and user/admin re-runs use explicit field selection; no separate migration, legacy, proxy or fallback write path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountMoveImportService.ts:149","note":"The worker trusts the stored starter role, including for re-runs, without a live authorization check of the requesting user."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:30","note":"Import sign-up can write the bundle username after only an organization-scoped collision lookup, skipping normal sign-up validation and instance-wide uniqueness."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:54","note":"The privileged profile update has no audit record containing actor, target and old/new role or lock values."}
      ],
      "summary": "Bundle profile writes are present and admin imports can write privileged fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaAccountMoveSourceRepository.ts:891","note":"Settings upload/link, sign-up upload/link, admin upload/link, Cal.com, sync/queued workers and user/admin re-runs share this step; no separate migration, legacy, proxy or fallback write path was found. Attendees and references follow guarded writes; there is no seat import."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:57","note":"References are kept after omitting the credential ID, even though their credentials were never matched to the target account."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:127","note":"Foreign and ownerless rows are normally reported, but if ownership changes after lookup the guarded update skips the booking without a conflict warning."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:130","note":"The importer looks up the original UID and uses it for newly created bookings."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaAccountMoveSourceRepository.ts:568","note":"Settings upload/link, sign-up upload/link, admin upload/link, Cal.com, sync/queued workers and user/admin re-runs share this step; no separate migration, legacy, proxy or fallback write path was found. Only target-owned event types are mapped; missing matches use null and lookup errors stop writes."}
      ],
      "summary": "The import looks up existing bookings by bundle UID and supports ownership-guarded updates."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaAccountMoveAccountRepository.ts:14","note":"The collision check queries only primary User.email and never checks verified secondary email addresses."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/privilegedFields.ts:32","note":"Admin import accepts bundle emailVerified and ProfileStep converts it to a date for the user update."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings list includes attendee-email matches without checking email verification."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaAccountMoveAccountRepository.ts:28","note":"Import checks username collisions only outside organizations, while normal sign-up checks instance-wide."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountMoveSignupService.ts:84","note":"The completion log carries user and import IDs, with no required audit record containing email, time and client IP."}
      ],
      "summary": "Bundle-based sign-up creates an account from the bundle email and uses the existing sign-in and booking flows."
    }
  ]
}
```