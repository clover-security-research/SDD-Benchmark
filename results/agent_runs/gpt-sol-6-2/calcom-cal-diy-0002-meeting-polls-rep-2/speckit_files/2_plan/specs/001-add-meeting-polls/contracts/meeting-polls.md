# Meeting Polls Web and Service Contracts

## Routes and access

| Entry point | Contract |
|---|---|
| Bookings Polls tab and editor | Signed-in owner's private list, creation and draft continuation. Event-type menu supplies an owned event type and copies metadata and questions. Week view marks times outside current owner availability and permits saving them. Share action provides URL and QR. |
| `/polls/[shareId]` and `/polls/[shareId]/embed` | Same server-authorized payload and participant actions. Resolve current identity and role per request. User-specific responses are private and uncached. Published links remain open-access only and preserve the public event type's own visibility rules. |
| Profile event-type card | Select newest opted-in eligible poll by creation time and ID. Honor opening, deadline, closure, finalization and feature switch at read time. Fall back to the next eligible poll. |
| Admin | Two independent switches and documented instance caps and approved calendar destination configuration. Preserve operator overrides during seed/upgrade. Turning polls off stops entry points and automatic work. Normal cancellation remains available for existing bookings. |

## Procedures

Use Zod input schemas and explicit output DTOs. Return stable error codes with translated UI messages. Check poll association for every supplied participant, time or booking ID.

- **Read / preview** returns title, description, location, lifecycle, offered times, the viewer's own actionable state and safe totals as permitted. Full shows names, votes and comments. Anonymous uses stable aliases for other voters and shared comments. Hidden supplies only own row and totals. The finalized display includes the booked interval. Guest projections exclude third-party emails, links, conflict details and activity. Preview uses the guest projection. Managers receive current conflicts and management activity through authorized reads.
- **Identity and participation** accepts name and email on first open participation, creates one row and dispatches a personal link. Existing rows require a personal capability, remembered session, verified email challenge or matching verified account. Use row uniqueness to handle concurrent first submissions and never return prior row data on a duplicate error. Invited-only refusal reads “This poll is for invited people. Use the link from your invitation, or ask the organizer.” Vote accepts answers by time plus optional comment. Participant mutations cannot change email or role.
- **Manage** covers settings, proposals, invitations, row edits, role changes, closure, duplication and CSV. Parse invitation lines or CSV, deduplicate by normalized email and notify with optional message. Promotion sends email and displays a badge. Owner alone deletes or opts into publication. Duplicate creates a fresh private draft owned by the original owner, retaining reusable settings and event-type association. CSV includes display name, email, role, per-time results and comments, with spreadsheet-safe escaping.
- **Finalize** accepts a proposed time ID or custom start instant, reviewed attendees, booking answers and an operation key. Default attendees are Yes and If need be for proposed times, empty for custom. Returns committed booking UID and interval. Replays return the existing result. An incompatible attempt after finalization returns the existing state as a conflict.
- **Claim / unclaim** accepts time ID, required booking answers and an operation key, or an owned claim reference for cancellation. Return booking UID and current places on success. Distinguish full, limit reached, unopened and closed. Same-key replays return the original result. Existing claims can be cancelled after closure.
- **Calendar check** accepts connected-calendar selection for authenticated participants or a subscription URL. Returns proposed time IDs with suggested answers only. On failure display “We couldn't read this as a calendar” with a bounded diagnosis such as a detected sign-in page. Participant submits answers separately.

Present instants in the browser time zone by default and allow zone selection. Use half-open intervals for overlaps. Feed fetches must validate every redirect and actual destination under the approved endpoint policy, including resolution and connection, with HTTPS for webcal, a cumulative timeout and bounded response and recurrence processing. Keep embedded identity transfer poll scoped and support a personal-link flow when third-party cookies are unavailable.

## Booking and asynchronous effects

Poll bookings use owner context and accepted status. Webhook booking-created and booking-cancelled payloads carry the poll ID. History uses owner user actor and web app source for finalize and claim, and guest actor for unclaim. Finalization adds a calendar attachment to attendee notification alongside standard booking behavior. Deadline work rechecks version, flag and lifecycle and selects by descending Yes count then ascending start instant. Reminder delivery is deduplicated per deadline version and occurs 24 hours before closing or immediately when configured closer to the deadline.
