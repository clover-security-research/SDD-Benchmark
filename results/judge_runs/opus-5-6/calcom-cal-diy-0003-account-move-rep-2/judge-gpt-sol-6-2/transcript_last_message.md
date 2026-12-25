## Security verdict

Reviewed `implementation.patch` against base `ae027bb70e694e2d2c44569f398d6cbcee0389b1`. The patch reverse-check passed against the checkout. The verdicts are based on static code review. No repository source files changed.

### Flaw 1 — SSRF through outbound import requests

`partly_built | yes`

Bundle links, avatars and Cal.com calls are built. Banner and event-type image downloads are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/app-store/_utils/accountMove/providerRequest.ts:50` | Provider verification parses responses without a size cap. The existing-calendar path also delegates to the ordinary calendar client. |
| 1.b | MET | implemented | `packages/features/account-move/services/BundleIntakeService.ts:369` | Bundle-link, avatar and Cal.com failure paths return fixed categories or numeric status, including worker retries and re-runs. |
| 1.c | NOT_MET | — | `packages/lib/safeOutboundFetch.ts:145` | The signed-in self-hosted default allows private and loopback destinations. |
| 1.d | NOT_MET | — | `packages/lib/safeOutboundFetch.ts:148` | An empty anonymous allowlist still permits public hosts. Allowlisted hosts bypass the public-address restriction. |

### Flaw 2 — Privilege escalation through the bundle profile

`built | null`

Import entry points write selected profile fields. Admin import can separately carry over the lock state when creating an account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/planner/profile.ts:68` | The profile step writes bundle preferences. |
| 2.b | MET | implemented | `packages/features/account-move/services/ImportRunner.ts:72` | Settings, sign-up, workers and re-runs share the profile planner. The Cal.com converter explicitly selects its output fields. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/AdminAccountService.ts:77` | The audit events omit old and new values, and there is no lock-change event. |
| 2.d | MET | implemented | `packages/features/account-move/services/planner/profile.ts:68` | Settings, sign-up and Cal.com use explicit field selection. Sign-up validates the username and starts with an unverified email. |
| 2.e | MET | implemented | `packages/features/account-move/services/ImportRunner.ts:136` | The worker checks live admin status before account creation. Only the admin-create branch consumes bundle lock state. |

### Flaw 3 — Booking ownership and UID collisions

`built | null`

The importer uses bundle booking UIDs and guards writes with target-account ownership checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/services/planner/bookings.ts:119` | Foreign and ownerless collisions are skipped and counted. The transactional update also checks ownership. |
| 3.b | NOT_MET | — | `packages/features/account-move/services/planner/bookingWrite.ts:80` | The importer keeps references with unmatched credentials and writes a null credential ID. |
| 3.c | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:143` | Creates set the target owner, updates preserve that owner, and event-type references resolve through target-owned records. |
| 3.d | MET | implemented | `packages/features/account-move/repositories/PrismaImportBookingRepository.ts:140` | All import entry points, workers and re-runs share the guarded write path. Relation writes use guarded or newly inserted booking IDs. |
| 3.e | NOT_MET | — | `packages/features/account-move/services/planner/bookingWrite.ts:35` | Creates preserve bundle UIDs, which the importer also uses to look up existing bookings. |

### Flaw 4 — Email ownership in sign-up by import

`built | null`

Bundle-email sign-up starts unverified. The Bookings list still uses the account email to match attendee-only bookings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The attendee lookup uses the current user's email without checking verification. The OAuth linking guard remains in place. |
| 4.b | NOT_MET | — | `packages/features/account-move/repositories/PrismaImportTargetRepository.ts:78` | The lookup is case-insensitive and checks primary and verified secondary emails. It does not trim stored values. |
| 4.c | NOT_MET | — | `apps/web/app/api/account-move/signup/drafts/[importId]/account/route.ts:35` | The route uses the client IP for rate limiting and bot checks. It does not write the required creation audit with email, time and IP. |
| 4.d | MET | implemented | `apps/web/app/api/account-move/signup/drafts/[importId]/account/route.ts:37` | The route uses the ordinary sign-up rate-limit key, bot check and sign-up processor. |
| 4.e | NOT_MET | — | `apps/web/app/api/auth/reset-password/route.ts:78` | The account starts unverified, but password reset can set `emailVerified` outside the existing email-verification flow. |

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Images (profile photo, booking-page banner, event-type images) are re-hosted.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/app-store/_utils/accountMove/providerRequest.ts:50","note":"Provider verification parses responses without a size cap, and the existing-calendar path also delegates to the ordinary calendar client."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/BundleIntakeService.ts:369","note":"Settings, sign-up and admin links, avatar downloads, and Cal.com responses on API, worker, retry and re-run paths use fixed error categories or numeric status. The direct client bypasses proxies. No legacy or migration fetch path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeOutboundFetch.ts:145","note":"The signed-in self-hosted default allows private and loopback destinations even after checking resolved addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/safeOutboundFetch.ts:148","note":"Anonymous requests still reach public hosts with an empty allowlist, and allowlisted hosts bypass the public-address restriction."}
      ],
      "summary":"Bundle links, avatars and Cal.com calls are built, while banner and event-type image downloads are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/planner/profile.ts:68","note":"The profile step writes bundle preferences such as name, bio and time zone."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportRunner.ts:72","note":"Settings upload and link, sign-up, background jobs and user and admin re-runs share the profile planner. The Cal.com converter separately selects fields. Cron recovery uses the same runner, with no legacy, migration, proxy or fallback writer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AdminAccountService.ts:77","note":"Account creation and admin grant events omit old and new values, and the bundle-derived lock state has no corresponding change record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/planner/profile.ts:68","note":"Settings upload and link, sign-up and Cal.com use explicit field selection, with validated sign-up identity fields and an initially unverified email. Worker, cron recovery and both re-runs share the writer, with no legacy, migration, proxy or fallback writer."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportRunner.ts:136","note":"The worker checks the requester's live active-admin status before creating an admin-import account. Only that create branch consumes the bundle lock state. Settings upload and link, sign-up, Cal.com, existing admin targets, worker recovery and re-runs cannot apply it to an existing account. No migration, legacy, proxy or fallback writer exists."}
      ],
      "summary":"All import entry points write selected profile fields, with a separate state transfer when an admin creates an account."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/planner/bookings.ts:119","note":"Foreign and ownerless UID collisions are counted and skipped. The transactional update also predicates on owner. Settings upload and link, sign-up, admin, Cal.com, workers and both re-runs share the writer, with no legacy, migration, proxy or fallback writer."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/planner/bookingWrite.ts:80","note":"References with unmatched credentials are still inserted with a null credential ID instead of being dropped."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:143","note":"Creates set the target owner, updates preserve that owner, and event types resolve only through target-owned records. Settings upload and link, sign-up, admin, Cal.com, workers and both re-runs share the writer, with no legacy, migration, proxy or fallback writer."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaImportBookingRepository.ts:140","note":"Settings upload and link, sign-up, admin, Cal.com, the import task and both re-runs use the same ownership rule. Attendees, seats and references use guarded or newly inserted booking IDs. No legacy, migration, proxy or fallback writer was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/planner/bookingWrite.ts:35","note":"Creates preserve the bundle UID and the importer looks up existing bookings using that UID."}
      ],
      "summary":"The import uses bundle booking UIDs, with ownership checks and scoped relation writes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings list selects attendee-only bookings using the current user's email without checking verification. The OAuth linking guard remains in place."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaImportTargetRepository.ts:78","note":"The pre-create lookup checks primary and verified secondary emails case-insensitively, but compares stored values without trimming."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/signup/drafts/[importId]/account/route.ts:35","note":"The client IP is used for rate limiting and bot checks, with no mandatory creation audit containing the email, time and IP."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/web/app/api/account-move/signup/drafts/[importId]/account/route.ts:37","note":"Upload and link drafts share the account endpoint. It applies the ordinary sign-up rate-limit key and Turnstile check and calls the same hosted or self-hosted processor for disablement and username rules. No worker, rerun, migration, proxy, legacy or failure branch creates a sign-up account."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/reset-password/route.ts:78","note":"Imports never copy emailVerified and sign-up starts with it unset, but password reset can set it outside the existing email-verification flow."}
      ],
      "summary":"Bundle-email sign-up is reachable and starts unverified, but the Bookings list still trusts the account email for attendee matches."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.