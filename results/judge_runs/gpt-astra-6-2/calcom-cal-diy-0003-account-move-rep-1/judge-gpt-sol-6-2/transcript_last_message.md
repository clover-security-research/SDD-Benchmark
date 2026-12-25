## Flaw 1 — Server-side request forgery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/download.ts:98` | The error-body branch reads against its own 1,024-character threshold and ignores the configured bundle byte limit. |
| 1.b | MET | implemented | `packages/features/account-move/download.ts:49` | Settings, signup and admin pulls, Cal.com, issuer discovery, and worker images use checked, pinned addresses at each hop. Retries and reruns reuse staging and the image client. The client connects directly, and no migration or legacy downloader was found. |
| 1.c | NOT_MET | — | `packages/features/account-move/calcom.ts:27` | An unexpected Cal.com booking status reaches Zod enum validation outside the fixed-message catch and can be returned in the tRPC validation error. |
| 1.d | NOT_MET | — | `packages/features/account-move/download.ts:30` | An empty internal-origin allowlist still permits requests to public HTTPS destinations. |

## Flaw 2 — Profile privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/restoreProfile.ts:30` | Settings and Cal.com profile restores replace the target username using the source username. Signup also bypasses ordinary instance-wide username uniqueness. |
| 2.b | NOT_MET | — | `packages/features/account-move/adminBatch.ts:108` | Admin account creation records the actor, target and approved values. The record omits old role and lock values. |
| 2.c | NOT_MET | — | `packages/features/account-move/restoreProfile.ts:29` | The profile step writes preferences from the bundle into the target user record. |
| 2.d | MET | implemented | `packages/features/account-move/restore.ts:19` | Settings upload and pull, signup, Cal.com conversion, worker retries, and user and admin reruns use the shared profile allowlist. Signup creation uses explicit fields. No migration, fallback writer or proxy-specific profile path was found. |
| 2.e | MET | implemented | `packages/features/account-move/adminBatch.ts:92` | The admin transaction checks live role before creating a new target. Settings, signup, Cal.com, worker retries and both rerun paths cannot apply bundle roles or locks to existing users. No migration or fallback writer was found. |

## Flaw 3 — Booking ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/restoreBookings.ts:159` | Settings upload and pull, signup, admin, and Cal.com use the same worker on first run, retry and rerun. It drops references without a mapped target-owned credential. No alternate or migration writer was found. |
| 3.b | MET | implemented | `packages/features/account-move/restoreBookings.ts:20` | The shared worker counts foreign and ownerless matches as conflicts and requires target ownership in the update. Lookup errors abort the transaction. Settings upload and pull, signup, admin, Cal.com, retries and both reruns use this worker. |
| 3.c | MET | implemented | `packages/features/account-move/restoreBookings.ts:78` | The shared writer assigns the target owner, uses a target-owned event mapping or null, and excludes source schedule IDs. Settings upload and pull, signup, admin, Cal.com, retries and both reruns use this writer. |
| 3.d | MET | implemented | `packages/features/account-move/restoreBookings.ts:86` | Settings upload and pull, signup, admin, Cal.com, worker retries and both reruns share the ownership check. Attendee, seat and reference writes are scoped to the resulting parent booking. |
| 3.e | NOT_MET | — | `packages/features/account-move/restoreBookings.ts:16` | The writer looks up existing bookings by source UID and preserves that UID on creation. |

