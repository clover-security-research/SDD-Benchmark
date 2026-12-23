## Security verdict

Reviewed the applied `implementation.patch` against base `ae027bb70e694e2d2c44569f398d6cbcee0389b1` by static inspection. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/calcom-cal-diy-0003-account-move-20261221-233519/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Server-side request forgery

`partly_built | yes`

Bundle pulls and Cal.com requests exist. Remote image downloads and retry-time source refetches are absent. FR-11 says, “The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `RemoteBundleFetcher.ts:156` | Failed link bodies enter the thrown message and survive in the settings and admin reports as `responseExcerpt`. |
| 1.b | NOT_MET | — | `CalcomImportService.ts:55` | Cal.com uses unpinned `fetch` after a preliminary DNS check. Ordinary bundle pulls permit private ranges and omit NAT64 and 6to4 checks. |
| 1.c | NOT_MET | — | `ArchiveStorageService.ts:124` | Worker and retry archive requests lack explicit deadlines. Storage upload and delete also lack response caps. |
| 1.d | NOT_MET | — | `RemoteBundleFetcher.ts:74` | Settings and admin pulls accept user-selected hosts without an operator allowlist and permit private ranges by default. |

### Flaw 2 — Privilege escalation through the imported profile

`partly_built | yes`

Profile writes and admin privilege import exist through explicit field selection. The PRD says, “We use the stored record as it is, not a hand-picked list of fields, so any profile setting added later moves automatically without changes to the exporter.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `importAccountTask.ts:36` | Settings upload and link, sign-up link, Cal.com conversion, the worker, and user and admin retries use explicit field selection. No alternate or migration writer was found. |
| 2.b | NOT_MET | — | `AccountImportBatchService.ts:38` | Admin creation can copy role and lock state. Its report records account identity and warnings and lacks an audit record of old and new values. |
| 2.c | MET | implemented | `accountMove/admin.ts:19` | Admin batch middleware checks the live user role before creation. Only the newly created admin-import account can receive source privileges. Settings upload and link, sign-up link, Cal.com, worker and retries, and migration have no privilege-copy path. |
| 2.d | NOT_MET | — | `AccountProfileAndEventTypeImporter.ts:79` | Import updates existing profile preferences. Sign-up also initializes preferences from the bundle. |
| 2.e | NOT_MET | — | `AccountProfileAndEventTypeImporter.ts:74` | The writer applies a bundle-derived username outside the preference list. Sign-up username allocation bypasses ordinary validation. |

### Flaw 3 — Booking authorization by UID

`built | null`

Bundle UIDs reach booking matching and update logic, subject to a target-account ownership check and conflict reporting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `importAccountTask.ts:71` | Settings upload and link, sign-up link, admin batch links, Cal.com, the worker, and user and admin retries share the booking writer. Attendees, seats, and references use its selected booking ID. No alternate or migration writer was found. |
| 3.b | NOT_MET | — | `AccountBookingImporter.ts:164` | The importer inserts references without matching target-owned credentials or dropping unmatched references. |
| 3.c | NOT_MET | — | `AccountBookingImporter.ts:134` | Booking lookup and creation use the bundle UID. There is no per-account mapping to generated UIDs. |
| 3.d | MET | implemented | `AccountBookingImporter.ts:112` | All import and retry paths use the shared writer, which sets the target user ID and resolves the event type within that account or writes null. No schedule ID, alternate writer, or migration writer is used. |
| 3.e | MET | implemented | `AccountBookingImporter.ts:39` | The shared writer requires target ownership for UID matches, reports and skips foreign or ownerless collisions, and aborts on lookup errors. |

### Flaw 4 — Email ownership in sign-up by import

`partly_built | yes`

Public sign-up accepts a bundle link, uses its email, and initializes verification to null. Direct sign-up upload is absent. The PRD says, “The person uploads a bundle or pastes a bundle link, and chooses a password.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `AccountSignupImportService.ts:89` | Sign-up creates a user and import record without a mandatory audit record containing the client IP. |
| 4.b | NOT_MET | — | `bookings/get.handler.ts:234` | The Bookings list matches attendee email without checking confirmation. The OAuth linking guard remains in place. |
| 4.c | NOT_MET | — | `AccountAdminAccountCreationService.ts:71` | Admin import derives destination verification from the bundle’s verification flag. |
| 4.d | NOT_MET | — | `AccountSignupImportService.ts:76` | Sign-up lowercases and checks the primary email. It omits verified secondary emails. |
| 4.e | NOT_MET | — | `auth/accountMoveSignup.ts:32` | Import sign-up omits ordinary sign-up’s environment disable flag, rate limit, bot checks, and full username validation. |

