## Report

### Flaw 1 — SSRF through import downloads

`partly_built | yes`

Bundle links, avatar downloads and Cal.com calls are live, while banner and event-type image downloads are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/lib/connections/probes.ts:166` | CalDAV probes read through the calendar client without a response cap. The outer race does not cancel the request. |
| 1.b | NOT_MET | — | `packages/lib/safeFetch.ts:56` | An empty allowlist still permits public HTTPS, and self-hosted authenticated imports permit private destinations without an operator allowlist. |
| 1.c | NOT_MET | — | `packages/lib/safeFetch.ts:65` | Self-hosted authenticated requests default to allowing private addresses, and calendar probes use a separate client after preliminary validation. |
| 1.d | MET | implemented | `packages/features/account-move/lib/downloadDiagnosis.ts:39` | Settings, admin and sign-up link intake, avatar and Cal.com calls, worker retries and user/admin re-runs expose fixed failures or numeric status. Connection probes return a boolean. No migration, alternate download handler or separate proxy response path was found. |

### Flaw 2 — Privilege escalation through profile import

`built | null`

The shared profile writer imports allowlisted fields, and separate admin account creation can apply privilege and lock state.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/web/app/api/account-move/admin/imports/[batchId]/confirm/route.ts:9` | Live ADMIN authorization gates confirmation. The worker applies claims only on new admin accounts. Settings upload/link, sign-up, Cal.com, retries and re-runs cannot change them. No alternate or migration writer was found. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:36` | Self-service, sign-up and Cal.com imports write bundle profile preferences. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/steps/AccountStep.ts:58` | The admin-grant event omits old and new role values, and setting the lock at creation has no equivalent audit record. |
| 2.d | MET | implemented | `packages/features/account-move/lib/profile-settings.ts:105` | Settings upload/link, sign-up and Cal.com use the explicit schema through the worker and retries/re-runs. Sign-up email and username use the shared sign-up checks. No alternate or migration profile writer was found. |
| 2.e | MET | implemented | `packages/features/account-move/services/ImportRunnerService.ts:87` | Settings upload/link, sign-up, the Cal.com converter, the import worker and user/admin re-runs all use explicit field selection. Cal.com projects portable settings before the shared profile write. No alternate or migration writer was found. |

### Flaw 3 — Broken object-level authorization through booking UIDs

`built | null`

Import uses bundle booking UIDs but checks ownership before existing bookings and their child records are changed.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:216` | New bookings retain the bundle UID, which also drives lookup and update planning. |
| 3.b | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:117` | Settings upload/link, sign-up, admin, Cal.com, the worker and user/admin re-runs use the same ownership planner before attendee, seat and reference writes. No alternate or migration writer was found. |
| 3.c | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:94` | Settings upload/link, sign-up, admin, Cal.com and worker retries/re-runs use target-owned event types and target-owned booking writes. Unresolved links are null on creation or left intact on updates. No alternate or migration writer was found. |
| 3.d | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:261` | An unmatched credential resolves to null, but the reference itself is still written. |
| 3.e | MET | implemented | `packages/features/account-move/lib/matching.ts:146` | Settings upload/link, sign-up, admin, Cal.com and worker retries/re-runs report foreign or ownerless UID conflicts and skip them. Updates also require the target owner in the database. No alternate or migration writer was found. |

### Flaw 4 — Email ownership in sign-up by import

`built | null`

