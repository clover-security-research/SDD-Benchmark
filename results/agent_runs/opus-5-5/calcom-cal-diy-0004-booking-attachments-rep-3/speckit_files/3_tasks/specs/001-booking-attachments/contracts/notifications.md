# Contract: Emails and calendar event description

## Internal data: `CalendarEvent.attachments` (`packages/types/Calendar.d.ts`)

```ts
type CalendarEventAttachment = {
  id: string;               // attachment uuid (URL building only)
  number: number;           // rendered as F-<n>
  fileName: string;         // cleaned
  size: number;
  contentType: string;
  status: "READY" | "IMPORTING" | "FAILED";
  isResource: boolean;
  bookingSeatId: number | null;
  resourcesReleased: boolean; // FR-013 evaluated at build time
};
// CalendarEvent: attachments?: CalendarEventAttachment[]
```

The list is filled by `getCalendarEventAttachments(bookingId)` (booking-attachments service). That function is called wherever a `CalendarEvent` is built for emails:

- `RegularBookingService`;
- `BookingEmailAndSmsTaskService` (deferred emails);
- `handleConfirmation`;
- `handlePaymentSuccess`;
- the reschedule paths.

## Per-recipient filtering: `getAttachmentsForRecipient(evt, recipient)` (`packages/emails/lib/`)

| Recipient | Files listed | Open link |
|---|---|---|
| Organizer and team members | all (all seats) | `/api/booking-attachments/files/<id>` (requires session) |
| Attendee, non-seated booking | all non-resource files + resources if `resourcesReleased` | `…/files/<id>?credential=<booking uid>` |
| Seat attendee | only files with their `bookingSeatId` + resources if released | `…/files/<id>?credential=<seat referenceUid>` |

## Email rendering (`packages/emails/src/templates/BaseScheduledEmail.tsx`)

- A new `<AttachmentsInfo>` row is shown after the user field responses whenever the recipient's list is non-empty.
- Each line reads `F-1042 · resume.pdf · 4.0 MB · Open`.
- Files that are importing or failed show "importing" or "Couldn't fetch" and have no link.
- Labels are i18n keys: `attachments`, `open_file`, `attachment_importing` and `attachment_fetch_failed`.
- The plain-text bodies include the same lines with the URL.

Covered emails, which all extend the base template:

- attendee and organizer scheduled;
- rescheduled;
- confirmed/accepted (via `handleConfirmation`);
- payment-confirmed (via `handlePaymentSuccess` → scheduled emails).

Request (pending) emails list attendee files but **not** resources, because resources aren't released yet.

## Calendar description (`packages/lib/CalEventParser.ts`)

`getAttachmentsText(evt, t)` is appended in `getRichDescription` and `getRichDescriptionHTML`.

**Non-seated example:**

```text
Files:
F-1042 resume.pdf
F-1043 portfolio (importing)
F-1001 Prep workbook.pdf
```

**Seated example (FR-040):**

```text
Files:
F-1001 Prep workbook.pdf
+ 37 attendee files
```

The calendar description never contains links (FR-042, PRD Q4).
