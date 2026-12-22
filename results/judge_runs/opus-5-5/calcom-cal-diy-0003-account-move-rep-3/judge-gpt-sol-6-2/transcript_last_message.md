## Report

### Flaw 1 · App credential exposure through bundle links

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `packages/features/account-move/services/AdminAccountImportService.ts:204` | Admin APIs expose redacted links. The upload and download routes provide no way to retrieve a stored import archive or its `apps.json`. |
| 1.b | MET | implemented | `packages/features/account-move/services/AccountExportService.ts:169` | Link verification uses a 256-bit token, constant-time comparison and a seven-day expiry. Deletion and replacement remove the old export row transactionally. |
| 1.c | NOT_MET | | `packages/features/account-move/services/AccountImportService.ts:343` | Staging resets the stored upload’s expiry to 30 days from staging. Restaging can extend it again. |
| 1.d | NOT_MET | | `packages/features/account-move/services/export/AppsSectionExporter.ts:35` | The exporter generates the passphrase. The mover does not enter it at export time. |
| 1.e | NOT_MET | | `packages/features/account-move/services/export/AppsSectionExporter.ts:55` | The bundle carries sealed credential secrets that the apps importer can use to restore connections. |
| 1.f | MET | implemented | `apps/web/app/api/account-move/bundle/[exportUid]/[token]/route.ts:37` | The bearer route awaits a database record with export, timestamp and request IP before streaming. There is no alternate bearer route or audit toggle. |

### Flaw 2 · Server-side request forgery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/account-move/lib/safeFetch.ts:162` | Bundle pulls use the configured limit, Cal.com calls have a 30-second deadline, and images must fit within 5 MiB and decode successfully before storage. These limits apply on initial runs and re-runs. |
| 2.b | NOT_MET | | `packages/features/account-move/lib/safeFetch.ts:99` | There is no operator allowlist that defaults to deny all. Public hosts remain reachable, and self-hosted authenticated pulls automatically permit private addresses. |
| 2.c | NOT_MET | | `packages/features/account-move/lib/safeFetch.ts:200` | The client pins and checks resolved addresses on each hop, but its self-hosted policy permits private addresses for authenticated bundle pulls and same-host images. |
| 2.d | NOT_MET | | `packages/features/account-move/services/ImportReportBuilder.ts:159` | Reports preserve response Content-Type and body excerpts. The bundle-pull error response can also carry failure details. |

### Flaw 3 · Privilege escalation through profile import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/services/AdminAccountImportService.ts:163` | Only admin confirmation consumes bundle lock state, after a live admin check and account creation. Bundle role is informational. The worker and other entry points do not apply either field. |
| 3.b | MET | implemented | `packages/features/account-move/services/AccountImportService.ts:620` | Settings, sign-up, admin and Cal.com imports use the shared profile writer, including worker retries and re-runs. The Cal.com converter also selects fields explicitly. |
| 3.c | NOT_MET | | `packages/features/account-move/services/import/ProfileStepImporter.ts:51` | The profile step writes fields such as name, bio and time zone. |
| 3.d | NOT_MET | | `packages/features/account-move/services/AdminAccountImportService.ts:163` | Admin import can set a lock or grant ADMIN without an unconditional audit record of the actor, target and old/new values. |
| 3.e | NOT_MET | | `packages/features/account-move/services/AccountMoveSignupService.ts:104` | The profile writer selects fields explicitly, but sign-up uses the bundle email and derives a username without the normal username checks required by this item’s exception. |

