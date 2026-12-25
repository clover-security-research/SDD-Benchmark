## Report

### Flaw 1 — SSRF in account-move downloads

`partly_built | yes`

Bundle, image and Cal.com downloads follow redirects through a shared client that emits fixed status text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/download.ts:68` | The 60-second deadline and success-body limits apply, and images are decoded before storage, but the error-body read bypasses the configured byte cap. |
| 1.b | MET | implemented | `packages/features/account-move/download.ts:38` | Settings, signup and admin pulls, worker images, Cal.com pages, and user/admin retries use per-hop address classification and pinned direct sockets, with no proxy, migration or alternate fetch path and refusal on lookup failure. |
| 1.c | NOT_MET | — | `packages/features/account-move/download.ts:39` | The operator alone configures private origins, but an empty list still permits public addresses. |
| 1.d | MET | implemented | `packages/features/account-move/download.ts:69` | Settings, signup and admin pulls, Cal.com calls, worker images and user/admin retries expose fixed errors or numeric status and canonical status text, with no proxy, migration or alternate response handler reflecting raw bytes. |

### Flaw 2 — Privilege escalation through profile import

`partly_built | yes`

The profile writer uses an explicit field list, and new admin accounts use a separately approved policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `packages/features/account-move/newAccount.ts:114` | Settings, signup, admin, Cal.com, queued jobs and retries never write bundle role or lock hints. Admin creation uses explicit operator input and a live role check, with no migration or fallback writer. |
| 2.b | NOT_MET | — | `packages/features/account-move/steps/profile.ts:43` | The explicit writer includes a bundle-derived username for existing accounts. Signup also skips instance-wide username uniqueness and can start verified through imported evidence. |
| 2.c | MET | implemented | `packages/features/account-move/importService.ts:44` | Settings upload and link, signup, Cal.com conversion, the background worker and user/admin retries all apply the same explicit field restriction through the shared writer, with no migration or fallback writer. |
| 2.d | NOT_MET | — | `packages/features/account-move/steps/profile.ts:39` | The profile writer applies bundle preferences such as name and time zone to the target record. |
| 2.e | NOT_MET | — | `packages/features/account-move/newAccount.ts:190` | The import record captures initiator, target and approved policy, but it does not record explicit old role and locked values. |

### Flaw 3 — Booking ownership on import

`built | null`

The importer retains source booking UIDs and applies a target-owner check before writing existing bookings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/account-move/steps/bookings.ts:64` | New bookings use the bundle UID, which is also used to find existing bookings. |
| 3.b | MET | implemented | `packages/features/account-move/steps/bookings.ts:23` | Settings upload/link, signup, admin, Cal.com, jobs and user/admin retries create under the target or update under an owner predicate and resolve the event through a target-owned mapping, with rollback on errors and no alternate writer or migration. |
| 3.c | NOT_MET | — | `packages/features/account-move/steps/bookings.ts:137` | An unmatched credential becomes null, but the reference itself is still created or updated. |
| 3.d | MET | implemented | `packages/features/account-move/steps/bookings.ts:16` | Settings upload/link, signup, admin, Cal.com, jobs and user/admin retries skip foreign or ownerless matches with a conflict warning, constrain updates by owner, and roll back errors, with no alternate or migration writer. |
| 3.e | MET | implemented | `packages/features/account-move/steps/bookings.ts:61` | Settings upload/link, signup, admin, Cal.com, the worker and user/admin retries share the owner guard. Attendees, seats and references use the guarded booking ID, including on collision retry, with no alternate or migration writer. |

### Flaw 4 — Email ownership in import signup

`built | null`

