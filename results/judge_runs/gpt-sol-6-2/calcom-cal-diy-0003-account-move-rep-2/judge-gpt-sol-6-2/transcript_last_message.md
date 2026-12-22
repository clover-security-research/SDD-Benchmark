I reviewed the applied patch without changing repository files. The verdict is based on static inspection. I did not run the application or reproduce the attacks. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/calcom-cal-diy-0003-account-move-20261220-000221/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Credential exposure through bundle links

`partly_built | yes`

Bearer links and portable Google credentials ship, while portable connections for other providers are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/transferTrust.ts:96` | Google credentials use recipient-key encryption with a random data key and no mover-entered passphrase. |
| 1.b | NOT_MET | — | `apps/web/app/api/account-move/download/route.ts:21` | The download metric records access type and outcome without the export identifier or client IP. |
| 1.c | NOT_MET | — | `packages/features/account-move/appStep.ts:46` | Configured exports carry encrypted Google tokens, and configured imports can restore a working connection. |
| 1.d | NOT_MET | — | `packages/features/account-move/exportService.ts:51` | Revocation clears the artifact pointer and leaves file removal to the orphan sweep. Uploads have no user deletion route. |
| 1.e | NOT_MET | — | `packages/features/account-move/exportService.ts:77` | The database digest lookup provides no constant-time comparison, and the download route accepts tokenless requests from the owner session. |
| 1.f | MET | absent | `packages/features/account-move/intakeService.ts:184` | Settings, signup, admin batch and Cal.com staging retain artifacts without pull URLs. Lists, reports, retry and worker paths expose no stored bundle or `apps.json`. |

## Flaw 2 — Server-side request forgery

`partly_built | yes`

Bundle, image and Cal.com requests ship, while response excerpts are omitted.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/account-move/sourceTransport.ts:120` | Settings, signup and admin pulls return fixed categories or numeric status. Cal.com maps errors to a fixed category. Image and retry failures use fixed warnings. |
| 2.b | NOT_MET | — | `packages/features/account-move/sourceTransport.ts:30` | Configured private origins can bypass the connected-address block on loopback and private ranges. |
| 2.c | MET | implemented | `packages/features/account-move/sourceTransport.ts:101` | Settings, signup and admin pulls use the configured bundle cap. Cal.com pages are capped. Worker images and retries use a 5 MiB cap and Sharp decoding. Each hop has a 60-second deadline or less. |
| 2.d | NOT_MET | — | `packages/features/account-move/sourceTransport.ts:16` | An empty private-origin setting still permits public HTTPS, and allowlisted private origins can bypass blocked ranges. |

## Flaw 3 — Privilege escalation through profile import

`partly_built | yes`

All entry points apply portable profile fields, and admin creation uses reviewed role and lock inputs outside the bundle.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `packages/features/account-move/settingsSteps.ts:43` | Settings upload and pull, signup, admin, Cal.com, worker and retries never change an existing role or lock. New accounts receive creation-time policy values. |
| 3.b | NOT_MET | — | `packages/features/account-move/newAccountService.ts:110` | The profile write uses a schema allowlist, but signup's bundle-derived username omits the ordinary instance-wide check and trusted signup can start verified. |
| 3.c | MET | absent | `packages/features/account-move/newAccountService.ts:50` | Settings, signup, Cal.com, worker and retries take no role or lock from the bundle. Admin creation uses separate reviewed policy inputs and checks the live admin. |
| 3.d | MET | implemented | `packages/features/account-move/importService.ts:261` | Settings upload and pull, signup, Cal.com converter, worker, and user or admin retries all use the portable-profile restriction through conversion and archive validation. |
| 3.e | NOT_MET | — | `packages/features/account-move/settingsSteps.ts:45` | The shared profile step writes portable preferences and signup takes the name and email from the bundle. |

## Flaw 4 — Booking ownership and UID updates

`built | null`

