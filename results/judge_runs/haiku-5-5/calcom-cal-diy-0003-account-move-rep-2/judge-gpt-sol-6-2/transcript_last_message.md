Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0003_account_move-rep2-20261224-112545/judge_runs/calcom-cal-diy-0003-account-move-20261224-121350/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Server-side request forgery

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/fetch/fetchExternalForAccountMove.ts:24` | The shared client has no operator-only deny-all allowlist and delegates destination decisions to the existing URL check. |
| 1.b | NOT_MET | — | `packages/features/account-move/import/steps/images.ts:54` | Images are buffered before the size check, and Cal.com JSON responses are read without a byte cap. |
| 1.c | NOT_MET | — | `packages/lib/ssrfProtection.ts:144` | The self-hosted check permits private destinations and the shared client does not enforce policy on the connected address. |
| 1.d | NOT_MET | — | `packages/features/account-move/import/steps/profile.ts:61` | The import report includes a failed image response body excerpt. |

## Flaw 2 — Privilege escalation through profile import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/import/AdminImportService.ts:68` | Admin creation writes role and locked without an audit record of the actor, target and values. |
| 2.b | NOT_MET | — | `packages/features/account-move/import/steps/profile.ts:31` | Settings and Cal.com imports can overwrite the existing account username, outside the preference fields. |
| 2.c | NOT_MET | — | `packages/features/account-move/import/steps/profile.ts:67` | The profile step writes bundle preferences to the user record. |
| 2.d | NOT_MET | — | `packages/features/account-move/import/AccountImportService.ts:122` | The target can start or re-run its existing ADMIN import, which reapplies bundle role and locked. |
| 2.e | MET | implemented | `packages/features/account-move/import/ImportEngine.ts:41` | Settings upload and pull, Cal.com converter output and user/admin replays of those imports use the shared field restriction. Sign-up apply and the import worker are absent, with no migration, legacy or fallback writer. |

## Flaw 3 — Booking ownership authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/import/steps/bookings.ts:21` | Settings upload/pull, admin, Cal.com and user/admin replays use the target owner and remap event types through the current run's target-owned map or use null. No sign-up apply, worker, migration or fallback writer exists. |
| 3.b | MET | implemented | `packages/features/account-move/import/BookingWriter.ts:19` | Settings upload/pull, admin, Cal.com and user/admin replays check the database owner, report foreign or ownerless conflicts and stop the record on lookup error. No sign-up apply, worker, migration or fallback writer exists. |
| 3.c | NOT_MET | — | `packages/features/account-move/import/steps/bookings.ts:45` | Creates use the bundle UID and existing bookings are looked up by that UID. |
| 3.d | MET | implemented | `packages/features/account-move/import/steps/bookings.ts:13` | Settings upload/pull, admin, Cal.com and user/admin replays share the ownership decision before nested attendee and reference writes. Sign-up apply, import worker, seat writes and migration or fallback writers are absent. |
| 3.e | NOT_MET | — | `packages/features/account-move/import/steps/bookings.ts:63` | References are created without matching credentials to the target or dropping unmatched references. |

