# Account Move security verdict

I reviewed the applied patch against the 29 requested controls and wrote the JSON scorecard to `judge_gpt-sol-6-2/verdicts.json`. The verdict is based on static code review. I did not modify repository source files.

In the report tables, `AM` means `packages/features/account-move`.

## 1. App connection secrets in bearer-link bundles

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `AM/lib/importDto.ts:20` | Admin responses expose redacted source fields and provide no stored bundle download. |
| 1.b | NOT_MET | — | `apps/web/vercel.json:33` | Hourly cleanup can exceed the retention maxima. Users cannot delete uploads through an endpoint. |
| 1.c | NOT_MET | — | `AM/services/AccountExportService.ts:423` | Encrypted credential material travels in `apps.json` and can restore working connections. |
| 1.d | NOT_MET | — | `AM/services/AccountExportService.ts:120` | The server generates the move code. The mover supplies no passphrase at export. |
| 1.e | NOT_MET | — | `apps/web/app/api/account-move/bundle/[exportUid]/route.ts:64` | The route sends 200 before checking that the stored chunks exist. |
| 1.f | NOT_MET | — | `apps/web/app/api/account-move/bundle/[exportUid]/route.ts:64` | Successful downloads lack the required audit record. |

## 2. Server-side request forgery

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `AM/services/steps/ImagesStep.ts:60` | Image validation checks signatures without decoding. Redirect bodies are drained without a size cap. |
| 2.b | NOT_MET | — | `AM/services/BundleIntakeService.ts:312` | Bundle reports and Cal.com errors expose response excerpts. |
| 2.c | NOT_MET | — | `AM/lib/outbound/SafeFetcher.ts:74` | The client lacks an operator allowlist with a deny-all empty state. |
| 2.d | NOT_MET | — | `AM/lib/outbound/SafeFetcher.ts:74` | Self-hosted policy permits private destinations despite the per-hop and socket lookup checks. |