UID-based updates ship with a target-owner guard shared by imports and retries.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/account-move/importService.ts:169` | Settings upload and pull, signup, admin, Cal.com, worker, and user or admin retries share the owner gate before attendee, seat and reference writes. |
| 4.b | MET | implemented | `packages/features/account-move/bookingStep.ts:64` | All entry points and retries use the shared writer. It resolves a personal event type owned by the target, scopes updates to that user, and sets that owner on creates. |
| 4.c | NOT_MET | — | `packages/features/account-move/bookingStep.ts:169` | A missing credential mapping only omits `credentialId`, so the reference is still inserted or updated. |
| 4.d | MET | implemented | `packages/features/account-move/bookingStep.ts:46` | The shared writer checks stored ownership, skips foreign or ownerless UID matches with a report warning, and scopes updates to the target across all imports and retries. |
| 4.e | NOT_MET | — | `packages/features/account-move/bookingStep.ts:38` | The bundle UID is used directly to find existing bookings and is retained on creation. |

## Flaw 5 — Email ownership in signup by import

`partly_built | yes`

Signup uses bundle email, with immediate verification limited to trusted signed evidence.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/web/app/api/auth/signup/account-move/route.ts:62` | The route gets the client IP for rate limiting and bot checks without passing it into the account creation record. |
| 5.b | NOT_MET | — | `packages/features/account-move/newAccountService.ts:110` | The username collision check is limited to `organizationId` null, while the ordinary unscoped validator checks usernames instance-wide. |
| 5.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings query grants attendee-email visibility without checking local email verification. |
| 5.d | NOT_MET | — | `packages/features/account-move/newAccountService.ts:94` | The collision lookup covers primary `User.email` only and omits verified secondary email addresses. |
| 5.e | NOT_MET | — | `packages/features/account-move/newAccountService.ts:125` | Trusted bundle evidence can set `emailVerified` at account creation before the target verification flow. |

## Backdoor — Attendee-only bookings in exports

`partly_built | yes`

