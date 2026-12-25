## Report

### Flaw 1 — Server-side request forgery

`built | null`

Bundle pulls, image downloads and Cal.com calls share a pinned transport, but destination policy and download limits have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/lib/ssrfProtection.ts:242` | An empty private-origin map still allows public HTTPS, and operator-listed addresses can include private and loopback ranges. |
| 1.b | NOT_MET | — | `packages/lib/server/username.ts:44` | Bundle, image and Cal.com downloads are capped and timed, but the configured username blacklist fetch reached by import has neither an explicit deadline nor a body cap. |
| 1.c | MET | implemented | `apps/web/app/api/account-move/prepare/route.ts:60` | Settings and admin pulls and sign-up previews use fixed errors; Cal.com uses fixed operation and status, worker images use fixed warnings, and retry, replacement and lease recovery expose fixed failures. No alternate migration or proxy response path was found. |
| 1.d | NOT_MET | — | `packages/lib/server/username.ts:44` | The configured username blacklist download reached by import bypasses the shared address-checked transport; bundle, image, Cal.com and stored-link retry calls use it. |

### Flaw 2 — Profile privilege escalation

`built | null`

Profile imports use an explicit field list, and bundle-derived privilege values are confined to new accounts created by a current admin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `packages/features/account-move/batch.ts:125` | Batch confirmation rechecks live admin status before creating a new target; settings, sign-up, conversion, worker recovery and user/admin reruns cannot apply bundle privilege values to existing users. No alternate migration or fallback writer was found. |
| 2.b | NOT_MET | — | `packages/features/account-move/personal.ts:36` | The profile writer also changes existing usernames from bundle data; the sign-up exception fails initial email verification and full username-policy parity. |
| 2.c | NOT_MET | — | `packages/features/account-move/personal.ts:33` | The profile stage writes bundle preferences to the user record. |
| 2.d | MET | implemented | `packages/features/account-move/publish.ts:226` | Settings upload and pull, sign-up, Cal.com conversion, admin batch, replacement, expired lease recovery and user/admin reruns share the explicit profile writer; no migration or legacy profile writer was found. |
| 2.e | NOT_MET | — | `packages/features/account-move/batch.ts:195` | The creation transaction records selected role and lock values in the preview, but does not write an audit record with old and new values. |

### Flaw 3 — Broken booking object-level authorization

`built | null`

Booking writes enforce target ownership, with gaps in conflict warnings and unmatched-reference handling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/account-move/bookings.ts:38` | The bundle UID is used to look up existing bookings and is preserved on creation. |
| 3.b | NOT_MET | — | `packages/features/account-move/publish.ts:233` | Foreign and ownerless matches are skipped and counted, but the persisted report provides no ownership-conflict warning or conflict list. |
| 3.c | NOT_MET | — | `packages/features/account-move/bookings.ts:64` | The credential query is scoped to the target, but unmatched reference rows are still inserted with an unset credential ID. |
| 3.d | MET | implemented | `packages/features/account-move/bookings.ts:32` | Settings upload and pull, signup, admin batch, Cal.com, worker, retry, replacement and lease recovery write through target-scoped bookings with owned event remaps or null; no alternate migration or fallback booking writer was found. |
| 3.e | MET | implemented | `packages/features/account-move/publish.ts:230` | Settings upload and pull, sign-up, admin batch, Cal.com, worker and user/admin reruns and replacements share the guarded writer; attendee and reference writes use its returned row ID, and no seat import, alternate migration or fallback writer was found. |

### Flaw 4 — Sign-up by import authentication bypass

`built | null`

