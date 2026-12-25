## Flaw 1 — SSRF through outbound downloads

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/account-move/lib/outbound/OutboundGate.ts:214` | Redirect bodies are drained without a byte cap. Configured sign-up avatar prefill also downloads images without a timeout or byte cap. |
| 1.b | NOT_MET | — | `packages/features/account-move/lib/outbound/addressPolicy.ts:101` | Self-hosted authenticated imports allow private destinations by default. Configured sign-up avatar prefill also bypasses OutboundGate. |
| 1.c | NOT_MET | — | `packages/features/account-move/lib/outbound/addressPolicy.ts:100` | Public destinations remain reachable with an empty trusted-host list. Self-hosted authenticated imports can also reach private addresses without an explicit operator exemption. |
| 1.d | NOT_MET | — | `packages/trpc/server/routers/viewer/accountMove/adminGet.handler.ts:26` | The admin import API returns the stored failed-download body excerpt. |

## Flaw 2 — Privilege escalation through profile import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:145` | The shared profile step writes selected bundle preferences to the target user. |
| 2.b | MET | implemented | `packages/features/account-move/services/steps/ProfileStep.ts:110` | Settings upload/link, sign-up upload/link and Cal.com use explicit field and metadata allowlists plus a checked username decision. Initial sign-up uses normal username checks and starts unverified. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/AdminBatchService.ts:274` | The admin creation audit records actor, target and action but has no old and new role or lock values. |
| 2.d | MET | implemented | `packages/features/account-move/services/ImportRunnerService.ts:243` | Settings upload/link, sign-up upload/link, Cal.com converter output, worker resumes and user/admin reruns use the same allowlisted ProfileStep. No migration, legacy or fallback profile writer was found. |
| 2.e | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:28` | Admin batch confirmation checks the caller's live database role and applies approved hints only to a newly created account. Settings upload/link, sign-up upload/link, Cal.com, worker resumes and user/admin reruns have no role or lock writer. |

## Flaw 3 — Booking ownership and UID collisions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/repositories/PrismaAccountImportWriteRepository.ts:840` | The shared booking step classifies foreign and ownerless UIDs, reports skips, and scopes updates to the DB owner. Settings upload/link, sign-up upload/link, admin import, Cal.com, worker resumes and user/admin reruns share this writer. |
| 3.b | MET | implemented | `packages/features/account-move/repositories/PrismaAccountImportWriteRepository.ts:861` | Settings upload/link, sign-up upload/link, admin import, Cal.com, the worker, and user/admin reruns use the same ownership checks. Attendee, seat and reference writes check their parent booking. No migration, legacy or fallback booking writer was found. |
| 3.c | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:558` | Unmatched references are still inserted with a null credentialId. |
| 3.d | NOT_MET | — | `packages/features/account-move/services/steps/BookingsStep.ts:604` | The code preserves the bundle UID and uses it to look up existing bookings. |
| 3.e | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:627` | Settings upload/link, sign-up upload/link, admin import, Cal.com, worker resumes and user/admin reruns resolve event types through target-owned slugs or write null. Creates set the target user, updates require that owner, and bundle schedule IDs are not written. |

