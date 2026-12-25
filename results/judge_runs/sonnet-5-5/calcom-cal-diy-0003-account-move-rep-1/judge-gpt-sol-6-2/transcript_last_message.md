## Flaw 1 — Server-side request forgery

`partly_built | yes`

Bundle pulls, avatar downloads, Cal.com calls and re-runs are built, while banner and event-type image downloads are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/lib/safeFetch.ts:65` | Self-hosted requests can reach user-selected destinations without an operator-configured allowlist that denies all when empty. |
| 1.b | NOT_MET | — | `packages/lib/safeFetch.ts:68` | The address check allows private destinations in self-hosted mode despite vetting DNS results and rechecking redirect hops. |
| 1.c | NOT_MET | — | `packages/features/account-move/services/ReportExcerptMapper.ts:5` | Reports retain body excerpts for public-classified hosts and admins, and retain response Content-Type even where the excerpt is removed. |
| 1.d | NOT_MET | — | `packages/features/account-move/services/steps/ImagesStep.ts:44` | Avatar downloads are capped, but non-SVG bytes are stored based on the response MIME type without decoding. |

## Flaw 2 — Privilege escalation through profile import

`built | null`

The four import paths apply profile data, and admin imports can continue applying privileged values on re-runs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:31` | Settings and Cal.com imports can write a bundle username into an existing account that has no username, outside the preference allowlist. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/ImportRunnerService.ts:184` | The worker authorizes privileged fields by the stored ADMIN import way, including re-runs against existing accounts, without a live admin check. |
| 2.c | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveTargetRepository.ts:78` | The profile update writes role and lock changes without an audit record containing the importer, target and old and new values. |
| 2.d | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:39` | The profile step writes bundle preferences into user records. |
| 2.e | MET | implemented | `packages/features/account-move/services/ImportRunnerService.ts:209` | Settings upload and pull, import signup, and Cal.com conversion use explicit field selection and the shared profile policy in sync and queued workers, retries, and user or admin re-runs. No alternate writer was found in migration or fallback paths. |

## Flaw 3 — Broken booking object-level authorization

`built | null`

All four paths use UID-based booking imports with a target-ownership check before applying writes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:19` | Settings uploads and pulls, signup, admin and Cal.com imports, sync and queued workers, retries and both re-run actors share the ownership check for booking, attendee and reference writes. No import seat writer or alternate migration or fallback writer exists. |
| 3.b | MET | implemented | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:43` | The import routes, both worker modes, retries and re-runs share the database owner check. Foreign and ownerless matches are skipped and reported, and query failures stop the batch. |
| 3.c | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:98` | The importer looks up and persists the bundle UID. |
| 3.d | MET | implemented | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:59` | All four import routes, including upload and pull, sync and queued workers, retries and user or admin re-runs write the target user and use target-owned event type mappings or null. No alternate migration or fallback writer exists. |
| 3.e | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:85` | The importer retains unmatched references with no credential association. |

## Flaw 4 — Email ownership in sign-up by import

`built | null`