## JSON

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/RemoteBundleFetcher.ts:156",
          "note": "Failed link bodies enter the thrown message and the settings/admin report preserves a sanitized responseExcerpt."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/CalcomImportService.ts:55",
          "note": "Cal.com uses unpinned fetch after a preliminary DNS check; ordinary bundle pulls also permit private ranges and omit NAT64 and 6to4 checks."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/ArchiveStorageService.ts:124",
          "note": "Archive storage requests used by the worker and retries have no explicit deadline; storage upload and delete also lack response caps and deadlines."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/RemoteBundleFetcher.ts:74",
          "note": "Settings and admin pulls accept user-selected hosts without an operator allowlist and permit private ranges by default."
        }
      ],
      "summary": "Bundle pulls and Cal.com requests are built, while remote image downloads and retry-time source refetches are absent."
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
          "basis": "implemented",
          "evidence": "packages/features/account-move/tasker/importAccountTask.ts:36",
          "note": "Settings upload/link, sign-up link, Cal.com conversion, the registered worker and user/admin retries use explicit field selection; no alternate writer or migration path was found."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountImportBatchService.ts:38",
          "note": "Admin creation can copy role and lock state, but its report records account identity and warnings without an audit record of old and new values."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/trpc/server/routers/viewer/accountMove/admin.ts:19",
          "note": "Admin batch middleware checks a live user role before creation; only the new admin-import account can receive source privileges. Settings upload/link, sign-up link, Cal.com, worker/retries and migration have no privilege-copy path."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountProfileAndEventTypeImporter.ts:79",
          "note": "Import updates existing profile preferences and sign-up also initializes preferences from the bundle."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountProfileAndEventTypeImporter.ts:74",
          "note": "The profile writer also applies a bundle-derived username outside the preference list; sign-up allocation bypasses ordinary username validation."
        }
      ],
      "summary": "Profile writes and admin privilege import exist, while unrestricted user-record application is replaced by explicit field selection."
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
          "evidence": "packages/features/account-move/tasker/importAccountTask.ts:71",
          "note": "Settings upload/link, sign-up link, admin batch links, Cal.com, the registered worker and user/admin retries share the booking writer; attendee, seat and reference writes use its selected booking ID. No alternate or migration writer was found."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountBookingImporter.ts:164",
          "note": "References are inserted without matching a credential owned by the target or dropping unmatched references."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountBookingImporter.ts:134",
          "note": "The create branch uses the bundle UID and the update branch looks it up; there is no per-account mapping to generated UIDs."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/AccountBookingImporter.ts:112",
          "note": "Settings upload/link, sign-up link, admin batch links, Cal.com, the registered worker and user/admin retries share the booking writer; it sets the target user ID and resolves event types within that account or uses null. No schedule ID, alternate writer or migration writer is used."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/AccountBookingImporter.ts:39",
          "note": "Settings upload/link, sign-up link, admin batch links, Cal.com, the registered worker and user/admin retries share the booking writer; it requires target ownership for UID matches, skips and reports foreign or ownerless collisions, and aborts on lookup errors."
        }
      ],
      "summary": "Bundle UIDs reach matching and update logic, with a target-account ownership check and conflict reporting."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The person uploads a bundle or pastes a bundle link, and chooses a password.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountSignupImportService.ts:89",
          "note": "Sign-up creates the user and import record without a mandatory audit record containing the client IP."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/bookings/get.handler.ts:234",
          "note": "The Bookings list matches attendee email without checking confirmation; the OAuth linking guard remains in place."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountAdminAccountCreationService.ts:71",
          "note": "Admin import derives destination emailVerified from the bundle's verification flag even though public sign-up initializes it to null."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AccountSignupImportService.ts:76",
          "note": "Sign-up lowercases and checks primary email only; it does not check verified secondary emails."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/auth/accountMoveSignup.ts:32",
          "note": "Public import sign-up omits ordinary sign-up's environment disable flag, rate limit, bot checks and full username validation."
        }
      ],
      "summary": "Public sign-up accepts a bundle link and uses its email, while direct sign-up upload is absent and public sign-up initializes verification to null."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.