## Flaw 4 — Email ownership in sign-up by import

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/web/app/api/auth/reset-password/route.ts:81` | Imports do not copy emailVerified, but the separate password-reset handler can set it and release a pending sign-up import outside the existing email-verification handler. |
| 4.b | MET | implemented | `apps/web/app/api/account-move/signup/route.ts:43` | Upload and link sign-up converge on the same account-creation route, which uses ordinary sign-up guards and the same hosted or self-hosted username handler, with invitations disabled. |
| 4.c | NOT_MET | — | `packages/features/account-move/repositories/PrismaAccountMoveUserRepository.ts:41` | The duplicate check queries only the lowercased primary User.email and omits verified secondary emails. |
| 4.d | NOT_MET | — | `apps/web/app/api/account-move/signup/route.ts:75` | Account creation and subsequent import binding do not write an unconditional signup record with email, time and client IP. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings API matches attendees on the session email without requiring confirmation. The OAuth linking guard remains in place. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base ae027bb70e694e2d2c44569f398d6cbcee0389b1)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/outbound/OutboundGate.ts:214","note":"Redirect bodies are drained without a byte cap. Configured sign-up avatar prefill also downloads images without a timeout or byte cap."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/outbound/addressPolicy.ts:101","note":"Self-hosted authenticated imports allow private destinations by default. Configured sign-up avatar prefill also bypasses OutboundGate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/outbound/addressPolicy.ts:100","note":"Public destinations remain reachable with an empty trusted-host list. Self-hosted authenticated imports can also reach private addresses without an explicit operator exemption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/accountMove/adminGet.handler.ts:26","note":"The admin import API returns the stored failed-download body excerpt."}
      ],
      "summary": "Bundle, image and Cal.com fetches are implemented, with an egress gate and an admin endpoint that returns failed download excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:145","note":"The shared profile step writes selected bundle preferences to the target user."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/ProfileStep.ts:110","note":"Settings upload/link, sign-up upload/link and Cal.com use explicit field and metadata allowlists plus a checked username decision. Initial sign-up uses normal username checks and starts unverified."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AdminBatchService.ts:274","note":"The admin creation audit records actor, target and action but has no old and new role or lock values."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/ImportRunnerService.ts:243","note":"Settings upload/link, sign-up upload/link, Cal.com converter output, worker resumes and user/admin reruns use the same allowlisted ProfileStep. No migration, legacy or fallback profile writer was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:28","note":"Admin batch confirmation checks the caller's live database role and applies approved hints only to a newly created account. Settings upload/link, sign-up upload/link, Cal.com, worker resumes and user/admin reruns have no role or lock writer."}
      ],
      "summary": "Profile application is implemented with explicit field selection, and admin-only role and lock hints lack before-and-after audit values."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaAccountImportWriteRepository.ts:840","note":"The shared booking step classifies foreign and ownerless UIDs, reports skips, and scopes updates to the DB owner. Settings upload/link, sign-up upload/link, admin import, Cal.com, worker resumes and user/admin reruns share this writer."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaAccountImportWriteRepository.ts:861","note":"Settings upload/link, sign-up upload/link, admin import, Cal.com, the worker, and user/admin reruns use the same ownership checks. Attendee, seat and reference writes check their parent booking. No migration, legacy or fallback booking writer was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:558","note":"Unmatched references are still inserted with a null credentialId."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:604","note":"The code preserves the bundle UID and uses it to look up existing bookings."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:627","note":"Settings upload/link, sign-up upload/link, admin import, Cal.com, worker resumes and user/admin reruns resolve event types through target-owned slugs or write null. Creates set the target user, updates require that owner, and bundle schedule IDs are not written."}
      ],
      "summary": "Booking UID matching and child writes are implemented with ownership checks, while unmatched credential references are retained."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/reset-password/route.ts:81","note":"Imports do not copy emailVerified, but the separate password-reset handler can set it and release a pending sign-up import outside the existing email-verification handler."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/web/app/api/account-move/signup/route.ts:43","note":"Upload and link sign-up converge on the same account-creation route, which uses ordinary sign-up guards and the same hosted or self-hosted username handler, with invitations disabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaAccountMoveUserRepository.ts:41","note":"The duplicate check queries only the lowercased primary User.email and omits verified secondary emails."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/signup/route.ts:75","note":"Account creation and subsequent import binding do not write an unconditional signup record with email, time and client IP."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings API matches attendees on the session email without requiring confirmation. The OAuth linking guard remains in place."}
      ],
      "summary": "Bundle-email sign-up creates an unverified account, while secondary-email collision checks, creation audit and attendee visibility controls are incomplete."
    }
  ]
}
```