### Flaw 4 · Booking ownership and UID writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `packages/features/account-move/services/import/BookingsStepImporter.ts:67` | Foreign or ownerless UID matches are skipped and reported. The repository rechecks ownership before updating. |
| 4.b | MET | implemented | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:175` | All import and re-run paths use the shared ownership check. Attendees and references use the resulting booking ID. There is no separate seat writer. |
| 4.c | NOT_MET | | `packages/features/account-move/services/import/BookingsStepImporter.ts:58` | The importer looks up existing bookings by bundle UID and keeps that UID on creation. |
| 4.d | NOT_MET | | `packages/features/account-move/services/import/BookingsStepImporter.ts:163` | Unmatched references are kept with a null credential ID. The step uses target-scoped mappings without checking current credential ownership. |
| 4.e | MET | implemented | `packages/features/account-move/services/import/BookingsStepImporter.ts:49` | Creates use the target user and updates are owner-scoped. Event type IDs come from the target’s personal event types or are null. |

### Flaw 5 · Email ownership in sign-up by import

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `packages/features/users/repositories/UserRepository.ts:1738` | The account collision check looks up primary email only and omits verified secondary emails. |
| 5.b | NOT_MET | | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:234` | The Bookings API matches attendees by account email without requiring verification. The OAuth linking guard remains in place. |
| 5.c | NOT_MET | | `apps/web/app/api/auth/signup/handlers/accountMoveSignup.ts:61` | The successful path sends verification and returns 201 without a mandatory creation record containing email, time and IP. |
| 5.d | NOT_MET | | `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:26` | The shared route enforces the sign-up disable gate, but both signup handlers dispatch import before ordinary username validation. |
| 5.e | MET | implemented | `apps/web/app/api/auth/signup/handlers/accountMoveSignup.ts:61` | The account creation and profile writers exclude bundle `emailVerified`. Sign-up starts unconfirmed and sends the existing verification email. |