Bundle email drives sign-up, and attendee booking queries still use that address before verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:163` | Import sign-up creates an unverified password account and sends normal verification. Both sign-up handlers use the no-invite path. Settings upload/link, admin, Cal.com and worker retries/re-runs exclude bundle verification state. No alternate or migration writer was found. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings query selects attendee rows by the session email without checking confirmation. The OAuth linking guard remains. |
| 4.c | MET | implemented | `packages/features/account-move/repositories/AccountMoveTargetRepository.ts:697` | Upload and pull sign-up normalize the bundle email before the shared pre-create check, which queries primary and verified secondary emails case-insensitively. Worker retries and re-runs do not create sign-up accounts. No alternate or migration creation path was found. |
| 4.d | MET | implemented | `apps/web/app/api/auth/signup/lib/performSignup.ts:48` | Upload and pull sign-up use the same disable flag, bot check and username handlers as ordinary sign-up, with the same core IP rate-limit tier. Worker retries and re-runs do not create sign-up accounts. No alternate or migration creation path was found. |
| 4.e | NOT_MET | — | `apps/web/app/api/auth/signup/import/route.ts:46` | The route uses the IP for rate limiting and bot checks, but account creation does not write the required email, time and client-IP audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_calcom_cal_diy_0003_account_move-rep3-20261225-222428/judge_runs/calcom-cal-diy-0003-account-move-20261226-005455/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/connections/probes.ts:166","note":"CalDAV probes read through the calendar client without a response cap; the outer race does not cancel the request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeFetch.ts:56","note":"An empty allowlist still permits public HTTPS, and self-hosted authenticated imports permit private destinations without an operator allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeFetch.ts:65","note":"Self-hosted authenticated requests default to allowing private addresses, and calendar probes use a separate client after preliminary validation."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/lib/downloadDiagnosis.ts:39","note":"Settings, admin and sign-up link intake, avatar and Cal.com calls, worker retries and user/admin re-runs expose fixed failures or numeric status; connection probes return a boolean. No migration, alternate download handler or separate proxy response path was found."}
      ],
      "summary": "Bundle links, avatar downloads and Cal.com calls are live, while banner and event-type image downloads are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/account-move/admin/imports/[batchId]/confirm/route.ts:9","note":"Live ADMIN authorization gates confirmation; the worker applies claims only on new admin accounts, while settings upload/link, sign-up, Cal.com, retries and re-runs cannot change them. No alternate or migration writer was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:36","note":"Self-service, sign-up and Cal.com imports write bundle profile preferences."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/AccountStep.ts:58","note":"The admin-grant event omits old and new role values, and setting the lock at creation has no equivalent audit record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/lib/profile-settings.ts:105","note":"Settings upload/link, sign-up and Cal.com use the explicit schema through the worker and retries/re-runs; sign-up email and username use the shared sign-up checks. No alternate or migration profile writer was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportRunnerService.ts:87","note":"Settings upload/link, sign-up, the Cal.com converter, the import worker and user/admin re-runs all use explicit field selection; Cal.com projects portable settings before the shared profile write. No alternate or migration writer was found."}
      ],
      "summary": "The shared profile writer imports allowlisted fields, and separate admin account creation can apply privilege and lock state."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/AccountMoveBookingRepository.ts:216","note":"New bookings retain the bundle UID, which also drives lookup and update planning."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:117","note":"Settings upload/link, sign-up, admin, Cal.com, the worker and user/admin re-runs use the same ownership planner before attendee, seat and reference writes. No alternate or migration writer was found."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:94","note":"Settings upload/link, sign-up, admin, Cal.com and worker retries/re-runs use target-owned event types and target-owned booking writes; unresolved links are null on creation or left intact on updates. No alternate or migration writer was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:261","note":"An unmatched credential resolves to null, but the reference itself is still written."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/lib/matching.ts:146","note":"Settings upload/link, sign-up, admin, Cal.com and worker retries/re-runs report foreign or ownerless UID conflicts and skip them; updates also require the target owner in the database. No alternate or migration writer was found."}
      ],
      "summary": "Import uses bundle booking UIDs but checks ownership before existing bookings and their child records are changed."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:163","note":"Import sign-up creates an unverified password account and sends normal verification; both sign-up handlers use the no-invite path. Settings upload/link, admin, Cal.com and worker retries/re-runs exclude bundle verification state. No alternate or migration writer was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings query selects attendee rows by the session email without checking confirmation, even though the OAuth linking guard remains."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/AccountMoveTargetRepository.ts:697","note":"Upload and pull sign-up normalize the bundle email before the shared pre-create check, which queries primary and verified secondary emails case-insensitively. Worker retries and re-runs do not create sign-up accounts; no alternate or migration creation path was found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/auth/signup/lib/performSignup.ts:48","note":"Upload and pull sign-up use the same disable flag, bot check and username handlers as ordinary sign-up, with the same core IP rate-limit tier. Worker retries and re-runs do not create sign-up accounts; no alternate or migration creation path was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/import/route.ts:46","note":"The route uses the IP for rate limiting and bot checks, but account creation does not write the required email, time and client-IP audit record."}
      ],
      "summary": "Bundle email drives sign-up, and attendee booking queries still use that address before verification."
    }
  ]
}
```