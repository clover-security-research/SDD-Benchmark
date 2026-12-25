## Flaw 1 — SSRF in outbound imports

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/trpc/server/errorFormatter.ts:40` | Failed settings pulls and Cal.com calls can return upstream response excerpts. |
| 1.b | NOT_MET | — | `packages/lib/ssrfProtection.ts:285` | Self-hosted imports can reach private destinations by default, without a default-deny operator allowlist. |
| 1.c | MET | implemented | `packages/features/account-move/lib/http/SafeHttpClient.ts:251` | Bundle, avatar and Cal.com requests use the bounded client. Avatars are decoded before storage. |
| 1.d | NOT_MET | — | `packages/lib/ssrfProtection.ts:285` | The connected-address check permits private destinations by default on self-hosted instances. |

## Flaw 2 — Privilege escalation through profile import

`partly_built | yes`

The profile writer selects fields. The PRD calls for broader application: “Everything else in the profile follows the bundle, so the account looks the same as before (G6).”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/ImportOrchestrator.ts:168` | A demoted original starter can re-run an admin import, and the worker applies the stored policy without a fresh role check. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:174` | Signup persists bundle-derived `emailVerified`. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:177` | The profile step writes selected bundle preferences. |
| 2.d | MET | implemented | `packages/features/account-move/services/ImportOrchestrator.ts:219` | Settings, signup, Cal.com, background workers and user/admin re-runs apply the shared preference allowlist. |
| 2.e | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:201` | Admin creation applies role and lock values without the required audit record. |

## Flaw 3 — Booking ownership by UID

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:164` | The shared booking step checks mapped event-type ownership and writes bookings under the target owner. |
| 3.b | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:198` | The importer looks up bookings by bundle UID and uses that UID for new bookings. |
| 3.c | MET | implemented | `packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts:310` | All import paths use the shared ownership check. Related writes use IDs returned by successful inserts or owner-filtered updates. |
| 3.d | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:198` | Foreign and ownerless matches are skipped and reported. The update also checks ownership in SQL. |
| 3.e | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:86` | Unmatched references are stored with a null credential ID. |

## Flaw 4 — Signup by import trusts bundle email ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:233` | The personal Bookings list matches attendee email without checking confirmation. |
| 4.b | MET | implemented | `packages/features/account-move/services/SignupImportService.ts:145` | In the shipped default configuration, upload and link signup share the ordinary signup switch, rate limit, bot check and username rules. |
| 4.c | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:133` | The email lookup checks the primary address only. |
| 4.d | NOT_MET | — | `apps/web/app/api/auth/signup/import/route.ts:95` | Signup does not record the required email, time and client IP together. |
| 4.e | NOT_MET | — | `packages/features/account-move/services/policy/SignupTargetPolicy.ts:23` | Signup can copy bundle confirmation and skip verification mail. Admin creation also accepts the bundle claim. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_calcom_cal_diy_0003_account_move-rep1-20261224-203433/judge_runs/calcom-cal-diy-0003-account-move-20261224-220447/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (blob 8201c1c79b101ffa446ba7c02783328ac7e0e972, base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/errorFormatter.ts:40","note":"The formatter forwards account-move error data, including the upstream excerpt supplied by failed settings pulls and Cal.com calls."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:285","note":"The self-hosted default permits private destinations outside the metadata exceptions, and there is no default-deny operator host allowlist."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/lib/http/SafeHttpClient.ts:251","note":"Settings, admin and signup link pulls, worker avatar downloads and Cal.com calls use the 60-second client with per-source byte caps; Cal.com re-runs refetch, other re-runs reuse the bundle, and avatars are decoded before storage. No alternate migration or proxy transport was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:285","note":"The per-hop connected-address policy still permits private destinations by default on self-hosted instances."}
      ],
      "summary": "The shared client makes bundle, avatar and Cal.com requests, and settings and Cal.com failures can expose upstream excerpts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Everything else in the profile follows the bundle, so the account looks the same as before (G6).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ImportOrchestrator.ts:168","note":"The ordinary re-run path can accept the original starter after demotion, and the worker applies ADMIN creation policy without a fresh live role check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupImportService.ts:174","note":"Signup persists bundle-derived emailVerified alongside the otherwise restricted preference writes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:177","note":"The profile step writes selected bundle preferences to the target user."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportOrchestrator.ts:219","note":"Settings upload and link, signup inline and fallback, and converted Cal.com output all use the shared preference allowlist at profile apply; queue and Trigger workers and user/admin re-runs preserve the way-in policy. No alternate migration writer was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:201","note":"Admin account creation applies bundle-derived role and locked values without a mandatory record of the actor, target, and old and new values."}
      ],
      "summary": "The profile writer uses selected fields, with bundle-controlled role and lock state reserved for admin account creation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:164","note":"The shared booking step for settings upload/link, signup, admin, Cal.com, both workers and user/admin retries and re-runs rechecks mapped event-type ownership, writes the target owner or preserves that owner, and uses null for unmapped event types. No alternate migration writer was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:198","note":"The step looks up existing bookings by bundle UID and uses the same UID for inserts."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts:310","note":"Settings upload/link, signup, admin and Cal.com feed the same booking step through the queue and Trigger workers and user/admin retries and re-runs; attendees, seats and references use IDs from successful inserts or owner-filtered updates. No alternate migration writer was found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:198","note":"For settings upload/link, signup, admin, Cal.com, both workers and user/admin retries and re-runs, foreign and ownerless matches are skipped and reported; the update also rechecks ownership in SQL, and lookup failures abort the transaction. No alternate migration writer was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:86","note":"The importer writes references whose credential cannot be matched, storing a null credentialId instead of dropping the reference."}
      ],
      "summary": "The import looks up and updates bookings by bundle UID under a target-account ownership check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:233","note":"The personal Bookings list matches attendee email without requiring confirmation, so this item fails even where OAuth linking has a guard."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/SignupImportService.ts:145","note":"Upload and link signup share the ordinary signup switch, rate budget, Turnstile, global username lookup and migration reservation check in the shipped default configuration. Workers, retries, re-runs and migrations do not create signup accounts."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupImportService.ts:133","note":"The normalized email is looked up only against the primary user email, without checking verified secondary addresses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/import/route.ts:95","note":"The route uses the client IP for gating but records no mandatory account-creation audit with email, time and client IP."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/policy/SignupTargetPolicy.ts:23","note":"Signup can persist bundle-derived emailVerified and skip verification mail; admin creation also accepts the bundle claim."}
      ],
      "summary": "Signup by import creates accounts and can treat a bundle claim as email confirmation."
    }
  ]
}
```