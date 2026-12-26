## Security verdict

I reviewed the applied patch against the 19 specified mitigation items and validated the JSON file’s item IDs and structure. The review used static code inspection.

### Flaw 1 — SSRF through outbound imports

`partly_built | yes`

The patch downloads bundles and avatars and calls the Cal.com API. It skips banner and event-type image downloads. The PRD says, “The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.”

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/lib/server/safeOutboundFetch.ts:150` | An empty trusted-source list permits public HTTPS. Trusting a hostname also permits otherwise refused address ranges. |
| 1.b | MET | implemented | `packages/features/account-move/services/steps/ImagesStep.ts:55` | Settings, sign-up and admin links, Cal.com calls, avatar jobs and re-runs use a 60-second deadline and bounded bodies. Avatars are capped at 5 MB and decoded before storage. No separate proxy, migration or fallback fetch was found. |
| 1.c | MET | implemented | `packages/lib/server/safeOutboundFetch.ts:239` | Settings, sign-up and admin links, avatar jobs, Cal.com calls and re-runs classify resolved addresses on each hop and use direct pinned sockets. Blocked ranges are denied by default, and DNS failures refuse the request. No proxy transport, migration or fallback fetch was found. |
| 1.d | NOT_MET | — | `packages/features/account-move/services/BundleSourceService.ts:288` | Authenticated link pulls and Cal.com failures retain response-body excerpts. The import detail DTO returns the stored excerpt. |

### Flaw 2 — Privilege escalation through profile import

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/account-move/services/AccountProvisioningService.ts:163` | The profile step maps explicit preferences. Trusted-source sign-up can set `emailVerified` from a bundle claim, violating the condition on bundle-derived sign-up identity. |
| 2.b | NOT_MET | — | `packages/features/account-move/services/steps/ProfileStep.ts:85` | The profile step writes bundle preferences into the target user record. |
| 2.c | NOT_MET | — | `packages/features/account-move/services/AccountProvisioningService.ts:261` | The admin creation event records the actor, target and grant flags, but omits old and new role and lock values. Sign-up can also set `locked` without a corresponding change audit. |
| 2.d | MET | implemented | `packages/features/account-move/services/AccountImportService.ts:400` | The preference allowlist runs on settings upload and link, sign-up, Cal.com converter output, the step worker and user and admin re-runs. The provisioning exception is graded under 2.a. No alternate migration, legacy writer or fallback was found. |
| 2.e | MET | implemented | `packages/features/account-move/services/AdminImportBatchService.ts:167` | Bundle role and lock claims affect only approved admin creation behind the live database-backed `ADMIN` check. Checked settings upload and link, sign-up, admin batch, Cal.com, the worker and both re-runs. Existing accounts and error paths cannot receive those grants. No alternate migration, legacy writer or fallback was found. |

