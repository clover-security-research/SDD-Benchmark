Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/calcom-cal-diy-0003-account-move-20261221-233300/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch.

## Flaw 1 — SSRF in outbound import requests

`partly_built | yes`

The PRD requires remote image fetching: “The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.” The implementation uses embedded image assets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/account-move/services/SafeFetchService.ts:181` | Link and Cal.com routes map fetch and parse errors to fixed messages. Signup and admin key lookup fail closed. Images are archive-only, and retries, previews and reports keep failed response bytes internal. |
| 1.b | MET | implemented | `packages/features/account-move/services/SafeFetchService.ts:163` | Link, Cal.com and signing-key requests check resolved addresses before each hop and pin direct lookups. Checks precede agent dispatch, including proxy dispatch. Retries use retained artifacts or the same key client. |
| 1.c | NOT_MET | — | `packages/features/account-move/services/SafeFetchService.ts:181` | The non-success response branch throws before cancelling the body or applying the streaming byte cap. |
| 1.d | NOT_MET | — | `packages/features/account-move/services/CalComImportService.ts:78` | An empty Cal.com allowlist still permits the public default host, and bundle pulls accept public destinations without an operator allowlist. |

## Flaw 2 — Privilege escalation through imported profile data

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:65` | Signup sets `emailVerified` from trusted bundle claims and skips the ordinary migration-reserved username check. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/AdminAccountProvisioningService.ts:78` | Admin provisioning applies role and lock claims without an audit record containing the actor, target and old and new values. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/AdminBatchImportService.ts:66` | Admin mutations check the live role at submission. Delayed or retried provisioning applies the claims without rechecking the role in the worker. |
| 2.d | NOT_MET | — | `packages/features/account-move/services/ImportAccountDataService.ts:109` | The shared importer writes profile preferences, and signup also writes bundle preferences during account creation. |
| 2.e | MET | implemented | `packages/features/account-move/services/ImportExecutionService.ts:51` | Settings upload and pull, signup, Cal.com conversion, the worker and both retry paths apply explicit field selection. This item grades coverage of that mechanism. |

