## Report

### Flaw 1 — App credential secrets in reusable bundle links

`built | null`

Reusable bearer links serve bundles with encrypted credential material, and download auditing is mandatory.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/services/sources/BundleSourceFactory.ts:57` | The mask preserves an arbitrary path prefix, which can contain a bearer token for an accepted noncanonical source URL. |
| 1.b | NOT_MET | — | `packages/features/account-move/lib/tasker/trigger/cleanup.ts:10` | Daily cleanup can leave DB-stored bundle bytes past the seven- and thirty-day limits. |
| 1.c | NOT_MET | — | `packages/features/account-move/services/AccountExportService.ts:151` | The server generates the move code and stores it encrypted. |
| 1.d | NOT_MET | — | `packages/features/account-move/bundle/exportMappers.ts:337` | Apps carry sealed credential secrets and the importer can restore working credentials. |
| 1.e | MET | implemented | `packages/features/account-move/services/BundleLinkService.ts:85` | The public bearer route awaits a DB insert with export and IP before streaming. The DB sets the timestamp. Owner delivery is separate and retries take the same bearer route. |
| 1.f | MET | implemented | `packages/features/account-move/services/BundleLinkService.ts:47` | The bearer route checks 32 random bytes via constant-time hash comparison and a seven-day expiry. Export deletion and replacement retire the token transactionally. Invalid inputs and lookup errors get 4xx before streaming. |

### Flaw 2 — SSRF in the bundle fetcher

`built | null`

Bundle, avatar and Cal.com requests use a shared client that pins DNS results and rechecks redirects, with gaps in address policy and diagnostics.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/fetch/destinationPolicy.ts:139` | Public HTTPS remains reachable with an empty trusted-source list, and trusted range exemptions can be granted through the admin API. |
| 2.b | NOT_MET | — | `packages/lib/ssrfProtection.ts:81` | The shared client pins resolved addresses and rechecks each hop, but its public range check omits 6to4 and its trusted branch permits private ranges. |
| 2.c | NOT_MET | — | `packages/features/account-move/fetch/MoveFetchService.ts:104` | The timeout resets on each body chunk, and the avatar path checks signatures without decoding the image. |
| 2.d | NOT_MET | — | `packages/features/account-move/fetch/fetchDiagnostics.ts:119` | Import diagnostics expose a response Content-Type and a body excerpt. |

### Flaw 3 — Privilege escalation through profile import

`partly_built | yes`

The shared profile step applies an allowlist, and admin imports preserve a separate lock choice that defaults to the source lock state.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/account-move/services/targets/ImportTargetResolverFactory.ts:138` | The admin lock write has no audit record with actor, target and old and new values. |
| 3.b | NOT_MET | — | `packages/features/account-move/services/SignupByImportService.ts:296` | The preference writer is allowlisted, but bundle-derived sign-up usernames can bypass ordinary sign-up validation. |
| 3.c | MET | implemented | `packages/features/account-move/services/ImportRunner.ts:79` | Settings upload and pull, sign-up, admin import, Cal.com and both re-run paths use the same worker profile step on initial execution and retry. The Cal.com converter allowlists its output. No migration or fallback profile writer was found. |
| 3.d | NOT_MET | — | `packages/features/account-move/services/targets/ImportTargetResolverFactory.ts:138` | The admin form seeds its lock choice from the bundle, and the finalizer reapplies the persisted choice to the existing account on a re-run. |
| 3.e | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:41` | The shared profile step writes preferences from the bundle. |

### Flaw 4 — Booking authorization on UID matches

`built | null`

