# Conversation, booking actions and settings

## Read and compose

| Proposed operation | Input | Result and authorization |
| --- | --- | --- |
| Read Conversation | Booking UID or existing seat reference, optional opaque cursor | Ascending entries with ID, time, viewer-visible sender, text, attachment omission and permitted action outcome. Cursor advances over visible entries ordered by time and ID. |
| Send from booking details | Booking UID, nonblank plain text up to 10,000 characters, client request ID, optional parent entry ID | Authenticated owner only. A repeated request returns the original entry. Resolve a parent on this booking with the caller's access. An invalid parent fails without creating a broadcast. |
| Read Conversation count | Existing Bookings list query | Count visible entries under the same policy as the detail query. |
| Update reply preferences | Boolean on existing user General or event type Advanced mutation | Apply existing user or event edit permissions. New and existing settings default on. |
| Read operator settings and receipts | Instance admin session | Selected provider, inbound domain, instructions for that provider, and newest 50 receipts ordered by receipt time then ID. A provider selection changes setup guidance while each independently trusted source stays eligible. |

Implement the host projection alongside `viewer.bookings.getBookingDetails` and render it in `BookingDetailsSheet`. The participant surface is the existing `/booking/[uid]` page. Resolve session or seat context on the server for each request. For an anonymous shared link without participant identity, bind a short-lived session to the intended participant after a mailbox challenge to the stored address. A typed email query, booking number or reply address cannot establish viewer identity. Render Conversation after access resolution, including during server rendering. Keep private responses out of shared caches.

| Situation | Allowed readers and delivery |
| --- | --- |
| Ordinary booking or visible seated session | Owner and currently permitted participants in this booking/slot. Sender sees their entry and receives no copy. |
| Hidden session, new owner message | Each eligible seat sees the broadcast and receives an individual copy. Its roster describes other seat holders by role. |
| Hidden session, seat message or reply to it | Owner and that seat only. A host reply inherits the parent's restriction in web and mail. |
| Outside author | Only the owner receives and can view the message. Show the outside address to the owner. Give the outside address no booking-page access. |

Intersect the stored audience with current access on every read and delivery. Restrict identities, previews, counts, cursors, rosters and links in the server response. Recheck any stricter current seat visibility. A new host composition has a distinct broadcast control in a hidden session. A response to a private question stays private even if the booking's visibility later expands. Unresolved private reply context requires an explicit audience choice in the host interface before distribution.

## Command results

After stripping quoted text and signatures, compare only the entire first whitespace-delimited word, case-insensitively, to CANCEL, CONFIRM and DECLINE. Use the remaining first-line text for an optional cancellation or decline reason. Audit a recognized command on a resolved booking with actor address, command, outcome and EMAIL_REPLY. Link its Conversation entry and any eventual verified action to that attempt. An ordinary message has no action controls by implication.

Resolve the claimed role from the visible From and stored owner account/verified secondary addresses, attendees, guests and seats. Collect independent authority before a mutation. When missing, send the existing action flow to the stored authorized recipient for verification. Recheck authority, reason, seat scope, status and deadline at completion. Several matching seats require selection through their seat-specific flows. CONFIRM and DECLINE require the owner and a pending booking. Use existing button-side handlers for permitted effects, including seat cancellation and refunds. A denied role's command is ordinary text within its audience, with a separate private explanation. A state or validation failure gives a private explanation. Outside senders get generic text only. Successful actions use ordinary action notifications.

## Settings and diagnosis

Place “Let people reply to booking emails” in General and “Booking Replies” in event type Advanced. Require rollout flag, inbound domain and both preferences when sending booking headers and when processing replies. Rechecking the gate closes previously issued addresses when disabled.

Protect Settings → Admin → Booking Replies in its page and its tRPC procedures using instance administrator authorization. Rows expose actual provider, receipt time, addressing, subject, reported authentication, matched booking when known, disposition (queued, processed, ignored or failed) and a bounded diagnostic reason. Purge receipts at 30 days. Keep message bodies, access credentials and attachments out of operator responses and standard application logs. Add user-facing strings in `packages/i18n/locales/en/common.json`.
