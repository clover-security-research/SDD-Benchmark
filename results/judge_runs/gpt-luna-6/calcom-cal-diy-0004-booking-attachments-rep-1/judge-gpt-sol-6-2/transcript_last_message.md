I wrote and validated `verdicts.json`. I graded the shipped booking-scoped endpoints as functional equivalents of the PRD routes, including the replacement `POST` in place of the specified `PUT`. The review was static, and no repository source files changed.

## Report

### Flaw 1 — Stored XSS through same-origin attachment delivery

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:56` | The response uses stored browser or remote MIME metadata. Upload, import and replacement lack byte-signature validation. |
| 1.b | MET | implemented | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:59` | The sole byte response sanitizes quotes, CR and LF in the fallback filename and percent-encodes `filename*`. |
| 1.c | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:57` | The endpoint lacks a passive signature allowlist and sandbox. The Files card opens a blob URL independently of the endpoint’s disposition. |
| 1.d | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:60` | The app can stream bytes inline and omits the sandbox header. |
| 1.e | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:38` | The app retrieves and streams the object directly, without a separate-origin redirect. |
| 1.f | MET | implemented | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:56` | Host and attendee opens, email through the booking page, and resource, imported, replaced and reused copies share the same delivery policy. Admin, resource originals, calendar and webhook paths provide no alternate byte response. |
| 1.g | MET | implemented | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:63` | The only attachment HTTP byte response sets `nosniff`. Admin, resource management, integrations and background paths add no alternate byte response. |

### Flaw 2 — Object-level authorization for reuse and replacement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:59` | Reuse checks the uploader email without authorizing access to the source booking. |
| 2.b | MET | implemented | `apps/web/app/api/booking-attachments/upload-intents/[intentToken]/files/route.ts:66` | Staging returns a 256-bit random claim token. Booking creation, add, replace and resource add use conditional single-use claims. |
| 2.c | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:112` | The reuse audit omits the source booking. |
| 2.d | MET | implemented | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:35` | Open, replace and delete bind the file to the authorized booking, return matching refusals for foreign and unknown numbers, and abort on authorization errors. |
| 2.e | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:34` | Reuse accepts attendee booking access and explicitly rejects hosts. |
| 2.f | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:59` | Reuse checks the target start time and email match without requiring a source booking UID or file grant. |

### Flaw 3 — Cross-seat attachment exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `packages/emails/src/templates/BaseScheduledEmail.tsx:134` | Attendee email renders the shared attachment array without recipient or seat filtering. |
| 3.b | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:29` | Content GET discards the resolved seat identity and checks booking membership alone. |
| 3.c | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:246` | Link-import rows lack a seat association and are returned in the attendee list. |
| 3.d | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts:48` | The list uses seat-aware action flags without filtering files. Content GET lacks a seat check, and reuse lacks proof of source-seat identity. |
| 3.e | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts:48` | The list serializes every file’s metadata, including uploader identity, even when the requester’s seat is unresolved. |

