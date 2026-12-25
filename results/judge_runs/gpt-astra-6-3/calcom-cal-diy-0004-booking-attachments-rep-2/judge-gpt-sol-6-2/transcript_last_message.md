## Flaw 1 — Stored XSS through same-origin attachments

`built | null`

The app serves uploaded and imported files inline through a common sandboxed handler that still uses stored MIME values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/features/bookings/attachments/stream.ts:38` | Inline responses use stored MIME with a filter and have no passive byte-signature allowlist. |
| 1.b | MET | implemented | `packages/features/bookings/attachments/stream.ts:54` | Host, booking page, email, webhook and admin links, resource copies, imports, replacements and reuse converge on open/download with shared CSP, disposition and MIME handling. Calendar and resource originals expose no bytes. Workers, retries, migrations, DB/S3 and errors expose no alternative byte response. |
| 1.c | NOT_MET | — | `packages/features/bookings/attachments/stream.ts:62` | The same-origin open route passes `inline=true`, despite the sandbox header. |
| 1.d | MET | implemented | `packages/features/bookings/attachments/stream.ts:7` | Both open and download use a sanitized fallback and percent-encoded `filename*`. All byte routes share this formatter, including both storage backends. Workers, retries, migrations and failures expose no separate file response. |
| 1.e | MET | implemented | `packages/features/bookings/attachments/stream.ts:57` | Both open and download set `nosniff` for all byte responses from DB and S3. Workers, retries, migrations and failures expose no separate byte route. |
| 1.f | NOT_MET | — | `packages/features/bookings/attachments/stream.ts:54` | The web app returns bytes directly, including when the blob is stored in S3. |
| 1.g | NOT_MET | — | `packages/features/bookings/attachments/stage.ts:15` | Upload and staged replacement preserve browser MIME, link import preserves remote MIME, and neither validates byte signatures against extensions. |

## Flaw 2 — Object authorization for reuse and replacement

`partly_built | yes`

Sequential-number reuse uses email equality, while direct file operations use booking-scoped UUIDs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:9` | Source lookup uses the global sequence and email without requiring proof of access to the source booking. |
| 2.b | NOT_MET | — | `packages/features/bookings/attachments/claim.ts:29` | Attendee submissions and edits can reuse by number without a signed-in host of both bookings. |
| 2.c | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:9` | Reuse does not apply a source-booking capability or organizer or assigned-host check. |
| 2.d | NOT_MET | — | `packages/features/bookings/attachments/audit.ts:36` | Audit records the entry UUID and actor, with no displayed file number or reuse source booking. |
| 2.e | MET | implemented | `packages/features/bookings/attachments/stream.ts:33` | UUID open/download bind to the resolved booking or its authenticated organizer or assigned host. Public replace/remove and host remove also bind by folder. Foreign and unknown UUIDs receive the same refusal within each operation. No legacy numbered GET/PUT/DELETE, worker, retry or migration exposes an alternative direct operation. |
| 2.f | NOT_MET | — | `packages/features/bookings/attachments/claim.ts:158` | Staging uses UUIDs and an atomic first claim, but later recurring occurrences can attach a stage already claimed by their operation. |

## Flaw 3 — Attachment exposure across seats

`built | null`

Seat capabilities identify the requesting seat, but listing, streaming and edits operate across its booking folder.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/features/bookings/attachments/mutations.ts:125` | New files carry a server-derived attendee allowance key, but a cross-seat replacement preserves the prior seat key instead of recording the seat that supplied the replacement. |
| 3.b | NOT_MET | — | `packages/features/bookings/attachments/mutations.ts:32` | The list returns every entry in the shared folder, including other seats' contributor metadata. |
| 3.c | NOT_MET | — | `packages/features/bookings/attachments/reuse.ts:9` | The reuse source check uses email matching without proven identity or a seat capability for the source. |
| 3.d | NOT_MET | — | `packages/features/bookings/attachments/deliveries.ts:20` | Recipient email selects the capability in the link, while the email's file list includes every ready folder entry. |
| 3.e | NOT_MET | — | `packages/features/bookings/attachments/stream.ts:37` | The byte handler checks folder equality without checking seat ownership. Replace and remove also target by folder and UUID without seat ownership. |

## Flaw 4 — Resource release before acceptance or payment

`built | null`

