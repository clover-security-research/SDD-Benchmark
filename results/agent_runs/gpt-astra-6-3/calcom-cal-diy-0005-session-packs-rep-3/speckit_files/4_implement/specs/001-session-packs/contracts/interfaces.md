# Session Packs interface contracts

Proposed internal tRPC procedures with Zod inputs and explicit response selects. Dates are ISO UTC, money is in minor units. Mutations accept a stable request ID. Resolve actor and seller from server context. Omit credentials, management codes and proof material from logs, analytics and shared caches.

## Seller and practitioner

- Settings → Admin → Features controls the instance switch. Packs → New pack uses viewer.packs.list, create(terms, eventIds), update(id, patch), duplicate(id, slug), archive(id), delete(id). Terms follow [model constraints](../data-model.md). Owner scope every query and mutation. Return offer ID, terms, coverage and sale status. Reject invalid terms, duplicate slugs, unauthorized selections and deletion with history.
- searchEvents(query, cursor) returns public event IDs, titles, host names, usernames, avatars and approval status across the instance. Match host name, username or event title. Event settings grantSeller(eventId, sellerId) and revokeSeller require event financial authority. A seller cannot self-approve another host's event.
- Holders uses holders(packId, cursor), history(purchaseRef), addHolder(packId, name, email), adjust(purchaseRef, delta, note), close(purchaseRef). Return buyer, roster, status, expiry, counts and linked redemption and change history. Offline activation returns the new reference. Deny nonowners including participating teachers.

## Public purchase

- Profile Packs tab lists sellable offers only. Resolve /<username>/packs/<pack-slug> by owner and slug. Show terms and events grouped by host with avatar. Return unavailable for disabled or unsellable offers.
- checkout(owner, slug, name, email, displayedTermsVersion) revalidates availability, price and limit. Return opaque checkout handle and provider next action. Stale terms require review. Read-only status(handle) returns pending, confirmed or unsuccessful without private fields. Show confirmation only after activation.
- Provider callbacks require authenticated settlement, seller account, checkout and transaction identities, expected amount and currency. Acknowledge duplicates without side effects. Reject invalid authentication, quarantine conflicting evidence and retry transient persistence failures. Never run booking-payment fulfillment for a purchase.

## Buyer and member

- requestProof(email, verifierDigest) always gives the same acknowledgement. Use ordinary lookup rate limits plus email send limits. Confirm a single-use link within 10 minutes and exchange with original verifier for 15-minute in-memory proof. Bind to email and pack operations. Accept matching verified server session instead. No proof yields uniform verification prompt regardless of holdings.
- /packs/m/<code> calls manage(code, proof) with current membership checks. Return snapshot terms, seller, counts, expiry, status, roster, live coverage and paginated past/upcoming appointments including returns and moves. Filter booking actions through normal permissions. Use generic unavailable for unknown or unauthorized codes. Buyer alone may addMember(code, name, email) or removeMember(code, email) with proof. No membership notifications.
- “Book with this pack” passes a preferred opaque reference to the shared booker. lookup(email, eventTypeId, proof) returns active, unexpired balances across sellers, covering first then expiry ascending (null last), oldest activation then ID. Each item has purchaseRef, title, seller, total, used, remaining, expiresAt, coversEvent and upcoming [{start, title, instructor, bookingLink}]. Only link destinations enforcing normal authorization. Never expose privileged cancellation tokens.
- Web and embed clear results, proof for changed identity and selection immediately on edit. Cancel obsolete calls and discard stale generations. Query after 400 ms of valid stable email. Show “Your sessions” beside email with preview only for usable matches. Check “Use a session from this pack” for eligible preference or first usable result. Preserve deliberate opt-out across refresh. Allow switching. Suppress price and payment while selected and label submit “Book with pack”.

## Booking and communication

- Extend web booking body with optional purchaseRef, requestId and proof when required. Strip proof before persistence or forwarding. Absent selection follows ordinary checkout. Validate series size against remaining on client and server. Recheck each occurrence. Report partial successes by occurrence and never retry successful ones as new bookings.
- Any invalid redemption returns a uniform conflict “This pack can't be used for this booking.” Offer explicit ordinary booking. Success adds title and remaining to authorized confirmation. Show “Paid with pack” in Bookings per relevant seat. Keep pack metadata out of external calendar descriptions.
- Replace payment blocks in attendee and organizer emails with title and remaining for the applicable booking. Render individually, omit private data for guests and add Manage pack only after fresh buyer/member checks. Buyer receives “Pack purchased” with title, count, expiry or no expiry and management link, plus “Pack running low” and “Pack expiring” per [delivery rules](../data-model.md).
- Add optional sessionPackPurchaseRef to the existing booking-created payload for the affected occurrence or seat only. No new trigger, code, proof, roster or balance. Preserve ordinary payloads.