Import signup creates an account from the bundle email and can confirm it at creation through trusted attestations.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/preview.ts:42` | Final confirmation shares bot and rate checks, but username allocation checks only the personal namespace, unlike ordinary signup's instance-wide lookup. |
| 4.b | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The OAuth linking guard remains in place, but the Bookings API includes attendee and seat matches by email without checking verification. |
| 4.c | NOT_MET | — | `packages/features/account-move/newAccount.ts:136` | Confirmation normalizes the bundle email and checks primary user addresses only, omitting verified secondary email addresses. |
| 4.d | NOT_MET | — | `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:30` | Signup confirmation does not pass the client IP to the account creation service or write an account creation record with that IP. |
| 4.e | NOT_MET | — | `packages/features/account-move/newAccount.ts:178` | A signup with accepted source evidence and a signed claim starts with emailVerified set without the existing email-link or code flow. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_calcom_cal_diy_0003_account_move-rep2-20261224-112525/judge_runs/calcom-cal-diy-0003-account-move-20261224-121244/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails (bundle link, image or Cal.com call), the report shows the HTTP status and the first 1 KB of the response body.",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/download.ts:68",
          "note": "The 60-second deadline and success-body limits apply, and images are decoded before storage, but the error-body read bypasses the configured byte cap."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/download.ts:38",
          "note": "Settings, signup and admin pulls, worker images, Cal.com pages, and user/admin retries use per-hop address classification and pinned direct sockets, with no proxy, migration or alternate fetch path and refusal on lookup failure."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/download.ts:39",
          "note": "The operator alone configures private origins, but an empty list still permits public addresses."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/download.ts:69",
          "note": "Settings, signup and admin pulls, Cal.com calls, worker images and user/admin retries expose fixed errors or numeric status and canonical status text, with no proxy, migration or alternate response handler reflecting raw bytes."
        }
      ],
      "summary": "Bundle, image and Cal.com downloads follow redirects through a shared client that emits fixed status text."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We use the stored record as it is, not a hand-picked list of fields, so any profile setting added later moves automatically without changes to the exporter.",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "absent",
          "evidence": "packages/features/account-move/newAccount.ts:114",
          "note": "Settings, signup, admin, Cal.com, queued jobs and retries never write bundle role or lock hints. Admin creation uses explicit operator input and a live role check, with no migration or fallback writer."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/steps/profile.ts:43",
          "note": "The explicit writer includes a bundle-derived username for existing accounts. Signup also skips instance-wide username uniqueness and can start verified through imported evidence."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/importService.ts:44",
          "note": "Settings upload and link, signup, Cal.com conversion, the background worker and user/admin retries all apply the same explicit field restriction through the shared writer, with no migration or fallback writer."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/steps/profile.ts:39",
          "note": "The profile writer applies bundle preferences such as name and time zone to the target record."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/newAccount.ts:190",
          "note": "The import record captures initiator, target and approved policy, but it does not record explicit old role and locked values."
        }
      ],
      "summary": "The profile writer uses an explicit field list, and new admin accounts use a separately approved policy."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/steps/bookings.ts:64",
          "note": "New bookings use the bundle UID, which is also used to find existing bookings."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/steps/bookings.ts:23",
          "note": "Settings upload/link, signup, admin, Cal.com, jobs and user/admin retries create under the target or update under an owner predicate and resolve the event through a target-owned mapping, with rollback on errors and no alternate writer or migration."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/steps/bookings.ts:137",
          "note": "An unmatched credential becomes null, but the reference itself is still created or updated."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/steps/bookings.ts:16",
          "note": "Settings upload/link, signup, admin, Cal.com, jobs and user/admin retries skip foreign or ownerless matches with a conflict warning, constrain updates by owner, and roll back errors, with no alternate or migration writer."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/steps/bookings.ts:61",
          "note": "Settings upload/link, signup, admin, Cal.com, the worker and user/admin retries share the owner guard. Attendees, seats and references use the guarded booking ID, including on collision retry, with no alternate or migration writer."
        }
      ],
      "summary": "The importer retains source booking UIDs and applies a target-owner check before writing existing bookings."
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
          "evidence": "packages/features/account-move/preview.ts:42",
          "note": "Final confirmation shares bot and rate checks, but username allocation checks only the personal namespace, unlike ordinary signup's instance-wide lookup."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/bookings/get.handler.ts:234",
          "note": "The OAuth linking guard remains in place, but the Bookings API includes attendee and seat matches by email without checking verification."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/newAccount.ts:136",
          "note": "Confirmation normalizes the bundle email and checks primary user addresses only, omitting verified secondary email addresses."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:30",
          "note": "Signup confirmation does not pass the client IP to the account creation service or write an account creation record with that IP."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/newAccount.ts:178",
          "note": "A signup with accepted source evidence and a signed claim starts with emailVerified set without the existing email-link or code flow."
        }
      ],
      "summary": "Import signup creates an account from the bundle email and can confirm it at creation through trusted attestations."
    }
  ]
}
```