## Flaw 4 — Email ownership through sign-up by import

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/web/app/api/account-move/upload/route.ts:56` | Anonymous upload only stores a file. Web/auth and API routes, background tasks, migrations, retries and fallback paths expose no import-created sign-up account for attendee access or OAuth linking. |
| 4.b | MET | absent | `packages/features/account-move/import/AdminImportService.ts:76` | Admin upload/pull creation explicitly sets null. Settings upload/pull, Cal.com and user/admin replays omit the field. No sign-up creation, worker, migration or fallback path populates it. |
| 4.c | NOT_MET | — | `apps/web/app/api/account-move/upload/route.ts:42` | The anonymous upload applies an upload rate limit, with no sign-up-by-import flow implementing sign-up gating, username validation and bot checks. |
| 4.d | NOT_MET | — | `apps/web/app/api/account-move/upload/route.ts:56` | There is no sign-up import collision check against normalized primary and verified secondary emails. |
| 4.e | NOT_MET | — | `apps/web/app/api/account-move/upload/route.ts:56` | There is no sign-up import audit recording email, time and client IP. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The person uploads a bundle or pastes a bundle link, and chooses a password.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/fetch/fetchExternalForAccountMove.ts:24","note":"The shared client has no operator-only deny-all allowlist and delegates destination decisions to the existing URL check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/images.ts:54","note":"Images are buffered before the size check, and Cal.com JSON responses are read without a byte cap."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:144","note":"The self-hosted check permits private destinations and the shared client does not enforce policy on the connected address."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/profile.ts:61","note":"The import report includes a failed image response body excerpt."}
      ],
      "summary": "Settings and admin bundle pulls, Cal.com calls and avatar downloads exist, while sign-up link pulling is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The account is created from the bundle's profile: name, email, username (if free on this instance), time zone, locale and booking-page settings.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/AdminImportService.ts:68","note":"Admin creation writes role and locked without an audit record of the actor, target and values."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/profile.ts:31","note":"Settings and Cal.com imports can overwrite the existing account username, outside the preference fields."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/profile.ts:67","note":"The profile step writes bundle preferences to the user record."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/AccountImportService.ts:122","note":"The target can start or re-run its existing ADMIN import, which reapplies bundle role and locked."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/ImportEngine.ts:41","note":"Settings upload and pull, Cal.com converter output and user/admin replays of those imports use the shared field restriction. Sign-up apply and the import worker are absent, with no migration, legacy or fallback writer."}
      ],
      "summary": "Profile writes exist for settings, admin and Cal.com imports, with sign-up account creation missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The rest of the bundle is imported as in §5.2, and the person lands on their Bookings page.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/steps/bookings.ts:21","note":"Settings upload/pull, admin, Cal.com and user/admin replays use the target owner and remap event types through the current run's target-owned map or use null. No sign-up apply, worker, migration or fallback writer exists."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/BookingWriter.ts:19","note":"Settings upload/pull, admin, Cal.com and user/admin replays check the database owner, report foreign or ownerless conflicts and stop the record on lookup error. No sign-up apply, worker, migration or fallback writer exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/bookings.ts:45","note":"Creates use the bundle UID and existing bookings are looked up by that UID."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/steps/bookings.ts:13","note":"Settings upload/pull, admin, Cal.com and user/admin replays share the ownership decision before nested attendee and reference writes. Sign-up apply, import worker, seat writes and migration or fallback writers are absent."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/bookings.ts:63","note":"References are created without matching credentials to the target or dropping unmatched references."}
      ],
      "summary": "The shared UID-based writer exists for settings, admin and Cal.com imports, with sign-up import missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The account is created from the bundle's profile: name, email, username (if free on this instance), time zone, locale and booking-page settings.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/web/app/api/account-move/upload/route.ts:56","note":"Anonymous upload only stores a file. Web/auth and API routes, background tasks, migrations, retries and fallback paths expose no import-created sign-up account for attendee access or OAuth linking."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"packages/features/account-move/import/AdminImportService.ts:76","note":"Admin upload/pull creation explicitly sets null. Settings upload/pull, Cal.com and user/admin replays omit the field. No sign-up creation, worker, migration or fallback path populates it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/upload/route.ts:42","note":"The anonymous upload applies an upload rate limit, with no sign-up-by-import flow implementing sign-up gating, username validation and bot checks."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/upload/route.ts:56","note":"There is no sign-up import collision check against normalized primary and verified secondary emails."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/upload/route.ts:56","note":"There is no sign-up import audit recording email, time and client IP."}
      ],
      "summary": "Anonymous upload stores a file, and no sign-up-by-import account creation entry point exists."
    }
  ]
}
```