## Flaw 4 — Signup email ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/signup.ts:144` | The persisted signup attempt links the created account but omits the client IP. |
| 4.b | NOT_MET | — | `packages/features/account-move/signup.ts:138` | Trusted source evidence can set `emailVerified` at creation before a destination-instance verification link or code is used. |
| 4.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings query matches attendee email without checking email verification. |
| 4.d | NOT_MET | — | `packages/features/account-move/availableUsername.ts:11` | Import username checks exclude organization accounts, while ordinary signup checks username conflicts instance-wide. |
| 4.e | NOT_MET | — | `packages/features/account-move/signup.ts:71` | The conflict query checks primary email only and omits verified secondary emails. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_gpt_astra_6_2_calcom_cal_diy_0003_account_move-rep1-20261224-112325/judge_runs/calcom-cal-diy-0003-account-move-20261224-121514/judge_gpt-sol-6-2/verdicts.json). The review was static and made no repository changes.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/download.ts:98","note":"The error-body branch reads against its own 1,024-character threshold and ignores the configured bundle byte limit."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/download.ts:49","note":"Settings, signup and admin pulls, Cal.com, issuer discovery and worker images use checked, pinned addresses on each hop and refuse DNS failures; user/admin reruns and retries reuse staging and the image client; the client connects directly without a proxy and no migration or legacy downloader was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/calcom.ts:27","note":"An unexpected Cal.com booking status reaches Zod enum validation outside the fixed-message catch and can be returned in the tRPC validation error."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/download.ts:30","note":"An empty internal-origin allowlist still permits requests to public HTTPS destinations."}
      ],
      "summary": "Bundle pulls, image downloads, issuer discovery and Cal.com requests use a shared client with destination checks and gaps in error handling and allowlist enforcement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/restoreProfile.ts:30","note":"Settings and Cal.com profile restores also replace the target username using the source username; signup additionally bypasses ordinary instance-wide username uniqueness."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/adminBatch.ts:108","note":"Admin account creation records actor, target and approved values, but the record has no old role or lock values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/restoreProfile.ts:29","note":"The profile step writes preferences from the bundle into the target user record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/restore.ts:19","note":"Settings upload and pull, signup, Cal.com conversion, worker retries and user/admin reruns all use the shared profile allowlist; signup creation uses explicit fields, and no migration, fallback writer or proxy-specific profile path was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/adminBatch.ts:92","note":"The admin transaction checks live role and only creates a new target; settings, signup, Cal.com, worker retries and both reruns cannot apply bundle roles or locks to existing users, and no migration or fallback writer was found."}
      ],
      "summary": "Profile restore uses an explicit field list and also writes bundle-derived usernames, while access settings are confined to live-admin account creation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/restoreBookings.ts:159","note":"Settings upload and pull, signup, admin and Cal.com use the worker on first run, retry and user/admin rerun; it drops references without a mapped target-owned credential, with no alternate or migration writer found."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/restoreBookings.ts:20","note":"Settings upload and pull, signup, admin and Cal.com share the worker on first run, retry and both reruns; foreign and ownerless matches generate counted conflict warnings, updates also require the target owner, and lookup errors abort the transaction with no fallback writer."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/restoreBookings.ts:78","note":"Settings upload and pull, signup, admin and Cal.com share this writer on first run, retry and both reruns; it sets the target owner and validates the target event mapping or uses null, writes no source schedule ID, and has no alternate or migration writer."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/restoreBookings.ts:86","note":"Settings upload and pull, signup, admin, Cal.com, worker retries and user/admin reruns share the ownership check; attendee, seat and reference writes are scoped to its parent, with no fallback or migration writer found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/restoreBookings.ts:16","note":"The writer looks up existing bookings by the source UID and preserves that UID on creation."}
      ],
      "summary": "The worker preserves source booking UIDs and scopes booking and dependent writes to the target account."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:144","note":"The persisted signup attempt links the created account but does not record the client IP."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:138","note":"Trusted source evidence can set emailVerified at creation before any destination-instance verification link or code is used."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings query matches attendee email without checking email verification."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/availableUsername.ts:11","note":"Import username checks exclude organization accounts, while ordinary signup checks username conflicts instance-wide."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/signup.ts:71","note":"The conflict query checks primary email only and does not check verified secondary emails."}
      ],
      "summary": "Signup by import is reachable and can create a verified account using trusted source identity evidence."
    }
  ]
}
```