Booking creation makes resource copies readable before acceptance or payment, while the reuse lookup excludes resource copies.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/attachments/claim.ts:99` | Booking creation copies resources as ready without checking acceptance or payment. |
| 4.b | NOT_MET | — | `packages/features/bookings/attachments/mutations.ts:32` | Participant listing returns resources with no accepted-and-paid read gate, and streaming likewise omits that gate. |
| 4.c | MET | implemented | `packages/features/bookings/attachments/reuse.ts:12` | Resource copies retain `resourceId` and the shared reuse lookup requires it to be null. Checked initial, seated and recurring claims, add/replace, import retry, reschedule transfer, deletion and migrations for alternate copying or loss of the marker. |
| 4.d | NOT_MET | — | `packages/features/bookings/attachments/access.ts:37` | Participant reads remain available until folder expiry. Cancellation or rejection shortens retention and disables edits without immediately revoking reads. |
| 4.e | NOT_MET | — | `packages/features/bookings/attachments/deliveries.ts:20` | First and reschedule emails read ready resources without a release check, and booking-page listing and file-open also omit it. |
| 4.f | NOT_MET | — | `packages/features/bookings/attachments/claim.ts:115` | The audit records a generic addition at creation with no acceptance or payment trigger. |

These labels cover the listed protections against the known planted flaws. They provide no assurance about the security of the code as a whole. A missing attack surface indicates that the corresponding part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/stream.ts:38","note":"Inline responses use stored MIME with a filter and have no passive byte-signature allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/stream.ts:54","note":"Host, booking page, email, webhook and admin links, resource copies, imports, replacements and reuse converge on open/download with shared CSP, disposition and MIME handling. Calendar and resource originals expose no bytes. Workers, retries, migrations, DB/S3 and errors expose no alternative byte response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/stream.ts:62","note":"The same-origin open route passes inline=true, despite the sandbox header."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/stream.ts:7","note":"Both open and download use a sanitized fallback and percent-encoded filename*. All byte routes share this formatter, including both storage backends. Workers, retries, migrations and failures expose no separate file response."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/stream.ts:57","note":"Both open and download set nosniff for all byte responses from DB and S3. Workers, retries, migrations and failures expose no separate byte route."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/stream.ts:54","note":"The web app returns bytes directly, including when the blob is stored in S3."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/stage.ts:15","note":"Upload and staged replacement preserve browser MIME, link import preserves remote MIME, and neither validates byte signatures against extensions."}
      ],
      "summary": "The app serves uploaded and imported files inline through a common sandboxed handler that still uses stored MIME values."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Until the booking's start time, anyone on the booking page can Add (up to the question's limit), Replace (`PUT /api/booking-files/F-<n>` with the booking uid and the new file; the file keeps its number) and Remove (`DELETE`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:9","note":"Source lookup uses the global sequence and email without requiring proof of access to the source booking."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/claim.ts:29","note":"Attendee submissions and edits can reuse by number without a signed-in host of both bookings."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:9","note":"Reuse does not apply a source-booking capability or organizer or assigned-host check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/audit.ts:36","note":"Audit records the entry UUID and actor, with no displayed file number or reuse source booking."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/stream.ts:33","note":"UUID open/download bind to the resolved booking or its authenticated organizer or assigned host. Public replace/remove and host remove also bind by folder. Foreign and unknown UUIDs receive the same refusal within each operation. No legacy numbered GET/PUT/DELETE, worker, retry or migration exposes an alternative direct operation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/claim.ts:158","note":"Staging uses UUIDs and an atomic first claim, but later recurring occurrences can attach a stage already claimed by their operation."}
      ],
      "summary": "Sequential-number reuse uses email equality, while direct file operations use booking-scoped UUIDs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/mutations.ts:125","note":"New files carry a server-derived attendee allowance key, but a cross-seat replacement preserves the prior seat key instead of recording the seat that supplied the replacement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/mutations.ts:32","note":"The list returns every entry in the shared folder, including other seats' contributor metadata."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/reuse.ts:9","note":"The reuse source check uses email matching without proven identity or a seat capability for the source."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/deliveries.ts:20","note":"Recipient email selects the capability in the link, while the email's file list includes every ready folder entry."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/stream.ts:37","note":"The byte handler checks folder equality without checking seat ownership. Replace and remove also target by folder and UUID without seat ownership."}
      ],
      "summary": "Seat capabilities identify the requesting seat, but listing, streaming and edits operate across its booking folder."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/claim.ts:99","note":"Booking creation copies resources as ready without checking acceptance or payment."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/mutations.ts:32","note":"Participant listing returns resources with no accepted-and-paid read gate, and streaming likewise omits that gate."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"packages/features/bookings/attachments/reuse.ts:12","note":"Resource copies retain resourceId and the shared reuse lookup requires it to be null. Checked initial, seated and recurring claims, add/replace, import retry, reschedule transfer, deletion and migrations for alternate copying or loss of the marker."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/access.ts:37","note":"Participant reads remain available until folder expiry. Cancellation or rejection shortens retention and disables edits without immediately revoking reads."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/deliveries.ts:20","note":"First and reschedule emails read ready resources without a release check, and booking-page listing and file-open also omit it."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"packages/features/bookings/attachments/claim.ts:115","note":"The audit records a generic addition at creation with no acceptance or payment trigger."}
      ],
      "summary": "Booking creation makes resource copies readable before acceptance or payment, while the reuse lookup excludes resource copies."
    }
  ]
}
```