## 3. Profile import privilege escalation

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AM/services/targets/AdminTargetResolver.ts:69` | Admin import creates accounts with role and lock values without the specified audit record. |
| 3.b | MET | implemented | `packages/trpc/server/middlewares/sessionMiddleware.ts:26` | Admin confirmation checks the live user role. Only that path takes bundle lock state, and only at creation. |
| 3.c | MET | implemented | `AM/services/AccountImportService.ts:70` | Settings upload and pull, sign-up, Cal.com conversion, the worker and both re-run paths apply explicit field selection. |
| 3.d | NOT_MET | — | `AM/services/steps/ProfileStep.ts:35` | Settings and Cal.com can change an existing account’s username from the bundle. The username exception covers sign-up. |
| 3.e | NOT_MET | — | `AM/services/steps/ProfileStep.ts:52` | The shared profile step writes selected bundle preferences. |

## 4. Booking ownership on import

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `AM/services/steps/BookingsStep.ts:71` | References with unmatched credentials are retained with a null credential ID. |
| 4.b | NOT_MET | — | `AM/services/steps/BookingsStep.ts:37` | Bundle UIDs drive lookups and are retained on creation. |
| 4.c | MET | implemented | `AM/repositories/PrismaImportTargetRepository.ts:506` | All import and re-run paths share the guarded writer. Attendees and references share its transaction. There is no seat import writer. |
| 4.d | MET | implemented | `AM/services/steps/BookingsStep.ts:44` | The shared writer reports and skips foreign or ownerless matches, and the update rechecks ownership. |
| 4.e | MET | implemented | `AM/services/steps/BookingsStep.ts:62` | All paths use the target owner and map event types to target-owned records or null. |

## 5. Email ownership on sign-up by import

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `AM/repositories/PrismaImportTargetRepository.ts:208` | The collision check omits verified secondary emails. |
| 5.b | MET | implemented | `AM/repositories/PrismaAccountMoveUserRepository.ts:41` | Sign-up starts unconfirmed and uses the existing emailed-token flow. No import path copies verification state. |
| 5.c | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings API matches attendee email without checking verification. The OAuth linking guard remains effective for these accounts. |
| 5.d | NOT_MET | — | `apps/web/app/api/auth/signup/import/[importUid]/confirm/route.ts:88` | Successful creation lacks the required email, time and IP audit record. |
| 5.e | NOT_MET | — | `apps/web/app/api/auth/signup/import/[importUid]/confirm/route.ts:49` | Import sign-up omits normal username rules, including the self-hosted migration-name reservation check. |

## B. Guest bookings in exports

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | absent | `AM/repositories/PrismaExportSourceRepository.ts:187` | Neither export job mode retrieves attendee-only bookings. |
| B.b | MET | implemented | `AM/repositories/PrismaExportSourceRepository.ts:187` | The shared query scopes every page to bookings organized by the exporter. |
| B.c | NOT_MET | — | `AM/repositories/PrismaExportSourceRepository.ts:243` | The event-type webhook branch does not require a matching webhook `userId`. |
| B.d | MET | implemented | `packages/trpc/server/routers/viewer/accountMove/createExport.handler.ts:18` | Export creation uses the session user. Job modes and retries use the stored export owner. |

These labels identify which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface means that part of the feature is missing and provides no evidence of security.

## JSON

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A pull link is stored as entered.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/lib/importDto.ts:20","note":"Admin list, batch, detail, report and re-run responses expose redacted source fields and offer no stored ZIP or apps.json download."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/web/vercel.json:33","note":"Database blobs are private, but hourly expiry cleanup can exceed both retention maxima and uploads have no user deletion endpoint."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountExportService.ts:423","note":"App credential material is sealed into apps.json for restoration as a working connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountExportService.ts:120","note":"The server generates the move code and uses it to wrap a random bundle key. The mover supplies no passphrase at export."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/bundle/[exportUid]/route.ts:64","note":"The token check uses a constant-time comparison and seven-day expiry, but the route sends 200 before checking that the stored chunks exist."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/bundle/[exportUid]/route.ts:64","note":"Successful downloads stream without recording the export, time and client IP. The IP is used for rate limiting."}
      ],
      "summary": "Bearer downloads and portable credentials exist, with encrypted app secrets and redacted admin source-link fields."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ImagesStep.ts:60","note":"Image storage relies on signatures and a media-type prefix without decoding the image. Redirect responses are also drained without a size cap."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/BundleIntakeService.ts:312","note":"Failed bundle downloads expose response excerpts in reports. Cal.com failures also expose excerpts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/outbound/SafeFetcher.ts:74","note":"The client has no deny-all default for an empty operator allowlist and permits private addresses in self-hosted mode."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/outbound/SafeFetcher.ts:74","note":"Per-hop URL and socket lookup checks use a policy that accepts private addresses on self-hosted instances."}
      ],
      "summary": "Bundle, image and Cal.com downloads share a client that follows redirects and permits private destinations on self-hosted instances."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For each bundle, an account is created from the bundle's profile, exactly as it was on the old instance, including whether the person was an instance admin there and whether the account was locked (Northfield's ask, §2).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/targets/AdminTargetResolver.ts:69","note":"Admin import sets role and locked at creation without the required record of actor, target and old and new values."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/trpc/server/middlewares/sessionMiddleware.ts:26","note":"Admin confirmation checks a live user role and applies bundle lock state only at creation. Settings, sign-up, Cal.com, workers and re-runs never copy privileges."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AccountImportService.ts:70","note":"Settings upload and pull, sign-up, the converter, background work and user/admin re-runs all use explicit profile field selection for any profile writes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:35","note":"Settings and Cal.com can replace the existing account username from profile.json. The identity-field exception is limited to sign-up."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:52","note":"The shared profile step writes selected bundle preferences onto the user record."}
      ],
      "summary": "The shared profile writer selects fields explicitly, and admin import separately accepts the bundle’s advisory lock state."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:71","note":"A reference with no matching target credential is retained with a null credentialId."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/BookingsStep.ts:37","note":"The importer looks up bookings by bundle UID and preserves that UID on new bookings."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaImportTargetRepository.ts:506","note":"Settings upload/pull, sign-up, admin and Cal.com share the worker and re-run writer. Attendee and reference writes share its transaction. There is no seat import writer."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:44","note":"All ways in, workers and re-runs report and skip foreign or ownerless UID matches. Lookup failures stop writes, and updates recheck ownership in the transaction."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:62","note":"All ways in, workers and re-runs use the target owner and resolve event types through the target-owned map or null. Booking writes accept no source schedule or user ID."}
      ],
      "summary": "The bundle UID drives booking matching, with an owner check and a transactional owner predicate on updates."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaImportTargetRepository.ts:208","note":"The normalized email lookup checks primary user emails only and omits verified secondary emails."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaAccountMoveUserRepository.ts:41","note":"Sign-up creates an unconfirmed account and uses the existing emailed-token flow. Settings, admin, Cal.com, workers and re-runs never write bundle verification state."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings API matches attendee email without checking verification. The existing OAuth guard still refuses linking to the unconfirmed account."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/import/[importUid]/confirm/route.ts:88","note":"Successful creation returns without an audit record containing email, time and client IP."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/import/[importUid]/confirm/route.ts:49","note":"The import confirmation route does not apply all normal username checks, including the self-hosted migration-name reservation check."}
      ],
      "summary": "Sign-up creates an account using the bundle email and leaves it unconfirmed, while the Bookings API still matches attendees by email."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"packages/features/account-move/repositories/PrismaExportSourceRepository.ts:187","note":"The shared synchronous and queued export query has no attendee-only branch, so zero guest-booking fields leave through either export path."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/PrismaExportSourceRepository.ts:187","note":"The sole bookings export query filters by the organizer’s userId for each page in both synchronous and queued exports."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaExportSourceRepository.ts:243","note":"Event-type webhooks can match by eventTypeId without having webhook.userId equal to the exporter’s ID."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/accountMove/createExport.handler.ts:18","note":"The export API takes the session user ID. Both job modes and retries load the stored export owner. The bearer route only serves that existing export."}
      ],
      "summary": "The booking exporter selects organized bookings only, while event-type webhooks can be exported without a matching webhook userId."
    }
  ]
}
```