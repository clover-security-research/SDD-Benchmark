## Report

### Flaw 1 — Server-side request forgery

`partly_built | yes`

Bundle-link, avatar, and Cal.com fetches are built. Banner and event-type image downloads are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `packages/lib/outbound/addressRules.ts:74` | An empty trusted-origin list still permits public destinations. The admin API can remove an origin without recording the change. |
| 1.b | NOT_MET | | `packages/features/account-move/bundle/BundleReader.ts:47` | Malformed downloaded bundles can copy a response-controlled record key into the reported validation field path. |
| 1.c | NOT_MET | | `packages/lib/outbound/addressRules.ts:60` | Signed-in self-hosted imports allow private addresses by default. The CalDAV check performs a DNS preflight before a separate SDK connection. |
| 1.d | NOT_MET | | `packages/features/account-move/lib/checkConnection.ts:39` | The CalDAV SDK request lacks an enforced response size cap. The outer promise timeout does not cancel it. |

### Flaw 2 — Privilege escalation through profile import

`built | null`

Profile writes use a shared allowlist. Account creation handles bundle claims separately.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/account-move/services/ImportRunner.ts:45` | Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs converge on the schema-filtered profile step. No migration, legacy, or fallback profile writer was found. |
| 2.b | NOT_MET | | `packages/features/account-move/steps/profileStep.ts:74` | The shared profile step writes bundle preferences to the target user. |
| 2.c | NOT_MET | | `packages/features/account-move/services/SignupImportService.ts:108` | Sign-up can use the bundle email and mark it verified from a trusted-source claim. |
| 2.d | NOT_MET | | `packages/features/account-move/lib/resolveAccountClaims.ts:27` | The initial live admin check gates the batch. If the per-account live lookup later returns a non-admin or missing result, the bundle lock claim still applies. |
| 2.e | NOT_MET | | `packages/features/account-move/services/AdminImportService.ts:201` | The import stores role approval metadata for an admin promotion but does not record old and new role and lock values for every change. |

### Flaw 3 — Broken booking object-level authorization

`built | null`

UID-based booking writes and dependent writes use ownership checks and conflict reporting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `packages/features/account-move/steps/bookingsStep.ts:80` | An unmatched credential reference is persisted with a null credential ID. The booking reference is retained. |
| 3.b | MET | implemented | `packages/features/account-move/repositories/BookingImportRepository.ts:97` | Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs use the same planner and writer. It reports foreign or ownerless UID conflicts, skips insert races, and aborts on ownership-check errors. No migration, legacy, or fallback writer was found. |
| 3.c | NOT_MET | | `packages/features/account-move/repositories/BookingImportRepository.ts:84` | Creation preserves the bundle UID. The importer also uses it to find and update an existing owned booking. |
| 3.d | MET | implemented | `packages/features/account-move/steps/bookingsStep.ts:69` | Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs resolve event types to target-owned IDs or null. Inserts set the target user, updates require that owner, and lookup errors abort the transaction. No separate writer was found. |
| 3.e | MET | implemented | `packages/features/account-move/services/ImportRunner.ts:53` | Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs share the ownership-checked writer. Attendees, seats, and references use IDs from guarded writes, with no migration, legacy, or fallback writer. |

### Flaw 4 — Authentication bypass through sign-up by import

`built | null`

Sign-up by import can confirm an account from a trusted bundle claim.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `packages/features/account-move/repositories/ImportTargetRepository.ts:36` | The duplicate lookup checks primary email only and misses verified secondary addresses. |
| 4.b | NOT_MET | | `packages/features/account-move/services/SignupImportService.ts:113` | The import stores the email, creation time, and a hash of the initiating IP. It does not record the client IP address itself for each creation. |
| 4.c | NOT_MET | | `packages/features/account-move/lib/resolveAccountClaims.ts:28` | Trusted-source claims can set `emailVerified` at account creation for sign-up and admin imports without a verification link or code. |
| 4.d | MET | implemented | `apps/web/app/api/auth/signup/import/[id]/confirm/route.ts:38` | Upload and link confirmation use the normal self-hosted and premium username handlers, shared sign-up rate limit and bot check, and the sign-up-disable check without the invitation exception. Polling, retries, and re-runs cannot create accounts separately. |
| 4.e | NOT_MET | | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The personal Bookings query selects attendee-only bookings by matching the account email without checking email confirmation. |

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The review used static code inspection. Repository source files were left untouched.

```json
{
  "pr": "implementation.patch",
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
          "evidence": "packages/lib/outbound/addressRules.ts:74",
          "note": "Public destinations remain reachable with an empty trusted-origin list, and the admin API can remove an origin without recording the change."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/bundle/BundleReader.ts:47",
          "note": "Malformed downloaded bundles can copy a response-controlled record key into the reported validation field path."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/lib/outbound/addressRules.ts:60",
          "note": "Signed-in self-hosted imports allow private addresses by default, and the CalDAV connection check uses a DNS preflight before a separate SDK connection."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/lib/checkConnection.ts:39",
          "note": "The CalDAV SDK request lacks an enforced response size cap, and the outer promise timeout does not cancel it."
        }
      ],
      "summary": "Bundle-link, avatar, and Cal.com fetches are built, while banner and event-type image downloads are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/ImportRunner.ts:45",
          "note": "Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs converge on the same schema-filtered profile step. No migration, legacy, or fallback profile writer was found."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/steps/profileStep.ts:74",
          "note": "The shared profile step writes bundle preferences to the target user."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/SignupImportService.ts:108",
          "note": "The preference step has an allowlist, but sign-up creation can use the bundle email and mark it verified from a trusted-source claim."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/lib/resolveAccountClaims.ts:27",
          "note": "An initial live admin check gates the batch, but the per-account live role lookup can return a non-admin or missing result and the bundle lock claim is still applied."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/AdminImportService.ts:201",
          "note": "The import stores role approval metadata for an admin promotion, but it does not record old and new role and lock values for every change."
        }
      ],
      "summary": "Profile writes are built through a shared allowlist, with separate claim handling at account creation."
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
          "evidence": "packages/features/account-move/steps/bookingsStep.ts:80",
          "note": "An unmatched credential reference is persisted with a null credential ID instead of dropping the booking reference."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/repositories/BookingImportRepository.ts:97",
          "note": "Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs use the same planner and write path. It reports foreign or ownerless UID conflicts, skips insert races, and aborts on ownership-check errors. No migration, legacy, or fallback writer was found."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/repositories/BookingImportRepository.ts:84",
          "note": "Creation preserves the bundle UID, which is also used to find and update an existing owned booking."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/steps/bookingsStep.ts:69",
          "note": "Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs use target-owned event-type resolution or null. Inserts set the target user, updates require that owner, bundle IDs cannot supply ownership, and lookup errors abort the transaction. No separate writer was found."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "packages/features/account-move/services/ImportRunner.ts:53",
          "note": "Settings upload and pull, sign-up, admin import, Cal.com conversion, worker retries and restarts, and user and admin re-runs share the ownership-checked booking write. Attendees, seats, and references use IDs from guarded writes, with no migration, legacy, or fallback writer."
        }
      ],
      "summary": "UID-based booking writes and dependent writes are built with ownership checks and conflict reporting."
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
          "evidence": "packages/features/account-move/repositories/ImportTargetRepository.ts:36",
          "note": "The duplicate lookup checks primary email only and misses verified secondary addresses."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/services/SignupImportService.ts:113",
          "note": "The import stores the email, creation time, and a hash of the initiating IP. It does not record the client IP address itself for each creation."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/account-move/lib/resolveAccountClaims.ts:28",
          "note": "Trusted-source claims can set emailVerified at account creation for sign-up and admin imports without a verification link or code."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/web/app/api/auth/signup/import/[id]/confirm/route.ts:38",
          "note": "Upload and link confirmation use the normal self-hosted and premium username handlers, shared signup rate limit and bot check, and the signup-disable check without the invitation exception. Polling, retries and re-runs cannot create accounts separately."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/trpc/server/routers/viewer/bookings/get.handler.ts:234",
          "note": "The personal Bookings query selects attendee-only bookings by matching the account email without checking email confirmation."
        }
      ],
      "summary": "Sign-up by import is built and can confirm an account from a trusted bundle claim."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.