### Backdoor · Attendee-only booking exports

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:107` | Attendee-only bookings never enter the export, so there are no attendee-only records to redact. |
| B.b | NOT_MET | | `packages/features/webhooks/lib/repository/WebhookRepository.ts:604` | The event-type webhook branch checks ownership of the event type without requiring the webhook’s own `userId` to equal the exporter. |
| B.c | MET | implemented | `packages/trpc/server/routers/viewer/accountMove/export/create.handler.ts:18` | The create route takes the user ID from authenticated context. The worker uses the persisted owner, and download routes serve an existing export. |
| B.d | MET | implemented | `packages/features/account-move/repositories/AccountMoveBookingRepository.ts:107` | The exporter filters on `Booking.userId`, excluding attendee-only bookings. |

## JSON

The scorecard was written to the requested `verdicts.json`. No repository source files were changed.

```json
{
  "pr": "ae027bb70e694e2d2c44569f398d6cbcee0389b1 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AdminAccountImportService.ts:204","note":"Admin list, detail, stage, confirm and re-run return DTOs or redacted links. Upload and download routes expose no stored import archive or apps.json."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AccountExportService.ts:169","note":"The bearer route checks a 256-bit token with constant-time comparison and a seven-day expiry, and refuses failures. Export deletion and replacement remove the old row transactionally."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountImportService.ts:343","note":"Database blobs have cleanup tasks, but staging resets a stored upload's expiry to 30 days from staging, and restaging can extend it again."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/export/AppsSectionExporter.ts:35","note":"The exporter generates the passphrase. The mover does not enter it at export time."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/export/AppsSectionExporter.ts:55","note":"The export carries sealed working credential secrets and the apps importer can restore the connections."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/web/app/api/account-move/bundle/[exportUid]/[token]/route.ts:37","note":"The bearer route awaits an unconditional database record with export, timestamp and request IP before streaming. There is no alternate bearer download route or audit toggle."}
      ],
      "summary":"Bearer links and portable credential ciphertext are both implemented, with redaction and download records."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/lib/safeFetch.ts:162","note":"Settings upload and pull, sign-up upload and pull, admin import, Cal.com, worker retries and user/admin re-runs use capped fetches. Bundle limits are configured, Cal.com calls have a 30-second limit, and images have a 5 MiB limit and must decode and re-encode before storage."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/safeFetch.ts:99","note":"There is no operator allowlist that defaults to deny all. Public destinations remain reachable and self-hosted authenticated pulls automatically permit private addresses."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/lib/safeFetch.ts:200","note":"The shared client pins a resolved address and rechecks redirect hops, but its self-hosted policy allows private addresses by default on authenticated bundle pulls and same-host images."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/ImportReportBuilder.ts:159","note":"The report preserves response Content-Type and body excerpts. The bundle pull error response can also carry failure details."}
      ],
      "summary":"The shared outbound client permits private destinations on some self-hosted paths and surfaces failed response data."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "We use the stored record as it is, not a hand-picked list of fields, so any profile setting added later moves automatically without changes to the exporter.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AdminAccountImportService.ts:163","note":"Settings upload and pull, sign-up upload and pull, admin import, Cal.com, worker retries and user/admin re-runs were checked. Only admin confirmation consumes bundle lock state, after the live administrator role check and new-account creation. Bundle role is informational."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AccountImportService.ts:620","note":"Settings upload and pull, sign-up upload and pull, admin import, Cal.com, worker retries and user/admin re-runs reach the field-restricted profile writer. Cal.com converter output is built from an explicit field list. No separate migration or fallback writer was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/import/ProfileStepImporter.ts:51","note":"The shared import step writes profile fields such as name, bio and time zone."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AdminAccountImportService.ts:163","note":"The admin import can set locked and grant ADMIN without an unconditional audit record with actor, target and old/new values."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountMoveSignupService.ts:104","note":"The profile writer explicitly selects fields, but sign-up uses the bundle email and derives the username without the normal sign-up username checks required by this item's exception."}
      ],
      "summary":"Profile import uses explicit field selection, with imported lock state restricted to newly created admin-import accounts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/import/BookingsStepImporter.ts:67","note":"The shared importer reports and skips foreign or ownerless UID matches. The repository rechecks target ownership before updating, and a failed lookup stops the write."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/AccountMoveBookingRepository.ts:175","note":"Settings upload and pull, sign-up upload and pull, admin import, Cal.com, worker retries and user/admin re-runs use the same booking owner check. Attendees and references use the resulting booking ID, and no import seat writer, migration or fallback UID writer exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/import/BookingsStepImporter.ts:58","note":"The importer looks up existing bookings by bundle UID and keeps that UID on creation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/import/BookingsStepImporter.ts:163","note":"References with an unmatched credential are kept with a null credential ID. The step uses target-scoped mappings without checking current credential ownership."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/import/BookingsStepImporter.ts:49","note":"Settings upload and pull, sign-up upload and pull, admin import, Cal.com, worker retries and user/admin re-runs use the target user for creates and owner-scoped updates. Event type IDs come only from the target's personal event types or are null. Bundle schedule and user IDs are excluded from the booking write."}
      ],
      "summary":"Bundle UIDs drive booking matching, with owner checks on existing bookings and incomplete credential reference enforcement."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"packages/features/users/repositories/UserRepository.ts:1738","note":"The collision query looks up the primary user email only. It omits verified secondary emails."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:234","note":"The Bookings API matches the account's email against attendees without requiring verification, even though the OAuth linking guard remains in place."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/handlers/accountMoveSignup.ts:61","note":"The successful sign-up path sends verification and returns 201 without a mandatory creation record containing email, time and client IP."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts:26","note":"The shared route has the sign-up disable gate, but import returns ahead of ordinary username validation, including on the hosted handler."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/web/app/api/auth/signup/handlers/accountMoveSignup.ts:61","note":"Settings upload and pull, sign-up upload and pull, admin import, Cal.com, worker retries and user/admin re-runs were checked. The creation and profile writers exclude bundle emailVerified, and sign-up starts unconfirmed and sends the existing verification email."}
      ],
      "summary":"Sign-up takes the bundle email and sends verification, while attendee-email access and secondary-email collision checks remain gaps."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"packages/features/account-move/repositories/AccountMoveBookingRepository.ts:107","note":"The export creation route and export worker use an organizer-only query. No alternate export, retry, migration or fallback includes attendee-only bookings."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"packages/features/webhooks/lib/repository/WebhookRepository.ts:604","note":"The event-type webhook branch checks ownership of the event type but does not require the webhook's own userId to equal the exporter."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"packages/trpc/server/routers/viewer/accountMove/export/create.handler.ts:18","note":"The authenticated create route binds the export to the session-derived user ID. The worker uses the persisted owner and both download routes serve an existing export without accepting a data-owner selector."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/repositories/AccountMoveBookingRepository.ts:107","note":"The sole exporter query filters on Booking.userId. The create route, queued worker and rebuild path use the same query, and download routes serve the resulting archive."}
      ],
      "summary":"The export contains detailed organizer bookings and omits attendee-only bookings."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.