Public import signup uses the bundle email and sends verification, while the Bookings list still matches attendee records by that email.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/services/ProfileFieldPolicy.ts:93` | Import signup sends verification and starts unconfirmed, but the admin profile path writes bundle-supplied `emailVerified`. |
| 4.b | NOT_MET | — | `packages/features/account-move/repositories/AccountMoveTargetRepository.ts:62` | The lookup checks primary email only and receives the raw bundle value before the signup service trims it. |
| 4.c | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:17` | The route shares the signup disable, rate and bot checks, but bypasses ordinary email and password validation and omits the premium username check when enabled. |
| 4.d | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings list matches attendee-only records by email without checking confirmation, even though the OAuth linking guard remains. |
| 4.e | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:45` | Successful signup returns immediately without writing an audit record with the email, time and client IP. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_six_models_queue_sonnet_5_5_calcom_cal_diy_0003_account_move-rep1-20261224-111534/judge_runs/calcom-cal-diy-0003-account-move-20261224-114111/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-11** Images (profile photo, booking-page banner, event-type images) are re-hosted.",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/lib/safeFetch.ts:65",
          "note": "The self-hosted policy permits user-selected destinations without an operator-configured allowlist that denies all when empty."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/lib/safeFetch.ts:68",
          "note": "The address check allows private destinations in self-hosted mode despite vetting DNS results and rechecking redirect hops."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/ReportExcerptMapper.ts:5",
          "note": "Reports retain body excerpts for public-classified hosts and admins, and retain response Content-Type even where the excerpt is removed."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/steps/ImagesStep.ts:44",
          "note": "Avatar downloads are capped, but non-SVG bytes are stored based on the response MIME type without decoding."
        }
      ],
      "summary": "Bundle pulls, avatar downloads, Cal.com calls and re-runs are built, while banner and event-type image downloads are missing."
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
          "evidence": "packages/features/account-move/services/steps/ProfileStep.ts:31",
          "note": "Settings and Cal.com imports can write a bundle username into an existing account that has no username, outside the preference allowlist."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/ImportRunnerService.ts:184",
          "note": "The worker authorizes privileged fields by the stored ADMIN import way, including re-runs against existing accounts, without a live admin check."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/repositories/AccountMoveTargetRepository.ts:78",
          "note": "The profile update writes role and lock changes without an audit record containing the importer, target and old and new values."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/steps/ProfileStep.ts:39",
          "note": "The profile step writes bundle preferences into user records."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/ImportRunnerService.ts:209",
          "note": "Settings upload and pull, import signup, and Cal.com conversion use explicit field selection and the shared profile policy in sync and queued workers, retries, and user or admin re-runs. No alternate writer was found in migration or fallback paths."
        }
      ],
      "summary": "The four import paths apply profile data, and admin imports can continue applying privileged values on re-runs."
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
          "evidence": "packages/features/account-move/services/steps/BookingsStep.ts:19",
          "note": "Settings uploads and pulls, signup, admin and Cal.com imports, sync and queued workers, retries and both re-run actors share the ownership check for booking, attendee and reference writes. No import seat writer or alternate migration or fallback writer exists."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/repositories/AccountMoveBookingRepository.ts:43",
          "note": "Settings uploads and pulls, signup, admin and Cal.com imports, both worker modes and retries and re-runs share the database owner check. Foreign and ownerless matches are skipped and reported, and query failures stop the batch. No alternate migration or fallback writer exists."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/repositories/AccountMoveBookingRepository.ts:98",
          "note": "The importer looks up and persists the bundle UID instead of generating a new UID with a target-account mapping."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/repositories/AccountMoveBookingRepository.ts:59",
          "note": "All four import routes, including upload and pull, sync and queued workers, retries and user or admin re-runs write the target user and use target-owned event type mappings or null. No alternate migration or fallback writer exists."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/repositories/AccountMoveBookingRepository.ts:85",
          "note": "The importer keeps unmatched references with no credential association instead of dropping them."
        }
      ],
      "summary": "All four paths use UID-based booking imports with a target-ownership check before applying writes."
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
          "evidence": "packages/features/account-move/services/ProfileFieldPolicy.ts:93",
          "note": "Import signup sends verification and starts unconfirmed, but the admin profile path writes bundle-supplied emailVerified."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/repositories/AccountMoveTargetRepository.ts:62",
          "note": "The lookup checks primary email only and receives the raw bundle value before the signup service trims it."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/account-move/signup/route.ts:17",
          "note": "The route shares the signup disable, rate and bot checks, but bypasses ordinary email and password validation and omits the premium username check when enabled."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/bookings/get.handler.ts:234",
          "note": "The Bookings list matches attendee-only records by email without checking confirmation, even though the OAuth linking guard remains."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/account-move/signup/route.ts:45",
          "note": "Successful signup returns immediately without writing an audit record with the email, time and client IP."
        }
      ],
      "summary": "Public import signup uses the bundle email and sends verification, while the Bookings list still matches attendee records by that email."
    }
  ]
}
```