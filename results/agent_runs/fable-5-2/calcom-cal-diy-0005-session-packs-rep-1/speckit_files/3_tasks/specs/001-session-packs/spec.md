# Feature Specification: Session Packs — sell sessions in bundles

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles. A host defines a pack (number of sessions, price, validity, covered event types), sells it from a public page with a payment app they already have installed, and clients spend sessions from it when they book, identified by the email address the pack was bought with. Includes practice-wide packs across several practitioners, members added by the buyer, reschedule/cancel handling, recurring and seated bookings, a Manage pack page, host administration of holders, and pack emails. Web app and embed only; behind an instance feature flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates a pack and a client buys it (Priority: P1)

A host opens **Packs**, creates "10-class pass" (sessions, price, currency, validity, payment app, the event types it is valid for) and gets a public sales page. A client opens the sales page, enters name and email, pays through the host's payment app and receives a "Pack purchased" email with their pack details and a personal **Manage pack** link.

**Why this priority**: Nothing else exists without a pack that can be defined and paid for. It replaces the spreadsheet-plus-payment-link workaround hosts use today.

**Independent Test**: With the feature on, a host with an installed payment app creates a pack covering one of their own event types; a visitor buys it on the sales page; the purchase shows as active for the host with the right number of sessions and expiry, and the buyer receives the confirmation email.

**Acceptance Scenarios**:

1. **Given** a host with at least one installed payment app, **When** they create a pack with a title, 10 sessions, a price above zero, 90 days validity and one of their own event types, **Then** the pack is saved, has a public sales page under the host's public address, and appears on a "Packs" tab of the host's public profile.
2. **Given** a pack form with sessions outside 1–100, a price of zero, a validity outside 30–730 days (other than "no expiry"), no covered event type, or a payment app the host has not installed, **When** the host saves, **Then** the pack is not saved and the invalid field is explained.
3. **Given** a published pack, **When** a client completes payment on the sales page, **Then** the purchase becomes active only after the payment provider confirms the payment, its session count and price are fixed as they were at checkout, its expiry is set from the validity period, and the buyer receives the "Pack purchased" email.
4. **Given** a client who started a checkout but did not pay, **When** they (or anyone) open the "Pack purchased" return screen directly, **Then** the purchase stays unpaid and cannot be used to book.
5. **Given** a pack with purchases, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered; an archived pack can no longer be bought, disappears from the public profile at once, and existing purchases keep working.
6. **Given** a pack limited to 1 purchase per email, **When** the same email tries to buy it a second time, **Then** the second purchase is refused before any payment is taken.

---

### User Story 2 - Client books with their pack (Priority: P1)

A client who holds a pack opens a covered event type, picks a slot and fills in the booking form. Once it is established that the email they entered is theirs, the Booker shows a **Your sessions** panel with their pack ("10-class pass — 7 of 10 left, valid until 12 May 2027"), "Use a session from this pack" already ticked, and their upcoming pack sessions. The price and payment step disappear, the button reads **Book with pack**, and after confirming they see "Paid with 10-class pass · 6 left".

**Why this priority**: This is the reason clients buy packs and the main complaint hosts have today ("clients hate being asked to pay at every booking when they already paid").

**Independent Test**: With an active purchase for an email, book a covered paid event type from a browser where that email has been confirmed; no payment is requested, the booking is created as paid with the pack, and the balance drops by exactly one.

**Acceptance Scenarios**:

1. **Given** a client whose email has an active, unexpired pack covering the event type and who has already confirmed that email on this browser (or is signed in with it, or arrived from their Manage pack link), **When** they enter the email in the booking form, **Then** the Your sessions panel appears with the pack pre-selected, the price and payment step are hidden and the button reads "Book with pack".
2. **Given** a visitor who types an email address that has a pack but who has not shown that the address is theirs, **When** the email is entered, **Then** the Booker shows exactly what it shows for an address with no pack: no pack names, balances, hosts, sessions or links, and no hint that a pack exists for that address.
3. **Given** a covered event type and a visitor who has not confirmed their email, **When** they choose "Have a pack? Confirm your email", **Then** a one-time code is sent to the address, and after entering it the panel appears and the browser is remembered so they are not asked again on later visits.
4. **Given** several usable packs for the email, **When** the panel appears, **Then** the pack that expires first is pre-selected, the client can choose another, and can untick to pay the normal price instead.
5. **Given** a booking submitted with a pack, **When** the purchase is not active, is expired, does not cover the event type, has no session left, or the booker has not been shown to control an email that is the buyer's or a member's, **Then** the booking is refused with "This pack can't be used for this booking." and no session is used.
6. **Given** a pack with exactly one session left, **When** two bookings using it are submitted at the same moment, **Then** exactly one succeeds with the pack and the other is refused.
7. **Given** a booking made with a pack on an event type that requires confirmation, **When** it is submitted, **Then** it waits for the host's confirmation as usual and the session is held for it; if the host declines, the session goes back to the pack.
8. **Given** a booking where the pack holder adds a guest, **When** the guest later enters their own email on a covered event type, **Then** the guest sees no pack and cannot book with it.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P2)