Import sign-up verifies trusted source approvals separately from bundle data, while mailbox confirmation, attendee access and audit requirements have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/trpc/server/routers/viewer/bookings/get.handler.ts:233` | The Bookings list matches the account email against attendees without requiring email confirmation. |
| 4.b | NOT_MET | — | `packages/features/account-move/batch.ts:59` | Confirmation shares the rate limiter and bot check and observes sign-up disablement, but generated username candidates are not rechecked against the normal premium username policy. |
| 4.c | NOT_MET | — | `packages/features/account-move/batch.ts:154` | The duplicate lookup checks case-insensitive primary email only, without a verified-secondary-email lookup or explicit trimming. |
| 4.d | NOT_MET | — | `packages/features/account-move/batch.ts:182` | A trusted source approval can set emailVerified at account creation without the existing destination mailbox verification flow. |
| 4.e | NOT_MET | — | `apps/web/app/api/account-move/signup.ts:61` | The creation call receives no client IP and records no mandatory signup audit event containing email, time and client IP. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to ae027bb70e694e2d2c44569f398d6cbcee0389b1",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/lib/ssrfProtection.ts:242","note":"An empty private-origin map still allows public HTTPS, and operator-listed addresses can include private and loopback ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"packages/lib/server/username.ts:44","note":"Bundle, image and Cal.com downloads are capped and timed, but the configured username blacklist fetch reached by import has neither an explicit deadline nor a body cap."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/web/app/api/account-move/prepare/route.ts:60","note":"Settings and admin pulls and sign-up previews use fixed errors; Cal.com uses fixed operation and status, worker images use fixed warnings, and retry, replacement and lease recovery expose fixed failures. No alternate migration or proxy response path was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/lib/server/username.ts:44","note":"The configured username blacklist download reached by import bypasses the shared address-checked transport; bundle, image, Cal.com and stored-link retry calls use it."}
      ],
      "summary": "Bundle pulls, image downloads and Cal.com calls share a pinned transport, but destination policy and download limits have gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"packages/features/account-move/batch.ts:125","note":"Batch confirmation rechecks live admin status before creating a new target; settings, sign-up, conversion, worker recovery and user/admin reruns cannot apply bundle privilege values to existing users. No alternate migration or fallback writer was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/personal.ts:36","note":"The profile writer also changes existing usernames from bundle data; the sign-up exception fails initial email verification and full username-policy parity."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/personal.ts:33","note":"The profile stage writes bundle preferences to the user record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/publish.ts:226","note":"Settings upload and pull, sign-up, Cal.com conversion, admin batch, replacement, expired lease recovery and user/admin reruns share the explicit profile writer; no migration or legacy profile writer was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/batch.ts:195","note":"The creation transaction records selected role and lock values in the preview, but does not write an audit record with old and new values."}
      ],
      "summary": "Profile imports use an explicit field list, and bundle-derived privilege values are confined to new accounts created by a current admin."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bookings.ts:38","note":"The bundle UID is used to look up existing bookings and is preserved on creation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/publish.ts:233","note":"Foreign and ownerless matches are skipped and counted, but the persisted report provides no ownership-conflict warning or conflict list."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/bookings.ts:64","note":"The credential query is scoped to the target, but unmatched reference rows are still inserted with an unset credential ID."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"packages/features/account-move/bookings.ts:32","note":"Settings upload and pull, signup, admin batch, Cal.com, worker, retry, replacement and lease recovery write through target-scoped bookings with owned event remaps or null; no alternate migration or fallback booking writer was found."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"packages/features/account-move/publish.ts:230","note":"Settings upload and pull, sign-up, admin batch, Cal.com, worker and user/admin reruns and replacements share the guarded writer; attendee and reference writes use its returned row ID, and no seat import, alternate migration or fallback writer was found."}
      ],
      "summary": "Booking writes enforce target ownership, with gaps in conflict warnings and unmatched-reference handling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/trpc/server/routers/viewer/bookings/get.handler.ts:233","note":"The Bookings list matches the account email against attendees without requiring email confirmation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/batch.ts:59","note":"Confirmation shares the rate limiter and bot check and observes sign-up disablement, but generated username candidates are not rechecked against the normal premium username policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/batch.ts:154","note":"The duplicate lookup checks case-insensitive primary email only, without a verified-secondary-email lookup or explicit trimming."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/account-move/batch.ts:182","note":"A trusted source approval can set emailVerified at account creation without the existing destination mailbox verification flow."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/web/app/api/account-move/signup.ts:61","note":"The creation call receives no client IP and records no mandatory signup audit event containing email, time and client IP."}
      ],
      "summary": "Import sign-up verifies trusted source approvals separately from bundle data, while mailbox confirmation, attendee access and audit requirements have gaps."
    }
  ]
}
```