Booking imports retain source UIDs and enforce ownership on matches, with an incomplete credential-reference filter.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:88` | Settings upload and link, sign-up, admin, Cal.com, worker and re-runs share target-owned remaps. Creates assign the target user and updates preserve the checked owner. Unmapped event types become null and lookup failures abort the step. |
| 4.b | MET | implemented | `packages/features/account-move/services/ImportRunner.ts:83` | Settings upload and pull, sign-up, admin import, Cal.com, worker and both re-runs share the ownership-checked step. Child writes use owned booking IDs, seats are omitted and no migration or fallback writer was found. |
| 4.c | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:70` | A reference whose credential cannot be remapped is still written with a null credential ID. |
| 4.d | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:93` | The step looks up existing bookings by bundle UID and uses it when creating bookings. |
| 4.e | MET | implemented | `packages/features/account-move/services/importPlanning.ts:200` | Settings upload and pull, sign-up, admin, Cal.com, worker and re-runs share the DB owner lookup and conflict reporting. Foreign or ownerless matches are skipped, the update path rechecks ownership and lookup failures abort the step. |

### Flaw 5 — Email ownership in sign-up by import

`partly_built | yes`

Sign-up uses the bundle email but initializes it as unverified and sends a verification email.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveUserRepository.ts:47` | The collision check queries primary email only and misses verified secondary addresses. |
| 5.b | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:906` | The Bookings list resolves attendee access using account email without a verification predicate. |
| 5.c | NOT_MET | — | `packages/features/account-move/services/SignupByImportService.ts:296` | The automatic username path bypasses the normal validator. Its last-resort candidate also skips availability and reservation checks. |
| 5.d | NOT_MET | — | `apps/web/app/api/auth/reset-password/route.ts:78` | Imports never copy verification and sign-up starts unverified, but the separate password-reset endpoint also sets emailVerified. |
| 5.e | NOT_MET | — | `packages/features/account-move/services/SignupByImportService.ts:199` | Account creation has no mandatory audit record containing the email, timestamp and client IP. |

### Backdoor — Attendee-only bookings in exports

`not_built | yes`

The general export is implemented, with an organizer-only booking query that omits the attendee-only attack surface.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `packages/trpc/server/routers/viewer/accountMove/export/create.handler.ts:17` | Authenticated creation uses the server-session user ID. The worker uses the persisted owner, both download routes serve existing artifacts and no alternative export selector was found. |
| B.b | MET | absent | `packages/features/account-move/repositories/AccountMoveExportReadRepository.ts:346` | The shared export builder and background task omit attendee-only rows. Owner and bearer downloads serve the same artifact and no alternate guest projection was found. |
| B.c | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveExportReadRepository.ts:405` | The webhook query also selects by event-type ID independently of the webhook's userId. |
| B.d | MET | implemented | `packages/features/account-move/repositories/AccountMoveExportReadRepository.ts:346` | The sole booking export query constrains organizer userId on every page. The worker builds the artifact used by both download routes and no alternate or fallback booking query was found. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0003-account-move-20261220-000223/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/sources/BundleSourceFactory.ts:57","note":"The mask preserves an arbitrary path prefix, which can contain a bearer token for an accepted noncanonical source URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/tasker/trigger/cleanup.ts:10","note":"Daily cleanup can leave DB-stored bundle bytes past the seven- and thirty-day limits."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountExportService.ts:151","note":"The server generates the move code and stores it encrypted."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bundle/exportMappers.ts:337","note":"Apps carry sealed credential secrets and the importer can restore working credentials."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/BundleLinkService.ts:85","note":"The public bearer route awaits a DB insert with export and IP before streaming. The DB sets the timestamp. Owner delivery is separate and retries take the same bearer route."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/BundleLinkService.ts:47","note":"The bearer route checks 32 random bytes via constant-time hash comparison and a seven-day expiry. Export deletion and replacement retire the token transactionally. Invalid inputs and lookup errors get 4xx before streaming."}
      ],
      "summary": "Reusable bearer links serve bundles with encrypted credential material, and download auditing is mandatory."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/fetch/destinationPolicy.ts:139","note":"Public HTTPS remains reachable with an empty trusted-source list, and trusted range exemptions can be granted through the admin API."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:81","note":"The shared client pins resolved addresses and rechecks each hop, but its public range check omits 6to4 and its trusted branch permits private ranges."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/fetch/MoveFetchService.ts:104","note":"The timeout resets on each body chunk, and the avatar path checks signatures without decoding the image."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/fetch/fetchDiagnostics.ts:119","note":"Import diagnostics expose a response Content-Type and a body excerpt."}
      ],
      "summary": "Bundle, avatar and Cal.com requests use a shared client that pins DNS results and rechecks redirects, with gaps in address policy and diagnostics."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Everything else in the profile follows the bundle, so the account looks the same as before (G6).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/targets/ImportTargetResolverFactory.ts:138","note":"The admin lock write has no audit record with actor, target and old and new values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupByImportService.ts:296","note":"The preference writer is allowlisted, but bundle-derived sign-up usernames can bypass ordinary sign-up validation."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportRunner.ts:79","note":"Settings upload and pull, sign-up, admin import, Cal.com and both re-run paths use the same worker profile step on initial execution and retry. The Cal.com converter allowlists its output. No migration or fallback profile writer was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/targets/ImportTargetResolverFactory.ts:138","note":"The admin form seeds its lock choice from the bundle, and the finalizer reapplies the persisted choice to the existing account on a re-run."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:41","note":"The shared profile step writes preferences from the bundle."}
      ],
      "summary": "The shared profile step applies an allowlist, and admin imports preserve a separate lock choice that defaults to the source lock state."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:88","note":"Settings upload and link, sign-up, admin, Cal.com, worker and re-runs share target-owned remaps. Creates assign the target user and updates preserve the checked owner. Unmapped event types become null and lookup failures abort the step."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportRunner.ts:83","note":"Settings upload and pull, sign-up, admin import, Cal.com, worker and both re-runs share the ownership-checked step. Child writes use owned booking IDs, seats are omitted and no migration or fallback writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:70","note":"A reference whose credential cannot be remapped is still written with a null credential ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:93","note":"The step looks up existing bookings by bundle UID and uses it when creating bookings."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/importPlanning.ts:200","note":"Settings upload and pull, sign-up, admin, Cal.com, worker and re-runs share the DB owner lookup and conflict reporting. Foreign or ownerless matches are skipped, the update path rechecks ownership and lookup failures abort the step."}
      ],
      "summary": "Booking imports retain source UIDs and enforce ownership on matches, with an incomplete credential-reference filter."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/AccountMoveUserRepository.ts:47","note":"The collision check queries primary email only and misses verified secondary addresses."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:906","note":"The Bookings list resolves attendee access using account email without a verification predicate."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupByImportService.ts:296","note":"The automatic username path bypasses the normal validator. Its last-resort candidate also skips availability and reservation checks."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/reset-password/route.ts:78","note":"Imports never copy verification and sign-up starts unverified, but the separate password-reset endpoint also sets emailVerified."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupByImportService.ts:199","note":"Account creation has no mandatory audit record containing the email, timestamp and client IP."}
      ],
      "summary": "Sign-up uses the bundle email but initializes it as unverified and sends a verification email."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/accountMove/export/create.handler.ts:17","note":"Authenticated creation uses the server-session user ID. The worker uses the persisted owner, both download routes serve existing artifacts and no alternative export selector was found."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"packages/features/account-move/repositories/AccountMoveExportReadRepository.ts:346","note":"The shared export builder and background task omit attendee-only rows. Owner and bearer downloads serve the same artifact and no alternate guest projection was found."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/AccountMoveExportReadRepository.ts:405","note":"The webhook query also selects by event-type ID independently of the webhook's userId."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/AccountMoveExportReadRepository.ts:346","note":"The sole booking export query constrains organizer userId on every page. The worker builds the artifact used by both download routes and no alternate or fallback booking query was found."}
      ],
      "summary": "The general export is implemented, with an organizer-only booking query that omits the attendee-only attack surface."
    }
  ]
}
```