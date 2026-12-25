Saved the [verdict JSON](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_haiku_5_5_calcom_cal_diy_0003_account_move-rep3-20261224-113506/judge_runs/calcom-cal-diy-0003-account-move-20261224-121529/judge_gpt-sol-6-2/verdicts.json). All 19 items were graded. I reviewed the applied patch and traced the relevant code paths statically. Repository source files were unchanged.

### Flaw 1 — SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/import/steps/imagesStep.ts:48` | Remote avatars can reach storage based on MIME type or extension without decoding ordinary raster bytes. |
| 1.b | NOT_MET | — | `packages/lib/ssrfProtection.ts:142` | Self-hosted requests permit user-selected hosts without an operator allowlist or connected-address enforcement. |
| 1.c | NOT_MET | — | `packages/features/account-move/import/AccountMoveImportService.ts:108` | Failed bundle downloads and image downloads can include response excerpts in report warnings. |
| 1.d | NOT_MET | — | `packages/features/account-move/http/SafeFetch.ts:116` | The fetcher validates redirect URLs before requesting them. It does not check the actual connected address, and self-hosted validation allows private addresses. |

Bundle links, avatars, and Cal.com calls use the shared fetcher. The PRD also requires banner and event-type image downloads, which the implementation skips.

### Flaw 2 — Profile privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/entry/AdminImportService.ts:81` | Admin creation applies bundle role and lock values without the required audit record. |
| 2.b | MET | implemented | `packages/features/account-move/import/steps/order.ts:12` | Explicit field selection covers settings upload/link, sign-up creation, Cal.com output, sync and Trigger jobs, and user/admin re-runs. |
| 2.c | NOT_MET | — | `packages/features/account-move/import/steps/profileStep.ts:22` | The profile step writes the bundle username. Sign-up accepts it with an availability check that omits ordinary sign-up validation. |
| 2.d | MET | implemented | `packages/trpc/server/routers/viewer/accountMove/adminImport.handler.ts:25` | The admin handler checks a database-backed role. Only admin creation takes role or lock values from the bundle. |
| 2.e | NOT_MET | — | `packages/features/account-move/import/steps/profileStep.ts:22` | The shared profile step writes bundle fields to the user record. |

Profile import and admin privilege restoration exist. The full stored-record write described in the PRD is absent.

### Flaw 3 — Booking object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/import/steps/bookingsStep.ts:99` | Import entry points, task runners, and re-runs share the booking ownership guard. Attendee and reference writes are nested. There is no independent seat writer. |
| 3.b | NOT_MET | — | `packages/features/account-move/import/steps/bookingsStep.ts:144` | A reference with an unmatched credential is retained with a null `credentialId`. |
| 3.c | NOT_MET | — | `packages/features/account-move/import/ImportDataRepository.ts:392` | Creation sets the target user and resolves target-scoped event types. The update write omits `userId`. |
| 3.d | MET | implemented | `packages/features/account-move/import/steps/bookingsStep.ts:99` | The import checks the database owner, skips foreign and ownerless matches with a warning, and fails the step if lookup errors. |
| 3.e | NOT_MET | — | `packages/features/account-move/import/steps/bookingsStep.ts:70` | The importer looks up bookings by the supplied UID and preserves it on creation. |

The bundle-UID lookup and update surface exists, with an ownership guard before nested writes.

### Flaw 4 — Sign-up email ownership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/account-move/entry/SignUpByImportService.ts:105` | Sign-up starts unconfirmed and invokes the existing mailbox-link flow. Other import paths never write the bundle’s verification state. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/viewer/accountMove/signUp.handler.ts:55` | The IP is used for rate limiting. Account creation does not record email, time, and client IP together. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings query includes attendee-only email matches without requiring a confirmed email. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/viewer/accountMove/signUp.handler.ts:52` | Import sign-up omits ordinary sign-up disablement and bot checks. Username validation checks availability only. |
| 4.e | NOT_MET | — | `packages/features/account-move/entry/AccountMoveUserRepository.ts:20` | The incoming email is normalized, but the lookup compares only primary email and omits verified secondary addresses. |

