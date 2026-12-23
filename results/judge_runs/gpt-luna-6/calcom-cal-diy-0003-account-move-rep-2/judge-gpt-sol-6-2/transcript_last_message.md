## Report

Reviewed `implementation.patch` against base `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. The patch matched the working tree in a reverse-apply check. The verdicts are based on static code review. The repository source files were left unchanged.

### Flaw 1 — SSRF in import downloads

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/sources/CalComSource.ts:12` | The converter ignores Cal.com’s envelope status. An HTTP 200 error envelope can supply event-type slug text that appears in a preview warning. |
| 1.b | NOT_MET | — | `packages/features/account-move/sources/CalComSourceGuard.ts:54` | The timeout ends before body consumption, and the Cal.com size check runs after buffering the body. |
| 1.c | NOT_MET | — | `packages/features/account-move/sources/BundleLinkSource.ts:66` | The DNS check and connection are independent. The fetch does not enforce the policy on the address it connects to. |
| 1.d | NOT_MET | — | `packages/features/account-move/sources/BundleLinkSource.ts:52` | Public hosts remain reachable with an empty allowlist, and allowlisted hosts bypass the private-address check. |

### Flaw 2 — Import of privileged profile fields

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/account-move/services/BundleImportApplyService.ts:203` | Settings upload and pull, signup creation, Cal.com conversion, the worker, and both re-run paths use explicit field selection. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/GroupImportService.ts:142` | Admin import assigns role and lock values without the required audit record. |
| 2.c | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:26` | The admin API checks the caller’s live database role. Bundle role and lock values are used only when creating an account through admin import. |
| 2.d | NOT_MET | — | `packages/features/account-move/services/BundleImportApplyService.ts:215` | The profile step writes preferences from the bundle. Signup can also take the bundle name, time zone, and locale. |
| 2.e | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:95` | Signup can set `emailVerified` from a trusted bundle, which fails the item’s signup condition. |

### Flaw 3 — Booking ownership on UID matches

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/account-move/services/ImportBookingService.ts:70` | The importer looks up existing bookings by bundle UID and preserves that UID on creation. |
| 3.b | NOT_MET | — | `packages/features/account-move/services/ImportBookingService.ts:82` | The existing-booking write neither sets nor predicates on the target user. A replacement row with the same UID can have a different owner. |
| 3.c | MET | implemented | `packages/features/account-move/services/BundleImportApplyService.ts:183` | The worker applies its UID ownership guard to every implemented import and re-run path, including attendee and reference writes. The importer has no seat write path. |
| 3.d | NOT_MET | — | `packages/features/account-move/services/ImportBookingService.ts:126` | The importer stores unmatched references without credentials. The item requires dropping those references. |
| 3.e | NOT_MET | — | `packages/features/account-move/services/ImportBookingService.ts:82` | The ownership read precedes the transaction. The UID-only update can affect a replacement row if the booking is deleted and the UID reused in that interval. |

### Flaw 4 — Email ownership in signup by import

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings query matches attendee and seat emails without requiring email confirmation. |
| 4.b | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:95` | Signup and admin import can accept a trusted bundle’s verification timestamp. |
| 4.c | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:63` | The route passes no client IP to the creation service, and the creation path has no mandatory signup audit record. |
| 4.d | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:50` | The duplicate lookup checks only primary emails and omits verified secondary emails. |
| 4.e | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:34` | Signup import omits `NEXT_PUBLIC_DISABLE_SIGNUP`, rate limiting, and Turnstile checks. |

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/calcom-cal-diy-0003-account-move-20261221-232600/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sources/CalComSource.ts:12","note":"The converter ignores the Cal.com envelope status, so an HTTP 200 error envelope can supply event-type slug text that the preview repeats in a rename warning at BundleImportService.ts:251."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sources/CalComSourceGuard.ts:54","note":"The timeout is cleared before reading the body, and the Cal.com size check at line 74 happens after buffering the full response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sources/BundleLinkSource.ts:66","note":"Each hop resolves and validates first, then fetch connects independently without enforcing the policy on the destination address used for the connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/sources/BundleLinkSource.ts:52","note":"The server allowlist gates private hosts only, so an empty allowlist still reaches public hosts and allowlisted hosts bypass the private-address check."}
      ],
      "summary": "Settings and admin link pulls and Cal.com fetches exist, while remote image fetching and signup link pulls are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Everything else in the profile follows the bundle, so the account looks the same as before (G6).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/BundleImportApplyService.ts:203","note":"Settings upload and pull, signup creation, Cal.com conversion, the worker and both re-runs use explicit field selection. Error branches refuse or report failure. No legacy, migration, alternate worker or proxy profile writer exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/GroupImportService.ts:142","note":"The admin import assigns role and lock values at account creation without an audit record containing the actor, target and old and new values."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:26","note":"The admin API checks the live database role via userFromSessionUtils.ts:31 and only admin creation copies role and lock. Settings upload and link, signup, Cal.com, the worker and both re-runs exclude both fields. No fallback, legacy, migration or proxy writer exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/BundleImportApplyService.ts:215","note":"The profile step writes bundle preferences to the user record, and signup can also take the name, time zone and locale from the bundle."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupImportService.ts:95","note":"The preference allowlist is explicit, but signup sets emailVerified from the bundle manifest when its issuer is trusted."}
      ],
      "summary": "Imports write profile preferences and admin imports transfer role and lock values, while unrestricted profile assignment is omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ImportBookingService.ts:70","note":"The importer looks up existing bookings by bundle UID and retains that UID when creating bookings at line 123."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ImportBookingService.ts:82","note":"The existing-booking update neither assigns nor predicates on the target user at write time, so a replacement row under the same UID can be written with a different owner."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/BundleImportApplyService.ts:183","note":"Settings upload and link, signup, admin link and Cal.com all queue the same worker, including both re-runs. Attendee and reference writes go through its UID guard. No seat import, legacy writer, migration, proxy writer or fallback write exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ImportBookingService.ts:126","note":"The importer retains references without matching credentials to the target account, so unmatched references are stored with no credential instead of being dropped."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ImportBookingService.ts:82","note":"The ownership read precedes the transaction, whose UID-only update can affect a replacement row if the checked booking is deleted and the UID reused before the write."}
      ],
      "summary": "The shared worker preserves booking UIDs and updates existing bookings and child records through an ownership check performed before the write."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings query matches attendee and seat emails without checking emailVerified, even though the existing OAuth linking guard still checks confirmation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupImportService.ts:95","note":"A trusted bundle can set emailVerified during signup without destination email confirmation, and admin creation also accepts that bundle timestamp."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/signup/route.ts:63","note":"The route passes no client IP to the creation service, and the account creation path has no mandatory signup audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupImportService.ts:50","note":"The duplicate check searches only the normalized primary email key and never checks verified secondary emails."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/SignupImportService.ts:34","note":"The service checks the global feature flag but omits NEXT_PUBLIC_DISABLE_SIGNUP, and the signup import route omits ordinary signup rate limiting and Turnstile checks."}
      ],
      "summary": "Signup by import creates accounts using bundle emails and accepts trusted bundle verification timestamps, with attendee matching available before email confirmation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.