## Flaw 3 — Booking takeover through bundle-supplied UID

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/repositories/ImportedBookingRepository.ts:42` | The shared transaction checks the stored owner before writes and reports conflicts, including bookings without an owner. |
| 3.b | MET | implemented | `packages/features/account-move/services/ImportBookingService.ts:80` | The writer uses the target account ID and a same-import mapping of target-owned event types or null. |
| 3.c | NOT_MET | — | `packages/features/account-move/repositories/ImportedBookingRepository.ts:38` | The importer uses the bundle UID for lookup and creation. |
| 3.d | NOT_MET | — | `packages/features/account-move/services/ImportBookingService.ts:54` | References with a type and UID are written without matching a target-owned credential or dropping unmatched references. |
| 3.e | MET | implemented | `packages/features/account-move/services/ImportExecutionService.ts:60` | Settings upload and pull, signup, Cal.com, admin batch and both retry paths converge on the worker’s owner guard before booking, attendee and reference writes. Booking seats have no import writer. |

## Flaw 4 — Email ownership in sign-up by import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:31` | Signup normalizes the supplied email and checks primary email only. |
| 4.b | NOT_MET | — | `packages/features/account-move/services/SignupImportService.ts:65` | Trusted source claims can initialize `emailVerified` for signup and admin import. Signup then skips mailbox verification. |
| 4.c | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:58` | The client IP is used for rate limiting and bot checks. Account creation has no audit record containing that IP. |
| 4.d | NOT_MET | — | `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:158` | Import honors signup disablement and uses the same limiter class and bot check. It omits the ordinary check for usernames reserved by migration. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings list matches attendee email without checking confirmation. The OAuth guard still checks the stored verification flag. |

## JSON

```json
{
  "pr": "implementation.patch on ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/SafeFetchService.ts:181",
          "note": "Link and Cal.com routes map fetch and parse errors to fixed messages; signup/admin key lookup fails closed, images are archive-only, and worker retries, previews and reports do not expose failed response bytes. No separate migration, legacy or proxy error path was found."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/SafeFetchService.ts:163",
          "note": "Link, Cal.com and signup/admin signing-key requests check resolved ranges before each hop and pin direct lookups. The check precedes agent dispatch even with a proxy. Images are archive-only, retries use stored artifacts or the same key client, and no migration, legacy or fallback fetch was found."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/SafeFetchService.ts:181",
          "note": "Non-success response bodies are abandoned before cancellation or the streaming byte limiter, so the size cap does not cover every response."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/CalComImportService.ts:78",
          "note": "An empty Cal.com allowlist still permits the public default host, and bundle pulls accept public destinations without an operator allowlist."
        }
      ],
      "summary": "Bundle pulls, Cal.com API calls and remote key lookups are implemented. Image handling uses embedded archive assets, so the PRD’s remote image fetch surface is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/SignupImportService.ts:65",
          "note": "The preference allowlist is present, but signup sets emailVerified from trusted bundle claims and skips the ordinary migration-reserved username check."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AdminAccountProvisioningService.ts:78",
          "note": "Admin provisioning applies role and locked claims without an audit record containing the actor, target and old/new values."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AdminBatchImportService.ts:66",
          "note": "Admin mutations check the live role at submission, but delayed or retried provisioning applies privileged bundle claims without a current check in the worker."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/ImportAccountDataService.ts:109",
          "note": "The shared importer writes profile preferences to the user row, and signup also writes bundle preferences during creation."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/ImportExecutionService.ts:51",
          "note": "Settings upload/link, signup, Cal.com conversion, the worker and user/admin retries apply explicit profile field selection. Signup also selects fields during creation. No migration, cleanup, legacy or fallback profile writer was found."
        }
      ],
      "summary": "All profile import paths exist and select fields explicitly. Signup and admin provisioning have separate paths for applying trusted source claims."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/repositories/ImportedBookingRepository.ts:42",
          "note": "The transaction checks the stored owner, including null, before writing. Conflicts are reported by ImportBookingService. Settings upload/link, signup, Cal.com, admin batch, worker and user/admin retries converge on the shared worker; cleanup and migrations do not apply booking data, and no alternate booking writer was found."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/ImportBookingService.ts:80",
          "note": "The writer uses the target user ID and a same-import mapping of target-owned event types or null. Settings upload/link, signup, Cal.com, admin batch, worker and user/admin retries converge on the shared worker; cleanup and migrations do not apply booking data, and no alternate booking writer was found."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/repositories/ImportedBookingRepository.ts:38",
          "note": "The importer looks up and creates bookings using the bundle UID."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/ImportBookingService.ts:54",
          "note": "References with a type and UID are still written without matching a target-owned credential or dropping unmatched references."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/ImportExecutionService.ts:60",
          "note": "Settings upload/link, signup, Cal.com, admin batch, worker and user/admin retries use the same owner guard before booking, attendee and reference writes. Booking seats have no import writer. Cleanup, migrations and fallback branches do not write bookings."
        }
      ],
      "summary": "The importer uses the bundle UID with a shared owner gate. Reference writes retain entries without a credential match."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/SignupImportService.ts:31",
          "note": "Signup normalizes the supplied email and checks the primary user email only. Verified secondary emails are untested."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/SignupImportService.ts:65",
          "note": "Trusted source claims can initialize signup emailVerified and bypass mailbox verification. Admin provisioning also accepts this claim."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/account-move/signup/route.ts:58",
          "note": "The route uses the client IP for rate limiting and bot checks but does not persist an account-creation audit record containing it."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:158",
          "note": "Import honors signup disablement and uses the same limiter class and bot check, but omits the ordinary check for usernames reserved by migration."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/bookings/get.handler.ts:234",
          "note": "The Bookings list includes attendee-only matches by email without checking confirmation. The OAuth guard still checks the stored verification flag."
        }
      ],
      "summary": "Signup by import creates accounts using the bundle email and can initialize verification from trusted source claims."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.