# Contract: Who may do what

The single statement of the feature's access rules. `lib/policy/commandPolicy.ts`, `lib/policy/audience.ts` and `ConversationViewService` implement it, and one table-driven test per section checks every row. Covers FR-011 to FR-015, FR-019 to FR-023, FR-027 to FR-030, SC-006, SC-007.

## 1. Classifying the sender of a reply

Input: the single address in the From header (lower-cased, compared exactly; no dot or plus folding), the matched booking, and `verified` from the receiving system (research R-06).

| From address equals | Recognised as |
|---------------------|---------------|
| The booking owner's account email, `Booking.userPrimaryEmail`, or one of the owner's secondary emails with `emailVerified` set | Host |
| The email of an attendee record of the booking that is listed in `responses.guests` | Guest |
| The email of any other attendee record of the booking | Attendee (seat attendee on seated events) |
| Anything else, or the From header has zero or several addresses | Outside |

If an address fits Host and another row: Host.

| Recognised as | Verified | Acts as |
|---------------|----------|---------|
| Host / Attendee / Guest | yes | that role |
| Host / Attendee / Guest | no | **Outside**, labelled "unverified" |
| Outside | either | Outside |

## 2. Matching the booking

| Found by | Accepted when |
|----------|---------------|
| Reply address token | always |
| Booking number in the subject | the sender then classifies as a **verified** Host, Attendee or Guest of that booking |
| Reference to an earlier message | same condition |

When the condition fails the reply is treated exactly like one to an unknown reply address. The response does not reveal whether the booking exists.

## 3. Commands

| Acts as | Message | `CANCEL` | `CONFIRM` / `DECLINE` |
|---------|---------|----------|------------------------|
| Host | yes | yes, with host rules | yes, booking must be pending |
| Attendee | yes | yes, with attendee rules | no → kept as message, notice without buttons |
| Seat attendee | yes | yes, own seat only | no → as above |
| Guest | yes | **no** → kept as message, notice (research R-11; spec FR-019 says yes) | no → as above |
| Outside (including unverified) | yes, to the host only | no → delivered to host as message; see section 4 | no → same |

Effects of an allowed command equal those of the existing action:

| Command | Existing action it must equal |
|---------|-------------------------------|
| Host `CANCEL` | Host cancels in the app: `handleCancelBooking` with the owner's `userId` |
| Attendee `CANCEL` | The Cancel link in that attendee's email: `handleCancelBooking` with `userId = -1`, `cancelledBy` = the attendee's address on record, and on seated events that attendee's `seatReferenceUid` |
| Host `CONFIRM` | Confirm button: `BookingConfirmService` with `confirmed = true` |
| Host `DECLINE` | Decline button: `BookingConfirmService` with `confirmed = false` and the reason |

Rules that hold in every case:

- No code path confirms or declines unless the sender **acts as Host** (FR-020).
- A seat attendee's `CANCEL` is never executed without that attendee's `seatReferenceUid`.
- `CANCEL` on a recurring booking passes `allRemainingBookings = false`.
- A command runs at most once per inbound email.

## 4. Unverified commands (FR-015)

| From names | What happens |
|------------|--------------|
| An attendee or seat attendee | Nothing is carried out. A notice with that attendee's own Cancel link goes to the address on the attendee record. The reply is stored `HOST_ONLY`, labelled unverified, and relayed to the host |
| A guest | Nothing is carried out. Stored `HOST_ONLY`, relayed to the host. No notice with a Cancel link, because a guest has none |
| The owner | Nothing is carried out. A notice goes to the owner's address on record; with Confirm and Decline buttons if the booking is pending, otherwise with the owner's usual links. Stored `HOST_ONLY`; not relayed separately |
| Nobody on the booking | Stored `HOST_ONLY`, relayed to the host. Bare notice to the sender only if the From domain is authenticated |

## 5. Who receives and who sees an entry

| Sender acts as | Booking | Stored audience | Relayed to |
|----------------|---------|-----------------|-----------|
| Host (reply or app) | not seated | `EVERYONE` | all attendees and guests |
| Host (reply or app) | seated | `EVERYONE` | every seat attendee of the slot |
| Attendee or guest | not seated | `EVERYONE` | host, other attendees and guests |
| Seat attendee | seated, Show attendees on | `EVERYONE` | host, other seat attendees |
| Seat attendee | seated, Show attendees off | `HOST_AND_SENDER` | host |
| Outside | any | `HOST_ONLY` | host |

The sender never receives their own message.

| Viewer | How identified | Sees |
|--------|----------------|------|
| Host, in the app | signed-in user id = `Booking.userId` | everything, including addresses of outside and unverified senders |
| Host, on the booking page | same check as the page's existing host check, narrowed to the owner | everything |
| Not seated: anyone who opens `/booking/<uid>` | knowledge of the uid, as today | `EVERYONE` entries; people shown by name |
| Seated, valid `seatReferenceUid` | the seat's attendee | Show attendees on: `EVERYONE` entries. Off: host entries and entries whose sender is this attendee. Never another attendee's name, address or text |
| Seated, no seat reference, not the host | — | no Conversation at all |
| Other signed-in users, team admins | — | nothing in this release |

Current settings are applied on top of the stored audience; the stricter wins.

## 6. Sending from the app (FR-030)

`viewer.bookings.sendConversationMessage` succeeds only when the caller's user id equals `Booking.userId` **and** Booking Replies is enabled for the booking. There is no way to send from the public booking page.

## 7. Administration

| Action | Who |
|--------|-----|
| Open Settings → Admin → Booking Replies; read the inbound log and counters | users with role `ADMIN` only |
| Read message text through the admin page | nobody: the log holds no text after processing |
| Change the host setting | the user, for themselves |
| Change the event type setting | whoever may edit that event type today |

## Tests that must exist (SC-006, SC-007)

For each of `CANCEL`, `CONFIRM`, `DECLINE`, a matrix over sender {host, attendee, seat attendee, guest, outside} × {verified, unverified} × matched by {token, booking number, reference}, asserting the booking's status before and after and the notices sent. And for seated events with Show attendees off, a test that renders every relay email and every Conversation view for seat attendee A and searches them for seat attendee B's name, address and message text.