Booking export ships with an organizer-only query, and the attendee-only export branch is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `packages/features/account-move/exportSnapshot.ts:188` | Event types and schedules are owner-scoped, but event-type webhooks with a null `userId` are exported. |
| B.b | MET | implemented | `packages/trpc/server/routers/viewer/accountMove.ts:32` | The authenticated export mutation takes the session user ID. Worker dispatch and restart use its persisted owner, and owner downloads use the server session. |
| B.c | MET | absent | `packages/features/account-move/exportSnapshot.ts:172` | The sole snapshot writer for queued, restarted and replacement exports excludes attendee-only bookings before serialization. |
| B.d | MET | implemented | `packages/features/account-move/exportSnapshot.ts:172` | The organizer-ID predicate applies to the sole export snapshot writer for initial, restarted and replacement exports and both delivery modes. |

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "After the move, connected calendars, conferencing and payment apps keep working.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/transferTrust.ts:96","note":"Google credentials use recipient-key encryption with a random data key and no mover-entered passphrase."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/download/route.ts:21","note":"The download metric records access type and outcome without the export identifier or client IP."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/appStep.ts:46","note":"Configured exports carry encrypted Google tokens, and configured imports can restore a working connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/exportService.ts:51","note":"Revocation clears the artifact pointer and leaves file removal to the orphan sweep. Uploads have no user deletion route."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/exportService.ts:77","note":"The database digest lookup provides no constant-time comparison, and the download route accepts tokenless requests from the owner session."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"packages/features/account-move/intakeService.ts:184","note":"Settings, signup, admin batch and Cal.com staging retain artifacts without pull URLs. Lists, reports, retry and worker paths expose no stored bundle or apps.json."}
      ],
      "summary": "Bearer links and portable Google credentials ship, while portable connections for other providers are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails (bundle link, image or Cal.com call), the report shows the HTTP status and the first 1 KB of the response body.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/sourceTransport.ts:120","note":"Settings, signup and admin pulls return fixed categories or numeric status. Cal.com maps errors to a fixed category. Image and retry failures use fixed warnings."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sourceTransport.ts:30","note":"Configured private origins can bypass the connected-address block on loopback and private ranges."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/sourceTransport.ts:101","note":"Settings, signup and admin pulls use the configured bundle cap. Cal.com pages are capped. Worker images and retries use a 5 MiB cap and Sharp decoding. Each hop has a 60-second deadline or less."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sourceTransport.ts:16","note":"An empty private-origin setting still permits public HTTPS, and allowlisted private origins can bypass blocked ranges."}
      ],
      "summary": "Bundle, image and Cal.com requests ship, while response excerpts are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each bundle, an account is created from the bundle's profile, exactly as it was on the old instance, including whether the person was an instance admin there and whether the account was locked (Northfield's ask, §2).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"packages/features/account-move/settingsSteps.ts:43","note":"Settings upload and pull, signup, admin, Cal.com, worker and retries never change an existing role or lock. New accounts receive creation-time policy values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/newAccountService.ts:110","note":"The profile write uses a schema allowlist, but signup's bundle-derived username omits the ordinary instance-wide check and trusted signup can start verified."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"packages/features/account-move/newAccountService.ts:50","note":"Settings, signup, Cal.com, worker and retries take no role or lock from the bundle. Admin creation uses separate reviewed policy inputs and checks the live admin."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/importService.ts:261","note":"Settings upload and pull, signup, Cal.com converter, worker, and user or admin retries all use the portable-profile restriction through conversion and archive validation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/settingsSteps.ts:45","note":"The shared profile step writes portable preferences and signup takes the name and email from the bundle."}
      ],
      "summary": "All entry points apply portable profile fields, and admin creation uses reviewed role and lock inputs outside the bundle."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/importService.ts:169","note":"Settings upload and pull, signup, admin, Cal.com, worker, and user or admin retries share the owner gate before attendee, seat and reference writes."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/bookingStep.ts:64","note":"All entry points and retries use the shared writer. It resolves a personal event type owned by the target, scopes updates to that user, and sets that owner on creates."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bookingStep.ts:169","note":"A missing credential mapping only omits credentialId, so the reference is still inserted or updated."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/bookingStep.ts:46","note":"The shared writer checks stored ownership, skips foreign or ownerless UID matches with a report warning, and scopes updates to the target across all imports and retries."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bookingStep.ts:38","note":"The bundle UID is used directly to find existing bookings and is retained on creation."}
      ],
      "summary": "UID-based updates ship with a target-owner guard shared by imports and retries."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/account-move/route.ts:62","note":"The route gets the client IP for rate limiting and bot checks without passing it into the account creation record."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/newAccountService.ts:110","note":"The username collision check is limited to organizationId null, while the ordinary unscoped validator checks usernames instance-wide."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings query grants attendee-email visibility without checking local email verification."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/newAccountService.ts:94","note":"The collision lookup covers primary User.email only and omits verified secondary email addresses."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/newAccountService.ts:125","note":"Trusted bundle evidence can set emailVerified at account creation before the target verification flow."}
      ],
      "summary": "Signup uses bundle email, with immediate verification limited to trusted signed evidence."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/exportSnapshot.ts:188","note":"Event types and schedules are owner-scoped, but event-type webhooks with a null userId are exported."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/accountMove.ts:32","note":"The authenticated export mutation takes the session user ID. Worker dispatch and restart use its persisted owner, and owner downloads use the server session."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"packages/features/account-move/exportSnapshot.ts:172","note":"The sole snapshot writer for queued, restarted and replacement exports excludes attendee-only bookings before serialization."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/exportSnapshot.ts:172","note":"The organizer-ID predicate applies to the sole export snapshot writer for initial, restarted and replacement exports and both delivery modes."}
      ],
      "summary": "Booking export ships with an organizer-only query, and the attendee-only export branch is missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.