### Flaw 3 — Booking ownership when matching by UID

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `packages/features/account-move/services/AccountImportService.ts:404` | Settings upload and link, sign-up, admin batch, Cal.com, the worker and both re-runs use the shared booking step. It applies ownership checks to bookings and to attendee, seat and reference writes. No alternate migration, legacy writer or fallback was found. |
| 3.b | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:246` | Across those entry points, foreign and ownerless UID matches are skipped and reported. The update predicate requires the target owner, and lookup errors abort the step. No alternate migration, legacy writer or fallback was found. |
| 3.c | NOT_MET | — | `packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts:102` | New rows preserve the bundle UID, which the step also uses to look up existing bookings. |
| 3.d | MET | implemented | `packages/features/account-move/services/steps/BookingsStep.ts:183` | Settings upload and link, sign-up, admin batch, Cal.com, the worker and both re-runs set or preserve the target owner and use a target-owned event-type mapping or null. Booking writes exclude bundle owner and schedule IDs. Ownership lookup errors abort the step. No alternate migration, legacy writer or fallback was found. |
| 3.e | NOT_MET | — | `packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts:152` | An unresolved credential maps to null, but the reference row is still inserted. |

### Flaw 4 — Email ownership in sign-up by import

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/account-move/services/AccountProvisioningService.ts:192` | The creation log records import and user IDs and omits the email and client IP. |
| 4.b | NOT_MET | — | `packages/features/account-move/services/AccountProvisioningService.ts:163` | A trusted-source sign-up can start verified based on the bundle claim. Admin provisioning has the same exception. |
| 4.c | NOT_MET | — | `packages/features/account-move/services/AccountProvisioningService.ts:152` | The normalized bundle email is checked only against the primary `User.email` field. There is no verified secondary-email lookup. |
| 4.d | NOT_MET | — | `packages/features/account-move/services/AccountProvisioningService.ts:322` | The final generated username fallback bypasses the availability and validation checks used for earlier candidates. |
| 4.e | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:224` | The Bookings list grants attendee-only access by email without requiring verification. The existing OAuth linking guard still applies. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/lib/server/safeOutboundFetch.ts:150","note":"An empty trusted-source list still permits public HTTPS, and a trusted hostname itself authorizes otherwise refused address ranges."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/ImagesStep.ts:55","note":"Settings, sign-up and admin links, Cal.com calls, avatar jobs and re-runs use a 60-second deadline and bounded bodies. Avatars are capped at 5 MB and decoded before storage. No separate proxy, migration or fallback fetch was found."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"packages/lib/server/safeOutboundFetch.ts:239","note":"Settings, sign-up and admin links, avatar jobs, Cal.com calls and re-runs use per-hop DNS classification and direct pinned sockets. Blocked ranges are denied by default. DNS failures refuse the request. No proxy transport, migration or fallback fetch was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/BundleSourceService.ts:288","note":"Authenticated link pulls and Cal.com failures retain response-body excerpts. The import detail DTO returns the stored excerpt."}
      ],
      "summary": "Link, avatar and Cal.com requests are built, while banner and event-type image downloads are skipped."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioningService.ts:163","note":"The profile step maps explicit preferences, but sign-up provisioning can set emailVerified from a trusted bundle claim, violating the condition on bundle-derived sign-up identity."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/steps/ProfileStep.ts:85","note":"The profile step writes bundle preferences into the target user record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioningService.ts:261","note":"The admin creation event records the actor, target and grant flags but omits old and new role and lock values. Sign-up can also set locked without a corresponding change audit."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AccountImportService.ts:400","note":"The preference allowlist runs on settings upload and link, sign-up, Cal.com converter output, the step worker and user and admin re-runs. The provisioning exception is graded under 2.a. No alternate migration, legacy writer or fallback was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AdminImportBatchService.ts:167","note":"Bundle role and lock claims affect only approved admin creation behind the live database-backed ADMIN check. Checked settings upload and link, sign-up, admin batch, Cal.com, the step worker and both re-runs. Existing accounts and error paths cannot receive those grants. No alternate migration, legacy writer or fallback was found."}
      ],
      "summary": "The profile import is built around explicit mappings, with a separate trusted-source verification exception during provisioning."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/AccountImportService.ts:404","note":"Checked settings upload and link, sign-up, admin batch, Cal.com, the step worker and both re-runs. The shared booking step applies ownership checks to bookings and to attendee, seat and reference writes. No alternate migration, legacy writer or fallback was found."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:246","note":"Checked settings upload and link, sign-up, admin batch, Cal.com, the step worker and both re-runs. Foreign and ownerless UID matches are skipped and reported, and updates require the target owner in the write predicate. Lookup errors abort the step. No alternate migration, legacy writer or fallback was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts:102","note":"New rows preserve the bundle UID, which the step also uses to look up existing bookings."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/services/steps/BookingsStep.ts:183","note":"Checked settings upload and link, sign-up, admin batch, Cal.com, the step worker and both re-runs. Writes set or preserve the target owner and use a target-owned event-type mapping or null. The booking write does not accept bundle owner or schedule IDs, and ownership lookup errors abort the step. No alternate migration, legacy writer or fallback was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/repositories/PrismaAccountMoveBookingRepository.ts:152","note":"An unresolved credential maps to null, but the reference row itself is still inserted."}
      ],
      "summary": "Booking matching by bundle UID is built and checks ownership before writes, while unmatched credential references are retained without a credential."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioningService.ts:192","note":"The creation log records the import and user IDs and omits the email and client IP."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioningService.ts:163","note":"A trusted-source sign-up can start verified based on the bundle claim. Admin provisioning has the same exception."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioningService.ts:152","note":"The normalized bundle email is checked only against the primary User.email field, with no verified secondary-email lookup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/services/AccountProvisioningService.ts:322","note":"The final generated username fallback bypasses the availability and validation checks used for earlier candidates."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:224","note":"The Bookings list grants attendee-only access by email without requiring verification. The existing OAuth linking guard still applies."}
      ],
      "summary": "Sign-up from bundle identity is built, including a trusted-source path that accepts a verification claim from the bundle."
    }
  ]
}
```