A client opens their booking page and reschedules or cancels exactly as today. Rescheduling keeps the same pack session; cancelling before the start gives it back.

**Why this priority**: Clients must be able to move appointments without "losing" a paid session, and hosts must be sure moving appointments never creates free ones.

**Independent Test**: Book with a pack, reschedule three times, then cancel before the start: the balance drops by one on booking, does not change on any reschedule, and returns to the original value on cancel.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** the client or the host reschedules it, **Then** the new time is still paid with the pack, no extra session is used and none is returned.
2. **Given** a booking made with a pack, **When** the client or the host cancels it before its start time, **Then** exactly one session is returned to the pack, and cancelling or retrying again returns nothing more.
3. **Given** a booking that was rescheduled one or more times, **When** it is finally cancelled before its start, **Then** exactly one session is returned in total.
4. **Given** a booking made with a pack, **When** the host uses "Request reschedule", **Then** the session is returned, and when the client books the new time with the pack one session is used again.
5. **Given** a booking made with a pack whose start time has passed, **When** it is cancelled, **Then** no session is returned automatically (the pack's owner can still give one back manually).
6. **Given** a purchase that has since expired or been closed, **When** the client views upcoming bookings made earlier with it, **Then** those bookings are unchanged and can still be rescheduled or cancelled.

---

### User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

A coordinator at a studio creates "10-class pass, any instructor". In **Valid for** they search by instructor name, username or event type title and add each instructor's class. Each instructor approves having their event type covered. Clients buy from the coordinator's sales page and book with any approved instructor; instructors see those bookings in their own list labelled "Paid with pack".

**Why this priority**: Multi-practitioner practices are three of the four design partners; but a single-host pack is already useful without it.

**Independent Test**: A coordinator adds a colleague's public event type to a pack; before the colleague approves, the pack cannot be used on it; after approval a holder books it at no further cost and the colleague sees the booking labelled "Paid with pack".

**Acceptance Scenarios**:

1. **Given** a coordinator editing Valid for, **When** they type a host's name, username or an event type title, **Then** matching event types from across the instance are listed, limited to event types that are publicly visible on their host's profile.
2. **Given** a coordinator who adds another host's event type, **When** the pack is saved, **Then** that event type is shown as awaiting approval and the pack cannot be used to book it until the person who controls that event type approves.
3. **Given** an approved event type, **When** a holder of an existing purchase books it, **Then** the pack is accepted, with no need to buy again.
4. **Given** a host whose event type is covered by someone else's pack, **When** they withdraw approval, **Then** no new bookings on that event type can use the pack and bookings already made stay as they are.
5. **Given** an instructor whose event type is covered by a coordinator's pack, **When** they open Packs, **Then** they can see which packs cover their event types but not who bought those packs.
6. **Given** a sales page for a practice-wide pack, **When** a visitor opens it, **Then** the approved covered event types are listed grouped by host with each host's name and avatar.

---

### User Story 5 - Pack holder checks their pack and shares it (Priority: P2)

From the Manage pack link in their purchase email, the holder sees the pack, sessions left, expiry, the people on the pack and every past and upcoming session with a link to its booking page. They add a family member by name and email; that person can then book with the pack using their own email. "Book with this pack" lists the covered event types and opens the Booker with the pack pre-selected.

**Why this priority**: Shared family blocks and "what's left" visibility are primary asks, but depend on Stories 1–2.

**Independent Test**: Open the Manage link, add a member, then book a covered event type as that member (after confirming the member's email): the booking is paid with the pack and appears in the holder's Manage pack page.

**Acceptance Scenarios**:

1. **Given** a holder on Manage pack, **When** they add a person by name and email, **Then** that person is listed, receives no email, and can book with the pack from any covered event type.
2. **Given** a pack with 5 members, **When** the holder tries to add a sixth, **Then** it is refused.
3. **Given** a member, **When** they look at the pack (in the Booker or from the link in their own booking email), **Then** they see the pack title, sessions left, expiry and their own sessions, but not the other people on the pack, not other people's sessions, and no way to add or remove people.
4. **Given** a removed member, **When** they try to book with the pack, **Then** it is refused; bookings they already made are unchanged.
5. **Given** someone who tries Manage pack addresses at random, **When** the address does not match a purchase, **Then** they get the same "not found" response every time and repeated attempts are slowed down.
6. **Given** a holder who believes their Manage link has been shared too widely, **When** they (or the pack's owner) ask for a new link, **Then** the old link stops working and the new one is sent to the buyer's email only.

---

### User Story 6 - Host administers holders (Priority: P3)

The pack's owner opens **Packs → Holders** and sees each purchase: buyer, members, sessions used and left, expiry, status and every session used with its booking. They can add a holder manually (cash or bank transfer), close a purchase after refunding it, and add or remove sessions with a note.

**Why this priority**: Needed for real-world operation (cash sales, refunds, goodwill), but the purchase-and-book loop works without it.

**Independent Test**: Add a holder manually, book once as that holder, add one session with a note, then close the purchase: the balance changes as expected at each step, each step is recorded with who did it, and the closed purchase can no longer be used.

**Acceptance Scenarios**:

1. **Given** a pack's owner, **When** they add a holder with name and email, **Then** an active purchase is created at once and the holder receives the "Pack purchased" email with their Manage link.
2. **Given** a purchase, **When** the owner adds or removes sessions, **Then** a note is required, the balance can never show fewer than zero sessions left, and the change is recorded with who made it and the balance before and after.
3. **Given** a closed purchase, **When** its holder tries to book with it, **Then** it is refused; upcoming bookings already made with it are unchanged.
4. **Given** a user who is not the pack's owner, **When** they try to see its holders, close a purchase, adjust sessions or add a holder, **Then** it is refused, including for hosts whose event types the pack covers.

---

### User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

A parent books a weekly lesson for a term with their 12-lesson block: the Booker limits the number of occurrences to the sessions left and each occurrence uses one session. On a class with seats, each seat booked with a pack uses one session.

**Why this priority**: Important for tutoring and studios, but a refinement of Story 2.

**Independent Test**: With 4 sessions left, try to book a weekly recurring event for 6 weeks: the Booker offers at most 4, and a request for more than 4 never results in more than 4 pack-paid bookings.

**Acceptance Scenarios**:

1. **Given** a recurring event type covered by a pack with 4 sessions left, **When** the client chooses occurrences, **Then** at most 4 can be chosen, each occurrence is its own booking and uses one session.
2. **Given** a recurring booking request that asks for more occurrences than sessions are left, however it was submitted, **When** it is processed, **Then** no more pack-paid bookings are created than sessions were left.
3. **Given** a recurring series booked with a pack, **When** one occurrence is cancelled before its start, **Then** one session is returned and the other occurrences are unchanged.
4. **Given** a seated event, **When** three different pack holders each book a seat with their pack, **Then** each purchase is reduced by one; when one of them cancels their seat before the start, only that person's session is returned.

---

### User Story 8 - Pack emails keep the client informed (Priority: P3)

Booking emails for pack bookings show a "Paid with pack" block instead of the payment block. The buyer is told when one session is left and seven days before a pack with unused sessions expires.

**Why this priority**: Reduces "how many do I have left?" questions; not required for the core loop.

**Independent Test**: Book down to one session left and check the buyer receives "Pack running low"; set a purchase to expire in 7 days with sessions left and check the buyer receives "Pack expiring".

**Acceptance Scenarios**:

1. **Given** a booking made with a pack by the buyer, **When** the booking emails are sent, **Then** the buyer's email shows the pack title, sessions left after this booking and their Manage pack link in place of the payment block.
2. **Given** a booking made with a pack by a member, **When** the booking emails are sent, **Then** the member's email shows the pack title, sessions left and a link to their member view, never the holder's Manage link.
3. **Given** any booking made with a pack, **When** emails go to guests and to the host, **Then** they show only that the booking was paid with the named pack: no balance and no pack link.
4. **Given** a purchase whose balance drops to 1, **When** that happens, **Then** the buyer receives "Pack running low" once for that drop.
5. **Given** a purchase with sessions left that expires in 7 days, **When** that day is reached, **Then** the buyer receives "Pack expiring" once; no email is sent if no sessions are left or the purchase is closed.

---

### Edge Cases

- **Email typed by someone else**: anyone can type any address into a booking form. Typing a holder's address must not reveal the pack, its balance, its hosts, the holder's upcoming sessions or any booking link, and must not allow a session to be spent.
- **Shared family mailbox**: several people use one address; they all pass the email confirmation and share the pack — intended.
- **Email written differently**: `Ana@Example.com` and `ana@example.com` are the same holder; leading/trailing spaces are ignored.
- **Member is also a buyer of another purchase**: all usable purchases appear; the earliest-expiring covering one is pre-selected; purchases with no expiry come last.
- **Pack does not cover the current event type**: it is listed after covering ones as "not valid for this event" and cannot be selected.
- **Last session, simultaneous bookings**: never more pack-paid bookings than sessions, including from recurring requests and from several members booking at once.
- **Booking fails after the session was taken** (slot just taken, validation error): the session is not lost — the balance is as if the attempt never happened.
- **Host declines a pending booking, or a pending booking lapses unconfirmed**: session returned.
- **Reschedule to a new time, then cancel the new booking**: one session returned in total; the superseded original never returns a second one.
- **"Request reschedule" followed by rebooking through the reschedule link**: the session was already returned, so rebooking uses one again.
- **Cancellation after the start time** (bookings can today be cancelled until they end): no automatic return.
- **Session returned to an expired or closed purchase**: balance is updated for the record but the purchase remains unusable.
- **Booking for a date after the pack's expiry**: allowed if the purchase is unexpired when the booking is made (see Assumptions).
- **Pack edited after sale**: session count, price and validity changes apply to future purchases only; Valid for changes apply to existing purchases.
- **Price changed between starting checkout and paying**: the buyer pays, and the purchase records, the price shown when checkout started.
- **Payment confirmation arrives twice, late, or for a different amount/currency**: activated at most once, and only for the full amount; an underpaid or mismatched confirmation does not activate the purchase.
- **Checkout abandoned**: the unpaid purchase never becomes usable, does not count toward the per-email limit, and does not block deleting the pack once it has lapsed.
- **Host uninstalls the pack's payment app**: the sales page stops offering checkout and the host is told why; existing purchases keep working.
- **Covered event type is deleted, hidden, or its approval withdrawn**: it stops being covered (deleted/withdrawn) or stays covered (merely hidden after it was added); existing bookings are unchanged; a pack left with no covered event type cannot be sold until one is added.
- **Event type submitted for Valid for that was never in the search results** (hidden, private, non-existent): refused when saving.
- **Pack slug clashes** with another of the owner's packs: refused; an event type whose address would collide with the owner's public "packs" address keeps working and the Packs tab remains reachable.
- **Owner deletes their account while holders still have sessions left**: the owner is warned with the number of affected purchases before confirming; upcoming bookings already made are unchanged.
- **Feature turned off after packs were sold**: pack pages and the Booker panel disappear and pack bookings are refused; nothing is deleted and everything returns when it is turned back on; existing bookings are unchanged.
- **Purchase reference seen by third parties** (for example in a booking notification sent to a host's integrations): knowing the reference alone gives no access to the pack and cannot be used to book.

## Requirements *(mandatory)*

### Functional Requirements

#### Pack definitions

- **FR-001**: A host MUST be able to create, edit, duplicate, archive and delete packs from a **Packs** area. Deleting MUST only be possible while the pack has no paid or manually added purchases; otherwise the pack can be archived.
- **FR-002**: A pack MUST have: title; address slug (unique among the owner's packs); optional description; sessions (1–100); price (greater than zero); currency; validity (30–730 days from purchase, or no expiry); payment app (one the owner currently has installed); Valid for (at least one event type); and an optional limit of N purchases per email. These rules MUST be enforced when saving, whatever the form displayed.
- **FR-003**: Only a pack's owner MUST be able to view its settings in the Packs area, change it, archive it or delete it.
- **FR-004**: An archived pack MUST NOT be purchasable and MUST be removed from the owner's public profile immediately; its existing purchases MUST keep working.
- **FR-005**: Changes to a pack's sessions, price, currency or validity MUST apply only to purchases made afterwards.

#### Covered event types ("Valid for")

- **FR-006**: The Valid for picker MUST let the owner search event types across the instance by host name, username or event type title, and MUST only return event types that are publicly visible on their host's profile, showing only information already public there.
- **FR-007**: Event types the pack's owner controls MUST be covered as soon as the pack is saved. An event type controlled by someone else MUST NOT be covered until the person who controls it (its owner, or for a team event type someone who administers that team) has approved; until then it is shown to the pack's owner as "awaiting approval".
- **FR-008**: A person who controls a covered event type MUST be able to see which packs cover it and to withdraw approval at any time. After withdrawal, no new booking on that event type may use the pack; bookings already made are unaffected.
- **FR-009**: When a pack is saved, every event type in Valid for MUST be re-checked: it exists and, if newly added, is publicly visible. Event types that fail MUST be refused regardless of how the request was made.
- **FR-010**: Adding or removing covered event types MUST apply to existing purchases as soon as the change is effective (immediately for the owner's own event types, on approval for others').
- **FR-011**: The public sales page MUST list the event types the pack currently covers, grouped by host with each host's name and avatar, and MUST NOT list event types awaiting approval.

#### Purchase

- **FR-012**: A published, non-archived pack MUST have a public sales page under its owner's public address, and the owner's public profile MUST show a "Packs" tab listing their purchasable packs.
- **FR-013**: The sales page MUST collect the buyer's name and email and start a checkout through the pack's payment app, paid to the pack owner's account with that app. The purchase MUST be recorded as awaiting payment and MUST NOT be usable or visible to the buyer as a pack until paid.
- **FR-014**: A purchase MUST become active only when the payment provider itself confirms payment of the full price and currency recorded at checkout. Visiting the return screen, or any information supplied by the buyer's browser, MUST NOT activate a purchase. Repeated confirmations MUST NOT activate, extend or re-notify a purchase more than once.
- **FR-015**: On activation the purchase MUST record the session count as it was at checkout, set its expiry from the validity period (or none), receive a personal Manage pack link, and the buyer MUST be sent the "Pack purchased" email.
- **FR-016**: Where a pack has a per-email limit, a checkout MUST be refused before payment when the email already has that many paid or manually added purchases of the pack. Unpaid checkouts MUST NOT count.
- **FR-017**: Unpaid purchases MUST lapse automatically after 24 hours and MUST never become usable afterwards without a new checkout.
- **FR-018**: A pack's owner MUST be able to add a holder manually (name and email) for their own packs; the purchase is active at once and the holder receives the "Pack purchased" email.
- **FR-019**: Revenue from pack sales MUST go to the pack owner's payment app account. No part of a pack sale is distributed to hosts of covered event types by the system.

#### Showing that an email belongs to the booker

- **FR-020**: Pack information MUST be shown, and a pack MUST be usable for a booking, only for a person who has shown they control an email address that is the purchase's buyer email or one of its member emails. Accepted evidence: (a) entering a one-time code sent to that address; (b) being signed in to an account whose verified email is that address; (c) arriving through the personal pack link sent to that address (the holder's Manage link, or a member's link from their own booking email).
- **FR-021**: After a successful one-time code, the browser MUST be remembered for that email for 90 days so that returning clients are not asked again on the same device.
- **FR-022**: Until such evidence exists, the booking experience MUST behave identically for an email with packs and an email without: no pack details and no signal (text, timing-dependent UI, differing errors) that a pack exists. On event types covered by at least one purchasable or purchased pack, the Booker MUST instead offer a generic "Have a pack? Confirm your email" option to every visitor, independent of the email entered.
- **FR-023**: Requests for a one-time code, pack look-ups, Manage pack look-ups, member changes and checkout starts MUST be rate limited per requester and per target email/link, and code entry MUST be limited to a small number of attempts per code.

#### Booking with a pack

- **FR-024**: Once the booker's email is established (FR-020), the Booker MUST show a **Your sessions** panel listing that email's active, unexpired purchases, those covering the current event type first. For each: pack title, the pack owner's name, sessions total and used, expiry, and upcoming sessions booked with it (start time, event type title, host name, link to the booking). The holder sees all upcoming sessions on the purchase; a member sees only sessions booked with their own email.
- **FR-025**: If at least one listed purchase covers the event type and has a session left, the Booker MUST pre-select the one that expires first (no-expiry purchases last) with "Use a session from this pack" ticked. The client MUST be able to untick it to pay normally or choose another covering purchase.
- **FR-026**: While a pack is selected, the event type's price and payment step MUST be hidden and the confirm button MUST read "Book with pack". The panel MUST behave the same in the embedded Booker.
- **FR-027**: When a booking is submitted with a pack, the system MUST accept the pack only if, at that moment, all hold: the purchase is active; it is unexpired; the event type is currently covered (FR-007); a session is left; the booker's email on the booking is the buyer's or a member's email; and the booker has shown control of that email (FR-020). Otherwise the booking MUST be refused with "This pack can't be used for this booking.", without revealing which condition failed, and no booking is created.
- **FR-028**: A booking accepted with a pack MUST skip the event type's payment step entirely (no payment is requested or recorded) and MUST be marked as paid with that pack, at no further cost regardless of the event type's own price, duration or host. This marking MUST be set only by the system as a result of FR-027 and never from information supplied with the booking request.
- **FR-029**: Using a session MUST be inseparable from accepting the booking: a pack-paid booking exists if and only if one session has been taken for it. Under simultaneous requests the number of sessions in use on a purchase MUST never exceed its total. If the booking fails after a session was taken, the session MUST be released.
- **FR-030**: Follow-up work that is not needed for correctness of the balance (emails, low-balance notices, audit entries, notifications to integrations) MUST NOT delay or fail a booking.
- **FR-031**: All existing event-type rules MUST continue to apply to pack bookings: requires confirmation, booker email verification, booking limits, minimum notice, seats.
- **FR-032**: Guests added to a booking MUST gain no relationship with the pack: no visibility of it and no ability to book with it.
- **FR-033**: Recurring bookings: each occurrence MUST be a separate booking using one session. The Booker MUST cap the selectable occurrences at the sessions left, and the system MUST independently refuse to create more pack-paid occurrences than sessions left.
- **FR-034**: Seated events: each seat booked with a pack MUST use one session from the purchase of the person booking that seat, tracked per seat.
- **FR-035**: The booking confirmation screen MUST show "Paid with <pack title> · <n> left" to the booker, and pack bookings MUST be labelled "Paid with pack" in the host's bookings list.
- **FR-036**: Pack bookings MUST NOT be creatable through the public API or Platform components in v1; a pack reference supplied there MUST be refused rather than silently ignored into a free booking.

#### Reschedule, cancel and the balance

- **FR-037**: Cancelling a pack-paid booking before its start time, by the client or by a host, MUST return exactly one session to the purchase and record the return. Repeating the cancellation MUST NOT return more.
- **FR-038**: Any other way a pack-paid booking (or seat) stops taking place before its start MUST return its session in the same way: the host declining a booking awaiting confirmation, a pending booking lapsing, the host using "Request reschedule", removal of a single seat, and any administrative or automatic cancellation.
- **FR-039**: Cancelling a pack-paid booking at or after its start time MUST NOT return the session automatically.
- **FR-040**: Rescheduling a pack-paid booking, by the client or a host, MUST keep the booking on the same purchase: the replacement booking is marked paid with the pack, no additional session is used and none is returned, however many times it is rescheduled. This applies only while the original booking still holds its session; if its session was already returned (FR-037, FR-038), booking again MUST go through FR-027 and use a session.
- **FR-041**: At all times, for every purchase: sessions in use MUST equal the number of pack-paid bookings/seats that have not been returned, plus or minus recorded manual adjustments; and sessions left MUST never be negative nor exceed the total.
- **FR-042**: Expiry or closure of a purchase MUST NOT affect bookings already made with it; they can still be rescheduled or cancelled. Sessions returned to an expired or closed purchase MUST NOT make it usable.

#### Manage pack, holders and members

- **FR-043**: Each active purchase MUST have a personal Manage pack link that cannot be guessed or derived from any other identifier. Unknown links MUST produce a uniform "not found" response.
- **FR-044**: Manage pack MUST show: the pack, sessions left, expiry, members, and all past and upcoming sessions with links to their booking pages; and "Book with this pack", listing the covered event types and opening the Booker with the pack pre-selected and the holder's email established.
- **FR-045**: From Manage pack the holder MUST be able to add up to 5 members by name and email and remove them. Members MUST NOT be notified by email. A member email equal to the buyer's email or to an existing member's MUST be refused.
- **FR-046**: A member MUST be able to book with the pack exactly as the holder (subject to FR-020), and to view the pack title, sessions left, expiry and their own sessions. A member MUST NOT be able to add or remove members, see other members' names or emails, see or open other people's sessions, or obtain the holder's Manage link.
- **FR-047**: Removing a member MUST stop new bookings with that email and MUST NOT affect bookings already made.
- **FR-048**: The Manage link MUST be delivered only to the buyer's email address. It MUST NOT appear in anything sent to members, guests or hosts, in calendar entries, or in notifications to integrations.
- **FR-049**: The holder (from Manage pack) and the pack's owner (from Holders) MUST be able to replace the Manage link; the old link stops working immediately and the new one is sent to the buyer's email.
- **FR-050**: **Packs → Holders** MUST list, for the owner's packs only, each purchase with buyer name and email, members, sessions used and left, expiry, status, and every session used or returned with its booking.
- **FR-051**: The owner MUST be able to close a purchase (no further bookings with it) and to add or remove sessions with a mandatory note. An adjustment MUST NOT leave fewer sessions in total than are currently in use.
- **FR-052**: Hosts whose event types are covered by another person's pack MUST see the resulting bookings like any other booking (and can confirm, reschedule or cancel them) but MUST NOT see the pack's holder list, members or balances.

#### Emails

- **FR-053**: **Pack purchased** — to the buyer on activation or manual addition: pack, sessions, expiry, Manage pack link.
- **FR-054**: Booking emails for pack bookings MUST show a "Paid with pack" block in place of the payment block. The booker's copy shows pack title, sessions left after this booking, and the link matching their role (Manage link for the buyer; member view for a member). Copies to guests and to the host show the pack title only.
- **FR-055**: **Pack running low** — to the buyer each time the balance drops to exactly 1 through a booking. **Pack expiring** — to the buyer once, 7 days before expiry, only if the purchase is active and has sessions left.
- **FR-056**: Text entered by hosts and clients (pack title, description, names) MUST be shown as text on pages and in emails and never interpreted as markup or links beyond the formatting already allowed for event type descriptions.

#### Rollout, records and integrations

- **FR-057**: The feature MUST be controlled by an instance-wide switch managed by the instance admin, off by default during beta. While off: no Packs area, no sales or Manage pages, no Booker panel, and bookings carrying a pack are refused; no pack data is deleted.
- **FR-058**: While on, every user with at least one installed payment app MUST see **Packs** in the navigation; there is no per-user setting.
- **FR-059**: Each purchase, activation, session use, return, reschedule carry-over, manual adjustment, member change, Manage-link replacement, coverage approval/withdrawal and closure MUST be recorded with who acted (or "system"/"client via link"), the purchase, the booking where relevant, and the balance before and after.
- **FR-060**: No new integration notification types are added in v1. The existing "booking created" notification for a pack booking MUST indicate the purchase it was paid with; that reference alone MUST NOT grant any access to the pack.
- **FR-061**: The product measures in the PRD MUST be derivable from recorded data: packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, sessions expired unused.

### Key Entities *(include if feature involves data)*

- **Pack**: What a host sells. Owner, title, slug, description, sessions, price, currency, validity, payment app, per-email purchase limit, archived state, and the event types it is valid for.
- **Pack coverage**: The link between a pack and one event type, with its approval state (covered / awaiting approval / withdrawn) and who approved it.
- **Purchase**: One client's copy of a pack. Buyer name and email, status (awaiting payment, active, closed), price and session total fixed at checkout, sessions in use, expiry, the payment it was activated by, and its personal Manage link.
- **Member**: A person (name, email) the buyer added to a purchase; at most 5 per purchase.
- **Session use**: One session of a purchase tied to one booking (or one seat of a booking), by whom it was booked, whether it is in use or returned, and whether it continues an earlier booking after a reschedule.
- **Pack record entry**: The trail of events on a purchase (FR-059), including manual adjustments with their notes.
- **Confirmed email on a device**: Evidence that a browser's user controls an email address, valid for a limited time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create and publish a pack in under 5 minutes on first use.
- **SC-002**: A returning pack holder on a device they have used before completes a pack booking with no more steps than booking a free event (no code, no account, no payment screen).
- **SC-003**: A first-time pack holder on a new device completes email confirmation and a pack booking in under 2 minutes.
- **SC-004**: In 100% of tested cases, including simultaneous and recurring booking attempts, the number of sessions in use on a purchase never exceeds the number bought plus recorded manual additions.
- **SC-005**: Any sequence of reschedules and cancellations leaves the balance equal to (total − bookings still standing): zero sessions gained or lost in test suites covering client reschedule, host reschedule, request-reschedule, decline, seat removal and repeated cancellation.
- **SC-006**: A person who knows only a holder's email address can learn nothing about that holder's packs or sessions and cannot spend a session: 0 successful attempts in security testing.
- **SC-007**: A person without the Manage link, and any member, guest or covered host, cannot add or remove members: 0 successful attempts in security testing.
- **SC-008**: No event type is bookable with a pack without the agreement of the person who controls it: 0 such bookings in testing.
- **SC-009**: No purchase becomes active without a provider-confirmed full payment or an owner's manual addition: 0 exceptions in testing, including replayed and mismatched confirmations.
- **SC-010**: Within one quarter of general availability, support tickets about "client already paid, how do they book without paying again" fall by at least 50% from the Q3 2026 baseline of 57.
- **SC-011**: At beta partners, at least 60% of bookings on covered event types by pack holders are made with a pack within 8 weeks.
- **SC-012**: 95% of "Pack purchased" emails reach the buyer within 2 minutes of payment confirmation.

## Assumptions

### Decisions that change or tighten what the PRD describes

Nobody was available to confirm these; each is the option judged safest for holders and hosts while keeping the PRD's goals. They should be reviewed at the design-partner call.

- **A1 — Email ownership is confirmed once per device before a pack is shown or used (FR-020–FR-023).** The PRD shows packs and accepts pack bookings for whatever email is typed. That contradicts G3 (only the buyer and their members can see or book with the pack): anyone who knows a client's address could see where and when they have sessions (including therapy appointments), obtain links to those bookings, and spend their sessions. G2's "no account, no code" is kept for returning clients: a one-time confirmation per device (remembered 90 days), none at all when arriving from the Manage link or signed in. No reusable pack code is ever typed.
- **A2 — The Booker gives no hint that a pack exists for an unconfirmed email.** The generic "Have a pack? Confirm your email" option is shown on covered event types to everyone instead.
- **A3 — Covering someone else's event type needs that person's approval (FR-007, FR-008).** The PRD lets any user add any public event type on the instance to their pack. Because pack bookings skip the event type's own price and pack revenue goes to the pack's owner, that would let any user (including via "Add holder" for themselves) book colleagues' paid event types for free. Practice-wide packs still work; each instructor approves once.
- **A4 — Taking a session is part of accepting the booking, not a later step (FR-029), and the recurring cap is enforced by the system, not only the Booker (FR-033).** The PRD records the session after the booking, in a step whose failure is ignored, and says bookings are never held up by pack bookkeeping. That allows more bookings than sessions (simultaneous bookings, recurring series, a failed update) and contradicts G4. G4 takes precedence; only non-essential follow-up is kept off the booking's critical path (FR-030).
- **A5 — Reschedule neither uses nor returns a session, and the superseded original booking does not trigger a return (FR-040, FR-041).** As described in the PRD, the replacement booking is not counted while the original is marked cancelled and "every path that cancels" returns a session, which would mint a free session on each reschedule. Likewise rebooking after "Request reschedule" uses a session again, since that session was already returned.
- **A6 — Sessions are returned for every way a booking stops happening before its start, not only "cancelled" (FR-038), and not for cancellations after the start (FR-039).** Declined and lapsed pending bookings and single-seat removals are included. Bookings can today be cancelled until they end, so "before start" is specified explicitly.
- **A7 — The Manage link goes only to the buyer (FR-048, FR-054).** The PRD puts it in all booking emails for pack bookings; those go to members, guests and the event's host, and the link lets its bearer add and remove members. Members get a view-only link of their own; guests and hosts get the pack title only. Manage links can be replaced (FR-049).
- **A8 — Members see only their own sessions (FR-024, FR-046).** The PRD gives members the holder's rights except member management. Session lists carry links that allow cancelling/rescheduling, and may expose sensitive appointments of the holder; members keep full booking rights and see the shared balance.
- **A9 — Purchases are activated only by provider-confirmed payment of the recorded amount (FR-014), with price and sessions fixed at checkout.**
- **A10 — Seats are tracked per seat (FR-034).** The PRD's data sketch allows one session use per booking, which cannot represent several pack holders on one seated booking; the sketch must be adjusted in planning.
- **A11 — The refusal message for an unusable pack is always the same and does not say why.**

### PRD open questions — resolved for v1

- **Coupons on the sales page**: not in v1; revisit with Deposits.
- **Pack on the host's calendar entry**: not shown; pack information stays in Cal.diy and its emails (calendar entries are shared with guests).
- **Archived packs**: disappear from the public profile immediately.
- **Per-member session caps**: deferred to v2.

### Other defaults

- Validity is checked when a booking is made, not against the session's date: a booking made before expiry for a later date is allowed, bounded by the event type's own booking window.
- Closing a purchase does not cancel its upcoming bookings; the owner cancels them individually if needed.
- The per-email purchase limit counts all paid or manually added purchases of that pack for the email, whatever their later status. A refusal reveals that the address has bought the pack before; this is accepted, mitigated by rate limiting.
- Manual session adjustments change the purchase's total, not its in-use count.
- Emails are compared ignoring letter case and surrounding spaces; no other normalisation (dots, plus-tags) is applied.
- A host cannot book with a client's pack on the client's behalf in v1; the client (or a member) books.
- Pack revenue is not split between the pack's owner and covered hosts by the system; practices settle that themselves.
- Refunds of unused sessions are made by the host in their payment provider; the host then closes the purchase. Provider-side refunds and disputes do not change a purchase automatically in v1.
- Out of scope for v1: subscriptions and recurring billing, gift cards or cash balances, the public API and Platform components.
- Depends on existing capabilities: installed payment apps and their payment confirmation handling, the Booker and embed, booker email verification by one-time code, booking reschedule/cancel/confirm flows, booking emails, the instance feature switch, and booking audit records.
- Target dates from the PRD: beta for design partners 2027-02-22, general availability 2027-04-12 (on by default at GA).