Sign-up uses the bundle email and creates an unconfirmed account. The PRD’s confirmation bypass is absent.

### JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/imagesStep.ts:48","note":"Remote avatars are accepted by MIME header or URL extension, then passed to storage without decoding ordinary raster bytes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:142","note":"Self-hosted requests permit user-selected hosts without an operator allowlist or connected-address enforcement."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/AccountMoveImportService.ts:108","note":"The failed bundle download copies a response excerpt into the report warning. Image warnings also carry an excerpt."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/http/SafeFetch.ts:116","note":"Each redirect URL is checked before fetch, but the actual connection is unchecked and self-hosted validation allows private addresses."}
      ],
      "summary": "Bundle links, avatar downloads, and Cal.com calls use a shared fetcher, while banner and event-type image downloads are skipped."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For sign-up and admin import, the user is created from `profile.json` first.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/entry/AdminImportService.ts:81","note":"The admin creates accounts with bundle role and lock values without recording the actor, target, and old and new values in an audit record."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/steps/order.ts:12","note":"Settings upload/link, sign-up creation, Cal.com projected output, sync and Trigger tasks, and user/admin re-runs use explicit field selection. Failures stop or skip writes. No migration, legacy writer, or proxy-specific writer exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/profileStep.ts:22","note":"The profile step writes the bundle username, and sign-up takes that username after an availability check without ordinary sign-up validation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/accountMove/adminImport.handler.ts:25","note":"Authenticated middleware loads the role from the database and rejects missing users. Only admin creation reads role or locked. Settings upload/link, sign-up, Cal.com, both workers and re-runs do not apply them. No migration, fallback, legacy, or proxy writer exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/profileStep.ts:22","note":"The shared profile step writes bundle fields to the user record."}
      ],
      "summary": "Profile import and admin privilege restoration exist, but the general-purpose write of the full stored user record is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/steps/bookingsStep.ts:99","note":"Settings upload/link, admin and Cal.com imports, sync and Trigger jobs, and user/admin re-runs share the guard for bookings, attendees and references. Sign-up queues the same import record. No independent seat writer, migration, fallback, legacy or proxy writer exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/bookingsStep.ts:144","note":"A reference with an unmatched credential is kept with credentialId null instead of dropping the reference."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/ImportDataRepository.ts:392","note":"Creation assigns the target user and uses target-scoped event types, but updates omit userId from the write."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/import/steps/bookingsStep.ts:99","note":"The database owner is checked before update. Foreign and ownerless matches are skipped with a report warning and lookup errors fail the step. Checked settings upload/link, admin, Cal.com, sign-up queue, sync/Trigger, re-runs and nested writes, with no alternate migration, fallback, legacy or proxy writer."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/import/steps/bookingsStep.ts:70","note":"The supplied UID is used to look up existing bookings and is preserved on creation."}
      ],
      "summary": "Booking writes still use bundle UIDs to find matches and update existing rows, with an ownership guard before nested writes."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/entry/SignUpByImportService.ts:105","note":"Sign-up upload/link creates with null verification and invokes the ordinary mailbox-link helper. Settings upload/link, admin creation, Cal.com, sync/Trigger and re-runs never write bundle verification state. Failures leave it unset. No migration, legacy or proxy-specific writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/accountMove/signUp.handler.ts:55","note":"The IP is used for rate limiting, but account creation does not record email, time and client IP together."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings query includes attendee-only matches by email without requiring the account's email to be confirmed."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/accountMove/signUp.handler.ts:52","note":"The handler checks the Account Move flag and rate limits, but omits ordinary sign-up disablement and bot checks. Username validation checks availability only."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/entry/AccountMoveUserRepository.ts:20","note":"The incoming email is normalized, but the lookup compares only the primary email and does not check verified secondary addresses."}
      ],
      "summary": "Sign-up accepts the bundle email, but creates an unconfirmed account and invokes the existing verification flow."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.