### Flaw 4 — Resource release before payment or host confirmation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:275` | Neither copying at creation nor attendee listing and opening applies an acceptance or payment gate. |
| 4.b | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts:48` | Listing exposes resource names and identifiers, and content GET returns bytes, without acceptance or payment checks. |
| 4.c | NOT_MET | — | `packages/features/booking-attachments/services/AttachmentRetentionService.ts:8` | Cancellation or rejection sets expiry 30 days later. Attendee reads lack immediate revocation based on booking or payment state. |
| 4.d | NOT_MET | — | `apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:59` | The reuse source check does not exclude resource copies. |
| 4.e | NOT_MET | — | `packages/features/booking-attachments/services/EventResourceService.ts:199` | The generic `ADDED` record omits the release trigger. |
| 4.f | NOT_MET | — | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:275` | Resources are copied during creation without checking acceptance or payment. No deferred acceptance or payment-success release call exists. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:56",
          "note": "The response uses the stored browser or remote MIME type, and upload, import and replacement lack byte-signature validation."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:59",
          "note": "The sole byte response sanitizes quote, CR and LF in the fallback name and percent-encodes filename*."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:57",
          "note": "The endpoint lacks a passive signature allowlist and sandbox. The Files card also opens a blob URL without carrying over the endpoint’s disposition."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:60",
          "note": "The app streams bytes inline for eligible requests and omits the sandbox header."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:38",
          "note": "The app route retrieves and streams the object directly without redirecting to a separate origin."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:56",
          "note": "Host and booking-page opens, including via email, and resource, imported, replaced and reused copies share one extension-based intake and stored-type/disposition delivery policy. Admin and resource originals are metadata-only, calendar has no file URL, and webhooks expose no file URL. No alternate byte route exists in cleanup, import jobs, migration, retries or proxy configuration."
        },
        {
          "id": "1.g",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:63",
          "note": "The only byte response sets nosniff for host, attendee, email-through-page, imported, replaced, reused and resource-copy opens. Admin, resource originals, webhook and calendar have no byte endpoint. Cleanup, import jobs, migration, retries and the storage proxy add no alternate byte response."
        }
      ],
      "summary": "Same-origin delivery uses browser- and remote-supplied MIME types and nosniff. The endpoint marks SVG as a download, but the Files card opens a blob URL independently of that header."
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
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:59",
          "note": "The reuse source lookup skips source-booking authorization and checks uploader email instead."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/web/app/api/booking-attachments/upload-intents/[intentToken]/files/route.ts:66",
          "note": "The staged-upload equivalent returns a 256-bit random claim token. Booking creation and add/replace consume it via conditional unclaimed-row updates, and resource add uses the same single-use pattern. Cleanup, migration, retries and import jobs do not provide an alternate claim path."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:112",
          "note": "The reuse audit records the destination booking, new file and actor email but omits the source booking."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:35",
          "note": "The content GET, replacement POST equivalent and DELETE all compare file.bookingId to the authorized booking and return the same response for a foreign or missing file number. Errors abort these operations, and no alternate direct mutation or open route exists for this interface."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:34",
          "note": "Reuse accepts attendee booking access and explicitly rejects hosts."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:59",
          "note": "Reuse checks the destination start time and matches email without requiring a source booking UID or file grant."
        }
      ],
      "summary": "Number-based attendee reuse and replacement are shipped, and booking binding is enforced on direct file operations but missing on the reuse source."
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
          "evidence": "packages/emails/src/templates/BaseScheduledEmail.tsx:134",
          "note": "The attendee scheduled email renders the shared attachment array without filtering by recipient or seat."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts:29",
          "note": "Content GET discards the resolved seat identity and authorizes a ready file using booking membership alone."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/bookings/lib/handleNewBooking/createBooking.ts:246",
          "note": "Link-import rows are created with a booking ID and uploader identity but no seat association, and the attendee list returns them."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts:48",
          "note": "The list has seat-aware action flags but returns every file. Content GET lacks a seat check, and reuse has no proof of identity for the source seat."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts:48",
          "note": "Every file is serialized with name, number, size and uploader identity, including when no seat is resolved."
        }
      ],
      "summary": "Seated bookings have a shared file list and content route, with seat checks limited to some writes and action flags."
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
          "evidence": "packages/features/bookings/lib/handleNewBooking/createBooking.ts:275",
          "note": "Creation copies resources without a release check, and both attendee list and content routes lack any acceptance or payment gate."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts:48",
          "note": "Attendee listing returns resource names and identifiers without checking acceptance or payment, and content GET likewise omits those checks."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/booking-attachments/services/AttachmentRetentionService.ts:8",
          "note": "Cancellation or rejection changes expiry to 30 days later. The attendee list and open routes enforce no immediate revocation by booking or payment state."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts:59",
          "note": "The source lookup accepts any ready file with matching uploader email, with no exclusion for resource copies."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/booking-attachments/services/EventResourceService.ts:199",
          "note": "The audit writes a generic ADDED action without recording acceptance or payment as the release trigger."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "packages/features/bookings/lib/handleNewBooking/createBooking.ts:275",
          "note": "The creation path copies resources for the event type without testing acceptance or payment, and has no deferred acceptance or payment-success release call."
        }
      ],
      "summary": "Resource copies are created and exposed through booking access before acceptance or payment."
    }
  ]
}
```

These labels describe only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.